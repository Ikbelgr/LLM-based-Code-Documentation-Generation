# Chapter 5: Document Chunker - Breaking Down the Books

Welcome to Chapter 5! In [Chapter 4: Document Loader](04_document_loader.md), we learned how to bring the entire content of our source documents (like `.docx` files) into our program. That's a great first step! However, these technical documents can often be *very* long – hundreds of pages!

Imagine trying to find a single, specific fact by giving the entire book to our [Vector Retriever](02_vector_retriever.md) or asking an LLM to read it all at once. It would be slow, inefficient, and might even overload the system. We need a way to break these long documents down into smaller, more manageable pieces.

This is where the **Document Chunker** comes in!

## What Problem Does it Solve? - Making Big Documents Bite-Sized

Think about a huge, ancient scroll containing a vast amount of information. Trying to find one specific detail by unrolling the whole thing every time would be exhausting. It's much easier if the scroll is cut into smaller, numbered pages. You can quickly find the relevant page(s) without handling the entire massive scroll.

The Document Chunker does something similar for our digital documents. It takes a large document loaded by the [Document Loader](04_document_loader.md) and cuts it into smaller, digestible "chunks" of text.

**Use Case Example:**

We've loaded a 500-page 3GPP specification document using the [Document Loader](04_document_loader.md). Before we can effectively search this document for answers using the [Vector Retriever](02_vector_retriever.md), we need to break its content down into smaller sections. The Document Chunker will turn the single large document object into a list of many smaller document objects, each containing a piece of the original text.

## How Does it Work? - The Art of Splitting Text

The Document Chunker relies on a helper called a `TextSplitter`. Here are the key ideas:

1.  **Chunk Size:** You decide roughly how long each chunk should be. This is often measured in the number of characters (letters, spaces, punctuation). For example, you might choose a chunk size of 1000 characters.
2.  **Chunk Overlap:** This is the clever part! To avoid losing the meaning or connection between sentences that might be cut off right at the end of a chunk, we make the chunks *overlap*. Imagine cutting the scroll into pages, but ensuring the last sentence of Page 1 is also the first sentence of Page 2. This overlap helps keep the context flowing across chunks. You might choose an overlap of, say, 200 characters.
3.  **(Optional) Word Boundaries:** Sometimes, simply cutting after exactly 1000 characters might chop a word in half (like "specifica|tion"). The splitter can be configured to try and make cuts at natural breaks like spaces or punctuation, ensuring words stay whole.

So, the `TextSplitter` takes the long text, slides along it, grabs a piece (`chunk_size` long), maybe adjusts the end to respect word boundaries, and then steps back a bit (`chunk_overlap`) before grabbing the next piece. The `DocumentChunker` then uses this splitter to process our loaded documents.

## Using the Document Chunker

In `tel-rag`, we first configure a `TextSplitter` and then use it to create a `DocumentChunker`. This is typically done in the main indexing script (`src/indexing/main.py`).

**1. Setting up the Splitter and Chunker:**

```python
# File: Based on src/indexing/main.py (Simplified)

# Import the necessary classes
import indexing.chunking

# Define how we want to split the text
chunk_size = 2000  # Target size for each chunk (in characters)
chunk_overlap = 200 # How many characters chunks should overlap
word_split = True   # Try to split between words? Yes!

# 1. Create the Text Splitter with our settings
text_splitter = indexing.chunking.TextSplitter(
    chunk_size=chunk_size,
    chunk_overlap=chunk_overlap,
    word_split=word_split
)

# 2. Create the Document Chunker using our splitter
document_chunker = indexing.chunking.DocumentChunker(
    text_splitter=text_splitter
)

print("Text Splitter and Document Chunker are ready!")
```

**Explanation:**

*   We import the `indexing.chunking` module which contains `TextSplitter` and `DocumentChunker`.
*   We define our desired `chunk_size`, `chunk_overlap`, and `word_split` preference.
*   We create a `TextSplitter` instance, passing in these settings.
*   We then create a `DocumentChunker` instance, telling it to use the `text_splitter` we just configured.

**2. Chunking a Document:**

Let's imagine we have a `Document` object named `long_document` that we got from the [Document Loader](04_document_loader.md).

```python
# File: Conceptual example (Requires a 'long_document' object)

# Assume 'long_document' is a Document object loaded earlier
# Example: long_document.page_content = "Very long text..."
# Example: long_document.metadata = {'source': 'data/knowledge_base/doc1.docx'}

# Use the chunker to split the document's content
list_of_chunk_docs = document_chunker.chunk_doc(long_document)

# Check how many chunks were created
print(f"The document was split into {len(list_of_chunk_docs)} chunks.")

# See what the first chunk looks like (content + source info)
if list_of_chunk_docs:
    first_chunk = list_of_chunk_docs[0]
    print("\n--- First Chunk ---")
    print(f"Source: {first_chunk.metadata.get('source')}")
    # Show first 150 chars of the chunk's content
    print(f"Content: {first_chunk.page_content[:150]}...")
```

**Explanation:**

*   `document_chunker.chunk_doc(long_document)`: This is the core step. We pass our single, large `Document` object to the chunker's `chunk_doc` method.
*   `list_of_chunk_docs`: The method returns a *list* of *new* `Document` objects. Each object in this list represents one chunk.
*   Each new chunk `Document` contains:
    *   `page_content`: The actual text slice for that chunk.
    *   `metadata`: Importantly, it copies the metadata (like the original filename `source`) from the original `long_document`. This helps us know where each chunk came from later.

**Example Input/Output:**

*   **Input `long_document.page_content`:** "This is a very long piece of text that needs to be split into smaller parts. It talks about many important concepts. The first concept is A, which relates to B. The second concept is C, which differs from A. We need to make sure the context for C is preserved even if the split happens near it. The third concept is D..." (Imagine this is 5000 characters long)
*   **Output `list_of_chunk_docs` (Conceptual, with size=150, overlap=30):**
    *   Chunk 1 `page_content`: "This is a very long piece of text that needs to be split into smaller parts. It talks about many important concepts. The first concept is A, which relates to B." (Length ~150)
    *   Chunk 2 `page_content`: "important concepts. The first concept is A, which relates to B. The second concept is C, which differs from A. We need to make sure the context for C is preserv" (Starts ~30 chars before end of Chunk 1, Length ~150)
    *   Chunk 3 `page_content`: "sure the context for C is preserved even if the split happens near it. The third concept is D..." (Starts ~30 chars before end of Chunk 2, Length ~150)
    *   ... and so on.

Notice the overlap – "important concepts..." appears in both Chunk 1 and Chunk 2. Each chunk also retains the original source metadata.

## Under the Hood: How the Splitting Happens

Let's trace what happens when you call `document_chunker.chunk_doc(long_document)`.

**Non-Code Walkthrough:**

1.  **Get Text:** The `DocumentChunker` first gets the full text content from the input `long_document` (i.e., `long_document.page_content`).
2.  **Pass to Splitter:** It hands this long text string over to the `custom_text_splitter` method of the `TextSplitter` object it holds.
3.  **Splitter Logic:** The `TextSplitter` performs its magic:
    *   It starts at the beginning of the text (index 0).
    *   It calculates a potential end point based on the `chunk_size`.
    *   If `word_split` is true, it might adjust this end point slightly backward or forward to land on a space or punctuation mark (using simple string searching or regular expressions).
    *   It slices the text from the start point to the (adjusted) end point – this is the first chunk.
    *   It adds this chunk to a list of results.
    *   It calculates the start point for the *next* chunk by moving forward from the previous start point, but then stepping back by the `chunk_overlap` amount. (Again, possibly adjusting slightly for word boundaries).
    *   It repeats this process (calculate end, slice, add chunk, calculate next start) until it has processed the entire text.
    *   It returns the list of text strings (the chunks).
4.  **Wrap Chunks:** The `DocumentChunker` receives this list of text strings back from the `TextSplitter`.
5.  **Create New Documents:** For each text string (chunk) in the list, it creates a *new* `Document` object. It puts the chunk text into the `page_content` of the new `Document` and copies the `metadata` from the original `long_document` into the `metadata` of the new `Document`.
6.  **Return List:** Finally, the `DocumentChunker` returns the list containing all these newly created, smaller `Document` objects.

**Visualizing the Flow:**

```mermaid
sequenceDiagram
    participant IDX as Indexing Script (main.py)
    participant DC as DocumentChunker
    participant TS as TextSplitter
    participant DocIn as Original Document
    participant DocOut as New Chunk Document (List)

    IDX->>+DC: chunk_doc(long_document)
    DC->>+DocIn: Get page_content
    DocIn-->>-DC: "Very long text..."
    DC->>+TS: custom_text_splitter("Very long text...")
    Note right of TS: Loops, slices text based on size/overlap/words
    TS-->>-DC: List of text chunks ["chunk1", "chunk2", ...]
    DC->>+DocIn: Get metadata {'source': 'doc1.docx'}
    DocIn-->>-DC: Metadata copied
    Note right of DC: Creates new Document for each chunk, adds metadata
    DC-->>-IDX: List of [New Doc(chunk1), New Doc(chunk2), ...]
```

**Diving into the Code (`src/indexing/chunking.py`):**

Let's look at the key classes.

*   **`TextSplitter`:** Stores settings and does the core splitting logic.

```python
# File: src/indexing/chunking.py (Simplified TextSplitter)
import re # Used for finding word boundaries

class TextSplitter:
    def __init__(self, chunk_size: int, chunk_overlap: int, word_split: bool = False):
        """Stores the chunking settings."""
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.word_split = word_split
        # A pattern to find common separators (spaces, punctuation)
        self.separators_pattern = re.compile(r'[\s,.\-!?\[\]\(\){}":;<>]+')

    def custom_text_splitter(self, text: str) -> List[str]:
        """Splits the text according to the stored settings."""
        chunks = []
        start = 0
        # Loop while there's text left to process (considering overlap)
        while start < len(text) - self.chunk_overlap:
            # Calculate potential end point
            end = min(start + self.chunk_size, len(text))

            # --- Optional: Adjust end for word boundaries ---
            if self.word_split:
                # Find the next separator *after* the potential end
                match = self.separators_pattern.search(text, end)
                if match:
                    end = match.end() # Extend chunk to end of separator
            # --- End of word boundary logic ---

            # Slice the text to get the chunk
            chunks.append(text[start:end])

            # Calculate start for the next chunk (step back by overlap)
            start = end - self.chunk_overlap

            # --- Optional: Adjust start for word boundaries ---
            if self.word_split:
                 # Find the separator just *before* the new start
                 match = self.separators_pattern.search(text, start-1)
                 if match:
                     start = match.start() + 1 # Start after the separator
            # --- End of word boundary logic ---

            if start < 0: start = 0 # Ensure start doesn't go negative

        return chunks
```

*   **`DocumentChunker`:** Uses the `TextSplitter` and wraps the results.

```python
# File: src/indexing/chunking.py (Simplified DocumentChunker)
from langchain.schema import Document # LangChain's standard Document object
from typing import List

class DocumentChunker:
    def __init__(self, text_splitter: TextSplitter):
        """Stores the TextSplitter instance to use."""
        self.text_splitter = text_splitter

    def chunk_doc(self, doc: Document) -> List[Document]:
        """Chunks a Document's content and returns a list of new Documents."""
        # 1. Get text from the original document
        original_text = doc.page_content
        # 2. Use the stored TextSplitter to split the text
        text_chunks = self.text_splitter.custom_text_splitter(original_text)

        # 3. Create a new Document for each text chunk
        chunked_docs = []
        for chunk_text in text_chunks:
            new_doc = Document(
                page_content=chunk_text,
                # 4. Copy metadata from the original document
                metadata={'source': doc.metadata.get('source', 'unknown')}
            )
            chunked_docs.append(new_doc)

        return chunked_docs
```

This structure neatly separates the logic: `TextSplitter` focuses purely on *how* to split a string, while `DocumentChunker` focuses on applying that splitting to `Document` objects and handling the metadata.

## Conclusion

The **Document Chunker** is an essential tool for working with large documents in systems like `tel-rag`. By breaking down massive texts into smaller, overlapping chunks using a configurable `TextSplitter`, it makes the information much more manageable for subsequent processing steps like searching ([Vector Retriever](02_vector_retriever.md)) and analysis. We saw how to set up the chunker with size and overlap, how to use it to split a `Document`, and how it preserves important source information (metadata) for each chunk.

Now that we have these nice, manageable chunks, are they ready to be stored and searched? Almost! Sometimes, the text within these chunks might still contain noise (like extra spaces, weird characters, or maybe even irrelevant boilerplate).

In the next chapter, we'll look at the [Chapter 6: Text Preprocessor](06_text_preprocessor.md), which helps clean up the text within our chunks before we move on to storing them.

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)