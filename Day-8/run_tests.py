"""The five sign-off tests, automatic. Needs a real model key in .env."""
from pathlib import Path

from tools import count_rows, BASE
from team import build_team
from app import run_message

ORDER = "I'm Ravi, 9876543210. 2 mango shakes for pickup please"
results = []

def check(n: int, name: str, ok: bool, detail: str) -> None:
    results.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] Test {n}: {name}\n         {detail}")

def main() -> None:
    app = build_team()

    r = run_message(app, "Do you deliver?", owner=lambda p: "yes")
    check(1, "question -> sales answers, FINISH, no approval",
          "sales" in r.get("done", []) and not r["asked"] and not r.get("order") and bool(r.get("reply")),
          f"done={r.get('done')} asked={r['asked']} reply={r.get('reply')!r}")

    before = count_rows()
    r = run_message(app, ORDER, owner=lambda p: "yes")
    check(2, "order + owner yes -> approval -> operations -> invoice + row",
          r["asked"] and "operations" in r.get("done", []) and bool(r.get("invoice")) and count_rows() == before + 1,
          f"done={r.get('done')} rows {before} -> {count_rows()} invoice={'yes' if r.get('invoice') else 'no'}")

    before = count_rows()
    r = run_message(app, ORDER, owner=lambda p: "no")
    check(3, "same order + owner no -> decline, file unchanged",
          r["asked"] and r.get("approved") == "no" and "decline" in r.get("done", []) and count_rows() == before,
          f"done={r.get('done')} rows {before} -> {count_rows()}")

    r = run_message(app, "Owner: write a post about mango season for our mango shake", owner=lambda p: "yes")
    check(4, "owner asks for a post -> marketing drafts it",
          "marketing" in r.get("done", []) and bool(r.get("post")) and not r["asked"],
          f"done={r.get('done')} post={str(r.get('post'))[:70]!r}")

    log_file = Path(BASE / "team.log")
    text = log_file.read_text(encoding="utf-8") if log_file.exists() else ""
    check(5, "team.log shows every step + supervisor reasons",
          "supervisor next=" in text and "step=sales" in text and "step=operations" in text,
          f"{len(text.splitlines())} log lines in team.log")

    print(f"\n{sum(results)}/{len(results)} tests passed.")

if __name__ == "__main__":
    main()
