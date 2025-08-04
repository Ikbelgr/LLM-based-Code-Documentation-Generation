# Chapter 1: Customer Visit Tracking
In this chapter, we will explore the concept of Customer Visit Tracking, a crucial feature of the `Facial__RRecognition____Emotion__Detection-System` project. This feature enables businesses to track and record customer visits, including the time of visit and emotional state during the visit.

## Understanding Customer Visit Tracking
Customer Visit Tracking is essential for businesses to understand their customers' behavior and preferences. By tracking customer visits, businesses can identify patterns, improve service delivery, and enhance the overall shopping experience.

Let's consider a simple use case: a retail store wants to understand how customers react to their new marketing campaign. By using the Customer Visit Tracking feature, the store can track customer visits, analyze their emotions, and adjust their marketing strategy accordingly.

## Key Concepts
To understand Customer Visit Tracking, we need to break it down into key concepts:

1. **Customer Identification**: The system identifies customers using facial recognition.
2. **Visit Recording**: The system records the time of visit and other relevant details.
3. **Emotion Detection**: The system analyzes the customer's emotional state during the visit.

## How it Works
The Customer Visit Tracking feature is implemented using the `SimpleFacerec` class in the `simple_facerec.py` file. Here's a simplified overview of how it works:

### Step 1: Customer Identification
The system uses facial recognition to identify customers. The `detect_known_faces` method in `SimpleFacerec` class detects faces in the video feed and matches them with known faces in the database.

```python
face_locations, face_ids, emotions = self.detect_known_faces(frame)
```

This code detects faces in the `frame`, identifies the customers, and detects their emotions.

### Step 2: Visit Recording
When a customer is identified, the system records the time of visit and other relevant details. The `save_face_image` method saves the face image with a timestamp and emotion label.

```python
self.save_face_image(name, face_image, now, emotion_label)
```

This code saves the face image with the customer's ID, timestamp, and emotion label.

### Step 3: Emotion Detection
The system analyzes the customer's emotional state during the visit using the `emotion_model`. The `detect_known_faces` method predicts the emotion of the detected face.

```python
emotion_prediction = self.emotion_model.predict(face_image_array)
emotion_label_index = np.argmax(emotion_prediction)
emotion_label = emotion_labels.get(emotion_label_index, "Unknown")
```

This code predicts the emotion of the detected face and assigns an emotion label.

## Internal Implementation
Here's a high-level overview of the internal implementation:

```mermaid
sequenceDiagram
    participant Camera as Video Capture
    participant SFR as SimpleFacerec
    participant DB as Database

    Camera->>SFR: frame
    SFR->>SFR: detect_known_faces(frame)
    SFR->>DB: save_face_image(customer_id, face_image, timestamp, emotion)
    SFR->>DB: update_dominant_emotion(customer_id, emotion)
```

In this sequence diagram, the `Video Capture` component captures the video feed and sends it to the `SimpleFacerec` component. The `SimpleFacerec` component detects faces, identifies customers, and detects their emotions. It then saves the face image and updates the dominant emotion in the database.

## Database Schema
The database schema is defined in the `database_setup.py` file. The relevant tables for Customer Visit Tracking are `face_images` and `visit_emotions`.

```python
c.execute('''
    CREATE TABLE IF NOT EXISTS face_images (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id TEXT,
        image BLOB,
        timestamp TEXT,
        emotion TEXT,
        FOREIGN KEY (customer_id) REFERENCES known_faces (customer_id)
    )
''')

c.execute('''
    CREATE TABLE IF NOT EXISTS visit_emotions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id TEXT,
        timestamp TEXT,
        dominant_emotion TEXT,
        FOREIGN KEY (customer_id) REFERENCES known_faces (customer_id)
    )
''')
```

These tables store the face images with timestamps and emotions, as well as the dominant emotions for each visit.

## Conclusion
In this chapter, we explored the Customer Visit Tracking feature of the `Facial__RRecognition____Emotion__Detection-System` project. We understood how the system identifies customers, records visits, and detects emotions. We also looked at the internal implementation and database schema.

In the next chapter, we will dive deeper into the [Facial Recognition System](02_facial_recognition_system.md) and explore how it works.

