import os
import time
import httpx
from typing import AsyncGenerator
from google.adk.models.base_llm import BaseLlm
from google.adk.models import LLMRegistry, LlmRequest, LlmResponse
from google.genai import types
from app.core.config import settings
from app.observability import trace_span, metrics


class GroqLlm(BaseLlm):
    """
    Google ADK custom LLM adapter for Groq LLaMA-3 models.
    Allows Google ADK Agents to run directly with Groq and LLaMA-3.
    """

    @classmethod
    def supported_models(cls):
        return [
            r"llama3-.*",
            r"groq-.*",
            r"llama-3.*",
            r"mixtral-.*",
            r"gemma2-.*",
            r"qwen.*",
        ]

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        api_key = (
            os.getenv("GROQ_API_KEY")
            or settings.GROQ_API_KEY
            or ""
        ).strip()

        if not api_key or api_key == "your_groq_api_key_here":
            raise ValueError("No GROQ_API_KEY was provided for Groq LLaMA-3 model execution.")

        model_name = self.model or settings.GROQ_MODEL or "llama3-8b-8192"

        # Convert contents to Groq messages
        messages = []
        if llm_request.config and hasattr(llm_request.config, "system_instruction"):
            sys_inst = llm_request.config.system_instruction
            if sys_inst:
                messages.append({"role": "system", "content": str(sys_inst)})

        for content in (llm_request.contents or []):
            role = "assistant" if content.role == "model" else (content.role or "user")
            text_parts = [p.text for p in (content.parts or []) if hasattr(p, "text") and p.text]
            text = "\n".join(text_parts).strip()
            if text:
                messages.append({"role": role, "content": text})

        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": model_name,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": 800
        }

        start_t = time.time()
        with trace_span("llm.adk_groq_llama3", {"model": model_name, "provider": "groq"}) as span:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, json=payload, headers=headers)
                if resp.status_code != 200:
                    raise RuntimeError(f"Groq API returned error ({resp.status_code}): {resp.text}")
                data = resp.json()
                reply_text = data["choices"][0]["message"]["content"]

            duration = time.time() - start_t
            span.attributes["llm.latency_ms"] = round(duration * 1000, 2)
            span.attributes["llm.reply_chars"] = len(reply_text)
            metrics.record_llm_call(
                model=model_name,
                provider="groq",
                status="success",
                duration_sec=duration,
                char_count=len(reply_text)
            )

        content = types.Content(
            role="model",
            parts=[types.Part.from_text(text=reply_text)]
        )
        yield LlmResponse(content=content, partial=False, turn_complete=True)


# Register Groq LLM with Google ADK's LLM Registry
LLMRegistry.register(GroqLlm)
