# Chapter 5: Version Placeholders

```markdown
# Chapter 5: Version Placeholders

## 5.1 Overview

Maintaining accurate and consistent version information across technical documentation is critical. The `qupath-docs` project addresses this challenge using **Version Placeholders**, a system built upon the MyST substitution mechanism detailed in [Chapter 1](01_myst_markdown_integration.md).

Version Placeholders allow defining key project identifiers, such as the current QuPath release number, the major/minor version, and the required Java version, as variables within the central `conf.py` file ([Chapter 3](03_sphinx_build_configuration.md)). These variables are then mapped to substitution keys (e.g., `{{qp_release}}`, `{{java_version}}`) which can be embedded directly into Markdown (`.md`) content files.

During the Sphinx build process, these placeholders are automatically replaced with their corresponding values defined in `conf.py`. This ensures that whenever a version number needs updating (e.g., for a new QuPath release), the change only needs to be made in one central location (`conf.py`), and it will propagate correctly throughout the entire documentation set.

The primary goals of this system are:
*   **Centralized Management:** Define critical version strings in a single authoritative source (`conf.py`).
*   **Consistency:** Ensure all references to specific versions are identical and accurate across all documentation pages.
*   **Maintainability:** Drastically simplify the process of updating version information for new releases or changes in requirements.
*   **Accuracy:** Reduce the risk of outdated or conflicting version information lingering in different parts of the documentation.

Think of `conf.py` as a central dashboard displaying key project version numbers. Any document referencing these numbers automatically reflects the latest values shown on the dashboard whenever the documentation is rebuilt.

## 5.2 Configuration: Defining Version Placeholders in `conf.py`

Version Placeholders are configured in two steps within the `conf.py` file:

1.  **Defining Python Variables:** Standard Python variables are defined, typically near the top of the file or within the "Project information" section, to hold the version strings.
2.  **Mapping to Substitution Keys:** These Python variables are used to define values within the `myst_substitutions` dictionary, associating them with specific placeholder keys used in the documentation content.

### 5.2.1 Defining Version Variables

Common practice is to define version-related variables alongside other project metadata. Sphinx itself recognizes `release` and `version` for specific purposes, but custom variables like `java_version` can also be added.

```python
# File: conf.py
# -- Project information -----------------------------------------------------

project = 'QuPath'
copyright = '2019-2025, QuPath docs authors'
author = 'QuPath authors'

# Variables for current QuPath version
release = '0.6.0-rc4' # The full version, including alpha/beta/rc tags. Used by Sphinx.
version = '0.6'       # The short X.Y version. Used by Sphinx.
java_version = '21'   # Custom variable for Java requirement.
```

*   `release`: The full, precise version string of the software being documented (e.g., '0.6.0-rc4'). Sphinx may use this in various places, like page titles or metadata.
*   `version`: The shorter, major.minor version string (e.g., '0.6'). Often used for paths or simpler references.
*   `java_version`: A project-specific variable added to store the required Java version.

### 5.2.2 Mapping Variables to `myst_substitutions`

These variables are then used within the `myst_substitutions` dictionary to create the actual placeholders accessible from Markdown files.

```python
# File: conf.py

# --- (Other configurations like extensions, theme, etc.) ---

# Enable the substitution extension
myst_enable_extensions = [
    # ... other extensions ...
    "substitution",   # Essential for enabling {{key}} replacements
    # ... other extensions ...
]

# Define substitutions
myst_substitutions = {
    # --- Version Placeholders ---
    # Maps the 'java_version' Python variable to the {{java_version}} placeholder
    "java_version": java_version,

    # Maps the 'release' Python variable to the {{qp_release}} placeholder
    "qp_release": release,

    # Maps the 'version' Python variable to the {{qp_version}} placeholder
    "qp_version": version,

    # --- Icon Substitutions (from Chapter 4) ---
    "icon_rectangle": '<img src="../images/icons/RECTANGLE_TOOL.png" class="inline-icon" />',
    # ... other icon substitutions ...
}
```

**Key Points:**

*   **Dictionary Keys:** The strings on the left side ("java\_version", "qp\_release", "qp\_version") are the keys that will be used in Markdown, enclosed in double curly braces (e.g., `{{java_version}}`). Using a prefix like `qp_` helps avoid potential clashes with other substitutions or future keywords.
*   **Dictionary Values:** The values on the right side are the Python variables defined earlier (`java_version`, `release`, `version`). When Sphinx executes `conf.py`, these variables are evaluated, and their current string values are assigned to the corresponding keys in the `myst_substitutions` dictionary.
*   **`substitution` Extension:** As with Icon Substitutions ([Chapter 4](04_icon_substitutions.md)), this mechanism fundamentally depends on the `"substitution"` string being present in the `myst_enable_extensions` list.

## 5.3 Usage in Markdown

Once defined in `conf.py`, using these version placeholders in any `.md` documentation file is straightforward. Simply insert the placeholder key, enclosed in double curly braces `{{key}}`, where you want the corresponding version string to appear.

**Example Markdown Content:**

```markdown
# Installation Requirements

Before installing QuPath, please ensure your system meets the following requirements:

*   **Operating System:** Windows, macOS, or Linux (64-bit recommended).
*   **Java Version:** Java Development Kit (JDK) version **{{java_version}}** or later is required. Ensure the `JAVA_HOME` environment variable is set correctly.
*   **Memory (RAM):** Minimum 4 GB, recommended 8 GB or more for large images.

This documentation specifically covers **QuPath version {{qp_release}}**. Some features described may differ in earlier or later releases. Refer to the release notes for detailed changes between versions (e.g., changes since v{{qp_version}}.x).
```

**Rendered Output (Conceptual HTML, assuming `release = '0.6.0-rc4'`, `version = '0.6'`, `java_version = '21'`):**

```html
<h1>Installation Requirements</h1>

<p>Before installing QuPath, please ensure your system meets the following requirements:</p>

<ul>
<li><strong>Operating System:</strong> Windows, macOS, or Linux (64-bit recommended).</li>
<li><strong>Java Version:</strong> Java Development Kit (JDK) version <strong>21</strong> or later is required. Ensure the <code>JAVA_HOME</code> environment variable is set correctly.</li>
<li><strong>Memory (RAM):</strong> Minimum 4 GB, recommended 8 GB or more for large images.</li>
</ul>

<p>This documentation specifically covers <strong>QuPath version 0.6.0-rc4</strong>. Some features described may differ in earlier or later releases. Refer to the release notes for detailed changes between versions (e.g., changes since v0.6.x).</p>
```

The `{{java_version}}`, `{{qp_release}}`, and `{{qp_version}}` placeholders in the Markdown source have been replaced by their respective string values defined in `conf.py` during the documentation build process.

## 5.4 Role in Build Process

Version Placeholders are processed by the `myst-parser` extension during the initial parsing stage of the Sphinx build, leveraging the substitution mechanism.

```mermaid
flowchart TD
    subgraph Configuration Phase
        A[Sphinx executes `conf.py`] --> B{Defines Python variables: `release`, `version`, `java_version`};
        B --> C{Populates `myst_substitutions` map};
        C -- Stores map: `{"java_version": "21", "qp_release": "0.6.0-rc4", ...}` --> D[Substitution Map Ready];
        A -- Enables `substitution` extension --> E[`myst-parser` Initialized];
    end

    subgraph Content Parsing Phase
        F[Author writes Markdown: `Requires Java {{java_version}}`] --> G{`myst-parser` reads `.md` file};
        E --> G;
        G -- Encounters `{{java_version}}` --> H{Looks up key in Substitution Map (D)};
        H -- Found value "21" --> I{Replaces placeholder with value};
        I -- Result: `Requires Java 21` --> J[Processed Content];
    end

    subgraph Output Generation Phase
        J --> K{Sphinx core processes document};
        K --> L{HTML Writer generates final page};
        L --> M[Final HTML Output with Correct Version];
    end

    style A fill:#f9f,stroke:#333,stroke-width:2px
    style D fill:#ccf,stroke:#333,stroke-width:1px
    style I fill:#cfc,stroke:#333,stroke-width:1px
```

1.  **Configuration Loading:** Sphinx executes `conf.py`. The Python variables (`release`, `version`, `java_version`) are assigned their string values. These values are then used to populate the `myst_substitutions` dictionary. The `substitution` extension is enabled for `myst-parser`.
2.  **Parsing:** `myst-parser` reads a Markdown (`.md`) source file.
3.  **Substitution Lookup:** When `myst-parser` encounters a `{{key}}` pattern (e.g., `{{java_version}}`), it looks up the `key` in the substitution map created from `myst_substitutions`.
4.  **Replacement:** If the key exists, `myst-parser` replaces the `{{key}}` text with the corresponding string value retrieved from the map (e.g., `"21"`). This happens in the document's internal representation *before* it's handed off to later Sphinx processing stages.
5.  **HTML Generation:** Sphinx continues processing the document, which now contains the actual version strings, and generates the final HTML output.

## 5.5 Benefits and Best Practices

Using Version Placeholders offers significant advantages:

*   **Maintainability:** Updating version information becomes a trivial task—modify only the relevant variables in `conf.py`. This is especially valuable when preparing for a new software release.
*   **Consistency:** Eliminates the possibility of different pages showing conflicting version numbers or requirements.
*   **Accuracy:** Reduces the likelihood of errors introduced by manually updating version strings in multiple locations.

**Best Practices:**

*   **Single Source of Truth:** Strictly treat the variable definitions in `conf.py` as the definitive source for version information used within the documentation.
*   **Clear Variable Names:** Use descriptive Python variable names (`release`, `version`, `java_version`).
*   **Descriptive Substitution Keys:** Use clear and potentially prefixed keys in `myst_substitutions` (e.g., `qp_release` instead of just `release`) to avoid ambiguity and potential conflicts.
*   **Verify `substitution` Extension:** Always ensure that `"substitution"` is included in the `myst_enable_extensions` list in `conf.py`.
*   **Rebuild After Updates:** Remember to rebuild the entire documentation project (`sphinx-build`) after changing version variables in `conf.py` for the updates to take effect in the output.

## 5.6 Summary

Version Placeholders in `qupath-docs` provide a robust and efficient method for managing and displaying version-specific information consistently across the entire documentation set. By defining version strings as Python variables in `conf.py` and mapping them to keys within the `myst_substitutions` dictionary, authors can use simple `{{key}}` placeholders in their Markdown content.

The underlying `myst-parser` substitution mechanism automatically replaces these placeholders with the correct, centrally defined values during the build process. This approach relies on:

*   Clear definition of version variables (`release`, `version`, `java_version`) in `conf.py`.
*   Mapping these variables to keys (e.g., `qp_release`, `java_version`) in the `myst_substitutions` dictionary.
*   Enabling the `substitution` feature in `myst_enable_extensions`.
*   Using the `{{key}}` syntax within Markdown files.

This system is fundamental to maintaining accurate and easily updatable documentation, especially for software projects like QuPath that undergo regular releases and updates.

---

**Previous Chapter:** [Chapter 4: Icon Substitutions](04_icon_substitutions.md)
**(End of Current Tutorial Series)**
```

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)