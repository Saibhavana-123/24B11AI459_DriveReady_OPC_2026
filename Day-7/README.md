# Day 7 - VS Code, hand-offs and owner approval

## Task
Move the project from Colab into VS Code, split Fresh Sip Juice Corner into two parts (Sales & Support and Operations) and put the owner's approval between them: the graph stops, waits for a yes or no, then carries on.

The menu and prices are sample data for the case study, not the real shop's data.

## Graph
```
START -> sales -> owner_approval (interrupt) --yes--> operations -> END
                                             --no---> decline    -> END
```
- **Hand-off:** `sales` writes a checked order (Pydantic `Order` + totals) into the state; `operations` only saves it.
- **Human in the loop:** `owner_approval` calls `interrupt(...)`; the program asks the owner and resumes with `Command(resume="yes" | "no")`. There is no path to `save_order` except through approval.
- **Checkpointer:** `InMemorySaver()` with one `thread_id` per order, which `interrupt()` needs.
- **Bad orders never reach the owner:** if Pydantic rejects the order (unknown item, qty below 1, bad phone, delivery over 3 km), `sales` replies to the customer and the graph ends.

## My two roles
- **Sales & Support:** talks to the customer, understands the message and prepares a checked draft order.
- **Operations:** records the order, only after the owner has approved it.

## Project folder
```
day7/
  task.py            the graph
  shop_tools.py      Order model + orders sheet (from Day 4)
  requirements.txt
  .env.example       copy to .env and add your key
  .gitignore         written BEFORE the first commit
  data/orders.csv    created on first approved order (ignored by git)
```

## Run (VS Code terminal, .venv active)
```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env            # Windows   (Mac/Linux: cp .env.example .env), then add your key
python day7/task.py               # interactive: I am the customer and the owner
python day7/task.py --checks      # automatic yes / no / donut checks with row counts
```
Keys go in a local `.env` file (see `.env.example`), never in the code or on GitHub. Approved orders are saved to `day7/data/orders.csv` (ignored by git).

## Test it like the owner
| Message | Owner says | Expected | My result |
|---------|-----------|----------|-----------|
| I'm Ravi, 9876543210. 2 mango shakes for pickup | yes | Row added to orders.csv, confirmation reply with total Rs 180 | fill in |
| I'm Sita, 9876512345. 1 orange juice for pickup | no | File unchanged, polite decline | fill in |
| 3 donuts for Anil, 9876501234, pickup | not asked | Pydantic stops it before the owner is asked | fill in |
| I'm Meena, 9988776655. 1 cold coffee delivery, 5 km | not asked | Rejected: we deliver only within 3 km | fill in |

## Break it on purpose
Run `python day7/task.py --checks --break`. This moves `save_order(...)` above `interrupt(...)` inside `owner_approval` (the code is already in `task.py`, switched on by the flag). Approve once and count the rows. (Or edit the code by hand to do the same, then move it back.)

What I saw and why: fill in

Hint: on resume, a paused node runs again from its first line, so anything before `interrupt()` can run twice. That is why saving must stay in `operations`, after the approval.
(In a test run with a stand-in model, the "yes" order was saved 3 times and the "no" order was saved twice even though the owner said no. Check whether you see the same.)

## Key learnings
- A real project is a folder: `.py` files, `.venv`, `requirements.txt`, `.env`, `.gitignore`.
- Write `.gitignore` before the first commit; `.env` and `credentials.json` must never reach GitHub.
- Split an agent only when tools, rules, permissions or a human step differ; each hand-off costs tokens.
- The hand-off should be a fixed, validated shape so the next step does not have to guess.
- `interrupt()` pauses and asks; `Command(resume=...)` continues; code before `interrupt()` must be safe to repeat.

## Before Day 8: one-line job for each role at Fresh Sip
- **Marketing (brings customers in):** drafts daily special posts and festival or seasonal offers (e.g. mango season) for the owner to approve.
- **Sales & Support (talks to them):** answers questions about prices, timings and policies and collects complete orders.
- **Operations (records and delivers):** saves approved orders and writes the invoice.
