"""
Day 5 - SecurePass AI
Install:
    pip install langchain langchain-groq langgraph chromadb langchain-huggingface sentence-transformers pandas
Set GROQ_API_KEY, then run:
    python task.py
"""
import os
import csv
import secrets
import string
from pathlib import Path

import pandas as pd
from langchain_groq import ChatGroq
from langchain_core.tools import tool
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import InMemorySaver

FAQS = [
    "A strong password should be long, unique, and difficult to guess. Prefer a long passphrase; use a mix of character types where supported.",
    "Use a different password for every account. Reusing passwords means one breached service can put other accounts at risk.",
    "Multi-factor authentication (MFA) adds another verification step in addition to a password.",
    "Phishing is a deceptive message or website that tries to trick people into revealing passwords, OTPs, or other sensitive information.",
    "Never share your password, OTP, or recovery codes with anyone, including people claiming to be support staff.",
    "A password manager stores passwords securely and can help create strong, unique passwords for different accounts.",
    "If a password is exposed, change it immediately, change it anywhere it was reused, and enable MFA where available.",
    "No password guarantees complete security. Use unique passwords, MFA, software updates, and caution with suspicious links.",
    "Password reuse is risky because attackers may try leaked credentials on other websites and services.",
    "Protect email accounts with a unique strong password, MFA, recovery options, and care when opening unexpected links.",
    "A passphrase is a longer sequence of words used as a password. Length makes it harder to guess.",
    "Do not store passwords in plain text, source code, chat logs, or CSV files."
]

def build_vector_store():
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    store = Chroma(
        collection_name="securepass_faq",
        embedding_function=embeddings,
        persist_directory="./securepass_chroma"
    )
    if store._collection.count() == 0:
        store.add_texts(FAQS, ids=[f"faq-{i}" for i in range(len(FAQS))])
    return store

vector_store = build_vector_store()

@tool
def search_faq(question: str) -> str:
    """Search the approved SecurePass password-security FAQs by meaning. Use this for password-security policy and knowledge questions."""
    docs = vector_store.similarity_search(question, k=3)
    if not docs:
        return "No relevant FAQ was found. I cannot confirm that information."
    return "\n".join(f"- {doc.page_content}" for doc in docs)

@tool
def generate_password(length: int = 16) -> str:
    """Generate a random password locally. Do not save or log the generated password. Length must be between 12 and 64."""
    if not 12 <= length <= 64:
        return "Please choose a password length between 12 and 64."
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*()-_=+"
    # Ensure each major character group is represented.
    chars = [
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.digits),
        secrets.choice("!@#$%^&*()-_=+"),
    ]
    chars += [secrets.choice(alphabet) for _ in range(length - len(chars))]
    secrets.SystemRandom().shuffle(chars)
    return "Generated password (copy it now; it is not stored): " + "".join(chars)

@tool
def check_password_strength(password: str) -> str:
    """Check password characteristics. Never store, print to logs, or remember the supplied password."""
    if not password:
        return "Please provide a password to check. Do not use a password you currently use on an important account."
    score = sum([
        len(password) >= 12,
        any(c.islower() for c in password),
        any(c.isupper() for c in password),
        any(c.isdigit() for c in password),
        any(not c.isalnum() for c in password),
    ])
    if len(password) < 8:
        level = "weak"
    elif score >= 4 and len(password) >= 12:
        level = "strong"
    elif score >= 3:
        level = "moderate"
    else:
        level = "weak"
    return f"Estimated strength: {level}. This is a basic local check, not a guarantee of security. Use a unique password and enable MFA."

@tool
def get_security_tips(account_type: str = "general") -> str:
    """Provide basic defensive password-security tips for an account type such as email, banking, college, or social media."""
    return (
        f"For your {account_type} account: use a long, unique password; enable MFA; "
        "keep recovery details current; use a password manager; and avoid unexpected links. "
        "Never share your password or OTP."
    )

SYSTEM_PROMPT = """You are SecurePass AI, a defensive password-security assistant.
Use search_faq for password-security knowledge questions and base policy answers only on its retrieved FAQ results.
If a question asks about an unknown organization, college, or employer policy, say exactly:
"I'll check with the security administrator."
If the requested fact is not in the retrieved knowledge, say:
"The answer is not available in the SecurePass knowledge base."
Use password tools for password generation, basic strength checks, and security tips.
Never ask for or store real passwords, OTPs, or recovery codes. If a user shares one, advise them to change it.
Never guarantee that an account or password is 100% secure. Give defensive guidance only.
"""

checkpointer = InMemorySaver()
llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0.2)
tools = [search_faq, generate_password, check_password_strength, get_security_tips]
agent = create_react_agent(llm, tools, prompt=SYSTEM_PROMPT, checkpointer=checkpointer)

def ask(question: str, thread_id: str = "customer-1") -> str:
    result = agent.invoke(
        {"messages": [{"role": "user", "content": question}]},
        config={"configurable": {"thread_id": thread_id}}
    )
    return result["messages"][-1].content

def run_tests(csv_path: str = "tests.csv") -> None:
    data = pd.read_csv(csv_path)
    passed = 0
    print("\n--- SecurePass Day 5 tests ---")
    for i, row in data.iterrows():
        # Fresh thread for every test, as required by the test specification.
        answer = ask(str(row["question"]), thread_id=f"test-{i}-{i+100}")
        expected = str(row["must_include"]).lower()
        ok = expected in answer.lower()
        passed += int(ok)
        print(f"{'PASS' if ok else 'FAIL'} | {row['question']}")
        print(f"Expected keyword: {expected} | Response: {answer[:220]}\n")
    rate = passed / len(data) * 100 if len(data) else 0
    print(f"Pass rate: {passed}/{len(data)} = {rate:.1f}%")
    print("Target: 80% or higher")

if __name__ == "__main__":
    if not os.getenv("GROQ_API_KEY"):
        raise EnvironmentError("Set GROQ_API_KEY before running task.py.")
    run_tests()
    print("\nInteractive example:", ask("Give me password safety tips for my email account.", "demo-customer"))
