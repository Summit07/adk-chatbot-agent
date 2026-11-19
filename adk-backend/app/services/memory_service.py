from collections import defaultdict, deque
from typing import List, Tuple, Dict


class MemoryService:
    """Manages recent multi-turn conversation memory per user/role."""

    def __init__(self, max_turns: int = 5):
        self.max_turns = max_turns
        # Key: role or (username, role) -> deque of (query, answer)
        self._memory = defaultdict(lambda: deque(maxlen=self.max_turns))

    def add_turn(self, key: str, query: str, answer: str) -> None:
        """Appends a user query and bot reply to memory."""
        self._memory[key.lower().strip()].append((query, answer))

    def get_history(self, key: str) -> List[Tuple[str, str]]:
        """Returns the list of recent (query, answer) tuples for a key."""
        return list(self._memory[key.lower().strip()])

    def format_history(self, key: str) -> str:
        """Formats the conversation history into a clean string for prompt injection."""
        history = self.get_history(key)
        if not history:
            return "No previous conversation history."

        formatted = ""
        for q, a in history:
            formatted += f"\nUser: {q}\nChatBot: {a}"
        return formatted.strip()

    def clear(self, key: str) -> bool:
        """Clears memory for a specific role/user key."""
        k = key.lower().strip()
        if k in self._memory:
            self._memory[k].clear()
            return True
        return False


memory_service = MemoryService()
