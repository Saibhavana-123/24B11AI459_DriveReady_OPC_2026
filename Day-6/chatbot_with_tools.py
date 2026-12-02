"""Day 6 Part 2 - LangGraph chatbot with a Wikipedia tool.
START -> chatbot -> tools -> chatbot -> END
The model decides when to call the tool; ToolNode runs it; tools_condition picks the next edge."""
from typing import Annotated
from typing_extensions import TypedDict

from langchain_community.tools import WikipediaQueryRun
from langchain_community.utilities import WikipediaAPIWrapper
from langchain_core.messages import SystemMessage
from langgraph.graph import StateGraph, START
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

from shop_tools import make_llm  # Groq first if set, else Gemini

SYSTEM = ("You are 'Sippy', the friendly fruit and juice expert of Fresh Sip Juice Corner. "
          "For facts about fruits, ingredients or nutrition, use the Wikipedia tool. "
          "Give no medical advice. Keep answers to 3 short sentences. "
          "For shop prices, timings or orders, say: please ask our order assistant or call 98765 43210.")

class State(TypedDict):
    messages: Annotated[list, add_messages]  # new messages are appended, not replaced

def build_app():
    wiki = WikipediaQueryRun(api_wrapper=WikipediaAPIWrapper(top_k_results=1, doc_content_chars_max=1500))
    llm = make_llm().bind_tools([wiki])

    def chatbot(state: State) -> dict:
        return {"messages": [llm.invoke([SystemMessage(SYSTEM)] + state["messages"])]}

    g = StateGraph(State)
    g.add_node("chatbot", chatbot)
    g.add_node("tools", ToolNode([wiki]))
    g.add_edge(START, "chatbot")
    g.add_conditional_edges("chatbot", tools_condition)  # -> "tools" or END
    g.add_edge("tools", "chatbot")
    return g.compile()

if __name__ == "__main__":
    app = build_app()
    print("Ask about fruits and juices (type 'quit' to stop).")
    while True:
        q = input("\nYou: ").strip()
        if q.lower() in ("quit", "exit"):
            break
        if not q:
            continue
        for step in app.stream({"messages": [{"role": "user", "content": q}]}, stream_mode="values"):
            step["messages"][-1].pretty_print()
