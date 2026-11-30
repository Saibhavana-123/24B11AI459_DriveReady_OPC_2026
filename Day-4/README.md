# Day 4: Giving LLMs Superpowers with Tools, Schemas & Sheets

Welcome to my **Day 4** learning log! Today, I explored how to transform a simple LLM chatbot into an intelligent cybersecurity assistant that can call Python functions, extract structured information using Pydantic schemas, and manage password-security requests.


## 🎯 What I Built & Explored

- **Project:** *SecurePass AI – An Intelligent Password Security Assistant*.
- **Model Used:** `openai/gpt-oss-20b` via Groq Cloud (`ChatGroq`, `temperature=0.2`).
- **Goal:** Build an intelligent password-security assistant using LangChain tools, Pydantic validation, agent execution traces, and structured request logging.

### Main Features

1. **Password Generation:** Generates strong passwords based on user requirements.
2. **Password Strength Checking:** Analyzes password characteristics and identifies weak passwords.
3. **Security Tips:** Provides recommendations to improve password safety.
4. **AI Tool Calling:** Allows the LLM to select and execute appropriate Python functions.
5. **Structured Data Extraction:** Uses Pydantic schemas to extract useful information from user requests.
6. **Request Logging:** Maintains structured records of password-security requests.


## 💡 Key Takeaways & Concepts

1. **Why Docstrings Are the Model's Manual:**
   - Using LangChain's `@tool` decorator allows Python functions to become callable tools for the LLM.
   - Clear function names, argument descriptions, and docstrings help the model understand when and how to use each tool.
   - Poor descriptions can result in incorrect tool selection or no tool calls.

2. **Pydantic Validation (`with_structured_output`):**
   - User requests may contain incomplete or informal information.
   - Pydantic models help extract and validate structured information.
   - Password-related requests can be organized into clean, typed data fields.

3. **Reading Agent Traces (`pretty_print()`):**
   - Agent execution traces help understand how the AI makes tool calls.
   - Important message types include:
     - `HumanMessage`: User's security question.
     - `AIMessage`: Agent's tool selection.
     - `ToolMessage`: Result returned by the Python function.
     - Final `AIMessage`: Assistant's response.

4. **Password Security and Safe Request Logging:**
   - Tested password generation and password-strength checking.
   - Explored security recommendations for different account types.
   - Organized customer requests into CSV records.
   - Actual passwords, OTPs, and recovery codes should never be stored in logs or spreadsheets.

5. **Responsible AI:**
   - The assistant should provide safe password-security recommendations.
   - It should never claim that a password is completely secure.
   - It should never ask users to reveal their actual passwords.


## 📁 Directory Files

| **File** | **Description** |
|---|---|
| `task.ipynb` | Complete Day 4 notebook covering AI tools, Pydantic schemas, password generation, strength checking, and agent trace analysis. |
| `securepass_requests.csv` | Local CSV containing sample password-security requests and their results. |
| `securepass_security_checks.csv` | CSV containing security-related test questions and expected responses. |


## 🚀 How to Run in Google Colab

1. Upload `task.ipynb`, `securepass_requests.csv`, and `securepass_security_checks.csv` to Google Colab.
2. Open the **Secrets (🔑)** panel on the left.
3. Add `GROQ_API_KEY` and enable **Notebook access**.
4. Install the required Python packages:

```python
!pip install -q langchain langchain-groq pydantic gspread
```

5. Run all notebook cells using `Ctrl + F9`.
6. Test password generation, password-strength checking, and security-tip tools.
7. Check the agent traces to understand how the LLM selects and executes tools.

If Google Sheets authentication is included in your notebook, authenticate your Google account when prompted and verify the logged records.


## 🔐 Security Considerations

- Never store actual passwords in CSV files or Google Sheets.
- Never share OTPs or recovery codes.
- Use secure password-generation methods.
- Avoid logging sensitive user information.
- Always validate user inputs before processing.

---




