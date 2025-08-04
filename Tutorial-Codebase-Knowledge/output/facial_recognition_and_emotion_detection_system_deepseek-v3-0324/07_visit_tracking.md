# Chapter 7: Visit Tracking

## The Customer Journey Map

Following our deep dive into [Database Management](06_database_management.md), we now reach the system's ability to track customer journeys over time. Imagine a boutique hotel where the concierge not only recognizes returning guests but remembers "Ms. Smith prefers room 214 and always visits the spa after check-in." Our visit tracking provides this digital memory, recording each customer interaction with timestamps and emotional context.

## Why Visit Tracking Matters

Visit tracking transforms one-time recognition into longitudinal customer understanding by:
1. **Identifying regulars**: Spotting frequent visitors automatically
2. **Analyzing patterns**: Discovering preferred times and emotional trends
3. **Personalizing service**: Enabling "Welcome back" experiences

## Key Concepts in Visit Tracking

### 1. Visit Recording
Each recognized face triggers a timestamped record:

```python
# When face is recognized
now = datetime.now().isoformat()
cursor.execute('''
    INSERT INTO visits (customer_id, visit_timestamp)
    VALUES (?, ?)
''', (customer_id, now))
```

This simple operation:
1. Gets current timestamp
2. Stores with customer ID
3. Creates permanent visit record

### 2. Visit Counting
The system automatically tracks return visits:

```python
# Update visit count
cursor.execute('''
    UPDATE visits 
    SET visit_count = visit_count + 1
    WHERE customer_id = ?
''', (customer_id,))
```

This increments the counter each time the customer returns.

### 3. Emotional Context
Each visit records the dominant emotion:

```python
# Record emotional state
dominant_emotion = "Happy"  # From emotion detection
cursor.execute('''
    INSERT INTO visit_emotions 
    (customer_id, timestamp, dominant_emotion)
    VALUES (?, ?, ?)
''', (customer_id, now, dominant_emotion))
```

This creates an emotional timeline for analysis.

## How Visit Tracking Works

```mermaid
sequenceDiagram
    participant Camera
    participant FR as Facial Recognition
    participant DB as Database
    participant Analytics
    
    Camera->>FR: Live video frame
    FR->>DB: Query customer ID
    DB->>FR: Return match
    FR->>DB: Record new visit
    FR->>DB: Save emotion
    DB->>Analytics: Visit history available
```

1. Camera captures customer
2. System recognizes face
3. Database confirms identity
4. New visit recorded
5. Emotion saved
6. Analytics gain insights

## Implementation in Our System

The complete visit handling in `simple_facerec.py`:

```python
def handle_visit(self, customer_id):
    conn = sqlite3.connect('customer_visits.db')
    cursor = conn.cursor()
    
    # Record visit
    now = datetime.now().isoformat()
    cursor.execute('''
        INSERT INTO visits 
        (customer_id, visit_timestamp)
        VALUES (?, ?)
    ''', (customer_id, now))
    
    # Update count
    cursor.execute('''
        UPDATE visits 
        SET visit_count = visit_count + 1
        WHERE customer_id = ?
    ''', (customer_id,))
    
    conn.commit()
    conn.close()
```

Key operations:
1. Opens database connection
2. Records precise timestamp
3. Updates visit counter
4. Commits changes safely

## Real-World Example: Coffee Shop Regular

Consider a café scenario:
1. 8:00 AM: Customer arrives "Happy" - system records first visit
2. 8:15 AM: Returns for pastry "Surprised" - counts as same visit
3. Next day: Returns "Neutral" - counts as new visit

```python
# During recognition
if is_new_visit(customer_id):
    record_new_visit(customer_id)
else:
    update_current_visit(customer_id)

record_emotion(customer_id, detected_emotion)
```

## Analyzing Visit Data

The system provides valuable reports:

```mermaid
pie
    title Customer Emotions (Last 30 Visits)
    "Happy" : 15
    "Neutral" : 10
    "Sad" : 3
    "Angry" : 2
```

Example insights:
- 75% positive experiences
- Rare anger triggers alerts
- Neutral moments indicate service gaps

## Conclusion

You've now seen how visit tracking transforms facial recognition into a powerful customer intelligence tool by recording timestamps, counting visits, and contextualizing emotions. We've covered the recording process, counting mechanism, and emotional context - completing our system's ability to understand customer journeys over time.

In our next chapter, we'll explore how to deploy this complete system into real-world environments.

