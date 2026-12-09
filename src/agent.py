import json
import re

import pandas as pd

from src.data import DOCS, table
from src.llm import build_prompt, mock_llm
from src.memory import MAX_CONTEXT_TOKENS, Memory
from src.rag import SCORE_FILE
from src.text import classify_ticket
from src.tools import ORDER_ID, check_delay_compensation, get_order_details, predict_refund_risk, search_policy

CANDIDATE = re.compile(r"\bORD(?:[0-9][a-zA-Z0-9_-]*|(?=[-_:])\S+)|\bORD\b", re.I)
DELAY = re.compile(r"\b(late|delay\w*|compensat\w*|credit)\b", re.I)
MEMORY_QUESTION = re.compile(r"what did I ask|remind me|what is my name", re.I)
POLICY = re.compile(r"\b(refund|promo|code|membership|Gold|cart|freezes|cancel\w*|mobile|payment|cash|delivery fee)\b", re.I)
SCRIPT = [
    "Hi, I am Aarav from Pune.",
    "My order ORD000266 was very late.",
    "Will I get any compensation for it?",
    "Also what is the refund timeline for UPI?",
    "Can I use two promo codes next time?",
    "How do I change my registered mobile number?",
    "Do Gold members get free delivery?",
    "The app freezes on the cart page.",
    "What is the cancellation fee after the restaurant accepts?",
    "Is Cash on Delivery allowed for a 2500 rupee order?",
    "Remind me which order I complained about and what is my name?",
    "What did I ask earlier about changing my number?",
]


def run_agent(message, session):
    trace = []

    def act(tool, value, reason):
        observation = tool(value)
        trace.append(dict(thought=reason, action=tool.__name__, action_input=value, observation=observation))
        return observation

    if not message.strip():
        return {"answer": "Please enter a message so I can help.", "trace": trace}
    match = CANDIDATE.search(message)
    explicit = match[0].upper() if match else None
    if explicit and not ORDER_ID.fullmatch(explicit):
        return {"answer": "Please provide an order ID with ORD followed by exactly six digits.", "trace": trace}
    category, _ = classify_ticket(message)
    perceived = {"text": message, "order_id": explicit, "category": category}
    recalled = session.recall(message)
    chunks = []
    memory_question = MEMORY_QUESTION.search(message)
    order_id = perceived["order_id"] or (session.key_facts.get("order_id") if DELAY.search(message) else None)
    if order_id:
        order = act(get_order_details, order_id, "Validate that the requested order exists.")
        if "error" in order:
            return {"answer": f"{order['error']} Please check the order ID.", "trace": trace}
        credit = act(check_delay_compensation, order_id, "Calculate the wallet credit under policy P01.")
        chunks.append({"id": "P01", "text": f"Order {order_id} was delivered in {order['actual_delivery_min']} "
                       f"minutes against a promised {order['promised_eta_min']} minutes. "
                       f"The delay was {credit['delay_min']} minutes. Wallet credit is INR {credit['amount_inr']}."})
        if re.search(r"\brisk\b", message, re.I):
            result = act(predict_refund_risk, order_id, "Retrieve the refund-risk estimate requested for this order.")
            chunks[0]["text"] += f" Estimated refund-request risk is {result['probability']:.1%}."
    if memory_question:
        if re.search(r"what did I ask", message, re.I) and recalled:
            best = recalled[0]
            recalled_text = f"Earlier, on turn {best['turn']}, you asked: {best['text']}"
        else:
            name = session.key_facts.get("name", "unknown")
            remembered_id = session.key_facts.get("order_id", "unknown")
            recalled_text = f"Your name is {name}. The order you mentioned was {remembered_id}."
        chunks.insert(0, {"id": "MEMORY", "text": recalled_text})
    elif not order_id and (POLICY.search(message) or
                           (category in {"app_or_account", "refund_status", "payment_failure", "food_quality",
                                         "wrong_or_missing_item"} and "?" in message)):
        found = act(search_policy, message, "Retrieve handbook sections for the policy question.")
        if found["results"] and found["results"][0]["score"] >= json.loads(SCORE_FILE.read_text()):
            chunks.extend(found["results"])
    elif not order_id and DELAY.search(message):
        chunks.append({"id": "CARE", "text": "What is your order ID? I can use it to check the delay and compensation."})
    elif re.match(r"\s*(hi|hello|hey)\b", message, re.I):
        chunks.append({"id": "CARE", "text": "Hello! I can check an order, explain compensation, or look up a care policy."})
    session.add_user(message, explicit)
    history = {"key_facts": session.key_facts, "buffer": session.history_for_prompt(), "recall": recalled}
    chunks.extend({"id": item["action"], "text": json.dumps(item["observation"])} for item in trace if chunks)
    reply = mock_llm(build_prompt(message, chunks, history))
    session.add_reply(reply)
    view = session.history_for_prompt()
    return {"answer": reply, "trace": trace, "recall": recalled,
            "buffer_tokens": sum(len(item["text"].split()) for item in view),
            "buffer_dropped": len(view) < len(session.buffer)}


def run_demo():
    session = Memory()
    transcript = []
    for idx, query in enumerate(SCRIPT, 1):
        result = run_agent(query, session)
        assert result["buffer_tokens"] <= MAX_CONTEXT_TOKENS
        transcript.append(dict(turn=idx, message=query, answer=result["answer"],
                               tools=", ".join(row["action"] for row in result["trace"]),
                               words=result["buffer_tokens"], dropped=result["buffer_dropped"],
                               recall="; ".join(f"{r['turn']} ({r['score']:.4f})" for r in result["recall"])))
    scenarios = [
        ("ORD000266 was delivered so late, what do I get?", (104, 100)),
        ("Order ORD000047 arrived late", (58, 50)),
        ("ORD000009 reached after a long wait", (30, 50)),
        ("ORD000001 was a bit late", (29, 0)),
        ("ORD000002 was fine, just checking the status", (8, 0)),
        ("ORD999999 never reached me", "not found"),
        ("Where is ORD00026?", "invalid"),
        ("How long does a card refund take?", "P02"),
        ("   ", "invalid"),
    ]
    checks = []
    for query, expected in scenarios:
        result = run_agent(query, Memory())
        actions = [entry["action"] for entry in result["trace"]]
        credit = next((entry["observation"] for entry in result["trace"]
                       if entry["action"] == "check_delay_compensation"), None)
        actual = (credit["delay_min"], credit["amount_inr"]) if credit else None
        if isinstance(expected, tuple):
            matches = actual == expected
        elif expected == "not found":
            matches = actions == ["get_order_details"] and expected in result["answer"]
        elif expected == "invalid":
            matches = not actions
        else:
            matches = actions == ["search_policy"] and f"[{expected}]" in result["answer"]
        checks.append(dict(message=repr(query), tools=", ".join(actions), expected=expected,
                           delay_and_credit=actual, answer=result["answer"], matches=matches))
    rules = pd.DataFrame([
        ("Empty text or malformed ID", "Reject before tools"),
        ("Valid order ID or remembered ID with delay/compensation follow-up", "Order lookup, then compensation if found"),
        ("Known order with explicit risk request", "Also estimate refund risk"),
        ("Policy intent without order ID", "Search policy sections and apply similarity guard"),
        ("Recall question", "Use stored facts or vector recall"),
    ], columns=["Condition", "Action"])
    report = [
        "# Care agent", "## Routing rules", table(rules), "## Scripted session", table(pd.DataFrame(transcript)),
        "Turn 3 uses the order ID from key facts. Turn 11 uses the stored order ID and name. "
        f"Turn 12's response uses vector recall. The top results were {transcript[11]['recall']}.",
        "## Scenario evaluation", table(pd.DataFrame(checks)),
        "## Agent organization\n\n"
        "One agent owns the short care conversation.\n"
        "The tool dispatch order is explicit and testable.\n"
        "One session keeps the context for compensation and policy questions together.\n"
        "I would split the agent if workflows required separate ownership or permission boundaries.\n"
        "An order agent would pass validated order details and a compensation result.\n"
        "A policy agent would return policy IDs and grounded excerpts to the responding agent.",
    ]
    (DOCS / "agent_report.md").write_text("\n\n".join(report) + "\n")
    print(pd.DataFrame(checks)[["expected", "matches"]].to_string(index=False))
    assert all(check["matches"] for check in checks)
    assert "104" in transcript[2]["answer"] and "INR 100" in transcript[2]["answer"]
    assert transcript[10]["dropped"] and "Aarav" in transcript[10]["answer"]
    assert "turn 6" in transcript[11]["answer"]


if __name__ == "__main__":
    run_demo()
