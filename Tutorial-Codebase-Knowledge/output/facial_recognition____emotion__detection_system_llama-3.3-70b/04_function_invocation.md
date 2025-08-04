# Chapter 4: Function Invocation
In the previous chapter, [Image Display](03_image_display.md), we learned how to display an image using OpenCV, showing customer information. Now, let's talk about how to call a function to display customer data, which is where Function Invocation comes in.

Imagine you are building a system that can detect faces and emotions from a video stream and display the customer's information. To display the customer's data, we need to call a function that can retrieve and display the data. This is where Function Invocation comes in.

## Motivation
Function Invocation is a crucial component of the `Facial__recognition____Emotion__Detection-System` project. It allows us to reuse code and make our program more modular and efficient. By calling a function to display customer data, we can simplify our code and make it easier to maintain.

## Key Concepts
To understand Function Invocation, we need to break it down into key concepts:

* **Function**: A block of code that can be called multiple times from different parts of a program.
* **Function Call**: The act of calling a function to execute its code.

## Using Function Invocation
To use Function Invocation, we can follow these steps:
```python
def view_database():
    # Retrieve customer data from database
    customer_data = retrieve_customer_data()
    # Display customer data
    display_customer_data(customer_data)

# Call the view_database function
view_database()
```
In this example, we define a function `view_database` that retrieves customer data from a database and displays it. We then call the `view_database` function to execute its code.

## Internal Implementation
To understand what's under the hood, let's take a look at the internal implementation of Function Invocation. Here's a simple sequence diagram:
```mermaid
sequenceDiagram
    participant Main Program as Main Program
    participant Function as Function
    participant Database as Database

    Main Program->>Function: Call view_database function
    Function->>Database: Retrieve customer data
    Database->>Function: Return customer data
    Function->>Main Program: Display customer data
```
In this diagram, we can see that the main program calls the `view_database` function, which retrieves customer data from the database and displays it.

Let's dive deeper into the code for the internal implementation. In the `database.py` file, we have a function called `retrieve_customer_data` that handles retrieving customer data from the database. Here's an example of how to use this function:
```python
from database import retrieve_customer_data

def view_database():
    # Retrieve customer data from database
    customer_data = retrieve_customer_data()
    # Display customer data
    display_customer_data(customer_data)
```
In this example, we import the `retrieve_customer_data` function from the `database.py` file and use it to retrieve customer data in the `view_database` function.

## Conclusion
In this chapter, we learned about Function Invocation and how it is used to call a function to display customer data. We covered the key concepts of functions and function calls, and we saw an example of how to use Function Invocation to simplify our code. We also took a look at the internal implementation of Function Invocation and saw an example of how to use the `retrieve_customer_data` function. In the next chapter, we will talk about [Emotion Detection](05_emotion_detection.md).

