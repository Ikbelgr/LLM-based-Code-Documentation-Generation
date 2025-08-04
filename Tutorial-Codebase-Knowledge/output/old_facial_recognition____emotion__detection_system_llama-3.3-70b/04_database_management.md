# Chapter 4: Database Management
In the previous chapter, [Emotion Detection Model](03_emotion_detection_model.md), we explored how to analyze facial expressions to determine emotions. Now, let's dive into Database Management, which stores and manages data related to customer visits and emotions.

Imagine you're building a system that can recognize and respond to human emotions in real-time. A central use case for this system is to capture video feed, detect faces, and analyze emotions to improve customer experience and satisfaction. To achieve this, we need a database to store information about customer visits, including their emotions and visit timestamps. This is where Database Management comes in.

## Motivation
The Database Management system solves the problem of storing and managing large amounts of data related to customer visits. It provides a centralized repository for customer information, allowing us to track visit patterns, analyze emotions, and improve customer experience.

## Key Concepts
To understand Database Management, let's break it down into key concepts:

* **Database**: A collection of organized data that can be easily accessed and managed.
* **Tables**: A way to organize data into rows and columns, making it easy to store and retrieve information.
* **Queries**: A way to retrieve specific data from the database, using conditions and filters.

## Using Database Management
To use Database Management, we need to:

1. Create a database with tables for customer information, visit data, and emotions.
2. Insert data into the tables, using queries to retrieve and update information.
3. Use queries to analyze data, such as retrieving visit patterns and dominant emotions.

Here's an example code snippet:
```python
import sqlite3

# Connect to the database
conn = sqlite3.connect('customer_visits.db')
c = conn.cursor()

# Create a table for customer information
c.execute '''CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY,
    name TEXT
)'''

# Insert a customer into the table
c.execute("INSERT INTO customers (customer_id, name) VALUES ('C001', 'John Doe')")

# Commit the changes and close the connection
conn.commit()
conn.close()
```
This code creates a table for customer information and inserts a customer into the table.

## Internal Implementation
Let's take a look at what happens under the hood when we interact with the database. Here's a simple sequence diagram:
```mermaid
sequenceDiagram
    participant DB as Database
    participant QR as Query Runner
    participant UI as User Interface
    UI->>QR: Send query
    QR->>DB: Execute query
    DB->>QR: Return results
    QR->>UI: Display results
```
This sequence diagram illustrates the process of sending a query, executing it, and returning the results.

## Code Implementation
The internal implementation of Database Management can be found in the `database_setup.py` file. Here's an example code snippet:
```python
def setup_database():
    conn = sqlite3.connect('customer_visits.db')
    c = conn.cursor()

    # Create tables for customer information, visit data, and emotions
    c.execute '''CREATE TABLE IF NOT EXISTS customers (
        customer_id TEXT PRIMARY KEY,
        name TEXT
    )'''

    c.execute '''CREATE TABLE IF NOT EXISTS visits (
        visit_id INTEGER PRIMARY KEY,
        customer_id TEXT,
        visit_timestamp TEXT,
        FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
    )'''

    c.execute '''CREATE TABLE IF NOT EXISTS emotions (
        emotion_id INTEGER PRIMARY KEY,
        visit_id INTEGER,
        emotion TEXT,
        FOREIGN KEY (visit_id) REFERENCES visits (visit_id)
    )'''

    conn.commit()
    conn.close()
```
This code creates tables for customer information, visit data, and emotions.

## Conclusion
In this chapter, we learned about Database Management, which stores and manages data related to customer visits and emotions. We broke down the concept into key concepts, explained how to use it, and walked through the internal implementation. In the next chapter, we will explore how to use the data stored in the database to improve customer experience and satisfaction.

