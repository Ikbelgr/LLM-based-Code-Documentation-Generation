# Chapter 1: MCQ Answering Chain

Welcome to the `tel-rag` tutorial! We're excited to guide you through building a system that can answer multiple-choice questions (MCQs) based on technical documents.

Imagine you have a complex technical manual, like those for telecommunications standards (e.g., 3GPP), and you need to answer specific MCQs about it. Reading the whole manual for every question is time-consuming and inefficient. How can we automate this?

This is where the **MCQ Answering Chain** comes in. It's the central engine of our `tel-rag` project, designed specifically to tackle this challenge. Think of it like a helpful research assistant working with an expert:

1.  **You (The User):** Give the assistant an MCQ (a question and several options).
2.  **The Research Assistant (MCQ Answering Chain):**
    *   Looks up any confusing technical terms in the question (**Enrichment**).
    *   Searches through the manual to find the most relevant paragraphs (**Retrieval**).
    *   Organizes the question, options, definitions, and relevant paragraphs into a neat report (**Formatting**).
3.  **The Expert (A Large Language Model - LLM):** Reads the report and, using *only* the information provided in that report, picks the best answer option and explains *why*.

This chapter will walk you through how this "assistant" works, step by step.

## What Problem Does it Solve?

The core problem is answering specific MCQs accurately using information scattered within large documents, without hallucinating or using outside knowledge. The MCQ Answering Chain orchestrates several components to achieve this in a reliable way.

**Use Case Example:**

Let's say we have a document about 3GPP standards, and we ask:

*   **Question:** "When can the setting of the Privacy exception list be changed?"
*   **Options:**
    1.  Never
    2.  Only during emergency services
    3.  Anytime
    4.  Only with operator permission

Our goal is to have the system find the relevant section in the 3GPP document and use *that information alone* to select the correct option (e.g., option 2) and provide a brief justification based on the text.

## How it Works: The Key Steps

The MCQ Answering Chain follows a clear process:

1.  **Input:** Takes the user's question and the multiple-choice options.
2.  **Enrich:** Sometimes, technical questions use acronyms or jargon. The chain first clarifies these terms using a predefined vocabulary (like a glossary). For example, if the question mentioned "UE", it might add "User Equipment" to make it clearer. This step uses the [Definition Enricher (DocumentProcessor)](03_definition_enricher__documentprocessor_.md).
3.  **Retrieve:** The chain then searches through a pre-processed knowledge base (our indexed documents) to find text snippets most relevant to the (enriched) question. This is like finding the right pages and paragraphs in our manual. This step uses the [Vector Retriever](02_vector_retriever.md).
4.  **Format:** It bundles the enriched question, the options, and the retrieved text snippets into a structured message (a "prompt") specifically designed for the LLM.
5.  **Generate:** Sends this prompt to an LLM. The prompt strictly instructs the LLM to answer *only* based on the provided text snippets (the "context").
6.  **Output:** The LLM analyzes the context and question, chooses the best option, and explains its reasoning.

## Using the MCQ Answering Chain

In our project, the main way to interact with this chain is through the `answer_question` function found in `src/mcq_answer/pick_option.py`.

Let's see how you'd use it with our example:

```python
# File: src/mcq_answer/pick_option.py (Simplified Usage)

# Define the question and options
query = "When can the setting of the Privacy exception list be changed?"
option1 = "Never"
option2 = "Only during emergency services"
option3 = "Anytime"
option4 = "Only with operator permission"

# Call the main function to get the answer
# (This function handles enrichment, retrieval, LLM call, etc.)
answer_output = answer_question(query, option1, option2, option3, option4)

# Print the result from the LLM
print(answer_output)
```

**Explanation:**

*   We define our `query` (the question) and the `option` variables.
*   We call the `answer_question` function, passing in the question and options. This function hides the complexity of the chain.
*   The function returns a string containing the LLM's chosen option and its explanation.

**Example Output (might vary slightly based on the LLM and context):**

```
option2: Only during emergency services
explanation: The context explicitly states that the Privacy exception list, which includes URIs for emergency services, can only be configured when emergency services are active.
```

This output clearly gives the chosen option number, the option text, and a justification derived directly from the retrieved context.

## Under the Hood: How `answer_question` Works

Let's peek inside the `answer_question` function and see the sequence of operations.

**1. Initialization:**

```python
# File: src/mcq_answer/pick_option.py

def answer_question(query, option1, option2, option3, option4):
    # Load the LLM (e.g., a local model like Phi-3)
    llm = initialize_llm()
    # Load the template for prompting the LLM
    prompt = create_prompt_template()
    # Load the component that finds relevant documents
    vr = load_vector_retrieval("all-MiniLM-L6-v2", "chroma")
    # Load the component that defines terms
    dp = load_document_processor(r"data/3GPP_vocabulary.docx")
    # ... rest of the function ...
```

*   `initialize_llm()`: Sets up the Large Language Model we'll use.
*   `create_prompt_template()`: Defines the structure of the message we'll send to the LLM.
*   `load_vector_retrieval(...)`: Initializes the [Vector Retriever](02_vector_retriever.md), which knows how to search our knowledge base. We'll cover this in Chapter 2.
*   `load_document_processor(...)`: Initializes the [Definition Enricher (DocumentProcessor)](03_definition_enricher__documentprocessor_.md), which handles term definitions. We'll cover this in Chapter 3.

**2. Enrichment and Retrieval Setup:**

```python
# File: src/mcq_answer/pick_option.py (continued)

    # Use the DocumentProcessor to add definitions to the query
    enriched_query = dp.define_TA_question(query)

    # Prepare the retriever to search the knowledge base
    db = vr._load_from_disk()
    retriever = db.as_retriever(search_type="mmr")
    # ... rest of the function ...
```

*   `dp.define_TA_question(query)`: The [Definition Enricher](03_definition_enricher__documentprocessor_.md) potentially adds definitions to our original `query`.
*   `vr._load_from_disk()`: Loads the indexed knowledge base (created by the [Vector Store Ingestor](07_vector_store_ingestor.md)).
*   `db.as_retriever(...)`: Makes the loaded knowledge base ready for searching using the [Vector Retriever](02_vector_retriever.md). `mmr` stands for "Maximal Marginal Relevance", a search strategy to get relevant *and* diverse results.

**3. Creating the Chain:**

This part uses LangChain Expression Language (LCEL), which looks a bit like using pipes (`|`) in a command line. It defines the flow of data.

```python
# File: src/mcq_answer/pick_option.py

def create_chain(llm, prompt, retriever):
    # Define the sequence: Retrieve -> Format -> LLM -> Parse Output
    return (
        {"context": retriever, "question": RunnablePassthrough()}
        | prompt
        | llm
        | StrOutputParser()
    )
```

*   `{"context": retriever, "question": RunnablePassthrough()}`: This prepares the input for the prompt. It says:
    *   Use the `retriever` to find relevant `context` based on the input question.
    *   Pass the original `question` through unchanged (`RunnablePassthrough`).
*   `| prompt`: Take the `context` and `question` and put them into the `prompt` template we defined earlier.
*   `| llm`: Send the filled-in `prompt` to the `llm`.
*   `| StrOutputParser()`: Get the LLM's response as plain text.

**4. Running the Chain:**

```python
# File: src/mcq_answer/pick_option.py (continued in answer_question)

    # Combine the chain components
    chain = create_chain(llm, prompt, retriever)

    # Format the options into a single string
    options_text = f"1){option1} 2){option2} 3){option3} 4){option4}"

    # Construct the final input for the chain
    final_input = f"the question is : {enriched_query} the options are : {options_text}"

    # Run the chain with the input
    result = chain.invoke(final_input)
    return result
```

*   `create_chain(...)`: Puts the LLM, prompt template, and retriever together.
*   `options_text`: Formats the answer choices clearly.
*   `final_input`: Creates the complete question text including the enriched query and the options.
*   `chain.invoke(final_input)`: This is where the magic happens! It executes the sequence defined in `create_chain`:
    1.  The `retriever` fetches context relevant to `final_input`.
    2.  The `prompt` template is filled with this context and the `final_input`.
    3.  The `llm` receives the prompt and generates the answer.
    4.  `StrOutputParser` ensures we get a text string back.
*   The `result` is the raw text output from the LLM.

**5. Parsing the Output (Optional but helpful):**

The LLM is asked to format its answer, but we can use code to extract the specific parts reliably.

```python
# File: src/mcq_answer/pick_option.py

import re # Used for pattern matching (regular expressions)

def get_option_and_explanation(result):
    # Patterns to find "option<number>: ..." and "explanation: ..."
    option_pattern = r'\boption\d+\s*:\s*[^:\n]+'
    explanation_pattern = r'\bexplanation\s*:\s*.+'

    # Search the LLM's result text
    answer = result.lower() # Make text lowercase for easier matching
    option = re.findall(option_pattern, answer, re.IGNORECASE)
    explanation_match = re.search(explanation_pattern, answer, re.IGNORECASE)

    # Extract the explanation text if found
    explanation = ""
    if explanation_match:
        explanation = explanation_match.group() # Get the matched text

    return option, explanation # Return the found option(s) and explanation
```

This function `get_option_and_explanation` uses regular expressions (`re`) to reliably pull out the chosen option and the explanation text from the LLM's potentially less structured output.

**Visualizing the Flow:**

Here's a simplified diagram showing how the components interact when `answer_question` is called:

```mermaid
sequenceDiagram
    participant User
    participant AQ as answer_question
    participant DP as Definition Enricher [Ch 3]
    participant VR as Vector Retriever [Ch 2]
    participant LLM

    User->>+AQ: Question & Options
    AQ->>+DP: query
    DP-->>-AQ: enriched_query
    Note right of AQ: Retriever is prepared
    AQ->>+VR: enriched_query
    VR-->>-AQ: Relevant Context
    Note right of AQ: Prompt is formatted with Context, Query, Options
    AQ->>+LLM: Formatted Prompt
    LLM-->>-AQ: Answer Text (Option + Explanation)
    AQ-->>-User: Final Answer Text
```

*(Note: This diagram simplifies the chain creation and invocation steps)*

## Conclusion

The **MCQ Answering Chain** is the heart of our `tel-rag` system. It acts like a diligent research assistant, taking an MCQ, enriching it with definitions, finding relevant context from documents using a retriever, and prompting an LLM to make a final, context-based decision. It ensures the LLM answers based *only* on the provided information, making the answers more reliable and grounded in the source documents.

We've seen how the `answer_question` function orchestrates these steps. While this chapter gave an overview, the effectiveness of the chain heavily relies on how well we can find relevant information.

In the next chapter, we'll dive deeper into a crucial component: the [Vector Retriever](02_vector_retriever.md), which is responsible for searching our knowledge base efficiently.

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)