# Chapter 5: Text Preprocessing - Cleaning and Structuring Your Document Text

In [Chapter 4: Document Loading](04_document_loading.md), we learned how our `bank-rag` system finds your PDF bank statements and extracts the raw text from them. That's a great start! But just like a rough draft manuscript needs editing before it's ready for printing, the raw text we extracted needs some tidying up before our AI can understand it effectively.

That's where **Text Preprocessing** comes in. It's like a meticulous editor for our digital documents.

## What Problem Does This Solve?

The text we get directly from PDFs can be a bit messy and inconsistent. It might have:

*   Capital letters used inconsistently ("Groceries" vs "groceries").
*   Punctuation marks (commas, periods, etc.) that might confuse the AI.
*   Extra formatting like bullet points (●, •).
*   Web addresses (URLs) that aren't usually relevant for answering questions about bank transactions.
*   Very long stretches of text (like entire pages) which are too big for the AI to analyze effectively at once.

If we feed this messy text directly into our system, it might struggle to find the right information or get confused by irrelevant details.

**Use Case:** Imagine one part of your statement says "Spent $50 on GROCERIES" and another says "Transaction: groceries, amount $30". If the AI only looks for exact matches, it might treat "GROCERIES" and "groceries" as different things! Preprocessing helps standardize the text (e.g., making everything lowercase) so the AI can see they are related. It also breaks down long pages into smaller, focused chunks, making it easier to pinpoint specific transaction details.

**Analogy:** Think of an editor preparing a manuscript. They don't just print the first draft. They first clean it up: correcting typos, standardizing formatting (like making all chapter titles the same style), removing distracting symbols, and maybe breaking very long chapters into smaller, more digestible sections. Our Text Preprocessor does a similar job for the text extracted from your bank documents.

## Key Concepts

Let's look at the main editing tasks our Text Preprocessor performs:

1.  **Lowercasing:**
    *   **What it is:** Converting all text to lowercase letters. "Bank Statement" becomes "bank statement".
    *   **Why:** Ensures that the same word is treated the same way, regardless of capitalization. This helps the system recognize patterns and find relevant information more reliably.

2.  **Noise Removal:**
    *   **What it is:** Getting rid of characters and elements that don't add much meaning for our specific task. This includes:
        *   **Punctuation:** Removing periods, commas, question marks, etc. (`string.punctuation`).
        *   **URLs:** Removing web addresses (`http://...`, `www...`).
        *   **Special Characters/Bullets:** Removing characters like `●`, `•`, `\n` (newline).
    *   **Why:** These elements can clutter the text and sometimes confuse the AI models. Removing them helps focus on the essential words and numbers.

3.  **Chunking:**
    *   **What it is:** Splitting the cleaned text from a large document (like a full page) into smaller, defined pieces called "chunks".
    *   **Why:** AI models often have limits on how much text they can process at once. Smaller chunks are easier to analyze and compare for relevance. It's like reading a book paragraph by paragraph instead of trying to absorb the whole chapter in one go.
    *   **Our Tool:** We use `CharacterTextSplitter` from LangChain.

4.  **Overlapping Chunks:**
    *   **What it is:** When splitting the text, we make sure each chunk shares a small amount of text with the chunk before and after it.
    *   **Why:** Imagine a sentence about an important transaction gets cut exactly in half between two chunks. Without overlap, the full context might be lost. Overlapping ensures that important information near the split point is present in *both* chunks, reducing the chance of missing something crucial.
    *   **Analogy:** When making a panorama photo, you slightly overlap each picture to ensure you can stitch them together seamlessly without losing any part of the view.

## How It's Used (Inside the Ingestion Process)

You don't usually run the Text Preprocessor directly. It's a crucial step *inside* the process of building the vector database, which we saw in [Chapter 3: Vector Store Management](03_vector_store_management.md).

Remember the `ingest` method in `src/vector_database.py`? Let's look at a simplified version highlighting where preprocessing happens:

```python
# Simplified from src/vector_database.py

# Import the TextProcessor class
from src.preprocessing import TextProcessor
# Other necessary imports...
from langchain.embeddings import SentenceTransformerEmbeddings
from langchain_chroma import Chroma
from langchain_core.documents.base import Document
from typing import List

class VectorStoreIngestor:
    # ... (__init__ method) ...

    def ingest(self, documents: List[Document]):
        # <<<<<<< STEP 1: Create the Text Processor >>>>>>>
        preprocessor = TextProcessor(chunk_size=1000, chunk_overlap=200)

        # Load the embedding model (needed for vector store)
        embedding_function = SentenceTransformerEmbeddings(
                                model_name=self.embedding_model)

        # <<<<<<< STEP 2: Clean the text in each document >>>>>>>
        # (This happens *inside* preprocess_documents)
        cleaned_docs = preprocessor.preprocess_documents(documents)

        # <<<<<<< STEP 3: Chunk the cleaned documents >>>>>>>
        # (This happens *inside* the Chroma.from_documents call,
        # or alternatively using preprocessor.chunk_text before adding)
        # For simplicity in our code, we preprocess first, then Chroma
        # likely handles splitting or expects pre-split docs depending
        # on configuration. Let's assume `preprocess_documents` gives
        # us cleaned, full documents, and we want to chunk them:

        # (Alternative step: Explicit Chunking)
        # chunked_documents = preprocessor.chunk_text(cleaned_docs)

        # STEP 4: Create the vector database with cleaned documents
        # (If not explicitly chunked before, Chroma might handle it,
        # or it works on the cleaned full docs if they are small enough,
        # but best practice is to chunk first for large docs)
        Chroma.from_documents(
            documents=cleaned_docs, # Use the cleaned documents
            embedding=embedding_function,
            persist_directory=self.persist_directory
        )
        print(f"Ingested {len(cleaned_docs)} cleaned documents...")
```

*   **Step 1:** An instance of `TextProcessor` is created. We tell it how large we want our chunks (`chunk_size=1000` characters) and how much they should overlap (`chunk_overlap=200` characters).
*   **Step 2:** The raw `documents` (loaded by the [Document Loader](04_document_loading.md)) are passed to `preprocessor.preprocess_documents`. This method cleans the text of each document (lowercase, remove noise).
*   **Step 3 (Implied/Alternative):** The cleaned documents then need to be chunked. While our `VectorStoreIngestor` code passes `cleaned_docs` directly to `Chroma.from_documents`, a robust implementation for very large documents would typically involve an explicit chunking step here using `preprocessor.chunk_text(cleaned_docs)`. Let's assume for now that `Chroma` or the downstream process handles appropriate splitting or the cleaned documents are manageable. The `TextProcessor` class *provides* the `chunk_text` method for this purpose.
*   **Step 4:** The resulting cleaned (and potentially chunked) documents are then fed into ChromaDB to create the embeddings and build the searchable vector store, as discussed in [Chapter 3: Vector Store Management](03_vector_store_management.md).

## What Happens Under the Hood?

Let's follow a piece of text through the `TextProcessor`:

1.  **Input:** A `Document` object is received, containing potentially messy text like: `● Transaction Date: 2023-10-15 \n Amount: $75.10 - See details at http://mybank.com/details \n Category: GROCERIES`.
2.  **Cleaning (`preprocess_text`):**
    *   Convert to lowercase: `● transaction date: 2023-10-15 \n amount: $75.10 - see details at http://mybank.com/details \n category: groceries`.
    *   Remove bullet `●`: ` transaction date: 2023-10-15 \n amount: $75.10 - see details at http://mybank.com/details \n category: groceries`.
    *   Remove URL: ` transaction date: 2023-10-15 \n amount: $75.10 - see details at  \n category: groceries`.
    *   Remove newline `\n` and replace with space: ` transaction date: 2023-10-15  amount: $75.10 - see details at   category: groceries`.
    *   Remove punctuation (`:`, `-`, `$`, `.`): ` transaction date 20231015  amount 7510  see details at   category groceries`.
    *   Remove extra spaces: `transaction date 20231015 amount 7510 see details at category groceries`.
3.  **Output of Cleaning:** A single string of cleaned text: `"transaction date 20231015 amount 7510 see details at category groceries"`. This cleaned text is put back into a `Document` object.
4.  **Chunking (`chunk_text` via `CharacterTextSplitter`):**
    *   If the cleaned text (from one or multiple original documents combined) is longer than the `chunk_size` (e.g., 1000 characters), the `CharacterTextSplitter` breaks it down.
    *   It creates multiple smaller `Document` objects.
    *   Each new `Document` contains a chunk of text approximately `chunk_size` long.
    *   Each chunk overlaps with the previous/next chunk by `chunk_overlap` (e.g., 200 characters) to maintain context.

Here’s a diagram showing the flow:

```mermaid
sequenceDiagram
    participant RawDoc as Raw Document (from Loader)
    participant TP as TextProcessor
    participant Cleaner as preprocess_text method
    participant Chunker as chunk_text method (using CharacterTextSplitter)
    participant OutputDocs as List of Cleaned, Chunked Documents

    RawDoc->>TP: Pass raw Document
    TP->>Cleaner: Apply text cleaning rules (lowercase, remove noise)
    Cleaner-->>TP: Return cleaned text string
    TP->>Chunker: Pass cleaned text (if long enough)
    Note right of Chunker: Split into chunks with overlap
    Chunker-->>TP: Return List of smaller Document objects
    TP-->>OutputDocs: Collect processed Documents
```

## Diving into the Code (`src/preprocessing.py`)

Let's look at the key methods in the `TextProcessor` class.

**Initialization (`__init__`)**

This sets up the desired chunk size and overlap.

```python
# Simplified from src/preprocessing.py

class TextProcessor:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        # Store the chunking parameters
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
```

*   This simply stores the numbers `1000` and `200` (or whatever values are provided when a `TextProcessor` is created) so the `chunk_text` method knows how big to make the chunks and how much they should overlap.

**Cleaning Text (`preprocess_text`)**

This method applies all the cleaning rules to a single string of text.

```python
# Simplified from src/preprocessing.py
import string
import re

class TextProcessor:
    # ... (__init__ method) ...

    def preprocess_text(self, text: str) -> str:
        """ Preprocess a single text document. """
        text = text.lower() # Make lowercase

        # Remove bullets (example)
        text = text.replace('●', '')

        # Remove URLs
        text = re.sub(r'http\S+|www\S+|https\S+', '', text)

        # Remove newlines and replace with space
        text = text.replace('\n', ' ').replace('\r', '')

        # Remove punctuation
        text = text.translate(str.maketrans('', '', string.punctuation))

        # Remove extra spaces
        text = re.sub(r'\s+', ' ', text).strip()
        return text
```

*   This function takes a `text` string as input.
*   It performs a series of `replace` or `re.sub` (regular expression substitution) operations to lowercase the text, remove specific characters (like bullets), remove patterns (like URLs and extra spaces), and remove all standard punctuation defined in Python's `string.punctuation`.
*   It returns the modified, cleaner `text` string.

**Preprocessing Documents (`preprocess_documents`)**

This method takes a list of `Document` objects (as loaded by the [Document Loader](04_document_loading.md)) and applies the `preprocess_text` cleaning function to the content of each one.

```python
# Simplified from src/preprocessing.py
from typing import List
from langchain_core.documents.base import Document

class TextProcessor:
    # ... (__init__ and preprocess_text methods) ...

    def preprocess_documents(self,
                             documents: List[Document]) -> List[Document]:
        """ Preprocess text content within a list of documents. """
        processed_docs = []
        for doc in documents:
            # Clean the text content of the current document
            cleaned_text = self.preprocess_text(doc.page_content)
            # Create a new Document with the cleaned text
            # (keeping original metadata like filename)
            processed_docs.append(Document(page_content=cleaned_text,
                                           metadata=doc.metadata))
        return processed_docs
```

*   It loops through each `doc` in the input `documents` list.
*   For each `doc`, it calls `self.preprocess_text()` on the `doc.page_content` (the actual text).
*   It creates a *new* `Document` object containing the `cleaned_text` but keeping the original `metadata` (like the source file name).
*   It collects these new, cleaned `Document` objects and returns them as a list.

**Chunking Text (`chunk_text`)**

This method takes a list of `Document` objects (presumably already cleaned) and uses `CharacterTextSplitter` to break them into smaller chunks.

```python
# Simplified from src/preprocessing.py
from langchain_text_splitters import CharacterTextSplitter

class TextProcessor:
    # ... (__init__, preprocess_text, preprocess_documents methods) ...

    def chunk_text(self, documents: List[Document]) -> List[Document]:
        """ Chunk documents into smaller parts. """
        # Create the splitter using stored parameters
        text_splitter = CharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap
        )
        # Split the documents
        chunked_documents = text_splitter.split_documents(documents)
        return chunked_documents
```

*   It creates `CharacterTextSplitter`, configuring it with the `chunk_size` and `chunk_overlap` saved during initialization.
*   It calls `text_splitter.split_documents(documents)`. This LangChain function intelligently splits the text within the documents according to the specified size and overlap rules.
*   It returns a new list containing potentially *more* `Document` objects than the input list, where each document is now a smaller chunk.

## Conclusion

Congratulations! You've reached the end of our core tutorial chapters for `bank-rag`. You've now learned about the final preparation step: **Text Preprocessing**.

You know that:

*   Raw text from PDFs needs **cleaning** (lowercase, remove punctuation/URLs/noise) and **structuring** (chunking with overlap).
*   This makes the text more **consistent** and **manageable** for the AI.
*   The `TextProcessor` class handles these tasks, often used during the **ingestion phase** before creating the vector store.
*   Cleaning improves **accuracy**, and chunking improves **efficiency** and the ability to pinpoint relevant information.

By understanding each component – from the [API Service](01_api_service.md) handling requests, to the [RAG Chain Orchestration](02_rag_chain_orchestration.md) managing the process, the [Vector Store Management](03_vector_store_management.md) enabling semantic search, the [Document Loading](04_document_loading.md) getting the raw data, and finally the **Text Preprocessing** cleaning it up – you now have a solid grasp of how `bank-rag` works under the hood!

You can now explore the code with more confidence and understand how these different parts collaborate to let you chat with your banking documents.

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)