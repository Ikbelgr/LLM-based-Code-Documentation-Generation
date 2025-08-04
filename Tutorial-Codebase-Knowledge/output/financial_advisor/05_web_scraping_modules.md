# Chapter 5: Web Scraping Modules

Welcome back! In [Chapter 4: Data Collection Service](04_data_collection_service.md), we learned about the service responsible for triggering the collection of financial data. We saw how it receives a request, like "get bond data," and then initiates the process. But how does that process *actually* get the data from external websites or sources?

That's where our **Web Scraping Modules** come in. They are the "field researchers" doing the actual digging!

## What's the Big Idea? Specialized Data Extractors

Imagine you need the latest government bond yields from the Trading Economics website, or the current prices of the top 100 US tech stocks from Yahoo Finance. These websites present data in specific ways – tables, lists, charts. You can't just download a neat file; you need to "look" at the page and pull out the specific numbers you need.

**Web Scraping Modules** are Python scripts designed to do exactly this. Each module is like a specialized little robot, programmed to:

1.  Visit a *specific* website (like Yahoo Finance) or use a specific data feed (like the Alpha Vantage API).
2.  Navigate the page if necessary (click buttons, select options).
3.  Identify the *exact* pieces of information needed (e.g., the yield column in a bond table, the stock price).
4.  Extract this information and put it into a structured format (like a list or dictionary) that our application can easily understand.

**Use Case:** Our [Data Collection Service](04_data_collection_service.md) gets a request to fetch the latest global bond yields. It activates the `bonds_scraper.py` module. This module then automatically opens the Trading Economics bond page, finds all the bond tables, reads the yield values for each country, and returns this data neatly organized.

## Key Tools of the Trade

These scraper modules use a few key Python libraries to do their job:

1.  **Selenium:** Think of Selenium as a robot arm that controls a real web browser (like Chrome or Edge, but often run invisibly in the background - "headless"). It can:
    *   Open a URL.
    *   Click buttons or links.
    *   Fill out forms or select options from dropdown menus.
    *   Wait for parts of the page to load (especially on modern websites where data appears dynamically).
    *   Read the content of the web page.
    *   *Crucial for websites that require interaction or load data using JavaScript.*

2.  **BeautifulSoup:** Once Selenium (or sometimes a simpler tool) fetches the raw HTML code of a web page, BeautifulSoup acts like a skilled archaeologist. It helps parse the complex structure of HTML and makes it easy to find specific elements, like:
    *   All rows in a table (`<table>`).
    *   All links (`<a>`).
    *   Elements with specific IDs or classes (like `<div class="price">`).
    *   It's great for extracting data once you have the page's source code.

3.  **Requests:** For simpler cases, especially when dealing with **APIs** (Application Programming Interfaces), we don't need a full browser simulation. An API is like a direct data request line offered by a service. The `requests` library lets us make these direct calls. We send a request to a specific API URL (often with a secret key) and get structured data (usually JSON) back directly. Much simpler than scraping a visual webpage!

4.  **Configuration Files (JSON):** Look at the `config_*.json` files provided in the previous chapter's context (like `config_stock.json`, `config_etf.json`). These files store important details needed by the scrapers, such as:
    *   The exact web page URL to visit.
    *   **XPaths:** These are like precise addresses to locate specific elements on a web page (e.g., the location of the "Next Page" button or the data table). Storing these in config files makes the scrapers easier to update if a website changes its layout.
    *   API keys (though these are often better stored securely as environment variables).
    *   Column names for the data being extracted.

5.  **External APIs (e.g., Alpha Vantage):** Some services, like Alpha Vantage (used in `commodities.py`), provide official APIs for accessing their data. This is often more reliable and efficient than scraping their website. We use the `requests` library to interact with these APIs, usually requiring an API key for authentication.

## How They Work: Scraping Bond Data

Let's revisit the use case: fetching bond data using `bonds_scraper.py`.

1.  **Trigger:** The [Data Collection Service](04_data_collection_service.md) calls the `scrape()` function inside `services/data_collection/scripts/bonds_scraper.py`.
2.  **Initialize Browser:** The script uses Selenium to start a hidden web browser instance.
3.  **Navigate:** The Selenium-controlled browser opens the URL `https://tradingeconomics.com/bonds`.
4.  **Wait:** The script waits for the page to fully load, ensuring the bond data tables are present.
5.  **Locate Tables:** It looks for specific HTML tables on the page using predefined XPaths (in this script, they are hardcoded, but other scrapers use config files).
6.  **Extract Data:** For each table found:
    *   It finds all the rows (`<tr>`).
    *   For each row, it finds all the data cells (`<td>`).
    *   It extracts the text content from each cell.
7.  **Structure Data:** It organizes the extracted text (country name, yield, change, etc.) into a list of Python dictionaries, using predefined headers.
8.  **Cleanup:** The script closes the Selenium browser.
9.  **Return:** It converts the list of dictionaries into a JSON string and returns it to the [Data Collection Service](04_data_collection_service.md).

**Input:** The URL (or configuration telling the script which URL/API to use).
**Output:** A JSON string containing the scraped data (e.g., `[{"Country": "USA", "Yield": "4.5%", ...}, {"Country": "Germany", "Yield": "2.8%", ...}]`).

## Under the Hood: A Peek at `bonds_scraper.py`

Let's look at simplified snippets from `services/data_collection/scripts/bonds_scraper.py`.

**1. Setting up the Browser (`setup_driver`)**

This function prepares the invisible ("headless") browser controlled by Selenium.

```python
# Simplified from bonds_scraper.py
from selenium import webdriver
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
import os

def setup_driver(timeout: int = 30) -> webdriver.Edge:
    """Initialize the WebDriver for Edge."""
    edge_options = Options()
    edge_options.use_chromium = True
    edge_options.add_argument("--headless") # Run without opening a visible window
    edge_options.add_argument("--disable-gpu")
    edge_options.add_argument("--no-sandbox")
    # ... other arguments to make it run smoothly ...

    # Determine path to the browser driver executable
    driver_path = "./config/msedgedriver" # Relative path
    if os.name == 'nt': # If on Windows, add .exe
        driver_path += ".exe"

    service = Service(os.path.abspath(driver_path)) # Specify driver location
    driver = webdriver.Edge(service=service, options=edge_options)
    driver.implicitly_wait(timeout) # Tell driver to wait if element not found
    logger.info("WebDriver initialized successfully.")
    return driver
```

*   `Options()`: We configure the browser, notably `--headless` so it doesn't pop up a window.
*   `driver_path`: Locates the `msedgedriver` file needed to control Microsoft Edge.
*   `Service()`: Tells Selenium where to find the driver.
*   `webdriver.Edge()`: Creates the actual browser control object.
*   `implicitly_wait()`: A safety net – tells the driver to wait a bit if it can't find an element immediately.

**2. The Main Scraping Logic (`scrape`)**

This function orchestrates the process.

```python
# Simplified from bonds_scraper.py
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import json

def scrape(url="https://tradingeconomics.com/bonds"):
    """Scrape bond data tables using Selenium."""
    driver = setup_driver() # Get the initialized browser
    scraped_data = []
    try:
        driver.get(url) # Go to the bond page
        logger.info(f"Opened URL: {url}")

        # Wait until the main body of the page is loaded
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.TAG_NAME, 'body'))
        )

        # List of "addresses" (XPaths) for the bond tables
        table_xpaths = [
            '/html/body/.../table', # Simplified XPath for table 1
            '/html/body/.../table', # Simplified XPath for table 2
            # ... more table XPaths ...
        ]

        for i, xpath in enumerate(table_xpaths):
            logger.info(f"Processing table {i+1}")
            try:
                # Find the table element using its XPath
                table = WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.XPATH, xpath))
                )
                # Define headers for the data
                headers = ["", 'Country', 'Yield', 'Day', ...]

                # Find all rows (<tr> tags) within this table
                rows = table.find_elements(By.XPATH, './/tr')
                for row in rows:
                    # Find all cells (<td> tags) within this row
                    cells = row.find_elements(By.XPATH, './/td')
                    # Get the text from each cell
                    row_data = [cell.text for cell in cells]
                    if row_data: # If we got data
                        # Combine headers and data into a dictionary
                        scraped_data.append(dict(zip(headers, row_data)))
            except Exception as e:
                logger.error(f"Table {i+1} not found or error: {e}")
                continue # Skip to the next table

    except Exception as e:
        logger.error(f"An error occurred: {e}")
        return json.dumps({"error": str(e)}) # Return error if fails
    finally:
        driver.quit() # IMPORTANT: Always close the browser

    if scraped_data:
        return json.dumps(scraped_data) # Convert list of dicts to JSON
    else:
        return json.dumps({"error": "No data extracted"})
```

*   `driver.get(url)`: Navigates the browser.
*   `WebDriverWait(...).until(...)`: Waits for a specific condition (like an element appearing) before proceeding. This is crucial for dynamic pages.
*   `EC.presence_of_element_located((By.XPATH, xpath))`: The condition to wait for – checks if an element matching the `xpath` exists.
*   `table.find_elements(By.XPATH, './/tr')`: Finds all elements matching the XPath *within* the `table` element.
*   `cell.text`: Gets the visible text content of an element.
*   `dict(zip(headers, row_data))`: A neat Python trick to create a dictionary mapping header names to the extracted cell data for that row.
*   `driver.quit()`: Cleans up and closes the browser instance.
*   `json.dumps()`: Converts the Python list of dictionaries into a JSON formatted string.

**Flow Diagram:**

```mermaid
sequenceDiagram
    participant DCS as Data Collection Service
    participant BS as Bonds Scraper (bonds_scraper.py)
    participant SWD as Selenium WebDriver
    participant TE as Trading Economics Website

    DCS->>BS: Call scrape()
    BS->>SWD: Initialize driver (start headless browser)
    SWD->>BS: Driver ready
    BS->>SWD: driver.get("tradingeconomics.com/bonds")
    SWD->>TE: Request page
    TE->>SWD: Send page HTML/resources
    SWD->>BS: Page loaded
    BS->>SWD: Find table elements (using XPaths)
    SWD->>SWD: Locate elements in HTML
    SWD->>BS: Return table elements
    BS->>SWD: For each table, find rows/cells
    SWD->>SWD: Locate sub-elements
    SWD->>BS: Return cell elements
    BS->>BS: Extract text from cells
    BS->>BS: Structure data into list of dicts
    BS->>SWD: driver.quit()
    SWD->>SWD: Close browser instance
    BS->>DCS: Return JSON string of bond data
```

## Handling Different Sources and Complexities

Our project includes several scraper modules, each tailored to its data source:

*   **`stock_scraper.py` (Yahoo Finance):** This is more complex. It uses `config_stock.json` extensively. It needs Selenium to:
    *   Navigate to the Yahoo Finance stock screener.
    *   Click buttons to add filters (like "Region" and "Sector").
    *   Select specific countries or sectors using XPaths from the config file.
    *   Click the "Find Stocks" button.
    *   Scrape the resulting table.
    *   It uses `concurrent.futures` (a Python library) to run scraping tasks for multiple sectors or countries *in parallel*, making it faster.
    *   It even includes logic (`YahooScraperFactory`) to adjust scraping intensity based on the country (e.g., scrape more pages for USA than for Austria).

*   **`etf_scraper.py` & `mutual_funds_scraper.py` (Morningstar):** These target Morningstar pages. They often need to handle:
    *   **Pagination:** Clicking "Next" buttons to get data from multiple pages.
    *   **Tabs:** Clicking different tabs on the page to reveal different sets of data columns (e.g., performance, fees, risk metrics).
    *   **Dropdowns:** Selecting options like "Show 50 results per page".
    *   They use `config_etf.json` and `config_mutual_funds.json` for URLs and XPaths.
    *   They often use the `pandas` library to organize the final data into a DataFrame (like a spreadsheet) before converting it.

*   **`commodities.py` (Alpha Vantage API):** This one is simpler.
    *   It uses the `requests` library, not Selenium.
    *   It constructs a specific URL including the desired commodity (e.g., 'BRENT' oil) and an API key (fetched securely from environment variables).
    *   It makes a direct web request to the Alpha Vantage API.
    *   It receives structured JSON data directly back – no HTML parsing needed!

The key takeaway is that **web scraping often requires custom logic for each specific website or API**. The structure of the page, how data loads, and how to navigate it can vary significantly.

## Conclusion

You've now learned about the **Web Scraping Modules** – the diligent researchers of our `financial-advisor`.

We saw that:
*   They are specialized Python scripts for extracting data from specific web sources (websites or APIs).
*   They use tools like **Selenium** (for browser control and dynamic pages), **BeautifulSoup** (for parsing HTML), and **Requests** (for direct API calls).
*   **Configuration files** help manage URLs and element locations (XPaths).
*   Each scraper is tailored to the unique structure and behavior of its target source.
*   They provide the raw, structured financial data needed by other parts of the application.

These scrapers, triggered by the [Data Collection Service](04_data_collection_service.md), ensure our application has access to external market information. Now that we have data coming in from both the user (Chapters 1-3) and these external sources (Chapters 4-5), how do we manage this flow of information reliably within our application? How do different services communicate effectively without being tightly coupled? That's where our central messaging system comes in.

**Next:** [Chapter 6: Asynchronous Data Flow (Kafka)](06_asynchronous_data_flow__kafka_.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)