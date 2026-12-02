# Day 6 - Workflows, planning and LangGraph

## Task
Turn the single Fresh Sip agent into a workflow: sort each message once, then send it down the right path to a focused agent.

## Workflow (my drawing)
```
START -> classify --greeting--> free reply            --> END   (no LLM call)
                  --order-----> order agent -> review_order --> END
                  --faq-------> faq agent               --> END
                  --complaint-> save for owner + reply  --> END
                  --other-----> fixed reply             --> END
```
Decision diamond: what does the customer want? (greeting, order, faq, complaint or other)

## Part 1 - task.py (Fresh Sip router)
- **State:** `ShopState` (message, intent, reply, flag, saved_qty); nodes return only what they change.
- **Classifier:** `llm.with_structured_output(Intent)` with `Literal["order", "faq", "complaint", "other"]` and a clear field description.
- **Greeting shortcut:** plain "hi" / "good morning" is caught by `shortcut_intent()` before the classifier, so it costs no LLM call.
- **Complaint branch:** `handle_complaint` saves the message to `complaints.csv` for the owner and replies politely.
- **`review_order` node:** after an order is saved, orders of 10 or more items are flagged for the owner (`BULK_LIMIT`).
- **Two focused agents:** `faq_agent` (`search_faq`, `get_price`, `is_open`) and `order_agent` (`get_price`, `log_order`); the "other" path is a fixed reply.
- **Nodes and edges:** `add_node`, `add_edge`, `add_conditional_edges` with a `route` function, `compile()`.
- **See it:** `show_graph()` prints the Mermaid diagram (and saves `graph.png` when online).
- **Test every path:** `run()` streams one update per step; `run_route_tests()` checks hard-to-sort messages from `test.csv` (e.g. "can you make 25 glasses of orange by tomorrow evening?", "hi", a Telugu-English mix). It tests only the sorting step, so nothing is saved.

Files: `shop_tools.py` (Day 4 tools and Order check) and `faq_knowledge.py` (Day 5 FAQ search) are reused; keep them in the same folder.

```bash
pip install -U langchain langchain-groq langchain-google-genai langgraph chromadb pydantic
export GROQ_API_KEY="your_groq_key"       # or GOOGLE_API_KEY="your_gemini_key" (Groq is used first if set)
python task.py
python task.py --skip-demo                 # only the graph and route tests (no agents run)
```

## Part 2 - chatbot_with_tools.py (LangGraph chatbot with a Wikipedia tool)
`START -> chatbot -> tools -> chatbot -> END`: the model decides when to call the tool; `ToolNode` runs it and `tools_condition` picks the next edge. Sippy answers fruit and juice questions (e.g. "Where do mangoes come from?").

```bash
pip install langgraph langchain langchain-groq langchain-google-genai langchain-community wikipedia
python chatbot_with_tools.py
```

## Key learnings
- Workflow = I fix the path; agent = the model chooses the path. Routers are cheaper and more predictable.
- State is one shared dict; each node returns only the keys it changes.
- A conditional edge is a function that picks the next node.
- A workflow routes; the focused agent then handles the message it was given.
- This graph has no conversation memory yet: each message is handled on its own (Day 7 adds a checkpointer). So an order must come in one message with all details; the order agent asks for any that are missing.

## Test results
| Branch | Message | Routed to | Correct? |
|--------|---------|-----------|----------|
| faq | fill in after running | | |
| order | | | |
| complaint | | | |
| other | | | |

## Before Day 7
Install Python and VS Code, make sure I can open this GitHub repository there, and list the steps in my business where the owner must say yes before anything happens.
