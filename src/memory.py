import re

from src.rag import cosine_sim
from src.text import embed

MAX_CONTEXT_TOKENS = 150


class Memory:
    def __init__(self):
        self.buffer = []
        self.key_facts = {}
        self.vectors = []

    def add_user(self, text, order_id=None):
        self.buffer.append({"role": "user", "text": text})
        name = re.search(r"\b(?:I am|My name is)\s+([A-Z][a-z]+)\b", text)
        city = re.search(r"\bfrom\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\b", text)
        for field, match in [("name", name), ("city", city)]:
            if match:
                self.key_facts[field] = match[1]
        if order_id:
            self.key_facts["order_id"] = order_id
        self.vectors.append((len(self.vectors)+1, text, embed([text])[0]))

    def add_reply(self, text):
        self.buffer.append({"role": "AI", "text": text})

    def recall(self, query, k=2):
        if not self.vectors:
            return []
        vector = embed([query])[0]
        scored = [{"turn": turn, "text": text, "score": cosine_sim(vector, value)}
                  for turn, text, value in self.vectors]
        return sorted(scored, key=lambda item: item["score"], reverse=True)[:k]

    def history_for_prompt(self):
        budget = MAX_CONTEXT_TOKENS
        history = []
        for item in reversed(self.buffer):
            length = len(item["text"].split())
            if length > budget:
                break
            history.append(item)
            budget -= length
        return history[::-1]
