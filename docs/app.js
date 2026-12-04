"use strict";

const GUIDES = [
  {
    title: "HTML Page Structure",
    lang: "html",
    badge: "HTML",
    summary:
      "Start every HTML5 document with <!DOCTYPE html>, a <head> for metadata/title, and a <body> for visible content.",
    code:
      "<!DOCTYPE html>\n" +
      '<html lang="en">\n' +
      "<head>\n" +
      '  <meta charset="UTF-8">\n' +
      "  <title>My Page</title>\n" +
      "</head>\n" +
      "<body>\n" +
      "  <h1>Hello World!</h1>\n" +
      "  <p>This is a paragraph.</p>\n" +
      "</body>\n" +
      "</html>",
  },
  {
    title: "HTML Links & Accessible Images",
    lang: "html",
    badge: "HTML",
    summary:
      "Use <a href> for links and <img src alt> for pictures. Always include a descriptive alt attribute for accessibility.",
    code:
      '<a href="about.html">About This Project</a>\n' +
      '<img src="robot.png" alt="A friendly green robot" width="200">',
  },
  {
    title: "HTML Buttons & Forms",
    lang: "html",
    badge: "HTML",
    summary:
      "Pair each <input> with a <label for> matching its id attribute so forms stay clear and accessible.",
    code:
      "<form>\n" +
      '  <label for="name">Your Name:</label>\n' +
      '  <input id="name" type="text" placeholder="Alex" required>\n' +
      '  <button type="submit">Say Hi</button>\n' +
      "</form>",
  },
  {
    title: "CSS Box Model",
    lang: "css",
    badge: "CSS",
    summary:
      "Every element wraps content in padding (inside space), border, and margin (outside space). box-sizing: border-box simplifies sizing.",
    code:
      ".box {\n" +
      "  box-sizing: border-box;\n" +
      "  width: 240px;\n" +
      "  padding: 16px;\n" +
      "  border: 2px solid #10b981;\n" +
      "  margin: 20px auto;\n" +
      "}",
  },
  {
    title: "CSS Flexbox & Centering",
    lang: "css",
    badge: "CSS",
    summary:
      "Arrange rows or columns cleanly with display: flex, justify-content, align-items, and gap.",
    code:
      ".centered {\n" +
      "  display: flex;\n" +
      "  justify-content: center;\n" +
      "  align-items: center;\n" +
      "  gap: 16px;\n" +
      "}",
  },
  {
    title: "CSS Responsive Grid",
    lang: "css",
    badge: "CSS",
    summary:
      "CSS Grid lays out rows and columns together. auto-fit with minmax() automatically wraps cards on smaller screens.",
    code:
      ".grid {\n" +
      "  display: grid;\n" +
      "  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));\n" +
      "  gap: 16px;\n" +
      "}",
  },
  {
    title: "JavaScript Variables (let & const)",
    lang: "js",
    badge: "JS",
    summary:
      "Prefer const for values that do not get reassigned, and let when a value updates (like a score counter).",
    code:
      'const playerName = "Sam";\n' +
      "let score = 0;\n" +
      "score += 10;\n" +
      "console.log(playerName + ': ' + score);",
  },
  {
    title: "JavaScript Click Events & DOM",
    lang: "js",
    badge: "JS",
    summary:
      "Find elements with querySelector() or getElementById(), attach addEventListener(), and update textContent safely.",
    code:
      'const btn = document.querySelector("#myBtn");\n' +
      'const msg = document.querySelector("#status");\n' +
      'btn.addEventListener("click", () => {\n' +
      '  msg.textContent = "Button clicked!";\n' +
      "});",
  },
  {
    title: "Python Variables, print() & input()",
    lang: "python",
    badge: "PYTHON",
    summary:
      "input() always returns a string (str). Convert numbers with int() or float(), and format messages with f-strings.",
    code:
      'name = input("What is your name? ")\n' +
      'age = int(input("How old are you? "))\n' +
      'print(f"Hi {name}, next year you will be {age + 1}!")',
  },
  {
    title: "Python Loops (for & while)",
    lang: "python",
    badge: "PYTHON",
    summary:
      "Use a for loop over range() or a list when the count is known, and while to repeat until a condition becomes False.",
    code:
      "for i in range(1, 6):\n" +
      '    print(f"Count: {i}")\n\n' +
      'fruits = ["apple", "banana", "mango"]\n' +
      "for fruit in fruits:\n" +
      "    print(fruit)",
  },
  {
    title: "Python Functions (def) & Lists",
    lang: "python",
    badge: "PYTHON",
    summary:
      "Group reusable steps with def and return results to the caller. Use == (not =) for comparisons.",
    code:
      "def area_of_rectangle(width, height):\n" +
      "    return width * height\n\n" +
      "print(area_of_rectangle(6, 4))  # 24",
  },
  {
    title: "Debugging & Atomic Git Commits",
    lang: "general",
    badge: "GENERAL",
    summary:
      "Read Python tracebacks from the bottom line up (error type + line number), and keep each git commit focused on one small working change.",
    code:
      "git status\n" +
      "git diff\n" +
      "git add index.html\n" +
      'git commit -m "feat: add header section"',
  },
];

let activeLang = "all";

function copySnippet(text, button) {
  if (!navigator.clipboard || typeof navigator.clipboard.writeText !== "function") {
    button.textContent = "Select & Copy";
    window.setTimeout(() => {
      button.textContent = "Copy";
    }, 1500);
    return;
  }
  navigator.clipboard.writeText(text).then(
    () => {
      button.textContent = "Copied!";
      window.setTimeout(() => {
        button.textContent = "Copy";
      }, 1500);
    },
    () => {
      button.textContent = "Copy failed";
      window.setTimeout(() => {
        button.textContent = "Copy";
      }, 1500);
    }
  );
}

function renderGuides(query) {
  const grid = document.getElementById("guidesGrid");
  if (!grid) {
    return;
  }
  while (grid.firstChild) {
    grid.removeChild(grid.firstChild);
  }

  const needle = query.trim().toLowerCase();
  const matches = GUIDES.filter((item) => {
    if (activeLang !== "all" && item.lang !== activeLang) {
      return false;
    }
    if (!needle) {
      return true;
    }
    return (
      item.title.toLowerCase().includes(needle) ||
      item.summary.toLowerCase().includes(needle) ||
      item.badge.toLowerCase().includes(needle) ||
      item.code.toLowerCase().includes(needle)
    );
  });

  if (matches.length === 0) {
    const empty = document.createElement("p");
    empty.className = "empty-state";
    empty.textContent = "No matching offline coding guides. Try searching for flexbox, loop, button, or git.";
    grid.appendChild(empty);
    return;
  }

  matches.forEach((item) => {
    const card = document.createElement("article");
    card.className = "guide-card";

    const head = document.createElement("div");
    head.className = "guide-card-head";

    const badge = document.createElement("span");
    badge.className = item.lang === "css" || item.lang === "js" ? "card-tag sky" : "card-tag";
    if (item.lang === "python") {
      badge.className = "card-tag amber";
    }
    badge.textContent = item.badge;

    const copyBtn = document.createElement("button");
    copyBtn.type = "button";
    copyBtn.className = "copy-btn";
    copyBtn.textContent = "Copy";
    copyBtn.addEventListener("click", () => copySnippet(item.code, copyBtn));

    head.appendChild(badge);
    head.appendChild(copyBtn);

    const title = document.createElement("h3");
    title.textContent = item.title;

    const summary = document.createElement("p");
    summary.textContent = item.summary;

    const pre = document.createElement("pre");
    const codeEl = document.createElement("code");
    codeEl.textContent = item.code;
    pre.appendChild(codeEl);

    card.appendChild(head);
    card.appendChild(title);
    card.appendChild(summary);
    card.appendChild(pre);
    grid.appendChild(card);
  });
}

document.addEventListener("DOMContentLoaded", () => {
  const searchInput = document.getElementById("guideSearch");
  const pills = document.querySelectorAll("#filterPills .pill-btn");

  pills.forEach((btn) => {
    btn.addEventListener("click", () => {
      activeLang = btn.dataset.lang || "all";
      pills.forEach((other) => other.classList.remove("active"));
      btn.classList.add("active");
      renderGuides(searchInput ? searchInput.value : "");
    });
  });

  if (searchInput) {
    searchInput.addEventListener("input", () => {
      renderGuides(searchInput.value);
    });
  }

  renderGuides("");
});
