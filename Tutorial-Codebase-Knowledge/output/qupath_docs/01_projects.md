# Chapter 1: Projects

Welcome to the QuPath documentation! This first chapter introduces a fundamental concept for organizing your work in QuPath: **Projects**.

Imagine you're starting a new research study involving the analysis of twenty histology slides. You'll need to view each slide, draw annotations, detect cells, measure features, and perhaps run analysis scripts. How do you keep all this related information together in an organized way? Scattering files across your computer can quickly become chaotic.

This is the problem that QuPath **Projects** solve. Think of a Project as a dedicated digital lab notebook or a specific folder for your study. It acts as a central hub, grouping together your image files, all the associated data you generate (like annotations and measurements), any custom scripts you write, and any machine learning classifiers you train.

Using Projects is **highly recommended** whenever you plan to save analysis data for multiple images. It's the key to staying organized, ensuring consistency across your study, and enabling powerful features like batch processing.

## What is a Project?

At its core, a QuPath Project is a special folder on your computer that QuPath uses to manage the components of your study. When you create a project, QuPath sets up a specific directory structure inside this folder to store various pieces of information.

A Project primarily contains:

1.  **A List of Images:** The project doesn't *copy* your large image files. Instead, it keeps a list of pointers or paths (URIs) to where your original image files are located. Each image added to the project is represented internally as a `ProjectImageEntry`.
2.  **Associated Data (`.qpdata` files):** For each image in your project, QuPath saves your work (annotations, detections, measurements) in a corresponding `.qpdata` file. Projects automatically manage these files, storing them neatly within the project folder structure. We'll learn more about the contents of these files in chapters like [Objects (Annotations & Detections)](03_objects__annotations___detections_.md) and [Measurements & Analysis](05_measurements___analysis.md).
3.  **Scripts:** You can save custom analysis scripts directly within the project folder, making them easily accessible for that specific study. See [Workflows & Scripting](06_workflows___scripting.md).
4.  **Classifiers:** Machine learning models trained to classify objects or pixels can also be stored within the project. See [Classifications](04_classifications.md) and [Detection & Classification Workflows](07_detection___classification_workflows.md).

## Why Use Projects?

While QuPath *can* open individual image files, working within a Project offers significant advantages, especially for research studies:

*   **Organization:** Keeps all files related to a single study (image links, data, scripts, classifiers) consolidated in one place.
*   **Data Management:** Automatically saves and organizes your `.qpdata` files. No more manually figuring out where to save data for each image!
*   **Easy Navigation:** The *Project* tab in QuPath displays thumbnails of all images in the project, allowing you to quickly switch between them.
*   **Consistency:** Helps maintain consistent settings and classifications across multiple images.
*   **Batch Processing:** Projects are essential for running automated workflows and scripts across multiple images simultaneously, saving considerable time and effort.

:::{tip}
Get into the habit of creating a Project for any work involving more than one image where you intend to save annotations or results. Some QuPath features *only* work when a project is open.
:::

## How to Use Projects

Let's walk through the basic steps of working with projects.

### Creating a Project

1.  **Create an Empty Folder:** First, create a new, *empty* folder somewhere on your computer where you want your project data to reside.
    :::{warning}
    The folder *must* be empty initially. QuPath needs full control over this folder's contents to manage your project data correctly. Avoid manually adding, removing, or renaming files inside the project folder yourself.
    :::
2.  **Tell QuPath:** You can designate this folder as a QuPath project in two main ways:
    *   **Drag and Drop:** Drag the empty folder directly onto the main QuPath window.
    *   **Menu:** Use the menu command {menuselection}`File --> Project... --> Create project` and navigate to select your empty folder.

QuPath will initialize the folder, creating a `project.qpproj` file inside it, which stores the project's image list and metadata.

### Adding Images

Once a project is created and open, you can add images:

*   **Drag and Drop:** The easiest way is often to select your image files (e.g., `.svs`, `.ndpi`, `.tif`) in your file explorer and drag them onto the QuPath window (specifically, onto the *Project* tab area is a good target).
*   **Menu:** Alternatively, use {menuselection}`File --> Project... --> Add images`.

An import dialog will appear, allowing you to confirm the images and set initial properties like the {doc}`Image Type <../concepts/image_types>` (e.g., Brightfield H&E, Fluorescence). Setting the correct image type here can save time later.

:::{figure} ../../images/project_import.png
:align: center
:class: shadow-image small-image
Importing images into an open project via drag-and-drop.
:::

### Opening an Existing Project

To continue working on a study, simply reopen its project:

*   **Drag and Drop:** Drag the project folder (or the `project.qpproj` file within it) onto the QuPath window.
*   **Menu:** Use {menuselection}`File --> Project... --> Open project` or select it from {menuselection}`File --> Recent projects...`.

### Navigating and Working

With a project open, the *Project* tab on the left pane of the QuPath window becomes active. It displays a list of all images in the project, usually with thumbnails.

*   **Switching Images:** Simply double-click on an image entry or thumbnail in the list to open it in the main viewer.
*   **Saving Data:** When you have an image open from a project and make changes (e.g., draw annotations), just use {menuselection}`File --> Save` (or {kbd}`Ctrl+S`). QuPath automatically knows where to save the corresponding `.qpdata` file within your project's `data` directory. You generally *don't* need to use {menuselection}`File --> Save As` when working within a project structure.

### Removing Images

If you need to remove an image from the project list:

1.  Right-click on the image entry (or select multiple entries and right-click) in the *Project* tab.
2.  Choose {menuselection}`Remove image(s)`.
3.  QuPath will ask if you also want to delete the associated data (`.qpdata` file, thumbnail, etc.) from the project folder. Choose carefully!

### Fixing Broken Image Paths

Since the project only stores *paths* to your images, QuPath might not be able to find an image if the original file has been moved or renamed.

If QuPath detects missing images when opening a project, it will often prompt you with a dialog to help fix the paths. You can manually locate the missing file or ask QuPath to search within a specific directory. You can also proactively use {menuselection}`File --> Project... --> Check project URIs` if you suspect paths might be broken.

## Under the Hood: Project Structure

Understanding the structure of a QuPath project folder helps clarify how it works:

```mermaid
graph TD
    subgraph Your Project Folder
        A["project.qpproj (Image List & Settings)"]
        B(data/);
        C(scripts/);
        D(classifiers/);
    end

    subgraph data/ (Per-Image Data)
        style data/ fill:#f9f,stroke:#333,stroke-width:2px
        B1("entryID_1/");
        B2("entryID_2/");
        B3("...");
    end

    subgraph entryID_1/ (Data for Image 1)
        B1a["data.qpdata (Annotations, Objects, Measurements)"];
        B1b["thumbnail.jpg (UI Preview)"];
        B1c["summary.json (Quick Info)"];
    end

    subgraph scripts/ (Optional)
        style scripts/ fill:#ccf,stroke:#333,stroke-width:2px
        C1["my_analysis.groovy"];
        C2["..."];
    end

    subgraph classifiers/ (Optional)
        style classifiers/ fill:#cfc,stroke:#333,stroke-width:2px
        D1["classes.json (Class Definitions)"];
        D2("pixel_classifiers/");
        D3("object_classifiers/");
    end

    A -- Defines Image List --> B;
    A -- Links --> C;
    A -- Links --> D;
    B -- Contains Data For --> B1;
    B -- Contains Data For --> B2;
    B1 -- Contains --> B1a;
    B1 -- Contains --> B1b;
    B1 -- Contains --> B1c;
    C -- Contains --> C1;
    D -- Contains --> D1;
    D -- Contains --> D2;
    D -- Contains --> D3;

```

*   **`project.qpproj`:** A text file (JSON format) that lists all the images (`ProjectImageEntry`) in your project. For each image, it stores a unique ID (`entryID`), a display name (`imageName`), and crucial information (`serverBuilder`) on how to locate and open the original image file (its URI and the required reading library like OpenSlide or Bio-Formats).
*   **`data/`:** This directory contains subdirectories for *each* image in your project. The subdirectory names are based on the unique `entryID` from the `.qpproj` file.
    *   Inside each `entryID` subdirectory:
        *   `data.qpdata`: The main file storing your annotations, detected objects, measurements, and other image-specific analysis data. This is the file updated when you save your work on an image.
        *   `thumbnail.jpg`: A small image preview used in the *Project* tab.
        *   `summary.json`: Stores some basic metadata for quick previews without loading the potentially large `data.qpdata` file.
*   **`scripts/` (Optional):** You can place Groovy scripts here that are relevant to this specific project. They become easily accessible via the {menuselection}`Automate --> Project scripts...` menu.
*   **`classifiers/` (Optional):** Stores project-specific machine learning classifiers (for pixels or objects) and the definitions of classification classes (`classes.json`).

This structure ensures that all data generated *by QuPath* for your study is neatly organized within the project folder, while the original (often large) image files remain in their original locations.

## Conclusion

Projects are the cornerstone of effective data management and analysis in QuPath, especially when working with multiple images. They provide a robust framework for organizing image links, analysis data, scripts, and classifiers related to a specific study. By embracing Projects from the start, you ensure a more organized, efficient, and reproducible workflow.

Now that we understand how to structure a study using Projects, the next step is to delve into how QuPath actually handles the core component: the image files themselves.

**Next Chapter:** [Image Handling & Pixels](02_image_handling___pixels.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)