# Chapter 4: Customer Visit Tracking

In the previous chapter, we explored how to detect emotions using facial recognition. Now, we will expand on this by focusing on **Customer Visit Tracking**. This abstraction plays a crucial role in understanding customer behavior by recording visit timestamps and the number of visits in our database. 

## Use Case: Retail Store Analysis

Imagine a retail store that wishes to enhance its customer service. By tracking customer visits, the store can identify returning customers, understand their shopping patterns, and tailor marketing strategies accordingly. For instance, if a customer visits frequently, the store might offer them personalized promotions, enhancing their shopping experience and increasing customer loyalty.

## Key Concepts

To effectively implement customer visit tracking, let’s break down the key concepts:

### 1. Visit Tracking

Visit tracking involves recording when a customer enters the store. Each visit is logged with a timestamp, allowing businesses to analyze customer frequency and behavior over time.

### 2. Database Storage

Storing visit data in a database is essential for analysis. This enables businesses to retrieve and analyze visit patterns easily.

### 3. Data Analysis

Analyzing the collected data helps in identifying trends. For instance, if visits spike during certain hours or days, the store can adjust staffing or promotions accordingly.

## Implementing Customer Visit Tracking

Let’s see how we can implement customer visit tracking in our system. Below is a simple function that records a visit in the database.

```python
import sqlite3
from datetime import datetime

def record_visit(customer_id):
    conn = sqlite3.connect('customer_visits.db')
    c = conn.cursor()
    
    # Get current timestamp
    visit_timestamp = datetime.now().isoformat()

    # Insert or update visit record
    c.execute('''
        INSERT INTO visits (customer_id, visit_timestamp)
        VALUES (?, ?)
        ON CONFLICT(customer_id) 
        DO UPDATE SET visit_count = visit_count + 1, visit_timestamp = ?
    ''', (customer_id, visit_timestamp, visit_timestamp))

    conn.commit()
    conn.close()
```

This function connects to the database and records a visit for a given customer ID. If the customer already exists in the database, it updates their visit count and timestamp.

### Explanation of the Code

- **Connecting to the Database**: We establish a connection to the `customer_visits.db`.
- **Current Timestamp**: We retrieve the current date and time to log when the visit occurred.
- **Inserting or Updating Records**: We insert a new visit record or update the existing record if the customer ID is already present.

### Internal Workflow

When a customer visits the store, the following steps occur:

1. **Log Visit**: The system captures the customer ID and the current timestamp.
2. **Database Insert/Update**: The visit information is inserted or updated in the visits table.
3. **Commit Changes**: The changes are saved to the database.

```mermaid
sequenceDiagram
    participant C as Customer
    participant S as Store System
    participant DB as Database

    C->>S: Customer enters store
    S->>DB: Record visit with timestamp
    DB-->>S: Confirm visit recorded
```

### Internal Implementation

In our database, we have a `visits` table that stores the visit records. Here’s how the table is structured:

```sql
CREATE TABLE IF NOT EXISTS visits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id TEXT,
    visit_timestamp TEXT,
    visit_count INTEGER DEFAULT 1,
    FOREIGN KEY (customer_id) REFERENCES known_faces (customer_id)
)
```

This table contains:
- **id**: Unique identifier for each visit record.
- **customer_id**: The ID of the customer making the visit.
- **visit_timestamp**: The time when the visit occurred.
- **visit_count**: How many times this customer has visited.

### Example Usage

Here’s how you might call the `record_visit` function:

```python
record_visit('customer_123')
```

This line would log a visit for a customer with the ID `customer_123`, incrementing their visit count and updating the timestamp in the database.

## Conclusion

In this chapter, we learned how to implement customer visit tracking, allowing businesses to log and analyze customer visits effectively. By understanding visit patterns, businesses can tailor their services and marketing strategies to enhance customer satisfaction.

Now that we have an effective tracking mechanism in place, we will explore [Video Capture](05_video_capture.md) in the next chapter, which will allow us to gather real-time data for our system.

