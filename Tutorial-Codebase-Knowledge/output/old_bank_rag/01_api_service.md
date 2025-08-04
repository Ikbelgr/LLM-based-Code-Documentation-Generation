# Chapter 1: API Service - Your Project's Front Door

Welcome to the `bank-rag` project! This is the first chapter in our journey to understand how you can chat with your banking documents.

Imagine you have a super-smart assistant who has read all your bank documents and can answer questions about them. But how do you actually *talk* to this assistant? You need a way to send your questions and get back answers. That's exactly what our **API Service** does!

Think of it like the front counter or a chatbot window for our `bank-rag` system. It's the public face of our project, waiting to receive your questions.

## What Problem Does This Solve?

The main problem is **communication**. We have the core logic (the "brain" that understands your documents and finds answers), but it's hidden inside the code. We need a way for the outside world (like you, or another application) to interact with this brain.

**Use Case:** You want to ask, "What was the total amount spent on groceries last month?" You need to send this question *into* the system and receive the calculated answer *back*. The API Service makes this possible.

## Key Concepts

Let's break down the tools and ideas used in our API Service:

1.  **Web Server:**
    *   **What it is:** A program that listens for incoming requests over the internet (or a local network) and sends back responses.
    *   **Analogy:** Think of a waiter in a restaurant. They wait for customers (requests), take their orders (data like your question), go to the kitchen (our RAG system), get the dish (the answer), and bring it back to the customer (response).
    *   **Our Tool:** We use **FastAPI**.

2.  **FastAPI:**
    *   **What it is:** A modern, fast (hence the name!) web framework for building APIs with Python. It makes creating web servers much easier.
    *   **Analogy:** If the web server is a waiter, FastAPI is like a well-designed restaurant kitchen and ordering system. It provides the structure and tools (like pre-written order pads, efficient kitchen stations) so the waiter can do their job quickly and correctly without building everything from scratch.

3.  **API Endpoint (`/chat/`):**
    *   **What it is:** A specific "address" or "path" on our web server that is dedicated to a particular task. When you send a request, you send it to a specific endpoint.
    *   **Analogy:** In our restaurant, `/chat/` is like the specific counter window labeled "Place Your Order Here". Other endpoints could exist for different tasks (like `/menu/` to see the menu), but for asking questions, we use `/chat/`.

4.  **HTTP Request/Response:**
    *   **What it is:** The standard way computers talk to each other over the web. A "request" is sent from the client (e.g., your web browser or another tool) to the server. The server processes it and sends back a "response".
    *   **Analogy:** It's like sending a postcard (the request) with your question written on it. The recipient (the server) reads it, writes the answer on another postcard (the response), and sends it back.

5.  **`ngrok`:**
    *   **What it is:** A tool that creates a secure tunnel from the public internet to a service running on your local machine.
    *   **Why we need it:** When you run the FastAPI server on your computer, it's usually only accessible *on your computer*. `ngrok` gives you a temporary public web address (URL) that anyone on the internet can use to reach your local server.
    *   **Analogy:** Imagine your restaurant kitchen is in your private home. `ngrok` is like setting up a special, publicly listed phone number that rings directly into your home kitchen, allowing anyone to call in their order, even though your kitchen isn't a public building.

## How To Use It (Running the Service)

You typically won't interact *directly* with the Python code of the API service as an end-user. Instead, you'll use a tool (like Microsoft Copilot Studio, as mentioned in the `README.md`) that *talks* to this service.

However, you *do* need to start the service. Following the setup instructions in the `README.md`:

1.  Make sure you've installed everything (`poetry install`) and activated the environment (`poetry shell`).
2.  Ensure your `.venv` file has your `HUGGINGFACEHUB_API_TOKEN`.
3.  Run the main API file:
    ```bash
    python src/apis/main.py
    ```

**Expected Output:**

When you run this command, you'll see output in your terminal, including lines like this:

```
INFO:     Started server process [xxxxx]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
Public URL: https://<some-random-string>.ngrok.io
```

*   The `Uvicorn running on http://127.0.0.1:8000` line tells you the server is running locally on your machine.
*   The `Public URL: https://<some-random-string>.ngrok.io` line is the special address created by `ngrok`. This is the address you (or Copilot Studio) will use to send questions *to* your running application. Remember to add `/chat/` at the end!

So, the actual endpoint you'd configure in a tool like Copilot Studio would be: `https://<some-random-string>.ngrok.io/chat/`

## What Happens Under the Hood?

Let's trace the journey of your question:

1.  **You Ask:** You type your question into a tool configured with the `ngrok` URL (e.g., Copilot Studio).
2.  **Request Sent:** The tool sends an HTTP POST request containing your question to the `ngrok` public URL (`https://<...>.ngrok.io/chat/`).
3.  **`ngrok` Forwards:** `ngrok` receives this request from the internet and forwards it through its secure tunnel to the FastAPI application running locally on your computer (at port 8000).
4.  **FastAPI Receives:** FastAPI sees the incoming request directed at the `/chat/` endpoint.
5.  **Endpoint Function Runs:** The Python function associated with `/chat/` (called `quick_response`) executes. It takes your question from the request.
6.  **Processing:** This function calls another part of our system, `run_main`, passing it your question. `run_main` is the entry point to the core logic, which we'll cover in [RAG Chain Orchestration](02_rag_chain_orchestration.md).
7.  **Answer Generated:** The RAG chain does its magic (searching documents, generating an answer) and returns the answer to the `quick_response` function.
8.  **Response Sent Back:** FastAPI packages this answer into an HTTP response and sends it back through `ngrok`.
9.  **You Get the Answer:** `ngrok` sends the response back over the internet to the tool you used, which then displays the answer to you.

Here's a simplified diagram of that flow:

```mermaid
sequenceDiagram
    participant UserTool as User Interface (e.g., Copilot Studio)
    participant Ngrok
    participant FastAPI as API Service (main.py)
    participant RAGChain as RAG Chain (run_main)

    UserTool->>Ngrok: POST /chat/ (Question: "...")
    Ngrok->>FastAPI: POST /chat/ (Question: "...")
    FastAPI->>RAGChain: run_main(Question: "...")
    RAGChain-->>FastAPI: Answer: "..."
    FastAPI-->>Ngrok: Answer: "..."
    Ngrok-->>UserTool: Answer: "..."
```

## Diving into the Code (`src/apis/main.py`)

Let's look at simplified snippets from `src/apis/main.py`.

```python
# Import necessary tools
from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn
from pyngrok import ngrok
# Import our RAG logic function
from src.generating import run_main

# Create an instance of the FastAPI application
app = FastAPI()

# ... (Middleware for CORS - allows web pages to talk to our API)
```

This part imports the required libraries and creates the main `app` object, which represents our web application.

```python
# Define the structure of the incoming question message
class Message(BaseModel):
    content: str
```

FastAPI uses Pydantic models to define the expected structure of data. This `Message` class tells FastAPI that requests to our `/chat/` endpoint should contain a JSON object with a key named `content`, and its value should be a string (your question).

```python
# Define the endpoint for chat interactions
@app.post('/chat/')
async def quick_response(msg: Message):
    # Call the main RAG function with the question content
    response = run_main(msg.content)
    print(response) # Log the response to the console
    # Return the response
    return response
```

*   `@app.post('/chat/')`: This is a "decorator". It tells FastAPI that the function `quick_response` should handle HTTP POST requests sent to the `/chat/` path.
*   `async def quick_response(msg: Message):`: This defines the function. `async` means it can perform operations efficiently without blocking the whole server. `msg: Message` tells FastAPI to expect data matching the `Message` model we defined earlier and make it available as the `msg` variable.
*   `response = run_main(msg.content)`: This is where the magic happens! We extract the actual question string using `msg.content` and pass it to the `run_main` function (which belongs to the [RAG Chain Orchestration](02_rag_chain_orchestration.md)). The answer comes back and is stored in `response`.
*   `return response`: FastAPI automatically converts this Python dictionary (returned by `run_main`) into a JSON response to send back to the client.

```python
# This block runs only when the script is executed directly
if __name__ == "__main__":
    # Start the ngrok tunnel to make the local server public
    ngrok_tunnel = ngrok.connect(8000)
    print('Public URL:', ngrok_tunnel.public_url)
    # nest_asyncio.apply() # Allows ngrok to run nicely with uvicorn

    # Start the FastAPI web server using uvicorn on port 8000
    uvicorn.run(app, port=8000)
```

*   `if __name__ == "__main__":`: This standard Python construct ensures this code only runs when you execute `python src/apis/main.py`, not when the file is imported by another script.
*   `ngrok.connect(8000)`: This line starts `ngrok` and tells it to forward traffic to port 8000 on your local machine.
*   `print(...)`: This displays the public URL generated by `ngrok`.
*   `uvicorn.run(app, port=8000)`: This command starts the actual web server (using `uvicorn`, a server compatible with FastAPI) and tells it to run our `app` and listen for connections on port 8000.

## Conclusion

Congratulations! You've learned about the first crucial piece of the `bank-rag` puzzle: the **API Service**.

You now know that:

*   It acts as the **front door** for sending questions and receiving answers.
*   It uses **FastAPI** to easily create a web server.
*   It listens on a specific endpoint (`/chat/`).
*   It uses **`ngrok`** to make your local server accessible from the internet.
*   When it receives a question, it passes it along to the core processing logic.

This API Service is essential, but it doesn't figure out the answers itself. It relies on the next component in our system to do the heavy lifting.

Ready to see how the system actually processes your questions and finds answers in the documents? Let's move on to the brain of the operation!

**Next:** [Chapter 2: RAG Chain Orchestration](02_rag_chain_orchestration.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)