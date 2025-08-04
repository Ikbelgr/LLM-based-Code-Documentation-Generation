# Chapter 6: Asynchronous Data Flow (Kafka)

Welcome back! In [Chapter 5: Web Scraping Modules](05_web_scraping_modules.md), we saw how our specialized scripts act like researchers, going out to gather financial data from various websites and APIs. These scrapers are activated by the [Data Collection Service](04_data_collection_service.md).

Now, imagine our stock scraper finishes collecting a huge amount of US stock data. What happens next? Another part of our system, the **Data Preparation Service** (which we'll meet properly in the next chapter), needs this data to clean it up and organize it.

But what if the Data Preparation Service is busy processing bond data right now? Should the Data Collection Service wait? What if the Data Preparation Service crashes temporarily? Would the collected stock data be lost? This is where we need a reliable way for different parts of our application to pass information without being rigidly connected or waiting for each other.

We need a central messaging system, and in our `financial-advisor`, we use **Apache Kafka**.

## What's the Big Idea? The Central Post Office

Think of Apache Kafka as a highly efficient and reliable **post office** or a **conveyor belt** system built inside our application.

*   **Producers:** Services that have data to send (like our [Data Collection Service](04_data_collection_service.md)) act like people dropping off packages (data messages) at the post office.
*   **Consumers:** Services that need data (like our upcoming Data Preparation Service) act like people checking their mailbox for packages.
*   **Topics:** Kafka organizes messages into categories called **topics**. Think of these like specific mailboxes or labeled conveyor belts. For example, we might have a topic called `financial_data_topic` for all the scraped financial data.
*   **Messages:** These are the actual pieces of data being sent, like the package containing the scraped stock information.
*   **Decoupling:** The beauty of this system is that the sender (Producer) doesn't need to know anything about the receiver (Consumer), not even if it's running right now! They just drop the package at the correct mailbox (Topic). The Consumer can then pick up the package whenever it's ready. This "decoupling" makes our system more flexible and resilient. If the Consumer is slow or restarts, the messages wait safely in Kafka.

**Use Case:** The [Data Collection Service](04_data_collection_service.md) finishes scraping US stock data. It needs to send this data reliably to the Data Preparation Service without waiting for it or even knowing its current status.

## How It Works: Passing the Package

Using our post office analogy, here's the flow for our use case:

1.  **Data Collected:** The [Data Collection Service](04_data_collection_service.md) successfully runs the `stock_scraper.py` module, which returns a batch of US stock data.
2.  **Package Drop-off (Producing):** The Data Collection Service (acting as a **Producer**) takes this stock data, packages it into a **Message**, and sends it specifically to the `financial_data_topic` **Topic** within Kafka. It doesn't wait for a response from the eventual recipient.
3.  **Waiting in the Mailbox (Kafka):** Kafka receives the message and stores it reliably in the `financial_data_topic`. It keeps track of which messages have been picked up by consumers.
4.  **Mail Check (Consuming):** The Data Preparation Service (acting as a **Consumer**) is configured to constantly watch the `financial_data_topic`.
5.  **Package Pickup:** When the Data Preparation Service is ready, it connects to Kafka and retrieves the next available message(s) from the `financial_data_topic` that it hasn't processed yet. In this case, it picks up the US stock data message.
6.  **Processing:** The Data Preparation Service can now start processing the stock data (cleaning, transforming, etc.), which we'll explore in [Chapter 7: Data Preparation Pipeline (Bronze/Silver Layers)](07_data_preparation_pipeline__bronze_silver_layers_.md).

The key here is **asynchronous communication**. The Data Collection Service sends the data and moves on immediately. The Data Preparation Service picks it up later when it's ready. They operate independently, connected only through the central Kafka "post office."

## Example: Sending and Receiving Data

Let's see what the data looks like at each step:

**1. Input to Producer (Data Collection Service):**
After scraping, the service has the data, perhaps like this Python dictionary:

```python
# Data collected by the scraper
scraped_stock_data = [
    {"Symbol": "AAPL", "Price": 170.34, "Volume": 50M},
    {"Symbol": "MSFT", "Price": 330.50, "Volume": 30M},
    # ... more stocks ...
]

# Payload prepared for Kafka
payload = {
    "type": "stocks_usa", # Identifies the data type
    "data": scraped_stock_data # The actual scraped data list
}
```

**2. Producer Action (Data Collection Service):**
The service uses its Kafka client library to send this `payload` to the `financial_data_topic` in Kafka.

**Input:** The `payload` dictionary.
**Action:** Call the Kafka producer's `send` function.
**Output (to Kafka):** The `payload` is sent as a message to the Kafka topic.
**Output (direct response):** The function might return a simple confirmation that the message was sent.

**3. Consumer Action (Data Preparation Service):**
The Data Preparation service's Kafka client reads the next message from the `financial_data_topic`.

**Input:** The `financial_data_topic` name and connection details.
**Action:** Call the Kafka consumer's `poll` or `read` function.
**Output (from Kafka):** The consumer receives the `payload` message originally sent by the Data Collection Service.

**4. Output from Consumer (Data Preparation Service):**
The service now has the `payload` dictionary and can start working with the `stocks_usa` data within it.

## Under the Hood: How the Services Talk to Kafka

Let's trace the journey of a message from producer to consumer.

**Step-by-Step Walkthrough:**

1.  **Producer Setup:** The [Data Collection Service](04_data_collection_service.md), when it starts, initializes a Kafka Producer client, connecting to the Kafka "brokers" (the servers running Kafka) using the address provided in its configuration.
2.  **Scraping Finishes:** The scraper completes its task and returns data (e.g., bond data).
3.  **Formatting:** The Data Collection Service takes the scraped data and puts it into the standard `payload` format (e.g., `{"type": "bonds", "data": [...]}`).
4.  **Sending:** It calls the Kafka producer's `send` function, specifying the `financial_data_topic` and the `payload` (usually converted to bytes).
5.  **Kafka Receives & Stores:** The Kafka brokers receive the message, write it durably to disk within the specified topic, and replicate it across multiple brokers (depending on configuration) for safety. Kafka keeps track of message order within the topic.
6.  **Consumer Setup:** Separately, the Data Preparation Service (using Apache Spark in our case) starts up. It initializes a Kafka Consumer client (or uses Spark's built-in Kafka connector).
7.  **Subscribing:** The consumer subscribes to the `financial_data_topic`, telling Kafka it wants to receive messages from this specific topic.
8.  **Polling/Reading:** The consumer periodically asks (polls) Kafka for new messages from its subscribed topic that it hasn't seen yet.
9.  **Kafka Delivers:** Kafka finds the next available message for this consumer in the `financial_data_topic` and sends it to the consumer.
10. **Processing (Chapter 7):** The Data Preparation Service receives the message (the `payload` bytes), converts it back into a usable format (like our dictionary), and begins its processing tasks.

**Flow Diagram:**

```mermaid
sequenceDiagram
    participant DCS as Data Collection Service (Producer)
    participant K as Kafka Topic (financial_data_topic)
    participant DPS as Data Preparation Service (Consumer)

    Note over DCS: Finishes scraping bond data
    DCS->>K: Send Message (payload: {"type": "bonds", "data": [...]})
    Note over K: Stores message reliably

    Note over DPS: Ready to process data
    DPS->>K: Poll for new messages
    K->>DPS: Deliver Message (payload: {"type": "bonds", "data": [...]})
    Note over DPS: Starts processing bond data (See Ch 7)
```

This diagram clearly shows that DCS and DPS don't talk directly. They both interact independently with the Kafka Topic.

## Diving into the Code

Let's see simplified code snippets showing how this works.

**1. Producer Side (Inside Data Collection Service)**

Remember from [Chapter 4: Data Collection Service](04_data_collection_service.md) how the routers trigger scraping and send data? Here's the relevant part from `services/data_collection/main/routers/bonds_router.py` that sends the message:

```python
# Simplified from bonds_router.py
from fastapi import APIRouter, Depends
from main.dependencies.kafka import get_kafka_instance # Gets Kafka connection
from scripts.bonds_scraper import scrape # The scraping function
import json

router = APIRouter()

@router.post("/scrape-and-send/bonds/")
async def scrape_and_send(server = Depends(get_kafka_instance)):
    # 1. Scrape the data
    json_data = scrape() # Returns list of dicts

    # 2. Prepare the payload
    topic_name = server._topic # e.g., "financial_data_topic"
    payload = {
        "type": "bonds",
        "data": json_data
    }

    # 3. Send to Kafka!
    await server.aioproducer.send_and_wait(
        topic_name,
        json.dumps(payload).encode("utf-8") # Convert dict -> JSON string -> bytes
    )
    print("Bond data sent to Kafka.")

    return 'bonds scraped data sent successfully'
```

*   `server = Depends(get_kafka_instance)`: Gets the pre-configured Kafka producer object (set up when the service started, as shown in Chapter 4).
*   `payload = {...}`: Creates the standard message structure.
*   `server.aioproducer.send_and_wait(...)`: This is the key line! It sends the `payload` (converted to bytes) to the specified `topic_name`. The `aioproducer` comes from the `aiokafka` library.

The producer setup itself happens in `services/data_collection/main/core/gateways/kafka.py` (covered briefly in Chapter 4), which configures the connection to the Kafka server address.

**2. Consumer Side (Inside Data Preparation Service)**

The Data Preparation Service uses Apache Spark to process data in streams. Here's how it connects to Kafka to read the messages, simplified from `services/data_preparation/bronze/__init__.py`:

```python
# Simplified from services/data_preparation/bronze/__init__.py
from pyspark.sql import SparkSession
from pyspark.sql.functions import from_json, col
from pyspark.sql.types import StructType, StructField, StringType
import os

# (Spark Session Initialization - Covered in Chapter 7)
spark = SparkSession.builder.appName("DataPrepConsumer").getOrCreate()

# Kafka connection details from environment variables
kafka_server = os.getenv("KAFKA_SERVER", "kafka") # e.g., 'kafka' or 'my-cluster-kafka-bootstrap'
kafka_port = os.getenv("KAFKA_PORT", "9092")
kafka_topic = os.getenv("KAFKA_TOPIC_NAME", "financial_data_topic")

# Read stream from Kafka
kafka_df = spark.readStream.format("kafka") \
    .option("kafka.bootstrap.servers", f'{kafka_server}:{kafka_port}') \
    .option("subscribe", kafka_topic) \
    .option("failOnDataLoss", "false") # Continue if some data is lost
    .load() # Load data as a streaming DataFrame

# Messages from Kafka arrive as binary 'value'. Cast to string.
kafka_df = kafka_df.selectExpr("CAST(value AS STRING) as json_string")

# Define the expected structure of the JSON message
schema = StructType([
    StructField("type", StringType(), True),
    StructField("data", StringType(), True) # Data is initially read as a string
])

# Parse the JSON string into structured columns 'type' and 'data'
df = kafka_df.withColumn("value", from_json(col("json_string"), schema)) \
             .select(col("value.type").alias("message_type"),
                     col("value.data").alias("data"))

# Now 'df' is a streaming DataFrame with columns 'message_type' and 'data'
# ready for further processing (See Chapter 7)

# Example: Print schema to see the structure
df.printSchema()

# (Code to write the stream to storage - Covered in Chapter 7)
# df.writeStream... .start().awaitTermination()
```

*   `spark.readStream.format("kafka")`: Tells Spark we want to read from Kafka.
*   `.option("kafka.bootstrap.servers", ...)`: Specifies the address of the Kafka brokers (post office location).
*   `.option("subscribe", kafka_topic)`: Tells Spark which topic (mailbox) to read from.
*   `.load()`: Starts the stream reading process.
*   `selectExpr("CAST(value AS STRING) ...")`: Converts the raw message value (which is in bytes) into a readable string.
*   `from_json(...)`: Parses the JSON string based on the defined `schema`, extracting the `type` and `data` fields.

This Spark job continuously listens to the Kafka topic, picking up new messages as they arrive from the Data Collection service (or any other producer sending to that topic).

**3. Configuration**

How do the services know *where* Kafka is? This is set via configuration.

*   **Docker Compose (`services/docker-compose.yml`):** For local development, this file defines the Kafka service itself (`kafka`, `zookeeper`) and tells the producer (`publisher`) and consumer services where to find Kafka using environment variables.

    ```yaml
    # Simplified from services/docker-compose.yml
    services:
      kafka:
        # ... kafka service definition ...
        ports:
          - "9092:9092" # Port Kafka listens on
        environment:
          # ... other Kafka settings ...
          KAFKA_ADVERTISED_LISTENERS: PLAINTEXT://kafka:29092,PLAINTEXT_HOST://localhost:9092
          # ...

      publisher: # Data Collection Service
        # ... build context ...
        environment:
          - KAFKA_TOPIC_NAME=financial_data_topic # Topic to send to
          - KAFKA_SERVER=kafka  # Name of the Kafka service in Docker
          - KAFKA_PORT=29092    # Internal port Docker uses
        # ...

      consumer: # Data Preparation Service (if run via Docker)
        # ... build context ...
        environment:
          - KAFKA_TOPIC_NAME=financial_data_topic # Topic to read from
          - KAFKA_SERVER=kafka
          - KAFKA_PORT=29092
        # ...
    ```

*   **Kubernetes (`infrastructure/aks/...` or `infrastructure/minikube/...`):** In a cloud or cluster environment, Kubernetes ConfigMaps are used to store these settings.

    ```yaml
    # Simplified from infrastructure/aks/data-collection/data-collection-config.yml
    apiVersion: v1
    kind: ConfigMap
    metadata:
      name: data-collection-config
    data:
      KAFKA_TOPIC_NAME: "financial_data_topic"
      # Service name for Kafka within Kubernetes cluster
      KAFKA_SERVER: "my-cluster-kafka-bootstrap.kafka.svc.cluster.local"
      KAFKA_PORT: "9092"
    ```
    These ConfigMap values are injected as environment variables into the running service containers (Pods).

This configuration ensures that both the producer and consumer know which Kafka server to talk to and which topic to use, without needing to hardcode these values in the application logic.

## Conclusion

You've now learned about the crucial role of **Apache Kafka** in our `financial-advisor` project. It acts as the central nervous system for data flow between different services.

We saw that:
*   Kafka provides an **asynchronous** messaging system, like a post office or conveyor belt.
*   The **Data Collection Service** acts as a **Producer**, sending scraped data as messages to Kafka **Topics**.
*   The **Data Preparation Service** acts as a **Consumer**, reading messages from these Topics when ready.
*   This **decouples** the services, making the system more resilient and scalable – they don't need to wait for each other or know about each other's status.
*   Configuration files manage the connection details (server address, topic name).

This asynchronous flow ensures that the valuable data gathered by our scrapers is reliably passed on for the next stage of processing, even if different parts of the system are busy or temporarily unavailable.

Now that the Data Preparation Service is receiving this stream of raw data via Kafka, what exactly does it *do* with it? How does it clean, structure, and prepare the data for analysis? That's exactly what we'll cover next.

**Next:** [Chapter 7: Data Preparation Pipeline (Bronze/Silver Layers)](07_data_preparation_pipeline__bronze_silver_layers_.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)