# Day 3 - Your first agent: what an agent is, and LangChain

## Task
Rebuild the Fresh Sip Juice Corner assistant with LangChain, give it memory, and test it with a CSV file.

## What task.py does
- **LangChain chain:** `ChatPromptTemplate | llm | StrOutputParser` (llm = Groq or Gemini via `make_llm`).
- **Memory:** `MessagesPlaceholder("history")` plus an `ask()` function that stores each turn.
- **Tests:** `run_tests()` reads `test.csv` (question, must_include), checks each answer and prints a pass rate. Use `|` to require several words, e.g. `free|150`.
- **Agent sneak peek:** `create_agent(model, tools=[], system_prompt=SYSTEM)`. Tools will be added on Day 4.

## Run
```bash
pip install langchain langchain-groq langchain-google-genai
export GROQ_API_KEY="your_groq_key"        # or GOOGLE_API_KEY="your_gemini_key" (Groq is used first if set)
python task.py
TEMPERATURE=1.0 python task.py             # Mac/Linux, for the temperature runs
$env:TEMPERATURE="1.0"; python task.py     # Windows PowerShell
```

## Results
| Run | Prompt change | Temperature | Pass rate |
|-----|---------------|-------------|-----------|
| 1 | baseline | 0.3 | fill in |
| 2 | one change (e.g. add a rule about sugar-free) | 0.3 | fill in |
| 3 | baseline | 1.0 | fill in |
| 4 | baseline | 1.0 | fill in |

## Agent or not? (my jobs)
| Job | Type (plain code / one LLM call / agent) |
|-----|------------------------------------------|
| Total price of an order | plain code |
| Reply to "do you make sugar-free mango shake?" | one LLM call |
| Take an order, check stock, calculate bill, log it, confirm | agent |
| Show today's opening hours | plain code |
| Write a Diwali offer message for WhatsApp | one LLM call |
| Handle a complaint: check the order, suggest a fix, notify the owner | agent |

## Key learnings
- A chatbot talks; an agent decides steps and uses tools in a loop (think, act, observe).
- Known steps = plain code; one-off text = one LLM call; unknown steps + tools = agent.
- A test file with `must_include` makes prompt changes measurable.

## Before Day 4
Two business functions with type hints and docstrings that will become the agent's tools.
Starter versions are in `tools.py`: `get_price(item)` and `check_availability(item)`.
