# Chapter 6: Logging System

Welcome back! In [Chapter 5: Data Entities](05_data_entities.md), we learned how to create custom, organized containers (like `DataIngestionConfig`) to hold configuration settings, making our code cleaner and safer. We now have a solid structure with a [Summarization Pipeline](02_summarization_pipeline.md), managed [Configuration](03_configuration_management.md), specialized [Pipeline Components](04_pipeline_components.md), and structured [Data Entities](05_data_entities.md).

But what happens when our `booksummarizer` runs? Especially if it runs for a long time, or on a server where we can't directly watch it? How do we know what it's doing, if it encounters problems, or when it finishes successfully?

## What's the Problem? How Do We Know What Happened?

Imagine your `booksummarizer` is processing a large book overnight. You come back in the morning, and... nothing seems to have happened. Did it crash? Did it run into an error downloading the data? Did it finish successfully, but save the summary somewhere unexpected? How can you find out what occurred without being there to watch it second by second?

Simply printing messages to the screen (`print(...)`) works okay when *you* are running the code and watching the terminal. But if the application runs automatically, or if there's a lot of output, those messages might get lost or be hard to understand later. We need a more robust way to record important events.

## Meet the Logging System: The Application's Diary

The **Logging System** is our solution! Think of it as the application's **diary or flight recorder**.

While the application runs, it can write down important events, messages, warnings, and errors into a special file (or display them on the console in a structured way). This record is called a **log**.

Later, you can open this log file and read through the sequence of events:
*   "Okay, started running at 9:05 AM."
*   "Trying to download data from `https://example.com/book.zip`..."
*   "Uh oh, couldn't connect to the server. Error: Network Timeout."
*   "Okay, stopping the process because data download failed."

Or maybe:
*   "Started running at 10:15 PM."
*   "Data download successful."
*   "Data validation complete."
*   "Starting model training..."
*   "Model training finished after 2 hours."
*   "Summary generated and saved to `artifacts/output/summary.txt`."
*   "Application finished successfully at 1:30 AM."

This detailed record is incredibly useful for:
1.  **Debugging:** If something goes wrong, the log often tells you exactly where and why the error occurred.
2.  **Monitoring:** You can check the logs to see if the application is running smoothly, how long certain steps take, and what decisions it's making.
3.  **Auditing:** Sometimes you need a record of what happened for compliance or historical reasons.

## How It Works: Log Levels and Destinations

Our logging system uses Python's built-in `logging` module. Here are the key ideas:

1.  **The Logger:** We have a central "logger" object (we called ours `BookSummarizerLogger`). When any part of our code wants to record something, it tells this logger.
2.  **Log Messages:** These are the actual text messages you want to record (e.g., "Starting data download", "File not found").
3.  **Log Levels:** Not all messages are equally important. We use different **levels** to categorize them:
    *   `INFO`: General information about what the application is doing (e.g., "Data download started").
    *   `WARNING`: Indicates something unexpected happened, but the application can probably continue (e.g., "Configuration setting 'max_length' not found, using default value 100").
    *   `ERROR`: A serious problem occurred, and the application might not be able to complete its task (e.g., "Failed to connect to database").
    *   `DEBUG`: Very detailed information, usually only needed when trying to diagnose a tricky problem.
4.  **Log Format:** We define a standard way to format each log message. Usually, this includes:
    *   Timestamp: When the event happened.
    *   Level Name: (INFO, WARNING, ERROR).
    *   Module Name: Which part of the code generated the message.
    *   The Message: The actual text.
    Example: `[2023-10-27 10:30:15,123: INFO: data_ingestion: Data download complete.]`
5.  **Log Handlers (Destinations):** Where should the log messages go? We can configure different destinations (called "handlers"):
    *   `FileHandler`: Writes the logs to a file (e.g., `logs/running_logs.log`). This is great for keeping a persistent record.
    *   `StreamHandler` (like `sys.stdout`): Displays the logs on the console/terminal screen as they happen. This is useful for immediate feedback while running the code.

Our project is configured to use **both** a `FileHandler` and a `StreamHandler`, so you see messages on the screen *and* they get saved to a file!

## Using the Logger in Code

Using the logger is very simple. First, any Python file that wants to log messages needs to import the pre-configured logger object. Then, instead of `print()`, you call methods on the logger object corresponding to the desired log level.

```python
# --- File: src/summarizer/components/data_ingestion.py (Example Usage) ---
import os
# Import the shared logger instance
from summarizer.logging import logger
from summarizer.entity import DataIngestionConfig # Import the entity

class DataIngestion:
    def __init__(self, config: DataIngestionConfig):
        self.config = config
        # Log an informational message when the component starts
        logger.info(f"DataIngestion component initialized for dir: {config.root_dir}")

    def download_file(self):
        source_url = self.config.source_URL
        local_file = self.config.local_data_file
        if not os.path.exists(local_file):
            logger.info(f"Starting download from {source_url} to {local_file}")
            try:
                # ... (Actual download logic using urllib or requests) ...
                logger.info(f"Download complete: {local_file}")
            except Exception as e:
                # Log an error if download fails
                logger.error(f"Download failed! Error: {e}")
                # Maybe raise the exception again or handle it
        else:
            # Log info if the file already exists
            logger.info(f"File already exists: {local_file}, size: {os.path.getsize(local_file)} bytes") # Example usage
```

*Explanation:*
1.  We import the `logger` object from `summarizer.logging`. This is the *same* logger object used everywhere in the project.
2.  In `__init__`, we use `logger.info(...)` to record that the component has started.
3.  Before downloading, we log another `info` message.
4.  If an error (`Exception`) occurs during the download, we catch it and use `logger.error(...)` to record the failure details.
5.  If the file already exists, we log that information using `logger.info`.

When this code runs, these messages (formatted with timestamp, level, etc.) will appear on your console *and* be written to the `logs/running_logs.log` file.

## Under the Hood: Setting Up the Logger

How did we create and configure this shared `logger` object? This setup happens once, usually when the application starts, often by just importing the logging module. The configuration code lives in `src/summarizer/logging/__init__.py`.

Let's trace what happens when `logger.info("Hello")` is called:

1.  **Call:** The `DataIngestion` component calls `logger.info("Hello")`.
2.  **Check Level:** The `logger` object checks if the `INFO` level is enabled (in our setup, it is). If we had called `logger.debug("...")` and the minimum level was set to `INFO`, the `debug` message would be ignored.
3.  **Format Message:** The logger takes the message ("Hello") and applies the predefined format (`logging_str`). It adds the timestamp, level name ("INFO"), and module name ("data_ingestion"). Result: `[timestamp: INFO: data_ingestion: Hello]`
4.  **Send to Handlers:** The logger passes the formatted message to all its configured handlers (our `FileHandler` and `StreamHandler`).
5.  **Write Output:**
    *   The `FileHandler` opens (or appends to) the `logs/running_logs.log` file and writes the formatted message to it.
    *   The `StreamHandler` writes the formatted message to the console (`sys.stdout`).

Here's a simple diagram:

```mermaid
sequenceDiagram
    participant Comp as Component (e.g., DataIngestion)
    participant LogObj as Logger Object ("BookSummarizerLogger")
    participant H1 as FileHandler (writes to file)
    participant H2 as StreamHandler (writes to console)
    participant LogFile as logs/running_logs.log
    participant Console as Terminal Output

    Comp->>+LogObj: info("Download complete")
    LogObj->>LogObj: Check level (INFO >= INFO? Yes)
    LogObj->>LogObj: Format message (Add time, level, module)
    LogObj->>+H1: Handle formatted message
    H1->>+LogFile: Write message
    LogFile-->>-H1: Write successful
    H1-->>-LogObj: Done
    LogObj->>+H2: Handle formatted message
    H2->>+Console: Write message
    Console-->>-H2: Write successful
    H2-->>-LogObj: Done
    LogObj-->>-Comp: Logging finished
```

*Explanation:* The `Component` calls the `Logger Object`. The Logger checks the level, formats the message, and sends it to both the `FileHandler` (which writes to the `LogFile`) and the `StreamHandler` (which writes to the `Console`).

## Diving Deeper into the Code: The Setup

The setup code in `src/summarizer/logging/__init__.py` configures this whole system.

```python
# --- File: src/summarizer/logging/__init__.py ---
import os
import sys
import logging

# Define the format for log messages
logging_str = "[%(asctime)s: %(levelname)s: %(module)s: %(message)s]"

# Define the directory and file path for the log file
log_dir = "logs"
log_filepath = os.path.join(log_dir,"running_logs.log")
os.makedirs(log_dir, exist_ok=True) # Create log directory if it doesn't exist

# Basic configuration for the root logger
logging.basicConfig(
    level= logging.INFO, # Set minimum level to INFO
    format= logging_str, # Use our defined format

    # Define the handlers (destinations)
    handlers=[
        logging.FileHandler(log_filepath), # Handler to write to the file
        logging.StreamHandler(sys.stdout)  # Handler to write to the console
    ]
)

# Get a logger instance named "BookSummarizerLogger"
# We can import and use this 'logger' object from other modules
logger = logging.getLogger("BookSummarizerLogger")
```

*Explanation:*
1.  `logging_str`: Defines the template for how each log message should look. `%(asctime)s` adds the time, `%(levelname)s` adds the level (INFO, ERROR), `%(module)s` adds the name of the Python file, and `%(message)s` is the actual message text.
2.  `log_dir`, `log_filepath`: Define where the log file will be saved. `os.makedirs` ensures the `logs` directory exists.
3.  `logging.basicConfig(...)`: This is the core configuration call.
    *   `level=logging.INFO`: Tells the logger to process messages of level INFO and higher (INFO, WARNING, ERROR). DEBUG messages would be ignored.
    *   `format=logging_str`: Sets the message format.
    *   `handlers=[...]`: Specifies where the logs should go. We create a `FileHandler` pointing to our log file and a `StreamHandler` pointing to standard output (the console).
4.  `logger = logging.getLogger("BookSummarizerLogger")`: Gets (or creates) a logger instance with a specific name. Using a named logger is good practice, especially in larger applications, although `basicConfig` configures the root logger which is often sufficient for simpler projects. Any module can now `from summarizer.logging import logger` to get this same configured logger instance.

## Conclusion

You've learned about the **Logging System**, the application's diary that helps us understand what's happening inside the `booksummarizer`.

Key takeaways:
*   **Problem:** We need a way to record events, especially for debugging and monitoring when we aren't watching the application run live.
*   **Solution:** Use a **Logging System** to write formatted messages (with timestamps, levels) to destinations like files and the console.
*   **Analogy:** It's like the application's **diary** or **flight recorder**.
*   **Mechanism:** Import a shared `logger` object and use methods like `logger.info()`, `logger.warning()`, `logger.error()` instead of `print()`.
*   **Configuration:** Setup involves defining the format, minimum level, and handlers (destinations like files or the console) using Python's `logging` module, typically done once in `src/summarizer/logging/__init__.py`.
*   **Benefit:** Provides essential visibility into the application's behavior for debugging and monitoring.

Now that we have a way to log events, let's look at some general helper functions that can be used across different parts of our project – the utility functions.

**Next:** [Chapter 7: Utility Functions](07_utility_functions.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)