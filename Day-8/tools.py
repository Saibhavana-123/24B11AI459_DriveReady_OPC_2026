"""Shared tools and data for the Fresh Sip team: LLM, MENU, HOURS, 16 FAQs, ChromaDB, save_order."""
import csv
import logging
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Literal

try:
    from dotenv import load_dotenv
    load_dotenv()  # reads keys from the local .env file
except ImportError:
    pass

from pydantic import BaseModel, Field, field_validator, model_validator
from langchain_core.tools import tool

BASE = Path(__file__).parent
DATA = BASE / "data"
DATA.mkdir(exist_ok=True)
(DATA / "invoices").mkdir(exist_ok=True)
ORDERS_FILE = DATA / "orders.csv"
HEADER = ["time", "customer_name", "phone", "item", "qty", "order_type",
          "delivery_km", "subtotal", "delivery_fee", "total"]

# ---------- Logging: every step goes to team.log (never keys, never customer details) ----------
log = logging.getLogger("team")
if not log.handlers:
    _h = logging.FileHandler(BASE / "team.log", encoding="utf-8")
    _h.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    log.addHandler(_h)
    log.setLevel(logging.INFO)

# ---------- Business data (sample data, not real) ----------
MENU = {"orange": 60, "sweet lime": 50, "watermelon": 50, "pineapple": 70,
        "mango shake": 90, "banana shake": 80, "cold coffee": 80, "mixed fruit bowl": 120}
HOURS = {"open": (8, 0), "close": (22, 30), "text": "8:00 AM to 10:30 PM, every day"}
FREE_DELIVERY_ABOVE, DELIVERY_FEE, MAX_DELIVERY_KM = 150, 30, 3
BULK_LIMIT = 10  # orders of 10+ items are shown to the owner as BULK ORDER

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

# ---------- Model: Groq first if set, else Gemini ----------
def make_llm(temperature: float = 0.2):
    if os.getenv("GROQ_API_KEY"):
        from langchain_groq import ChatGroq
        return ChatGroq(model="llama-3.3-70b-versatile", temperature=temperature)
    if os.getenv("GOOGLE_API_KEY"):
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=temperature)
    raise SystemExit("Put GROQ_API_KEY or GOOGLE_API_KEY in a .env file first.")

# ---------- The checked order ----------
class Order(BaseModel):
    customer_name: str = Field(min_length=2)
    phone: str
    item: str
    qty: int = Field(ge=1, le=100)
    order_type: Literal["pickup", "delivery"]
    delivery_km: float = Field(default=0, ge=0)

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

def make_draft(order: Order) -> dict:
    """The fixed, validated shape Sales hands to Operations."""
    return {"order": order.model_dump(), "subtotal": order.subtotal(),
            "delivery_fee": order.delivery_fee(), "total": order.total()}

# ---------- Orders file ----------
def count_rows() -> int:
    if not ORDERS_FILE.exists():
        return 0
    with open(ORDERS_FILE, encoding="utf-8") as f:
        return max(0, sum(1 for _ in f) - 1)  # minus the header

def save_order(draft: dict) -> str:
    """Operations' only write: re-check the order, add ONE row, return the invoice number."""
    order = Order(**draft["order"])
    new = not ORDERS_FILE.exists()
    with open(ORDERS_FILE, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(HEADER)
        w.writerow([datetime.now().isoformat(timespec="seconds"), order.customer_name, order.phone,
                    order.item, order.qty, order.order_type, order.delivery_km,
                    order.subtotal(), order.delivery_fee(), order.total()])
    return f"FS-{count_rows():04d}"

# ---------- Knowledge: ChromaDB saved in data/chroma ----------
_collection = None

def get_collection():
    global _collection
    if _collection is None:
        import chromadb
        client = chromadb.PersistentClient(path=str(DATA / "chroma"))
        _collection = client.get_or_create_collection("freshsip_faq")
        if _collection.count() == 0:
            _collection.add(documents=FAQS, ids=[f"faq{i + 1}" for i in range(len(FAQS))])
    return _collection

# ---------- Sales & Support tools ----------
@tool
def get_price(item: str) -> str:
    """Get the price in Rs of ONE menu item. Use for any price question. Never guess prices.

    Args:
        item: Menu item name, e.g. "mango shake".
    """
    name = item.strip().lower()
    return f"{name}: Rs {MENU[name]} each" if name in MENU else \
        f"'{item}' is not on our menu. Menu: " + ", ".join(MENU)

@tool
def is_open() -> str:
    """Check if the shop is open right now. Use when the customer asks if we are open."""
    try:
        from zoneinfo import ZoneInfo
        now = datetime.now(ZoneInfo("Asia/Kolkata"))
    except Exception:
        now = datetime.now()
    m = now.hour * 60 + now.minute
    (oh, om), (ch, cm) = HOURS["open"], HOURS["close"]
    status = "OPEN" if oh * 60 + om <= m <= ch * 60 + cm else "CLOSED"
    return f"Shop is {status} now ({now:%I:%M %p}). Hours: {HOURS['text']}."

@tool
def search_faq(question: str) -> str:
    """Search the shop's policies and FAQs BY MEANING: delivery, timings, payment, refunds,
    bulk orders, seating, ingredients, sugar-free, spills. Not for prices (use get_price).

    Args:
        question: The customer's question in plain words.
    """
    docs = get_collection().query(query_texts=[question], n_results=2)["documents"][0]
    return "\n".join(f"- {d}" for d in docs) if docs else "No matching fact found."
