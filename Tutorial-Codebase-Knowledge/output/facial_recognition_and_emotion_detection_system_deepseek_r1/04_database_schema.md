# Chapter 4: Database Schema

<think>Okay, I need to create Chapter 4 about the Database Schema for the Facial Recognition and Emotion Detection System. Let me start by reviewing the user's instructions and the context from previous chapters.

First, the heading should be "# Chapter 4: Database Schema". Since this is Chapter 4, I should transition from Chapter 3, which covered emotion detection. The user mentioned that the database stores customer face data, visit history, and emotion records using SQLite.

The motivation section needs to explain why a structured database is important. A use case example could be tracking customer visits and emotions over time for business insights. I'll describe how the schema organizes data efficiently for quick access and analysis.

Key concepts include the tables: known_faces, face_images, visits, and visit_emotions. Each table's purpose and columns should be explained. Use analogies like a filing system for different data types.

Next, explain how to use the database schema. The code from database_setup.py shows creating tables. I'll simplify the SQL snippets, showing table structures with comments. Also, include examples of inserting and querying data.

For internal implementation, create a sequence diagram using mermaid. Participants could be Application, Database, and Tables. Show the flow from face detection to data storage in respective tables.

Then, dive into the code from database_setup.py, highlighting the CREATE TABLE statements. Simplify the code to show each table's structure, emphasizing primary keys and foreign keys.

Link to the previous chapters where data is generated (Chapters 1-3) and explain how they interact with the database. Use Markdown links as specified.

Use analogies throughout, like comparing the database to a library system where each table is a different section. Ensure code examples are minimal and explained clearly, keeping them under 20 lines.

Check that all sections are covered: transition, motivation, key concepts, usage, internal implementation with diagram and code, and conclusion with a summary.

Make sure the tone is professional yet beginner-friendly, avoiding jargon. Reference the previous chapters appropriately and ensure the flow is logical.</think>

# Chapter 4: Database Schema

## The Memory Bank of Recognition
After [detecting faces and emotions](03_emotion_detection_model.md), we need a reliable way to store customer interactions - this is where our database design shines. Imagine a library system that instantly recalls every customer's visit history and emotional patterns, enabling personalized service through organized data storage.

![Database analogy](https://via.placeholder.com/600x200.png?text=Data+Organization+→+Business+Insights)

## Core Data Tables
Our SQLite database uses four key tables:

1. **Known Faces Registry** (Customer DNA)
```sql
CREATE TABLE known_faces (
    customer_id TEXT PRIMARY KEY,
    face_encoding BLOB
);
```

2. **Visit History Ledger** (Customer Check-ins)
```sql
CREATE TABLE visits (
    id INTEGER PRIMARY KEY,
    customer_id TEXT,
    visit_timestamp TEXT,
    visit_count INTEGER
);
```

3. **Emotion Journal** (Mood Timeline)
```sql
CREATE TABLE visit_emotions (
    id INTEGER PRIMARY KEY,
    customer_id TEXT,
    timestamp TEXT,
    dominant_emotion TEXT
);
```

4. **Face Image Archive** (Visual References)
```sql
CREATE TABLE face_images (
    id INTEGER PRIMARY KEY,
    customer_id TEXT,
    image BLOB,
    timestamp TEXT,
    emotion TEXT
);
```

## Data Flow in Action
Here's how information moves through the system:

```mermaid
sequenceDiagram
    participant Camera as Live Detection
    participant App as Application
    participant DB as Database
    
    Camera->>App: Face + Emotion Detected
    App->>DB: 1. Store Face Encoding (known_faces)
    App->>DB: 2. Log Visit (visits)
    App->>DB: 3. Record Emotion (visit_emotions)
    App->>DB: 4. Save Snapshot (face_images)
    DB-->>App: Confirm Storage
```

## Implementation Blueprint
The database setup uses this structure from `database_setup.py`:

```python
# Simplified database creation
import sqlite3

def setup_database():
    conn = sqlite3.connect('customer_visits.db')
    c = conn.cursor()
    
    # Create all tables
    c.execute('''CREATE TABLE known_faces (
                 customer_id TEXT PRIMARY KEY,
                 face_encoding BLOB)''')
    
    c.execute('''CREATE TABLE visits (
                 id INTEGER PRIMARY KEY,
                 customer_id TEXT,
                 visit_timestamp TEXT)''')
    
    conn.commit()
    conn.close()
```

Key relationships:
- `customer_id` links all tables
- `BLOB` stores binary face encodings/images
- Timestamps use ISO format for sorting

## Practical Usage Examples

**1. Registering a New Customer**
```python
# When new face is detected
conn = sqlite3.connect('customer_visits.db')
c = conn.cursor()
c.execute('INSERT INTO known_faces VALUES (?, ?)', 
          (new_id, face_encoding))
conn.commit()
```

**2. Recording a Visit with Emotion**
```python
# During each recognition
visit_data = (customer_id, datetime.now().isoformat())
emotion_data = (customer_id, datetime.now().isoformat(), 'Happy')

c.execute('INSERT INTO visits VALUES (NULL, ?, ?)', visit_data)
c.execute('INSERT INTO visit_emotions VALUES (NULL, ?, ?, ?)', emotion_data)
```

**3. Generating Customer Insights**
```sql
-- Get frequent visitors with mood trends
SELECT visits.customer_id, 
       COUNT(*) as total_visits,
       visit_emotions.dominant_emotion
FROM visits
JOIN visit_emotions ON visits.customer_id = visit_emotions.customer_id
GROUP BY visits.customer_id;
```

## Schema Optimization Tips
- **Indexing**: Speed up customer lookups
```sql
CREATE INDEX idx_customer ON visits(customer_id);
```
- **Data Pruning**: Remove old records periodically
```sql
DELETE FROM face_images 
WHERE timestamp < date('now','-6 months');
```
- **Backups**: Schedule regular database copies

## Conclusion: Data-Driven Decisions
You've now seen how our database serves as the system's long-term memory. By combining face recognition ([Chapter 2](02_face_encoding_matching.md)) with emotion analysis ([Chapter 3](03_emotion_detection_model.md)), this schema enables powerful customer analytics.

Next Steps: With all components in place, future chapters could explore advanced topics like [Data Visualization](05_data_visualization.md) or [System Integration](06_system_integration.md).

