# Day 8 - An AI workforce with a supervisor (Fresh Sip Juice Corner)

Level 3 multi-agent sign-off. One customer message goes all the way: enquiry -> quote -> owner approval -> order -> invoice, managed by a supervisor.

Menu, prices, hours and policies are sample data for the case study, not the real shop's data.

## 1. Design from the owner's problems
| Owner's problem | Group | Role |
|-----------------|-------|------|
| "I never have time to post daily specials and mango-season offers" | Bringing customers in | Marketing |
| "I answer the same questions (delivery, sugar-free, timings) all day" | Talking to customers | Sales & Support |
| "Orders get lost in WhatsApp chats" | Talking to customers | Sales & Support |
| "I write bills late at night" | Recording and delivering | Operations |

## 2. Role cards
| | Marketing | Sales & Support | Operations |
|---|-----------|-----------------|------------|
| **Job** | Draft posts and offers for the owner | Answer customers; collect complete orders | Save approved orders; write invoices |
| **Tools** | None (writing only) | `get_price`, `is_open`, `search_faq` | `save_order` |
| **Reads** | message | message | order |
| **Writes** | post, reply | reply, order | invoice, reply |
| **Needs approval?** | Yes, the owner reviews before anything is posted (it is only drafted, never posted) | Only for discounts (any discount needs the owner) | Yes, always, via the `owner_approval` step before saving |
| **Never** | Invent prices or offers | Promise delivery times or discounts; save orders | Talk to customers about anything except the confirmation |

The supervisor only decides who works next (`next`); it has no tools and writes no business data.

## 3. The shared-state contract (`TeamState` in `team.py`)
| Key | Written by | Read by |
|-----|-----------|---------|
| message | the app | supervisor, sales, marketing |
| reply | each agent | the app |
| order | sales only | supervisor, owner_approval, operations |
| approved | owner_approval only | supervisor, after_approval |
| invoice | operations only | the app |
| post | marketing only | the owner |
| done | each agent adds its name | supervisor |
| next | supervisor only | the routing edge |

## 4. Project structure (one file per job)
```
day8/
├── tools.py      # LLM, MENU, HOURS, 16 FAQs, ChromaDB (saved in data/chroma), Order check, save_order
├── agents.py     # sales, marketing, owner_approval, operations, decline
├── team.py       # TeamState, supervisor, the graph (InMemorySaver checkpointer)
├── app.py        # terminal app: runs the team and asks the owner yes / no
├── run_tests.py  # the five sign-off tests, automatic
└── requirements.txt
```
Also: `.env.example` (copy to `.env`), `.gitignore` (keeps `.env`, `data/` and `team.log` out of git).

## 5-8. How the team works
```
START -> supervisor --sales--------> sales ---------+
                    --marketing----> marketing -----+--> back to supervisor
                    --operations---> owner_approval -> operations / decline --> back to supervisor
                    --FINISH-------> END
```
- **Supervisor = code rules first, model for judgement.** Four rules handle the obvious cases: owner decision recorded -> FINISH; marketing done -> FINISH; sales done with no order -> FINISH; sales done with an order -> operations (via approval). The model is asked only for the open first choice (marketing, sales or operations), and a guard stops it picking operations when no order exists.
- **Sales** uses one cheap structured call to see whether the customer is ordering. If so, it asks for any missing details, or Pydantic checks the order (menu item, qty at least 1, 10-digit phone, delivery within 3 km). If not, a small agent with the three tools answers the question.
- **Owner approval:** `interrupt()` pauses the graph; `app.py` shows the order (and **BULK ORDER** for 10+ items) and resumes with `Command(resume="yes" | "no")`. Operations can never run without it.
- **Recursion limit:** `RECURSION_LIMIT = 15` in `app.py` is the fuse; `GraphRecursionError` is caught and the customer gets a polite message.
- **Logging:** every step and the supervisor's reason go to `team.log`. No keys, names, phones or messages are logged.

## Run it
```bash
cd day8
pip install -r requirements.txt
# copy .env.example to .env and put ONE key in it (never commit it): GROQ_API_KEY=...  or  GOOGLE_API_KEY=...
python app.py          # chat as a customer, or start with "Owner: ..." for a post
python run_tests.py    # the five sign-off tests
```
Approved orders go to `data/orders.csv` and invoices to `data/invoices/` (both ignored by git).

## Sign-off tests (results from my own run)
| # | Test | Expected | My result |
|---|------|----------|-----------|
| 1 | "Do you deliver?" | sales answers, FINISH, no approval | fill in |
| 2 | "I'm Ravi, 9876543210. 2 mango shakes for pickup", owner says yes | approval -> operations -> invoice, row in `data/orders.csv` | fill in |
| 3 | Same order, owner says no | decline, file unchanged | fill in |
| 4 | "Owner: write a post about mango season for our mango shake" | marketing -> draft post | fill in |
| 5 | Open `team.log` | every step + supervisor reasons | fill in |

## Break it on purpose (my 50%)
1. In `team.py`, comment out the four code rules in `supervisor()` so the model decides every time.
2. In `app.py`, set `RECURSION_LIMIT = 6`.
3. Run test 2 and read `team.log`.

What happened: fill in (does the supervisor loop? does `GraphRecursionError` fire? what does the log show?)

Restore the rules and `RECURSION_LIMIT = 15` afterwards.

## Key learnings
- Design from the owner's problems; three clear roles beat five vague ones.
- One writer per important key keeps the team from overwriting each other.
- Code rules for the obvious, the model for judgement, and a recursion limit as a safety fuse.
- A human approval step (`interrupt`) sits between "collect the order" and "save it".

## Known limits (Day 9 fixes these)
- Each message is a new request (new `thread_id`), so an order has to arrive in one message; there is no multi-turn memory yet. Day 9 adds Telegram, which gives each customer a conversation.
- Orders go to `data/orders.csv`; Google Sheets and Gmail come in the Capstone.



