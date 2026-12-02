# Day 4 - Tools, structured output and Google Sheets

## Task
Upgrade the Fresh Sip Juice Corner chatbot into an agent that looks things up and saves orders.

## What `task.py` does
- **Tools** (`@tool`, snake_case names, type hints, docstrings saying when to use them): `get_price`, `is_open`, `log_order`.
- **Pydantic `Order` model:** fields, types and rules (`qty >= 1`, item must be on the menu, 10-digit phone, delivery only within 3 km). `log_order` builds an `Order(...)` itself, so bad data is rejected before it is saved.
- **Structured output:** `llm.with_structured_output(Order)` turns 5 messy customer messages into checked records.
- **Agent:** `create_agent(model, tools, system_prompt)` with chat history kept between turns.
- **Orders sheet:** `append_row` = one order, one row. Uses Google Sheets when `GOOGLE_SERVICE_ACCOUNT_FILE` is set, otherwise saves to `orders.csv`.
- **Trace:** `pretty_print()` shows question -> tool calls -> tool results -> answer.
- **Customer tests in `test.csv`:** a "donut" (not on the menu), an order without name/phone, 0 glasses of orange juice, and a delivery 5 km away. Each test also checks whether a row was saved. After running, open `orders.csv` / your sheet and make sure no wrong rows appeared.

## Run
```bash
pip install -U langchain langchain-groq langchain-google-genai pydantic
export GROQ_API_KEY="your_groq_key"       # or GOOGLE_API_KEY="your_gemini_key" (Groq is used first if set)
python task.py
```

Optional Google Sheets: `pip install gspread`, create a service account, share the sheet only with that account's email (nothing public), and set:
```bash
export GOOGLE_SERVICE_ACCOUNT_FILE="service_account.json"   # never commit this file
export GOOGLE_SHEET_NAME="Fresh Sip Orders"                  # optional, this is the default
```
Put the header row (`time, customer_name, phone, item, qty, order_type, delivery_km, subtotal, delivery_fee, total`) in row 1 of the sheet.

## Key learnings
- Tools give the model live facts, actions and exact calculations; the model asks, my code runs.
- Good tools have clear names and docstrings; vague ones ("does stuff") are picked badly.
- Never fully trust model output that is about to be saved: validate with Pydantic.
- The `log_order` flow is check -> total -> save -> confirm, and only when the order is complete.

## Before Day 5
Write 15-20 facts about the business (policies, timings, delivery areas, FAQs).
A starter list of 18 is in `facts.txt`; replace it with your real facts.
