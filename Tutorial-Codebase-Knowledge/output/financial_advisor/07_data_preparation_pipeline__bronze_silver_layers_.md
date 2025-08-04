# Chapter 7: Data Preparation Pipeline (Bronze/Silver Layers)

Welcome back! In [Chapter 6: Asynchronous Data Flow (Kafka)](06_asynchronous_data_flow__kafka_.md), we saw how our `financial-advisor` uses Kafka like a central post office to pass messages (like freshly scraped stock data) between different services reliably.

Now, imagine the data arriving from Kafka. It's like getting bags of raw ingredients delivered to a restaurant kitchen. You wouldn't just throw raw potatoes or unwashed lettuce into the final dish, right? First, you need to prep them! This preparation phase is crucial, and that's what our **Data Preparation Pipeline** handles.

## What's the Big Idea? The Kitchen Prep Station

Think of this pipeline as the kitchen's preparation area. Raw ingredients arrive (data from Kafka), and they go through different stages:

1.  **Bronze Layer (Washing & Sorting):** This is the very first step. We take the raw data exactly as it arrived from Kafka, maybe do some *very* basic organization (like noting what type of data it is), and store it safely. We don't change the core data yet. It's like washing the vegetables and putting them in labeled bins.
2.  **Silver Layer (Chopping & Measuring):** In this next stage, we take the "washed" data from the Bronze layer and start preparing it for use. This involves:
    *   **Cleaning:** Fixing errors, handling missing values.
    *   **Transforming:** Changing data formats (like converting text percentages "5%" to numbers 0.05).
    *   **Enriching:** Adding new information, like calculating stock returns or volatility using external libraries.
    This is like chopping the vegetables, measuring ingredients, and maybe even pre-cooking some items.

The goal is to transform raw, messy data into clean, reliable, and enriched data ready for the "chefs" (like analysis models or portfolio optimization algorithms) to use.

**Use Case:** The Data Collection Service sends scraped US stock data (symbol, price, volume) to Kafka. Our Data Preparation Pipeline needs to:
*   (Bronze) Read this raw message from Kafka and save it as-is in our data storage.
*   (Silver - example) Later, read this raw stock data, clean it up, fetch historical prices using a tool like `yfinance`, calculate the annual return and risk (standard deviation), and save this enhanced data, ready for analysis.

## Key Ingredients

1.  **Apache Spark:** This is our powerful food processor and sous-chef! Spark is a tool designed to handle large amounts of data processing efficiently, whether it's arriving in a continuous stream (like from Kafka) or processed in batches. We use PySpark, the Python library for Spark.
2.  **Kafka Consumer (via Spark):** Spark has built-in capabilities to connect directly to Kafka and read messages from topics, acting as our consumer.
3.  **Azure Data Lake Storage (ADLS):** This is our large, organized pantry. It's a cloud storage service where we'll store the data at different stages (Bronze, Silver).
4.  **Data Structure (`type`, `data`):** Remember the messages from Kafka have a structure like `{"type": "stocks_usa", "data": [...]}`. The `type` tells us what kind of data it is, and `data` holds the actual scraped information (often as a JSON string).
5.  **Python Libraries (e.g., `yfinance`):** For the Silver layer, we might use other libraries like `yfinance` to fetch additional financial data needed for calculations.

## How It Works: From Raw to Ready

Let's follow the data through the pipeline, starting with the Bronze stage.

**1. The Bronze Stage: Receiving and Storing Raw Data**

This part is handled by the code in `services/data_preparation/bronze/`. It runs as a continuous Spark job listening to Kafka.

1.  **Start Listening:** The Spark application (`main.py` which calls `bronze()`) starts up.
2.  **Connect to Kafka:** It connects to the Kafka topic specified in the configuration (e.g., `financial_data_topic`).
3.  **Read Messages:** It reads incoming messages from Kafka as they arrive. Each message's core content (the `value`) is initially just raw bytes.
4.  **Basic Parsing:** Spark converts the raw bytes into a readable string (assuming it's JSON) and then parses this JSON string to extract the `"type"` and `"data"` fields.
5.  **Write to Bronze Storage:** Spark writes this extracted data (`type`, `data`) directly to a specific "Bronze" folder in Azure Data Lake Storage. The data is typically stored in JSON format, preserving its original structure.

**Input:** Stream of messages from the Kafka `financial_data_topic`. Each message looks like:
```json
// Raw message value (as bytes, then converted to string)
"{\"type\": \"stocks_usa\", \"data\": \"[{\\\"Symbol\\\": \\\"AAPL\\\", \\\"Price\\\": 170.34}, {\\\"Symbol\\\": \\\"MSFT\\\", \\\"Price\\\": 330.50}]\"}"
```

**Output:** Files are continuously written to the ADLS Bronze directory (e.g., `/bronze/`). Each file might contain multiple messages, structured like:
```json
// Example content in an ADLS Bronze file
{"message_type":"stocks_usa","data":"[{\"Symbol\": \"AAPL\", \"Price\": 170.34}, {\"Symbol\": \"MSFT\", \"Price\": 330.50}]"}
{"message_type":"bonds","data":"[{\"Country\": \"USA\", \"Yield\": \"4.5%\"}]"}
```
*(Note: The `data` field is still often a JSON string at this stage).*

**Code Snippet: Reading from Kafka (Bronze)**

```python
# Simplified from services/data_preparation/bronze/__init__.py

# (Spark Session is already initialized)
spark = initialize_spark()

# Kafka connection details (from environment variables)
kafka_server = "kafka:29092" # Example
kafka_topic = "financial_data_topic" # Example

# Read stream from Kafka
kafka_df = spark.readStream.format("kafka") \
    .option("kafka.bootstrap.servers", kafka_server) \
    .option("subscribe", kafka_topic) \
    .load()

# Convert the raw message value to a string
kafka_df = kafka_df.selectExpr("CAST(value AS STRING) as json_string")
```
*   `spark.readStream`: Tells Spark we're setting up a continuous data flow.
*   `.format("kafka")`: Specifies that the source is Kafka.
*   `.option(...)`: Configures the Kafka connection (server address, topic name).
*   `.load()`: Creates the initial streaming DataFrame with raw Kafka metadata.
*   `selectExpr("CAST(value AS STRING)...")`: Extracts the main content (`value`) and converts it to a string.

**Code Snippet: Writing to ADLS (Bronze)**

```python
# Simplified from services/data_preparation/bronze/__init__.py

# (df is the DataFrame with 'message_type' and 'data' columns)

# ADLS details (from environment variables)
storage_account_name = "your_adls_account_name" # Example
file_system_name = "data" # Container name in ADLS
directory_name = "bronze" # Target folder for Bronze data
checkpoint_dir = "/tmp/checkpoints/bronze" # For Spark's internal tracking

# Configure connection key (using Hadoop config)
# storage_account_key = os.getenv('AZURE_STORAGE_ACCOUNT_KEY')
# hadoop_conf = ... set(..., storage_account_key)

# Write the stream to ADLS Bronze zone
query = df.writeStream \
    .outputMode("append") \
    .format("json") \
    .option("path", f"abfss://{file_system_name}@{storage_account_name}.dfs.core.windows.net/{directory_name}/") \
    .option("checkpointLocation", checkpoint_dir) \
    .start()

# Keep the stream running
query.awaitTermination()
```
*   `df.writeStream`: Tells Spark we want to write the streaming data.
*   `.outputMode("append")`: New data will be added.
*   `.format("json")`: Specifies the output format.
*   `.option("path", ...)`: Defines the target location in ADLS using the `abfss://` protocol.
*   `.option("checkpointLocation", ...)`: Tells Spark where to save progress information so it can resume correctly if stopped.
*   `.start()`: Starts the writing process.
*   `query.awaitTermination()`: Keeps the script running to continuously process the stream.

**2. The Silver Stage: Cleaning and Enriching (Example)**

The code in `services/data_preparation/silver/` provides an *example* of what Silver processing might look like. **Important:** The provided example runs as a *batch* job (processing data all at once) reading from a *local file*, not directly streaming from the Bronze layer. In a complete pipeline, this would typically be another Spark job reading from the ADLS Bronze location.

Let's look at the steps demonstrated in the example `silver/__main__.py` which processes hypothetical US equity fund data:

1.  **Load Data:** Read the data (in the example, from a local JSON file; in a real pipeline, it would read from ADLS Bronze).
2.  **Clean Data:**
    *   Convert text percentages (like "1.5%") to actual numbers (1.5).
    *   Handle missing values (e.g., remove rows without a stock symbol).
    *   Convert money strings ("50 Mil") to numbers (50000000).
    *   Ensure data types are correct (e.g., numbers are floats).
3.  **Fetch Symbols:** Get a unique list of stock symbols from the cleaned data.
4.  **Download Historical Data:** Use the `yfinance` library to download the last year's daily price data for each symbol.
5.  **Calculate Metrics:** For each stock:
    *   Calculate the total return over the year.
    *   Calculate the standard deviation of daily returns (a measure of volatility/risk).
    *   Calculate the Sharpe Ratio (a measure of risk-adjusted return).
6.  **Enrich Data:** Combine the original cleaned data with the newly calculated metrics (return, standard deviation, Sharpe Ratio).
7.  **Output/Save:** The resulting enriched data (in the example, it's just shown on screen; in a real pipeline, it would be saved to the ADLS "Silver" directory).

**Input (Conceptual Silver):** Data files from ADLS Bronze (e.g., `/bronze/stocks_usa/...`).
**Output (Conceptual Silver):** Cleaned, transformed, and enriched data files in ADLS Silver (e.g., `/silver/stocks_usa_metrics/...`).

**Code Snippet: Calculating Metrics (Silver Example)**

```python
# Simplified from services/data_preparation/silver/__init__.py
import pandas as pd
import yfinance as yf # type: ignore

def download_historical_data(symbols):
    # ... (uses yf.download(symbol, period='1y') for each symbol) ...
    # Returns a dictionary: {symbol: pandas_dataframe_with_prices}
    pass # Implementation skipped for brevity

def calculate_metrics(historical_data):
    # Combines data from all symbols into one big pandas DataFrame
    # For each symbol:
    #   Calculates total return (end_price / start_price - 1)
    #   Calculates standard deviation of daily percent changes
    #   Calculates Sharpe Ratio (risk-adjusted return)
    # Returns a pandas DataFrame with: Symbol, Total Return, Std Dev, Sharpe Ratio
    pass # Implementation skipped for brevity

# --- In the main processing function ---
# df_cleaned = clean_data(...) # Assume we have cleaned Spark DataFrame
# symbols = fetch_symbols(df_cleaned) # Get list of symbols
# historical_data = download_historical_data(symbols) # Dict of pandas DataFrames
# metrics_df = calculate_metrics(historical_data) # pandas DataFrame

# Convert pandas metrics DataFrame back to Spark DataFrame
# metrics_spark_df = spark.createDataFrame(metrics_df)

# Join original cleaned data with the new metrics
# df_enriched = df_cleaned.join(metrics_spark_df, on="symbol", how="left")
```
*   This shows the sequence: download historical data using `yfinance`, then calculate metrics using `pandas`.
*   The results (metrics) are then joined back to the main dataset.

This Silver stage transforms the basic, raw data into something much more useful for financial analysis.

## Under the Hood: The Bronze Flow

Let's visualize the Bronze process, where raw data flows from Kafka to ADLS.

```mermaid
sequenceDiagram
    participant K as Kafka Topic (financial_data_topic)
    participant SP as Spark (Bronze Job)
    participant ADLS as Azure Data Lake Storage (Bronze Zone)

    K->>SP: Stream Message (e.g., stock data)
    SP->>SP: Parse JSON (extract 'type', 'data')
    SP->>ADLS: Write {"type": "...", "data": "..."} to /bronze/
    Note over ADLS: Data stored in raw format
```

This diagram shows:
1.  Kafka sends a message.
2.  The Spark Bronze job reads and parses the message.
3.  Spark writes the parsed, but otherwise raw, data to the Bronze location in ADLS.

## Diving Deeper into the Bronze Code

The core logic for the Bronze stage is orchestrated by `services/data_preparation/main.py` calling the `bronze()` function.

**1. Entry Point (`services/data_preparation/main.py`)**

```python
from bronze import bronze # Import the main function for Bronze
from dotenv import load_dotenv

if __name__ == '__main__':
    load_dotenv() # Load environment variables (like keys, server names)
    bronze() # Start the Bronze streaming job
```
*   This script simply loads necessary configuration and calls the `bronze()` function to kick things off.

**2. Bronze Function (`services/data_preparation/bronze/__init__.py`)**

```python
# Simplified from services/data_preparation/bronze/__init__.py
import logging
from pyspark.sql import SparkSession
from pyspark.sql.functions import from_json, col
from pyspark.sql.types import StructType, StructField, StringType
# ... other imports and function definitions (like initialize_spark, write_stream_to_adls) ...

def bronze():
    try:
        spark = initialize_spark() # Get the SparkSession

        # Define the expected structure of the incoming JSON
        schema = StructType([
            StructField("type", StringType(), True),
            StructField("data", StringType(), True) # Data is initially a string
        ])

        # Read stream from Kafka (as shown before)
        kafka_df = spark.readStream...load()
        kafka_df = kafka_df.selectExpr("CAST(value AS STRING) as json_string")

        # Parse the JSON string using the defined schema
        df = kafka_df.withColumn("value", from_json(col("json_string"), schema))

        # Select the 'type' and 'data' fields into columns
        df = df.select(col("value.type").alias("message_type"),
                       col("value.data").alias("data"))

        logging.info("Kafka stream schema parsed.")

        # Write the resulting stream to ADLS Bronze (as shown before)
        write_stream_to_adls(df, ...) # Pass df and ADLS details

    except Exception as e:
        logging.error(f"Error processing stream: {e}")
```
*   `initialize_spark()`: Sets up the SparkSession, configuring it to connect to ADLS.
*   `schema = StructType([...])`: Defines the expected fields (`type`, `data`) and their types within the JSON messages.
*   `from_json(col("json_string"), schema)`: This Spark function is key. It parses the `json_string` column according to the `schema` provided.
*   `.select(col("value.type")...)`: Extracts the parsed fields into top-level columns named `message_type` and `data`.
*   `write_stream_to_adls(...)`: Calls the function that handles the continuous writing to the ADLS Bronze location.

The Silver stage code (`services/data_preparation/silver/`) is structured similarly but performs more complex, batch-oriented transformations as demonstrated earlier.

## Conclusion

You've now explored the crucial **Data Preparation Pipeline** with its **Bronze** and **Silver** layers – our application's kitchen prep station!

We learned that:
*   The **Bronze layer** acts like the initial washing and sorting station: it ingests raw data from Kafka using **Spark Streaming**, does minimal parsing, and stores it reliably in **Azure Data Lake Storage (ADLS)**.
*   The **Silver layer** acts like the chopping and measuring station: it takes Bronze data, cleans it, transforms it, and enriches it (e.g., calculating financial metrics using libraries like `yfinance`). This prepares the data for analysis. (Our example showed a batch process for this).
*   **Apache Spark** is the powerhouse tool enabling these data transformations.

This pipeline ensures that the data flowing into our system is progressively cleaned, structured, and enhanced, making it suitable for the complex tasks ahead, like portfolio optimization.

Now that we have all these different services – UI, Estimator, LLM Agent, Data Collection, Kafka, Data Preparation – how do we manage and run them all together, especially in a real-world environment? How do we make sure they can find each other and scale up or down as needed? That's where orchestration comes in.

**Next:** [Chapter 8: Infrastructure Orchestration (Kubernetes)](08_infrastructure_orchestration__kubernetes_.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)