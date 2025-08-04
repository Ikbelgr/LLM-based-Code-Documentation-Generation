# Chapter 1: Database Setup

## Project Overview

This tutorial covers the `Facial-Recognition-and-Emotion-Detection-System`, a project designed to enhance customer experience by analyzing facial recognition and emotions. 

### Languages and Technologies
The project utilizes:
- Python (5 files)

### Codebase Statistics
| Metric | Value |
|--------|-------|
| Total Files | 5 |
| Total Lines | 374 |
| Languages | Python (5 files) |
| File Types | .py (5) |
| Classes | 1 |
| Functions | 12 |
| Methods | 0 |

### Per-file Statistics
| File | Type | Lines | Classes | Functions | Methods |
|------|------|-------|---------|-----------|---------|
| database_setup.py | .py | 51 | 0 | 1 | 0 |
| emotion_model.py | .py | 8 | 0 | 1 | 0 |
| simple_facerec.py | .py | 189 | 1 | 9 | 0 |
| video_capture.py | .py | 33 | 0 | 0 | 0 |
| view_db_contents.py | .py | 93 | 0 | 1 | 0 |

This overview provides context for understanding the scope and organization of our project. As we delve into each chapter, we'll build a comprehensive understanding of how this system operates.

## Introduction to Database Setup

In any application that handles data, having a well-structured database is crucial. This chapter will guide you through setting up an SQLite database for our facial recognition and emotion detection system. The database will store information about known customers, their facial encodings, visit records, and detected emotions. 

### Use Case: Customer Visit Tracking

Imagine a retail store wants to track customer visits and analyze their emotions. By setting up a database, the store can efficiently manage customer records and gain insights into their shopping behavior. This setup allows the store to recognize returning customers and understand their emotional responses during visits, ultimately enhancing customer satisfaction.

## Key Concepts

### 1. SQLite Database

SQLite is a lightweight, disk-based database that doesn't require a separate server process. It's ideal for our project because it is easy to set up and use, especially for local data storage.

### 2. Database Structure

To organize our data effectively, we will create several tables in our database:

- **known_faces**: Stores customer IDs and their facial encodings.
- **face_images**: Stores images of customers along with their emotions and timestamps.
- **visits**: Records each visit made by customers, tracking how often they visit.
- **visit_emotions**: Logs dominant emotions detected during each visit.

## Setting Up the Database

Let's start by creating our SQLite database and the necessary tables. Below is the code to accomplish this.

```python
import sqlite3

def setup_database():
    conn = sqlite3.connect('customer_visits.db')  # Connect to the database
    c = conn.cursor()

    # Create the known_faces table
    c.execute('''
        CREATE TABLE IF NOT EXISTS known_faces (
            customer_id TEXT PRIMARY KEY,
            face_encoding BLOB
        )
    ''')  # Creates a table for storing customer IDs and face encodings

    # Create the face_images table
    c.execute('''
        CREATE TABLE IF NOT EXISTS face_images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id TEXT,
            image BLOB,
            timestamp TEXT,
            emotion TEXT,
            FOREIGN KEY (customer_id) REFERENCES known_faces (customer_id)
        )
    ''')  # Creates a table for storing customer images and emotions

    # Create the visits table
    c.execute('''
        CREATE TABLE IF NOT EXISTS visits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id TEXT,
            visit_timestamp TEXT,
            visit_count INTEGER DEFAULT 1,
            FOREIGN KEY (customer_id) REFERENCES known_faces (customer_id)
        )
    ''')  # Keeps track of customer visits

    # Create the visit_emotions table
    c.execute('''
        CREATE TABLE IF NOT EXISTS visit_emotions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_id TEXT,
            timestamp TEXT,
            dominant_emotion TEXT,
            FOREIGN KEY (customer_id) REFERENCES known_faces (customer_id)
        )
    ''')  # Logs the dominant emotion during visits

    conn.commit()  # Save changes
    conn.close()  # Close the connection

if __name__ == "__main__":
    setup_database()  # Run the setup function
```

### Explanation of the Code

- **Connecting to the Database**: We establish a connection to an SQLite database named `customer_visits.db`.
- **Creating Tables**: We define the schema for our tables using SQL commands. Each table is created if it does not already exist.
- **Data Types**: We use BLOB for storing images and facial encodings, TEXT for timestamps and emotions, and INTEGER for IDs and counts.

## Internal Workflow

When you call the `setup_database` function, the following happens:

1. A connection to the database is established.
2. SQL commands are executed to create the necessary tables.
3. The changes are committed to save the data structure.
4. The connection to the database is closed.

```mermaid
sequenceDiagram
    participant U as User
    participant DB as Database
    participant C as Connection
    participant SQL as SQL Commands

    U->>C: Open connection to customer_visits.db
    C->>DB: Create tables (known_faces, face_images, visits, visit_emotions)
    SQL->>DB: Execute SQL commands
    DB-->>C: Confirm table creation
    C->>U: Close connection
```

## Conclusion

In this chapter, we learned how to set up an SQLite database for our facial recognition and emotion detection system. We created several tables to structure our data effectively, ensuring that information on customers and their visits is organized and easily retrievable.

With our database ready, we can now move on to the next step of our project, where we will explore facial recognition in more detail. Join me in the next chapter: [Facial Recognition](02_facial_recognition.md).

