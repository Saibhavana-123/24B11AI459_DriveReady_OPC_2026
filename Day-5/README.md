# Day 5 - Memory and RAG: an agent that remembers and looks things up

## Task
Finish the complete single Fresh Sip agent: tools + memory + knowledge + tests. Also build a small RAG system over a PDF.

## Part 1 - task.py (Fresh Sip agent)
- **Knowledge (RAG):** 16 shop FAQs stored in a ChromaDB collection, one fact per chunk.
- **`search_faq` tool:** searches by meaning, so "Can you send a juice to my house?" finds the delivery fact.
- **Memory:** `InMemorySaver` checkpointer, one `thread_id` per customer. A second thread does not know the first customer's name.
- **Rules in the prompt:** answer policy questions only from `search_faq`; otherwise say "I'll check with the owner."
- **Tools reused from Day 4:** `get_price`, `is_open`, `log_order` (in `shop_tools.py`, with the Pydantic `Order` check and `orders.csv` / Google Sheets).
- **Tests:** `test.csv` has the earlier questions plus the new FAQ ones. `run_tests()` uses a fresh thread per question, checks the answer and whether a row was saved, and prints the pass rate (target: 80% or more).

```bash
pip install -U langchain langchain-groq langchain-google-genai langgraph chromadb pydantic
export GROQ_API_KEY="your_groq_key"       # or GOOGLE_API_KEY="your_gemini_key" (Groq is used first if set)
python task.py
```

## Part 2 - rag_pdf.py (RAG over Fresh_Sip_Guide.pdf)
Pipeline: read PDF (OCR fallback for scanned pages) -> chunk (500 characters, 100 overlap) -> embed with `all-MiniLM-L6-v2` (384 dimensions) -> FAISS index -> retrieve top 3 chunks -> a model (Groq or Gemini) answers only from that context, or says "The answer is not available in the PDF."

```bash
pip install pymupdf sentence-transformers faiss-cpu numpy openai
export GROQ_API_KEY="your_groq_key"       # or GOOGLE_API_KEY="your_gemini_key"
python make_sample_pdf.py                  # creates Fresh_Sip_Guide.pdf (or use your own PDF)
python rag_pdf.py                          # or: python rag_pdf.py your_file.pdf
```

Sample questions to try:
- How much is a mango shake?
- How long does delivery take?
- What should I do if my juice spills during delivery?
- Who is the owner? (not in the PDF, so it should refuse)
- Do you serve pizza? (not in the PDF, so it should refuse)

Try the same question in two different phrasings ("Can you bring it to my house?" vs "Do you deliver?"). If one is answered and the other is "not available", you have seen how phrasing and chunking affect retrieval, which is one of RAG's limits.

## Key learnings
- Three kinds of memory: conversation (threads), customer (the sheet), knowledge (the vector database).
- Do not put everything in the prompt: search first, send only what is relevant.
- Embeddings turn text into numbers; similar meaning means nearby numbers.
- One idea per chunk, with a small overlap, keeps retrieval accurate.
- RAG = retrieve -> augment -> generate, and "not found" is an acceptable answer.

## Test results
| Run | Pass rate |
|-----|-----------|
| 1 | fill in after running |
| 2 | fill in after changing one thing |

## Before Day 6
Draw on paper the steps Fresh Sip follows for one customer request. Starter example (an order):
1. Customer sends a message (WhatsApp / chat).
2. Is the shop open? (`is_open`)
3. What do they want, and is it on the menu? (`get_price`)
4. Missing name, phone, quantity, pickup or delivery? Ask.
5. If delivery: is it within 3 km?
6. Calculate the total (item + delivery fee).
7. Save the order (`log_order`) and confirm.
8. Owner prepares the order; customer is told when it is ready.
Mark which steps are plain code, which need the LLM, and where a human (the owner) must step in.
