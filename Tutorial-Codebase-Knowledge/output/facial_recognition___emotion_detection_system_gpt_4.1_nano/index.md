# Tutorial: Facial-Recognition---Emotion-Detection-System


## Project Overview

This tutorial covers `Facial-Recognition---Emotion-Detection-System`, a project consisting of 5 files with approximately 374 lines of code.

### Languages and Technologies
The project uses the following programming languages: Python (5 files).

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

This overview provides context for understanding the scope and organization of the `Facial-Recognition---Emotion-Detection-System` project. As we proceed through the tutorial, we'll explore each key abstraction to build a comprehensive understanding of how the project works.


This project uses **facial recognition** to find faces in video and identify known customers.
It then uses a *machine learning model* to detect their emotions.
The system tracks customer visits and stores visit times and detected emotions in a **database** to help businesses understand customer behavior.


**Source Repository:** [https://github.com/ikbelghr/Facial-Recognition---Emotion-Detection-System](https://github.com/ikbelghr/Facial-Recognition---Emotion-Detection-System)

```mermaid
flowchart TD
    A0["Facial Recognition Module"]
    A1["Customer Database"]
    A2["Face Encoding"]
    A3["Trained Machine Learning Model"]
    A4["Real-time Video Processing"]
    A5["Visit and Emotion Tracking"]
    A4 -- "Provides Frames" --> A0
    A0 -- "Generates & Uses" --> A2
    A0 -- "Uses Model" --> A3
    A0 -- "Accesses Data" --> A1
    A0 -- "Performs Tracking" --> A5
    A5 -- "Stores Data In" --> A1
    A2 -- "Is Stored In" --> A1
```

## Chapters

1. [Real-time Video Processing](01_real_time_video_processing.md)
2. [Facial Recognition Module](02_facial_recognition_module.md)
3. [Customer Database](03_customer_database.md)
4. [Visit and Emotion Tracking](04_visit_and_emotion_tracking.md)
5. [Face Encoding](05_face_encoding.md)
6. [Trained Machine Learning Model](06_trained_machine_learning_model.md)
