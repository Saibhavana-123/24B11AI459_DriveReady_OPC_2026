"""The team: shared state, the supervisor, and the graph."""
import operator
from typing import Annotated, Literal, TypedDict

from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from tools import make_llm, log
from agents import sales, marketing, owner_approval, after_approval, operations, decline

class TeamState(TypedDict, total=False):
    message: str                              # written by: the app
    reply: str                                # written by: each agent
    order: dict                               # written by: sales ONLY
    approved: str                             # written by: owner_approval ONLY ("yes" / "no")
    invoice: str                              # written by: operations ONLY
    post: str                                 # written by: marketing ONLY
    done: Annotated[list, operator.add]       # each agent adds its own name
    next: str                                 # written by: supervisor ONLY

class Route(BaseModel):
    next: Literal["marketing", "sales", "operations"]
    reason: str = Field(description="One short reason. Do not repeat names or phone numbers.")

ROUTE_PROMPT = """You are the supervisor of a juice shop team. Pick who works next.
- marketing: the OWNER asks for a post, offer or announcement (message starts with 'Owner:').
- sales: a customer asks a question or wants to order.
- operations: ONLY when an order exists (order_exists=true) and has not been handled.
Message: {message}
Already done: {done}
order_exists: {order_exists}"""

def supervisor(state: TeamState) -> dict:
    """Code rules first (obvious cases); the model only for the open choice."""
    done = state.get("done", [])
    # ---- code rules ----
    if state.get("approved"):
        nxt, why = "FINISH", "rule: owner decision recorded"
    elif "marketing" in done:
        nxt, why = "FINISH", "rule: marketing finished"
    elif "sales" in done and not state.get("order"):
        nxt, why = "FINISH", "rule: sales finished, no order to approve"
    elif "sales" in done and state.get("order"):
        nxt, why = "operations", "rule: order ready, needs owner approval"
    # ---- model for judgement ----
    else:
        try:
            route = make_llm(0).with_structured_output(Route).invoke(ROUTE_PROMPT.format(
                message=state["message"], done=done, order_exists=bool(state.get("order"))))
            nxt, why = route.next, "model: " + route.reason[:100]
            if nxt == "operations" and not state.get("order"):
                nxt, why = "sales", "guard: operations needs an order, using sales"
        except Exception as e:
            nxt, why = "sales", f"fallback: model failed ({e.__class__.__name__})"
    log.info("supervisor next=%s | %s", nxt, why)
    return {"next": nxt}

def build_team():
    g = StateGraph(TeamState)
    g.add_node("supervisor", supervisor)
    for name, fn in [("sales", sales), ("marketing", marketing), ("owner_approval", owner_approval),
                     ("operations", operations), ("decline", decline)]:
        g.add_node(name, fn)
    g.add_edge(START, "supervisor")
    g.add_conditional_edges("supervisor", lambda s: s["next"], {
        "sales": "sales", "marketing": "marketing",
        "operations": "owner_approval",          # operations is ONLY reachable via approval
        "FINISH": END})
    g.add_conditional_edges("owner_approval", after_approval,
                            {"operations": "operations", "decline": "decline"})
    for worker in ("sales", "marketing", "operations", "decline"):
        g.add_edge(worker, "supervisor")
    return g.compile(checkpointer=InMemorySaver())   # interrupt() needs a checkpointer
