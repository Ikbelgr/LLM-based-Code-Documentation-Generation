# Chapter 1: MyST Markdown Integration

```markdown
# Chapter 1: MyST Markdown Integration

## 1.1 Overview

The QuPath documentation utilizes **MyST (Markedly Structured Text)**, a powerful superset of Markdown designed for technical documentation. MyST allows authors to write content using familiar Markdown syntax while seamlessly integrating advanced features typically associated with the Sphinx documentation generator, such as directives, roles, admonitions, and complex cross-referencing.

This integration is achieved through the `myst-parser` Sphinx extension. By enabling this extension and configuring specific MyST features, we effectively enhance the standard Markdown capabilities, transforming it into a more robust system suitable for comprehensive technical documentation like QuPath's. This approach allows contributors to leverage their existing Markdown knowledge while benefiting from the structural and semantic power of Sphinx.

The core purpose of integrating MyST is to:
*   **Maintain Familiarity:** Allow content creation using widely-known Markdown syntax.
*   **Enable Advanced Features:** Access Sphinx directives and roles directly within Markdown files (`.md`).
*   **Improve Maintainability:** Utilize features like substitutions for consistency and ease of updates (e.g., version numbers, icons).
*   **Generate Rich Output:** Produce well-structured, cross-linked, and visually distinct documentation components (notes, warnings, code blocks, etc.).

Think of it as upgrading from a plain text editor to a sophisticated document processor, but keeping the core writing experience simple and intuitive.

## 1.2 Configuration: Enabling MyST in Sphinx

The integration between MyST and Sphinx is configured primarily within the project's `conf.py` file.

### 1.2.1 Enabling the `myst_parser` Extension

The first step is to add `myst_parser` to the list of enabled Sphinx extensions. This tells Sphinx to use `myst-parser` to process files with the `.md` extension.

```python
# File: conf.py
# -- General configuration ---------------------------------------------------

extensions = [
    'myst_parser',  # Enables processing of .md files using MyST
    'sphinx_rtd_theme',
    'sphinx_design',
    'sphinx.ext.autosectionlabel'
    # ... other extensions
]
```

With this line, Sphinx now recognizes `.md` files as valid source files and uses `myst-parser` to convert their content into Sphinx's internal document structure (Docutils nodes).

### 1.2.2 Enabling Specific MyST Features (`myst_enable_extensions`)

While `myst-parser` provides the core Markdown parsing, specific MyST syntax features need to be explicitly enabled for use within the documentation. This is controlled by the `myst_enable_extensions` list in `conf.py`.

```python
# File: conf.py

myst_enable_extensions = [
    "amsmath",        # For advanced math blocks (requires LaTeX)
    "colon_fence",    # Enables directives using ::: syntax
    "deflist",        # Enables definition lists
    "dollarmath",     # Enables inline ($...$) and display ($$..$$) math parsing
    "fieldlist",      # Enables field lists (like in docstrings)
    "html_admonition",# Enables HTML-like admonition syntax
    "html_image",     # Enables HTML <img> tag syntax
    # "linkify",      # Automatically identifies and links URLs (currently disabled)
    "replacements",   # Enables standard typography replacements (--, ---, (c), etc.)
    "smartquotes",    # Enables automatic conversion of quotes to typographic quotes
    "strikethrough",  # Enables ~~strikethrough~~ text
    "substitution",   # Enables substitutions defined in myst_substitutions
    "tasklist",       # Enables GitHub-style task lists - [ ] / - [x]
]
```

**Key Enabled Features:**

*   **`colon_fence`**: Allows using Sphinx directives (powerful content blocks) with triple-colon fences (e.g., ````{note} ... ````). This is fundamental for admonitions, figures, code blocks with specific highlighting, etc.
*   **`dollarmath` / `amsmath`**: Enables rendering mathematical formulas using LaTeX syntax, either inline (`$...$`) or as display blocks (`$$...$$`).
*   **`deflist`**: Provides syntax for creating definition lists.
    ```markdown
    Term
    : Definition
    ```
*   **`html_admonition`**: Allows creating styled note/warning/tip boxes using HTML block syntax (though the `colon_fence` syntax is often preferred).
*   **`substitution`**: This is a critically important feature for `qupath-docs`. It allows defining key-value pairs in `conf.py` (`myst_substitutions`) that are replaced when the documentation is built. This is heavily used for icons and version placeholders, ensuring consistency. See Section 1.4.
*   **`tasklist`**: Useful for tracking progress or steps using checkboxes.

## 1.3 Role in Documentation Architecture

MyST acts as the primary *content authoring format* within the QuPath documentation toolchain. It sits between the raw content files (`.md`) and the Sphinx build process.

```mermaid
flowchart TD
    A[Docs Author writes *.md files using MyST syntax] --> B{myst-parser};
    B --> C{Sphinx Build Process};
    C --> D[HTML Output (Website)];
    E[conf.py Configuration] --> B;
    E --> C;
```

1.  **Authoring:** Contributors write documentation in `.md` files using standard Markdown enhanced with MyST syntax (e.g., ````{note}`, `{{substitution_key}}`).
2.  **Parsing:** During the Sphinx build, `myst-parser` reads these `.md` files.
3.  **Transformation:** It parses the Markdown and interprets the MyST directives/roles, converting them into Sphinx's internal document representation (Docutils nodes).
4.  **Processing:** Sphinx then processes these nodes, applying themes, resolving cross-references, handling substitutions, and utilizing other enabled extensions.
5.  **Output:** Finally, Sphinx generates the target output format, typically HTML for the documentation website.

## 1.4 Core Feature: Substitutions

Substitutions are a cornerstone of how `qupath-docs` leverages MyST for consistency and maintainability. They allow defining reusable snippets of text or HTML directly in `conf.py`.

### 1.4.1 Defining Substitutions

Substitutions are defined in the `myst_substitutions` dictionary within `conf.py`. Each key-value pair defines a substitution key and its corresponding replacement value.

```python
# File: conf.py

# Variables for current QuPath version
release = '0.6.0-rc4'
version = '0.6'
java_version = '21'

myst_substitutions = {
    # Version Placeholders (See Chapter 5)
    "java_version": java_version,
    "qp_release": release,
    "qp_version": version,

    # Icon Substitutions (See Chapter 4)
    "icon_rectangle": '<img src="../images/icons/RECTANGLE_TOOL.png" class="inline-icon" />',
    "tool_rectangle": '<img src="../images/icons/RECTANGLE_TOOL.png" class="tool-icon" />',

    # ... many more icon definitions ...
}
```

In this example:
*   `java_version`, `qp_release`, `qp_version` are defined using variables set earlier in `conf.py`. This allows updating version information in one place.
*   `icon_rectangle` and `tool_rectangle` are defined as HTML `<img>` tags pointing to icon images, potentially with specific CSS classes for styling (`inline-icon`, `tool-icon`).

### 1.4.2 Using Substitutions in Markdown

Once defined, substitutions can be used anywhere in your MyST Markdown files using the Jinja2-like syntax `{{key}}`.

**Example Usage:**

```markdown
To draw a rectangle, select the {{icon_rectangle}} **Rectangle** tool.

This documentation refers to QuPath version {{qp_release}}.
It requires Java {{java_version}}.

You can access the tool via the toolbar: {{tool_rectangle}}.
```

**How it Works:**

When `myst-parser` processes the Markdown file and encounters `{{key}}`, it looks up `key` in the `myst_substitutions` dictionary defined in `conf.py`. If found, it replaces `{{key}}` with the corresponding value *before* further processing by Sphinx.

**Benefits:**

*   **Consistency:** Ensures icons, version numbers, and other recurring elements are presented identically everywhere.
*   **Maintainability:** Update an icon path or version number in `conf.py` once, and it reflects across the entire documentation.
*   **Readability:** Keeps the Markdown source cleaner by using short keys instead of repetitive HTML or complex text.

## 1.5 MyST Syntax Examples

Here are brief examples of common MyST syntax enabled in `qupath-docs`:

### Admonitions (`colon_fence`)

```markdown
```{note}
This is an important note regarding image analysis.
Further details can be found in [Chapter X](filename.md).
```

```{warning}
Be cautious when running batch scripts on large datasets as it may consume significant resources.
```
```

### Math (`dollarmath`)

```markdown
The area is calculated as $A = \pi r^2$. For complex formulas:
$$
\sum_{i=1}^{n} x_i^2
$$
```

### Definition Lists (`deflist`)

```markdown
Annotation
: A user-defined region of interest on the image.

Detection
: An object identified by an automated process, often within an annotation.
```

### Substitutions (`substitution`)

```markdown
Use the {{icon_wand}} **Wand** tool for semi-automated segmentation. Requires QuPath {{qp_version}}.
```

## 1.6 Summary

MyST Markdown integration via `myst-parser` provides a powerful and flexible foundation for the QuPath documentation. It allows authors to write content using familiar Markdown while leveraging advanced Sphinx features like admonitions, math rendering, and crucially, substitutions. The configuration in `conf.py`, particularly `myst_enable_extensions` and `myst_substitutions`, is key to enabling and customizing this integration, ensuring consistency and maintainability across the documentation project. Subsequent chapters will delve deeper into specific applications built upon this foundation, such as theming, build configuration, and the detailed use of substitutions for icons and versioning.

---

**Next Chapter:** [Chapter 2: Documentation Theming & Styling](02_documentation_theming___styling.md)
```

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)