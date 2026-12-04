"""Offline-only coding tutor, static code checker, and template generator.

Runs completely locally with zero external network calls, zero API keys, and
no arbitrary code execution (Python analysis uses ast.parse; HTML uses HTMLParser).
"""

from __future__ import annotations

import ast
import json
import re
from collections import Counter
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from nibble_search.models import SafetyPolicy
from nibble_search.safety import evaluate_safety

HTML_VOID_TAGS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)

_TOKEN_RE = re.compile(r"[a-z0-9_+#.-]+")


@dataclass(frozen=True)
class Diagnostic:
    """A single static analysis finding for a source file."""

    level: str  # "error", "warning", or "info"
    line: Optional[int]
    message: str

    def format(self) -> str:
        prefix = {"error": "[ERROR]", "warning": "[WARN]", "info": "[TIP]"}.get(
            self.level, "[INFO]"
        )
        loc = f"Line {self.line}: " if self.line is not None else ""
        return f"{prefix} {loc}{self.message}"


@dataclass(frozen=True)
class ProposedEdit:
    """A suggested file creation or update that requires explicit user confirmation."""

    rel_path: str
    content: str
    summary: str


@dataclass
class AgentResponse:
    """Structured reply returned by OfflineCodingAgent.respond()."""

    reply: str
    code_snippet: str = ""
    snippet_language: str = ""
    proposed_edit: Optional[ProposedEdit] = None
    diagnostics: List[Diagnostic] = field(default_factory=list)
    blocked_by_filter: bool = False


@dataclass(frozen=True)
class _Lesson:
    id: str
    title: str
    language: str
    tags: Tuple[str, ...]
    phrases: Tuple[str, ...]
    explanation: str
    snippet: str


@dataclass(frozen=True)
class _Template:
    key: str
    aliases: Tuple[str, ...]
    filename: str
    language: str
    summary: str
    content: str


# ----------------------------------------------------------------------
# Curated Starter Templates (always gated by diff confirmation on save)
# ----------------------------------------------------------------------
TEMPLATES: Tuple[_Template, ...] = (
    _Template(
        key="html",
        aliases=("webpage", "page", "site", "index"),
        filename="index.html",
        language="html",
        summary="Starter responsive HTML5 webpage",
        content=(
            "<!DOCTYPE html>\n"
            '<html lang="en">\n'
            "<head>\n"
            '  <meta charset="UTF-8">\n'
            '  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
            "  <title>My First Webpage</title>\n"
            '  <link rel="stylesheet" href="styles.css">\n'
            "</head>\n"
            "<body>\n"
            "  <header>\n"
            "    <h1>Hello, Web!</h1>\n"
            "    <p>Built with HTML, CSS, and JavaScript.</p>\n"
            "  </header>\n"
            "  <main>\n"
            '    <button id="countBtn">Clicked 0 times</button>\n'
            "  </main>\n"
            '  <script src="script.js"></script>\n'
            "</body>\n"
            "</html>\n"
        ),
    ),
    _Template(
        key="css",
        aliases=("style", "styles", "stylesheet"),
        filename="styles.css",
        language="css",
        summary="Clean starter stylesheet using Flexbox",
        content=(
            ":root {\n"
            "  --bg: #0f172a;\n"
            "  --card: #1e293b;\n"
            "  --text: #f8fafc;\n"
            "  --accent: #10b981;\n"
            "}\n\n"
            "* {\n"
            "  box-sizing: border-box;\n"
            "}\n\n"
            "body {\n"
            "  margin: 0;\n"
            "  min-height: 100vh;\n"
            "  font-family: system-ui, sans-serif;\n"
            "  background: var(--bg);\n"
            "  color: var(--text);\n"
            "  display: flex;\n"
            "  flex-direction: column;\n"
            "  align-items: center;\n"
            "  justify-content: center;\n"
            "  gap: 1.25rem;\n"
            "}\n\n"
            "button {\n"
            "  background: var(--accent);\n"
            "  color: #022c22;\n"
            "  border: none;\n"
            "  border-radius: 10px;\n"
            "  padding: 0.75rem 1.25rem;\n"
            "  font-size: 1rem;\n"
            "  font-weight: 600;\n"
            "  cursor: pointer;\n"
            "}\n\n"
            "button:hover {\n"
            "  opacity: 0.9;\n"
            "}\n"
        ),
    ),
    _Template(
        key="js",
        aliases=("javascript", "script"),
        filename="script.js",
        language="js",
        summary="Starter JavaScript file with a button click counter",
        content=(
            "let count = 0;\n"
            'const button = document.getElementById("countBtn");\n\n'
            "if (button) {\n"
            '  button.addEventListener("click", () => {\n'
            "    count += 1;\n"
            '    const label = count === 1 ? "time" : "times";\n'
            "    button.textContent = `Clicked ${count} ${label}`;\n"
            "  });\n"
            "}\n"
        ),
    ),
    _Template(
        key="python",
        aliases=("py", "main"),
        filename="main.py",
        language="python",
        summary="Starter Python script with functions, lists, and a loop",
        content=(
            '"""Starter Python program."""\n\n'
            "def greet(name: str) -> str:\n"
            '    return f"Hello, {name}! Welcome to Python."\n\n\n'
            "def main() -> None:\n"
            '    topics = ["variables", "loops", "functions", "lists"]\n'
            '    print(greet("Coder"))\n'
            '    print("Today\'s coding topics:")\n'
            "    for number, topic in enumerate(topics, start=1):\n"
            '        print(f"  {number}. {topic}")\n\n\n'
            'if __name__ == "__main__":\n'
            "    main()\n"
        ),
    ),
    _Template(
        key="game",
        aliases=("guess", "guessing"),
        filename="guess_number.py",
        language="python",
        summary="Number-guessing game written in Python",
        content=(
            '"""Classic 1-to-20 number guessing game."""\n\n'
            "import random\n\n\n"
            "def play() -> None:\n"
            "    secret = random.randint(1, 20)\n"
            "    attempts = 0\n"
            '    print("I picked a number between 1 and 20!")\n\n'
            "    while True:\n"
            '        raw = input("Your guess: ").strip()\n'
            "        if not raw.isdigit():\n"
            '            print("Please type a whole number.")\n'
            "            continue\n"
            "        guess = int(raw)\n"
            "        attempts += 1\n"
            "        if guess < secret:\n"
            '            print("Too low! Try higher.")\n'
            "        elif guess > secret:\n"
            '            print("Too high! Try lower.")\n'
            "        else:\n"
            '            print(f"Nice! You got {secret} in {attempts} tries.")\n'
            "            break\n\n\n"
            'if __name__ == "__main__":\n'
            "    play()\n"
        ),
    ),
    _Template(
        key="card",
        aliases=("profile",),
        filename="profile_card.html",
        language="html",
        summary="Self-contained HTML + CSS profile card",
        content=(
            "<!DOCTYPE html>\n"
            '<html lang="en">\n'
            "<head>\n"
            '  <meta charset="UTF-8">\n'
            "  <title>Coder Profile Card</title>\n"
            "  <style>\n"
            "    body {\n"
            "      margin: 0; min-height: 100vh; display: grid; place-items: center;\n"
            "      background: #020617; color: #f8fafc; font-family: system-ui, sans-serif;\n"
            "    }\n"
            "    .card {\n"
            "      width: 300px; padding: 24px; border-radius: 18px;\n"
            "      background: #0f172a; border: 1px solid #334155; text-align: center;\n"
            "    }\n"
            "    .avatar {\n"
            "      width: 64px; height: 64px; margin: 0 auto 12px; border-radius: 16px;\n"
            "      background: #10b981; color: #022c22; font-weight: 800; font-size: 24px;\n"
            "      display: grid; place-items: center;\n"
            "    }\n"
            "    .tag {\n"
            "      display: inline-block; margin: 4px; padding: 4px 10px; border-radius: 999px;\n"
            "      background: #1e293b; color: #34d399; font-size: 12px;\n"
            "    }\n"
            "  </style>\n"
            "</head>\n"
            "<body>\n"
            '  <article class="card">\n'
            '    <div class="avatar">NC</div>\n'
            "    <h2>Nibble Coder</h2>\n"
            "    <p>Learning web design and Python one project at a time.</p>\n"
            "    <div>\n"
            '      <span class="tag">HTML</span>\n'
            '      <span class="tag">CSS</span>\n'
            '      <span class="tag">Python</span>\n'
            "    </div>\n"
            "  </article>\n"
            "</body>\n"
            "</html>\n"
        ),
    ),
)

# ----------------------------------------------------------------------
# Offline Coding Tutor Knowledge Base
# ----------------------------------------------------------------------
LESSONS: Tuple[_Lesson, ...] = (
    _Lesson(
        id="html_basics",
        title="HTML Page Structure",
        language="html",
        tags=("html", "doctype", "head", "body", "structure", "boilerplate", "tag", "tags", "webpage"),
        phrases=("html page", "basic html", "start html", "html structure"),
        explanation=(
            "Every HTML5 page starts with `<!DOCTYPE html>`, followed by `<html>` containing "
            "a `<head>` (page title, metadata, CSS links) and a `<body>` (everything visible on screen)."
        ),
        snippet=(
            "<!DOCTYPE html>\n"
            '<html lang="en">\n'
            "<head>\n"
            '  <meta charset="UTF-8">\n'
            "  <title>My Page</title>\n"
            "</head>\n"
            "<body>\n"
            "  <h1>Hello World!</h1>\n"
            "  <p>This is a paragraph.</p>\n"
            "</body>\n"
            "</html>"
        ),
    ),
    _Lesson(
        id="html_links_images",
        title="HTML Links & Images",
        language="html",
        tags=("html", "link", "links", "anchor", "href", "image", "images", "img", "src", "alt"),
        phrases=("add image", "add a link", "html link", "html image"),
        explanation=(
            "Use `<a href=\"...\">` for clickable links and `<img src=\"...\" alt=\"...\">` for images. "
            "Always add a descriptive `alt` attribute so screen readers (and broken-image placeholders) explain the picture."
        ),
        snippet=(
            '<a href="https://www.w3schools.com/">Visit W3Schools</a>\n'
            '<img src="robot.png" alt="A friendly green robot" width="200">'
        ),
    ),
    _Lesson(
        id="html_lists_tables",
        title="HTML Lists & Tables",
        language="html",
        tags=("html", "list", "lists", "ul", "ol", "li", "bullet", "numbered", "table", "tr", "td", "th"),
        phrases=("bullet list", "numbered list", "html table", "html list"),
        explanation=(
            "Use `<ul>` for bulleted lists, `<ol>` for numbered lists (with `<li>` items inside), "
            "and `<table>` with `<tr>` (row), `<th>` (header cell), and `<td>` (data cell) for grids of data."
        ),
        snippet=(
            "<ul>\n"
            "  <li>HTML</li>\n"
            "  <li>CSS</li>\n"
            "  <li>Python</li>\n"
            "</ul>"
        ),
    ),
    _Lesson(
        id="html_forms_buttons",
        title="HTML Buttons & Forms",
        language="html",
        tags=("html", "button", "form", "input", "label", "submit", "textbox", "checkbox"),
        phrases=("make a button", "html form", "text input"),
        explanation=(
            "Pair every `<input>` with a `<label for=\"...\">` matching its `id`. "
            "Use `type=\"button\"` for buttons handled by JavaScript, or `type=\"submit\"` to submit a form."
        ),
        snippet=(
            "<form>\n"
            '  <label for="name">Your Name:</label>\n'
            '  <input id="name" type="text" placeholder="Alex" required>\n'
            '  <button type="submit">Say Hi</button>\n'
            "</form>"
        ),
    ),
    _Lesson(
        id="css_selectors",
        title="CSS Selectors, Classes & IDs",
        language="css",
        tags=("css", "selector", "selectors", "class", "id", "style", "color", "background", "font"),
        phrases=("css class", "css id", "change color", "link css"),
        explanation=(
            "CSS targets elements by tag (`p`), class (`.card` — reusable on many elements), "
            "or ID (`#header` — unique to one element). Prefer classes for styling."
        ),
        snippet=(
            "h1 { color: #34d399; }\n"
            ".card { background: #1e293b; padding: 16px; border-radius: 12px; }\n"
            "#hero { text-align: center; }"
        ),
    ),
    _Lesson(
        id="css_box_model",
        title="CSS Box Model (Margin, Border, Padding)",
        language="css",
        tags=("css", "box", "model", "margin", "padding", "border", "width", "height", "box-sizing"),
        phrases=("box model", "margin vs padding", "difference between margin and padding"),
        explanation=(
            "Every HTML element is a box with four layers from inside out: "
            "**Content** -> **Padding** (space inside the border) -> **Border** -> **Margin** (space outside the border). "
            "Adding `box-sizing: border-box;` makes `width` include padding and border."
        ),
        snippet=(
            ".box {\n"
            "  box-sizing: border-box;\n"
            "  width: 240px;\n"
            "  padding: 16px;       /* inner space */\n"
            "  border: 2px solid #10b981;\n"
            "  margin: 20px auto;   /* outer space + horizontal centering */\n"
            "}"
        ),
    ),
    _Lesson(
        id="css_flexbox",
        title="CSS Flexbox & Centering",
        language="css",
        tags=("css", "flex", "flexbox", "center", "align", "justify", "navbar", "row", "column", "gap"),
        phrases=("center a div", "css flexbox", "flexbox navbar", "align items"),
        explanation=(
            "Flexbox arranges child items in a row or column. Put `display: flex;` on the parent container, "
            "use `justify-content` along the main axis, `align-items` across it, and `gap` for spacing."
        ),
        snippet=(
            ".navbar {\n"
            "  display: flex;\n"
            "  justify-content: space-between;\n"
            "  align-items: center;\n"
            "  gap: 16px;\n"
            "}\n\n"
            ".centered {\n"
            "  display: flex;\n"
            "  justify-content: center;\n"
            "  align-items: center;\n"
            "}"
        ),
    ),
    _Lesson(
        id="css_grid",
        title="CSS Grid Layout",
        language="css",
        tags=("css", "grid", "columns", "rows", "responsive", "cards", "layout"),
        phrases=("css grid", "card grid", "grid layout"),
        explanation=(
            "CSS Grid handles 2D layouts (rows and columns at once). "
            "`repeat(auto-fit, minmax(220px, 1fr))` automatically wraps cards on smaller screens."
        ),
        snippet=(
            ".grid {\n"
            "  display: grid;\n"
            "  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));\n"
            "  gap: 16px;\n"
            "}"
        ),
    ),
    _Lesson(
        id="js_variables",
        title="JavaScript Variables (`let` & `const`)",
        language="js",
        tags=("js", "javascript", "variable", "variables", "let", "const", "var", "string", "number"),
        phrases=("js variable", "let vs const", "javascript variables"),
        explanation=(
            "Use `const` by default for values that shouldn't be reassigned, and `let` when a value changes "
            "(like a game score). Avoid older `var` because it ignores block `{}` scope."
        ),
        snippet=(
            'const playerName = "Sam";\n'
            "let score = 0;\n"
            "score += 10;\n"
            "console.log(`${playerName}: ${score}`);"
        ),
    ),
    _Lesson(
        id="js_functions",
        title="JavaScript Functions",
        language="js",
        tags=("js", "javascript", "function", "functions", "arrow", "return", "parameter"),
        phrases=("js function", "arrow function", "javascript function"),
        explanation=(
            "Functions group reusable steps. You can write a standard `function name(param) { ... }` "
            "or a concise arrow function `const add = (a, b) => a + b;`."
        ),
        snippet=(
            "function greet(name) {\n"
            "  return `Hi, ${name}!`;\n"
            "}\n\n"
            "const double = (n) => n * 2;\n"
            'console.log(greet("Mia"), double(7));'
        ),
    ),
    _Lesson(
        id="js_loops_arrays",
        title="JavaScript Loops & Arrays",
        language="js",
        tags=("js", "javascript", "loop", "loops", "for", "while", "array", "arrays", "foreach", "map"),
        phrases=("js loop", "for loop in javascript", "loop through array"),
        explanation=(
            "Arrays store ordered lists (`[\"a\", \"b\"]`). Use `for (const item of items)` "
            "to visit every item cleanly, or a classic `for (let i = 0; i < 5; i++)` counter loop."
        ),
        snippet=(
            'const colors = ["emerald", "sky", "amber"];\n'
            "for (const color of colors) {\n"
            "  console.log(color);\n"
            "}"
        ),
    ),
    _Lesson(
        id="js_dom_events",
        title="JavaScript DOM & Click Events",
        language="js",
        tags=("js", "javascript", "dom", "click", "event", "addeventlistener", "button", "queryselector", "getelementbyid", "textcontent"),
        phrases=("button click", "change text", "event listener", "click event"),
        explanation=(
            "Select an element with `document.getElementById()` or `document.querySelector()`, "
            "then attach `addEventListener(\"click\", ...)` and update `.textContent` (safer than `.innerHTML` for plain text)."
        ),
        snippet=(
            'const btn = document.querySelector("#myBtn");\n'
            'const msg = document.querySelector("#status");\n'
            'btn.addEventListener("click", () => {\n'
            '  msg.textContent = "Button clicked!";\n'
            "});"
        ),
    ),
    _Lesson(
        id="py_variables_io",
        title="Python Variables, `print()` & `input()`",
        language="python",
        tags=("python", "py", "variable", "variables", "print", "input", "string", "int", "float", "fstring", "type"),
        phrases=("python variable", "user input", "f-string", "print in python"),
        explanation=(
            "`input()` always returns a string (`str`). Convert numeric input with `int()` or `float()`. "
            "Use f-strings (`f\"Hello, {name}!\"`) to insert variables cleanly into text."
        ),
        snippet=(
            'name = input("What is your name? ")\n'
            'age = int(input("How old are you? "))\n'
            'print(f"Hi {name}, next year you will be {age + 1}!")'
        ),
    ),
    _Lesson(
        id="py_conditionals",
        title="Python Conditionals (`if` / `elif` / `else`)",
        language="python",
        tags=("python", "py", "if", "elif", "else", "conditional", "boolean", "compare", "and", "or"),
        phrases=("if statement", "if else python", "comparison operator"),
        explanation=(
            "Use `==` to compare values (not `=`, which assigns a variable). "
            "Remember the colon `:` at the end of `if`, `elif`, and `else`, and indent the code inside by 4 spaces."
        ),
        snippet=(
            "score = 85\n"
            "if score >= 90:\n"
            '    print("Grade: A")\n'
            "elif score >= 80:\n"
            '    print("Grade: B")\n'
            "else:\n"
            '    print("Keep practicing!")'
        ),
    ),
    _Lesson(
        id="py_loops",
        title="Python Loops (`for` & `while`)",
        language="python",
        tags=("python", "py", "loop", "loops", "for", "while", "range", "break", "continue", "enumerate"),
        phrases=("for loop", "while loop", "python loop", "range function"),
        explanation=(
            "Use a `for` loop when repeating a known number of times (`range(5)` gives `0, 1, 2, 3, 4`) "
            "or iterating over a list. Use a `while` loop to repeat until a condition becomes `False`."
        ),
        snippet=(
            "for i in range(1, 6):\n"
            '    print(f"Count: {i}")\n\n'
            'fruits = ["apple", "banana", "mango"]\n'
            "for fruit in fruits:\n"
            "    print(fruit)"
        ),
    ),
    _Lesson(
        id="py_functions",
        title="Python Functions (`def`)",
        language="python",
        tags=("python", "py", "function", "functions", "def", "return", "parameter", "argument"),
        phrases=("python function", "define a function", "return value"),
        explanation=(
            "Define reusable functions with `def name(parameters):`. "
            "Use `return` to send a result back to the caller (printing displays text, returning hands back data)."
        ),
        snippet=(
            "def area_of_rectangle(width, height):\n"
            "    return width * height\n\n"
            "print(area_of_rectangle(6, 4))  # 24"
        ),
    ),
    _Lesson(
        id="py_lists_dicts",
        title="Python Lists & Dictionaries",
        language="python",
        tags=("python", "py", "list", "lists", "append", "dict", "dictionary", "dictionaries", "key", "value", "slice"),
        phrases=("python list", "python dictionary", "key value"),
        explanation=(
            "**Lists** (`[...]`) hold ordered items accessed by index (starting at `0`). "
            "**Dictionaries** (`{key: value}`) store labeled pairs for fast lookup by key."
        ),
        snippet=(
            'scores = [10, 20, 30]\n'
            "scores.append(40)\n\n"
            'student = {"name": "Kai", "level": 3}\n'
            'print(student["name"], scores[0])'
        ),
    ),
    _Lesson(
        id="py_classes",
        title="Python Classes & Objects",
        language="python",
        tags=("python", "py", "class", "classes", "object", "oop", "init", "self", "method"),
        phrases=("python class", "object oriented", "__init__"),
        explanation=(
            "A `class` is a blueprint for creating objects that bundle data (attributes) and actions (methods). "
            "`__init__` runs automatically when a new object is created, and `self` refers to that specific object."
        ),
        snippet=(
            "class Pet:\n"
            "    def __init__(self, name, kind):\n"
            "        self.name = name\n"
            "        self.kind = kind\n\n"
            "    def speak(self):\n"
            '        print(f"{self.name} the {self.kind} says hi!")\n\n'
            'Pet("Pixel", "cat").speak()'
        ),
    ),
    _Lesson(
        id="py_recursion",
        title="Recursion (Functions Calling Themselves)",
        language="python",
        tags=("python", "py", "recursion", "recursive", "factorial", "base", "case"),
        phrases=("base case", "recursive function"),
        explanation=(
            "A recursive function solves a problem by calling itself on a smaller input. "
            "Always include a **base case** so it stops instead of causing a `RecursionError`."
        ),
        snippet=(
            "def factorial(n):\n"
            "    if n <= 1:          # base case\n"
            "        return 1\n"
            "    return n * factorial(n - 1)\n\n"
            "print(factorial(5))     # 120"
        ),
    ),
    _Lesson(
        id="debugging_errors",
        title="Common Coding Errors & Debugging Tips",
        language="python",
        tags=("error", "errors", "bug", "bugs", "debug", "debugging", "syntaxerror", "indentationerror", "nameerror", "typeerror", "indexerror", "traceback"),
        phrases=("fix error", "syntax error", "name error", "indentation error", "type error", "index error"),
        explanation=(
            "Read error messages from the **bottom line up** — they tell you the file, line number, and error type:\n"
            "- **SyntaxError**: Typo, missing `:`, or unclosed `(` / quote.\n"
            "- **IndentationError**: Uneven spaces or mixed tabs/spaces.\n"
            "- **NameError**: Variable/function spelled wrong or used before defining.\n"
            "- **TypeError**: Mixing incompatible types (e.g., `\"age: \" + 12` -> use `str(12)` or an f-string).\n"
            "- **IndexError**: List index out of range (remember indices start at `0`).\n"
            "Type `/check` to run the offline checker on your currently open project file!"
        ),
        snippet=(
            "# Instead of: print('Score: ' + 10)  -> TypeError\n"
            "score = 10\n"
            'print(f"Score: {score}")'
        ),
    ),
    _Lesson(
        id="git_basics",
        title="Git & Atomic Commits Basics",
        language="text",
        tags=("git", "commit", "commits", "atomic", "branch", "status", "diff", "add", "version"),
        phrases=("atomic commit", "git commit", "git status"),
        explanation=(
            "An **atomic commit** groups one small, complete, working change with a clear message "
            "(for example, `feat: add score counter`). That makes history easy to read and mistakes easy to undo."
        ),
        snippet=(
            "git status\n"
            "git diff\n"
            "git add index.html\n"
            'git commit -m "feat: add header section"'
        ),
    ),
)


# ----------------------------------------------------------------------
# Static Language Detection & Checking (NO code execution)
# ----------------------------------------------------------------------
def detect_language(filename: str, code: str = "") -> str:
    ext = Path(filename.strip()).suffix.lower() if filename else ""
    mapping = {
        ".py": "python",
        ".html": "html",
        ".htm": "html",
        ".css": "css",
        ".js": "js",
        ".mjs": "js",
        ".json": "json",
        ".md": "markdown",
        ".txt": "text",
        ".svg": "html",
        ".xml": "xml",
    }
    if ext in mapping:
        return mapping[ext]
    sample = code.lstrip()
    if sample.startswith("<!DOCTYPE") or sample.startswith("<html"):
        return "html"
    if sample.startswith("{") or sample.startswith("["):
        return "json"
    if re.search(r"^\s*def\s+\w+\(", code, re.MULTILINE):
        return "python"
    return "text"


def _check_python(code: str) -> List[Diagnostic]:
    diagnostics: List[Diagnostic] = []
    try:
        tree = ast.parse(code)
    except IndentationError as exc:
        diagnostics.append(
            Diagnostic(
                level="error",
                line=exc.lineno,
                message=f"IndentationError: {exc.msg}. Tip: use 4 consistent spaces per indent level.",
            )
        )
        return diagnostics
    except SyntaxError as exc:
        hint = ""
        line_text = (exc.text or "").strip()
        if re.match(r"^(if|elif|else|for|while|def|class|try|except|finally|with)\b", line_text) and not line_text.endswith(":"):
            hint = " Tip: check if you forgot a colon ':' at the end of the line."
        elif "print " in line_text:
            hint = ' Tip: in Python 3, print needs parentheses like print("hello").'
        elif re.match(r"^(if|elif|while)\b.*[^=!<>]=[^=]", line_text):
            hint = " Tip: use '==' to compare values ('=' is for assignment)."
        diagnostics.append(
            Diagnostic(
                level="error",
                line=exc.lineno,
                message=f"SyntaxError: {exc.msg}.{hint}",
            )
        )
        return diagnostics

    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            diagnostics.append(
                Diagnostic(
                    level="warning",
                    line=node.lineno,
                    message="Bare 'except:' catches everything (even Ctrl+C). Prefer 'except Exception:' or a specific error type.",
                )
            )
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for default in node.args.defaults + [d for d in node.args.kw_defaults if d is not None]:
                if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                    diagnostics.append(
                        Diagnostic(
                            level="warning",
                            line=node.lineno,
                            message=(
                                f"Function '{node.name}' uses a mutable default argument ([], {{}}). "
                                "Use None as the default and create the list/dict inside the function."
                            ),
                        )
                    )
                    break

    return diagnostics


class _HtmlInspector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: List[Tuple[str, int]] = []
        self.diagnostics: List[Diagnostic] = []
        self.has_doctype = False
        self.has_html = False
        self.has_title = False
        self.in_title = False
        self.title_parts: List[str] = []
        self.tag_counts: Counter = Counter()
        self.headings: List[str] = []
        self._heading_tag: Optional[str] = None
        self._heading_buf: List[str] = []

    def handle_decl(self, decl: str) -> None:
        if decl.strip().lower().startswith("doctype html"):
            self.has_doctype = True

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        lower = tag.lower()
        line = self.getpos()[0]
        self.tag_counts[lower] += 1
        if lower == "html":
            self.has_html = True
        elif lower == "title":
            self.has_title = True
            self.in_title = True
        elif lower in ("h1", "h2", "h3"):
            self._heading_tag = lower
            self._heading_buf = []

        if lower == "img":
            attr_names = {k.lower() for k, _ in attrs}
            if "alt" not in attr_names:
                self.diagnostics.append(
                    Diagnostic(
                        level="info",
                        line=line,
                        message='<img> tag is missing an "alt" attribute for accessibility.',
                    )
                )

        if lower not in HTML_VOID_TAGS:
            self.stack.append((lower, line))

    def handle_startendtag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        lower = tag.lower()
        self.tag_counts[lower] += 1
        if lower == "img":
            attr_names = {k.lower() for k, _ in attrs}
            if "alt" not in attr_names:
                self.diagnostics.append(
                    Diagnostic(
                        level="info",
                        line=self.getpos()[0],
                        message='<img> tag is missing an "alt" attribute for accessibility.',
                    )
                )

    def handle_endtag(self, tag: str) -> None:
        lower = tag.lower()
        line = self.getpos()[0]
        if lower == "title":
            self.in_title = False
        if lower == self._heading_tag:
            text = "".join(self._heading_buf).strip()
            if text:
                self.headings.append(f"<{lower}> {text}")
            self._heading_tag = None
            self._heading_buf = []

        if lower in HTML_VOID_TAGS:
            return
        if not self.stack:
            self.diagnostics.append(
                Diagnostic(
                    level="error",
                    line=line,
                    message=f"Unexpected closing tag </{lower}> with no matching opening tag.",
                )
            )
            return
        if self.stack[-1][0] == lower:
            self.stack.pop()
            return
        # Look up stack to report a helpful mismatch without flooding errors
        for idx in range(len(self.stack) - 1, -1, -1):
            if self.stack[idx][0] == lower:
                unclosed = self.stack[idx + 1 :]
                for u_tag, u_line in reversed(unclosed):
                    self.diagnostics.append(
                        Diagnostic(
                            level="error",
                            line=u_line,
                            message=f"Opening tag <{u_tag}> was never closed before </{lower}> (line {line}).",
                        )
                    )
                del self.stack[idx:]
                return
        self.diagnostics.append(
            Diagnostic(
                level="error",
                line=line,
                message=f"Closing tag </{lower}> does not match open <{self.stack[-1][0]}> (line {self.stack[-1][1]}).",
            )
        )

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self._heading_tag is not None:
            self._heading_buf.append(data)

    def finalize(self) -> None:
        for tag, line in reversed(self.stack):
            self.diagnostics.append(
                Diagnostic(level="error", line=line, message=f"Unclosed tag <{tag}>.")
            )
        if self.has_html and not self.has_doctype:
            self.diagnostics.append(
                Diagnostic(
                    level="warning",
                    line=1,
                    message="Missing <!DOCTYPE html> declaration at the top of the page.",
                )
            )
        if self.has_html and not self.has_title:
            self.diagnostics.append(
                Diagnostic(
                    level="info",
                    line=1,
                    message="Consider adding a <title> inside <head> for the browser tab label.",
                )
            )


def _check_html(code: str) -> Tuple[List[Diagnostic], _HtmlInspector]:
    inspector = _HtmlInspector()
    inspector.feed(code)
    inspector.close()
    inspector.finalize()
    return inspector.diagnostics, inspector


def _check_json(code: str) -> List[Diagnostic]:
    try:
        json.loads(code)
    except json.JSONDecodeError as exc:
        return [
            Diagnostic(
                level="error",
                line=exc.lineno,
                message=f"Invalid JSON (column {exc.colno}): {exc.msg}.",
            )
        ]
    return []


def _check_braces(code: str, *, allow_line_comments: bool, allow_backticks: bool) -> List[Diagnostic]:
    diagnostics: List[Diagnostic] = []
    stack: List[Tuple[str, int]] = []
    pairs = {"(": ")", "[": "]", "{": "}"}
    closing = {")": "(", "]": "[", "}": "{"}

    i = 0
    n = len(code)
    line = 1
    in_block_comment = False
    block_comment_line = 1
    in_line_comment = False
    quote: Optional[str] = None
    quote_line = 1

    while i < n:
        ch = code[i]
        nxt = code[i + 1] if i + 1 < n else ""

        if ch == "\n":
            if quote in ("'", '"'):
                diagnostics.append(
                    Diagnostic(
                        level="error",
                        line=quote_line,
                        message=f"Unclosed string starting with {quote}.",
                    )
                )
                quote = None
            in_line_comment = False
            line += 1
            i += 1
            continue

        if in_line_comment:
            i += 1
            continue

        if in_block_comment:
            if ch == "*" and nxt == "/":
                in_block_comment = False
                i += 2
            else:
                i += 1
            continue

        if quote is not None:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue

        if ch == "/" and nxt == "*":
            in_block_comment = True
            block_comment_line = line
            i += 2
            continue
        if allow_line_comments and ch == "/" and nxt == "/":
            in_line_comment = True
            i += 2
            continue
        if ch in ("'", '"') or (allow_backticks and ch == "`"):
            quote = ch
            quote_line = line
            i += 1
            continue

        if ch in pairs:
            stack.append((ch, line))
        elif ch in closing:
            expected_open = closing[ch]
            if not stack:
                diagnostics.append(
                    Diagnostic(
                        level="error",
                        line=line,
                        message=f"Unexpected closing '{ch}' with no matching '{expected_open}'.",
                    )
                )
            elif stack[-1][0] != expected_open:
                open_ch, open_line = stack[-1]
                diagnostics.append(
                    Diagnostic(
                        level="error",
                        line=line,
                        message=f"Mismatched '{ch}' — expected '{pairs[open_ch]}' for '{open_ch}' opened on line {open_line}.",
                    )
                )
                stack.pop()
            else:
                stack.pop()
        i += 1

    if in_block_comment:
        diagnostics.append(
            Diagnostic(level="error", line=block_comment_line, message="Unclosed /* ... */ comment.")
        )
    if quote is not None:
        diagnostics.append(
            Diagnostic(level="error", line=quote_line, message=f"Unclosed string starting with {quote}.")
        )
    for open_ch, open_line in reversed(stack):
        diagnostics.append(
            Diagnostic(
                level="error",
                line=open_line,
                message=f"Unclosed '{open_ch}' (missing '{pairs[open_ch]}').",
            )
        )
    return diagnostics


def check_code(code: str, filename: str = "") -> List[Diagnostic]:
    """Run safe static syntax/structure checks on code without executing it."""
    if not code.strip():
        return [Diagnostic(level="info", line=None, message="File is currently empty.")]

    lang = detect_language(filename, code)
    if lang == "python":
        return _check_python(code)
    if lang == "html":
        diags, _ = _check_html(code)
        return diags
    if lang == "json":
        return _check_json(code)
    if lang == "css":
        return _check_braces(code, allow_line_comments=False, allow_backticks=False)
    if lang == "js":
        diags = _check_braces(code, allow_line_comments=True, allow_backticks=True)
        for lineno, text in enumerate(code.splitlines(), start=1):
            stripped = text.strip()
            if stripped.startswith("//"):
                continue
            unquoted = re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', '""', stripped)
            unquoted = unquoted.split("//", 1)[0]
            if re.search(r"\bvar\s+[A-Za-z_$]", unquoted):
                diags.append(
                    Diagnostic(
                        level="info",
                        line=lineno,
                        message="Consider using 'const' or 'let' instead of 'var'.",
                    )
                )
            if re.search(r"(?<![=!])==(?!=)", unquoted):
                diags.append(
                    Diagnostic(
                        level="info",
                        line=lineno,
                        message="Consider strict equality '===' instead of '=='.",
                    )
                )
        return diags
    return []


def explain_code(code: str, filename: str = "") -> str:
    """Return a friendly structural summary of the given source file."""
    label = filename or "snippet"
    lines = code.splitlines()
    non_empty = sum(1 for ln in lines if ln.strip())
    lang = detect_language(filename, code)

    if not code.strip():
        return f"`{label}` is empty (0 lines). Try `/new html` or `/new python` for a starter template!"

    parts = [f"Summary of `{label}` ({lang.upper()}, {len(lines)} lines, {non_empty} non-empty):"]

    if lang == "python":
        try:
            tree = ast.parse(code)
        except SyntaxError as exc:
            return (
                f"`{label}` has a Python syntax issue on line {exc.lineno}: {exc.msg}. "
                "Run `/check` for a quick fix hint."
            )
        imports: List[str] = []
        classes: List[str] = []
        funcs: List[str] = []
        loops = 0
        branches = 0
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imports.append(node.module)
            elif isinstance(node, ast.ClassDef):
                classes.append(node.name)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                arg_names = ", ".join(a.arg for a in node.args.args)
                funcs.append(f"{node.name}({arg_names})")
            elif isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
                loops += 1
            elif isinstance(node, ast.If):
                branches += 1
        if imports:
            parts.append(f"- **Imports:** {', '.join(sorted(set(imports)))}")
        if classes:
            parts.append(f"- **Classes:** {', '.join(classes)}")
        if funcs:
            parts.append(f"- **Functions:** {', '.join(funcs)}")
        parts.append(f"- **Control flow:** {branches} `if` check(s), {loops} loop(s)")
        return "\n".join(parts)

    if lang == "html":
        _, inspector = _check_html(code)
        title = "".join(inspector.title_parts).strip()
        if title:
            parts.append(f"- **Page title:** {title}")
        if inspector.headings:
            parts.append(f"- **Headings:** {', '.join(inspector.headings[:5])}")
        top_tags = ", ".join(f"<{t}>×{c}" for t, c in inspector.tag_counts.most_common(6))
        if top_tags:
            parts.append(f"- **Most used tags:** {top_tags}")
        links = inspector.tag_counts.get("a", 0)
        imgs = inspector.tag_counts.get("img", 0)
        scripts = inspector.tag_counts.get("script", 0)
        parts.append(f"- **Elements:** {links} link(s), {imgs} image(s), {scripts} script tag(s)")
        return "\n".join(parts)

    if lang == "css":
        rule_blocks = len(re.findall(r"\{[^{}]*\}", code))
        media_queries = len(re.findall(r"@media\b", code))
        custom_vars = len(set(re.findall(r"--[a-zA-Z0-9-]+", code)))
        parts.append(f"- **Style blocks:** ~{rule_blocks}")
        parts.append(f"- **CSS variables:** {custom_vars} | **@media rules:** {media_queries}")
        return "\n".join(parts)

    if lang == "js":
        fn_names = re.findall(r"\bfunction\s+([A-Za-z_$][A-Za-z0-9_$]*)", code)
        arrow_names = re.findall(r"\b(?:const|let)\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*=\s*\([^)]*\)\s*=>", code)
        listeners = len(re.findall(r"\.addEventListener\s*\(", code))
        all_fns = fn_names + arrow_names
        if all_fns:
            parts.append(f"- **Functions:** {', '.join(all_fns[:8])}")
        parts.append(f"- **Event listeners:** {listeners}")
        return "\n".join(parts)

    if lang == "json":
        try:
            data = json.loads(code)
        except json.JSONDecodeError as exc:
            return f"`{label}` is not valid JSON (line {exc.lineno}: {exc.msg})."
        if isinstance(data, dict):
            keys = ", ".join(list(data.keys())[:8]) or "(empty)"
            parts.append(f"- **JSON object** with {len(data)} key(s): {keys}")
        elif isinstance(data, list):
            parts.append(f"- **JSON array** with {len(data)} item(s)")
        else:
            parts.append(f"- **JSON value** of type `{type(data).__name__}`")
        return "\n".join(parts)

    parts.append("- Plain text / documentation file.")
    return "\n".join(parts)


def format_code(code: str, filename: str) -> Tuple[str, Optional[ProposedEdit]]:
    """Return a safe, approval-gated cleanup edit (JSON pretty-print or whitespace trim)."""
    if not filename:
        return "Open or name a file in the Project Editor first so I know what to format.", None

    lang = detect_language(filename, code)
    if lang == "json":
        try:
            parsed = json.loads(code)
        except json.JSONDecodeError as exc:
            return f"Cannot format invalid JSON (line {exc.lineno}: {exc.msg}).", None
        formatted = json.dumps(parsed, indent=2, ensure_ascii=False) + "\n"
        summary = f"Pretty-print JSON in {filename}"
    else:
        normalized = code.replace("\r\n", "\n").replace("\r", "\n")
        cleaned_lines = [ln.rstrip(" \t") for ln in normalized.split("\n")]
        while len(cleaned_lines) > 1 and cleaned_lines[-1] == "":
            cleaned_lines.pop()
        formatted = "\n".join(cleaned_lines) + "\n" if any(cleaned_lines) else ""
        summary = f"Trim trailing whitespace and normalize line endings in {filename}"

    if formatted == code:
        return f"`{filename}` is already cleanly formatted!", None

    return (
        f"Prepared formatting cleanup for `{filename}`. Click **Review & Save** to inspect the diff first.",
        ProposedEdit(rel_path=filename, content=formatted, summary=summary),
    )


def _match_template(query: str) -> Optional[_Template]:
    tokens = set(_TOKEN_RE.findall(query.lower()))
    for tmpl in TEMPLATES:
        if tmpl.key in tokens or any(alias in tokens for alias in tmpl.aliases):
            return tmpl
    return None


def _score_lesson(query: str, tokens: Sequence[str], lesson: _Lesson, active_lang: str) -> float:
    q_lower = query.lower()
    token_set = set(tokens)
    score = 0.0

    for phrase in lesson.phrases:
        if phrase in q_lower:
            score += 4.0

    tag_set = set(lesson.tags)
    overlap = token_set & tag_set
    score += len(overlap) * 1.5

    # Language preference boost when explicitly named
    lang_aliases: Dict[str, Tuple[str, ...]] = {
        "python": ("python", "py"),
        "js": ("js", "javascript"),
        "html": ("html", "htm"),
        "css": ("css",),
    }
    explicit_lang_mentioned = False
    for lang_key, names in lang_aliases.items():
        if token_set & set(names):
            explicit_lang_mentioned = True
            if lesson.language == lang_key:
                score += 2.5
            else:
                score -= 1.0

    # Gentle context boost for currently open file's language when user didn't name one
    if not explicit_lang_mentioned and active_lang and lesson.language == active_lang and overlap:
        score += 0.6

    return score


class OfflineCodingAgent:
    """Pure-Python offline coding assistant for the Nibble Search sidebar."""

    @staticmethod
    def help_text() -> str:
        tmpl_names = ", ".join(f"`{t.key}`" for t in TEMPLATES)
        return (
            "**Offline Coding Helper** (100% local — no internet or API key required)\n\n"
            "**Commands:**\n"
            "- `/check` — Check your open project file for syntax or structure issues\n"
            "- `/explain` — Summarize the structure of your open file\n"
            "- `/format` — Propose safe formatting cleanup (always asks before saving)\n"
            f"- `/new <template>` — Create a starter file ({tmpl_names})\n"
            "- `/topics` — Browse built-in HTML, CSS, JS, and Python guides\n"
            "- `/help` — Show this message\n\n"
            "Or ask any coding question, like *\"How do I center a div with flexbox?\"* "
            "or *\"How do for loops work in Python?\"*"
        )

    @staticmethod
    def topics_text() -> str:
        grouped: Dict[str, List[str]] = {}
        for lesson in LESSONS:
            grouped.setdefault(lesson.language.upper(), []).append(lesson.title)
        lines = ["**Available Offline Coding Guides:**"]
        for lang, titles in grouped.items():
            lines.append(f"- **{lang}:** " + "; ".join(titles))
        lines.append("\nAsk about any topic above to see an explanation and example code.")
        return "\n".join(lines)

    def _check_prompt_safety(self, prompt: str, policy: Optional[SafetyPolicy]) -> Optional[str]:
        if policy is None or not policy.master_shield or not policy.keyword_filter:
            return None
        keyword_only_policy = SafetyPolicy(
            master_shield=True,
            safe_search=False,
            domain_filter=False,
            keyword_filter=True,
            allowlist_only=False,
            blocked_keywords=list(policy.blocked_keywords),
        )
        res = evaluate_safety(prompt, keyword_only_policy)
        return res.matched_rule if res.blocked else None

    def respond(
        self,
        prompt: str,
        *,
        policy: Optional[SafetyPolicy] = None,
        active_file: str = "",
        active_code: str = "",
    ) -> AgentResponse:
        cleaned = prompt.strip()
        if not cleaned:
            return AgentResponse(reply=self.help_text())

        blocked_rule = self._check_prompt_safety(cleaned, policy)
        if blocked_rule:
            return AgentResponse(
                reply=f"Message blocked by Safety Shield ({blocked_rule}). Keep questions focused on coding!",
                blocked_by_filter=True,
            )

        lower = cleaned.lower()

        if lower in ("/help", "help", "?"):
            return AgentResponse(reply=self.help_text())

        if lower in ("/topics", "topics"):
            return AgentResponse(reply=self.topics_text())

        if lower.startswith("/check") or lower in (
            "check",
            "check code",
            "check my code",
            "check file",
            "find bugs",
        ):
            if not active_file and not active_code.strip():
                return AgentResponse(
                    reply="Open a file in the **Project Files** tab first, then run `/check` to scan it for syntax or tag issues."
                )
            diags = check_code(active_code, active_file)
            label = active_file or "current editor"
            if not diags:
                return AgentResponse(
                    reply=f"No syntax or structure problems found in `{label}`! Nice work.",
                    diagnostics=[],
                )
            lines = [f"Static check results for `{label}` ({len(diags)} item(s)):"]
            lines.extend(f"- {d.format()}" for d in diags[:15])
            if len(diags) > 15:
                lines.append(f"- ...and {len(diags) - 15} more.")
            return AgentResponse(reply="\n".join(lines), diagnostics=diags)

        if lower.startswith("/explain") or lower in (
            "explain",
            "explain file",
            "explain my code",
            "explain this file",
            "summarize file",
        ):
            if not active_file and not active_code.strip():
                return AgentResponse(
                    reply="Open a file in the **Project Files** tab first, then run `/explain`."
                )
            return AgentResponse(reply=explain_code(active_code, active_file))

        if lower.startswith("/format") or lower in ("format", "format file", "clean up file"):
            msg, edit = format_code(active_code, active_file)
            return AgentResponse(reply=msg, proposed_edit=edit)

        if lower.startswith("/new") or re.match(
            r"^(create|generate|make)\s+(a\s+)?(new\s+|starter\s+)?(html|css|js|javascript|python|py|webpage|card|profile|game|guessing)",
            lower,
        ):
            tmpl = _match_template(lower)
            if tmpl is None:
                names = ", ".join(f"`{t.key}` ({t.filename})" for t in TEMPLATES)
                return AgentResponse(
                    reply=f"Choose a starter template with `/new <name>`:\n{names}"
                )
            return AgentResponse(
                reply=(
                    f"Here is a starter **{tmpl.summary}** (`{tmpl.filename}`).\n"
                    "Click **Review & Save to Project** to preview the file and confirm before saving."
                ),
                code_snippet=tmpl.content,
                snippet_language=tmpl.language,
                proposed_edit=ProposedEdit(
                    rel_path=tmpl.filename,
                    content=tmpl.content,
                    summary=f"Create/update {tmpl.filename}: {tmpl.summary}",
                ),
            )

        # Search offline knowledge base
        tokens = _TOKEN_RE.findall(lower)
        active_lang = detect_language(active_file, active_code) if active_file else ""
        scored = sorted(
            ((_score_lesson(cleaned, tokens, lesson, active_lang), lesson) for lesson in LESSONS),
            key=lambda pair: pair[0],
            reverse=True,
        )
        best_score, best_lesson = scored[0]
        if best_score >= 1.5:
            reply = f"**{best_lesson.title}**\n\n{best_lesson.explanation}"
            return AgentResponse(
                reply=reply,
                code_snippet=best_lesson.snippet,
                snippet_language=best_lesson.language,
            )

        return AgentResponse(
            reply=(
                "I'm an **offline coding helper**, so I only know built-in HTML, CSS, JavaScript, Python, "
                "and Git guides — plus static checking on your open files.\n\n"
                "Try asking something like:\n"
                "- *How do I center a div with flexbox?*\n"
                "- *Show me a Python for loop*\n"
                "- *How do JavaScript click events work?*\n"
                "- `/topics` to see all built-in guides, or `/new html` / `/check` / `/explain`."
            )
        )
