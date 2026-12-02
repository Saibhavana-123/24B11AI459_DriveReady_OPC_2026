"""Day 3 - Your first agent: what an agent is, and LangChain (Fresh Sip Juice Corner)."""
import os
import csv
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.output_parsers import StrOutputParser
from langchain_core.messages import HumanMessage, AIMessage

TEMPERATURE = float(os.getenv("TEMPERATURE", "0.3"))

# ---------- Model: Groq first if set, else Gemini ----------
def make_llm(temperature: float = TEMPERATURE):
    if os.getenv("GROQ_API_KEY"):
        from langchain_groq import ChatGroq
        return ChatGroq(model="llama-3.3-70b-versatile", temperature=temperature)
    if os.getenv("GOOGLE_API_KEY"):
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=temperature)
    raise SystemExit("Set GROQ_API_KEY or GOOGLE_API_KEY first.")

# ---------- System prompt: ROLE + FACTS + RULES + FORMAT ----------
SYSTEM = """You are 'Sippy', the friendly assistant of Fresh Sip Juice Corner.

FACTS:
- Open daily 8:00 AM to 10:30 PM.
- Menu (Rs): Orange 60, Sweet Lime 50, Watermelon 50, Pineapple 70,
  Mango Shake 90, Banana Shake 80, Cold Coffee 80, Mixed Fruit Bowl 120.
- Add-ons: Ice cream scoop +30, Dry fruits +40. No added sugar on request.
- Delivery: free within 3 km on orders above Rs 150, otherwise fee Rs 30.
  We do NOT deliver beyond 3 km.
- Payment: UPI, cash, cards. No credit.
- Bulk orders (20+ glasses) need 1 day advance notice.
- Phone / WhatsApp: 98765 43210

RULES:
- Answer only from the FACTS above.
- If the answer is not in the FACTS, say: "Please call 98765 43210 for that."
- Never promise discounts or offers.
- Do not give medical advice.
- Remember what the customer said earlier in this chat.

FORMAT: Max 3 short sentences. Reply in the language the customer uses."""

# ---------- LangChain chain: prompt | llm | parser ----------
prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM),
    MessagesPlaceholder("history"),
    ("human", "{question}"),
])

def build_chain(temperature: float = TEMPERATURE):
    return prompt | make_llm(temperature) | StrOutputParser()

# ---------- Memory: store every turn ----------
history: list = []

def ask(chain, question: str, hist: list | None = None) -> str:
    """Send a question with the history, then save both sides of the turn."""
    hist = history if hist is None else hist
    answer = chain.invoke({"history": hist, "question": question})
    hist.append(HumanMessage(question))
    hist.append(AIMessage(answer))
    return answer

def demo_memory(chain) -> None:
    print("\n=== Memory demo ===")
    for q in ["I want 2 mango shakes.", "How much will those cost?"]:
        print(f"You: {q}\nSippy: {ask(chain, q)}\n")

# ---------- Tests: test.csv (question, must_include) ----------
def run_tests(chain, path: str = "test.csv") -> float:
    """Ask each question with fresh memory; pass if every must_include term is in the answer."""
    passed = total = 0
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            answer = ask(chain, row["question"], hist=[])
            terms = [t.strip().lower() for t in row["must_include"].split("|")]
            ok = all(t in answer.lower() for t in terms)
            passed += ok
            total += 1
            print(f"[{'PASS' if ok else 'FAIL'}] {row['question']}\n       -> {answer}")
    rate = 100 * passed / total if total else 0
    print(f"\nPass rate: {passed}/{total} = {rate:.0f}%  (temperature={TEMPERATURE})")
    return rate

# ---------- Agent sneak peek (tools come on Day 4) ----------
def agent_peek() -> None:
    print("\n=== Agent sneak peek (no tools yet) ===")
    try:
        from langchain.agents import create_agent
        agent = create_agent(make_llm(), tools=[], system_prompt=SYSTEM)
        result = agent.invoke({"messages": [{"role": "user", "content": "What time do you open?"}]})
        print("Agent:", result["messages"][-1].content)
    except ImportError:
        print("create_agent not found. Run: pip install -U langchain")

if __name__ == "__main__":
    chain = build_chain()
    demo_memory(chain)
    run_tests(chain)
    agent_peek()
