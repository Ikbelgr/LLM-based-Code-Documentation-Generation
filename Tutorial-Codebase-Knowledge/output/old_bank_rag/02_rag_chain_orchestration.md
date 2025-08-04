# Chapter 2: RAG Chain Orchestration - The Project's Brain

In [Chapter 1: API Service](01_api_service.md), we learned how our `bank-rag` project gets your questions through its "front door" - the API. But just receiving a question isn't enough. How does the system actually *figure out* the answer using your banking documents?

That's where the **RAG Chain Orchestration** comes in. This is the heart, or maybe the "brain," of our project. It takes the question from the API Service and manages the entire process of finding relevant information and generating a helpful answer.

## What Problem Does This Solve?

Imagine you ask: "How much did I spend on groceries last month?". The system needs to:

1.  **Find** the parts of your bank statements that talk about "groceries" and fall within "last month".
2.  **Understand** those parts and your question.
3.  **Generate** a clear answer, like "You spent $150.32 on groceries last month."

Simply feeding your question to a standard chatbot might give a generic answer or say it doesn't know. It doesn't have access to *your specific* documents. The RAG Chain solves this by combining the power of information retrieval (finding relevant document snippets) with the text generation capabilities of a large language model (LLM).

**Analogy:** Think of it like a skilled research assistant. You ask them a question. They don't just guess; they first go to your filing cabinet (your documents), pull out the relevant files (Retrieval), read through them, and *then* write up a summary answering your question based on that specific evidence (Generation).

## Key Concepts

Let's break down the parts that make up our RAG Chain:

1.  **RAG (Retrieval-Augmented Generation):**
    *   **What it is:** This is the core strategy. It means "Generation" (creating text) is "Augmented" (improved or enhanced) by first doing "Retrieval" (finding relevant information).
    *   **Analogy:** It's like taking an open-book exam. Instead of trying to memorize everything (like a standard LLM), you can look up specific facts in your textbook (your documents) before writing your answer. This makes the answer much more accurate and relevant to the provided material.

2.  **Retriever:**
    *   **What it is:** This component's job is to search through all the text chunks from your documents (which are stored in a special database called a Vector Store) and find the ones most relevant to your question.
    *   **Analogy:** This is like the librarian who, when you ask about "medieval cooking recipes," knows exactly which books and chapters contain that information. We'll learn more about how the documents get into this searchable format in [Chapter 3: Vector Store Management](03_vector_store_management.md) and [Chapter 4: Document Loading](04_document_loading.md).
    *   **Our Tool:** We use a retriever created from our ChromaDB Vector Store.

3.  **LLM (Large Language Model):**
    *   **What it is:** A powerful AI model trained on vast amounts of text data, capable of understanding language and generating human-like text.
    *   **Analogy:** This is the skilled writer or synthesizer. After the Retriever finds the relevant passages, the LLM reads them along with your original question and writes the final answer in a clear, conversational way.
    *   **Our Tool:** We use **Zephyr-7B**, accessed via Hugging Face Hub.

4.  **Prompt Template:**
    *   **What it is:** A pre-defined structure or recipe that tells the LLM *how* to use the retrieved information and the user's question to generate the answer. It usually includes placeholders for the context (retrieved text) and the question.
    *   **Analogy:** Think of a recipe card for the LLM (our chef). It says: "Take these ingredients (retrieved context), consider this request (the question), and prepare the final dish (the answer) following these instructions."

5.  **Chain (using LangChain):**
    *   **What it is:** A way to link these components (Retriever, Prompt Template, LLM) together in a sequence. LangChain is a library that makes building these sequences easier.
    *   **Analogy:** It's like an assembly line in a factory. The question comes in, goes to the Retriever station, then the results go with the question to the Prompt Template station, then to the LLM station, and finally, the finished answer comes out.

## How It Works: The Journey of a Question

When the API Service calls the `run_main` function (from `src/generating.py`) with your question, here's what happens inside the RAG Chain:

1.  **Question Received:** The `run_main` function gets your question (e.g., "How much on groceries last month?").
2.  **Retrieve Context:** The **Retriever** searches the Vector Store (managed by logic discussed in [Chapter 3: Vector Store Management](03_vector_store_management.md)) for text chunks related to "groceries" and "last month". Let's say it finds a few relevant transaction lines from your statements.
3.  **Format the Prompt:** The **Prompt Template** takes these retrieved text chunks (the context) and your original question and arranges them into a specific format. It might look something like this (simplified):
    ```
    Use the following context to answer the question:

    Context:
    - Transaction: Grocery Store XYZ, Date: 2023-10-15, Amount: $75.10
    - Transaction: SuperMart, Date: 2023-10-22, Amount: $50.22
    - Transaction: Corner Shop, Date: 2023-10-28, Amount: $25.00
    - (Other non-grocery transactions...)

    Question: How much did I spend on groceries last month?

    Answer:
    ```
4.  **Generate Answer:** This complete prompt is sent to the **LLM** (Zephyr-7B). The LLM reads the context and the question and generates the answer based *primarily* on the context provided.
5.  **Output Answer:** The LLM produces the answer (e.g., "Based on the provided transactions for last month, you spent $150.32 on groceries ($75.10 + $50.22 + $25.00).").
6.  **Return to API:** This generated answer is sent back to the API Service, which then sends it back to you.

Here's a diagram showing this flow:

```mermaid
sequenceDiagram
    participant API as API Service (main.py)
    participant RAGChain as RAG Chain (run_main)
    participant Retriever
    participant PromptTemplate as Prompt Template
    participant LLM as Zephyr-7B

    API->>RAGChain: run_main(Question: "Groceries last month?")
    RAGChain->>Retriever: Find relevant context for "Groceries last month?"
    Retriever-->>RAGChain: Context: [Transaction 1, Transaction 2, ...]
    RAGChain->>PromptTemplate: Combine Context + Question
    PromptTemplate-->>RAGChain: Formatted Prompt: "Context: [...] Question: [...] Answer:"
    RAGChain->>LLM: Send Formatted Prompt
    LLM-->>RAGChain: Generated Answer: "You spent $150.32..."
    RAGChain-->>API: Return Answer
```

## Diving into the Code (`src/generating.py`)

Let's peek at the code that sets this up.

**1. Setting up the Components (`LangChainApp.__init__`)**

When our application starts, it creates an instance of the `LangChainApp` class. The `__init__` method initializes all the key components we just discussed.

```python
# Simplified from src/generating.py

from langchain.llms import HuggingFaceEndpoint # To talk to LLMs on Hugging Face
from langchain.chat_models import ChatHuggingFace # LangChain wrapper for chat LLMs
from src.utils import get_prompt_template # To load our prompt recipe
from langchain_core.prompts import ChatPromptTemplate
from src.vector_database import VectorStoreIngestor # To interact with our doc store

class LangChainApp:
    def __init__(self, # Default settings...
                 prompt_path="prompts/naive_rag.txt",
                 model_name="HuggingFaceH4/zephyr-7b-beta",
                 persist_directory="chroma",
                 embedding_model="all-MiniLM-L6-v2"):

        # 1. Setup the LLM connection
        self.endpoint = HuggingFaceEndpoint(repo_id=model_name, # Specify Zephyr-7B
                                            # other parameters...
                                           )
        self.llm = ChatHuggingFace(llm=self.endpoint) # Make it usable by LangChain

        # 2. Load the Prompt Template from a file
        self.template = get_prompt_template(prompt_path)
        self.prompt = ChatPromptTemplate.from_template(self.template)

        # 3. Setup the Retriever from the Vector Store
        self.vsi = VectorStoreIngestor(embedding_model, # Needed for Vector Store setup
                                       model_name,
                                       persist_directory)
        self.db = self.vsi.load_from_disk() # Load the stored document data
        # Create the actual retriever component
        self.baseline_retriever = self.db.as_retriever()
        print("RAG Chain components ready!")
```

*   **LLM Setup:** It configures the connection to the Zephyr-7B model hosted on Hugging Face Hub using `HuggingFaceEndpoint`.
*   **Prompt Template:** It loads the prompt text from the specified file (`prompts/naive_rag.txt`) using a helper function from `src/utils.py`.
*   **Retriever Setup:** It initializes the `VectorStoreIngestor` (which handles the logic for our document database, see [Chapter 3: Vector Store Management](03_vector_store_management.md)) and creates a `baseline_retriever` from the loaded database. This retriever is now ready to find relevant document chunks.

**2. Defining the Chain (`LangChainApp.main`)**

This method defines the actual sequence of operations using LangChain's expressive syntax (the pipe `|` symbol acts like data flowing through steps).

```python
# Simplified from src/generating.py

from langchain_core.output_parsers import StrOutputParser # Cleans up LLM output
from langchain_core.runnables import RunnablePassthrough # Passes input along

class LangChainApp:
    # ... (init method from above) ...

    def main(self, query: str):
        # Define the sequence of operations (the "chain")
        baseline_rag_chain = (
            {
              "context": self.baseline_retriever, # 1. Retrieve context
              "question": RunnablePassthrough()    # 2. Pass original question along
            }
            | self.prompt                          # 3. Format prompt
            | self.llm                             # 4. Send to LLM
            | StrOutputParser()                    # 5. Get clean text answer
        )
        # Run the chain with the user's query
        return baseline_rag_chain.invoke(query)

```

Let's break down the chain (`baseline_rag_chain`):

*   `{"context": self.baseline_retriever, "question": RunnablePassthrough()}`: This part runs first.
    *   `self.baseline_retriever`: Takes the input `query` and fetches relevant context.
    *   `RunnablePassthrough()`: Simply takes the input `query` and passes it through unchanged.
    *   The `{...}` creates a dictionary containing both the retrieved `context` and the original `question`.
*   `| self.prompt`: This dictionary (context + question) is then piped into the `self.prompt` template, which formats it correctly.
*   `| self.llm`: The formatted prompt is sent to the `self.llm` (Zephyr-7B) for generation.
*   `| StrOutputParser()`: The LLM's response might have extra formatting; this parser cleans it up into a simple text string.
*   `baseline_rag_chain.invoke(query)`: This line actually executes the entire chain, starting with the user's `query`. The final result (the clean text answer) is returned.

**3. The Entry Point (`run_main`)**

This is a simple function that the API Service actually calls. It just creates the `LangChainApp` instance (if not already done) and calls its `main` method.

```python
# Simplified from src/generating.py

# Create the main application object (this runs once when the app starts)
langchain_app = LangChainApp()

# This function is called by the API service (Chapter 1)
def run_main(query: str):
    # Just call the main method of our LangChainApp instance
    return langchain_app.main(query)
```

## Conclusion

You've now explored the "brain" of the `bank-rag` project: the **RAG Chain Orchestration**!

You learned that:

*   It uses the **RAG** pattern: Retrieve relevant information first, *then* generate an answer.
*   It connects several key components: a **Retriever**, a **Prompt Template**, and an **LLM** (Zephyr-7B).
*   **LangChain** helps define the sequence (the "chain") these components execute in.
*   The process involves finding relevant document snippets (context), combining them with the question in a prompt, sending it to the LLM, and getting back a context-aware answer.

This orchestration is what allows `bank-rag` to answer questions based *specifically* on the content of your documents. But how does the Retriever know where to look for information? How are the documents stored and made searchable?

Let's dive into that next!

**Next:** [Chapter 3: Vector Store Management](03_vector_store_management.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)