# Chapter 4: Document Loading - Finding and Reading Your Documents

In [Chapter 3: Vector Store Management](03_vector_store_management.md), we learned how `bank-rag` creates a special, searchable index of your document information using embeddings and a vector store. But how does the system get the *actual text* from your bank statement PDFs in the first place? Where does it even look for these files?

Welcome to **Document Loading**! This component is responsible for finding your PDF files and extracting the text content from them.

## What Problem Does This Solve?

Your banking information comes in the form of PDF files. Computers can't directly "understand" a PDF like a human can; they need to extract the plain text from it. We also need a reliable way to tell our program *where* to find these PDF files.

**Use Case:** Before we can build the vector store index (the "meaning library" from Chapter 3), we first need to locate all the relevant PDF bank statements in a specific folder (`data/`) and read the text contained within each one. Document Loading handles this initial step of getting the raw data.

**Analogy:** Imagine a librarian who needs to prepare books for cataloging. First, they need to go to the correct shelf (the `data/` folder), identify all the books (PDFs) on that shelf, and then use a scanner (`PyPDFLoader`) to convert the pages of each book into digital text that the cataloging system can understand.

## Key Concepts

Let's look at the simple pieces involved:

1.  **`data/` Folder:**
    *   **What it is:** A designated directory within our project where you are expected to place all the PDF bank documents you want the system to process.
    *   **Analogy:** The specific, labeled shelf in the library reserved for "Bank Statements". The librarian knows to look *only* on this shelf.

2.  **PDF Files:**
    *   **What it is:** The standard file format for your bank statements. Document Loading specifically looks for files ending in `.pdf`.
    *   **Analogy:** The physical books on the designated library shelf.

3.  **`PyPDFLoader` (from LangChain):**
    *   **What it is:** A tool (a Python library integrated via LangChain) specifically designed to open PDF files and extract the text content from them.
    *   **Analogy:** The specialized scanner or OCR (Optical Character Recognition) machine the librarian uses. It takes a book (PDF) and outputs its text content.

4.  **`Document` Object (LangChain):**
    *   **What it is:** A standard format used by LangChain to hold the text extracted from a file. It usually contains the text content itself (`page_content`) and sometimes helpful metadata (like the source filename).
    *   **Analogy:** After scanning a book, the librarian creates a standard digital record. This record contains the full text scanned from the book (`page_content`) and notes which book it came from (`metadata`). Our system uses these standard records.

## How To Use It

You typically don't interact directly with the Document Loader every time you ask a question. It's mainly used during the initial setup phase when the system needs to build the knowledge base (the Vector Store).

Look at how it's used in `src/apis/main.py` or `src/main.py`:

1.  **Specify the Folder:** We create a `DocumentLoader` object and tell it where to look for PDFs.

    ```python
    # From src/apis/main.py or src/main.py

    from src.loading import DocumentLoader

    # Define the path to the folder containing your PDFs
    PATH = "data/"

    # Create the loader instance, pointing it to the 'data/' folder
    dl = DocumentLoader(PATH)
    ```

    *   This code creates our "librarian" (`dl`) and tells it that the "Bank Statements" shelf is located at the path `data/`.

2.  **Find the PDFs:** We ask the loader to list all the PDF files in that folder.

    ```python
    # Get a list of all PDF filenames found in the 'data/' folder
    filenames = dl.get_all_pdfs()
    # Example output for 'filenames': ['data/statement_jan.pdf', 'data/statement_feb.pdf']
    print(f"Found PDF files: {filenames}")
    ```

    *   Our librarian (`dl`) looks at the `data/` shelf and makes a list of all the book titles (PDF filenames) it finds there.

3.  **Load the Content:** We tell the loader to read the text from each of those files.

    ```python
    # Load the text content from the identified PDF files
    documents = dl.load_documents(filenames)
    # 'documents' is now a list of LangChain Document objects
    # Each Document object contains text extracted from the PDFs
    print(f"Loaded {len(documents)} document pages/sections.")
    ```

    *   The librarian (`dl`) takes the list of filenames, goes through each one, uses the scanner (`PyPDFLoader`) to read the text, and creates a standard digital record (`Document` object) for the content found in each PDF.
    *   The final `documents` variable holds a list of all these records, ready to be passed on for further processing (like in [Chapter 3: Vector Store Management](03_vector_store_management.md) and [Chapter 5: Text Preprocessing](05_text_preprocessing.md)).

## What Happens Under the Hood?

Let's follow the steps when `load_documents` is called:

1.  **Receive Filenames:** The `load_documents` function gets the list of PDF filenames found by `get_all_pdfs`.
2.  **Loop Through Files:** It goes through this list one filename at a time.
3.  **Initialize `PyPDFLoader`:** For each filename (e.g., `"data/statement_jan.pdf"`), it creates a `PyPDFLoader` instance specifically for that file.
4.  **Extract Text:** It calls the `load()` method on the `PyPDFLoader` instance. This is where `PyPDFLoader` does its work:
    *   Opens the PDF file.
    *   Goes through the PDF page by page (or however it's configured).
    *   Extracts the text content it finds.
    *   Creates one or more LangChain `Document` objects containing the extracted text and metadata (like the source filename and page number).
5.  **Collect Documents:** The `load_documents` function collects all the `Document` objects generated from the current PDF into its list.
6.  **Repeat:** It repeats steps 3-5 for the next filename in the list.
7.  **Return List:** Once all filenames have been processed, it returns the complete list of `Document` objects gathered from all the PDFs.

Here's a diagram illustrating the process:

```mermaid
sequenceDiagram
    participant UserCode as Your Code (e.g., main.py)
    participant DocLoader as DocumentLoader (loading.py)
    participant FileSystem as File System (data/ folder)
    participant PyPDFLib as PyPDFLoader Library

    UserCode->>DocLoader: Initialize with folder_path="data/"
    UserCode->>DocLoader: Call get_all_pdfs()
    DocLoader->>FileSystem: List files ending in .pdf in "data/"
    FileSystem-->>DocLoader: Return list: ["stmt1.pdf", "stmt2.pdf"]
    UserCode->>DocLoader: Call load_documents(["stmt1.pdf", "stmt2.pdf"])
    loop For each filename ("stmt1.pdf", "stmt2.pdf")
        DocLoader->>PyPDFLib: Create loader for current PDF file
        DocLoader->>PyPDFLib: Call load() method
        PyPDFLib->>FileSystem: Read the PDF file content
        FileSystem-->>PyPDFLib: PDF data
        Note right of PyPDFLib: Extracts text internally
        PyPDFLib-->>DocLoader: Return extracted text as Document objects
        DocLoader->>DocLoader: Add received Documents to list
    end
    DocLoader-->>UserCode: Return final list of all Document objects
```

## Diving into the Code (`src/loading.py`)

The logic we described lives inside the `DocumentLoader` class in `src/loading.py`.

**Initialization (`__init__`)**

This method simply stores the path to the folder where the PDFs are located.

```python
# Simplified from src/loading.py
import os
import glob
from typing import List

class DocumentLoader:
    def __init__(self, folder_path: str):
        # Store the path to the folder containing PDFs
        self.folder_path = folder_path
```

*   When you create a `DocumentLoader` like `dl = DocumentLoader("data/")`, this `__init__` method runs and saves `"data/"` into the `self.folder_path` variable so the other methods know where to look.

**Finding PDFs (`get_all_pdfs`)**

This method uses standard Python libraries (`os` and `glob`) to find all files ending with `.pdf` inside the stored folder path.

```python
# Simplified from src/loading.py

class DocumentLoader:
    # ... (__init__ method) ...

    def get_all_pdfs(self) -> List[str]:
        """
        Retrieve all PDF files from the specified folder path.
        """
        # Construct the search pattern (e.g., "data/*.pdf")
        search_pattern = os.path.join(self.folder_path, '*.pdf')
        # Use glob to find all files matching the pattern
        filenames = glob.glob(search_pattern)
        return filenames
```

*   `os.path.join(self.folder_path, '*.pdf')` creates a pattern like `data/*.pdf`. The `*` acts as a wildcard, meaning "match any characters".
*   `glob.glob(search_pattern)` searches the file system for files matching that pattern and returns a list of their names.

**Loading Documents (`load_documents`)**

This is the core method that uses `PyPDFLoader`.

```python
# Simplified from src/loading.py

from langchain_community.document_loaders.pdf import PyPDFLoader
from langchain_core.documents.base import Document

class DocumentLoader:
    # ... (__init__ and get_all_pdfs methods) ...

    def load_documents(self, filenames: List[str]) -> List[Document]:
        """
        Load text content from PDF documents using PyPDFLoader.
        """
        all_documents = [] # Start with an empty list to collect results
        for filename in filenames:
            # Create a PyPDFLoader for the current file
            loader = PyPDFLoader(filename)
            # Load the content; this returns a list of Document objects
            # (often one per page, but can vary)
            docs_from_file = loader.load()
            # Add the loaded documents to our main list
            all_documents.extend(docs_from_file)
        return all_documents # Return the combined list
```

*   It iterates through each `filename` provided.
*   `loader = PyPDFLoader(filename)` creates the specific tool to read *this* PDF.
*   `docs_from_file = loader.load()` is the command that actually triggers the text extraction. `PyPDFLoader` handles opening the file and getting the text. It returns a list of `Document` objects.
*   `all_documents.extend(docs_from_file)` adds the documents extracted from the current file to the main list `all_documents`.
*   Finally, it returns the complete list containing `Document` objects from all the processed PDFs.

## Conclusion

Great job! You've learned about **Document Loading**, the first step in getting information *out* of your files and *into* the `bank-rag` system.

You now know that:

*   It looks for PDF files specifically in the `data/` folder.
*   It uses the `PyPDFLoader` library to open PDFs and extract their text content.
*   It packages the extracted text into standard LangChain `Document` objects.
*   This provides the raw material needed for the next stages of processing.

The text extracted directly from PDFs might not be perfectly clean or ideally structured for analysis. It might contain headers, footers, or be in large, unwieldy blocks. How do we prepare this raw text for the Vector Store?

Let's find out in the next chapter!

**Next:** [Chapter 5: Text Preprocessing](05_text_preprocessing.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)