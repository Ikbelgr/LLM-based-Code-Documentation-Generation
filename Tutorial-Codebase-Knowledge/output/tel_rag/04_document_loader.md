# Chapter 4: Document Loader - Gathering the Raw Knowledge

Welcome to Chapter 4! In [Chapter 3: Definition Enricher (DocumentProcessor)](03_definition_enricher__documentprocessor_.md), we saw how to automatically add definitions to make technical text easier to understand. That's great for clarifying things, but where does the original text come from? Before we can enrich text, search it (like with the [Vector Retriever](02_vector_retriever.md)), or even build our glossary, we first need to *get* the source documents into our program.

This is the job of the **Document Loader**.

## What Problem Does it Solve? - Reading the Source Files

Imagine you have a folder on your computer, say `data/knowledge_base/`, filled with Microsoft Word documents (`.docx` files). These documents contain all the information we want our `tel-rag` system to learn from – maybe technical manuals, specifications, or guides.

How do we get the text *out* of these separate Word files and into our Python program so we can start working with it? We can't just magically know the contents. We need a tool that can:

1.  Find all the relevant files (e.g., all `.docx` files) in a specific folder.
2.  Open each file.
3.  Read the text content from each file.
4.  Collect all that text into a format our program can use.

The **Document Loader** does exactly this! Think of it like a helpful librarian. You tell the librarian, "Go to the shelf labeled 'data/knowledge_base/' and bring me back all the books that end with '.docx'". The librarian goes, collects the books, and hands them over to you, ready to be read.

**Use Case Example:**

Our `tel-rag` system needs to learn from several 3GPP technical specification documents stored as `.docx` files in the `data/knowledge_base/` folder. The Document Loader's task is to locate these files and load their content so the rest of the system can process them.

## How Does it Work? - Finding and Reading

The process is quite straightforward:

1.  **Specify the Folder:** You tell the Document Loader *which* folder to look inside.
2.  **Find the Files:** It scans that folder and identifies all files that match a specific pattern (in our case, files ending with `.docx`).
3.  **Load Each File:** It goes through the list of found files one by one. For each file, it uses a specialized tool designed to read the content of that file type (like a tool specifically for `.docx` files).
4.  **Collect the Content:** It gathers the text content read from all the files into a list. Each item in the list usually represents one loaded document, often containing the text itself and maybe some extra information (metadata) like the original filename.

## Using the Document Loader

In our `tel-rag` project, the `DocumentLoader` class is defined in `src/indexing/loading.py`. Let's see how we might use it, similar to how it's used in the main indexing script (`src/indexing/main.py`).

**1. Setting up the Loader:**

First, you create an instance of the `DocumentLoader`, telling it where to look for the files.

```python
# File: Conceptual example based on src/indexing/main.py

# Import the loader class
import indexing.loading

# Define the path to the folder containing our Word documents
knowledge_folder = 'data/knowledge_base/'

# Create the Document Loader object
doc_loader = indexing.loading.DocumentLoader(knowledge_folder)

print("Document Loader is ready to scan:", knowledge_folder)
```

**Explanation:**

*   We import the necessary code (`indexing.loading`).
*   `knowledge_folder`: We store the path to our documents in a variable.
*   `doc_loader = DocumentLoader(knowledge_folder)`: We create the loader. When this line runs, the loader *immediately* looks inside the `data/knowledge_base/` folder and finds all the `.docx` files, storing their names internally.

**2. Loading the Documents:**

Now that the loader knows *which* files to read, we tell it to actually read them.

```python
# File: Conceptual example continued

# Call the method to load the content of the found files
print("Loading documents...")
all_documents = doc_loader.load_documents()

# Check how many documents were loaded
print(f"Successfully loaded {len(all_documents)} documents.")

# Optionally, print a snippet of the first document loaded
if all_documents:
    print("\n--- Sample Content (First 100 chars of Doc 1) ---")
    print(all_documents[0].page_content[:100] + "...")
```

**Explanation:**

*   `all_documents = doc_loader.load_documents()`: This is the main action. The loader goes through its internal list of filenames, opens each `.docx` file, reads the text, and puts the content into the `all_documents` list.
*   `len(all_documents)`: We can check how many documents were successfully read.
*   `all_documents[0].page_content`: The result (`all_documents`) is typically a list of `Document` objects. Each `Document` object has a `page_content` attribute holding the actual text read from the file. We're just showing the first 100 characters here as an example.

**Example Output:**

```
Document Loader is ready to scan: data/knowledge_base/
Loading documents...
Total documents loaded: 3  # Assuming 3 .docx files were found
Successfully loaded 3 documents.

--- Sample Content (First 100 chars of Doc 1) ---
3GPP TS 23.501 V17.4.0 (2022-03) Technical Specification Group Services and System Aspects; System ...
```

Now, the variable `all_documents` holds the raw text content from all our source `.docx` files, ready for the next steps like processing or chunking!

## Under the Hood: How `load_documents` Works

Let's peek inside the `DocumentLoader` class to see the steps involved.

**Non-Code Walkthrough:**

1.  **Initialization (`__init__`)**:
    *   When you create `DocumentLoader('data/knowledge_base/')`:
    *   It stores the path `'data/knowledge_base/'`.
    *   It immediately uses a built-in Python tool (`glob`) to find all file paths within that folder that end with `.docx`.
    *   It saves this list of file paths (e.g., `['data/knowledge_base/doc1.docx', 'data/knowledge_base/doc2.docx']`) inside the loader object.
2.  **Loading (`load_documents`)**:
    *   When you call `doc_loader.load_documents()`:
    *   It creates an empty list to store the results.
    *   It loops through each file path saved during initialization.
    *   For each file path (e.g., `'data/knowledge_base/doc1.docx'`):
        *   It uses a specialized library component (`Docx2txtLoader` from LangChain) designed to handle `.docx` files.
        *   It tells this component to load the specific file.
        *   The `Docx2txtLoader` opens the `.docx` file, extracts all the text, and returns it (usually packaged inside a `Document` object).
        *   The main `DocumentLoader` adds this loaded `Document` object to its results list.
    *   After looping through all the file paths, it returns the complete list of loaded `Document` objects.

**Visualizing the Flow:**

```mermaid
sequenceDiagram
    participant User as You (or main.py)
    participant DL as DocumentLoader
    participant FS as File System (Folder)
    participant D2T as Docx2txtLoader

    User->>+DL: Create DocumentLoader('data/knowledge_base/')
    DL->>+FS: Find all '*.docx' files in 'data/knowledge_base/'
    FS-->>-DL: List of filenames ['doc1.docx', 'doc2.docx']
    Note right of DL: Stores filenames
    User->>+DL: load_documents()
    DL->>Loop: For each filename
        DL->>+D2T: Load 'doc1.docx'
        Note right of D2T: Opens & reads doc1.docx
        D2T-->>-DL: Document object (content of doc1)
        Note right of DL: Adds doc1 content to list
        DL->>+D2T: Load 'doc2.docx'
        Note right of D2T: Opens & reads doc2.docx
        D2T-->>-DL: Document object (content of doc2)
        Note right of DL: Adds doc2 content to list
    DL-->>-User: List of [Doc1 Content, Doc2 Content]
```

**Diving into the Code (`src/indexing/loading.py`):**

Let's look at the key parts of the actual code.

*   **Initialization (`__init__` and `_get_all_docx_files`):**

```python
# File: src/indexing/loading.py (Simplified __init__)
import glob # Tool to find files matching a pattern
# Tool specifically for loading .docx files is imported later

class DocumentLoader:
    def __init__(self, folder_path: str):
        """Initializes by finding all .docx files in the folder."""
        self.folder_path = folder_path
        # Find all files ending in .docx in the specified folder
        self.filenames = glob.glob(self.folder_path + '*.docx')
        print(f"Found {len(self.filenames)} .docx files in {folder_path}")
        self.data = [] # Prepare an empty list for loaded data
```

**Explanation:**

*   `glob.glob(self.folder_path + '*.docx')`: This is the core of finding files. `glob` searches the `folder_path` for any items ending in `.docx` and returns a list of their full paths (filenames). This list is stored in `self.filenames`.

*   **Loading Documents (`load_documents`):**

```python
# File: src/indexing/loading.py (Simplified load_documents)
# (Need to import the Docx loader)
from langchain_community.document_loaders import Docx2txtLoader

class DocumentLoader: # (Continuing the class definition)
    # ... (init method from above) ...

    def load_documents(self):
        """Loads the content from each .docx file found."""
        print(f"Starting to load content from {len(self.filenames)} files...")
        # Loop through each filename found during initialization
        for filename in self.filenames:
            try:
                # Create a loader specifically for this .docx file
                loader = Docx2txtLoader(filename)
                # Load the content and add it to our data list
                # loader.load() returns a list, often with just one Document
                self.data.extend(loader.load())
            except Exception as e:
                # Handle cases where a file might be corrupted or unreadable
                print(f"Error loading {filename}: {e}")

        print(f"Total documents loaded: {len(self.data)}")
        return self.data
```

**Explanation:**

*   `for filename in self.filenames:`: The code iterates through the list of file paths found earlier.
*   `loader = Docx2txtLoader(filename)`: For each file, it creates a `Docx2txtLoader` object, telling it which specific file to focus on.
*   `self.data.extend(loader.load())`: This is where the actual reading happens. `loader.load()` opens the `.docx` file, extracts the text, and returns it as a list containing one or more `Document` objects. `extend` adds these `Document` objects to our main `self.data` list.
*   `try...except`: This is important error handling. If a specific `.docx` file is broken or can't be read, the program prints an error message and continues to the next file instead of crashing.

## Conclusion

The **Document Loader** is our starting point for getting knowledge into the `tel-rag` system. It acts as the librarian, finding all the relevant source `.docx` files in a designated folder and reading their text content. We saw how the `DocumentLoader` class uses tools like `glob` to find files and `Docx2txtLoader` to read their contents, returning a list of `Document` objects.

Now that we have the *entire* content of each document loaded, we face a new challenge. These documents can be very long! Feeding huge amounts of text directly into other components (like the [Vector Retriever](02_vector_retriever.md) or an LLM) is often inefficient and can exceed processing limits. We need to break these large documents into smaller, manageable pieces.

In the next chapter, we'll explore the tool responsible for this task: the [Document Chunker](05_document_chunker.md).

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)