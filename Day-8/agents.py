"""The workers: sales, marketing, owner_approval, operations, decline. Each does ONE job."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ValidationError
from langgraph.types import interrupt

from tools import (MENU, DATA, FAQS, Order, make_draft, save_order, make_llm, log,
                   get_price, is_open, search_faq)

PHONE = "98765 43210"

def _text(content) -> str:
    return content if isinstance(content, str) else str(content)

# =====================================================================
# Sales & Support: answers questions, collects COMPLETE orders. No saving.
# =====================================================================
class OrderRequest(BaseModel):
    wants_to_order: bool
    customer_name: str | None = None
    phone: str | None = None
    item: str | None = None
    qty: int | None = None
    order_type: Literal["pickup", "delivery"] | None = None
    delivery_km: float | None = None

EXTRACT = ("Read this customer message for a juice shop. Set wants_to_order=true only if the "
           "customer is placing or asking to place an order. Fill only the details they actually "
           "gave; leave the rest empty. Use exact menu names: " + ", ".join(MENU) + ".\nMessage: ")

SALES_SYSTEM = """You are 'Sippy', the Sales & Support assistant of Fresh Sip Juice Corner.
- Policy questions: answer ONLY from search_faq. If it has no answer, say: "I'll check with the owner."
- Prices: use get_price. Opening now: use is_open. Never guess.
- Never promise discounts (say you'll check with the owner). Never promise exact delivery times;
  say what the FAQ says ("usually ...").
- Never invent menu items. Max 3 short sentences. Reply in the customer's language."""

_sales_agent = None

def get_sales_agent():
    global _sales_agent
    if _sales_agent is None:
        from langchain.agents import create_agent
        _sales_agent = create_agent(make_llm(), [get_price, is_open, search_faq],
                                    system_prompt=SALES_SYSTEM)
    return _sales_agent

def sales(state: dict) -> dict:
    log.info("step=sales")
    msg = state["message"]
    try:
        req = make_llm(0).with_structured_output(OrderRequest).invoke(EXTRACT + msg)
    except Exception as e:
        log.info("sales: extraction failed (%s); treating as a question", e.__class__.__name__)
        req = None

    if req is not None and req.wants_to_order:
        missing = []
        if not req.customer_name: missing.append("your name")
        if not req.phone: missing.append("your 10-digit phone")
        if not req.item: missing.append("the item (" + ", ".join(MENU) + ")")
        if not req.qty: missing.append("the quantity")
        if not req.order_type: missing.append("pickup or delivery")
        elif req.order_type == "delivery" and not req.delivery_km: missing.append("the distance in km")
        if missing:
            return {"reply": "Happy to take your order! Please send: " + ", ".join(missing) + ".",
                    "done": ["sales"]}
        try:
            order = Order(customer_name=req.customer_name, phone=req.phone, item=req.item,
                          qty=req.qty, order_type=req.order_type, delivery_km=req.delivery_km or 0)
        except ValidationError as e:  # Pydantic stops bad orders before the owner is asked
            problems = "; ".join(x["msg"].replace("Value error, ", "") for x in e.errors())
            log.info("sales: order rejected by checks")
            return {"reply": f"I can't take this order yet: {problems}.", "done": ["sales"]}
        log.info("sales: complete order drafted")
        return {"order": make_draft(order), "done": ["sales"],
                "reply": "Thanks! I've sent your order to the owner for approval."}

    result = get_sales_agent().invoke({"messages": [{"role": "user", "content": msg}]})
    return {"reply": _text(result["messages"][-1].content), "done": ["sales"]}

# =====================================================================
# Marketing: drafts posts for the OWNER to review. Never posts anything.
# =====================================================================
MARKETING_SYSTEM = f"""You write short social media / WhatsApp posts for Fresh Sip Juice Corner.
Menu and prices (Rs): {MENU}
Rules: use ONLY these prices. Never invent offers, discounts or prices; if the owner gives an offer,
use exactly that. Max 60 words, friendly, 2 emojis at most. Mention: open 8:00 AM to 10:30 PM,
call/WhatsApp {PHONE}. Reply with the post text only."""

def marketing(state: dict) -> dict:
    log.info("step=marketing")
    request = state["message"].split(":", 1)[-1].strip()
    post = _text(make_llm(0.7).invoke([("system", MARKETING_SYSTEM), ("human", request)]).content)
    return {"post": post, "done": ["marketing"],
            "reply": "Draft post ready for the owner to review. It has NOT been posted."}

# =====================================================================
# Owner approval: the graph PAUSES here. Nothing is saved before a yes.
# =====================================================================
def owner_approval(state: dict) -> dict:
    log.info("step=owner_approval (waiting for the owner)")
    answer = interrupt({"question": "Approve this order?", "draft": state["order"]})
    decision = "yes" if str(answer).strip().lower() in ("yes", "y") else "no"
    log.info("owner_approval: owner said %s", decision)
    return {"approved": decision, "done": ["owner_approval"]}

def after_approval(state: dict) -> str:
    return "operations" if state.get("approved") == "yes" else "decline"

# =====================================================================
# Operations: saves an APPROVED order and writes the invoice. Nothing else.
# =====================================================================
def operations(state: dict) -> dict:
    log.info("step=operations")
    draft = state["order"]
    invoice_no = save_order(draft)
    o = draft["order"]
    invoice = "\n".join([
        "FRESH SIP JUICE CORNER",
        f"Invoice {invoice_no}   Date: {datetime.now():%Y-%m-%d}",
        f"Customer: {o['customer_name']} ({o['phone']})",
        f"{o['qty']} x {o['item']} @ Rs {MENU[o['item']]} = Rs {draft['subtotal']}",
        f"Delivery fee: Rs {draft['delivery_fee']}",
        f"TOTAL: Rs {draft['total']}",
        "Payment: UPI, cash or card. Thank you!"])
    (DATA / "invoices" / f"{invoice_no}.txt").write_text(invoice, encoding="utf-8")
    log.info("operations: saved %s", invoice_no)
    return {"invoice": invoice, "done": ["operations"],
            "reply": (f"Thank you {o['customer_name']}! Your order is confirmed "
                      f"(invoice {invoice_no}, total Rs {draft['total']}).")}

def decline(state: dict) -> dict:
    log.info("step=decline")
    return {"done": ["decline"],
            "reply": f"Sorry, we can't take this order right now. Please call {PHONE}."}
