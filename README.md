# <24B11AI459>_DriveReady_OPC_2026
Daily tasks for the Drive Ready - AI Agents | One Person Company (OPC) Initiative, Department of Technical Training, Aditya University.

**Student:** <your name> | **Roll number:** <your roll number> | **Case study:** Fresh Sip Juice Corner (juice and shakes shop)

Each day has its own folder with `task.py` (source code) and `README.md` (the task, how it works, key learnings and my results).

The menu, prices, opening hours and policies in the code are **sample data for the case study**, not a real shop's data.

## Progress
| Day | Topic | What I built | Key learnings |
|-----|-------|--------------|---------------|
| Day-1 | How LLMs work and your first API call | System-prompt bot "Sippy" and experiments (temperature, hallucination, no memory), plus a prompt-injection guard | Facts and rules in the prompt reduce hallucination; the model has no memory |
| Day-2 | Prompts, memory and the Python agent | Order assistant with a `SHOP_GUIDE` dict, `@log_call` decorator, trimmed memory, error handling, few-shot examples, JSON intent extraction, local `/bill` calculator | Role, Facts, Rules, Format; the app resends history; `json.loads` inside try/except; money maths in plain code |
| Day-3 | Your first agent: LangChain and testing | `prompt \| llm \| parser` chain with memory, CSV test runner (10 questions) | A chatbot talks, an agent acts; tests with a pass rate make changes measurable |
| Day-4 | Tools, structured output and Google Sheets | Agent with `get_price`, `is_open`, `log_order`; Pydantic `Order`; orders saved to a sheet or `orders.csv` | Docstrings are the model's manual; validate before saving |
| Day-5 | Memory and RAG | ChromaDB FAQ search tool (16 FAQs), thread memory, PDF question answering over `Fresh_Sip_Guide.pdf` | Search first, send only what matters; "not found" is allowed |
| Day-6 | Workflows, planning and LangGraph | Router: greeting (no LLM), order + `review_order`, faq, complaint, other; LangGraph chatbot with a Wikipedia tool | Workflow = I fix the path; state is one shared dict; conditional edges pick the next node |
| Day-7 | VS Code, hand-offs and owner approval | Sales -> owner approval (`interrupt`) -> Operations graph; yes / no / donut checks | Validated hand-offs; nothing is saved until the owner says yes; keep secrets out of Git |
| Day-8 | An AI workforce with a supervisor | Fresh Sip team: Marketing, Sales & Support, Operations; supervisor with code rules + model; owner approval (`interrupt`); recursion limit; `team.log`; invoices | One writer per state key; code rules first, model for judgement; a human approves before an order is saved |

## Results
Filled in from my own runs (see each day's README for the full tables).

| Day | Test | Result |
|-----|------|--------|
| Day-3 | `test.csv` pass rate | fill in |
| Day-4 | Edge cases (donut, order without phone, 0 glasses, delivery 5 km away) | fill in |
| Day-5 | `test.csv` pass rate (target 80% or more) | fill in |
| Day-6 | Routing tests (`run_route_tests`) | fill in |
| Day-7 | `python Day-7/task.py --checks` (yes saves, no does not, donut stopped) | fill in |
| Day-8 | Five sign-off tests (`python Day-8/run_tests.py`) | fill in |

## How to run
**Local (VS Code)**
```bash
git clone https://github.com/<your-username>/<your-repo-name>.git
cd <your-repo-name>
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env, then add ONE key
python Day-1/task.py
```
Days 3 to 6 read `test.csv` and Day-4 writes `orders.csv` in the current folder, so for those: `cd Day-3` then `python task.py` (same for Day-4, Day-5, Day-6). Day-7 and Day-8 can be run from the repo root (`python Day-7/task.py --checks`, `python Day-8/run_tests.py`).

**Google Colab**
1. Open the Secrets panel and add `GOOGLE_API_KEY` (free from https://aistudio.google.com/apikey) or `GROQ_API_KEY`, with Notebook access on.
2. In a cell:
```python
import os
from google.colab import userdata
os.environ["GOOGLE_API_KEY"] = userdata.get("GOOGLE_API_KEY")
!git clone https://github.com/<your-username>/<your-repo-name>.git
%cd <your-repo-name>/Day-3
!pip install -q langchain langchain-google-genai
!python task.py
```

## Models and keys
Each `task.py` picks a model from the environment: Groq (`llama-3.3-70b-versatile`) if `GROQ_API_KEY` is set, otherwise Google Gemini (`gemini-2.5-flash`) with `GOOGLE_API_KEY`. If a provider retires a model name, change it in `make_llm()`. Keys live in a local `.env` file or the environment and are **never committed** (see `.env.example` and `.gitignore`).

## Repository layout
```
<your-repo-name>/
├── Day-1/  task.py  README.md
├── Day-2/  task.py  README.md
├── Day-3/  task.py  README.md  test.csv  tools.py
├── Day-4/  task.py  README.md  test.csv  facts.txt
├── Day-5/  task.py  rag_pdf.py  shop_tools.py  make_sample_pdf.py  README.md  test.csv  Fresh_Sip_Guide.pdf
├── Day-6/  task.py  chatbot_with_tools.py  shop_tools.py  faq_knowledge.py  README.md  test.csv
├── Day-7/  task.py  shop_tools.py  README.md  requirements.txt  .env.example  .gitignore
├── Day-8/  tools.py  agents.py  team.py  app.py  run_tests.py  README.md  requirements.txt  .env.example  .gitignore
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```
