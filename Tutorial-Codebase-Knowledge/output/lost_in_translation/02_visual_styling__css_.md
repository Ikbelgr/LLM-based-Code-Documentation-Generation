# Chapter 2: Visual Styling (CSS)

In [Chapter 1: User Interface Templates (HTML)](01_user_interface_templates__html_.md), we learned how HTML provides the structure for our game's web pages, acting like the blueprint for content. However, raw HTML pages look very plain. How do we make `Lost-in-translation` visually engaging with specific colors, fonts, and layouts?

This is where **Cascading Style Sheets (CSS)** come in. CSS is the language we use to describe the *presentation* of a web page. If HTML is the skeleton, CSS is the skin, clothes, and overall style – the "interior designer" for our web structure. It allows us to define colors, fonts, spacing, element positioning, background images, and much more, ensuring a consistent and appealing look across the game.

## Motivation: Making the Game Look Good

Imagine the guessing screen (`phase2.html`) from Chapter 1. The HTML defines that there's a heading (`<h1>`), an image (`<img>`), and a form (`<form>`) with a text input and a button. Without CSS, the browser would display these elements using its default styles, which are usually basic and unattractive.

We want `Lost-in-translation` to have a distinct visual identity. We might want:

*   A specific background gradient.
*   White text for headings against that background.
*   The AI-generated image centered on the screen.
*   A nicely styled input box and a colorful submit button.
*   Consistent spacing between elements.

CSS allows us to apply these stylistic rules separate from the actual content defined in the HTML.

## Key Concepts

### 1. CSS Rules: Selectors and Declarations

CSS works by defining **rules**. A rule selects specific HTML elements and applies stylistic declarations to them. The basic syntax looks like this:

```css
selector {
  property: value;
  another-property: another-value;
}
```

*   **Selector:** This targets the HTML element(s) you want to style. Examples include `h1` (all `<h1>` elements), `.button-class` (all elements with `class="button-class"`), or `#unique-id` (the single element with `id="unique-id"`).
*   **Declaration Block:** Enclosed in curly braces `{}`, this contains one or more declarations.
*   **Declaration:** A `property: value;` pair.
    *   `property`: The stylistic aspect you want to change (e.g., `color`, `font-size`, `background-color`, `margin`).
    *   `value`: The setting for that property (e.g., `white`, `16px`, `#DE5E83`, `10px`).

### 2. Selectors: Targeting Elements

How does CSS know *which* elements to style? Through selectors:

*   **Type Selector:** Targets elements by their tag name (e.g., `h1`, `p`, `img`, `button`).
    ```css
    h1 { color: white; } /* Makes all h1 text white */
    ```
*   **Class Selector:** Targets elements by their `class` attribute. Starts with a dot (`.`). Multiple elements can share the same class. This is very common for applying the same style to different elements.
    ```html
    <div class="image-container">...</div>
    ```
    ```css
    .image-container { /* Styles elements with class="image-container" */
      border: 1px solid gray;
      padding: 15px;
    }
    ```
*   **ID Selector:** Targets a *single* element by its unique `id` attribute. Starts with a hash (`#`). IDs must be unique on a page.
    ```html
    <form id="guess-form">...</form>
    ```
    ```css
    #guess-form { /* Styles the element with id="guess-form" */
      background-color: lightblue;
    }
    ```
*   **Attribute Selector:** Targets elements based on their attributes or attribute values (e.g., `input[type="text"]`).
    ```css
    button[type="submit"] { /* Styles only submit buttons */
        background-color: #DE5E83;
        color: white;
    }
    ```

### 3. Common Properties: Controlling Appearance

CSS offers a vast array of properties. Here are a few common ones used in `Lost-in-translation`:

*   `color`: Sets the text color.
*   `background-color`: Sets the background color of an element.
*   `background-image`: Sets a background image or gradient (like `linear-gradient(...)`).
*   `font-family`: Specifies the font (e.g., `'Helvetica Neue', sans-serif`).
*   `font-size`: Sets the size of the text (e.g., `28px`).
*   `margin`: Creates space *outside* an element's border.
*   `padding`: Creates space *inside* an element's border (between the content and the border).
*   `border`: Defines the border around an element.
*   `width`, `height`: Set the dimensions of an element.
*   `text-align`: Aligns text within an element (e.g., `center`).
*   `display`: Controls how an element is displayed (e.g., `block`, `inline`, `flex`). `flex` is particularly powerful for layout.
*   `flex-direction`, `justify-content`, `align-items`: Properties used with `display: flex` to arrange child elements easily (e.g., centering items, spacing them out).

### 4. Separation of Concerns: HTML vs. CSS

A core principle is keeping structure (HTML) separate from presentation (CSS). We don't typically put style information directly *inside* HTML tags (though it's possible). Instead, we write our CSS rules in separate `.css` files (like `static/css2.css`) and link them to our HTML documents.

This makes the code cleaner, easier to maintain, and allows us to change the look of the entire website by modifying just the CSS files, without touching the HTML structure.

## How CSS is Used in `Lost-in-translation`

Our HTML templates (in the `templates/` directory) link to CSS files stored in the `static/` directory. Flask knows how to serve files from the `static` folder.

### Linking CSS to HTML

Inside the `<head>` section of our HTML templates (e.g., `templates/phase2.html`), you'll find a `<link>` tag:

```html
<!-- --- File: templates/phase2.html --- -->
<head>
    <title>Game - Phase 2</title>
    <!-- This line connects the HTML to the CSS file -->
    <link rel="stylesheet" href="static/css2.css">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
```

*   `rel="stylesheet"` tells the browser this is a CSS file.
*   `href="static/css2.css"` specifies the path to the CSS file relative to the application's static folder.

When the browser loads `phase2.html`, it sees this link and fetches `css2.css`. It then applies the rules defined in `css2.css` to the HTML elements on the page.

### Example 1: Styling the Background and Heading

Let's look at `static/css2.css` to see how the background gradient and main heading are styled.

```css
/* --- File: static/css2.css --- */
body {
    font-family: 'Helvetica Neue', sans-serif;
    /* Creates a top-right to bottom-left gradient */
    background-image: linear-gradient(to bottom right, #179CD7, #DE5E83);
    background-repeat: no-repeat; /* Prevents tiling */
    background-attachment: fixed; /* Makes gradient cover viewport */
    margin: 0; /* Removes default body margin */
    padding: 0; /* Removes default body padding */
    display: flex; /* Use Flexbox for layout */
    flex-direction: column; /* Stack children vertically */
    align-items: center; /* Center children horizontally */
    justify-content: center; /* Center children vertically */
    height: 100vh; /* Make body fill the viewport height */
}

h1 {
    font-size: 28px; /* Make the heading larger */
    color: white; /* Make the text white */
    text-align: center; /* Center the text */
    margin-top: 10px; /* Add some space above */
}
```

*   The `body` selector styles the main container of the page. It sets the font, a background gradient, and uses `display: flex` with related properties to center the page content both vertically and horizontally within the browser window (`height: 100vh`).
*   The `h1` selector targets the main heading (`<h1>Player {{ current_guesser }} Guess the Prompt</h1>` in `phase2.html`). It sets the text size, color, alignment, and top margin.

### Example 2: Styling the Submit Button

How is the "Submit Guess" button styled?

```html
<!-- --- File: templates/phase2.html --- -->
<form method="POST" action="/phase2">
    <!-- ... label and input ... -->
    <button type="submit">Submit Guess</button>
</form>
```

The corresponding CSS uses an attribute selector `[type="submit"]` combined with the `button` type selector for specificity:

```css
/* --- File: static/css2.css --- */
button[type="submit"] {
    background-color: #DE5E83; /* Pinkish background */
    color: white; /* White text */
    border: none; /* No default border */
    padding: 10px 20px; /* Space inside the button */
    border-radius: 5px; /* Rounded corners */
    cursor: pointer; /* Mouse pointer becomes a hand */
    font-size: 16px;
    transition: background-color 0.3s ease; /* Smooth color change */
}

/* Style for when the mouse hovers over the button */
button[type="submit"]:hover {
    background-color: #D63D63; /* Darker pink */
}
```

*   This rule gives the button its distinctive look (colors, padding, rounded corners).
*   The `:hover` pseudo-class defines a different background color when the user points their mouse at the button, providing visual feedback.

### Example 3: Arranging Images using Classes

In `templates/game_type.html`, we have two images side-by-side for selecting the game mode. HTML uses `<span>` elements with classes:

```html
<!-- --- File: templates/game_type.html --- -->
<div class="image-container">
    <span class="image_indiv">
        <img src="static/person_pic.png" alt="Individual Mode" onclick="...">
        <h2> Individual mode </h2>
    </span>
    <span class="image_team">
        <img src="static/team_pic.png" alt="Team Mode" onclick="...">
        <h2> Team mode </h2>
    </span>
</div>
```

The CSS in `static/type.css` uses these classes and Flexbox on the container to arrange them:

```css
/* --- File: static/type.css --- */
.image-container {
    display: flex; /* Arrange children in a row by default */
    justify-content: center; /* Center items horizontally */
    align-items: center; /* Align items vertically */
}

.image_indiv {
    margin-right: 50px; /* Add space between the two items */
    /* flex properties could also be added here if needed */
}

.image_team {
    /* No specific margin needed here if space is only on one side */
}

/* Common styling for images inside the container */
.image-container img {
    cursor: pointer;
    margin: 20px; /* Space around images */
    transition: transform 0.3s ease; /* Smooth scaling effect */
}

.image-container img:hover {
    transform: scale(1.1); /* Enlarge image slightly on hover */
}
```

*   `.image-container` uses `display: flex` to turn its direct children (`span.image_indiv` and `span.image_team`) into flex items, arranged horizontally.
*   `.image_indiv` adds a right margin to create space between the two mode selections.
*   Common styles for the images (`img`) and hover effects are also applied.

## Under the Hood: How Browsers Apply CSS

How does the browser actually combine HTML and CSS to display the final page?

1.  **Request HTML:** Your browser requests a page URL (e.g., `/phase2`) from the Flask server.
2.  **Receive HTML:** Flask processes the request, renders the appropriate template (e.g., `phase2.html`), and sends the resulting HTML back to the browser.
3.  **Parse HTML & Discover CSS:** The browser starts parsing the HTML. When it encounters a `<link rel="stylesheet" href="static/css2.css">` tag in the `<head>`, it recognizes the need to fetch a CSS file.
4.  **Request CSS:** The browser sends a *separate* request to the Flask server for the specified CSS file (`/static/css2.css`).
5.  **Receive CSS:** Flask locates the file in the `static` folder and sends its content back to the browser.
6.  **Parse CSS:** The browser parses the received CSS file, understanding all the rules (selectors and declarations).
7.  **Construct DOM & CSSOM:** As the browser parses the HTML, it builds an internal representation called the Document Object Model (DOM) – a tree structure of all the elements. Simultaneously (or after parsing CSS), it builds the CSS Object Model (CSSOM) – a representation of the styles.
8.  **Match Rules (Apply Styles):** The browser goes through the DOM tree. For each element, it finds all the CSS rules that match it (based on tag name, class, ID, etc.) and calculates the final set of styles to be applied (considering specificity and the cascade – hence "Cascading Style Sheets").
9.  **Layout & Paint:** The browser determines the exact size and position of each element on the screen (Layout or Reflow) and then draws the pixels on the screen (Painting).

Here’s a simplified view of the process:

```mermaid
sequenceDiagram
    participant Browser
    participant Server as Flask App
    participant HTML as HTML File (e.g., phase2.html)
    participant CSS as CSS File (e.g., css2.css)

    Browser->>Server: Request /phase2 URL
    Server->>HTML: Render phase2.html template
    Server-->>Browser: Send HTML Response
    Browser->>Browser: Parse HTML, discover <link> tag
    Browser->>Server: Request /static/css2.css URL
    Server->>CSS: Retrieve css2.css file content
    Server-->>Browser: Send CSS Response
    Browser->>Browser: Parse CSS, build CSSOM rules
    Browser->>Browser: Build DOM from HTML
    Browser->>Browser: Match CSS rules to DOM elements
    Browser->>Browser: Calculate layout and paint pixels
```

The key implementation files are the `.css` files within the `static/` directory and the `<link>` tags within the `<head>` section of the `.html` files in the `templates/` directory.

## Conclusion

CSS is essential for making `Lost-in-translation` look appealing and professional. It allows us to control colours, fonts, spacing, layout, and responsiveness by applying rules to HTML elements selected via tags, classes, or IDs. By keeping CSS in separate files linked from our HTML templates, we maintain a clean separation between the content structure (HTML) and its visual presentation (CSS). This makes the design consistent and easier to update.

We've now covered the structure (HTML) and the style (CSS) of our user interface. But how does the game actually progress from one screen to another? How does it handle user input like guesses or prompts? That's the domain of game logic.

**Next:** [Chapter 3: Game Flow Control](03_game_flow_control.md)

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)