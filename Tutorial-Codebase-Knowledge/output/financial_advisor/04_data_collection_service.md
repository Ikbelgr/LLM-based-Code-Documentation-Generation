# Chapter 4: Data Collection Service

Welcome back! In [Chapter 3: Customer Profiling Agent (LLM Core)](03_customer_profiling_agent__llm_core_.md), we met the conversational "brain" of our financial advisor, capable of understanding user goals and preferences. Now, for our advisor to give *relevant* advice based on those goals, it needs access to up-to-date information about the financial world – things like current stock prices, bond yields, or commodity values. How do we gather all this constantly changing data?

That's the job of our **Data Collection Service**.

## What's the Big Idea? The Financial Research Department

Think of a real-world financial advisory firm. They likely have a research department or access to news feeds and data terminals. These resources constantly gather the latest market reports, company news, economic indicators, and price updates. This information is crucial for making informed investment decisions.

Our **Data Collection Service** acts like this dedicated research department for our application. It's a specialized microservice whose main job is to:

1.  Receive requests to gather specific types of financial data (like US stocks, or gold prices).
2.  Run specialized scripts (**web scrapers**) that go out to external websites or data sources and collect the requested information.
3.  Take the collected data and send it into our application's central messaging system, **Kafka** (more on this in [Asynchronous Data Flow (Kafka)](06_asynchronous_data_flow__kafka_.md)).

**Use Case:** The `financial-advisor` system needs to analyze the performance of tech stocks listed in the USA to see if they align with a user's preference for technology investments. To do this, *something* needs to first fetch the latest data for those US tech stocks. This "something" is the Data Collection Service.

## Key Ingredients

Let's look at the building blocks of our data gatherer:

1.  **FastAPI Service:** Just like our previous services (Risk Estimator, LLM Agent), this one is built using FastAPI. This provides a way to interact with the service over the network using standard web requests (APIs).
2.  **API Endpoints:** These are specific URLs that the service exposes. Calling one of these URLs acts as an instruction to collect a certain type of data. For example, there might be an endpoint like `/stocks/scrape-and-send/usa` to collect US stock data, or `/bonds/scrape-and-send/bonds/` to collect bond data.
3.  **Web Scraping Scripts (`scripts/`):** These are the actual Python scripts that contain the logic to visit external websites (like Yahoo Finance or financial news sites), extract the relevant data (like stock symbols, prices, volumes), and format it. Think of these as the individual researchers performing specific tasks. We'll dive deeper into these in [Chapter 5: Web Scraping Modules](05_web_scraping_modules.md).
4.  **Kafka Producer (`main.core.gateways.kafka.Kafka`):** This is the component responsible for sending the data collected by the scrapers *into* the Kafka message queue. It's like the internal mail clerk who takes the researchers' reports and puts them into the company-wide mail system for other departments to pick up.

## How It Works: Triggering the Research

Imagine another part of our system (maybe a automated scheduler, or even another service) decides it needs fresh data on US stocks. Here's the flow:

1.  **Trigger:** The external component makes a web request (specifically, a POST request) to the Data Collection Service's endpoint, for example: `http://data-collection-service-address/stocks/scrape-and-send/usa`.
2.  **Activation:** The Data Collection Service receives this request. Because the URL path is `/stocks/scrape-and-send/usa`, it knows it needs to run the scraper specifically designed for US stocks.
3.  **Scraping:** The service executes the appropriate Python script from the `scripts/` folder (e.g., `stock_scraper.py` configured for the USA).
4.  **Collection:** The script connects to the relevant external website(s) (like Yahoo Finance), finds the US stock data, and gathers it, usually into a structured format like JSON.
5.  **Packaging:** The Data Collection Service takes the data returned by the script and wraps it in a standard format. This often includes adding a `type` field to identify the data (e.g., `"type": "stocks_usa"`).
6.  **Sending:** The service uses its Kafka Producer to send this packaged data as a message to a specific Kafka "topic" (like a dedicated channel for financial data).
7.  **Confirmation:** The service sends a simple confirmation message back to the original caller (the trigger) saying the task was initiated (e.g., `"usa scraped data sent successfully"`). The *real* output (the data) is now flowing through Kafka.

## Example: Asking for Bond Data

Let's say we want to trigger the collection of bond data. We could use a tool like `curl` or Python's `requests` library to make a POST request:

```bash
# Using curl in the terminal
curl -X POST http://localhost:8001/bonds/scrape-and-send/bonds/
```

*(Note: `localhost:8001` assumes the service is running locally on port 8001. The actual address will depend on deployment.)*

**Input:** The input is the specific URL endpoint we call (`/bonds/scrape-and-send/bonds/`). This tells the service *what* data to collect.

**Output (Direct Response):** The service will likely respond with a simple message:

```
"bonds scraped data sent successfully"
```

**Output (Indirect - The Real Goal):** The *actual* result is that the bond data scraped from the external source has been packaged and sent as a message to the Kafka topic, ready for other parts of the system to process.

## Under the Hood: Following a Request

Let's trace what happens inside the service when that request for bond data comes in.

**Step-by-Step:**

1.  **Request Arrives:** The FastAPI application receives the `POST` request at the `/bonds/scrape-and-send/bonds/` path.
2.  **Routing:** FastAPI looks up which function is registered to handle this specific path and method. It finds the `scrape_and_send` function inside `services/data_collection/main/routers/bonds_router.py`.
3.  **Dependency Injection:** FastAPI sees that the `scrape_and_send` function requires a Kafka instance (`server: Kafka = Depends(get_kafka_instance)`). It calls `get_kafka_instance` (from `dependencies/kafka.py`), which provides the already initialized Kafka producer object.
4.  **Execute Scraper:** The `scrape_and_send` function calls the `scrape()` function imported from `scripts.bonds_scraper`.
5.  **Web Scraping Happens:** The `scrape()` function in `bonds_scraper.py` runs its logic – connecting to bond data sources, extracting information, and returning it (likely as a JSON-like Python list or dictionary).
6.  **Format Payload:** The `scrape_and_send` function receives the `json_data` back from the scraper. It creates a Python dictionary (`payload`) containing a `"type"` field ("bonds") and the scraped `"data"`.
7.  **Send to Kafka:** It uses the injected Kafka producer instance (`server.aioproducer`) and calls `send_and_wait()`, passing the Kafka topic name and the `payload` (converted to bytes). This sends the data message into the Kafka system.
8.  **Return Confirmation:** The function returns the success string `"bonds scraped data sent successfully"` back through FastAPI to the original caller.

**Flow Diagram:**

```mermaid
sequenceDiagram
    participant Caller as Triggering Component
    participant DCS as Data Collection Service (FastAPI)
    participant BR as Bonds Router (bonds_router.py)
    participant BS as Bond Scraper (scripts/bonds_scraper.py)
    participant KP as Kafka Producer
    participant K as Kafka Topic

    Caller->>DCS: POST /bonds/scrape-and-send/bonds/
    DCS->>BR: Calls scrape_and_send() function
    BR->>BS: scrape()
    BS->>BS: Connects to external site, gets bond data
    BS->>BR: Returns scraped_data
    BR->>BR: Formats payload = {"type": "bonds", "data": scraped_data}
    BR->>KP: aioproducer.send_and_wait(topic, payload)
    KP->>K: Sends message
    K-->>KP: Acknowledges receipt (implicit in send_and_wait)
    KP->>BR: Confirmation (implicit)
    BR->>DCS: Returns "bonds scraped data sent successfully"
    DCS->>Caller: Sends success message
```

## Diving into the Code

Let's look at some key code snippets (simplified for clarity).

**1. Main Application Setup (`services/data_collection/main/main.py`)**

This file sets up the FastAPI app, initializes the Kafka connection, and includes the routers for different data types.

```python
# Simplified from main.py
import time
from fastapi import FastAPI, Request, Depends
from main.core.gateways.kafka import Kafka # Our Kafka connection class
from main.dependencies.kafka import get_kafka_instance # Function to get Kafka instance
from main.routers import bonds_router, stock_router # Import routers
# ... other imports (commodities, mutual_funds) ...

# Initialize Kafka connection details (reads from environment variables)
kafka_server = Kafka(
    topic="financial_data_topic", # Example topic name
    port="9092", # Example Kafka port
    servers="kafka_broker_address" # Example Kafka server address
)

async def lifespan(app: FastAPI):
    # Code to run on startup
    await kafka_server.aioproducer.start() # Start the Kafka producer
    print("Kafka producer started.")
    yield # The application runs here
    # Code to run on shutdown
    await kafka_server.aioproducer.stop() # Stop the Kafka producer
    print("Kafka producer stopped.")

# Create the FastAPI app instance with the lifespan logic
app = FastAPI(title='Data Collection API', lifespan=lifespan)

# Include routers for different data types
app.include_router(
    bonds_router.router, # Router defined in bonds_router.py
    prefix="/bonds", # Base URL for bond endpoints
    tags=["bonds"],
    dependencies=[Depends(get_kafka_instance)] # Ensures Kafka is available
)
app.include_router(
    stock_router.router, # Router defined in stock_router.py
    prefix="/stocks",
    tags=["stocks"],
    dependencies=[Depends(get_kafka_instance)]
)
# ... include other routers ...

@app.get('/')
def get_root():
    return {'message': 'Data Collection API is running...'}
```

*   **`Kafka(...)`:** Creates an instance of our custom `Kafka` class, configuring the connection details.
*   **`lifespan` function:** Manages the startup and shutdown of the Kafka producer, ensuring it connects when the app starts and disconnects cleanly when it stops.
*   **`app = FastAPI(...)`:** Initializes the main web application.
*   **`app.include_router(...)`:** This is how we connect the endpoint logic defined in separate files (like `bonds_router.py`) to the main application. The `prefix` defines the base URL path for all endpoints in that router (e.g., `/bonds`). `dependencies=[Depends(get_kafka_instance)]` makes the Kafka producer available to all endpoints in that router.

**2. Bond Data Router (`services/data_collection/main/routers/bonds_router.py`)**

This file defines the specific endpoint for triggering bond scraping.

```python
# Simplified from bonds_router.py
from fastapi import APIRouter, Depends
from main.core.gateways.kafka import Kafka # Kafka class for type hinting
from main.dependencies.kafka import get_kafka_instance # Get Kafka instance
from scripts.bonds_scraper import scrape # The actual scraping function
import json
# ... other imports and logger setup ...

router = APIRouter() # Create a router instance

@router.post("/scrape-and-send/bonds/") # Decorator maps URL path & POST method
async def scrape_and_send(server: Kafka = Depends(get_kafka_instance)):
    try:
        # 1. Call the scraper function
        json_data = scrape()
        print(f"Scraped {len(json_data)} bond entries.") # Logging

        # 2. Prepare the payload for Kafka
        topic_name = server._topic # Get topic name from Kafka instance
        payload = {
            "type": "bonds", # Identify the data type
            "data": json_data # The actual scraped data
        }

        # 3. Send the payload to Kafka
        await server.aioproducer.send_and_wait(
            topic_name,
            json.dumps(payload).encode("utf-8") # Convert payload to JSON bytes
        )
        print("Bond data sent to Kafka.") # Logging

    except Exception as e:
        print(f"ERROR: Failed to send bonds data: {e}") # Basic error logging
        # In a real app, better error handling/reporting would be here
        raise e # Re-raise the exception

    # 4. Return success message
    return 'bonds scraped data sent successfully'
```

*   **`@router.post("/scrape-and-send/bonds/")`:** This decorator ties the `scrape_and_send` function to `POST` requests made to the `/bonds/scrape-and-send/bonds/` path (remember the `/bonds` prefix from `main.py`).
*   **`server: Kafka = Depends(get_kafka_instance)`:** FastAPI automatically calls `get_kafka_instance` and passes the result (our Kafka producer object) to the `server` parameter.
*   **`json_data = scrape()`:** Calls the imported scraping function.
*   **`payload = {...}`:** Creates the standard dictionary format for the message.
*   **`server.aioproducer.send_and_wait(...)`:** Uses the Kafka producer instance to send the message. `json.dumps()` converts the Python dictionary to a JSON string, and `.encode("utf-8")` converts the string to bytes, which Kafka expects.
*   **`return '...'`:** Sends the confirmation back to the caller.

**3. Kafka Gateway (`services/data_collection/main/core/gateways/kafka.py`)**

This class handles the creation and storage of the Kafka producer instance.

```python
# Simplified from kafka.py
import asyncio
from aiokafka import AIOKafkaProducer # Asynchronous Kafka Producer library

class Kafka:
    instance = None # Class variable to hold the single instance

    def __init__(self, topic, port, servers) -> None:
        self._topic = topic
        self._port = port
        self._servers = servers
        # Create the actual producer object
        self.aioproducer = AIOKafkaProducer(
            bootstrap_servers=f'{self._servers}:{self._port}',
            # Increase max message size if needed (e.g., 5MB)
            max_request_size=5 * 1024 * 1024
        )
        Kafka.instance = self # Store this instance in the class variable
        print(f"Kafka instance created for topic '{topic}' on {servers}:{port}")

    # Note: create_kafka method removed for simplicity,
    # initialization done directly in __init__
```

*   **`AIOKafkaProducer(...)`:** This is the core library class used to interact with Kafka asynchronously. It's configured with the server address and port.
*   **`instance = None` and `Kafka.instance = self`:** This pattern (a simple form of Singleton) ensures that we create and reuse a single Kafka producer instance throughout the application, rather than creating a new connection for every request, which is inefficient. The `get_kafka_instance` dependency function simply returns this stored `Kafka.instance`.

## Conclusion

Congratulations! You've explored the **Data Collection Service**, our application's dedicated research department.

You learned that:
*   It's a **FastAPI** microservice acting as a central hub for data gathering.
*   It exposes **API endpoints** to trigger data collection for specific asset types (stocks, bonds, etc.).
*   It relies on **Web Scraping Scripts** to fetch data from external sources.
*   It uses a **Kafka Producer** to send the collected data into the application's central **Kafka** message queue.
*   Calling an endpoint initiates the scraping process and sends data asynchronously via Kafka.

This service is vital because it feeds our `financial-advisor` the raw, timely market data it needs to perform analysis and generate recommendations based on the user profile we built in the previous chapters.

But *how* exactly do those web scraping scripts work? How do they navigate websites and extract the specific pieces of data we need? Let's take a closer look at the researchers themselves in the next chapter.

**Next:** [Chapter 5: Web Scraping Modules](05_web_scraping_modules.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)