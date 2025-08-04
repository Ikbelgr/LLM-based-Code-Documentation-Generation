# Chapter 3: Definition Enricher (DocumentProcessor) - Your Automatic Glossary Assistant

Hi there! Welcome to Chapter 3 of our `tel-rag` tutorial. In [Chapter 2: Vector Retriever](02_vector_retriever.md), we learned how our system finds relevant document chunks based on the *meaning* of our questions. That's pretty smart!

But what if our questions, or even the documents themselves, use specific jargon, acronyms, or technical terms? Think about telecommunications – it's full of terms like "UE", "AMF", "PDU Session", etc. If the system doesn't know what these mean, the search might not be as effective, or the final answer from the LLM might be harder to understand.

This is where the **Definition Enricher (DocumentProcessor)** comes in. It acts like a helpful assistant who automatically looks up and adds definitions for these special terms.

## What Problem Does it Solve? - Decoding the Jargon

Imagine you ask a question like:

*   "What is the role of the **AMF** during **UE** registration?"

Or you find a document snippet that says:

*   "The **UE** sends a registration request to the **AMF**."

Someone new to this field might ask: "What's a 'UE'? What's an 'AMF'?" Constantly stopping to look these up is slow and tedious.

The Definition Enricher solves this by automatically adding the definitions right into the text. It makes the text self-contained and easier for both the system (especially the [Vector Retriever](02_vector_retriever.md) and the LLM) and humans to understand.

**Use Case Example:**

We want to process the question: "When can the setting of the Privacy exception list be changed?"

Let's assume our glossary knows that "Privacy exception list" is a specific technical term. The Definition Enricher will read the question, spot this term, and add its definition, maybe transforming the input like this:

*   **Original Question:** "When can the setting of the Privacy exception list be changed?"
*   **Enriched Question (Conceptual):** "When can the setting of the Privacy exception list be changed?\n\nTerms and Definitions:\nPrivacy exception list: A list of URIs for which user consent for location privacy is not required (e.g., for emergency services)."

This enriched version gives the [Vector Retriever](02_vector_retriever.md) and the final LLM more context to work with.

## How Does it Work? - The Glossary Lookup

Think of the Definition Enricher like this:

1.  **Load the Glossary:** First, it reads a special file (like a Word document or a simple list) that contains known terms/abbreviations and their definitions. This is our master glossary.
2.  **Scan the Text:** It then takes an input text (like our question or a document chunk).
3.  **Find Matches:** It carefully scans the text, looking for any words or phrases that exactly match the terms or abbreviations listed in the glossary.
4.  **Append Definitions:** If it finds any matches, it neatly appends a list of these terms/abbreviations and their definitions to the original text.

It's like having an automated process that adds footnotes or a mini-glossary relevant *only* to the specific text being processed.

## Using the Definition Enricher (`DocumentProcessor`)

In `tel-rag`, this functionality is handled by the `DocumentProcessor` class found in `src/indexing/enrich.py`. We saw it used briefly in Chapter 1 inside the `answer_question` function. Let's see how to use it directly.

**1. Setting up the Enricher:**

You need to tell the `DocumentProcessor` where to find the glossary file.

```python
# File: (Conceptual Example based on src/indexing/main.py)
import indexing.enrich # Import the necessary module

# Specify the path to our vocabulary file
glossary_file_path = r"data/3GPP_vocabulary.docx"

# Create an instance of the DocumentProcessor
dp = indexing.enrich.DocumentProcessor(glossary_file_path)

print("Document Processor is ready with the glossary!")
```

**Explanation:**

*   We import the `DocumentProcessor` class.
*   We define the `glossary_file_path` pointing to our `.docx` file containing terms and definitions.
*   `dp = DocumentProcessor(...)`: This creates the enricher object. When this line runs, the processor immediately reads the `.docx` file and stores all the terms and definitions in memory, ready for use.

**2. Enriching Text:**

Now we can use the `dp` object to enrich text using the `define_TA_question` method (TA stands for Terms and Abbreviations).

```python
# File: (Conceptual Example continued)

# Our query with potential jargon
query = "Explain the role of the UE and AMF."

# Use the processor to add definitions
enriched_query = dp.define_TA_question(query)

# Print the original and enriched query
print("--- Original Query ---")
print(query)
print("\n--- Enriched Query ---")
print(enriched_query)
```

**Explanation:**

*   `query`: Our sample text containing "UE" and "AMF".
*   `dp.define_TA_question(query)`: This is the core method call. It takes the `query` string, scans it for terms and abbreviations defined in the glossary loaded earlier, and returns a *new* string with the definitions appended.
*   `enriched_query`: This variable holds the result.

**Example Output:**

```text
--- Original Query ---
Explain the role of the UE and AMF.

--- Enriched Query ---
Explain the role of the UE and AMF.

Terms and Definitions:

Abbreviations:
AMF: Access and Mobility Management Function
UE: User Equipment
```

Look at that! The original question is still there, but now it's followed by clearly labeled definitions for "AMF" and "UE" that were found in the text and looked up in the glossary. This enriched text is much clearer.

## Under the Hood: How Does it Find and Add Definitions?

Let's peek behind the curtain to see the main steps `DocumentProcessor` takes when you call `define_TA_question`.

**Non-Code Walkthrough:**

1.  **Initialization (`__init__`)**: When you create the `DocumentProcessor`, it immediately reads the specified `.docx` glossary file (`_read_docx`). It parses this file, separating entries into "Terms" and "Abbreviations" and storing them internally (like in Python dictionaries).
2.  **Receive Text (`define_TA_question`)**: The method receives the input text (e.g., your question).
3.  **Find Terms (`_find_and_filter_terms`)**: It scans the input text specifically for matches against the stored "Terms". It handles things cleverly, like ignoring case (so "privacy exception list" matches "Privacy exception list") and prioritizing longer matches if terms overlap (e.g., if "list" and "exception list" are both terms, it prefers "exception list").
4.  **Find Abbreviations (`_find_and_filter_abbreviations`)**: It performs a similar scan, but this time for "Abbreviations". This check is usually case-sensitive (so "UE" matches but "ue" might not, depending on the glossary). It also handles overlaps.
5.  **Format Definitions**: It takes the definitions found for terms and abbreviations and formats them into readable strings (e.g., "UE: User Equipment").
6.  **Combine**: It constructs the final string by taking the original input text and appending the formatted lists of term definitions and abbreviation definitions.
7.  **Return**: It returns the complete, enriched string.

**Visualizing the Flow:**

Here's a simple diagram showing the process:

```mermaid
sequenceDiagram
    participant User as You (or Code)
    participant DP as DocumentProcessor
    participant GF as Glossary File (.docx)

    User->>+DP: Create DocumentProcessor('glossary.docx')
    DP->>+GF: Read terms & definitions
    GF-->>-DP: Glossary loaded
    User->>+DP: define_TA_question("What is UE?")
    Note right of DP: Scans "What is UE?"
    Note right of DP: Finds 'UE' in Abbreviations
    DP-->>-User: "What is UE?\n\nAbbreviations:\nUE: User Equipment"
```

**Diving into the Code (`src/indexing/enrich.py`):**

Let's look at simplified parts of the actual code.

*   **Initialization and Reading the Glossary:**

```python
# File: src/indexing/enrich.py (Simplified __init__ and _read_docx)
from typing import Tuple, Dict, List
from docx import Document as DocxDocument # Tool to read .docx files

class DocumentProcessor:
    def __init__(self, file_path: str):
        self.file_path = file_path
        # Immediately read the docx file when the object is created
        self.terms_definitions, self.abbreviations_definitions = self._read_docx()
        print(f"Loaded {len(self.terms_definitions)} terms and {len(self.abbreviations_definitions)} abbreviations.")

    def _read_docx(self) -> Tuple[Dict[str, str], Dict[str, str]]:
        """Reads a .docx file and extracts terms and abbreviations."""
        doc = DocxDocument(self.file_path)
        terms = {}
        abbreviations = {}
        # ... (logic to loop through paragraphs) ...
        # Example: If a line looks like 'Term: Definition'
        #   terms[Term] = Definition
        # Example: If a line looks like 'Abbr    Definition'
        #   abbreviations[Abbr] = Definition
        # ... (end of logic) ...
        return terms, abbreviations # Return the loaded dictionaries
```

*   **Finding Terms (Conceptual):**

```python
# File: src/indexing/enrich.py (Simplified _find_and_filter_terms logic)

    def _find_and_filter_terms(self, sentence: str) -> Dict[str, str]:
        """Finds terms from the glossary in the sentence (case-insensitive)."""
        found_terms = {}
        lowercase_sentence = sentence.lower() # Prepare for case-insensitive match
        for term, definition in self.terms_definitions.items():
            if term.lower() in lowercase_sentence:
                found_terms[term] = definition
        # ... (logic to handle overlapping terms, keeping the longest) ...
        return found_terms # Return dictionary of {Term: Definition}
```

*   **Putting it Together (`define_TA_question`):**

```python
# File: src/indexing/enrich.py (Simplified define_TA_question)

    def define_TA_question(self, sentence: str) -> str:
        """Adds definitions for terms/abbreviations found in the sentence."""
        # 1. Find matching terms and their definitions
        matched_terms = self._find_and_filter_terms(sentence)
        # 2. Find matching abbreviations and their definitions
        matched_abbreviations = self._find_and_filter_abbreviations(sentence)

        # 3. Format the found definitions into strings
        formatted_terms = [f"{term}: {definition}"
                           for term, definition in matched_terms.items()]
        formatted_abbreviations = [f"{abbr}: {definition}"
                                   for abbr, definition in matched_abbreviations.items()]

        # 4. Combine original sentence with formatted definitions
        terms_section = '\n'.join(formatted_terms)
        abbrs_section = '\n'.join(formatted_abbreviations)
        enriched_text = f"""{sentence}\n
Terms and Definitions:\n{terms_section}\n
Abbreviations:\n{abbrs_section}\n"""

        return enriched_text
```

This `define_TA_question` method orchestrates the process: it calls the helper functions to find terms and abbreviations, formats their definitions nicely, and then appends them to the original sentence.

## Conclusion

The **Definition Enricher (DocumentProcessor)** plays a vital role in making technical text understandable. By automatically looking up terms and abbreviations from a pre-defined glossary and appending their definitions, it clarifies the input for both subsequent processing steps (like the [Vector Retriever](02_vector_retriever.md)) and the final LLM. This leads to more accurate information retrieval and clearer answers.

We've seen how it reads a glossary file and uses the `define_TA_question` method to enrich text with relevant definitions. This enrichment happens both for the user's questions (as seen in the [MCQ Answering Chain](01_mcq_answering_chain.md)) and potentially for the document chunks themselves before they are stored (as hinted in `src/indexing/main.py`).

But where do these documents and the glossary file come from in the first place? How do we load them into our system? In the next chapter, we'll look at the component responsible for reading the initial source documents: the [Document Loader](04_document_loader.md).

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)