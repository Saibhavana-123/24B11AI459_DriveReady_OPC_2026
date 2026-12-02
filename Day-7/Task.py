"""Day 7 - VS Code, hand-offs and owner approval (Fresh Sip Juice Corner).

START -> sales -> owner_approval (interrupt) --yes--> operations -> END
                                             --no---> decline    -> END
Sales & Support writes a CHECKED order into the state; Operations only saves it.
There is no path to save_order except through the owner's approval.
"""
import sys
import uuid
from datetime import datetime
from pathlib import Path
from typing import Callable, TypedDict

try:
    from dotenv import load_dotenv
    load_dotenv()  # reads keys from the local .env file
except ImportError:
    pass

from pydantic import ValidationError
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command

import shop_tools
from shop_tools import Order, make_llm, append_row, count_rows, MENU

BASE = Path(__file__).parent
(BASE / "data").mkdir(exist_ok=True)
shop_tools.ORDERS_FILE = str(BASE / "data" / "orders.csv")   # approved orders go here
BREAK = "--break" in sys.argv    # "break it on purpose" experiment (see README)
PHONE = "98765 43210"

# ---------- State ----------
class OrderState(TypedDict, total=False):
    message: str     # customer's message
    draft: dict      # checked order + totals (the hand-off), or None
    approval: str    # "yes" / "no" from the owner
    reply: str       # what the customer sees
    saved: bool

ASK = ("Please send in ONE message: your name, 10-digit phone, one menu item, quantity, and "
       "pickup or delivery (delivery also needs the distance in km, max 3 km). "
       "Menu: " + ", ".join(MENU) + ".")

# ---------- Hand-off helpers ----------
def make_draft(order: Order) -> dict:
    """The fixed, validated shape passed from Sales to Operations."""
    return {"order": order.model_dump(), "subtotal": order.subtotal(),
            "delivery_fee": order.delivery_fee(), "total": order.total()}

def save_order(draft: dict) -> str:
    """Operations' ONLY job: record one approved order (re-checked, then one row)."""
    order = Order(**draft["order"])
    return append_row([datetime.now().isoformat(timespec="seconds"), order.customer_name,
                       order.phone, order.item, order.qty, order.order_type, order.delivery_km,
                       order.subtotal(), order.delivery_fee(), order.total()])

# ---------- Node 1: Sales & Support (talks to the customer, prepares a checked draft) ----------
def sales(state: OrderState) -> dict:
    hint = ("Extract the order from the customer's message. Use exact menu names: "
            + ", ".join(MENU) + ". Message: ")
    try:
        order = make_llm(0).with_structured_output(Order).invoke(hint + state["message"])
    except ValidationError as e:  # Pydantic stops bad orders BEFORE the owner is asked
        problems = "; ".join(x["msg"].replace("Value error, ", "") for x in e.errors())
        return {"draft": None, "reply": f"I can't take this order yet: {problems}. {ASK}"}
    except Exception as e:
        print(f"[warn] could not build an order ({e.__class__.__name__})")
        return {"draft": None, "reply": f"I couldn't read a complete order from that. {ASK}"}
    return {"draft": make_draft(order),
            "reply": "Thanks! I've sent your order to the owner for approval."}

# ---------- Node 2: owner approval (pauses the graph) ----------
def owner_approval(state: OrderState) -> dict:
    if BREAK:  # WRONG on purpose: this code re-runs when the graph resumes
        save_order(state["draft"])
    answer = interrupt({"question": "Approve this order?", "draft": state["draft"]})
    return {"approval": str(answer).strip().lower()}

# ---------- Node 3a: Operations (only reachable after "yes") ----------
def operations(state: OrderState) -> dict:
    where = save_order(state["draft"])
    d, o = state["draft"], state["draft"]["order"]
    return {"saved": True,
            "reply": (f"Thank you {o['customer_name']}! Your order is confirmed: {o['qty']} x "
                      f"{o['item']} ({o['order_type']}). Delivery Rs {d['delivery_fee']}, "
                      f"TOTAL Rs {d['total']}. (saved to {Path(where).name})")}

# ---------- Node 3b: decline ----------
def decline(state: OrderState) -> dict:
    return {"saved": False,
            "reply": f"Sorry, we can't take this order right now. Please call {PHONE}."}

# ---------- Edges ----------
def after_sales(state: OrderState) -> str:
    return "ask_owner" if state.get("draft") else "stop"

def after_approval(state: OrderState) -> str:
    return "yes" if state.get("approval") == "yes" else "no"

def build_app():
    g = StateGraph(OrderState)
    g.add_node("sales", sales)
    g.add_node("owner_approval", owner_approval)
    g.add_node("operations", operations)
    g.add_node("decline", decline)
    g.add_edge(START, "sales")
    g.add_conditional_edges("sales", after_sales, {"ask_owner": "owner_approval", "stop": END})
    g.add_conditional_edges("owner_approval", after_approval, {"yes": "operations", "no": "decline"})
    g.add_edge("operations", END)
    g.add_edge("decline", END)
    return g.compile(checkpointer=InMemorySaver())   # interrupt() needs a checkpointer

# ---------- Run one order: pause for the owner, then resume ----------
def process(app, message: str, ask_owner: Callable[[dict], str]) -> tuple[dict, bool]:
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}   # one thread per order
    result = app.invoke({"message": message}, config)
    asked = False
    if result.get("__interrupt__"):
        asked = True
        answer = ask_owner(result["__interrupt__"][0].value)
        result = app.invoke(Command(resume=answer), config)
    return result, asked

def owner_prompt(payload: dict) -> str:
    d, o = payload["draft"], payload["draft"]["order"]
    print("\n--- OWNER: new order waiting ---")
    print(f"{o['qty']} x {o['item']} for {o['customer_name']} ({o['phone']}), {o['order_type']}"
          + (f" {o['delivery_km']} km" if o["order_type"] == "delivery" else ""))
    print(f"Subtotal Rs {d['subtotal']} | Delivery Rs {d['delivery_fee']} | TOTAL Rs {d['total']}")
    return input("Approve? (yes/no): ")

def interactive(app) -> None:
    print("Fresh Sip. You are the customer AND the owner. Type 'quit' to stop.")
    print(ASK)
    while True:
        msg = input("\nCustomer: ").strip()
        if msg.lower() in ("quit", "exit"):
            break
        if msg:
            result, _ = process(app, msg, owner_prompt)
            print("Sippy:", result.get("reply"))

# ---------- Automatic checks with row counts ----------
CHECKS = [  # (message, owner says, owner should be asked, expected new rows)
    ("I'm Ravi, 9876543210. 2 mango shakes for pickup", "yes", True, 1),
    ("I'm Sita, 9876512345. 1 orange juice for pickup", "no", True, 0),
    ("3 donuts for Anil, 9876501234, pickup", "yes", False, 0),
]

def run_checks(app) -> None:
    print("\n=== Owner approval checks ===" + ("  [--break is ON]" if BREAK else ""))
    ok_all = True
    for msg, owner_says, expect_asked, expect_rows in CHECKS:
        before = count_rows()
        result, asked = process(app, msg, lambda payload: owner_says)
        new_rows = count_rows() - before
        ok = asked == expect_asked and new_rows == expect_rows
        ok_all &= ok
        print(f"[{'PASS' if ok else 'FAIL'}] {msg}\n"
              f"       owner asked: {asked} (expected {expect_asked}) | owner said: {owner_says} | "
              f"new rows: {new_rows} (expected {expect_rows})\n       reply: {result.get('reply')}")
    print("\nAll checks passed." if ok_all else "\nSome checks failed. Open data/orders.csv and look.")

if __name__ == "__main__":
    app = build_app()
    run_checks(app) if "--checks" in sys.argv else interactive(app)

