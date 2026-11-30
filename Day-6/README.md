# Day 6: Workflows, Intent Routing & LangGraph State Machines

Welcome to my **Day 6** learning log! Today, I explored how to transform a single AI assistant into a modular cybersecurity agent using **LangGraph workflows, intent routing, and state machines**.

Instead of allowing one agent to handle every request, I designed a workflow that identifies user intentions and routes requests to specialized agents for password management, security knowledge, and cybersecurity support.


## 🎯 What I Built & Explored

- **Domain:** *SecurePass AI – Intelligent Password Security Assistant*.
- **Tools & Tech:** LangGraph (`StateGraph`, `TypedDict`), LangChain, Pydantic, `ChatGroq` (`openai/gpt-oss-20b`), ChromaDB, and Mermaid graph visualization.
- **Key Objectives:**
  - Build a baseline Python intent router (`handle`) using Pydantic structured output.
  - Implement intent routing using a LangGraph state machine with conditional branching.
  - Create specialized agents for password operations and cybersecurity FAQs.
  - Develop a dedicated security-incident branch for compromised passwords and phishing-related concerns.
  - Add a zero-cost deterministic shortcut node for greetings and general conversations.
  - Ensure each specialist agent has access only to the tools it needs.
  - Test the workflow against realistic cybersecurity questions and edge cases.
  - Build an extended workflow with four intents: `password_tools`, `faq`, `security_incident`, and `other`.


## 💡 Key Lessons & Architectural Takeaways

### 1. Why LangGraph Instead of Monolithic Agents?

When a single AI agent handles every cybersecurity request, several problems can occur:

- It may select an inappropriate tool for a simple question.
- It may confuse password-generation requests with password-security questions.
- Too many tool definitions can increase prompt complexity.
- Complex workflows become difficult to manage and debug.

LangGraph solves these problems by organizing the application into **nodes** (individual actions) and **edges** (connections between actions).

Each request follows a specific path based on its detected intent.

### 2. Intent Routing and Separation of Powers

I designed four specialized branches for SecurePass AI:

- **`password_tools`:** Handles password generation, password-strength checking, and security-tip requests.
- **`faq`:** Answers password-security knowledge questions using the `search_faq` tool and ChromaDB knowledge base.
- **`security_incident`:** Provides defensive guidance for compromised passwords, phishing attempts, and suspicious account activity.
- **`other`:** Handles greetings and unrelated general conversations without unnecessary LLM tool execution where possible.

This separation ensures that each agent performs only its assigned responsibilities.

### 3. Managing Shared State with LangGraph

Using `TypedDict`, I explored how to maintain shared information between different workflow nodes.

The state can contain:

- `user_message`: Original user question.
- `intent`: Classified user intention.
- `response`: Final assistant response.
- `tool_results`: Results returned by the selected tools.
- `security_status`: Security-related status when applicable.

The shared state allows information to move between nodes without repeatedly passing unrelated data.

### 4. Visualizing the Graph

Using LangGraph's Mermaid graph visualization, I explored how to represent the complete workflow.

The graph contains:

- START node to receive the user request.
- Intent classification node.
- Conditional routing based on the detected intention.
- Specialized password, FAQ, and security-incident nodes.
- Other node for greetings and general questions.
- END node to return the final response.

Example graph files:

- `securepass_router_graph.png` — Core four-branch routing workflow.
- `securepass_extended_graph.png` — Extended cybersecurity workflow with additional validation and review steps.

### 5. Testing Real-World Cybersecurity Questions

I designed test scenarios to verify whether SecurePass AI correctly identifies different user intentions.

Example scenarios:

- *"Generate a strong 16-character password."* ➔ Routed to `password_tools`.
- *"How can I check whether my password is strong?"* ➔ Routed to `password_tools`.
- *"What is multi-factor authentication?"* ➔ Routed to `faq`.
- *"Someone has stolen my password. What should I do?"* ➔ Routed to `security_incident`.
- *"I clicked a suspicious email link."* ➔ Routed to `security_incident`.
- *"What is a password manager?"* ➔ Routed to `faq`.
- *"Good morning!"* ➔ Routed directly to `other`.

The objective is to ensure that each request reaches the correct specialist node and receives an appropriate response.

### 6. Security and Responsible AI

SecurePass AI follows important cybersecurity safety practices:

- Never request users' actual passwords, OTPs, or recovery codes.
- Never store sensitive passwords in CSV files or logs.
- Recommend unique passwords for different accounts.
- Encourage Multi-Factor Authentication (MFA).
- Provide defensive cybersecurity recommendations.
- Avoid guaranteeing complete account security.


## 📁 Files in This Module

| **File** | **Description** |
|---|---|
| `task.ipynb` | Day 6 notebook covering intent classification, LangGraph state machines, specialist agents, and workflow testing. |
| `securepass_router_graph.png` | Visual Mermaid diagram of the four-branch intent-routing workflow. |
| `securepass_extended_graph.png` | Extended workflow diagram with additional security validation and review steps. |
| `securepass_requests.csv` | Local CSV containing sample password-security request records without actual passwords. |
| `tests.csv` | Test dataset containing cybersecurity questions and expected routing or response keywords. |
| `README.md` | Learning notes and architectural explanation of the Day 6 implementation. |

## 🚀 How to Run

### In Google Colab

1. Upload `task.ipynb` to Google Colab.
2. Open the **Secrets (🔑)** panel on the left.
3. Add `GROQ_API_KEY` and enable **Notebook access**.
4. Install the required dependencies:

```python
!pip install -q langchain langchain-groq langgraph chromadb pydantic sentence-transformers langchain-huggingface
```

5. Run all notebook cells using `Ctrl + F9`.
6. Test the different cybersecurity requests.
7. Observe how LangGraph routes each request to its appropriate specialist agent.
8. View the Mermaid workflow diagrams and inspect the execution results.

### Running Locally

```bash
# 1. Install dependencies
pip install langchain langchain-groq langgraph chromadb pydantic sentence-transformers langchain-huggingface python-dotenv ipython

# 2. Configure your Groq API key
# Add GROQ_API_KEY to your .env file

# 3. Launch the notebook
jupyter notebook DAY6/task.ipynb
```
