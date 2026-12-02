"""Terminal app: type as a customer, or start with 'Owner:' to ask Marketing for a post."""
import uuid
from typing import Callable

from langgraph.errors import GraphRecursionError
from langgraph.types import Command

from tools import BULK_LIMIT, log
from team import build_team

RECURSION_LIMIT = 15   # the safety fuse: stops a team that keeps going round in circles
SORRY = "Sorry, something went wrong on our side. Please call 98765 43210."

def ask_owner(payload: dict) -> str:
    d, o = payload["draft"], payload["draft"]["order"]
    print("\n--- OWNER: new order waiting ---")
    if o["qty"] >= BULK_LIMIT:
        print("*** BULK ORDER ***")
    print(f"{o['qty']} x {o['item']} for {o['customer_name']} ({o['phone']}), {o['order_type']}"
          + (f" {o['delivery_km']} km" if o["order_type"] == "delivery" else ""))
    print(f"Subtotal Rs {d['subtotal']} | Delivery Rs {d['delivery_fee']} | TOTAL Rs {d['total']}")
    return input("Approve? (yes/no): ")

def run_message(app, message: str, owner: Callable[[dict], str] = ask_owner) -> dict:
    """Run ONE message through the team. Returns the final state plus 'asked' and 'error'."""
    config = {"configurable": {"thread_id": str(uuid.uuid4())}, "recursion_limit": RECURSION_LIMIT}
    asked = False
    try:
        result = app.invoke({"message": message}, config)
        if result.get("__interrupt__"):
            asked = True
            answer = owner(result["__interrupt__"][0].value)
            result = app.invoke(Command(resume=answer), config)
    except GraphRecursionError:
        log.info("STOP: recursion limit (%s) reached", RECURSION_LIMIT)
        return {"reply": SORRY, "asked": asked, "error": "recursion"}
    except Exception as e:
        log.info("STOP: error %s", e.__class__.__name__)
        return {"reply": SORRY, "asked": asked, "error": e.__class__.__name__}
    result["asked"], result["error"] = asked, None
    return result

def main() -> None:
    app = build_team()
    print("Fresh Sip team. Chat as a customer, or start with 'Owner:' for a post. 'quit' to stop.")
    while True:
        msg = input("\nYou: ").strip()
        if msg.lower() in ("quit", "exit"):
            break
        if not msg:
            continue
        r = run_message(app, msg)
        print("Sippy:", r.get("reply"))
        if r.get("post"):
            print("\n--- DRAFT POST (for the owner; nothing is posted automatically) ---\n" + r["post"])
        if r.get("invoice"):
            print("\n--- INVOICE ---\n" + r["invoice"])

if __name__ == "__main__":
    main()
