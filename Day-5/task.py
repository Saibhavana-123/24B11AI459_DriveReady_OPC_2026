"""Day 5 - Memory and RAG: the complete Fresh Sip agent (tools + memory + knowledge + tests)."""
import csv
import uuid

import chromadb
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver

from shop_tools import make_llm, get_price, is_open, log_order, count_rows, ORDERS_FILE

# ---------- Knowledge (RAG): 16 FAQs, ONE fact per chunk ----------
FAQS = [
    "Fresh Sip Juice Corner is open every day from 8:00 AM to 10:30 PM.",
    "Fresh juice is made on order. Juices take about 5 minutes and shakes about 8 minutes.",
    "Add-ons: an ice cream scoop costs Rs 30 extra and dry fruits cost Rs 40 extra.",
    "No added sugar and less ice are available on request, free of charge.",
    "Delivery is free within 3 km for orders above Rs 150. Orders of Rs 150 or less pay a Rs 30 delivery fee.",
    "We do not deliver beyond 3 km from the shop.",
    "Delivery usually takes 20 to 30 minutes, and can be longer in rain or at peak hours.",
    "Payment methods are UPI, cash and cards. We do not give credit.",
    "Bulk orders of 20 or more glasses need 1 day advance notice.",
    "Bulk orders need a 50 percent advance payment by UPI.",
    "Mango and watermelon are seasonal and may be unavailable out of season.",
    "We use fresh fruit only, with no frozen pulp and no artificial colours.",
    "If an order is wrong or spilled during delivery, call within 30 minutes for a replacement.",
    "We do not give refunds on prepared juice. We replace the order only if the mistake is ours.",
    "We have a small seating area for about 10 people, and takeaway is welcome.",
    "For anything else, call or WhatsApp 98765 43210.",
]

_collection = chromadb.Client().get_or_create_collection("freshsip_faq")

def load_faqs() -> None:
    if _collection.count() == 0:
        _collection.add(documents=FAQS, ids=[f"faq{i + 1}" for i in range(len(FAQS))])

@tool
def search_faq(question: str) -> str:
    """Search the shop's policies and FAQs BY MEANING. Use this for any policy question:
    delivery, timings, payment, refunds, bulk orders, seating, ingredients, sugar-free,
    spills or replacements. Do not use it for prices (use get_price).

    Args:
        question: The customer's question in plain words.
    """
    result = _collection.query(query_texts=[question], n_results=2)
    docs = result["documents"][0]
    return "\n".join(f"- {d}" for d in docs) if docs else "No matching fact found."

TOOLS = [get_price, is_open, log_order, search_faq]

# ---------- Agent with memory (one thread_id per customer) ----------
SYSTEM = """You are 'Sippy', the order assistant of Fresh Sip Juice Corner.
- Policy questions (delivery, timings, payment, refunds, bulk, seating, ingredients):
  answer ONLY from search_faq. If search_faq has no answer, say: "I'll check with the owner."
- Prices: use get_price. Opening now: use is_open. Never guess.
- To take an order you need: name, 10-digit phone, ONE menu item, quantity (at least 1),
  pickup or delivery (delivery also needs distance in km, max 3 km).
  If anything is missing, ask. Call log_order ONLY when the order is complete.
- If an item is not on the menu, say so and suggest menu items. Never invent items.
- Never promise discounts or offers. Do not give medical advice.
- Remember what the customer told you earlier in this chat.
- Max 3 short sentences. Reply in the customer's language."""

def make_agent():
    from langchain.agents import create_agent
    load_faqs()
    return create_agent(make_llm(), TOOLS, system_prompt=SYSTEM, checkpointer=InMemorySaver())

def chat(agent, question: str, thread_id: str, show_trace: bool = False) -> str:
    """Send ONE new message; the checkpointer restores that customer's history."""
    config = {"configurable": {"thread_id": thread_id}}
    result = agent.invoke({"messages": [{"role": "user", "content": question}]}, config)
    msgs = result["messages"]
    if show_trace:
        last_human = max(i for i, m in enumerate(msgs) if m.type == "human")
        for m in msgs[last_human:]:
            m.pretty_print()
    content = msgs[-1].content
    return content if isinstance(content, str) else str(content)

# ---------- Demo: two customers, two threads ----------
def demo_memory(agent) -> None:
    print("\n=== Memory demo: one thread per customer ===")
    steps = [("ravi", "Hi, my name is Ravi."),
             ("ravi", "What is my name?"),
             ("priya", "What is my name?"),           # a different thread: must NOT know
             ("ravi", "Can you send a juice to my house?")]  # should use search_faq
    for thread, q in steps:
        print(f"\n[{thread}] You: {q}")
        print(f"[{thread}] Sippy: {chat(agent, q, thread, show_trace=(q.startswith('Can you')))}")

# ---------- Tests: test.csv (question, must_include, should_log) ----------
def run_tests(agent, path: str = "test.csv") -> float:
    print("\n=== Tests (fresh thread per question) ===")
    passed = total = 0
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            before = count_rows()
            answer = chat(agent, row["question"], thread_id=str(uuid.uuid4()))
            logged = count_rows() > before
            terms = [t.strip().lower() for t in row["must_include"].split("|") if t.strip()]
            ok = all(t in answer.lower() for t in terms) and \
                 logged == (row["should_log"].strip().lower() == "yes")
            passed += ok
            total += 1
            print(f"[{'PASS' if ok else 'FAIL'}] {row['question']}\n"
                  f"       answer: {answer}\n       row saved: {logged} (expected {row['should_log']})")
    rate = 100 * passed / total if total else 0
    print(f"\nPass rate: {passed}/{total} = {rate:.0f}%  (target: 80% or more)")
    print(f"Also open {ORDERS_FILE} / your sheet and check no wrong rows were saved.")
    return rate

if __name__ == "__main__":
    agent = make_agent()
    demo_memory(agent)
    run_tests(agent)
