# Chapter 2: Web Scraping Core

In [Chapter 1: Data Schema (Computer Attributes)](01_data_schema__computer_attributes_.md), we defined the blueprint for the data we want to collect – our target attributes like `Brand`, `RAM`, and `Price`. We established *what* information we need. Now, we need to figure out *how* to actually get this information from the Tunisianet website automatically. Manually visiting hundreds of laptop pages and copying details is time-consuming and prone to errors. This chapter introduces the core mechanism to automate this: Web Scraping.

## 1. The Challenge: Accessing Web Data Programmatically

Imagine you need the price of a specific laptop, say the "HP Victus 15", listed on Tunisianet. You'd open your web browser, type `tunisianet.com.tn`, navigate to the laptop section, find the product, and look for the price element on the page.

**Use Case:** How can we make our program perform the equivalent of visiting a specific Tunisianet laptop page (e.g., `https://www.tunisianet.com.tn/pc-portable-tunisie/60601-pc-portable-hp-victus-15-fa0000nk-i5-12e-gen-8go-rtx-3050-4go.html`) and retrieve its underlying content (the HTML code) without using a graphical browser?

This is where the core concept of web scraping comes into play.

## 2. What is Web Scraping? The Digital Assistant Analogy

Web scraping is the process of using automated scripts or programs to **fetch** the content of web pages and then **extract** specific information from that content.

Think back to the digital assistant analogy from the introduction:

1.  **Fetching:** The assistant navigates to the specific web address (URL) you provide. Instead of displaying it visually like a browser, it downloads the raw source code (usually HTML) that makes up the page. This is the **core** part we focus on in this chapter.
2.  **Extracting:** The assistant then sifts through this downloaded code to find the specific pieces of information you asked for (like the price or brand) based on patterns or tags within the code. We'll dive deep into this extraction process in [Chapter 3: Data Extraction Focus (Portable Computers)](03_data_extraction_focus__portable_computers_.md).

This chapter focuses purely on the first step: **fetching** the web page content.

## 3. Fetching a Web Page: Making the Request

When your browser visits a URL, it sends an HTTP request (specifically, a GET request) to the website's server, asking for the content of that page. The server then sends back the page's content, typically as HTML.

We can simulate this process using programming libraries. In Python, a very popular library for this is `requests`.

Let's see how we can fetch the content of a hypothetical Tunisianet page:

```python
import requests # Import the library to handle web requests

# The URL of the page we want to fetch
target_url = "https://www.tunisianet.com.tn/pc-portable-tunisie/60601-pc-portable-hp-victus-15-fa0000nk-i5-12e-gen-8go-rtx-3050-4go.html" # Example URL

try:
    # Send a GET request to the URL
    response = requests.get(target_url)
    response.raise_for_status() # Check if the request was successful (e.g., no 404 error)

    # Get the HTML content from the response
    html_content = response.text

    # For now, just print the first 500 characters to see what we got
    print(f"Successfully fetched content. First 500 chars:\n{html_content[:500]}")

except requests.exceptions.RequestException as e:
    print(f"Error fetching URL {target_url}: {e}")

```

**Explanation:**

1.  `import requests`: We bring in the `requests` library.
2.  `target_url`: We define the specific web page we want to access.
3.  `requests.get(target_url)`: This is the core action. It sends the GET request to the server hosting Tunisianet.
4.  `response.raise_for_status()`: This is a good practice to check if the server responded successfully (e.g., status code 200 OK) or if there was an error (like 404 Not Found or 500 Server Error).
5.  `response.text`: If the request was successful, this attribute holds the entire HTML source code of the page as a string.
6.  `print(...)`: We display just the beginning of the HTML to confirm we received something.

**Expected Output (Conceptual):**

The output will be the start of a large block of HTML code, looking something like this (simplified):

```
Successfully fetched content. First 500 chars:
<!DOCTYPE html>
<html lang="fr-fr" >
<head>
    <meta charset="utf-8">
    <meta http-equiv="x-ua-compatible" content="ie=edge">
    <title>PC Portable HP Victus 15-FA0000NK / I5-12È GEN / 8GO / RTX 3050 4GO - tunisianet.com.tn</title>
    <meta name="description" content="PC Portable HP Victus 15-FA0000NK / I5-12È GEN / 8GO / RTX 3050 4GO">
    <meta name="keywords" content="">
    <link rel="canonical" href="https://www.tunisianet.com.tn/pc-portable-tunisie/60601-pc-porta...
```

This raw HTML is the foundation upon which the browser builds the visual page you see, and it's the raw material we'll use for data extraction later.

## 4. How Fetching Works Under the Hood

Let's visualize the simple interaction when our script fetches a page:

```mermaid
sequenceDiagram
    participant Script as Our Python Script
    participant RequestsLib as Requests Library
    participant TunisianetServer as Tunisianet.com.tn Server
    participant Internet as The Internet

    Script->>RequestsLib: Please GET content for `target_url`
    RequestsLib->>Internet: Format & Send HTTP GET Request for `target_url`
    Internet->>TunisianetServer: Deliver HTTP GET Request
    TunisianetServer->>TunisianetServer: Process request, find page content
    TunisianetServer->>Internet: Send HTTP Response (with HTML content)
    Internet->>RequestsLib: Deliver HTTP Response
    RequestsLib->>Script: Return Response object (containing HTML)
```

**Step-by-step:**

1.  **Request Initiation:** Our script calls `requests.get()`.
2.  **Request Formatting:** The `requests` library constructs a standard HTTP GET request, specifying the target URL and other necessary headers (like identifying itself).
3.  **Transmission:** The request travels over the internet to the Tunisianet server.
4.  **Server Processing:** The Tunisianet server receives the request, identifies the requested page (`/pc-portable-tunisie/60601-pc-portable...`), retrieves its content (HTML file), and prepares an HTTP response.
5.  **Response Transmission:** The server sends the HTTP response (containing the status code and the HTML content) back over the internet.
6.  **Response Reception:** The `requests` library receives the response.
7.  **Return to Script:** The library provides the `response` object (containing the HTML in `response.text`) back to our script.

This core fetching mechanism allows us to programmatically retrieve the raw data of any accessible web page.

**Important Note:** Websites can sometimes detect and block automated scraping. Responsible scraping involves respecting the website's `robots.txt` file (if present), sending requests at a reasonable rate to avoid overloading the server, and identifying your script with appropriate headers.

## 5. Conclusion

In this chapter, we explored the fundamental concept of the **Web Scraping Core**: the process of automatically **fetching** the raw HTML content of a web page. We saw how libraries like `requests` in Python allow our scripts to act like a simplified browser, sending requests to web servers and receiving the page's source code.

We now understand how to programmatically obtain the raw ingredients (the HTML) from Tunisianet's product pages. However, this HTML is a large, complex structure. Our next challenge is to learn how to navigate this structure and **extract** the specific pieces of data we defined in our schema (like the price, brand, and RAM) from within this raw HTML.

**Next:** [Chapter 3: Data Extraction Focus (Portable Computers)](03_data_extraction_focus__portable_computers_.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)