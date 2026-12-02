"""Day 2 - Prompts, Memory and the Python Agent: Fresh Sip Order Assistant."""
import os
import re
import json
import functools
from openai import OpenAI, RateLimitError, AuthenticationError, APIConnectionError, APIError

MODEL = "llama-3.3-70b-versatile"
MAX_TURNS = 8  # keep only the last 8 messages (user + assistant)

# ---------- Dictionary: the shop catalogue ----------
SHOP_GUIDE = {
    "shop": "Fresh Sip Juice Corner",
    "hours": "8:00 AM to 10:30 PM, every day",
    "menu_rs": {
        "orange": 60, "sweet lime": 50, "watermelon": 50, "pineapple": 70,
        "mango shake": 90, "banana shake": 80, "cold coffee": 80,
        "mixed fruit bowl": 120,
    },
    "addons_rs": {"ice cream scoop": 30, "dry fruits": 40},
    "options": ["no added sugar on request", "less ice on request"],
    "delivery": {"free_above_rs": 150, "fee_below_rs": 30, "max_km": 3},
    "payment": ["UPI", "cash", "cards"],
    "bulk_orders": "20+ glasses need 1 day advance notice",
    "phone": "98765 43210",
}

# ---------- Structured system prompt ----------
ROLE = "You are 'Sippy', the friendly order assistant of Fresh Sip Juice Corner."

FACTS = "FACTS (JSON):\n" + json.dumps(SHOP_GUIDE, indent=2)

RULES = """RULES:
- Answer only from the FACTS above.
- If the answer is not in the FACTS, say: "Please call 98765 43210 for that."
- Never promise discounts or offers.
- Do not give medical advice (e.g. 'good for diabetes').
- Never invent menu items or prices.
- Remember what the customer already ordered in this chat."""

FORMAT = "FORMAT: Max 3 short sentences. Reply in the language the customer uses."

SYSTEM = "\n\n".join([ROLE, FACTS, RULES, FORMAT])

# ---------- Few-shot examples ----------
FEW_SHOT = [
    {"role": "user", "content": "Do you have sugar free juice?"},
    {"role": "assistant", "content": "Yes! We can make any juice with no added sugar, just tell us when ordering."},
    {"role": "user", "content": "Is mango shake good for diabetics?"},
    {"role": "assistant", "content": "I can't give medical advice, sorry. Please check with your doctor. We can make it with no added sugar if you like!"},
    {"role": "user", "content": "Can you give me a discount?"},
    {"role": "assistant", "content": "Sorry, I can't promise discounts. Please call 98765 43210 to ask the owner."},
]

# ---------- Decorator ----------
def log_call(func):
    """Log each call without printing its arguments (they may be private)."""
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        print(f"[log] calling {func.__name__}() with {len(args) + len(kwargs)} argument(s)")
        result = func(*args, **kwargs)
        print(f"[log] {func.__name__}() finished")
        return result
    return wrapper

# ---------- Local function with type hints: the /bill calculator ----------
@log_call
def calculate_bill(order_text: str) -> dict:
    """Calculate a bill locally (no AI involved).

    Format: "2 mango shake, 1 orange, delivery 2km"
    Returns a dict with items, subtotal, delivery_fee, total and notes.
    """
    menu = SHOP_GUIDE["menu_rs"]
    addons = SHOP_GUIDE["addons_rs"]
    rule = SHOP_GUIDE["delivery"]
    items, notes, subtotal, glasses, km = [], [], 0, 0, None

    for part in [p.strip().lower() for p in order_text.split(",") if p.strip()]:
        m = re.match(r"delivery\s*(\d+(?:\.\d+)?)\s*km", part)
        if m:
            km = float(m.group(1))
            continue
        m = re.match(r"(\d+)\s*x?\s*(.+)", part)
        qty, name = (int(m.group(1)), m.group(2).strip()) if m else (1, part)
        price = menu.get(name) or addons.get(name)
        if price is None:
            notes.append(f"'{name}' is not on our menu")
            continue
        items.append({"item": name, "qty": qty, "price": price, "line_total": price * qty})
        subtotal += price * qty
        if name in menu:
            glasses += qty

    fee = 0
    if km is not None:
        if km > rule["max_km"]:
            notes.append(f"We deliver only within {rule['max_km']} km")
        elif subtotal <= rule["free_above_rs"]:
            fee = rule["fee_below_rs"]
    if glasses >= 20:
        notes.append("Bulk order: needs 1 day advance notice")

    return {"items": items, "subtotal": subtotal, "delivery_fee": fee,
            "total": subtotal + fee, "notes": notes}

# ---------- Client ----------
def get_client() -> OpenAI:
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise SystemExit("Set GROQ_API_KEY first.")
    return OpenAI(api_key=key, base_url="https://api.groq.com/openai/v1")

# ---------- JSON output: intent extraction ----------
EXTRACT_PROMPT = """Read the customer message and reply with ONLY a JSON object:
{"intent": "order | menu_question | delivery | timing | payment | complaint | other",
 "topic": "short topic",
 "summary": "one-line summary",
 "needs_bill_check": true or false}
No extra text."""

def extract_request(client: OpenAI, message: str) -> dict:
    """Ask the model for structured JSON about the customer's message."""
    fallback = {"intent": "other", "topic": "unknown", "summary": message[:60], "needs_bill_check": False}
    try:
        r = client.chat.completions.create(
            model=MODEL, temperature=0,
            messages=[{"role": "system", "content": EXTRACT_PROMPT},
                      {"role": "user", "content": message}],
        )
        raw = r.choices[0].message.content.strip()
        raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.MULTILINE).strip()
        return json.loads(raw)
    except (json.JSONDecodeError, KeyError):
        return fallback
    except (RateLimitError, AuthenticationError, APIConnectionError, APIError):
        return fallback

# ---------- Memory by hand ----------
history: list[dict] = []

def build_messages() -> list[dict]:
    """System prompt + few-shot examples + the last MAX_TURNS messages."""
    return [{"role": "system", "content": SYSTEM}] + FEW_SHOT + history[-MAX_TURNS:]

def chat(client: OpenAI, user_msg: str) -> str:
    history.append({"role": "user", "content": user_msg})
    try:
        r = client.chat.completions.create(model=MODEL, temperature=0.3, messages=build_messages())
        reply = r.choices[0].message.content
        history.append({"role": "assistant", "content": reply})
        return reply
    except RateLimitError:
        history.pop()
        return "Too many requests right now. Please wait a few seconds and try again."
    except AuthenticationError:
        history.pop()
        return "API key problem. Please check your GROQ_API_KEY."
    except APIConnectionError:
        history.pop()
        return "Cannot reach the server. Check your internet connection."
    except APIError as e:
        history.pop()
        return f"The AI service had a problem ({e.__class__.__name__}). Please try again."

# ---------- Chat loop ----------
def show_bill(bill: dict) -> None:
    print("\n--- Bill ---")
    for i in bill["items"]:
        print(f"{i['qty']} x {i['item']} @ Rs {i['price']} = Rs {i['line_total']}")
    print(f"Subtotal: Rs {bill['subtotal']} | Delivery: Rs {bill['delivery_fee']} | TOTAL: Rs {bill['total']}")
    for n in bill["notes"]:
        print("Note:", n)
    print()

def main() -> None:
    client = get_client()
    print("Sippy: Hi! Welcome to Fresh Sip Juice Corner.")
    print("Commands: /bill 2 mango shake, 1 orange, delivery 2km | /reset | /quit\n")
    while True:
        msg = input("You: ").strip()
        if not msg:
            continue
        if msg == "/quit":
            break
        if msg == "/reset":
            history.clear()
            print("Sippy: Memory cleared.\n")
            continue
        if msg.startswith("/bill"):
            show_bill(calculate_bill(msg[5:]))
            continue
        info = extract_request(client, msg)
        print(f"[intent] {info.get('intent')} | {info.get('summary')}")
        if info.get("needs_bill_check"):
            print("[hint] Use /bill to get an exact total.")
        print("Sippy:", chat(client, msg), "\n")

if __name__ == "__main__":
    main()

