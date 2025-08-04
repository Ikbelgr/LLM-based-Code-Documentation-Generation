# Chapter 2: Facial Recognition System
In the previous chapter, we explored [Customer Visit Tracking](01_customer_visit_tracking.md) and understood how it enables businesses to track customer visits. Now, let's dive deeper into the Facial Recognition System, a crucial component of the `Facial__RRecognition____Emotion__Detection-System` project.

## Understanding Facial Recognition System
The Facial Recognition System is designed to identify individuals based on their facial features. This technology is used in various applications, including security, surveillance, and customer visit tracking. In our project, it helps businesses to identify customers and track their visits.

Let's consider a simple use case: a retail store wants to identify its loyal customers and provide them with personalized offers. The Facial Recognition System can be used to identify these customers and trigger the offer delivery process.

## Key Concepts
To understand the Facial Recognition System, we need to break it down into key concepts:

1. **Face Detection**: The system detects faces in the video feed or images.
2. **Face Encoding**: The system generates a unique encoding for each detected face.
3. **Face Comparison**: The system compares the detected face encoding with known face encodings to identify the individual.

## How it Works
The Facial Recognition System is implemented using the `SimpleFacerec` class in the `simple_facerec.py` file. Here's a simplified overview of how it works:

### Step 1: Face Detection
The system detects faces in the video feed using the `face_recognition.face_locations` function.

```python
face_locations = face_recognition.face_locations(rgb_small_frame)
```

This code detects faces in the `rgb_small_frame` and returns their locations.

### Step 2: Face Encoding
The system generates a unique encoding for each detected face using the `face_recognition.face_encodings` function.

```python
face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
```

This code generates encodings for the detected faces.

### Step 3: Face Comparison
The system compares the detected face encoding with known face encodings to identify the individual.

```python
matches = face_recognition.compare_faces(encodings, face_encoding, tolerance=0.6)
```

This code compares the detected face encoding with the known face encodings and returns a match if the similarity is above the specified tolerance.

## Internal Implementation
Here's a high-level overview of the internal implementation:

```mermaid
sequenceDiagram
    participant VC as Video Capture
    participant SFR as SimpleFacerec
    participant DB as Database

    VC->>SFR: frame
    SFR->>SFR: detect_known_faces(frame)
    SFR->>DB: load_known_faces_from_db()
    SFR->>SFR: compare_faces(face_encoding, known_face_encodings)
    SFR->>DB: save_face_image(customer_id, face_image, timestamp, emotion)
```

In this sequence diagram, the `Video Capture` component captures the video feed and sends it to the `SimpleFacerec` component. The `SimpleFacerec` component detects faces, generates encodings, and compares them with known face encodings. It then saves the face image and other relevant details to the database.

## Code Walkthrough
Let's walk through the `detect_known_faces` method in the `SimpleFacerec` class.

```python
def detect_known_faces(self, frame):
    # ...
    face_locations = face_recognition.face_locations(rgb_small_frame)
    face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
    # ...
```

This code detects faces and generates encodings.

## Example Use Case
To use the Facial Recognition System, we can create an instance of the `SimpleFacerec` class and call the `detect_known_faces` method.

```python
sfr = SimpleFacerec()
sfr.load_known_faces_from_db()
face_locations, face_ids, emotions = sfr.detect_known_faces(frame)
```

This code detects faces in the `frame`, identifies the individuals, and detects their emotions.

## Conclusion
In this chapter, we explored the Facial Recognition System and understood how it identifies individuals based on their facial features. We broke down the system into key concepts, explained how it works, and walked through the internal implementation. In the next chapter, we will dive deeper into the [Emotion Detection Model](03_emotion_detection_model.md) and explore how it works.

