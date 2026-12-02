"""Day 4 - Tools, structured output and Google Sheets (Fresh Sip Juice Corner)."""
import os
import re
import csv
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator
from langchain_core.tools import tool

# ---------- Business data ----------
MENU = {"orange": 60, "sweet lime": 50, "watermelon": 50, "pineapple": 70,
        "mango shake": 90, "banana shake": 80, "cold coffee": 80, "mixed fruit bowl": 120}
FREE_DELIVERY_ABOVE = 150   # Rs
DELIVERY_FEE = 30           # Rs
MAX_DELIVERY_KM = 3
ORDERS_FILE = "orders.csv"
HEADER = ["time", "customer_name", "phone", "item", "qty", "order_type",
          "delivery_km", "subtotal", "delivery_fee", "total"]

# ---------- Model: Groq first if set, else Gemini ----------
def make_llm(temperature: float = 0.2):
    if os.getenv("GROQ_API_KEY"):
        from langchain_groq import ChatGroq
        return ChatGroq(model="llama-3.3-70b-versatile", temperature=temperature)
    if os.getenv("GOOGLE_API_KEY"):
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=temperature)
    raise SystemExit("Set GROQ_API_KEY or GOOGLE_API_KEY first.")

# ---------- Pydantic Order model: rules checked BEFORE saving ----------
class Order(BaseModel):
    customer_name: str = Field(min_length=2, description="Customer's name")
    phone: str = Field(description="10-digit mobile number")
    item: str = Field(description="Exact menu item name, e.g. 'mango shake'")
    qty: int = Field(ge=1, le=100, description="Number of glasses/bowls, at least 1")
    order_type: Literal["pickup", "delivery"]
    delivery_km: float = Field(default=0, ge=0, description="Distance in km (delivery only)")

    @field_validator("item")
    @classmethod
    def item_on_menu(cls, v: str) -> str:
        v = v.strip().lower()
        if v not in MENU:
            raise ValueError(f"'{v}' is not on the menu")
        return v

    @field_validator("phone")
    @classmethod
    def phone_ok(cls, v: str) -> str:
        digits = re.sub(r"\D", "", v)
        if len(digits) == 12 and digits.startswith("91"):
            digits = digits[2:]
        if len(digits) != 10:
            raise ValueError("phone must have 10 digits")
        return digits

    @model_validator(mode="after")
    def delivery_rules(self):
        if self.order_type == "delivery":
            if self.delivery_km <= 0:
                raise ValueError("delivery needs the distance in km")
            if self.delivery_km > MAX_DELIVERY_KM:
                raise ValueError(f"we deliver only within {MAX_DELIVERY_KM} km")
        return self

    def subtotal(self) -> int:
        return MENU[self.item] * self.qty

    def delivery_fee(self) -> int:
        if self.order_type == "delivery" and self.subtotal() <= FREE_DELIVERY_ABOVE:
            return DELIVERY_FEE
        return 0

    def total(self) -> int:
        return self.subtotal() + self.delivery_fee()

# ---------- Orders sheet: Google Sheets if configured, else orders.csv ----------
def _sheet():
    import gspread
    gc = gspread.service_account(filename=os.environ["GOOGLE_SERVICE_ACCOUNT_FILE"])
    return gc.open(os.getenv("GOOGLE_SHEET_NAME", "Fresh Sip Orders")).sheet1

def append_row(row: list) -> str:
    """Save one order as one row. Returns where it was saved."""
    if os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE"):
        try:
            _sheet().append_row(row)
            return "Google Sheet"
        except Exception as e:  # fall back so no order is lost
            print(f"[warn] Google Sheets failed ({e.__class__.__name__}); using {ORDERS_FILE}")
    new = not os.path.exists(ORDERS_FILE)
    with open(ORDERS_FILE, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(HEADER)
        w.writerow(row)
    return ORDERS_FILE

def count_rows() -> int:
    if os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE"):
        try:
            return len(_sheet().get_all_values())
        except Exception:
            pass
    if not os.path.exists(ORDERS_FILE):
        return 0
    with open(ORDERS_FILE, encoding="utf-8") as f:
        return sum(1 for _ in f)

# ---------- Tools ----------
@tool
def get_price(item: str) -> str:
    """Get the price in Rs of ONE menu item. Use this whenever the customer asks
    for a price or you need a price. Never guess prices.

    Args:
        item: Menu item name, e.g. "mango shake".
    """
    name = item.strip().lower()
    if name in MENU:
        return f"{name}: Rs {MENU[name]} each"
    return f"'{item}' is not on our menu. Menu: " + ", ".join(MENU)

@tool
def is_open() -> str:
    """Check if the shop is open right now (8:00 AM to 10:30 PM daily).
    Use this when the customer asks if we are open or wants to order right now."""
    try:
        from zoneinfo import ZoneInfo
        now = datetime.now(ZoneInfo("Asia/Kolkata"))
    except Exception:
        now = datetime.now()
    minutes = now.hour * 60 + now.minute
    status = "OPEN" if 8 * 60 <= minutes <= 22 * 60 + 30 else "CLOSED"
    return f"Shop is {status} now ({now:%I:%M %p}). Hours: 8:00 AM to 10:30 PM daily."

@tool
def log_order(customer_name: str, phone: str, item: str, qty: int,
              order_type: str, delivery_km: float = 0.0) -> str:
    """Save a COMPLETE customer order and return the confirmation with the total.
    Use this ONLY after you have the customer's name, 10-digit phone, one menu item,
    quantity, and order_type ('pickup' or 'delivery'; delivery also needs delivery_km).
    If anything is missing, ask the customer first. Do not call this to check prices.

    Args:
        customer_name: Customer's name.
        phone: 10-digit mobile number.
        item: Exact menu item name.
        qty: Quantity, at least 1.
        order_type: 'pickup' or 'delivery'.
        delivery_km: Distance in km, required for delivery.
    """
    try:
        order = Order(customer_name=customer_name, phone=phone, item=item, qty=qty,
                      order_type=order_type, delivery_km=delivery_km)
    except ValidationError as e:
        problems = "; ".join(err["msg"].replace("Value error, ", "") for err in e.errors())
        return f"ORDER REJECTED, nothing saved. Problem: {problems}"
    where = append_row([datetime.now().isoformat(timespec="seconds"), order.customer_name,
                        order.phone, order.item, order.qty, order.order_type,
                        order.delivery_km, order.subtotal(), order.delivery_fee(), order.total()])
    return (f"ORDER SAVED to {where}: {order.qty} x {order.item} for {order.customer_name} "
            f"({order.order_type}). Subtotal Rs {order.subtotal()}, "
            f"delivery Rs {order.delivery_fee()}, TOTAL Rs {order.total()}.")

TOOLS = [get_price, is_open, log_order]

# ---------- Structured output: messy message -> checked Order ----------
MESSY = [
    "ravi here 9876543210, send 2 mango shakes to my place, 2km away",
    "Pick up 1 cold coffee, name Anita ph 98765 43211",
    "3 orange juice delivery 1.5 km, Suresh, 91 91234 56780",
    "DONUT x4 for Meena 9988776655 pickup",
    "Kiran 9000011111, 0 watermelon, pickup",
]

def demo_structured() -> None:
    print("\n=== Structured output: messy message -> Order ===")
    extractor = make_llm(0).with_structured_output(Order)
    hint = "Extract the order. Use exact menu names: " + ", ".join(MENU) + ". Message: "
    for msg in MESSY:
        print(f"\nMessage: {msg}")
        try:
            order = extractor.invoke(hint + msg)
            print("  OK  ->", order.model_dump(), f"| total Rs {order.total()}")
        except ValidationError as e:
            print("  REJECTED ->", "; ".join(x["msg"] for x in e.errors()))
        except Exception as e:
            print(f"  ERROR -> {e.__class__.__name__}: {e}")

# ---------- Agent ----------
SYSTEM = """You are 'Sippy', the order assistant of Fresh Sip Juice Corner.
- Use get_price for any price. Use is_open for opening questions. Never guess.
- To take an order you need: name, 10-digit phone, ONE menu item, quantity (at least 1),
  pickup or delivery (delivery also needs distance in km, max 3 km).
- If anything is missing, ask for it. Call log_order ONLY when the order is complete.
- If an item is not on the menu, say so and suggest menu items. Never invent items.
- Never promise discounts. If you cannot answer, say: "Please call 98765 43210 for that."
- Max 3 short sentences. Reply in the customer's language."""

def make_agent():
    from langchain.agents import create_agent
    return create_agent(make_llm(), TOOLS, system_prompt=SYSTEM)

def agent_ask(agent, messages: list, question: str, show_trace: bool = True) -> str:
    """Send one customer message; keep history in `messages`; print the trace."""
    messages.append({"role": "user", "content": question})
    before = len(messages)
    result = agent.invoke({"messages": messages})
    if show_trace:
        print(f"\n--- Trace: {question}")
        for m in result["messages"][before:]:
            m.pretty_print()
    messages[:] = result["messages"]
    return messages[-1].content

# ---------- Tests: test.csv (question, must_include, should_log) ----------
def run_tests(agent, path: str = "test.csv") -> None:
    print("\n=== Customer tests ===")
    passed = total = 0
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            before = count_rows()
            answer = agent_ask(agent, [], row["question"], show_trace=False)
            logged = count_rows() > before
            terms = [t.strip().lower() for t in row["must_include"].split("|") if t.strip()]
            ok_text = all(t in answer.lower() for t in terms)
            ok_log = logged == (row["should_log"].strip().lower() == "yes")
            ok = ok_text and ok_log
            passed += ok
            total += 1
            print(f"[{'PASS' if ok else 'FAIL'}] {row['question']}\n"
                  f"       answer: {answer}\n       row saved: {logged} (expected {row['should_log']})")
    print(f"\nPass rate: {passed}/{total}")
    print(f"Now open {ORDERS_FILE} (or your sheet) and check NO wrong rows were saved.")

if __name__ == "__main__":
    demo_structured()
    agent = make_agent()
    chat: list = []
    print("\n=== Multi-turn agent chat (history kept) ===")
    for q in ["How much is a banana shake?",
              "I want 2 of them for pickup",
              "I'm Ravi, 9876543210"]:
        print("\nYou:", q)
        print("Sippy:", agent_ask(agent, chat, q))
    run_tests(agent)
