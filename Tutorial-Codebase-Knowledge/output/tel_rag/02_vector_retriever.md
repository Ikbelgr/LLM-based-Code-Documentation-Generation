# Chapter 2: Vector Retriever - Your Meaning-Based Search Engine

Welcome to Chapter 2! In [Chapter 1: MCQ Answering Chain](01_mcq_answering_chain.md), we saw how the whole system works together like a research assistant and an expert to answer questions. We learned that a key step is finding the *right* information from our documents to give to the expert (the LLM).

But how does the system actually *find* those relevant pieces of text within potentially huge documents? Simple keyword searching might miss things if the question uses different words than the document. That's where the **Vector Retriever** comes in!

## What Problem Does it Solve? - Finding Meaning, Not Just Words

Imagine you have a massive library (our technical documents). You have a question, but you're not sure which exact page or paragraph holds the answer. Maybe your question uses words like "modify privacy settings," while the document talks about "changing the Privacy exception list configuration." A simple keyword search might fail.

The Vector Retriever solves this! It acts like a super-smart librarian who understands the *meaning* behind your question and can find book sections (text chunks) that discuss similar concepts, even if they use different words.

**Use Case Example:**

Let's stick with our example from Chapter 1:

*   **Question:** "When can the setting of the Privacy exception list be changed?"

Our goal is to find the parts of the 3GPP document that discuss *when* this list can be *modified*. The Vector Retriever's job is to search the pre-processed document chunks (we'll cover how these are made later) and return the most relevant ones.

## How Does it Work? - Vectors and Similarity

The magic behind the Vector Retriever involves two main ideas:

1.  **Vectors (Embeddings):** Think of a "vector" or "embedding" as a list of numbers that represents the *meaning* of a piece of text. During a preparation step (done by the [Vector Store Ingestor](07_vector_store_ingestor.md)), we convert all our document chunks into these numerical representations (vectors) and store them in a special database (our "meaning-based library index").
2.  **Similarity Search:** When you ask a question, the Vector Retriever first converts your question into its own vector (list of numbers). Then, it compares this question vector to all the vectors of the document chunks stored in the database. It finds the chunk vectors that are mathematically "closest" to the question vector. "Closest" here means "most similar in meaning".

It's like plotting all the text chunks and your question on a giant map based on their meaning. The Vector Retriever finds the chunks located nearest to your question on this map.

## Using the Vector Retriever in `tel-rag`

In our project, the `VectorRetrieval` class (found in `src/retrieval/storage.py`) handles this process. We saw it briefly in Chapter 1 being loaded and used within the `answer_question` function.

Let's look at how you might use it more directly, perhaps for testing or exploration (like in `src/retrieval/main.py`).

**1. Setting up the Retriever:**

```python
# File: src/retrieval/main.py (Simplified)
from retrieval.storage import VectorRetrieval

# Define where our 'meaning index' is stored
persist_directory = "chroma"
# Specify the model used to create the 'meaning vectors'
embedding_model = "all-MiniLM-L6-v2"

# Create an instance of our Vector Retriever
vr = VectorRetrieval(embedding_model, persist_directory)

print("Vector Retriever is ready!")
```

**Explanation:**

*   We import the `VectorRetrieval` class.
*   `persist_directory`: Tells the retriever where to find the pre-built vector database (the "index"). In our case, it's a folder named "chroma".
*   `embedding_model`: Specifies the name of the specific tool (a sentence transformer model) that was used to convert text into meaning vectors. We need to use the *same* model for the query as was used for the documents.
*   `vr = VectorRetrieval(...)`: Creates the retriever object, ready to load the index and perform searches.

**2. Retrieving Documents:**

```python
# File: src/retrieval/main.py (Simplified Continued)

# Our query (question)
query = "When can the setting of the Privacy exception list be changed?"

# Optional: Enrich the query with definitions (more in Chapter 3)
# enriched_query = dp.define_TA_question(query) # We'll skip enrichment here for simplicity
enriched_query = query # Use the original query for this example

# Use the retriever to find relevant documents
relevant_docs = vr.retrieve_documents(enriched_query)

# Print the found documents
print(f"Found {len(relevant_docs)} relevant chunks:")
for i, doc in enumerate(relevant_docs):
    print(f"--- Chunk {i+1} ---")
    print(doc.page_content) # 'page_content' holds the text
    print("-" * 15)

```

**Explanation:**

*   `query`: Our input question.
*   `enriched_query`: For now, we're just using the original query. Later, this might include definitions added by the [Definition Enricher (DocumentProcessor)](03_definition_enricher__documentprocessor_.md).
*   `vr.retrieve_documents(enriched_query)`: This is the core step! The retriever takes the query, converts it to a vector (behind the scenes), searches the "chroma" database, and finds the most similar text chunks.
*   `relevant_docs`: This variable now holds a list of objects, where each object represents a relevant text chunk found in the original documents.
*   `doc.page_content`: We access the actual text of each found chunk using `.page_content`.

**Example Output (might vary slightly):**

```
Vector Retriever is ready!
Found 4 relevant chunks:
--- Chunk 1 ---
[...] configuration of the Privacy exception list (i.e. list of URIs for which the user consents privacy is not required for emergency services), is only allowed when the UE is in MM-CONNECTED mode and has an active PDU Session for emergency services. [...]
---------------
--- Chunk 2 ---
[...] The UE shall be able to perform the following procedures for privacy settings management: [...] - configuration of the Privacy exception list; [...]
---------------
--- Chunk 3 ---
[...] Network entities (e.g. AMF, SMF) may use the UE's location information for network operation and optimization purposes, subject to regulatory requirements related to user privacy. [...]
---------------
--- Chunk 4 ---
[...] The Privacy exception list contains URIs for which the user provides consent that the UE location information does not need to be protected. Typically, these are URIs related to emergency services. [...]
---------------
```

Notice how the first chunk directly answers the question about *when* the configuration is allowed (during emergency services). Other chunks provide related context about the list itself. This retrieved text is exactly what the [MCQ Answering Chain](01_mcq_answering_chain.md) needs to feed to the LLM.

## Under the Hood: How `retrieve_documents` Works

Let's peek inside the `VectorRetrieval` class to understand the steps involved when you call `retrieve_documents`.

**Simplified Walkthrough:**

1.  **Load Index:** The retriever first needs to load the pre-built vector database (our "meaning index") from the disk (`persist_directory`). This database contains the vectors for all the document chunks.
2.  **Prepare Query:** It takes your input query string.
3.  **Convert Query to Vector:** Using the specified `embedding_model`, it converts your query text into its numerical vector representation (just like the document chunks were converted earlier).
4.  **Search:** It performs a similarity search within the loaded database. It compares the query vector to all the chunk vectors and identifies the ones that are mathematically closest (most similar in meaning). It often uses strategies like "Maximal Marginal Relevance" (MMR) to find results that are both relevant *and* diverse (not just slight variations of the same point).
5.  **Return Results:** It returns a list of the top matching document chunks.

**Visualizing the Flow:**

```mermaid
sequenceDiagram
    participant User as You (or MCQ Chain)
    participant VR as VectorRetrieval
    participant EM as Embedding Model
    participant VDB as Vector Database (Chroma)

    User->>+VR: retrieve_documents("When change Privacy list?")
    VR->>+VDB: Load index from disk ('chroma')
    VDB-->>-VR: Index loaded
    VR->>+EM: Convert "When change..." to vector
    EM-->>-VR: Query Vector [0.1, 0.9, ...]
    VR->>+VDB: Find chunks similar to Query Vector
    VDB-->>-VR: List of closest chunk objects
    VR-->>-User: List of relevant Document Chunks
```

**Diving into the Code (`src/retrieval/storage.py`):**

The `VectorRetrieval` class orchestrates this:

```python
# File: src/retrieval/storage.py (Simplified)

# Imports tools for embeddings and the Chroma database
from langchain_community.embeddings import SentenceTransformerEmbeddings
from langchain_chroma import Chroma

class VectorRetrieval:
    def __init__(self, embedding_model: str, persist_directory: str):
        # Store the model name and index location when creating the object
        self.persist_directory = persist_directory
        self.embedding_model = embedding_model
        print(f"VectorRetrieval initialized for index: {persist_directory}")

    def _load_from_disk(self) -> Chroma:
        # This helper function loads the actual database
        print(f"Loading embedding model: {self.embedding_model}")
        # Prepare the tool to convert text to vectors
        embedding_function = SentenceTransformerEmbeddings(
            model_name=self.embedding_model
        )
        print(f"Loading Chroma database from: {self.persist_directory}")
        # Load the Chroma database from disk using the embedding tool
        db = Chroma(
            persist_directory=self.persist_directory,
            embedding_function=embedding_function
        )
        return db

    def retrieve_documents(self, enriched_question):
        # 1. Load the database
        db = self._load_from_disk()
        # 2. Prepare the retriever for searching (using MMR strategy)
        retriever = db.as_retriever(search_type="mmr")
        print(f"Retrieving documents for query: {enriched_question[:50]}...") # Log first 50 chars
        # 3. Perform the search using the query
        results = retriever.invoke(enriched_question)
        print(f"Found {len(results)} documents.")
        # 4. Return the found documents
        return results

```

**Explanation:**

*   **`__init__`:** The constructor simply stores the name of the embedding model and the location of the Chroma database directory (`persist_directory`) for later use.
*   **`_load_from_disk`:**
    *   It creates the `embedding_function` using the specified `embedding_model`. This function knows how to turn text into vectors.
    *   It then initializes `Chroma`, telling it where to find the database files (`persist_directory`) and which `embedding_function` to use (so it can understand the stored vectors and convert incoming queries).
*   **`retrieve_documents`:**
    *   Calls `_load_from_disk` to get the ready-to-use database object (`db`).
    *   `db.as_retriever(search_type="mmr")`: Creates the actual search component. `search_type="mmr"` tells it to use Maximal Marginal Relevance, balancing relevance and diversity.
    *   `retriever.invoke(enriched_question)`: This is where the query vector is created (implicitly by Chroma using the `embedding_function`), the similarity search happens within the database, and the results are fetched.
    *   Finally, it returns the list of relevant document chunks.

## Conclusion

The **Vector Retriever** is a crucial piece of our `tel-rag` puzzle. It acts as our "meaning-based search engine," allowing us to efficiently find relevant information within large documents, even when the query uses different phrasing. By converting text to numerical vectors and performing similarity searches, it provides the necessary context for the LLM to answer questions accurately based on the source material.

We've seen how the `VectorRetrieval` class loads a pre-built index (created by the [Vector Store Ingestor](07_vector_store_ingestor.md)) and uses an embedding model to find document chunks semantically similar to our query.

Sometimes, our queries contain technical terms or acronyms. How can we make the search even better by ensuring the retriever understands these specific terms? In the next chapter, we'll explore the [Definition Enricher (DocumentProcessor)](03_definition_enricher__documentprocessor_.md), which helps clarify our queries *before* they even reach the Vector Retriever.

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)