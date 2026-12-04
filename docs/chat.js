"use strict";

const STORAGE_CHATS_KEY = "nibble_bot_chats_v1";
const STORAGE_POLICY_KEY = "nibble_search_policy_v1";
const DEFAULT_BLOCKED_KEYWORDS = [
  "badword",
  "profanity",
  "curse",
  "swearword",
  "naughtyword",
  "vulgar",
];
const HTML_VOID_TAGS = new Set([
  "area", "base", "br", "col", "embed", "hr", "img",
  "input", "link", "meta", "param", "source", "track", "wbr",
]);

const STARTER_PROMPTS = [
  { tag: "CSS", text: "How do I center a div with Flexbox?" },
  { tag: "PYTHON", text: "Teach me Python for loops with an example" },
  { tag: "JAVASCRIPT", text: "How do JavaScript click events work?" },
  { tag: "TEMPLATE", text: "/new game" },
  {
    tag: "DEBUG",
    text: "/check ```python\nif score = 10\n    print \"You win!\"\n```",
  },
  { tag: "QUIZ", text: "/quiz" },
];

const TEMPLATES = {
  html: {
    title: "Starter HTML5 Webpage",
    lang: "html",
    filename: "index.html",
    code:
      "<!DOCTYPE html>\n" +
      '<html lang="en">\n' +
      "<head>\n" +
      '  <meta charset="UTF-8">\n' +
      '  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n' +
      "  <title>My First Webpage</title>\n" +
      '  <link rel="stylesheet" href="styles.css">\n' +
      "</head>\n" +
      "<body>\n" +
      "  <header>\n" +
      "    <h1>Hello, Web!</h1>\n" +
      "    <p>Built with HTML, CSS, and JavaScript.</p>\n" +
      "  </header>\n" +
      "  <main>\n" +
      '    <button id="countBtn">Clicked 0 times</button>\n' +
      "  </main>\n" +
      '  <script src="script.js"></script>\n' +
      "</body>\n" +
      "</html>",
  },
  css: {
    title: "Starter Flexbox Stylesheet",
    lang: "css",
    filename: "styles.css",
    code:
      ":root {\n" +
      "  --bg: #0f172a;\n" +
      "  --text: #f8fafc;\n" +
      "  --accent: #10b981;\n" +
      "}\n\n" +
      "* { box-sizing: border-box; }\n\n" +
      "body {\n" +
      "  margin: 0;\n" +
      "  min-height: 100vh;\n" +
      "  display: flex;\n" +
      "  flex-direction: column;\n" +
      "  align-items: center;\n" +
      "  justify-content: center;\n" +
      "  gap: 1rem;\n" +
      "  background: var(--bg);\n" +
      "  color: var(--text);\n" +
      "  font-family: system-ui, sans-serif;\n" +
      "}\n\n" +
      "button {\n" +
      "  background: var(--accent);\n" +
      "  color: #022c22;\n" +
      "  border: none;\n" +
      "  border-radius: 10px;\n" +
      "  padding: 0.7rem 1.2rem;\n" +
      "  font-weight: 700;\n" +
      "  cursor: pointer;\n" +
      "}",
  },
  js: {
    title: "Starter JavaScript Click Counter",
    lang: "js",
    filename: "script.js",
    code:
      "let count = 0;\n" +
      'const btn = document.getElementById("countBtn");\n\n' +
      "if (btn) {\n" +
      '  btn.addEventListener("click", () => {\n' +
      "    count += 1;\n" +
      '    const word = count === 1 ? "time" : "times";\n' +
      "    btn.textContent = `Clicked ${count} ${word}`;\n" +
      "  });\n" +
      "}",
  },
  python: {
    title: "Starter Python Program",
    lang: "python",
    filename: "main.py",
    code:
      "def greet(name: str) -> str:\n" +
      '    return f"Hello, {name}! Welcome to Python."\n\n' +
      "def main() -> None:\n" +
      '    topics = ["variables", "loops", "functions", "lists"]\n' +
      '    print(greet("Coder"))\n' +
      "    for idx, topic in enumerate(topics, start=1):\n" +
      '        print(f"  {idx}. {topic}")\n\n' +
      'if __name__ == "__main__":\n' +
      "    main()",
  },
  game: {
    title: "Python Number-Guessing Game",
    lang: "python",
    filename: "guess_number.py",
    code:
      "import random\n\n" +
      "def play():\n" +
      "    secret = random.randint(1, 20)\n" +
      "    attempts = 0\n" +
      '    print("I picked a number from 1 to 20!")\n\n' +
      "    while True:\n" +
      '        raw = input("Your guess: ").strip()\n' +
      "        if not raw.isdigit():\n" +
      '            print("Please enter a whole number.")\n' +
      "            continue\n" +
      "        guess = int(raw)\n" +
      "        attempts += 1\n" +
      "        if guess < secret:\n" +
      '            print("Too low!")\n' +
      "        elif guess > secret:\n" +
      '            print("Too high!")\n' +
      "        else:\n" +
      '            print(f"Nice! You guessed {secret} in {attempts} tries.")\n' +
      "            break\n\n" +
      'if __name__ == "__main__":\n' +
      "    play()",
  },
  card: {
    title: "Self-Contained HTML + CSS Profile Card",
    lang: "html",
    filename: "profile_card.html",
    code:
      "<!DOCTYPE html>\n" +
      '<html lang="en">\n' +
      "<head>\n" +
      '  <meta charset="UTF-8">\n' +
      "  <title>Coder Card</title>\n" +
      "  <style>\n" +
      "    body { margin: 0; min-height: 100vh; display: grid; place-items: center; background: #020617; color: #f8fafc; font-family: system-ui, sans-serif; }\n" +
      "    .card { width: 290px; padding: 24px; border-radius: 18px; background: #0f172a; border: 1px solid #334155; text-align: center; }\n" +
      "    .tag { display: inline-block; margin: 4px; padding: 3px 10px; border-radius: 999px; background: #1e293b; color: #34d399; font-size: 12px; }\n" +
      "  </style>\n" +
      "</head>\n" +
      "<body>\n" +
      '  <article class="card">\n' +
      "    <h2>Nibble Coder</h2>\n" +
      "    <p>Learning HTML, CSS, JS, and Python!</p>\n" +
      '    <span class="tag">HTML</span><span class="tag">CSS</span><span class="tag">Python</span>\n' +
      "  </article>\n" +
      "</body>\n" +
      "</html>",
  },
};

const LESSONS = [
  {
    id: "html_structure",
    title: "HTML Page Structure",
    lang: "html",
    tags: ["html", "doctype", "head", "body", "structure", "boilerplate", "tag", "tags", "webpage", "semantic"],
    phrases: ["html page", "basic html", "html structure", "start html", "semantic html"],
    reply:
      "**HTML Page Structure**\n\n" +
      "Every HTML5 page has three essential parts:\n" +
      "- `<!DOCTYPE html>` tells the browser to use modern HTML5 mode.\n" +
      "- `<head>` holds page metadata (`<meta>`, `<title>`, and CSS links).\n" +
      "- `<body>` holds everything people actually see (`<header>`, `<main>`, `<h1>`, `<p>`, `<footer>`).",
    code: TEMPLATES.html.code,
    tip: "Prefer semantic tags like `<header>`, `<nav>`, `<main>`, `<article>`, and `<footer>` instead of putting everything inside plain `<div>` tags—it helps screen readers and keeps code readable.",
    followUps: ["HTML links & images", "HTML buttons & forms", "/new css", "/quiz html"],
  },
  {
    id: "html_links_images",
    title: "HTML Links & Images",
    lang: "html",
    tags: ["html", "link", "links", "anchor", "href", "image", "images", "img", "src", "alt", "picture"],
    phrases: ["add image", "add a link", "html link", "html image", "new tab"],
    reply:
      "**HTML Links & Images**\n\n" +
      "Use `<a href=\"...\">` for clickable links and `<img src=\"...\" alt=\"...\">` for images.\n" +
      "- `<img>` is a **void tag**, so it doesn't need `</img>`.\n" +
      "- Always write a helpful `alt` description for accessibility.\n" +
      "- Add `rel=\"noopener noreferrer\"` whenever you use `target=\"_blank\"`.",
    code:
      '<a href="about.html">About This Project</a>\n' +
      '<img src="robot.png" alt="A friendly green robot" width="220">',
    tip: "Relative paths like `images/cat.png` look inside your project folder next to the HTML file.",
    followUps: ["HTML lists & tables", "CSS box model", "/new html", "/quiz html"],
  },
  {
    id: "html_lists_tables",
    title: "HTML Lists & Tables",
    lang: "html",
    tags: ["html", "list", "lists", "ul", "ol", "li", "bullet", "numbered", "table", "tr", "td", "th"],
    phrases: ["bullet list", "numbered list", "html table", "html list"],
    reply:
      "**HTML Lists & Tables**\n\n" +
      "- `<ul>` creates a bulleted (unordered) list.\n" +
      "- `<ol>` creates a numbered (ordered) list.\n" +
      "- Put each item inside `<li>...</li>`.\n" +
      "- Use `<table>` with `<tr>` (row), `<th>` (header), and `<td>` (data) for tabular data.",
    code:
      "<ul>\n  <li>HTML</li>\n  <li>CSS</li>\n  <li>Python</li>\n</ul>\n\n" +
      "<table>\n  <tr><th>Language</th><th>Use</th></tr>\n  <tr><td>HTML</td><td>Structure</td></tr>\n</table>",
    tip: "Use CSS Flexbox or Grid for page layouts—reserve `<table>` for real rows and columns of data like scoreboards or schedules.",
    followUps: ["CSS Grid layout", "HTML buttons & forms", "/quiz html"],
  },
  {
    id: "html_forms",
    title: "HTML Buttons & Forms",
    lang: "html",
    tags: ["html", "button", "buttons", "form", "forms", "input", "label", "submit", "checkbox", "placeholder"],
    phrases: ["make a button", "html form", "text input"],
    reply:
      "**HTML Buttons & Forms**\n\n" +
      "Pair every `<input>` with a `<label for=\"...\">` whose value matches the input's `id`.\n" +
      "- Use `type=\"submit\"` to submit a form.\n" +
      "- Use `type=\"button\"` for buttons handled purely by JavaScript.",
    code:
      "<form>\n" +
      '  <label for="username">Your Name:</label>\n' +
      '  <input id="username" type="text" placeholder="Alex" required>\n' +
      '  <button type="submit">Say Hi</button>\n' +
      "</form>",
    tip: "Inside a JavaScript `submit` listener, call `event.preventDefault()` if you want to handle the form without reloading the page.",
    followUps: ["JavaScript click events", "CSS hover & animations", "/quiz html"],
  },
  {
    id: "css_selectors",
    title: "CSS Selectors, Colors & Fonts",
    lang: "css",
    tags: ["css", "selector", "selectors", "class", "id", "color", "colors", "background", "font", "style"],
    phrases: ["css class", "css id", "change color", "change font", "link css"],
    reply:
      "**CSS Selectors, Colors & Fonts**\n\n" +
      "Target elements three main ways:\n" +
      "- **Tag selector** (`h1`) styles every matching tag.\n" +
      "- **Class selector** (`.card`) is reusable across many elements (best default!).\n" +
      "- **ID selector** (`#hero`) matches one unique element.",
    code:
      "h1 {\n  color: #34d399;\n  font-family: system-ui, sans-serif;\n}\n\n" +
      ".card {\n  background-color: #1e293b;\n  border-radius: 12px;\n  padding: 16px;\n}",
    tip: "Connect a stylesheet to HTML by placing `<link rel=\"stylesheet\" href=\"styles.css\">` inside `<head>`.",
    followUps: ["CSS box model", "CSS Flexbox", "CSS hover & animations", "/quiz css"],
  },
  {
    id: "css_box_model",
    title: "CSS Box Model (Margin vs. Padding)",
    lang: "css",
    tags: ["css", "box", "model", "margin", "padding", "border", "width", "height", "box-sizing", "spacing"],
    phrases: ["box model", "margin vs padding", "difference between margin and padding"],
    reply:
      "**CSS Box Model**\n\n" +
      "Every element is a rectangle made of 4 layers (inside → outside):\n" +
      "- **Content** (text or image)\n" +
      "- **Padding** (breathing room *inside* the border)\n" +
      "- **Border** (the outline around padding)\n" +
      "- **Margin** (space *outside* the border separating neighbor boxes)",
    code:
      ".box {\n" +
      "  box-sizing: border-box;\n" +
      "  width: 260px;\n" +
      "  padding: 16px;      /* inside space */\n" +
      "  border: 2px solid #10b981;\n" +
      "  margin: 24px auto;  /* outside space + horizontal center */\n" +
      "}",
    tip: "Adding `* { box-sizing: border-box; }` at the top of your CSS prevents padding and borders from unexpectedly widening your boxes.",
    followUps: ["CSS Flexbox", "CSS Grid layout", "/new css", "/quiz css"],
  },
  {
    id: "css_flexbox",
    title: "CSS Flexbox & Centering",
    lang: "css",
    tags: ["css", "flex", "flexbox", "center", "centering", "div", "align", "justify", "navbar", "row", "column", "gap"],
    phrases: ["center a div", "css flexbox", "flexbox navbar", "align items", "center vertically"],
    reply:
      "**CSS Flexbox & Centering**\n\n" +
      "Put `display: flex;` on the **parent** container to arrange its children in a row (default) or column (`flex-direction: column`).\n" +
      "- `justify-content` aligns along the main axis (left/center/right in a row).\n" +
      "- `align-items` aligns along the cross axis (top/center/bottom in a row).\n" +
      "- `gap` puts clean space between items.",
    code:
      ".centered {\n" +
      "  display: flex;\n" +
      "  justify-content: center;\n" +
      "  align-items: center;\n" +
      "  min-height: 100vh;\n" +
      "}\n\n" +
      ".navbar {\n" +
      "  display: flex;\n" +
      "  justify-content: space-between;\n" +
      "  align-items: center;\n" +
      "  gap: 16px;\n" +
      "}",
    tip: "Need an even shorter 2-line center trick? `display: grid; place-items: center;` centers a child both horizontally and vertically!",
    followUps: ["CSS Grid layout", "CSS responsive design", "/new card", "/quiz css"],
  },
  {
    id: "css_grid",
    title: "CSS Grid Layout",
    lang: "css",
    tags: ["css", "grid", "columns", "rows", "cards", "layout", "minmax", "template"],
    phrases: ["css grid", "card grid", "grid layout"],
    reply:
      "**CSS Grid Layout**\n\n" +
      "Use Flexbox for 1D lines (rows *or* columns) and **CSS Grid** for 2D layouts (rows *and* columns together). " +
      "`repeat(auto-fit, minmax(220px, 1fr))` automatically wraps cards onto new rows on phones and tablets.",
    code:
      ".cards {\n" +
      "  display: grid;\n" +
      "  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));\n" +
      "  gap: 16px;\n" +
      "}",
    tip: "In CSS Grid, `1fr` means 'one fraction of the remaining available space'.",
    followUps: ["CSS Flexbox", "CSS responsive design", "/quiz css"],
  },
  {
    id: "css_responsive_animations",
    title: "CSS Hover Effects, Transitions & Media Queries",
    lang: "css",
    tags: ["css", "hover", "transition", "animation", "keyframes", "responsive", "mobile", "media", "query"],
    phrases: ["media query", "hover effect", "css animation", "responsive design"],
    reply:
      "**Hover Transitions & Responsive Media Queries**\n\n" +
      "- Add `transition` on the base selector so `:hover` changes feel smooth instead of snappy.\n" +
      "- Use `@media (max-width: 700px)` to adjust layouts for smaller screens.",
    code:
      ".btn {\n" +
      "  background: #059669;\n" +
      "  transition: transform 0.15s ease, background-color 0.15s ease;\n" +
      "}\n" +
      ".btn:hover {\n" +
      "  background: #10b981;\n" +
      "  transform: translateY(-2px);\n" +
      "}\n\n" +
      "@media (max-width: 700px) {\n" +
      "  .navbar { flex-direction: column; }\n" +
      "}",
    tip: "Always include `<meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">` in `<head>` so mobile browsers respect your media queries.",
    followUps: ["CSS Flexbox", "HTML structure", "/quiz css"],
  },
  {
    id: "js_variables",
    title: "JavaScript Variables (const vs. let)",
    lang: "js",
    tags: ["js", "javascript", "variable", "variables", "let", "const", "var", "string", "number", "boolean", "template"],
    phrases: ["let vs const", "js variable", "javascript variable", "template literal"],
    reply:
      "**JavaScript Variables (`const` & `let`)**\n\n" +
      "- Use `const` by default for values that shouldn't be reassigned.\n" +
      "- Use `let` when a value changes (like a counter or player score).\n" +
      "- Avoid older `var` because it ignores block `{}` scoping.\n" +
      "- Use backticks `` `Hi ${name}` `` for template strings.",
    code:
      'const player = "Sam";\n' +
      "let score = 0;\n" +
      "score += 10;\n" +
      "console.log(`${player}: ${score}`);",
    tip: "A `const` array or object can still have its items updated (`arr.push(4)`), you just can't reassign the variable name to a brand-new array.",
    followUps: ["JavaScript functions", "JavaScript loops & arrays", "JavaScript click events", "/quiz js"],
  },
  {
    id: "js_functions",
    title: "JavaScript Functions & Arrow Functions",
    lang: "js",
    tags: ["js", "javascript", "function", "functions", "arrow", "return", "parameter", "callback"],
    phrases: ["js function", "arrow function", "javascript function"],
    reply:
      "**JavaScript Functions**\n\n" +
      "Functions bundle reusable logic. You can write a classic `function` declaration or a concise arrow function `=>` (handy for event listeners and array methods).",
    code:
      "function greet(name) {\n" +
      "  return `Hi, ${name}!`;\n" +
      "}\n\n" +
      "const double = (n) => n * 2;\n" +
      'console.log(greet("Mia"), double(7));',
    tip: "Use strict equality `===` instead of `==` in JavaScript so `'5' === 5` is safely `false` (no surprise type coercion).",
    followUps: ["JavaScript click events", "JavaScript loops & arrays", "/quiz js"],
  },
  {
    id: "js_loops_arrays",
    title: "JavaScript Loops, Arrays & Objects",
    lang: "js",
    tags: ["js", "javascript", "loop", "loops", "for", "while", "array", "arrays", "object", "map", "filter", "foreach"],
    phrases: ["js loop", "javascript loop", "for loop in javascript", "loop through array"],
    reply:
      "**JavaScript Loops, Arrays & Objects**\n\n" +
      "- Arrays store ordered items: `[\"emerald\", \"sky\"]`.\n" +
      "- `for (const item of list)` visits each item cleanly.\n" +
      "- Objects store labeled key-value properties: `{ name: \"Kai\", score: 50 }`.",
    code:
      'const colors = ["emerald", "sky", "amber"];\n' +
      "for (const color of colors) {\n" +
      "  console.log(color);\n" +
      "}\n\n" +
      "const nums = [1, 2, 3, 4];\n" +
      "const doubled = nums.map((n) => n * 2);",
    tip: "Remember: `.filter()` keeps items matching a condition, and `.map()` transforms every item into a new array.",
    followUps: ["JavaScript click events", "Python lists & dicts", "/quiz js"],
  },
  {
    id: "js_dom_events",
    title: "JavaScript DOM & Click Events",
    lang: "js",
    tags: ["js", "javascript", "dom", "click", "event", "events", "addeventlistener", "button", "queryselector", "getelementbyid", "textcontent"],
    phrases: ["click event", "button click", "event listener", "change text", "dom manipulation"],
    reply:
      "**JavaScript DOM & Click Events**\n\n" +
      "The **DOM** lets JavaScript read and update your webpage:\n" +
      "1. Select an element using `document.getElementById()` or `document.querySelector()`.\n" +
      "2. Listen for user input with `.addEventListener(\"click\", () => { ... })`.\n" +
      "3. Update plain text with `.textContent` (safer than `.innerHTML`, which can introduce XSS bugs!).",
    code: TEMPLATES.js.code,
    tip: "Load your script with `<script src=\"script.js\" defer></script>` so the HTML elements already exist when your JS runs.",
    followUps: ["HTML buttons & forms", "/new js", "/quiz js"],
  },
  {
    id: "py_variables_io",
    title: "Python Variables, print() & input()",
    lang: "python",
    tags: ["python", "py", "variable", "variables", "print", "input", "string", "int", "float", "fstring", "type"],
    phrases: ["python variable", "user input", "f-string", "print in python", "start python"],
    reply:
      "**Python Variables, `print()` & `input()`**\n\n" +
      "- Create variables just by assigning: `score = 10` (no `let` or `const` needed).\n" +
      "- `input()` **always** returns a string (`str`)—convert numbers using `int()` or `float()`.\n" +
      "- Use **f-strings** (`f\"Hi {name}!\"`) to insert variables cleanly into text.",
    code:
      'name = input("What is your name? ")\n' +
      'age = int(input("How old are you? "))\n' +
      'print(f"Hi {name}, next year you will be {age + 1}!")',
    tip: "Check `raw.isdigit()` before `int(raw)` (or wrap in `try` / `except ValueError`) so typing letters won't crash your program.",
    followUps: ["Python if/elif/else", "Python for loops", "Python try/except", "/quiz python"],
  },
  {
    id: "py_conditionals",
    title: "Python Conditionals (if / elif / else)",
    lang: "python",
    tags: ["python", "py", "if", "elif", "else", "conditional", "boolean", "compare", "and", "or", "not"],
    phrases: ["if statement", "if else", "elif", "comparison operator"],
    reply:
      "**Python Conditionals (`if` / `elif` / `else`)**\n\n" +
      "- Use `==` to compare equality (`=` assigns a variable!).\n" +
      "- End every `if`, `elif`, and `else` line with a colon `:`.\n" +
      "- Indent the lines inside each branch by **4 spaces**.",
    code:
      "score = 85\n" +
      "if score >= 90:\n" +
      '    print("Grade: A")\n' +
      "elif score >= 80:\n" +
      '    print("Grade: B")\n' +
      "else:\n" +
      '    print("Keep practicing!")',
    tip: "Combine checks with plain English keywords: `and`, `or`, and `not` (for example, `if age >= 10 and has_ticket:`).",
    followUps: ["Python for loops", "Python functions", "/new game", "/quiz python"],
  },
  {
    id: "py_loops",
    title: "Python Loops (for & while)",
    lang: "python",
    tags: ["python", "py", "loop", "loops", "for", "while", "range", "break", "continue", "enumerate"],
    phrases: ["for loop", "while loop", "python loop", "range function"],
    reply:
      "**Python Loops (`for` & `while`)**\n\n" +
      "- Use a **`for` loop** when iterating over a list or counting with `range(start, stop)` (note: `stop` is excluded, so `range(1, 6)` produces `1, 2, 3, 4, 5`).\n" +
      "- Use a **`while` loop** to repeat until a condition turns `False` (use `break` to exit early).",
    code:
      "for i in range(1, 6):\n" +
      '    print(f"Count: {i}")\n\n' +
      'fruits = ["apple", "banana", "mango"]\n' +
      "for index, fruit in enumerate(fruits, start=1):\n" +
      '    print(f"{index}. {fruit}")\n\n' +
      "countdown = 3\n" +
      "while countdown > 0:\n" +
      "    print(countdown)\n" +
      "    countdown -= 1",
    tip: "Be careful with `while` loops—make sure something inside the loop updates the condition so it doesn't run forever!",
    followUps: ["Python lists & dicts", "Python functions", "/new game", "/quiz python"],
  },
  {
    id: "py_functions",
    title: "Python Functions (def & return)",
    lang: "python",
    tags: ["python", "py", "function", "functions", "def", "return", "parameter", "argument", "default"],
    phrases: ["python function", "define a function", "return value"],
    reply:
      "**Python Functions (`def`)**\n\n" +
      "Functions break big programs into small reusable pieces.\n" +
      "- **`print()`** displays text to the user on screen.\n" +
      "- **`return`** hands a value back to the code that called the function so you can store or reuse it.",
    code:
      "def area_of_rectangle(width, height):\n" +
      "    return width * height\n\n" +
      "result = area_of_rectangle(6, 4)\n" +
      'print(f"Area = {result}")  # 24',
    tip: "Avoid mutable default arguments like `def add(item, items=[]):`—instead default to `items=None` and create a fresh list inside the function.",
    followUps: ["Python recursion", "Python classes", "/new python", "/quiz python"],
  },
  {
    id: "py_lists_dicts",
    title: "Python Lists, Dictionaries & Comprehensions",
    lang: "python",
    tags: ["python", "py", "list", "lists", "append", "dict", "dictionary", "dictionaries", "key", "value", "slice", "comprehension"],
    phrases: ["python list", "python dictionary", "list comprehension", "key value"],
    reply:
      "**Python Lists & Dictionaries**\n\n" +
      "- **Lists (`[...]`)** store ordered items indexed from `0` (and `-1` is the last item!).\n" +
      "- **Dictionaries (`{key: value}`)** map names/keys to values for fast lookup.\n" +
      "- **List comprehensions** build a new list in one readable line.",
    code:
      "scores = [10, 20, 30]\n" +
      "scores.append(40)\n" +
      "doubled = [s * 2 for s in scores]\n\n" +
      'student = {"name": "Kai", "level": 3}\n' +
      'print(student["name"], scores[-1], doubled)',
    tip: "Use `student.get(\"pet\", \"none\")` when a dictionary key might not exist so you avoid a `KeyError`.",
    followUps: ["Python for loops", "Python classes", "Python try/except", "/quiz python"],
  },
  {
    id: "py_errors_try",
    title: "Python try / except Error Handling",
    lang: "python",
    tags: ["python", "py", "try", "except", "finally", "raise", "exception", "valueerror", "zerodivisionerror"],
    phrases: ["try except", "handle error", "catch error"],
    reply:
      "**Handling Errors with `try` / `except`**\n\n" +
      "Wrap risky operations (like converting user text to an integer) in `try` / `except` with a **specific** error type so your program responds politely instead of crashing.",
    code:
      "try:\n" +
      '    number = int(input("Pick a number: "))\n' +
      '    print(f"100 / {number} = {100 / number:.2f}")\n' +
      "except ValueError:\n" +
      '    print("Please enter digits only!")\n' +
      "except ZeroDivisionError:\n" +
      '    print("Cannot divide by zero!")',
    tip: "Avoid bare `except:`—always catch a specific error like `ValueError` so you don't hide unrelated bugs.",
    followUps: ["Common coding errors", "/new game", "/quiz python"],
  },
  {
    id: "py_classes",
    title: "Python Classes & Objects (OOP)",
    lang: "python",
    tags: ["python", "py", "class", "classes", "object", "oop", "init", "self", "method", "attribute"],
    phrases: ["python class", "object oriented", "__init__"],
    reply:
      "**Python Classes & Objects**\n\n" +
      "A `class` is a blueprint that bundles data (**attributes**) and actions (**methods**) together.\n" +
      "- `__init__` runs automatically when creating a new object.\n" +
      "- `self` points to that specific object instance.",
    code:
      "class Pet:\n" +
      "    def __init__(self, name, kind):\n" +
      "        self.name = name\n" +
      "        self.kind = kind\n\n" +
      "    def speak(self):\n" +
      '        print(f"{self.name} the {self.kind} says hi!")\n\n' +
      'Pet("Pixel", "cat").speak()',
    tip: "Think of a `class` like a cookie cutter and each object (`Pet(\"Pixel\", \"cat\")`) as a cookie stamped from it.",
    followUps: ["Python functions", "Python recursion", "/quiz python"],
  },
  {
    id: "py_recursion",
    title: "Recursion (Functions Calling Themselves)",
    lang: "python",
    tags: ["python", "py", "recursion", "recursive", "factorial", "fibonacci", "base", "case"],
    phrases: ["base case", "recursive function"],
    reply:
      "**Recursion**\n\n" +
      "A recursive function solves a problem by calling itself on a smaller version of the same problem.\n" +
      "Always include a **base case** so the calls eventually stop (otherwise Python raises `RecursionError`).",
    code:
      "def factorial(n):\n" +
      "    if n <= 1:          # base case\n" +
      "        return 1\n" +
      "    return n * factorial(n - 1)\n\n" +
      "print(factorial(5))     # 120",
    tip: "Trace small inputs like `factorial(3)` → `3 * factorial(2)` → `3 * 2 * factorial(1)` → `6` on paper to build intuition.",
    followUps: ["Python functions", "Python for loops", "/quiz python"],
  },
  {
    id: "scratch_to_python",
    title: "From Scratch Blocks to Python Code",
    lang: "python",
    tags: ["scratch", "blocks", "sprite", "forever", "repeat", "say", "python", "beginner"],
    phrases: ["scratch to python", "like scratch", "forever loop"],
    reply:
      "**Translating Scratch Blocks → Python**\n\n" +
      "If you know Scratch, you already know programming logic!\n" +
      "- `say [Hello!]` → `print(\"Hello!\")`\n" +
      "- `ask [Name?] and wait` → `answer = input(\"Name? \")`\n" +
      "- `repeat (10)` → `for i in range(10):`\n" +
      "- `forever` → `while True:`\n" +
      "- `if <score > 5> then` → `if score > 5:`\n" +
      "- `set [score] to (0)` / `change [score] by (1)` → `score = 0` / `score += 1`",
    code:
      "score = 0\n" +
      "for step in range(5):\n" +
      "    score += 1\n" +
      'print(f"Final score: {score}")',
    tip: "In Scratch, blocks snap inside C-shaped loops; in Python, **4-space indentation** shows what lives inside a loop or `if`!",
    followUps: ["Python for loops", "Python if/elif/else", "/new game"],
  },
  {
    id: "debugging_errors",
    title: "Reading Common Errors & Debugging",
    lang: "general",
    tags: ["error", "errors", "bug", "bugs", "debug", "debugging", "syntaxerror", "indentationerror", "nameerror", "typeerror", "indexerror", "traceback", "broken"],
    phrases: ["fix error", "syntax error", "name error", "indentation error", "type error", "index error", "find bugs"],
    reply:
      "**Common Errors & How to Fix Them**\n\n" +
      "Always read error tracebacks from the **bottom line up**:\n" +
      "- `SyntaxError`: Missing `:`, typo, or unclosed bracket/quote.\n" +
      "- `IndentationError`: Uneven spaces or mixed tabs & spaces.\n" +
      "- `NameError`: Misspelled variable/function or used before defining.\n" +
      "- `TypeError`: Mixing incompatible types (e.g., `\"Score: \" + 10` → use an f-string!).\n" +
      "- `IndexError`: List index out of range (lists start at index `0`).\n\n" +
      "Tip: Paste your code right here with `/check` and I'll scan it offline!",
    code: 'score = 10\nprint(f"Score: {score}")  # safe!',
    tip: "Rubber-duck debugging works: explain your code line by line out loud—you'll often spot the bug on the exact line that surprises you.",
    followUps: ["Python try/except", "/quiz", "/topics"],
  },
  {
    id: "git_basics",
    title: "Git & Atomic Commits",
    lang: "general",
    tags: ["git", "github", "commit", "commits", "atomic", "branch", "push", "pull", "status", "diff", "add", "pages"],
    phrases: ["atomic commit", "git commit", "git push", "github pages"],
    reply:
      "**Git & Atomic Commits**\n\n" +
      "An **atomic commit** holds one focused, complete, working change with a clear message (e.g., `feat: add score counter`).\n" +
      "- Check what changed: `git status` and `git diff`.\n" +
      "- Stage specific files: `git add index.html`.\n" +
      "- Save snapshot: `git commit -m \"feat: add header\"`.\n" +
      "- Upload: `git push`.",
    code:
      "git status\n" +
      "git add index.html styles.css\n" +
      'git commit -m "feat: build hero banner"\n' +
      "git push",
    tip: "Never commit real passwords or API keys into a public Git repository—use local config files listed in `.gitignore` instead.",
    followUps: ["/topics", "/quiz", "/help"],
  },
];

const QUIZ_QUESTIONS = [
  {
    lang: "html",
    q: "Which HTML attribute provides descriptive fallback text for an `<img>` tag?",
    choices: ["A) title", "B) alt", "C) caption", "D) label"],
    answer: "B",
    hint: "It's short for 'alternative text'.",
    explain: "`alt` describes an image for screen readers and displays when the image fails to load.",
  },
  {
    lang: "html",
    q: "Which tag creates an unordered (bulleted) list in HTML?",
    choices: ["A) <ol>", "B) <list>", "C) <ul>", "D) <dl>"],
    answer: "C",
    hint: "'u' stands for unordered.",
    explain: "`<ul>` creates a bulleted list with `<li>` items inside; `<ol>` creates a numbered list.",
  },
  {
    lang: "html",
    q: "Which line should come first in a modern HTML5 file?",
    choices: ["A) <html>", "B) <head>", "C) <!DOCTYPE html>", "D) <meta charset>"],
    answer: "C",
    hint: "It starts with `<!`.",
    explain: "`<!DOCTYPE html>` tells browsers to render the page in standards-compliant HTML5 mode.",
  },
  {
    lang: "css",
    q: "In the CSS Box Model, which layer creates space **inside** an element's border?",
    choices: ["A) margin", "B) outline", "C) padding", "D) gap"],
    answer: "C",
    hint: "Think of cushions inside a shipping box.",
    explain: "`padding` sits between the content and border; `margin` pushes outside the border.",
  },
  {
    lang: "css",
    q: "Which CSS property turns a container into a Flexbox layout?",
    choices: ["A) layout: flex", "B) display: flex", "C) position: flex", "D) flex: box"],
    answer: "B",
    hint: "It's the same property used for `block`, `inline`, and `grid`.",
    explain: "`display: flex;` enables Flexbox on the parent so `justify-content` and `align-items` work.",
  },
  {
    lang: "css",
    q: "In CSS, how do you select every element with `class=\"card\"`?",
    choices: ["A) #card", "B) card", "C) .card", "D) *card"],
    answer: "C",
    hint: "`#` is for IDs; classes use a punctuation mark at the start.",
    explain: "`.card` targets classes, while `#card` targets a unique `id=\"card\"`.",
  },
  {
    lang: "js",
    q: "Which JavaScript keyword is best for a variable whose value will **change** later (like a score)?",
    choices: ["A) const", "B) let", "C) static", "D) def"],
    answer: "B",
    hint: "`const` cannot be reassigned.",
    explain: "Use `let` when a variable will be reassigned, and `const` by default when it won't.",
  },
  {
    lang: "js",
    q: "What does `'5' === 5` evaluate to in JavaScript?",
    choices: ["A) true", "B) false", "C) 5", "D) SyntaxError"],
    answer: "B",
    hint: "Triple equals checks **both** value and type.",
    explain: "`===` is strict equality: `'5'` is a string and `5` is a number, so `'5' === 5` is `false`.",
  },
  {
    lang: "js",
    q: "Which property safely sets plain text inside a DOM element without parsing HTML?",
    choices: ["A) innerHTML", "B) outerHTML", "C) textContent", "D) evalText"],
    answer: "C",
    hint: "It treats `<script>` tags as harmless literal text.",
    explain: "`textContent` inserts plain text safely and prevents accidental HTML injection/XSS.",
  },
  {
    lang: "python",
    q: "What numbers does `range(1, 5)` generate in Python?",
    choices: ["A) 1, 2, 3, 4, 5", "B) 0, 1, 2, 3, 4", "C) 1, 2, 3, 4", "D) 2, 3, 4, 5"],
    answer: "C",
    hint: "The stop value in `range(start, stop)` is excluded.",
    explain: "`range(1, 5)` starts at `1` and stops *before* `5`, yielding `1, 2, 3, 4`.",
  },
  {
    lang: "python",
    q: "What data type does Python's `input()` function **always** return?",
    choices: ["A) int", "B) str", "C) bool", "D) list"],
    answer: "B",
    hint: "Even if the user types `42`, you have to convert it before doing math.",
    explain: "`input()` always returns a string (`str`). Convert numeric input with `int()` or `float()`.",
  },
  {
    lang: "python",
    q: "Which symbol compares two values for equality in Python `if` statements?",
    choices: ["A) =", "B) ==", "C) ===", "D) :="],
    answer: "B",
    hint: "A single `=` assigns a variable.",
    explain: "Python uses `==` to test equality (`=` is assignment, and Python does not have `===`).",
  },
];

// ------------------------------------------------------------------
// Safety Shield Keyword Sync (shared with docs/app.html localStorage)
// ------------------------------------------------------------------
function getBlockedKeywords() {
  try {
    const raw = window.localStorage.getItem(STORAGE_POLICY_KEY);
    if (!raw) {
      return DEFAULT_BLOCKED_KEYWORDS;
    }
    const pol = JSON.parse(raw);
    if (!pol || typeof pol !== "object") {
      return DEFAULT_BLOCKED_KEYWORDS;
    }
    if (pol.masterShield === false || pol.keywordFilter === false) {
      return [];
    }
    if (Array.isArray(pol.blockedKeywords)) {
      return pol.blockedKeywords.map((k) => String(k).trim()).filter(Boolean);
    }
  } catch (_err) {
    return DEFAULT_BLOCKED_KEYWORDS;
  }
  return DEFAULT_BLOCKED_KEYWORDS;
}

function checkBlockedKeyword(text) {
  const keywords = getBlockedKeywords();
  let decoded = text;
  try {
    decoded = decodeURIComponent(text.replace(/\+/g, " "));
  } catch (_err) {
    decoded = text;
  }
  for (const kw of keywords) {
    const esc = kw.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const re = new RegExp("\\b" + esc + "\\b", "i");
    if (re.test(text) || re.test(decoded)) {
      return kw;
    }
  }
  return null;
}

// ------------------------------------------------------------------
// Static Code Detection, Checking, Explaining & Formatting (NO eval)
// ------------------------------------------------------------------
function extractCodePayload(raw) {
  const fence = raw.match(/```([a-zA-Z0-9_-]*)\s*\n([\s\S]*?)```/);
  if (fence) {
    return { lang: fence[1].toLowerCase(), code: fence[2].replace(/\n$/, "") };
  }
  const cmdStrip = raw.replace(/^\/(check|explain|format)\b\s*/i, "").trim();
  if (/^\/(check|explain|format)\b/i.test(raw.trim()) && cmdStrip) {
    return { lang: "", code: cmdStrip };
  }
  // Auto-detect multi-line code pasted directly
  if (raw.includes("\n")) {
    const looksCode =
      /<!doctype|<html|<div|<p>|<button/i.test(raw) ||
      /^\s*(def |class |import |for .+ in |while |if .+:|print\()/m.test(raw) ||
      /^\s*(const |let |var |function |document\.)/m.test(raw) ||
      /^\s*[.#a-zA-Z][\w-]*\s*\{[\s\S]*\}/m.test(raw) ||
      (/^\s*[\[{]/.test(raw) && /[\]}]\s*$/.test(raw));
    if (looksCode) {
      return { lang: "", code: raw.trim() };
    }
  }
  return null;
}

function guessLang(hint, code) {
  const map = {
    py: "python",
    python: "python",
    htm: "html",
    html: "html",
    css: "css",
    js: "js",
    javascript: "js",
    json: "json",
  };
  if (hint && map[hint]) {
    return map[hint];
  }
  const s = code.trim();
  if (/^<!doctype|^<[a-zA-Z]/.test(s)) {
    return "html";
  }
  if (/^[\[{]/.test(s) && /[\]}]$/.test(s) && /"[^"]+"\s*:/.test(s)) {
    return "json";
  }
  if (/^\s*(def |class |elif |import |from .+ import |print\s*\(|print\s+["'])/m.test(s) || /^\s*(if|for|while)\b[^({]*:/m.test(s)) {
    return "python";
  }
  if (/\b(const |let |var |function |=>|document\.|console\.log)\b/.test(s)) {
    return "js";
  }
  if (/[a-z-]+\s*:\s*[^;{}]+;/.test(s) && s.includes("{")) {
    return "css";
  }
  return "python";
}

function checkBraces(code, allowLineComments, allowBackticks) {
  const diags = [];
  const stack = [];
  const pairs = { "(": ")", "[": "]", "{": "}" };
  const closeMap = { ")": "(", "]": "[", "}": "{" };
  let line = 1;
  let inBlock = false;
  let blockLine = 1;
  let inLine = false;
  let quote = null;
  let quoteLine = 1;

  for (let i = 0; i < code.length; i += 1) {
    const ch = code[i];
    const nxt = code[i + 1] || "";
    if (ch === "\n") {
      if (quote === "'" || quote === '"') {
        diags.push("Line " + quoteLine + ": Unclosed string starting with `" + quote + "`.");
        quote = null;
      }
      inLine = false;
      line += 1;
      continue;
    }
    if (inLine) {
      continue;
    }
    if (inBlock) {
      if (ch === "*" && nxt === "/") {
        inBlock = false;
        i += 1;
      }
      continue;
    }
    if (quote !== null) {
      if (ch === "\\") {
        i += 1;
        continue;
      }
      if (ch === quote) {
        quote = null;
      }
      continue;
    }
    if (ch === "/" && nxt === "*") {
      inBlock = true;
      blockLine = line;
      i += 1;
      continue;
    }
    if (allowLineComments && ch === "/" && nxt === "/") {
      inLine = true;
      i += 1;
      continue;
    }
    if (ch === "'" || ch === '"' || (allowBackticks && ch === "`")) {
      quote = ch;
      quoteLine = line;
      continue;
    }
    if (pairs[ch]) {
      stack.push({ ch, line });
    } else if (closeMap[ch]) {
      const top = stack[stack.length - 1];
      if (!top) {
        diags.push("Line " + line + ": Unexpected closing `" + ch + "`.");
      } else if (top.ch !== closeMap[ch]) {
        diags.push("Line " + line + ": Mismatched `" + ch + "` (expected `" + pairs[top.ch] + "` for line " + top.line + ").");
        stack.pop();
      } else {
        stack.pop();
      }
    }
  }
  if (inBlock) {
    diags.push("Line " + blockLine + ": Unclosed `/* ... */` comment.");
  }
  if (quote !== null) {
    diags.push("Line " + quoteLine + ": Unclosed string starting with `" + quote + "`.");
  }
  while (stack.length > 0) {
    const o = stack.pop();
    diags.push("Line " + o.line + ": Unclosed `" + o.ch + "` (missing `" + pairs[o.ch] + "`).");
  }
  return diags;
}

function checkHtml(code) {
  const diags = [];
  const stack = [];
  const re = /<!--[\s\S]*?-->|<\/?([a-zA-Z][a-zA-Z0-9-]*)([^>]*)>/g;
  let hasHtml = false;
  let hasTitle = false;
  let m = re.exec(code);
  while (m !== null) {
    const raw = m[0];
    if (!raw.startsWith("<!--")) {
      const tag = m[1].toLowerCase();
      const attrs = m[2] || "";
      const line = code.slice(0, m.index).split("\n").length;
      if (!raw.startsWith("</")) {
        if (tag === "html") {
          hasHtml = true;
        }
        if (tag === "title") {
          hasTitle = true;
        }
        if (tag === "img" && !/\balt\s*=/i.test(attrs)) {
          diags.push("Line " + line + ": `<img>` is missing an `alt` attribute.");
        }
        if (!HTML_VOID_TAGS.has(tag) && !raw.endsWith("/>")) {
          stack.push({ tag, line });
        }
      } else if (!HTML_VOID_TAGS.has(tag)) {
        const top = stack[stack.length - 1];
        if (!top) {
          diags.push("Line " + line + ": Unexpected closing `</" + tag + ">`.");
        } else if (top.tag === tag) {
          stack.pop();
        } else {
          diags.push("Line " + line + ": Closing `</" + tag + ">` doesn't match open `<" + top.tag + ">` (line " + top.line + ").");
          stack.pop();
        }
      }
    }
    m = re.exec(code);
  }
  while (stack.length > 0) {
    const open = stack.pop();
    diags.push("Line " + open.line + ": Unclosed `<" + open.tag + ">`.");
  }
  if (hasHtml && !/<!doctype\s+html>/i.test(code)) {
    diags.push("Line 1: Missing `<!DOCTYPE html>` declaration.");
  }
  if (hasHtml && !hasTitle) {
    diags.push("Line 1: Consider adding a `<title>` inside `<head>`.");
  }
  return diags;
}

function checkPython(code) {
  const diags = checkBraces(code, false, false);
  const lines = code.split("\n");
  let tabs = false;
  let spaces = false;
  lines.forEach((rawLine, idx) => {
    const ln = idx + 1;
    if (/^\t+/.test(rawLine)) {
      tabs = true;
    } else if (/^ +/.test(rawLine)) {
      spaces = true;
    }
    const clean = rawLine.replace(/"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'/g, '""').split("#")[0].trim();
    if (!clean) {
      return;
    }
    if (/^(if|elif|else|for|while|def|class|try|except|finally|with)\b/.test(clean) && !clean.endsWith(":") && !/[(\[{,\\]$/.test(clean)) {
      diags.push("Line " + ln + ": Missing colon `:` at the end of the `" + clean.split(/\s+/)[0] + "` line.");
    }
    if (/^(if|elif|while)\b.*[^=!<>]=[^=]/.test(clean)) {
      diags.push("Line " + ln + ": Use `==` to compare values (`=` assigns a variable).");
    }
    if (/^print\s+["']/.test(rawLine.trim())) {
      diags.push("Line " + ln + ": In Python 3, `print` needs parentheses like `print(\"hello\")`.");
    }
  });
  if (tabs && spaces) {
    diags.push("Mixed tabs and spaces detected—stick to 4 spaces for indentation.");
  }
  return diags;
}

function runCodeCheck(code, lang) {
  if (lang === "html") {
    return checkHtml(code);
  }
  if (lang === "css") {
    return checkBraces(code, false, false);
  }
  if (lang === "json") {
    try {
      JSON.parse(code);
      return [];
    } catch (err) {
      return ["Invalid JSON: " + err.message];
    }
  }
  if (lang === "js") {
    const diags = checkBraces(code, true, true);
    code.split("\n").forEach((ln, i) => {
      const s = ln.trim();
      if (s.startsWith("//")) {
        return;
      }
      const unquoted = s.replace(/"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'/g, '""').split("//")[0];
      if (/\bvar\s+[A-Za-z_$]/.test(unquoted)) {
        diags.push("Line " + (i + 1) + ": Tip — prefer `const` or `let` over `var`.");
      }
      if (/(?<![=!])==(?!=)/.test(unquoted)) {
        diags.push("Line " + (i + 1) + ": Tip — prefer strict equality `===` over `==`.");
      }
    });
    return diags;
  }
  return checkPython(code);
}

function runCodeExplain(code, lang) {
  const lines = code.split("\n");
  const nonEmpty = lines.filter((l) => l.trim()).length;
  const bullets = ["**Code Summary** (" + lang.toUpperCase() + ", " + lines.length + " lines, " + nonEmpty + " non-empty)\n"];
  if (lang === "python") {
    const defs = Array.from(code.matchAll(/^\s*def\s+([A-Za-z_]\w*\([^)]*\))/gm), (m) => "`" + m[1] + "`");
    const classes = Array.from(code.matchAll(/^\s*class\s+([A-Za-z_]\w*)/gm), (m) => "`" + m[1] + "`");
    const loops = (code.match(/^\s*(for|while)\b/gm) || []).length;
    const ifs = (code.match(/^\s*if\b/gm) || []).length;
    if (classes.length) {
      bullets.push("- **Classes:** " + classes.join(", "));
    }
    if (defs.length) {
      bullets.push("- **Functions:** " + defs.join(", "));
    }
    bullets.push("- **Control flow:** " + ifs + " `if` check(s), " + loops + " loop(s).");
  } else if (lang === "html") {
    const titleM = code.match(/<title>([\s\S]*?)<\/title>/i);
    const headings = (code.match(/<h[1-6]\b/gi) || []).length;
    const links = (code.match(/<a\b/gi) || []).length;
    const imgs = (code.match(/<img\b/gi) || []).length;
    const buttons = (code.match(/<button\b/gi) || []).length;
    if (titleM) {
      bullets.push("- **Title:** " + titleM[1].trim());
    }
    bullets.push("- **Elements:** " + headings + " heading(s), " + links + " link(s), " + imgs + " image(s), " + buttons + " button(s).");
  } else if (lang === "js") {
    const fns = Array.from(code.matchAll(/\bfunction\s+([A-Za-z_$][\w$]*)/g), (m) => "`" + m[1] + "()`");
    const listeners = (code.match(/\.addEventListener\s*\(/g) || []).length;
    if (fns.length) {
      bullets.push("- **Functions:** " + fns.join(", "));
    }
    bullets.push("- **Event listeners:** " + listeners);
  } else if (lang === "css") {
    const blocks = (code.match(/\{[^{}]*\}/g) || []).length;
    const media = (code.match(/@media\b/g) || []).length;
    bullets.push("- **Style blocks:** ~" + blocks + " | **Media queries:** " + media);
  } else if (lang === "json") {
    try {
      const obj = JSON.parse(code);
      if (Array.isArray(obj)) {
        bullets.push("- **JSON Array** containing " + obj.length + " item(s).");
      } else if (obj && typeof obj === "object") {
        bullets.push("- **JSON Object** with keys: " + Object.keys(obj).slice(0, 8).map((k) => "`" + k + "`").join(", "));
      }
    } catch (err) {
      bullets.push("- Invalid JSON: " + err.message);
    }
  }
  return bullets.join("\n");
}

// ------------------------------------------------------------------
// Conversational Bot Brain
// ------------------------------------------------------------------
function scoreLesson(query, tokens, lesson) {
  const lower = query.toLowerCase();
  const set = new Set(tokens);
  let score = 0;
  lesson.phrases.forEach((p) => {
    if (lower.includes(p)) {
      score += 4;
    }
  });
  lesson.tags.forEach((t) => {
    if (set.has(t)) {
      score += 1.5;
    }
  });
  const explicit = [
    ["python", ["python", "py"]],
    ["js", ["js", "javascript"]],
    ["html", ["html", "htm"]],
    ["css", ["css"]],
  ];
  explicit.forEach(([langKey, words]) => {
    if (words.some((w) => set.has(w))) {
      score += lesson.lang === langKey ? 2.5 : -1.0;
    }
  });
  return score;
}

function pickQuizQuestion(chat, filterLang) {
  const pool = filterLang
    ? QUIZ_QUESTIONS.filter((q) => q.lang === filterLang)
    : QUIZ_QUESTIONS;
  const asked = new Set(chat.askedQuiz || []);
  let remaining = pool.filter((q) => !asked.has(q.q));
  if (remaining.length === 0) {
    chat.askedQuiz = [];
    remaining = pool;
  }
  const chosen = remaining[Math.floor(Math.random() * remaining.length)];
  chat.askedQuiz = (chat.askedQuiz || []).concat([chosen.q]);
  return chosen;
}

function generateReply(rawPrompt, chat) {
  const text = rawPrompt.trim();
  const blockedKw = checkBlockedKeyword(text);
  if (blockedKw) {
    return {
      text: "Message blocked by your local Safety Shield (`Keyword: \"" + blockedKw + "\"`). Keep our chat focused on coding!",
      code: "",
      lang: "",
      blocked: true,
      followUps: ["/topics", "/quiz", "/help"],
    };
  }

  const lower = text.toLowerCase();

  // Active quiz answer handling
  if (chat.activeQuiz) {
    const active = chat.activeQuiz;
    if (lower === "stop" || lower === "stop quiz" || lower === "quit quiz" || lower === "exit") {
      chat.activeQuiz = null;
      return {
        text: "Quiz paused! Your score so far is **" + chat.quizRight + " / " + chat.quizTotal + "**. Ask any coding question or type `/quiz` anytime.",
        followUps: ["/quiz", "/topics", "/new python"],
      };
    }
    if (lower === "hint" || lower === "give me a hint") {
      return {
        text: "**Hint:** " + active.hint,
        followUps: ["A", "B", "C", "D", "Stop quiz"],
      };
    }
    const letterMatch = text.match(/^([abcd])(?:[)\].\s]|$)/i);
    if (letterMatch) {
      const guess = letterMatch[1].toUpperCase();
      chat.quizTotal = (chat.quizTotal || 0) + 1;
      const correct = guess === active.answer;
      if (correct) {
        chat.quizRight = (chat.quizRight || 0) + 1;
      }
      chat.activeQuiz = null;
      const verdict = correct
        ? "**Correct!** 🎉 Nice job!"
        : "**Not quite!** You picked **" + guess + "**, and the right answer is **" + active.answer + "**.";
      return {
        text:
          verdict +
          "\n\n" +
          active.explain +
          "\n\nScore: **" +
          chat.quizRight +
          " / " +
          chat.quizTotal +
          "**",
        followUps: ["Next question", "/quiz python", "/quiz html", "/quiz css", "/quiz js"],
      };
    }
  }

  // Help & Topics
  if (lower === "/help" || lower === "help" || lower === "?" || lower === "what can you do" || lower === "what can you do?") {
    return {
      text:
        "**Here's what I can do (100% offline):**\n" +
        "- Answer questions on **HTML**, **CSS**, **JavaScript**, **Python**, **Scratch → Python**, debugging, and **Git**.\n" +
        "- Check pasted code for syntax/tag mistakes (` /check ` + paste code).\n" +
        "- Summarize pasted code structure (` /explain ` + paste code) or pretty-print JSON (` /format `).\n" +
        "- Generate starter code with `/new html`, `/new css`, `/new js`, `/new python`, `/new game`, or `/new card`.\n" +
        "- Run interactive quizzes with `/quiz` (or `/quiz python`, `/quiz html`, `/quiz css`, `/quiz js`).",
      followUps: ["/topics", "/quiz", "/new html", "/new game"],
    };
  }

  if (lower === "/topics" || lower === "topics" || lower === "show topics") {
    const groups = {};
    LESSONS.forEach((l) => {
      const k = l.lang.toUpperCase();
      groups[k] = groups[k] || [];
      groups[k].push(l.title);
    });
    const lines = ["**Built-In Offline Coding Topics:**\n"];
    Object.keys(groups).forEach((k) => {
      lines.push("- **" + k + ":** " + groups[k].join(" · "));
    });
    lines.push("\nAsk me about any of these!");
    return {
      text: lines.join("\n"),
      followUps: ["CSS Flexbox", "Python for loops", "JavaScript click events", "Scratch to Python"],
    };
  }

  // Quiz start
  if (lower.startsWith("/quiz") || lower === "quiz" || lower === "quiz me" || lower === "next question" || lower === "practice quiz" || /^quiz me on/.test(lower)) {
    let filterLang = "";
    if (/\b(python|py)\b/.test(lower)) {
      filterLang = "python";
    } else if (/\bhtml\b/.test(lower)) {
      filterLang = "html";
    } else if (/\bcss\b/.test(lower)) {
      filterLang = "css";
    } else if (/\b(js|javascript)\b/.test(lower)) {
      filterLang = "js";
    }
    const q = pickQuizQuestion(chat, filterLang);
    chat.activeQuiz = q;
    return {
      text:
        "**" +
        q.lang.toUpperCase() +
        " Quiz Question**\n\n" +
        q.q +
        "\n\n" +
        q.choices.map((c) => "- " + c).join("\n") +
        "\n\nPick **A**, **B**, **C**, or **D** below!",
      followUps: ["A", "B", "C", "D", "Hint", "Stop quiz"],
    };
  }

  // Starter templates
  if (lower.startsWith("/new") || lower.startsWith("/template") || /^(create|make|write|generate)\s+(a\s+|me\s+a\s+)?(starter\s+|new\s+)?(html|css|js|javascript|python|py|webpage|card|profile|game|number guessing)/.test(lower)) {
    const aliases = {
      html: "html", webpage: "html", page: "html", website: "html",
      css: "css", style: "css", stylesheet: "css",
      js: "js", javascript: "js", script: "js", counter: "js",
      python: "python", py: "python",
      game: "game", guess: "game", guessing: "game",
      card: "card", profile: "card",
    };
    const words = lower.match(/[a-z]+/g) || [];
    let key = "";
    for (const w of words) {
      if (aliases[w]) {
        key = aliases[w];
        break;
      }
    }
    const tmpl = TEMPLATES[key];
    if (!tmpl) {
      return {
        text: "Pick a starter template: `/new html`, `/new css`, `/new js`, `/new python`, `/new game`, or `/new card`.",
        followUps: ["/new html", "/new css", "/new js", "/new python", "/new game"],
      };
    }
    return {
      text: "Here is a **" + tmpl.title + "** (`" + tmpl.filename + "`). Click **Copy** above the code block to use it in your project!",
      code: tmpl.code,
      lang: tmpl.lang,
      followUps: ["Explain " + tmpl.lang.toUpperCase() + " basics", "/quiz " + tmpl.lang, "/topics"],
    };
  }

  // Code checking / explaining / formatting on pasted code
  const payload = extractCodePayload(text);
  if (payload) {
    const lang = guessLang(payload.lang, payload.code);
    if (lower.startsWith("/format") || /\b(format|pretty[- ]?print)\b/.test(lower.split("```")[0])) {
      if (lang === "json") {
        try {
          const pretty = JSON.stringify(JSON.parse(payload.code), null, 2);
          return {
            text: "Here's your formatted JSON:",
            code: pretty,
            lang: "json",
            followUps: ["/topics", "/quiz"],
          };
        } catch (err) {
          return { text: "I couldn't format that JSON yet: `" + err.message + "`.", followUps: ["/help"] };
        }
      }
      const cleaned = payload.code.replace(/\r\n/g, "\n").split("\n").map((l) => l.replace(/[ \t]+$/, "")).join("\n");
      return {
        text: "Trimmed trailing spaces from your **" + lang.toUpperCase() + "** snippet:",
        code: cleaned,
        lang,
        followUps: ["/quiz " + lang, "/topics"],
      };
    }

    if (lower.startsWith("/explain") || /\b(explain|summarize|what does this do)\b/.test(lower.split("```")[0])) {
      return {
        text: runCodeExplain(payload.code, lang),
        followUps: ["Tell me about common errors", "/quiz " + lang, "/topics"],
      };
    }

    const diags = runCodeCheck(payload.code, lang);
    if (diags.length === 0) {
      return {
        text: "Static check on your **" + lang.toUpperCase() + "** snippet: **no syntax or structure issues found!** 🎉\n\n*(Note: This is an offline static check—code is never executed.)*",
        followUps: ["/quiz " + lang, "/topics"],
      };
    }
    return {
      text:
        "I ran an offline static check on your **" +
        lang.toUpperCase() +
        "** snippet and found **" +
        diags.length +
        "** item(s):\n" +
        diags.slice(0, 12).map((d) => "- " + d).join("\n"),
      followUps: ["Common coding errors", "/quiz " + lang, "/help"],
    };
  }

  if (lower === "/check" || lower === "/explain" || lower === "/format") {
    return {
      text: "Paste your code right after `" + lower + "` (or inside triple backticks ```` ```python ... ``` ````) and I'll analyze it offline without running it!",
      code: '/check ```python\nfor i in range(5)\n    print(i)\n```',
      lang: "text",
      followUps: ["/help", "/topics"],
    };
  }

  // Follow-up ("more" / "tip") referencing last lesson
  if (/^(more|tell me more|another tip|tip|extra tip|go deeper|pro tip)[!?.]*$/.test(lower) && chat.lastLessonId) {
    const prev = LESSONS.find((l) => l.id === chat.lastLessonId);
    if (prev && prev.tip) {
      return {
        text: "**Extra Tip for " + prev.title + ":**\n\n" + prev.tip,
        followUps: prev.followUps || ["/quiz", "/topics"],
      };
    }
  }

  // Friendly greetings / small talk
  if (/^(hi|hello|hey|yo|sup|good morning|good afternoon|good evening|howdy)[!.,\s]*$/.test(lower)) {
    return {
      text: "Hey there! 👋 I'm **Nibble Bot**, your offline coding tutor. What are we building today—HTML, CSS, JavaScript, or Python?",
      followUps: ["CSS Flexbox", "Python for loops", "/new html", "/quiz"],
    };
  }
  if (/^(thanks|thank you|thx|ty|awesome|cool|nice|great)[!.,\s]*$/.test(lower)) {
    return {
      text: "You're welcome! Happy coding. Let me know whenever you want to check a snippet, try a quiz, or explore another topic.",
      followUps: ["/quiz", "/topics", "/new game"],
    };
  }
  if (/^(who are you|what are you)[?!.\s]*$/.test(lower)) {
    return {
      text: "I'm **Nibble Bot**, the built-in offline coding chatbot for **Nibble Search** (NibbleStudios.dev). I run 100% inside your browser using static analyzers and built-in lessons—no API keys or external servers required.",
      followUps: ["/topics", "/quiz", "/help"],
    };
  }

  // Knowledge base scoring
  const tokens = lower.match(/[a-z0-9_+#.-]+/g) || [];
  let best = null;
  let bestScore = 0;
  LESSONS.forEach((lesson) => {
    const s = scoreLesson(text, tokens, lesson);
    if (s > bestScore) {
      bestScore = s;
      best = lesson;
    }
  });

  if (best && bestScore >= 1.5) {
    chat.lastLessonId = best.id;
    const followUps = ["Tell me more"].concat(best.followUps || []).slice(0, 4);
    return {
      text: best.reply,
      code: best.code,
      lang: best.lang,
      followUps,
    };
  }

  return {
    text:
      "I'm an **offline coding chatbot**, so I specialize in built-in **HTML**, **CSS**, **JavaScript**, **Python**, **Scratch → Python**, and **Git** topics—plus checking pasted code and quizzes.\n\n" +
      "Try asking about one of those, pasting code with `/check`, or browsing `/topics`!",
    followUps: ["/topics", "/quiz", "/new html", "/new python"],
  };
}

// ------------------------------------------------------------------
// Safe Markdown-to-DOM Renderer (ZERO innerHTML)
// ------------------------------------------------------------------
function appendInlineTokens(parent, line) {
  const tokenRe = /(\*\*[^*]+\*\*|`[^`]+`)/g;
  let cursor = 0;
  let m = tokenRe.exec(line);
  while (m !== null) {
    if (m.index > cursor) {
      parent.appendChild(document.createTextNode(line.slice(cursor, m.index)));
    }
    const tok = m[0];
    if (tok.startsWith("**") && tok.endsWith("**")) {
      const strong = document.createElement("strong");
      strong.textContent = tok.slice(2, -2);
      parent.appendChild(strong);
    } else if (tok.startsWith("`") && tok.endsWith("`")) {
      const code = document.createElement("code");
      code.className = "inline-code";
      code.textContent = tok.slice(1, -1);
      parent.appendChild(code);
    }
    cursor = m.index + tok.length;
    m = tokenRe.exec(line);
  }
  if (cursor < line.length) {
    parent.appendChild(document.createTextNode(line.slice(cursor)));
  }
}

function renderFormattedText(container, text) {
  const blocks = text.split(/\n{2,}/);
  blocks.forEach((block) => {
    const lines = block.split("\n");
    const listLines = [];
    const paraLines = [];

    const flushPara = () => {
      if (paraLines.length === 0) {
        return;
      }
      const p = document.createElement("p");
      paraLines.forEach((ln, idx) => {
        if (idx > 0) {
          p.appendChild(document.createElement("br"));
        }
        appendInlineTokens(p, ln);
      });
      container.appendChild(p);
      paraLines.length = 0;
    };

    const flushList = () => {
      if (listLines.length === 0) {
        return;
      }
      const ul = document.createElement("ul");
      listLines.forEach((item) => {
        const li = document.createElement("li");
        appendInlineTokens(li, item);
        ul.appendChild(li);
      });
      container.appendChild(ul);
      listLines.length = 0;
    };

    lines.forEach((ln) => {
      if (ln.startsWith("- ")) {
        flushPara();
        listLines.push(ln.slice(2));
      } else {
        flushList();
        paraLines.push(ln);
      }
    });
    flushPara();
    flushList();
  });
}

// ------------------------------------------------------------------
// Chat Session Persistence & UI State
// ------------------------------------------------------------------
function loadChats() {
  try {
    const raw = window.localStorage.getItem(STORAGE_CHATS_KEY);
    if (!raw) {
      return [];
    }
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch (_err) {
    return [];
  }
}

function saveChats(chats) {
  try {
    window.localStorage.setItem(STORAGE_CHATS_KEY, JSON.stringify(chats.slice(0, 30)));
  } catch (_err) {
    // Ignore storage quota errors
  }
}

function newChatObject() {
  return {
    id: "chat_" + Date.now() + "_" + Math.floor(Math.random() * 10000),
    title: "New Coding Chat",
    messages: [],
    lastLessonId: "",
    activeQuiz: null,
    askedQuiz: [],
    quizRight: 0,
    quizTotal: 0,
  };
}

let chats = loadChats();
if (chats.length === 0) {
  chats.push(newChatObject());
}
let activeChatId = chats[0].id;
let pendingTimer = null;

function el(id) {
  return document.getElementById(id);
}

function clearNode(node) {
  while (node.firstChild) {
    node.removeChild(node.firstChild);
  }
}

function getActiveChat() {
  const found = chats.find((c) => c.id === activeChatId);
  if (found) {
    return found;
  }
  const fresh = newChatObject();
  chats.unshift(fresh);
  activeChatId = fresh.id;
  return fresh;
}

function renderSidebar() {
  const list = el("chatList");
  clearNode(list);
  chats.forEach((chat) => {
    const row = document.createElement("div");
    row.className = "chat-item" + (chat.id === activeChatId ? " active" : "");

    const titleSpan = document.createElement("span");
    titleSpan.className = "chat-item-title";
    titleSpan.textContent = chat.title || "New Coding Chat";
    row.appendChild(titleSpan);

    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "chat-item-del";
    delBtn.textContent = "✕";
    delBtn.title = "Delete chat";
    delBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      deleteChat(chat.id);
    });
    row.appendChild(delBtn);

    row.addEventListener("click", () => {
      activeChatId = chat.id;
      el("sidebar").classList.remove("open");
      renderAll();
    });
    list.appendChild(row);
  });
}

function copyText(text, btn) {
  if (!navigator.clipboard || !navigator.clipboard.writeText) {
    btn.textContent = "Select text";
    window.setTimeout(() => { btn.textContent = "Copy"; }, 1400);
    return;
  }
  navigator.clipboard.writeText(text).then(
    () => {
      btn.textContent = "Copied!";
      window.setTimeout(() => { btn.textContent = "Copy"; }, 1400);
    },
    () => {
      btn.textContent = "Failed";
      window.setTimeout(() => { btn.textContent = "Copy"; }, 1400);
    }
  );
}

function buildMessageRow(msg, isLastBot) {
  const row = document.createElement("div");
  row.className = "msg-row " + msg.role + (msg.blocked ? " blocked" : "");

  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = msg.role === "user" ? "YOU" : "NB";
  row.appendChild(avatar);

  const col = document.createElement("div");
  col.className = "bubble-col";

  const bubble = document.createElement("div");
  bubble.className = "bubble";

  if (msg.role === "user") {
    bubble.textContent = msg.text;
  } else {
    renderFormattedText(bubble, msg.text);
    if (msg.code) {
      const card = document.createElement("div");
      card.className = "code-card";

      const head = document.createElement("div");
      head.className = "code-card-head";
      const lbl = document.createElement("span");
      lbl.textContent = msg.lang || "code";
      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "copy-btn";
      copyBtn.textContent = "Copy";
      copyBtn.addEventListener("click", () => copyText(msg.code, copyBtn));
      head.appendChild(lbl);
      head.appendChild(copyBtn);

      const pre = document.createElement("pre");
      pre.textContent = msg.code;
      card.appendChild(head);
      card.appendChild(pre);
      bubble.appendChild(card);
    }
  }
  col.appendChild(bubble);

  if (isLastBot && Array.isArray(msg.followUps) && msg.followUps.length > 0) {
    const suggWrap = document.createElement("div");
    suggWrap.className = "suggestions";
    msg.followUps.forEach((label) => {
      const chip = document.createElement("button");
      chip.type = "button";
      chip.className = "sugg-btn";
      chip.textContent = label;
      chip.addEventListener("click", () => sendMessage(label));
      suggWrap.appendChild(chip);
    });
    col.appendChild(suggWrap);
  }

  row.appendChild(col);
  return row;
}

function renderMessages() {
  const chat = getActiveChat();
  el("activeChatTitle").textContent = chat.title || "New Coding Chat";

  const pill = el("quizScorePill");
  if (chat.quizTotal > 0) {
    pill.textContent = "Quiz: " + chat.quizRight + " / " + chat.quizTotal;
    pill.classList.remove("hidden");
  } else {
    pill.classList.add("hidden");
  }

  const welcome = el("welcomeView");
  const inner = el("messagesInner");
  clearNode(inner);

  if (chat.messages.length === 0) {
    welcome.classList.remove("hidden");
    inner.classList.add("hidden");
    return;
  }

  welcome.classList.add("hidden");
  inner.classList.remove("hidden");

  chat.messages.forEach((msg, idx) => {
    const isLastBot = msg.role === "bot" && idx === chat.messages.length - 1;
    inner.appendChild(buildMessageRow(msg, isLastBot));
  });

  const scroll = el("messagesScroll");
  scroll.scrollTop = scroll.scrollHeight;
}

function renderAll() {
  renderSidebar();
  renderMessages();
}

function createNewChat() {
  if (pendingTimer !== null) {
    window.clearTimeout(pendingTimer);
    pendingTimer = null;
  }
  const existing = getActiveChat();
  if (existing.messages.length === 0) {
    el("composerInput").focus();
    return;
  }
  const fresh = newChatObject();
  chats.unshift(fresh);
  activeChatId = fresh.id;
  saveChats(chats);
  el("sidebar").classList.remove("open");
  renderAll();
  el("composerInput").focus();
}

function deleteChat(id) {
  chats = chats.filter((c) => c.id !== id);
  if (chats.length === 0) {
    chats.push(newChatObject());
  }
  if (activeChatId === id) {
    activeChatId = chats[0].id;
  }
  saveChats(chats);
  renderAll();
}

function autoResizeComposer() {
  const input = el("composerInput");
  input.style.height = "auto";
  input.style.height = Math.min(180, input.scrollHeight) + "px";
}

function sendMessage(rawText) {
  const cleaned = rawText.trim();
  if (!cleaned) {
    return;
  }
  if (pendingTimer !== null) {
    window.clearTimeout(pendingTimer);
    pendingTimer = null;
  }

  const chat = getActiveChat();
  if (chat.messages.length === 0) {
    const firstLine = cleaned.split("\n")[0].replace(/^\/+/, "");
    chat.title = firstLine.length > 32 ? firstLine.slice(0, 31) + "…" : firstLine || "Coding Chat";
  }

  chat.messages.push({ role: "user", text: cleaned });
  saveChats(chats);
  renderAll();

  // Subtle local typing indicator
  const inner = el("messagesInner");
  const typingRow = document.createElement("div");
  typingRow.className = "msg-row bot";
  const av = document.createElement("div");
  av.className = "avatar";
  av.textContent = "NB";
  const note = document.createElement("div");
  note.className = "bubble typing-note";
  note.textContent = "Nibble Bot is thinking…";
  typingRow.appendChild(av);
  typingRow.appendChild(note);
  inner.appendChild(typingRow);
  el("messagesScroll").scrollTop = el("messagesScroll").scrollHeight;

  const targetChatId = chat.id;
  pendingTimer = window.setTimeout(() => {
    pendingTimer = null;
    const target = chats.find((c) => c.id === targetChatId);
    if (!target) {
      return;
    }
    const reply = generateReply(cleaned, target);
    target.messages.push({
      role: "bot",
      text: reply.text,
      code: reply.code || "",
      lang: reply.lang || "",
      blocked: Boolean(reply.blocked),
      followUps: reply.followUps || [],
    });
    saveChats(chats);
    renderAll();
  }, 160);
}

// ------------------------------------------------------------------
// Boot
// ------------------------------------------------------------------
document.addEventListener("DOMContentLoaded", () => {
  const grid = el("starterGrid");
  STARTER_PROMPTS.forEach((item) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "starter-card";
    const tag = document.createElement("span");
    tag.className = "starter-tag";
    tag.textContent = item.tag;
    const txt = document.createElement("span");
    txt.className = "starter-text";
    txt.textContent = item.text.replace(/\n/g, " ");
    btn.appendChild(tag);
    btn.appendChild(txt);
    btn.addEventListener("click", () => sendMessage(item.text));
    grid.appendChild(btn);
  });

  el("btnNewChat").addEventListener("click", createNewChat);
  el("btnHeaderNew").addEventListener("click", createNewChat);
  el("btnOpenSidebar").addEventListener("click", () => el("sidebar").classList.add("open"));
  el("btnCloseSidebar").addEventListener("click", () => el("sidebar").classList.remove("open"));

  const input = el("composerInput");
  input.addEventListener("input", autoResizeComposer);
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      const val = input.value;
      input.value = "";
      autoResizeComposer();
      sendMessage(val);
    }
  });

  el("composerForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const val = input.value;
    input.value = "";
    autoResizeComposer();
    sendMessage(val);
  });

  document.querySelectorAll(".cmd-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      const cmd = chip.dataset.insert || "";
      if (cmd.endsWith(" ")) {
        input.value = cmd;
        autoResizeComposer();
        input.focus();
      } else {
        sendMessage(cmd);
      }
    });
  });

  renderAll();
  input.focus();
});
