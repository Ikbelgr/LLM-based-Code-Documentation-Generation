# Chapter 1: Data Schema (Computer Attributes)

Welcome to the `web_scraping_tunisianet` project tutorial! This project aims to collect data about portable computers (laptops) listed on the Tunisianet website (TunisiaNet.com.tn) and analyze trends, particularly regarding pricing based on specifications like manufacturer, graphics card, and RAM.

## 1. The Goal: Consistent Data Collection

Imagine you want to compare laptop prices. You visit Tunisianet and look at several laptops. One page might list "RAM: 8GB", another "Mémoire: 16 Go", and a third might bury the RAM details deep in a specification table. If you just randomly copy information, you'll end up with a messy collection of data that's hard to compare or analyze meaningfully.

**Use Case:** Our central goal is to gather information for *every* Windows and FreeDOS laptop on Tunisianet so we can later analyze how factors like the Brand, RAM amount, Graphics Card, and Storage affect the Price. To do this analysis effectively, we need the *same kinds* of information for *every* laptop, collected in a predictable format.

This is where the concept of a **Data Schema** comes in.

## 2. What is a Data Schema?

Think of a Data Schema as a **blueprint** or a **pre-defined spreadsheet template** for the information we want to collect. Before we even start gathering data (web scraping), we decide *exactly* what pieces of information (attributes) we care about for each computer.

**Key Concepts:**

*   **Schema:** The overall structure or plan for our data. It defines *what* we collect.
*   **Attribute:** A specific piece of information within the schema. In our spreadsheet analogy, each column header represents an attribute (e.g., 'Brand', 'Price', 'RAM Size').

For our project, we need to define the attributes relevant to analyzing laptop specifications and prices. This structured approach ensures **consistency**: every laptop record we create will have the same set of fields, even if the source website presents the information differently across pages.

## 3. Defining Our Computer Attributes Schema

Based on our project goal (analyzing prices based on manufacturer, graphics card, and RAM), we need to define our list of target attributes. Let's decide on the following essential details for each laptop:

*   **`ProductURL`**: The web address (URL) of the laptop's page on Tunisianet.
*   **`ImageURL`**: The URL of the main product image.
*   **`Reference`**: The unique product reference code used by Tunisianet.
*   **`Name`**: The full name of the laptop model.
*   **`Brand`**: The manufacturer (e.g., 'HP', 'Dell', 'Lenovo').
*   **`Processor`**: Details about the CPU (e.g., 'Intel Core i5-1135G7').
*   **`RAM`**: The amount of Random Access Memory (e.g., '8GB', '16GB').
*   **`Storage`**: Details about the hard drive or SSD (e.g., '512GB SSD').
*   **`GraphicsCard`**: Information about the graphics processor (e.g., 'NVIDIA GeForce MX350', 'Intel Iris Xe').
*   **`ScreenSize`**: The diagonal size of the display (e.g., '15.6 pouces').
*   **`OperatingSystem`**: The pre-installed OS (e.g., 'Windows 11', 'FreeDOS').
*   **`Price`**: The listed price in Tunisian Dinars (TND).
*   **`Availability`**: Whether the product is in stock or not.

This list *is* our Data Schema for computer attributes. It acts as our checklist during the data collection phase.

We can represent this schema conceptually like this:

```plaintext
Laptop Record {
  ProductURL:      string,
  ImageURL:        string,
  Reference:       string,
  Name:            string,
  Brand:           string,
  Processor:       string,
  RAM:             string,
  Storage:         string,
  GraphicsCard:    string,
  ScreenSize:      string,
  OperatingSystem: string,
  Price:           string, // Or potentially a number, after cleaning
  Availability:    string
}
```

This simple text block clearly defines what information we expect to find and store for each laptop encountered.

## 4. How the Schema is Used (Conceptual)

Having this schema defined *before* writing any scraping code is crucial. Here's a conceptual overview of how it fits into the process:

1.  **Planning:** We define the schema (as done above).
2.  **Scraping:** Our web scraping script (which we'll discuss in [Chapter 2: Web Scraping Core](02_web_scraping_core.md) and [Chapter 3: Data Extraction Focus (Portable Computers)](03_data_extraction_focus__portable_computers_.md)) navigates to a laptop page on Tunisianet.
3.  **Extraction:** For each attribute in our schema (e.g., `Brand`, `RAM`, `Price`), the script specifically looks for that piece of information within the webpage's HTML content.
4.  **Structuring:** The script gathers all the extracted pieces of information corresponding to our schema attributes.
5.  **Storing:** The collected data for that single laptop, now structured according to our schema, is saved (e.g., into a list, a file, or a database). We'll cover storage in [Chapter 4: Data Aggregation & Storage](04_data_aggregation___storage.md).

This ensures that for every laptop, we attempt to fill in the *same* template fields.

Let's visualize this interaction:

```mermaid
sequenceDiagram
    participant Scraper
    participant TunisianetPage as Tunisianet Laptop Page
    participant DefinedSchema as Our Data Schema
    participant DataStore as Collected Data Storage

    Scraper->>TunisianetPage: Request laptop page HTML
    TunisianetPage-->>Scraper: Return HTML content

    Note over Scraper: Need to extract specific data points.
    Scraper->>DefinedSchema: What attributes should I find?
    DefinedSchema-->>Scraper: ['Brand', 'RAM', 'Price', ...]

    loop For each attribute in Schema
        Scraper->>Scraper: Find data for attribute (e.g., 'RAM') in HTML
    end

    Scraper->>DataStore: Store structured record (e.g., {'Brand': 'HP', 'RAM': '8GB', ...})
```

This diagram shows that the `DefinedSchema` acts as a guide for the `Scraper`, dictating what information needs to be extracted from the `TunisianetPage` before being sent to the `DataStore`. The actual logic for *finding* the data within the HTML is complex and will be covered in later chapters.

## 5. Why This Matters

*   **Consistency:** Ensures all records have the same structure, making comparisons fair.
*   **Completeness:** Defines all the necessary information upfront, reducing the chance of missing critical data points.
*   **Analysis-Ready:** Structured data is much easier to load into analysis tools like Power BI (covered in [Chapter 5: Data Analysis & Visualization (Power BI Dashboard)](05_data_analysis___visualization__power_bi_dashboard_.md)). Imagine trying to create charts if RAM was sometimes recorded as "8GB", sometimes "8 Go", and sometimes missing!

## 6. Conclusion

In this chapter, we introduced the fundamental concept of a **Data Schema**. We learned that it's like a blueprint or template that defines *what* specific pieces of information (attributes) we want to collect for each item (in our case, laptops). For the `web_scraping_tunisianet` project, we established a clear schema including attributes like `Brand`, `RAM`, `GraphicsCard`, and `Price`.

This schema is the foundation upon which our entire data collection process is built. It guarantees consistency and prepares our data for meaningful analysis later.

Now that we understand *what* data we want to collect, the next step is to learn *how* we can automatically retrieve this information from the website.

**Next:** [Chapter 2: Web Scraping Core](02_web_scraping_core.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)