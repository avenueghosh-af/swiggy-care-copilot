import json
from pathlib import Path

REFUSAL = "No policy found for this question."


def build_prompt(query, chunks, history):
    instructions = Path("prompts/system_prompt.md").read_text()
    context = "\n".join(f"[{chunk['id']}] {json.dumps(chunk['text'])}" for chunk in chunks) or "INSUFFICIENT"
    return (f"Question\n{json.dumps(query)}\n\nConversation\n{json.dumps(history)}"
            f"\n\nContext\n{context}\n\n{instructions}")


def mock_llm(prompt):
    first = prompt.split("\n\nContext\n", 1)[1].splitlines()[0]
    if first == "INSUFFICIENT":
        return REFUSAL
    tag, payload = first.split(" ", 1)
    text = json.loads(payload)
    words = text.split()
    return f"{' '.join(words[:78])} {tag}"
