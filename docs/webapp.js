"use strict";

const STORAGE_POLICY_KEY = "nibble_search_policy_v1";
const STORAGE_ADMIN_KEY = "nibble_search_admin_v1";
const STORAGE_FILES_KEY = "nibble_search_scratch_v1";

const ALLOWED_EXTS = [".html", ".htm", ".css", ".js", ".py", ".json", ".md", ".txt"];
const HTML_VOID_TAGS = new Set([
  "area", "base", "br", "col", "embed", "hr", "img",
  "input", "link", "meta", "param", "source", "track", "wbr",
]);

function defaultPolicy() {
  return {
    masterShield: true,
    safeSearch: true,
    domainFilter: true,
    keywordFilter: true,
    allowlistOnly: false,
    blockedDomains: ["bad-example.com", "unsafe-site.org", "malware-test.net"],
    blockedKeywords: ["badword", "profanity", "curse", "swearword", "naughtyword", "vulgar"],
    safeBookmarks: [
      {
        title: "Wikipedia",
        desc: "Free online encyclopedia for research and learning",
        url: "https://en.wikipedia.org/wiki/Main_Page",
        badge: "W",
        accent: "#38bdf8",
      },
      {
        title: "MDN Web Docs",
        desc: "Official documentation for HTML, CSS, and JavaScript",
        url: "https://developer.mozilla.org/en-US/",
        badge: "MDN",
        accent: "#818cf8",
      },
      {
        title: "W3Schools",
        desc: "Interactive web development tutorials and Tryit editors",
        url: "https://www.w3schools.com/",
        badge: "</>",
        accent: "#34d399",
      },
      {
        title: "Python.org",
        desc: "Official Python programming language guides and docs",
        url: "https://www.python.org/",
        badge: "Py",
        accent: "#fbbf24",
      },
      {
        title: "Scratch",
        desc: "Create stories, games, and animations with block coding",
        url: "https://scratch.mit.edu/",
        badge: "S",
        accent: "#fb923c",
      },
      {
        title: "Khan Academy",
        desc: "Free courses in math, science, and computer programming",
        url: "https://www.khanacademy.org/",
        badge: "KA",
        accent: "#2dd4bf",
      },
    ],
  };
}

const TEMPLATES = {
  html: {
    filename: "index.html",
    summary: "Starter responsive HTML5 webpage",
    content:
      "<!DOCTYPE html>\n" +
      '<html lang="en">\n' +
      "<head>\n" +
      '  <meta charset="UTF-8">\n' +
      "  <title>My First Webpage</title>\n" +
      '  <link rel="stylesheet" href="styles.css">\n' +
      "</head>\n" +
      "<body>\n" +
      "  <h1>Hello, Web!</h1>\n" +
      '  <button id="countBtn">Clicked 0 times</button>\n' +
      '  <script src="script.js"></script>\n' +
      "</body>\n" +
      "</html>\n",
  },
  css: {
    filename: "styles.css",
    summary: "Starter Flexbox dark stylesheet",
    content:
      "body {\n" +
      "  margin: 0;\n" +
      "  min-height: 100vh;\n" +
      "  display: flex;\n" +
      "  flex-direction: column;\n" +
      "  align-items: center;\n" +
      "  justify-content: center;\n" +
      "  background: #0f172a;\n" +
      "  color: #f8fafc;\n" +
      "  font-family: system-ui, sans-serif;\n" +
      "}\n",
  },
  js: {
    filename: "script.js",
    summary: "Starter JavaScript button counter",
    content:
      "let count = 0;\n" +
      'const btn = document.getElementById("countBtn");\n' +
      "if (btn) {\n" +
      '  btn.addEventListener("click", () => {\n' +
      "    count += 1;\n" +
      "    btn.textContent = 'Clicked ' + count + (count === 1 ? ' time' : ' times');\n" +
      "  });\n" +
      "}\n",
  },
  python: {
    filename: "main.py",
    summary: "Starter Python script with a function and loop",
    content:
      "def greet(name):\n" +
      '    return f"Hello, {name}!"\n\n' +
      'topics = ["variables", "loops", "functions", "lists"]\n' +
      'print(greet("Coder"))\n' +
      "for i, topic in enumerate(topics, start=1):\n" +
      '    print(f"{i}. {topic}")\n',
  },
  game: {
    filename: "guess_number.py",
    summary: "Python 1-to-20 number guessing game",
    content:
      "import random\n\n" +
      "secret = random.randint(1, 20)\n" +
      "attempts = 0\n" +
      "while True:\n" +
      '    raw = input("Guess (1-20): ").strip()\n' +
      "    if not raw.isdigit():\n" +
      "        continue\n" +
      "    guess = int(raw)\n" +
      "    attempts += 1\n" +
      "    if guess < secret:\n" +
      '        print("Too low!")\n' +
      "    elif guess > secret:\n" +
      '        print("Too high!")\n' +
      "    else:\n" +
      '        print(f"Got it in {attempts} tries!")\n' +
      "        break\n",
  },
  card: {
    filename: "profile_card.html",
    summary: "Self-contained HTML + CSS profile card",
    content:
      "<!DOCTYPE html>\n" +
      '<html lang="en">\n' +
      "<head>\n" +
      '  <meta charset="UTF-8">\n' +
      "  <title>Coder Card</title>\n" +
      "  <style>\n" +
      "    body { margin: 0; min-height: 100vh; display: grid; place-items: center; background: #020617; color: #f8fafc; font-family: system-ui, sans-serif; }\n" +
      "    .card { width: 280px; padding: 20px; border-radius: 16px; background: #0f172a; border: 1px solid #334155; text-align: center; }\n" +
      "  </style>\n" +
      "</head>\n" +
      "<body>\n" +
      '  <article class="card">\n' +
      "    <h2>Nibble Coder</h2>\n" +
      "    <p>Building web pages and Python apps.</p>\n" +
      "  </article>\n" +
      "</body>\n" +
      "</html>\n",
  },
};

const LESSONS = [
  {
    title: "HTML Page Structure",
    lang: "html",
    tags: ["html", "doctype", "head", "body", "structure", "tag", "webpage"],
    text: "Start every HTML5 page with <!DOCTYPE html>, a <head> for metadata and <title>, and a <body> for visible content.",
    code: TEMPLATES.html.content.trim(),
  },
  {
    title: "HTML Links & Images",
    lang: "html",
    tags: ["html", "link", "href", "image", "img", "src", "alt", "anchor"],
    text: "Use <a href> for links and <img src alt> for images. Always include a descriptive alt attribute for accessibility.",
    code: '<a href="about.html">About</a>\n<img src="robot.png" alt="Friendly green robot" width="200">',
  },
  {
    title: "HTML Buttons & Forms",
    lang: "html",
    tags: ["html", "button", "form", "input", "label", "submit"],
    text: "Match each <label for> to its <input id> so forms are easy to use and accessible.",
    code: '<form>\n  <label for="name">Name:</label>\n  <input id="name" type="text" required>\n  <button type="submit">Send</button>\n</form>',
  },
  {
    title: "CSS Box Model",
    lang: "css",
    tags: ["css", "box", "model", "margin", "padding", "border", "width"],
    text: "Inside out: Content -> Padding -> Border -> Margin. Add box-sizing: border-box so width includes padding and border.",
    code: ".box {\n  box-sizing: border-box;\n  width: 240px;\n  padding: 16px;\n  border: 2px solid #10b981;\n  margin: 20px auto;\n}",
  },
  {
    title: "CSS Flexbox & Centering",
    lang: "css",
    tags: ["css", "flex", "flexbox", "center", "align", "justify", "navbar", "gap"],
    text: "Put display: flex on the parent container, justify-content along the main axis, align-items across it, and gap for spacing.",
    code: ".centered {\n  display: flex;\n  justify-content: center;\n  align-items: center;\n  gap: 16px;\n}",
  },
  {
    title: "CSS Responsive Grid",
    lang: "css",
    tags: ["css", "grid", "columns", "rows", "responsive", "cards", "layout"],
    text: "repeat(auto-fit, minmax(220px, 1fr)) creates a responsive card grid without media queries.",
    code: ".grid {\n  display: grid;\n  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));\n  gap: 16px;\n}",
  },
  {
    title: "JavaScript Variables (let & const)",
    lang: "js",
    tags: ["js", "javascript", "variable", "variables", "let", "const", "var"],
    text: "Use const by default and let when a variable changes (like a score). Avoid var because it ignores block scope.",
    code: 'const player = "Sam";\nlet score = 0;\nscore += 10;\nconsole.log(player, score);',
  },
  {
    title: "JavaScript Click Events & DOM",
    lang: "js",
    tags: ["js", "javascript", "dom", "click", "event", "addeventlistener", "button", "queryselector"],
    text: "Grab elements with querySelector() or getElementById(), attach addEventListener(), and update textContent safely.",
    code: TEMPLATES.js.content.trim(),
  },
  {
    title: "JavaScript Loops & Arrays",
    lang: "js",
    tags: ["js", "javascript", "loop", "loops", "for", "while", "array", "arrays"],
    text: "Use for (const item of items) to iterate cleanly over an array.",
    code: 'const colors = ["emerald", "sky", "amber"];\nfor (const color of colors) {\n  console.log(color);\n}',
  },
  {
    title: "Python Variables, print() & input()",
    lang: "python",
    tags: ["python", "py", "variable", "print", "input", "string", "int", "fstring"],
    text: "input() always returns text (str). Convert numeric input with int() or float(), and use f-strings for clean output.",
    code: 'name = input("Name: ")\nage = int(input("Age: "))\nprint(f"Hi {name}, next year you will be {age + 1}!")',
  },
  {
    title: "Python Loops (for & while)",
    lang: "python",
    tags: ["python", "py", "loop", "loops", "for", "while", "range", "enumerate"],
    text: "Use for with range() or lists for fixed iterations, and while to repeat until a condition becomes False.",
    code: 'for i in range(1, 6):\n    print(f"Count: {i}")',
  },
  {
    title: "Python Functions (def)",
    lang: "python",
    tags: ["python", "py", "function", "functions", "def", "return", "parameter"],
    text: "Group reusable steps with def name(params): and return a value to the caller.",
    code: "def area(width, height):\n    return width * height\n\nprint(area(6, 4))",
  },
  {
    title: "Python Conditionals & Lists",
    lang: "python",
    tags: ["python", "py", "if", "elif", "else", "list", "dict", "dictionary", "compare"],
    text: "Use double-equals (==) to compare values, end if/elif/else lines with a colon (:), and indent 4 spaces.",
    code: 'score = 85\nif score >= 90:\n    print("A")\nelif score >= 80:\n    print("B")\nelse:\n    print("Keep going!")',
  },
  {
    title: "Debugging & Common Errors",
    lang: "general",
    tags: ["error", "errors", "bug", "debug", "syntaxerror", "nameerror", "typeerror", "indentationerror"],
    text: "Read error messages from the bottom line up: SyntaxError (typo or missing colon), IndentationError (uneven spaces), NameError (misspelled variable), TypeError (mixing text and numbers).",
    code: 'score = 10\nprint(f"Score: {score}")',
  },
  {
    title: "Atomic Git Commits",
    lang: "general",
    tags: ["git", "commit", "atomic", "status", "diff", "branch"],
    text: "Keep each git commit focused on one small, working change with a clear message so history stays easy to read.",
    code: 'git status\ngit add index.html\ngit commit -m "feat: add header"',
  },
];

// ------------------------------------------------------------------
// Safe Storage Helpers
// ------------------------------------------------------------------
function loadJson(key, fallback) {
  try {
    const raw = window.localStorage.getItem(key);
    if (!raw) {
      return fallback();
    }
    const parsed = JSON.parse(raw);
    return parsed && typeof parsed === "object" ? parsed : fallback();
  } catch (_err) {
    return fallback();
  }
}

function saveJson(key, value) {
  try {
    window.localStorage.setItem(key, JSON.stringify(value));
  } catch (_err) {
    // Storage quota or private mode blocked; keep running in memory
  }
}

function bytesToHex(bytes) {
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

async function hashPasscode(passcode, saltHex) {
  if (!window.crypto || !window.crypto.subtle) {
    throw new Error("Secure Web Crypto API requires HTTPS (e.g., GitHub Pages or localhost).");
  }
  const salt = saltHex || bytesToHex(window.crypto.getRandomValues(new Uint8Array(16)));
  const data = new TextEncoder().encode(salt + ":" + passcode);
  const digest = await window.crypto.subtle.digest("SHA-256", data);
  return { salt, hash: bytesToHex(new Uint8Array(digest)) };
}

function constantTimeEqual(a, b) {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) {
    return false;
  }
  let diff = 0;
  for (let i = 0; i < a.length; i += 1) {
    diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  }
  return diff === 0;
}

// ------------------------------------------------------------------
// Safety Shield Logic (mirrors nibble_search/safety.py)
// ------------------------------------------------------------------
function extractScheme(text) {
  const slash = text.match(/^([a-zA-Z][a-zA-Z0-9+.-]*):\/\//);
  if (slash) {
    return slash[1].toLowerCase();
  }
  const nonSlash = text.match(/^(javascript|vbscript|data|blob|about|mailto|tel):/i);
  return nonSlash ? nonSlash[1].toLowerCase() : null;
}

function looksLikeUrl(raw) {
  const s = raw.trim();
  if (!s || /\s/.test(s)) {
    return false;
  }
  if (extractScheme(s) !== null) {
    return true;
  }
  if (!s.includes(".")) {
    return false;
  }
  return /^[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?)+(?::\d{1,5})?(?:[/?#].*)?$/.test(s);
}

function normalizeUrl(raw) {
  const s = raw.trim();
  return extractScheme(s) !== null ? s : "https://" + s;
}

function stripWww(host) {
  const clean = host.trim().toLowerCase().replace(/\.+$/, "");
  return clean.startsWith("www.") ? clean.slice(4) : clean;
}

function cleanDomainRule(raw) {
  let s = raw.trim().toLowerCase();
  if (!s) {
    return "";
  }
  if (s.includes("://")) {
    try {
      return stripWww(new URL(s).hostname);
    } catch (_err) {
      return "";
    }
  }
  s = s.split(/[/?#]/)[0].split("@").pop().split(":")[0];
  return stripWww(s);
}

function extractHostname(url) {
  try {
    return new URL(url).hostname.toLowerCase().replace(/\.+$/, "");
  } catch (_err) {
    return "";
  }
}

function isDomainMatch(host, rule) {
  const h = stripWww(host);
  const r = cleanDomainRule(rule);
  return Boolean(h && r && (h === r || h.endsWith("." + r)));
}

function escapeRegExp(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function decodeForScan(text) {
  let out = text;
  for (let i = 0; i < 2; i += 1) {
    try {
      const next = decodeURIComponent(out.replace(/\+/g, " "));
      if (next === out) {
        break;
      }
      out = next;
    } catch (_err) {
      break;
    }
  }
  return out;
}

function evaluateSafety(rawInput, pol, options) {
  const opts = options || {};
  const cleaned = rawInput.trim();
  if (!cleaned) {
    return { blocked: false, reason: "", rule: "" };
  }

  const scheme = extractScheme(cleaned);
  if (scheme !== null && !opts.keywordOnly) {
    if (scheme !== "http" && scheme !== "https") {
      return {
        blocked: true,
        reason: "Only standard web addresses (http:// and https://) can be opened.",
        rule: 'Scheme: "' + scheme + ':"',
      };
    }
  }

  if (!pol.masterShield) {
    return { blocked: false, reason: "", rule: "" };
  }

  const isUrl = looksLikeUrl(cleaned);
  const host = isUrl ? extractHostname(normalizeUrl(cleaned)) : "";

  if (!opts.keywordOnly && pol.allowlistOnly) {
    if (!isUrl || !host) {
      return {
        blocked: true,
        reason: "Strict Allowlist-Only Mode is active. General searches are disabled.",
        rule: "Policy: Allowlist-Only Mode",
      };
    }
    const allowed = pol.safeBookmarks.some((bm) => isDomainMatch(host, extractHostname(normalizeUrl(bm.url))));
    if (!allowed) {
      return {
        blocked: true,
        reason: "This site is not on your Approved Safe Sites allowlist.",
        rule: 'Unapproved Domain: "' + host + '"',
      };
    }
  }

  const decoded = decodeForScan(cleaned);
  const candidates = decoded === cleaned ? [cleaned] : [cleaned, decoded];

  if (pol.keywordFilter) {
    for (const kw of pol.blockedKeywords) {
      const trimmed = kw.trim();
      if (!trimmed) {
        continue;
      }
      const esc = escapeRegExp(trimmed);
      const re = new RegExp("\\b" + esc + "\\b", "i");
      if (candidates.some((c) => re.test(c))) {
        return {
          blocked: true,
          reason: "Your query or URL contained a restricted keyword.",
          rule: 'Keyword: "' + trimmed + '"',
        };
      }
    }
  }

  if (!opts.keywordOnly && pol.domainFilter) {
    for (const dom of pol.blockedDomains) {
      const rule = cleanDomainRule(dom);
      if (!rule) {
        continue;
      }
      const tokRe = new RegExp("(?:^|[^a-z0-9-])(?:[a-z0-9-]+\\.)*" + escapeRegExp(rule) + "(?:$|[^a-z0-9-])", "i");
      if ((host && isDomainMatch(host, rule)) || candidates.some((c) => tokRe.test(c))) {
        return {
          blocked: true,
          reason: "This website domain is on your blocked sites list.",
          rule: 'Domain: "' + rule + '"',
        };
      }
    }
  }

  return { blocked: false, reason: "", rule: "" };
}

function enforceSafeSearch(urlStr, pol) {
  if (!pol.masterShield || !pol.safeSearch) {
    return { url: urlStr, enforced: false };
  }
  try {
    const parsed = new URL(urlStr);
    const host = parsed.hostname.toLowerCase();
    const path = parsed.pathname.toLowerCase();
    if (/^(?:www\.)?google\.[a-z]{2,3}(?:\.[a-z]{2})?$/.test(host) && (path === "/search" || parsed.searchParams.has("q"))) {
      parsed.searchParams.set("safe", "active");
      return { url: parsed.toString(), enforced: true };
    }
    if (stripWww(host) === "duckduckgo.com" && parsed.searchParams.has("q")) {
      parsed.searchParams.set("kp", "1");
      return { url: parsed.toString(), enforced: true };
    }
    if (stripWww(host) === "bing.com" && (path === "/search" || path === "/images/search" || path === "/videos/search")) {
      parsed.searchParams.set("adlt", "strict");
      return { url: parsed.toString(), enforced: true };
    }
  } catch (_err) {
    return { url: urlStr, enforced: false };
  }
  return { url: urlStr, enforced: false };
}

function buildTarget(raw, pol) {
  const cleaned = raw.trim();
  if (looksLikeUrl(cleaned)) {
    return enforceSafeSearch(normalizeUrl(cleaned), pol);
  }
  const safeParam = pol.masterShield && pol.safeSearch ? "&safe=active" : "";
  return {
    url: "https://www.google.com/search?q=" + encodeURIComponent(cleaned) + safeParam,
    enforced: Boolean(safeParam),
  };
}

// ------------------------------------------------------------------
// Offline Static Code Checkers (zero execution / zero eval)
// ------------------------------------------------------------------
function extOf(name) {
  const idx = name.lastIndexOf(".");
  return idx >= 0 ? name.slice(idx).toLowerCase() : "";
}

function checkBraces(code, allowLineComments, allowBackticks) {
  const diags = [];
  const stack = [];
  const pairs = { "(": ")", "[": "]", "{": "}" };
  const closeToOpen = { ")": "(", "]": "[", "}": "{" };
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
        diags.push("[ERROR] Line " + quoteLine + ": Unclosed string starting with " + quote + ".");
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
    } else if (closeToOpen[ch]) {
      const top = stack[stack.length - 1];
      if (!top) {
        diags.push("[ERROR] Line " + line + ": Unexpected closing '" + ch + "'.");
      } else if (top.ch !== closeToOpen[ch]) {
        diags.push("[ERROR] Line " + line + ": Mismatched '" + ch + "' for '" + top.ch + "' opened on line " + top.line + ".");
        stack.pop();
      } else {
        stack.pop();
      }
    }
  }
  if (inBlock) {
    diags.push("[ERROR] Line " + blockLine + ": Unclosed /* ... */ comment.");
  }
  if (quote !== null) {
    diags.push("[ERROR] Line " + quoteLine + ": Unclosed string starting with " + quote + ".");
  }
  while (stack.length > 0) {
    const open = stack.pop();
    diags.push("[ERROR] Line " + open.line + ": Unclosed '" + open.ch + "' (missing '" + pairs[open.ch] + "').");
  }
  return diags;
}

function checkHtml(code) {
  const diags = [];
  const stack = [];
  const tagRe = /<!--[\s\S]*?-->|<\/?([a-zA-Z][a-zA-Z0-9-]*)([^>]*)>/g;
  let hasHtml = false;
  let hasTitle = false;
  let match = tagRe.exec(code);

  while (match !== null) {
    const raw = match[0];
    if (!raw.startsWith("<!--")) {
      const tag = match[1].toLowerCase();
      const attrs = match[2] || "";
      const line = code.slice(0, match.index).split("\n").length;
      const isClosing = raw.startsWith("</");
      const isSelfClosing = raw.endsWith("/>");
      if (!isClosing) {
        if (tag === "html") {
          hasHtml = true;
        }
        if (tag === "title") {
          hasTitle = true;
        }
        if (tag === "img" && !/\balt\s*=/i.test(attrs)) {
          diags.push('[TIP] Line ' + line + ': <img> is missing an "alt" attribute.');
        }
        if (!HTML_VOID_TAGS.has(tag) && !isSelfClosing) {
          stack.push({ tag, line });
        }
      } else if (!HTML_VOID_TAGS.has(tag)) {
        const top = stack[stack.length - 1];
        if (!top) {
          diags.push("[ERROR] Line " + line + ": Unexpected closing </" + tag + ">.");
        } else if (top.tag === tag) {
          stack.pop();
        } else {
          const foundIdx = stack.map((s) => s.tag).lastIndexOf(tag);
          if (foundIdx >= 0) {
            for (let k = stack.length - 1; k > foundIdx; k -= 1) {
              diags.push("[ERROR] Line " + stack[k].line + ": <" + stack[k].tag + "> was not closed before </" + tag + ">.");
            }
            stack.length = foundIdx;
          } else {
            diags.push("[ERROR] Line " + line + ": Closing </" + tag + "> does not match <" + top.tag + "> (line " + top.line + ").");
          }
        }
      }
    }
    match = tagRe.exec(code);
  }
  while (stack.length > 0) {
    const open = stack.pop();
    diags.push("[ERROR] Line " + open.line + ": Unclosed <" + open.tag + ">.");
  }
  if (hasHtml && !/<!doctype\s+html>/i.test(code)) {
    diags.push("[WARN] Line 1: Missing <!DOCTYPE html> declaration.");
  }
  if (hasHtml && !hasTitle) {
    diags.push("[TIP] Line 1: Consider adding a <title> inside <head>.");
  }
  return diags;
}

function checkPythonHeuristics(code) {
  const diags = checkBraces(code, false, false);
  const lines = code.split("\n");
  let sawTabs = false;
  let sawSpaces = false;

  lines.forEach((rawLine, idx) => {
    const lineno = idx + 1;
    if (/^\t+/.test(rawLine)) {
      sawTabs = true;
    } else if (/^ +/.test(rawLine)) {
      sawSpaces = true;
    }
    const noComment = rawLine.replace(/"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'/g, '""').split("#")[0].trim();
    if (!noComment) {
      return;
    }
    if (/^(if|elif|else|for|while|def|class|try|except|finally|with)\b/.test(noComment) && !noComment.endsWith(":") && !noComment.endsWith("\\") && !/[(\[{,]$/.test(noComment)) {
      diags.push("[WARN] Line " + lineno + ": Missing ':' at end of block header.");
    }
    if (/^(if|elif|while)\b.*[^=!<>]=[^=]/.test(noComment)) {
      diags.push("[WARN] Line " + lineno + ": Use '==' for comparisons instead of '='.");
    }
    if (/^print\s+["']/.test(rawLine.trim())) {
      diags.push('[ERROR] Line ' + lineno + ': In Python 3, use parentheses like print("hello").');
    }
  });
  if (sawTabs && sawSpaces) {
    diags.push("[WARN] Mixed tabs and spaces for indentation. Use 4 spaces everywhere.");
  }
  return diags;
}

function runStaticCheck(code, filename) {
  if (!code.trim()) {
    return ["[INFO] File is currently empty."];
  }
  const ext = extOf(filename);
  if (ext === ".html" || ext === ".htm") {
    return checkHtml(code);
  }
  if (ext === ".css") {
    return checkBraces(code, false, false);
  }
  if (ext === ".js") {
    const diags = checkBraces(code, true, true);
    code.split("\n").forEach((ln, i) => {
      const stripped = ln.trim();
      if (stripped.startsWith("//")) {
        return;
      }
      const unquoted = stripped.replace(/"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'/g, '""').split("//")[0];
      if (/\bvar\s+[A-Za-z_$]/.test(unquoted)) {
        diags.push("[TIP] Line " + (i + 1) + ": Consider using 'const' or 'let' instead of 'var'.");
      }
      if (/(?<![=!])==(?!=)/.test(unquoted)) {
        diags.push("[TIP] Line " + (i + 1) + ": Consider strict equality '===' instead of '=='.");
      }
    });
    return diags;
  }
  if (ext === ".json") {
    try {
      JSON.parse(code);
      return [];
    } catch (err) {
      return ["[ERROR] Invalid JSON: " + err.message];
    }
  }
  if (ext === ".py") {
    return checkPythonHeuristics(code);
  }
  return [];
}

function explainFile(code, filename) {
  const lines = code.split("\n");
  const nonEmpty = lines.filter((l) => l.trim().length > 0).length;
  const ext = extOf(filename);
  const out = ["Summary of " + filename + " (" + lines.length + " lines, " + nonEmpty + " non-empty):"];

  if (ext === ".py") {
    const defs = Array.from(code.matchAll(/^\s*def\s+([A-Za-z_]\w*\([^)]*\))/gm), (m) => m[1]);
    const loops = (code.match(/^\s*(for|while)\b/gm) || []).length;
    const ifs = (code.match(/^\s*if\b/gm) || []).length;
    if (defs.length) {
      out.push("- Functions: " + defs.join(", "));
    }
    out.push("- Control flow: " + ifs + " if check(s), " + loops + " loop(s)");
  } else if (ext === ".html" || ext === ".htm") {
    const titleMatch = code.match(/<title>([\s\S]*?)<\/title>/i);
    const links = (code.match(/<a\b/gi) || []).length;
    const imgs = (code.match(/<img\b/gi) || []).length;
    if (titleMatch) {
      out.push("- Title: " + titleMatch[1].trim());
    }
    out.push("- Elements: " + links + " link(s), " + imgs + " image(s)");
  } else if (ext === ".js") {
    const fns = Array.from(code.matchAll(/\bfunction\s+([A-Za-z_$][\w$]*)/g), (m) => m[1]);
    const listeners = (code.match(/\.addEventListener\s*\(/g) || []).length;
    if (fns.length) {
      out.push("- Functions: " + fns.join(", "));
    }
    out.push("- Event listeners: " + listeners);
  } else if (ext === ".css") {
    const blocks = (code.match(/\{[^{}]*\}/g) || []).length;
    out.push("- Style blocks: ~" + blocks);
  } else if (ext === ".json") {
    try {
      const parsed = JSON.parse(code);
      if (Array.isArray(parsed)) {
        out.push("- JSON array with " + parsed.length + " item(s)");
      } else if (parsed && typeof parsed === "object") {
        out.push("- JSON object with keys: " + Object.keys(parsed).slice(0, 8).join(", "));
      }
    } catch (err) {
      out.push("- Invalid JSON: " + err.message);
    }
  } else {
    out.push("- Plain text / markdown file.");
  }
  return out.join("\n");
}

function formatFile(code, filename) {
  if (extOf(filename) === ".json") {
    try {
      const pretty = JSON.stringify(JSON.parse(code), null, 2) + "\n";
      if (pretty === code) {
        return { msg: filename + " is already formatted!", edit: null };
      }
      return {
        msg: "Prepared JSON pretty-print for " + filename + ". Click Review & Save to inspect changes.",
        edit: { filename, content: pretty, summary: "Pretty-print JSON in " + filename },
      };
    } catch (err) {
      return { msg: "Cannot format invalid JSON: " + err.message, edit: null };
    }
  }
  const normalized = code.replace(/\r\n/g, "\n").replace(/\r/g, "\n");
  const lines = normalized.split("\n").map((l) => l.replace(/[ \t]+$/, ""));
  while (lines.length > 1 && lines[lines.length - 1] === "") {
    lines.pop();
  }
  const formatted = lines.some((l) => l.length > 0) ? lines.join("\n") + "\n" : "";
  if (formatted === code) {
    return { msg: filename + " is already cleanly formatted!", edit: null };
  }
  return {
    msg: "Prepared whitespace cleanup for " + filename + ". Click Review & Save to inspect changes.",
    edit: { filename, content: formatted, summary: "Trim trailing spaces in " + filename },
  };
}

function buildLineDiff(oldText, newText) {
  const oldLines = oldText ? oldText.split("\n") : [];
  const newLines = newText ? newText.split("\n") : [];
  const max = Math.max(oldLines.length, newLines.length);
  const rows = [];
  for (let i = 0; i < max; i += 1) {
    const a = i < oldLines.length ? oldLines[i] : null;
    const b = i < newLines.length ? newLines[i] : null;
    if (a === b) {
      rows.push({ kind: "ctx", text: "  " + a });
    } else {
      if (a !== null) {
        rows.push({ kind: "del", text: "- " + a });
      }
      if (b !== null) {
        rows.push({ kind: "add", text: "+ " + b });
      }
    }
  }
  return rows;
}

// ------------------------------------------------------------------
// Application State & Controller
// ------------------------------------------------------------------
let policy = loadJson(STORAGE_POLICY_KEY, defaultPolicy);
let adminRecord = loadJson(STORAGE_ADMIN_KEY, () => null);
let adminSignedIn = false;
let scratchFiles = loadJson(STORAGE_FILES_KEY, () => ({
  "index.html": TEMPLATES.html.content,
  "main.py": TEMPLATES.python.content,
}));
let activeFile = Object.keys(scratchFiles)[0] || "index.html";
let lastSnippet = "";
let pendingProposal = null;
let diffCallback = null;

function el(id) {
  return document.getElementById(id);
}

function clearNode(node) {
  while (node.firstChild) {
    node.removeChild(node.firstChild);
  }
}

function savePolicy() {
  saveJson(STORAGE_POLICY_KEY, policy);
  refreshChrome();
  renderBookmarks();
}

function refreshChrome() {
  const ruleCount = policy.blockedDomains.length + policy.blockedKeywords.length;
  el("btnSettings").textContent = (adminSignedIn ? "" : "🔒 ") + "Filter Settings (" + ruleCount + ")";
  el("btnBlockedRules").textContent = (adminSignedIn ? "" : "🔒 ") + "Review Filter Rules";

  if (adminSignedIn && adminRecord) {
    el("btnAccount").textContent = "★ " + adminRecord.username + " (Admin)";
  } else if (adminRecord) {
    el("btnAccount").textContent = "Sign In";
  } else {
    el("btnAccount").textContent = "Set Up Admin";
  }

  const badge = el("shieldBadge");
  badge.className = "shield-badge";
  if (!policy.masterShield) {
    badge.classList.add("paused");
    badge.textContent = "● Safety Shield Paused";
  } else if (policy.allowlistOnly) {
    badge.classList.add("allowlist");
    badge.textContent = "● Strict Allowlist Mode";
  } else {
    badge.textContent = "● Safety Shield Active";
  }
}

function showView(name) {
  el("viewHome").classList.toggle("hidden", name !== "home");
  el("viewLaunch").classList.toggle("hidden", name !== "launch");
  el("viewBlocked").classList.toggle("hidden", name !== "blocked");

  const icon = el("addrIcon");
  icon.className = "addr-icon" + (name === "blocked" ? " blocked" : "");
  icon.textContent = name === "blocked" ? "⊘" : name === "launch" ? "🔒" : "🛡";
}

function goHome() {
  el("addressInput").value = "";
  el("homeSearchInput").value = "";
  el("btnClearAddr").classList.add("hidden");
  showView("home");
}

function handleNavigate(rawInput, autoOpen) {
  const trimmed = rawInput.trim();
  if (!trimmed) {
    goHome();
    return;
  }

  el("addressInput").value = trimmed;
  el("btnClearAddr").classList.remove("hidden");

  const check = evaluateSafety(trimmed, policy);
  if (check.blocked) {
    el("blockedReason").textContent = check.reason;
    el("blockedInput").textContent = trimmed;
    el("blockedRule").textContent = check.rule;
    showView("blocked");
    return;
  }

  const target = buildTarget(trimmed, policy);
  el("addressInput").value = target.url;
  el("launchTitle").textContent = extractHostname(target.url) || "Approved Site";
  el("launchUrlText").textContent = target.url;
  el("launchSafeText").textContent = target.enforced ? "Strict SafeSearch Applied" : "Not a search query / standard HTTPS";
  el("launchAnchor").href = target.url;
  showView("launch");

  if (autoOpen) {
    window.open(target.url, "_blank", "noopener,noreferrer");
  }
}

function renderBookmarks() {
  const grid = el("bookmarksGrid");
  clearNode(grid);
  policy.safeBookmarks.forEach((bm) => {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "bm-card";

    const badge = document.createElement("div");
    badge.className = "bm-badge";
    badge.textContent = (bm.badge || "WEB").slice(0, 3);
    if (/^#[0-9a-fA-F]{6}$/.test(bm.accent || "")) {
      badge.style.color = bm.accent;
      badge.style.borderColor = bm.accent;
    }

    const col = document.createElement("div");
    const title = document.createElement("div");
    title.className = "bm-title";
    title.textContent = bm.title + " ↗";
    const desc = document.createElement("div");
    desc.className = "bm-desc";
    desc.textContent = bm.desc;

    col.appendChild(title);
    col.appendChild(desc);
    card.appendChild(badge);
    card.appendChild(col);
    card.addEventListener("click", () => handleNavigate(bm.url, true));
    grid.appendChild(card);
  });
}

// ------------------------------------------------------------------
// Offline Coding Helper & Scratchpad
// ------------------------------------------------------------------
function appendChat(role, text, codeSnippet, blocked) {
  const log = el("chatLog");
  const box = document.createElement("div");
  box.className = "chat-msg " + role + (blocked ? " blocked" : "");

  const hdr = document.createElement("div");
  hdr.className = "chat-role";
  hdr.textContent = role === "user" ? "YOU" : "OFFLINE HELPER";
  box.appendChild(hdr);

  const body = document.createElement("div");
  body.textContent = text;
  box.appendChild(body);

  if (codeSnippet) {
    const pre = document.createElement("pre");
    pre.className = "chat-code";
    pre.textContent = codeSnippet;
    box.appendChild(pre);
  }

  log.appendChild(box);
  log.scrollTop = log.scrollHeight;
}

function answerPrompt(prompt) {
  const safety = evaluateSafety(prompt, policy, { keywordOnly: true });
  if (safety.blocked) {
    return {
      text: "Blocked by Safety Shield (" + safety.rule + "). Keep questions focused on coding!",
      code: "",
      edit: null,
      blocked: true,
    };
  }

  const lower = prompt.trim().toLowerCase();
  const currentCode = el("codeEditor").value;

  if (lower === "/help" || lower === "help" || lower === "?") {
    return {
      text:
        "Offline Coding Helper (100% local — no API key or internet required)\n\n" +
        "Commands:\n" +
        "- /check — Scan active scratchpad file for syntax/tag issues\n" +
        "- /explain — Summarize active file structure\n" +
        "- /format — Propose formatting cleanup (asks diff approval)\n" +
        "- /new <html|css|js|python|game|card> — Starter template\n" +
        "- /topics — List built-in lessons",
      code: "",
      edit: null,
      blocked: false,
    };
  }
  if (lower === "/topics" || lower === "topics") {
    return {
      text: "Available offline guides:\n" + LESSONS.map((l) => "- [" + l.lang.toUpperCase() + "] " + l.title).join("\n"),
      code: "",
      edit: null,
      blocked: false,
    };
  }
  if (lower.startsWith("/check") || lower === "check code" || lower === "check my code") {
    const diags = runStaticCheck(currentCode, activeFile);
    return {
      text: diags.length === 0
        ? "No syntax or structure issues found in " + activeFile + "! Nice work."
        : "Static check for " + activeFile + " (" + diags.length + " item(s)):\n" + diags.slice(0, 12).join("\n"),
      code: "",
      edit: null,
      blocked: false,
    };
  }
  if (lower.startsWith("/explain") || lower === "explain file" || lower === "explain my code") {
    return { text: explainFile(currentCode, activeFile), code: "", edit: null, blocked: false };
  }
  if (lower.startsWith("/format") || lower === "format file") {
    const res = formatFile(currentCode, activeFile);
    return { text: res.msg, code: "", edit: res.edit, blocked: false };
  }
  if (lower.startsWith("/new")) {
    const key = lower.replace("/new", "").trim().split(/\s+/)[0] || "";
    const aliases = { py: "python", javascript: "js", webpage: "html", page: "html", style: "css", guess: "game" };
    const tmpl = TEMPLATES[aliases[key] || key];
    if (!tmpl) {
      return { text: "Choose a template: /new html, /new css, /new js, /new python, /new game, or /new card.", code: "", edit: null, blocked: false };
    }
    return {
      text: "Starter " + tmpl.summary + " (" + tmpl.filename + "). Click Review & Save to inspect the diff first.",
      code: tmpl.content,
      edit: { filename: tmpl.filename, content: tmpl.content, summary: "Create/update " + tmpl.filename },
      blocked: false,
    };
  }

  const tokens = lower.match(/[a-z0-9_+#.-]+/g) || [];
  const tokenSet = new Set(tokens);
  let best = null;
  let bestScore = 0;

  LESSONS.forEach((lesson) => {
    let score = 0;
    lesson.tags.forEach((t) => {
      if (tokenSet.has(t)) {
        score += 1.5;
      }
    });
    if ((tokenSet.has("python") || tokenSet.has("py")) && lesson.lang === "python") {
      score += 2.5;
    }
    if ((tokenSet.has("js") || tokenSet.has("javascript")) && lesson.lang === "js") {
      score += 2.5;
    }
    if (tokenSet.has("html") && lesson.lang === "html") {
      score += 2.5;
    }
    if (tokenSet.has("css") && lesson.lang === "css") {
      score += 2.5;
    }
    if (score > bestScore) {
      bestScore = score;
      best = lesson;
    }
  });

  if (best && bestScore >= 1.5) {
    return { text: best.title + "\n\n" + best.text, code: best.code, edit: null, blocked: false };
  }
  return {
    text: "I'm an offline coding helper. Try asking about flexbox, Python loops, JS click events, or run /topics, /check, /explain, or /new html.",
    code: "",
    edit: null,
    blocked: false,
  };
}

function sendPrompt(raw) {
  const text = raw.trim();
  if (!text) {
    return;
  }
  appendChat("user", text, "", false);
  const res = answerPrompt(text);
  appendChat("bot", res.text, res.code, res.blocked);

  lastSnippet = res.code || "";
  pendingProposal = res.edit || null;
  el("btnCopyCode").classList.toggle("hidden", !lastSnippet);
  el("btnInsertCode").classList.toggle("hidden", !lastSnippet);
  el("btnApplyProposal").classList.toggle("hidden", !pendingProposal);
  if (pendingProposal) {
    el("btnApplyProposal").textContent = "Review & Save " + pendingProposal.filename + "…";
  }
  el("chatActionStrip").classList.toggle("hidden", !lastSnippet && !pendingProposal);
}

function refreshFileSelect() {
  const select = el("fileSelect");
  clearNode(select);
  Object.keys(scratchFiles).sort().forEach((name) => {
    const opt = document.createElement("option");
    opt.value = name;
    opt.textContent = name;
    if (name === activeFile) {
      opt.selected = true;
    }
    select.appendChild(opt);
  });
}

function loadScratchFile(name) {
  activeFile = name;
  el("codeEditor").value = scratchFiles[name] || "";
  refreshFileSelect();
  updateEditorButtons();
}

function updateEditorButtons() {
  const saved = scratchFiles[activeFile];
  const current = el("codeEditor").value;
  const dirty = saved === undefined || current !== saved;
  el("btnEdSave").disabled = !dirty;
  el("btnEdRevert").disabled = saved === undefined || !dirty;
  el("editorStatus").textContent = activeFile + (dirty ? "  • unsaved changes" : "  • saved locally");
}

function openDiffConfirm(filename, newContent, summary, onApprove) {
  const existing = Object.prototype.hasOwnProperty.call(scratchFiles, filename) ? scratchFiles[filename] : "";
  const isNew = !Object.prototype.hasOwnProperty.call(scratchFiles, filename);
  el("diffTitle").textContent = (isNew ? "Create " : "Save changes to ") + filename;
  el("diffSummary").textContent = summary;

  const box = el("diffContent");
  clearNode(box);
  buildLineDiff(existing, newContent).forEach((row) => {
    const div = document.createElement("div");
    div.className = "diff-" + row.kind;
    div.textContent = row.text;
    box.appendChild(div);
  });

  diffCallback = onApprove;
  el("diffDialog").showModal();
}

// ------------------------------------------------------------------
// Admin Account & Settings Dialogs
// ------------------------------------------------------------------
function setAccountAlert(msg, kind) {
  const box = el("accountAlert");
  if (!msg) {
    box.classList.add("hidden");
    return;
  }
  box.className = "alert" + (kind ? " " + kind : "");
  box.textContent = msg;
}

function openAccountDialog(infoMsg) {
  setAccountAlert(infoMsg || "", infoMsg ? "info" : "");
  el("formAdminSetup").classList.add("hidden");
  el("formAdminLogin").classList.add("hidden");
  el("viewProfile").classList.add("hidden");

  if (adminSignedIn && adminRecord) {
    el("accountDialogTitle").textContent = "Admin Profile";
    el("profileName").textContent = adminRecord.username;
    el("viewProfile").classList.remove("hidden");
  } else if (!adminRecord) {
    el("accountDialogTitle").textContent = "First-Time Admin Setup";
    el("formAdminSetup").classList.remove("hidden");
  } else {
    el("accountDialogTitle").textContent = "Admin Sign In";
    el("formAdminLogin").classList.remove("hidden");
  }
  el("accountDialog").showModal();
}

function renderSettingsChips() {
  el("chkMaster").checked = policy.masterShield;
  el("chkSafeSearch").checked = policy.safeSearch;
  el("chkDomain").checked = policy.domainFilter;
  el("chkKeyword").checked = policy.keywordFilter;
  el("chkAllowlist").checked = policy.allowlistOnly;

  el("lblDomCount").textContent = "Blocked Domains (" + policy.blockedDomains.length + ")";
  const domWrap = el("chipsDomains");
  clearNode(domWrap);
  policy.blockedDomains.forEach((d) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip";
    chip.textContent = d + " ✕";
    chip.addEventListener("click", () => {
      policy.blockedDomains = policy.blockedDomains.filter((x) => x !== d);
      savePolicy();
      renderSettingsChips();
    });
    domWrap.appendChild(chip);
  });

  el("lblKwCount").textContent = "Blocked Keywords (" + policy.blockedKeywords.length + ")";
  const kwWrap = el("chipsKeywords");
  clearNode(kwWrap);
  policy.blockedKeywords.forEach((k) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip";
    chip.textContent = k + " ✕";
    chip.addEventListener("click", () => {
      policy.blockedKeywords = policy.blockedKeywords.filter((x) => x !== k);
      savePolicy();
      renderSettingsChips();
    });
    kwWrap.appendChild(chip);
  });

  el("lblBmCount").textContent = "Approved Safe Bookmarks / Allowlist (" + policy.safeBookmarks.length + ")";
  const bmWrap = el("chipsBookmarks");
  clearNode(bmWrap);
  policy.safeBookmarks.forEach((bm, idx) => {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.className = "chip sky";
    chip.textContent = bm.title + " (" + (extractHostname(bm.url) || bm.url) + ") ✕";
    chip.addEventListener("click", () => {
      policy.safeBookmarks.splice(idx, 1);
      savePolicy();
      renderSettingsChips();
    });
    bmWrap.appendChild(chip);
  });
}

function openSettingsDialog() {
  if (!adminSignedIn) {
    const msg = adminRecord
      ? "Sign in with your local Admin account to edit Safety Filter Settings."
      : "Create your first local Admin account to unlock Safety Filter Settings.";
    openAccountDialog(msg);
    return;
  }
  renderSettingsChips();
  el("settingsDialog").showModal();
}

// ------------------------------------------------------------------
// Event Wiring
// ------------------------------------------------------------------
document.addEventListener("DOMContentLoaded", () => {
  el("btnHome").addEventListener("click", goHome);
  el("btnLaunchHome").addEventListener("click", goHome);
  el("btnBlockedHome").addEventListener("click", goHome);

  el("addressForm").addEventListener("submit", (e) => {
    e.preventDefault();
    handleNavigate(el("addressInput").value, true);
  });
  el("homeSearchForm").addEventListener("submit", (e) => {
    e.preventDefault();
    handleNavigate(el("homeSearchInput").value, true);
  });
  el("addressInput").addEventListener("input", () => {
    el("btnClearAddr").classList.toggle("hidden", !el("addressInput").value);
  });
  el("btnClearAddr").addEventListener("click", () => {
    el("addressInput").value = "";
    el("btnClearAddr").classList.add("hidden");
    el("addressInput").focus();
  });

  // Helper panel toggle & inner tabs
  const toggleHelper = () => {
    const panel = el("helperPanel");
    const willShow = panel.classList.contains("hidden");
    panel.classList.toggle("hidden", !willShow);
    el("btnToggleHelper").classList.toggle("btn-sky", willShow);
  };
  el("btnToggleHelper").addEventListener("click", toggleHelper);
  el("btnCloseHelper").addEventListener("click", toggleHelper);
  el("btnOpenHelperNote").addEventListener("click", () => {
    el("helperPanel").classList.remove("hidden");
    el("btnToggleHelper").classList.add("btn-sky");
  });

  const switchHelperTab = (which) => {
    const isChat = which === "chat";
    el("tabChat").classList.toggle("active", isChat);
    el("tabEditor").classList.toggle("active", !isChat);
    el("paneChat").classList.toggle("hidden", !isChat);
    el("paneEditor").classList.toggle("hidden", isChat);
  };
  el("tabChat").addEventListener("click", () => switchHelperTab("chat"));
  el("tabEditor").addEventListener("click", () => switchHelperTab("editor"));

  el("promptForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const val = el("promptInput").value;
    el("promptInput").value = "";
    sendPrompt(val);
  });
  document.querySelectorAll("[data-cmd]").forEach((btn) => {
    btn.addEventListener("click", () => sendPrompt(btn.dataset.cmd || ""));
  });
  el("btnCopyCode").addEventListener("click", () => {
    if (lastSnippet && navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(lastSnippet).catch(() => {});
    }
  });
  el("btnInsertCode").addEventListener("click", () => {
    if (!lastSnippet) {
      return;
    }
    switchHelperTab("editor");
    const ed = el("codeEditor");
    const start = ed.selectionStart || 0;
    ed.value = ed.value.slice(0, start) + lastSnippet + ed.value.slice(ed.selectionEnd || start);
    updateEditorButtons();
    ed.focus();
  });
  el("btnApplyProposal").addEventListener("click", () => {
    if (!pendingProposal) {
      return;
    }
    const prop = pendingProposal;
    openDiffConfirm(prop.filename, prop.content, prop.summary, () => {
      scratchFiles[prop.filename] = prop.content;
      saveJson(STORAGE_FILES_KEY, scratchFiles);
      loadScratchFile(prop.filename);
      appendChat("bot", "Saved " + prop.filename + " in your browser scratchpad after approval.", "", false);
      pendingProposal = null;
      el("btnApplyProposal").classList.add("hidden");
      if (!lastSnippet) {
        el("chatActionStrip").classList.add("hidden");
      }
    });
  });

  // Scratchpad editor
  el("fileSelect").addEventListener("change", () => {
    loadScratchFile(el("fileSelect").value);
  });
  el("btnNewScratchFile").addEventListener("click", () => {
    const raw = window.prompt("New filename (allowed: " + ALLOWED_EXTS.join(", ") + "):", "example.html");
    if (!raw) {
      return;
    }
    const clean = raw.trim().replace(/[^A-Za-z0-9_.-]/g, "");
    if (!clean || clean.startsWith(".") || !ALLOWED_EXTS.includes(extOf(clean))) {
      window.alert("Invalid filename. Use letters/numbers and a supported extension.");
      return;
    }
    if (!Object.prototype.hasOwnProperty.call(scratchFiles, clean)) {
      scratchFiles[clean] = "";
    }
    loadScratchFile(clean);
  });
  el("codeEditor").addEventListener("input", updateEditorButtons);
  el("btnEdCheck").addEventListener("click", () => {
    switchHelperTab("chat");
    sendPrompt("/check");
  });
  el("btnEdExplain").addEventListener("click", () => {
    switchHelperTab("chat");
    sendPrompt("/explain");
  });
  el("btnEdRevert").addEventListener("click", () => loadScratchFile(activeFile));
  el("btnEdSave").addEventListener("click", () => {
    const nextContent = el("codeEditor").value;
    openDiffConfirm(activeFile, nextContent, "Save manual edits to browser scratchpad.", () => {
      scratchFiles[activeFile] = nextContent;
      saveJson(STORAGE_FILES_KEY, scratchFiles);
      updateEditorButtons();
    });
  });

  // Diff modal
  const closeDiff = () => {
    diffCallback = null;
    el("diffDialog").close();
  };
  el("btnCloseDiff").addEventListener("click", closeDiff);
  el("btnCancelDiff").addEventListener("click", closeDiff);
  el("btnApproveDiff").addEventListener("click", () => {
    const fn = diffCallback;
    closeDiff();
    if (fn) {
      fn();
    }
  });

  // Account modal
  el("btnAccount").addEventListener("click", () => openAccountDialog(""));
  el("btnCloseAccount").addEventListener("click", () => el("accountDialog").close());
  el("btnSettings").addEventListener("click", openSettingsDialog);
  el("btnOpenSettingsNote").addEventListener("click", openSettingsDialog);
  el("btnBlockedRules").addEventListener("click", openSettingsDialog);
  el("btnProfileSettings").addEventListener("click", () => {
    el("accountDialog").close();
    openSettingsDialog();
  });

  el("formAdminSetup").addEventListener("submit", async (e) => {
    e.preventDefault();
    const user = el("setupUser").value.trim();
    const pass = el("setupPass").value;
    const conf = el("setupConfirm").value;
    if (pass !== conf) {
      setAccountAlert("Passcodes do not match.", "");
      return;
    }
    try {
      const hashed = await hashPasscode(pass, "");
      adminRecord = { username: user, salt: hashed.salt, hash: hashed.hash };
      saveJson(STORAGE_ADMIN_KEY, adminRecord);
      adminSignedIn = true;
      el("setupUser").value = "";
      el("setupPass").value = "";
      el("setupConfirm").value = "";
      refreshChrome();
      openAccountDialog("");
      setAccountAlert("Admin account created locally!", "ok");
    } catch (err) {
      setAccountAlert(err.message, "");
    }
  });

  el("formAdminLogin").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!adminRecord) {
      return;
    }
    const user = el("loginUser").value.trim().toLowerCase();
    const pass = el("loginPass").value;
    try {
      const candidate = await hashPasscode(pass, adminRecord.salt);
      if (user !== adminRecord.username.toLowerCase() || !constantTimeEqual(candidate.hash, adminRecord.hash)) {
        setAccountAlert("Invalid username or passcode.", "");
        return;
      }
      adminSignedIn = true;
      el("loginUser").value = "";
      el("loginPass").value = "";
      refreshChrome();
      openAccountDialog("");
      setAccountAlert("Signed in as " + adminRecord.username + ".", "ok");
    } catch (err) {
      setAccountAlert(err.message, "");
    }
  });

  el("btnSignOut").addEventListener("click", () => {
    adminSignedIn = false;
    refreshChrome();
    el("accountDialog").close();
  });

  // Settings modal
  const closeSettings = () => el("settingsDialog").close();
  el("btnCloseSettings").addEventListener("click", closeSettings);
  el("btnDoneSettings").addEventListener("click", closeSettings);

  const wireToggle = (id, key) => {
    el(id).addEventListener("change", (e) => {
      policy[key] = Boolean(e.target.checked);
      savePolicy();
    });
  };
  wireToggle("chkMaster", "masterShield");
  wireToggle("chkSafeSearch", "safeSearch");
  wireToggle("chkDomain", "domainFilter");
  wireToggle("chkKeyword", "keywordFilter");
  wireToggle("chkAllowlist", "allowlistOnly");

  el("formAddDomain").addEventListener("submit", (e) => {
    e.preventDefault();
    const cleaned = cleanDomainRule(el("inputDomain").value);
    if (cleaned && cleaned.includes(".") && !policy.blockedDomains.includes(cleaned)) {
      policy.blockedDomains.push(cleaned);
      savePolicy();
      renderSettingsChips();
    }
    el("inputDomain").value = "";
  });
  el("btnClearDomains").addEventListener("click", () => {
    policy.blockedDomains = [];
    savePolicy();
    renderSettingsChips();
  });

  el("formAddKeyword").addEventListener("submit", (e) => {
    e.preventDefault();
    const kw = el("inputKeyword").value.trim().toLowerCase();
    if (kw && !policy.blockedKeywords.includes(kw)) {
      policy.blockedKeywords.push(kw);
      savePolicy();
      renderSettingsChips();
    }
    el("inputKeyword").value = "";
  });
  el("btnClearKeywords").addEventListener("click", () => {
    policy.blockedKeywords = [];
    savePolicy();
    renderSettingsChips();
  });

  el("formAddBookmark").addEventListener("submit", (e) => {
    e.preventDefault();
    const title = el("inputBmTitle").value.trim();
    const rawUrl = el("inputBmUrl").value.trim();
    if (title && looksLikeUrl(rawUrl)) {
      const normalized = normalizeUrl(rawUrl);
      if (/^https?:\/\//i.test(normalized)) {
        const badge = title.toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 3) || "WEB";
        policy.safeBookmarks.push({
          title,
          desc: "Admin-approved safe learning resource",
          url: normalized,
          badge,
          accent: "#10b981",
        });
        savePolicy();
        renderSettingsChips();
        el("inputBmTitle").value = "";
        el("inputBmUrl").value = "";
      }
    }
  });

  el("btnResetDefaults").addEventListener("click", () => {
    policy = defaultPolicy();
    savePolicy();
    renderSettingsChips();
  });

  // Initialize UI
  refreshChrome();
  renderBookmarks();
  loadScratchFile(activeFile);
  appendChat("bot", answerPrompt("/help").text, "", false);
});
