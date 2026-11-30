# Day 5 - Memory and RAG: An AI Agent That Remembers and Looks Up Password Security Information

## Project: SecurePass AI – An Intelligent Password Security Assistant

## Task

Complete the SecurePass AI agent by integrating tools, conversation memory, cybersecurity knowledge, and automated tests. Also build a small RAG system over a PDF containing password-security information.

## Part 1 - `task.py` (SecurePass AI Agent)

- **Knowledge (RAG):** Store 12 password-security FAQs in a ChromaDB collection, with one security fact per chunk.

- **`search_faq` tool:** Create a semantic search tool that retrieves relevant password-security information from ChromaDB.

  Example: If the user asks, "Someone is trying to steal my login details. What should I do?", the tool should retrieve information about phishing attacks.

- **Memory:** Use LangGraph's `InMemorySaver` checkpointer to remember conversations.

  Each user should have a separate `thread_id`.

  This demonstrates that different users have separate conversation memories.

- **Security Rules in the Prompt:**
  - Answer password-security knowledge questions using the `search_faq` tool.
  - Never ask users to share their real passwords, OTPs, or recovery codes.
  - Never store actual passwords in conversation memory.
  - Never guarantee that an account is 100% secure.
  - For questions about unknown organizational or college password policies, say: "I'll check with the security administrator."
  - Provide safe and defensive cybersecurity guidance only.

- **Tests:** Create a `test.csv` file containing Day 3 questions along with additional Day 5 questions.

  Implement `run_tests()` to execute each question using a fresh thread and calculate the overall pass percentage.

  **Target pass rate: 80% or higher.**

## Part 2 - `rag_pdf.py` (RAG Over a Cybersecurity PDF)

Build a small Retrieval-Augmented Generation (RAG) system using a PDF named `Password_Security_Guide.pdf`.

**Pipeline:**

1. Read the PDF using PyMuPDF.
2. Use OCR as a fallback for scanned PDF pages.
3. Split the extracted text into chunks of 500 characters with 100 characters of overlap.
4. Generate embeddings using `all-MiniLM-L6-v2` (384 dimensions).
5. Store embeddings in a FAISS vector index.
6. Retrieve the top 3 relevant chunks for each question.
7. Send the retrieved context to a Groq LLM.
8. Generate answers using only the information available in the retrieved PDF context.
9. If the answer is not available, respond: "The answer is not available in the PDF."

## Key Learnings

1. **Conversation Memory:** Remembers previous messages using thread-based memory.
2. **Knowledge Memory:** Stores password-security information in a vector database.
3. **User Separation:** Different users have independent conversation threads.
4. **Semantic Search:** Finds information based on meaning rather than exact keywords.
5. **Embeddings:** Convert text into numerical vectors so similar meanings can be compared.
6. **Vector Database:** ChromaDB stores and retrieves relevant cybersecurity knowledge.
7. **RAG:** Retrieves relevant information, adds it to the prompt, and generates an answer.
8. **FAISS:** Helps find relevant PDF text chunks efficiently.
9. **Responsible AI:** The agent should admit when information is unavailable instead of inventing security policies.

## Before Day 6

Draw the workflow of SecurePass AI on paper.
