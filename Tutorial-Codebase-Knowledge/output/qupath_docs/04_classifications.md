# Chapter 4: Classifications

In [Chapter 3: Objects (Annotations & Detections)](03_objects__annotations___detections_.md), we learned how QuPath represents regions of interest and detected structures like cells as **Objects**. Objects give us a way to interact with specific parts of our image, but on their own, they don't tell us *what* those parts represent biologically.

Imagine you've used QuPath's cell detection on a Ki67-stained tumor sample. You now have thousands of circular **Detection Objects**, each representing a cell nucleus. How do you differentiate the tumor cells from the surrounding normal cells (stroma)? And among the tumor cells, how do you label which ones are positive for the Ki67 marker and which are negative? This is where **Classifications** come in.

Think of Classifications as labels or categories you assign to your Objects. It's like sorting sticky notes into different piles based on their meaning. In QuPath, you might classify a large **Annotation Object** as "Tumor Area" or "Exclude". You might classify individual cell **Detection Objects** as "Tumor Cell" or "Immune Cell", and further sub-classify them as "Positive" or "Negative" based on staining intensity.

Assigning classifications is a fundamental step in most QuPath analyses. It allows you to:
1.  **Categorize** objects based on their biological identity or analysis results.
2.  **Filter** objects for specific analysis (e.g., only analyze cells classified as "Tumor").
3.  **Summarize** results meaningfully (e.g., calculate the percentage of *positive tumor cells*).

This chapter explores the concept of classifications in QuPath, how they are structured, and how they enable powerful quantitative analysis.

## What is a Classification?

At its core, a Classification is simply a label associated with a QuPath {doc}`../concepts/objects`. Every object (both annotations and detections) can have **one** classification assigned to it. Sometimes, an object might have no specific label assigned, in which case its classification is considered `null` or 'unclassified'.

Classifications can be assigned in several ways:
*   **Manually:** You can select an object and choose a classification from a predefined list (e.g., using the {guilabel}`Annotations` tab).
*   **Automatically (Intensity-based):** Commands like *Positive cell detection* can automatically classify cells based on simple rules, like whether their stain intensity exceeds a threshold.
*   **Automatically (Machine Learning):** You can train sophisticated classifiers (using features like size, shape, texture, and intensity) to distinguish between different types of objects (e.g., tumor vs. stroma cells). This is covered in tutorials like {doc}`../tutorials/cell_classification`.

## Simple vs. Derived Classifications: Building Meaning

The idea that an object can only have *one* classification might seem restrictive at first. How do we handle a cell that is both "Tumor" *and* "Positive" for Ki67?

QuPath solves this elegantly using **derived classifications**. A classification can be derived from another "parent" classification, creating a hierarchy of labels.

Let's revisit our Ki67 example:

1.  **Base Classification:** First, we might classify cells based on their type, perhaps using a trained classifier. A cell could be labelled either "Tumor" or "Stroma". These are our initial, or *base*, classifications.
2.  **Sub-Classification:** Next, we classify these cells based on their Ki67 staining intensity. A cell could be labelled "Positive" or "Negative".
3.  **Combined Classification:** QuPath combines these steps. A tumor cell that is positive for Ki67 doesn't get two separate labels; instead, it gets a single, specific, derived classification: **"Tumor: Positive"**.

This two-step process generates four distinct possible classifications for any given cell:
*   `Tumor: Positive` (derived from `Tumor`)
*   `Tumor: Negative` (derived from `Tumor`)
*   `Stroma: Positive` (derived from `Stroma`)
*   `Stroma: Negative` (derived from `Stroma`)

Each cell object stores only *one* of these four classifications. However, because QuPath knows the hierarchical relationship (e.g., it knows "Tumor: Positive" is derived from "Tumor"), it can still easily count all "Tumor" cells (by including both "Tumor: Positive" and "Tumor: Negative") or calculate the percentage of positive cells *within* the "Tumor" population.

```mermaid
graph TD
    subgraph "Classification Hierarchy"
        Base1[Tumor]
        Base2[Stroma]

        Sub1[Positive]
        Sub2[Negative]

        Derived1["Tumor: Positive"]
        Derived2["Tumor: Negative"]
        Derived3["Stroma: Positive"]
        Derived4["Stroma: Negative"]
    end

    Base1 -- Derived from --> Derived1;
    Base1 -- Derived from --> Derived2;
    Base2 -- Derived from --> Derived3;
    Base2 -- Derived from --> Derived4;

    %% Note: The sub-classification itself isn't stored as a parent,
    %% but conceptually leads to the derived names.
    %% We show the derivation from the Base class as that's what QuPath tracks directly.

    style Base1 fill:#f9f,stroke:#333,stroke-width:2px
    style Base2 fill:#f9f,stroke:#333,stroke-width:2px
    style Derived1 fill:#ccf,stroke:#333,stroke-width:1px
    style Derived2 fill:#ccf,stroke:#333,stroke-width:1px
    style Derived3 fill:#ccf,stroke:#333,stroke-width:1px
    style Derived4 fill:#ccf,stroke:#333,stroke-width:1px

```

This hierarchical structure allows complex information to be encoded within a single classification label attached to an object.

## Special Classification Types

While you can create custom classifications with almost any name, QuPath recognizes certain names or patterns as having special meaning, enabling specific functionalities.

### Intensity Classifications

Labels like **`Positive`** and **`Negative`** are recognized by QuPath as *intensity classifications*. When objects have classifications derived from these (like "Tumor: Positive"), QuPath automatically calculates summary statistics, such as the percentage of positive objects (`Positive %`) within a parent annotation.

Other standard intensity classifications include **`1+`**, **`2+`**, and **`3+`**, often used to represent weak, moderate, and strong staining intensity, respectively. If you use these classifications (e.g., "Tumor: 1+", "Tumor: 2+", "Tumor: 3+"), QuPath can automatically calculate **H-Scores**.

:::{admonition} What is an H-Score?
An H-Score (Histoscore) is a common method in pathology to represent overall staining intensity within a cell population. It considers both the intensity level and the percentage of cells at each level.

The formula is typically:
`H-Score = (1 * % cells 1+) + (2 * % cells 2+) + (3 * % cells 3+)`

The result ranges from 0 (all cells negative) to 300 (all cells strongly positive). QuPath automatically calculates this if you use the `Negative`, `1+`, `2+`, `3+` classifications for your detected cells.
:::

### Handling Multiple Markers (Multiplexing)

What if you have multiple stains on the same slide (e.g., immunofluorescence or multiplex IHC) and need to track cells positive for different combinations of markers (e.g., CD3+CD8+, CD3+CD4+)?

The standard `Positive`/`Negative` system isn't sufficient here. Instead, a common approach is to create derived classifications where each part of the name indicates positivity for a specific marker.

For example, a cell positive for both CD3 and CD8 might get the classification **`CD3: CD8`**. A cell positive only for CD3 might be classified as **`CD3`**. A cell negative for both might remain unclassified or get a specific "Negative" classification.

In this scheme, the *presence* of a marker name (like "CD3") in the classification string indicates positivity for that marker. QuPath can then be scripted (see [Workflows & Scripting](06_workflows___scripting.md)) to count combinations based on these classification names. The {doc}`../tutorials/multiplex_analysis` tutorial explores this in detail.

### Ignored\* Classifications

Sometimes, you need to identify regions or objects specifically so you can *exclude* them from analysis. For example, you might want to mark areas of folded tissue, background whitespace, or artifacts. You also might need to identify regions for training a classifier that represent "everything else" you are *not* interested in.

For this, QuPath uses **ignored classifications**. These are special classifications typically ending with an asterisk (`*`), such as **`Ignore*`** or **`Region*`**.

Objects with these classifications behave differently in certain contexts:
*   They are often excluded when calculating summary measurements (like area percentages or cell densities). For example, the area of an `Ignore*` annotation usually doesn't contribute to the total area used for calculating percentages.
*   Pixel classifiers ({doc}`../tutorials/pixel_classification`) can be trained using `Ignore*` regions to learn what background or artifacts look like, distinguishing them from the tissue classes you *do* care about.

Using `Ignore*` for definite artifacts/background and `Region*` for areas you want to identify but not specifically classify (perhaps as 'other tissue') is a common practice.

## Classifications in Practice

Let's see how classifications are used in a typical workflow:

1.  **Define Broad Area:** Draw an **Annotation Object** around your main region of interest. Manually assign it a **Classification**, e.g., "Tumor Area".
2.  **Detect Cells:** Run a cell detection command (e.g., {menuselection}`Analyze --> Cell detection --> Cell detection`) within the "Tumor Area" annotation. This creates many **Detection Objects** (cells). Initially, they might be 'unclassified' or have a default classification.
3.  **Classify Cell Type:** Train an object classifier ({menuselection}`Classify --> Object classification --> Train object classifier`) using small, representative annotations labelled "Tumor" and "Stroma". Apply this classifier to all detected cells. Now each cell object has a base classification ("Tumor" or "Stroma").
4.  **Classify Intensity:** Run an intensity classification command ({menuselection}`Classify --> Object classification --> Set cell intensity classifications`) based on a relevant stain measurement (e.g., *Nucleus: DAB OD mean*). Choose "Positive" and "Negative" as the sub-classifications. Now each cell has a derived classification like "Tumor: Positive", "Tumor: Negative", "Stroma: Positive", or "Stroma: Negative".
5.  **Analyze:** Select the original "Tumor Area" annotation. The {guilabel}`Measurements` pane will now show summary statistics, automatically calculated by QuPath using the classification information. For example, it can report `Num Detections` (total cells in the annotation), `Num Tumor` (count of cells whose classification derives from "Tumor"), `Num Positive` (count of cells whose classification derives from "Positive"), and critically, `Num Tumor: Positive` and the resulting `Tumor: Positive %`.

This demonstrates how classifications, particularly derived classifications, allow QuPath to automatically perform complex counting and summarization based on the labels you assign.

## Under the Hood: How Classifications are Stored

Internally, each QuPath object stores a reference to its assigned classification. If it's a derived classification, that classification object, in turn, holds a reference to its parent classification.

```mermaid
graph LR
    subgraph "QuPath Object"
        Obj[Detection Object (Cell)]
    end

    subgraph "Classification Info"
        Cls[Classification: "Tumor: Positive"]
        ParentCls[Parent Classification: "Tumor"]
    end

    Obj -- Has Classification --> Cls;
    Cls -- Derived From --> ParentCls;

    style Obj fill:#eee,stroke:#333,stroke-width:1px
    style Cls fill:#ccf,stroke:#333,stroke-width:1px
    style ParentCls fill:#f9f,stroke:#333,stroke-width:1px
```

This structure allows QuPath to:
*   Quickly access the specific classification of any object (e.g., "Tumor: Positive").
*   Traverse "up" the hierarchy to find parent classifications (e.g., determine that "Tumor: Positive" belongs to the "Tumor" group).
*   Efficiently count objects based on specific classifications or their parent groups.

When you save your work within a [Project](01_projects.md), the classification assigned to each object is stored within the `.qpdata` file, along with the object's ROI and measurements. The definitions of the classifications themselves (including their hierarchical relationships and display colors) are typically stored within the project's `classifiers/classes.json` file or within the `.qpdata` file itself.

## Conclusion

Classifications are the semantic labels that bring biological meaning to the geometric **Objects** defined in QuPath. They allow you to categorize annotations and detections based on type, staining, or other characteristics. The concept of **derived classifications** provides a powerful way to encode multiple attributes (like cell type *and* positivity status) into a single label. Special classifications (Intensity, Ignored\*) enable automated calculations and workflow flexibility.

Understanding and effectively using classifications is key to unlocking QuPath's analytical power, allowing you to move from simple object identification to sophisticated quantitative summaries like cell population counts and biomarker percentages.

Now that we understand how to define objects and assign classifications, the next logical step is to explore the numerical data we can extract from these objects.

**Next Chapter:** [Measurements & Analysis](05_measurements___analysis.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)