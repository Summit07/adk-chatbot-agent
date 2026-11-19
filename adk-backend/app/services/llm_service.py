import os
import time
from typing import Optional
import httpx
from google import genai
from google.genai import types

from app.core.config import settings
from app.observability import trace_span, metrics, obs_logger


class LLMService:
    """
    Handles communication with Groq (LLaMA-3) and Google GenAI (Gemini) models,
    with intelligent role-scoped offline fallback.
    """

    def __init__(self):
        self.gemini_model = settings.GEMINI_MODEL
        self.groq_model = settings.GROQ_MODEL

    def _get_groq_api_key(self) -> str:
        key = (os.getenv("GROQ_API_KEY") or settings.GROQ_API_KEY or "").strip()
        if key == "your_groq_api_key_here":
            return ""
        return key

    def _get_gemini_api_key(self) -> str:
        key = (
            os.getenv("GEMINI_API_KEY")
            or os.getenv("GOOGLE_API_KEY")
            or settings.GEMINI_API_KEY
            or settings.GOOGLE_API_KEY
            or ""
        ).strip()
        if key == "your_google_api_key_here":
            return ""
        return key

    def get_active_model_info(self) -> str:
        """Returns description of the primary model in use."""
        if self._get_groq_api_key():
            return f"Groq LLaMA-3 ({self.groq_model})"
        if self._get_gemini_api_key():
            return f"Google Gemini ({self.gemini_model})"
        return f"Offline Fallback (Groq: {self.groq_model} / Gemini: {self.gemini_model})"

    def generate(self, system_prompt: str, user_prompt: str, max_tokens: int = 800) -> str:
        """
        Generates a completion from Groq API (LLaMA-3), Google Gemini API,
        or uses intelligent offline context extraction when no API key is configured.
        Instrumented with distributed trace spans and Prometheus telemetry.
        """
        groq_key = self._get_groq_api_key()
        gemini_key = self._get_gemini_api_key()

        # 1. Try Groq API (LLaMA-3) if configured
        if groq_key:
            start_t = time.time()
            try:
                with trace_span(
                    "llm.groq_llama3",
                    attributes={"llm.provider": "groq", "llm.model": self.groq_model, "llm.max_tokens": max_tokens}
                ) as span:
                    url = "https://api.groq.com/openai/v1/chat/completions"
                    headers = {
                        "Authorization": f"Bearer {groq_key}",
                        "Content-Type": "application/json"
                    }
                    payload = {
                        "model": self.groq_model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt}
                        ],
                        "temperature": 0.2,
                        "max_tokens": max_tokens
                    }

                    with httpx.Client(timeout=30.0) as client:
                        resp = client.post(url, json=payload, headers=headers)
                        if resp.status_code == 200:
                            data = resp.json()
                            reply = data["choices"][0]["message"]["content"].strip()
                            dur = time.time() - start_t
                            metrics.record_llm_call(
                                model=self.groq_model,
                                provider="groq",
                                status="success",
                                duration_sec=dur,
                                char_count=len(user_prompt) + len(reply)
                            )
                            span.attributes["llm.response_chars"] = len(reply)
                            span.attributes["llm.latency_ms"] = round(dur * 1000, 2)
                            return reply
                        else:
                            obs_logger.warning(f"Groq API returned {resp.status_code}: {resp.text}")
            except Exception as e:
                obs_logger.warning(f"Groq generation call failed: {e}")

        # 2. Try Google Gemini API if configured
        if gemini_key:
            start_t = time.time()
            try:
                with trace_span(
                    "llm.google_gemini",
                    attributes={"llm.provider": "google_genai", "llm.model": self.gemini_model, "llm.max_tokens": max_tokens}
                ) as span:
                    client = genai.Client(api_key=gemini_key)
                    response = client.models.generate_content(
                        model=self.gemini_model,
                        contents=user_prompt,
                        config=types.GenerateContentConfig(
                            system_instruction=system_prompt,
                            temperature=0.2,
                            max_output_tokens=max_tokens,
                        )
                    )
                    if response and response.text:
                        reply = response.text.strip()
                        dur = time.time() - start_t
                        metrics.record_llm_call(
                            model=self.gemini_model,
                            provider="google_genai",
                            status="success",
                            duration_sec=dur,
                            char_count=len(user_prompt) + len(reply)
                        )
                        span.attributes["llm.response_chars"] = len(reply)
                        span.attributes["llm.latency_ms"] = round(dur * 1000, 2)
                        return reply
            except Exception as e:
                obs_logger.warning(f"Google Gemini generation call failed: {e}")

        # 3. Intelligent Offline Fallback
        with trace_span("llm.offline_fallback", {"llm.mode": "offline"}):
            return self._generate_fallback(user_prompt)

    def _generate_fallback(self, user_prompt: str) -> str:
        """
        Provides a smart offline response extracted from context when API keys are unset,
        strictly enforcing role boundaries.
        """
        role = "your role"
        if "User Role:" in user_prompt:
            try:
                role = user_prompt.split("User Role:")[1].splitlines()[0].strip()
            except Exception:
                pass

        query = ""
        if "User Question:" in user_prompt:
            try:
                query = user_prompt.split("User Question:")[1].splitlines()[0].strip().lower()
            except Exception:
                pass

        # Check if context was provided in the prompt
        if "<context>" in user_prompt and "</context>" in user_prompt:
            start = user_prompt.find("<context>") + len("<context>")
            end = user_prompt.find("</context>")
            context_text = user_prompt[start:end].strip()

            if context_text:
                context_lower = context_text.lower()
                stop_words = {"what", "is", "the", "are", "of", "and", "in", "to", "for", "a", "an", "our", "how", "tell", "me", "about", "show", "describe"}
                query_words = [w.strip("?,.!") for w in query.split() if len(w) > 3 and w.lower() not in stop_words]

                # If query contains specific domain terms completely absent from this role's context:
                if query_words and not any(w in context_lower for w in query_words):
                    return f"Access denied. This information is restricted outside your {role} access."

                lines = [line.strip() for line in context_text.splitlines() if line.strip() and not line.strip().startswith("#")]
                preview = " ".join(lines[:4])
                return (
                    f"Based on your {role} records: {preview}\n\n"
                    f"*(Note: Set `GROQ_API_KEY` for live LLaMA-3 or `GEMINI_API_KEY` for live Gemini text generation)*"
                )

        return f"Access denied. This information is restricted outside your {role} access."


llm_service = LLMService()
