!pip install -q langchain langchain-groq langgraph chromadb \
langchain-huggingface sentence-transformers pydantic pandas

import os
import re
import secrets
import string
import pandas as pd

from typing import TypedDict, Literal

from pydantic import BaseModel, Field
from langchain_groq import ChatGroq
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

from langgraph.graph import StateGraph, START, END

# ============================================================
# 1. GROQ API CONFIGURATION
# ============================================================

from google.colab import userdata

GROQ_API_KEY = userdata.get("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise ValueError("Please add GROQ_API_KEY in Colab Secrets.")

os.environ["GROQ_API_KEY"] = GROQ_API_KEY

llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0.2
)

print("SecurePass AI initialized successfully!")

# ============================================================
# 2. KNOWLEDGE BASE - CYBERSECURITY FAQs
# ============================================================

FAQS = [
    "A strong password should be long, unique and difficult to guess.",
    "Use a different password for every online account.",
    "Multi-Factor Authentication (MFA) adds an additional verification step.",
    "Never share your password, OTP or recovery codes with anyone.",
    "A password manager securely stores and manages different passwords.",
    "Phishing messages attempt to steal passwords and sensitive information.",
    "If your password is compromised, change it immediately.",
    "Avoid using birthdays, names and common words in passwords.",
    "Enable MFA to provide an additional layer of account protection.",
    "Do not save passwords in plain text files or public spreadsheets.",
    "Keep your operating system and applications updated.",
    "No password can guarantee complete account security."
]

embeddings = HuggingFaceEmbeddings(
    model_name="sentence-transformers/all-MiniLM-L6-v2"
)

vector_store = Chroma(
    collection_name="securepass_day6_faq",
    embedding_function=embeddings,
    persist_directory="./securepass_day6_db"
)

# Add FAQs only when the collection is empty.
if vector_store._collection.count() == 0:
    vector_store.add_texts(
        texts=FAQS,
        ids=[f"faq_{i}" for i in range(len(FAQS))]
    )

print("Cybersecurity FAQ knowledge base ready!")

# ============================================================
# 3. PYDANTIC INTENT CLASSIFICATION
# ============================================================

class Intent(BaseModel):

    intent: Literal[
        "password_tools",
        "faq",
        "security_incident",
        "other"
    ] = Field(description="Detected customer request category")

    reason: str = Field(
        description="Short explanation of the classification"
    )


classifier = llm.with_structured_output(Intent)

# ============================================================
# 4. SHARED LANGGRAPH STATE
# ============================================================

class SecurePassState(TypedDict, total=False):

    user_message: str
    intent: str
    reason: str
    response: str
    tool_results: str
    security_status: str


# ============================================================
# 5. PASSWORD TOOLS
# ============================================================

def generate_password(length=16):

    if not 12 <= length <= 64:
        return "Please select a password length between 12 and 64."

    alphabet = (
        string.ascii_lowercase +
        string.ascii_uppercase +
        string.digits +
        "!@#$%^&*()-_=+"
    )

    password = [
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.digits),
        secrets.choice("!@#$%^&*()-_=+")
    ]

    password += [
        secrets.choice(alphabet)
        for _ in range(length - 4)
    ]

    secrets.SystemRandom().shuffle(password)

    return "".join(password)


def check_password_strength(password):

    score = sum([
        len(password) >= 12,
        any(c.islower() for c in password),
        any(c.isupper() for c in password),
        any(c.isdigit() for c in password),
        any(not c.isalnum() for c in password)
    ])

    if len(password) < 8:
        return "Weak"

    if score >= 4 and len(password) >= 12:
        return "Strong"

    if score >= 3:
        return "Moderate"

    return "Weak"


# ============================================================
# 6. NODE 1 - CLASSIFY USER INTENT
# ============================================================

def classify_node(state: SecurePassState):

    message = state["user_message"]

    # Classify with the structured LLM.
    result = classifier.invoke(
        [
            (
                "system",
                """You are an intent classifier for SecurePass AI.

                Choose exactly one category:

                password_tools:
                Password generation or password strength requests.

                faq:
                General password and cybersecurity knowledge questions.

                security_incident:
                Compromised accounts, stolen passwords, phishing,
                suspicious links or unauthorized access.

                other:
                Greetings and unrelated general conversation.

                Prioritize security_incident when the user reports
                a real security problem."""
            ),
            ("human", message)
        ]
    )

    print("Detected intent:", result.intent)
    print("Reason:", result.reason)

    return {
        "intent": result.intent,
        "reason": result.reason
    }


# ============================================================
# 7. NODE 2 - PASSWORD TOOLS AGENT
# ============================================================

def password_tools_node(state: SecurePassState):

    message = state["user_message"].lower()

    if "generat" in message or "create" in message:

        match = re.search(r"\b(\d{1,2})\s*(?:character|char|length)", message)

        length = int(match.group(1)) if match else 16

        password = generate_password(length)

        if password.startswith("Please select"):
            response = password
        else:
            response = (
                f"Your randomly generated {length}-character password is:\n"
                f"{password}\n\n"
                "Copy it now and save it in a trusted password manager. "
                "It is not stored by this application."
            )

    elif "strength" in message or "check" in message:

        # Never request an existing real password.
        response = (
            "For your safety, do not paste a real account password "
            "into this chatbot. You can test a dummy password using "
            "the local check_password_strength() function."
        )

    else:

        response = (
            "Use a long, unique password for every account. "
            "Enable MFA and consider using a password manager."
        )

    print("Password tools node executed.")

    return {
        "response": response,
        "tool_results": "Password tools executed"
    }


# ============================================================
# 8. NODE 3 - FAQ AGENT WITH CHROMADB
# ============================================================

def faq_node(state: SecurePassState):

    question = state["user_message"]

    docs = vector_store.similarity_search(
        question,
        k=3
    )

    context = "\n".join(
        doc.page_content for doc in docs
    )

    prompt = f"""
You are SecurePass AI FAQ Agent.

Answer the question using ONLY the retrieved knowledge below.

If the answer is not supported by the knowledge, say:
"The answer is not available in the SecurePass knowledge base."

Knowledge:
{context}

Question:
{question}

Answer:
"""

    result = llm.invoke(prompt)

    print("FAQ agent executed.")

    return {
        "response": result.content,
        "tool_results": "FAQ information retrieved from ChromaDB"
    }


# ============================================================
# 9. NODE 4 - SECURITY INCIDENT AGENT
# ============================================================

def security_incident_node(state: SecurePassState):

    message = state["user_message"]

    prompt = f"""
You are SecurePass AI Security Incident Assistant.

Provide safe, defensive cybersecurity guidance.

Handle:
- Compromised passwords
- Phishing messages
- Suspicious links
- Unauthorized account access

Never request passwords, OTPs or recovery codes.
Never suggest hacking or attacking another system.

Give practical steps such as:
1. Change the compromised password using the official website.
2. Change reused passwords on other accounts.
3. Enable MFA.
4. Review active sessions and sign out unknown devices.
5. Contact the official service provider if needed.

User situation:
{message}

Give a clear and simple response.
"""

    result = llm.invoke(prompt)

    print("Security incident node executed.")

    return {
        "response": result.content,
        "tool_results": "Security incident guidance generated",
        "security_status": "review_required"
    }


# ============================================================
# 10. NODE 5 - OTHER / GREETING
# ============================================================

def other_node(state: SecurePassState):

    message = state["user_message"].lower()

    if any(word in message for word in ["hello", "hi", "hey", "good morning"]):

        response = (
            "Hello! Welcome to SecurePass AI. "
            "I can help you generate passwords, understand "
            "cybersecurity concepts and protect your online accounts."
        )

    else:

        response = (
            "I'm SecurePass AI, your password security assistant. "
            "I can help with password protection and cybersecurity questions."
        )

    print("Other node executed without an LLM call.")

    return {
        "response": response,
        "tool_results": "Deterministic response"
    }


# ============================================================
# 11. NODE 6 - SECURITY RESPONSE REVIEW
# ============================================================

def review_security_node(state: SecurePassState):

    response = state.get("response", "")

    # Basic safety check for accidental credential disclosure.
    if re.search(r"\b(?:password|otp|recovery code)\s*[:=]\s*\S+", response, re.I):

        response = (
            "For your security, credentials must never be shared "
            "or displayed in chat. Use a trusted password manager."
        )

    response += (
        "\n\nSecurity reminder: Never share your real password, "
        "OTP or recovery codes with anyone."
    )

    print("Security response reviewed.")

    return {
        "response": response,
        "security_status": "review_completed"
    }


# ============================================================
# 12. CONDITIONAL ROUTING
# ============================================================

def route_intent(state: SecurePassState):

    return state["intent"]


# ============================================================
# 13. BUILD LANGGRAPH STATE MACHINE
# ============================================================

workflow = StateGraph(SecurePassState)

workflow.add_node("classify", classify_node)

workflow.add_node("password_tools", password_tools_node)

workflow.add_node("faq", faq_node)

workflow.add_node("security_incident", security_incident_node)

workflow.add_node("other", other_node)

workflow.add_node("review_security", review_security_node)


# Entry point
workflow.add_edge(START, "classify")


# Conditional branches
workflow.add_conditional_edges(
    "classify",
    route_intent,
    {
        "password_tools": "password_tools",
        "faq": "faq",
        "security_incident": "security_incident",
        "other": "other"
    }
)


# Post-processing
workflow.add_edge("password_tools", "review_security")
workflow.add_edge("security_incident", "review_security")

workflow.add_edge("review_security", END)

workflow.add_edge("faq", END)
workflow.add_edge("other", END)


# Compile workflow
my_graph = workflow.compile()

print("\nSecurePass LangGraph compiled successfully!")


# ============================================================
# 14. RUN SECUREPASS AI
# ============================================================

def handle(message):

    result = my_graph.invoke({
        "user_message": message
    })

    print("\nDetected Intent:", result.get("intent"))
    print("\nFinal Response:")
    print(result.get("response"))

    return result


# ============================================================
# 15. TEST CASES
# ============================================================

test_cases = [
    {
        "question": "Generate a strong 16 character password",
        "expected_intent": "password_tools"
    },
    {
        "question": "Can you check password strength?",
        "expected_intent": "password_tools"
    },
    {
        "question": "What is multi factor authentication?",
        "expected_intent": "faq"
    },
    {
        "question": "Why should I use unique passwords?",
        "expected_intent": "faq"
    },
    {
        "question": "Someone stole my password. What should I do?",
        "expected_intent": "security_incident"
    },
    {
        "question": "I clicked a suspicious phishing link",
        "expected_intent": "security_incident"
    },
    {
        "question": "Hello, good morning!",
        "expected_intent": "other"
    },
    {
        "question": "Tell me a joke",
        "expected_intent": "other"
    }
]

pd.DataFrame(test_cases).to_csv(
    "tests.csv",
    index=False
)


# ============================================================
# 16. RUN TESTS
# ============================================================

def run_tests():

    passed = 0

    print("\n========== DAY 6 TEST RESULTS ==========\n")

    for i, test in enumerate(test_cases):

        result = my_graph.invoke({
            "user_message": test["question"]
        })

        actual = result.get("intent")
        expected = test["expected_intent"]

        status = "PASS" if actual == expected else "FAIL"

        if status == "PASS":
            passed += 1

        print(f"{status} | {test['question']}")
        print("Expected:", expected)
        print("Actual:", actual)
        print("-" * 50)

    rate = (passed / len(test_cases)) * 100

    print(f"\nFinal Score: {passed}/{len(test_cases)}")
    print(f"Pass Rate: {rate:.2f}%")

    return rate


# ============================================================
# 17. SAVE SAMPLE REQUEST RECORDS
# ============================================================

sample_requests = [
    {
        "customer_name": "Ravi",
        "request_type": "password_generation",
        "account_type": "email",
        "password_length": 16,
        "intent": "password_tools",
        "review_status": "completed",
        "notes": "Generated password not stored"
    },
    {
        "customer_name": "Priya",
        "request_type": "security_faq",
        "account_type": "college_portal",
        "password_length": 0,
        "intent": "faq",
        "review_status": "completed",
        "notes": "MFA information retrieved"
    },
    {
        "customer_name": "Meena",
        "request_type": "security_incident",
        "account_type": "social_media",
        "password_length": 0,
        "intent": "security_incident",
        "review_status": "completed",
        "notes": "Compromised account guidance provided"
    }
]

pd.DataFrame(sample_requests).to_csv(
    "securepass_requests.csv",
    index=False
)


# ============================================================
# 18. GRAPH VISUALIZATION
# ============================================================

print("\n========== LANGGRAPH MERMAID ==========\n")

mermaid = my_graph.get_graph().draw_mermaid()

print(mermaid)

with open("securepass_extended_graph.mmd", "w") as file:
    file.write(mermaid)

try:
    graph_image = my_graph.get_graph().draw_mermaid_png()

    with open("securepass_extended_graph.png", "wb") as file:
        file.write(graph_image)

    print("Graph image saved successfully!")

except Exception as error:
    print("PNG export unavailable:", error)
    print("Mermaid source has been saved instead.")


# ============================================================
# 19. EXECUTION
# ============================================================

if __name__ == "__main__":

    run_tests()

    print("\n========== INTERACTIVE SECUREPASS AI ==========")

    while True:

        user_input = input("\nYou: ").strip()

        if user_input.lower() in ["exit", "quit", "stop"]:
            print("Thank you for using SecurePass AI!")
            break

        if user_input:
            handle(user_input)

