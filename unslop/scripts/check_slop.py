#!/usr/bin/env python3
"""check_slop.py: final gate for the unslop skill. Pure Python standard library.

Scans .txt, .md, .html/.htm and .docx files for AI slop tells and a few plain design rules.

FAIL (exit code 1):
  - em dash, en dash used as punctuation, spaced hyphen used as a dash, double hyphen
  - banned words and phrases (the never list and common AI filler phrases)
  - emoji
  - html only: gradients, monospace / serif / non approved fonts, text-transform uppercase,
    font sizes under 14px, coloured side stripes (border-left / border-right)
WARN (reported, does not fail):
  - adverbs from stop-slop ("really", "just", "actually"...)
  - "not X, it's Y" style contrasts
  - all caps lines (eyebrow labels)
  - html only: colours outside your palette (pass yours with --palette), other borders

Usage:
  python3 check_slop.py FILE [FILE ...] [--palette "#112233,#445566"] [--allow-word WORD]
"""
import argparse
import html as htmllib
import re
import sys
import zipfile
from html.parser import HTMLParser

# ---------------------------------------------------------------- word lists
BANNED = [
    # the never list
    "leverage", "leveraging", "delve", "delving", "robust", "seamless", "seamlessly",
    "elevate", "empower", "empowering", "landscape", "journey", "game changer",
    "game-changer", "unlock", "unlocks", "supercharge", "revolutionary", "revolutionise",
    "revolutionize", "insane", "let's dive in", "dive in", "here's the thing", "discover",
    # common AI phrases
    "it's worth noting", "it is worth noting", "at the end of the day", "in today's",
    "when it comes to", "in a world where", "the reality is", "at its core",
    "let that sink in", "full stop.", "make no mistake", "here's why", "here's what",
    "the truth is", "the uncomfortable truth", "it turns out", "let me be clear",
    "deep dive", "double down", "lean into", "circle back", "moving forward",
    "navigate the", "navigating the", "unpack", "plot twist", "spoiler:",
    "let me walk you through", "think about it:", "and that's okay",
    "a feature, not a bug", "not just", "but also",
    # common AI filler
    "tapestry", "testament to", "ever-evolving", "ever evolving", "cutting-edge",
    "cutting edge", "harness the power", "in the realm of", "embark", "foster",
    "streamline", "holistic", "synergy", "paradigm", "boasts", "nestled",
]
ADVERBS_WARN = [
    "really", "just", "literally", "genuinely", "honestly", "simply", "actually",
    "deeply", "truly", "fundamentally", "inherently", "inevitably", "interestingly",
    "importantly", "crucially", "basically", "totally", "absolutely", "definitely",
]

# Default palette: white and black. Add your own brand colours with --palette.
PALETTE = {"#ffffff", "#fff", "#000", "#000000"}
FONT_OK = {
    "-apple-system", "blinkmacsystemfont", "system-ui", "sf pro", "sf pro text",
    "sf pro display", "inter", "inter var", "sans-serif", "helvetica neue",
    "helvetica", "arial", "inherit", "initial", "unset",
}

# ballot boxes and tick marks (U+2610 to U+2612, U+2713, U+2714, U+2717) are allowed: checklists need them
EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\U0001F000-\U0001F2FF\U00002600-\U0000260F\U00002613-\U00002712"
    "\U00002715\U00002716\U00002718-\U000027BF]"
)
URL_RE = re.compile(r"https?://\S+|www\.\S+|\S+@\S+\.\S+")


# ---------------------------------------------------------------- extraction
class _HTMLText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.css, self._skip, self._in_style = [], [], 0, False
        self.inline_styles = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script",):
            self._skip += 1
        if tag == "style":
            self._in_style = True
        for k, v in attrs:
            if k == "style" and v:
                self.inline_styles.append(v)
        if tag in ("p", "div", "li", "br", "h1", "h2", "h3", "h4", "tr", "td", "th", "section", "dt", "dd"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag == "script":
            self._skip -= 1
        if tag == "style":
            self._in_style = False

    def handle_data(self, data):
        if self._in_style:
            self.css.append(data)
        elif not self._skip:
            self.parts.append(data)


def read_docx(path):
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if re.match(r"word/(document|header\d*|footer\d*)\.xml$", n)]
        out = []
        for n in names:
            xml = z.read(n).decode("utf8", "replace")
            for para in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S):
                runs = re.findall(r"<w:t(?: [^>]*)?>(.*?)</w:t>", para, flags=re.S)
                out.append(htmllib.unescape("".join(runs)))
        return "\n".join(out)


def extract(path):
    low = path.lower()
    if low.endswith(".docx"):
        return read_docx(path), None
    with open(path, encoding="utf8", errors="replace") as f:
        raw = f.read()
    if low.endswith((".html", ".htm")):
        p = _HTMLText()
        p.feed(raw)
        css = "\n".join(p.css) + "\n" + "\n".join(p.inline_styles)
        return "".join(p.parts), css
    return raw, None


# ---------------------------------------------------------------- checks
def line_no(text, idx):
    return text.count("\n", 0, idx) + 1


def snippet(text, i, j):
    s = text[max(0, i - 30): j + 30].replace("\n", " ")
    return s.strip()


def check_text(text, allow_words):
    fails, warns = [], []
    clean = URL_RE.sub(lambda m: " " * len(m.group()), text)

    for m in re.finditer("—", clean):
        fails.append(("em dash", line_no(clean, m.start()), snippet(text, m.start(), m.end())))
    for m in re.finditer("–", clean):
        before = clean[m.start() - 1: m.start()]
        after = clean[m.end(): m.end() + 1]
        after2 = clean[m.end(): m.end() + 2]
        is_range = before.isdigit() and (after.isdigit() or (len(after2) == 2 and after2[0].isalpha() and after2[1].isdigit()))
        if is_range:
            warns.append(("en dash in a range (write 'to')", line_no(clean, m.start()),
                          snippet(text, m.start(), m.end())))
        else:
            fails.append(("en dash used as punctuation", line_no(clean, m.start()),
                          snippet(text, m.start(), m.end())))
    for m in re.finditer(r"(?<=\S) - (?=\S)|(?<=\S) -$|^- (?=[a-z])", clean, flags=re.M):
        # markdown bullets ("- item" at line start, capital or not) are fine; mid sentence " - " is a dash
        if m.group().startswith("-") and m.start() == clean.rfind("\n", 0, m.start()) + 1:
            continue
        fails.append(("hyphen used as a dash", line_no(clean, m.start()), snippet(text, m.start(), m.end())))
    for m in re.finditer(r"(?<![-!<])--(?![->])", clean):
        fails.append(("double hyphen dash", line_no(clean, m.start()), snippet(text, m.start(), m.end())))
    for m in EMOJI_RE.finditer(clean):
        fails.append(("emoji", line_no(clean, m.start()), snippet(text, m.start(), m.end())))

    low = clean.lower().replace("’", "'")
    for w in BANNED:
        if w in allow_words:
            continue
        pat = r"(?<![a-z])" + re.escape(w) + r"(?![a-z])"
        for m in re.finditer(pat, low):
            fails.append((f'banned phrase "{w}"', line_no(low, m.start()), snippet(text, m.start(), m.end())))
    for w in ADVERBS_WARN:
        if w in allow_words:
            continue
        for m in re.finditer(r"(?<![a-z])" + w + r"(?![a-z])", low):
            warns.append((f'adverb "{w}"', line_no(low, m.start()), snippet(text, m.start(), m.end())))
    for m in re.finditer(r"\b(isn't|is not|not)\b[^.\n]{1,60}[,.;] (it's|it is|but)\b", low):
        warns.append(("possible 'not X, it's Y' contrast", line_no(low, m.start()), snippet(text, m.start(), m.end())))
    for i, line in enumerate(text.splitlines(), 1):
        s = URL_RE.sub("", line).strip()
        letters = [c for c in s if c.isalpha()]
        if len(s.split()) >= 2 and len(letters) >= 8 and all(c.isupper() for c in letters):
            warns.append(("all caps line (eyebrow label?)", i, s[:70]))
    return fails, warns


def hexnorm(c):
    c = c.lower()
    if len(c) == 4:
        c = "#" + "".join(ch * 2 for ch in c[1:])
    return c


def check_css(css, extra_palette):
    fails, warns = [], []
    palette = {hexnorm(c) for c in PALETTE} | {hexnorm(c) for c in extra_palette}
    css_l = css.lower()
    css_nocomment = re.sub(r"/\*.*?\*/", "", css_l, flags=re.S)

    if re.search(r"(linear|radial|conic)-gradient", css_nocomment):
        fails.append(("gradient in CSS", 0, "gradients are banned"))
    for m in re.finditer(r"font-family\s*:\s*([^;}{]+)", css_nocomment):
        fams = [f.strip().strip("'\"") for f in m.group(1).split(",")]
        for f in fams:
            if f in ("monospace",) or "mono" in f or "courier" in f:
                fails.append(("monospace font", 0, m.group(0).strip()))
            elif f in ("serif",) or (f not in FONT_OK and not f.startswith("var(")):
                fails.append((f'font not allowed: "{f}" (one family: SF Pro, else Inter)', 0, m.group(0).strip()))
    for m in re.finditer(r"text-transform\s*:\s*uppercase", css_nocomment):
        fails.append(("all caps text-transform", 0, m.group(0)))
    for m in re.finditer(r"font-size\s*:\s*([\d.]+)(px|pt)", css_nocomment):
        size = float(m.group(1)) * (4 / 3 if m.group(2) == "pt" else 1)
        if size < 14:
            fails.append(("font size under 14px", 0, m.group(0)))
    for m in re.finditer(r"border-(left|right)\s*:\s*([^;}{]+)", css_nocomment):
        if not re.search(r"\b(none|0)\b", m.group(2)):
            fails.append(("coloured side stripe (border-left/right)", 0, m.group(0).strip()))
    for m in re.finditer(r"(?<![\w-])border(-top|-bottom)?\s*:\s*([^;}{]+)", css_nocomment):
        if not re.search(r"\b(none|0)\b", m.group(2)):
            warns.append(("border used (cards should have none; ok only for checkboxes)", 0, m.group(0).strip()))
    for m in re.finditer(r"#[0-9a-f]{3,8}\b", css_nocomment):
        c = m.group(0)
        if len(c) in (4, 7) and hexnorm(c) not in palette:
            warns.append((f"colour {c} is outside your palette (fine if it is one of your brand colours: add it with --palette)", 0, c))
    for m in re.finditer(r"rgba?\(([^)]*)\)", css_nocomment):
        warns.append(("rgb colour, check it maps to the palette", 0, m.group(0)))
    return fails, warns


def main():
    ap = argparse.ArgumentParser(description="unslop final check")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--palette", default="", help="extra approved brand colours, comma separated hex")
    ap.add_argument("--allow-word", action="append", default=[], help="banned word to allow in this file (legal names etc)")
    a = ap.parse_args()
    extra = [c.strip() for c in a.palette.split(",") if c.strip()]
    allow = {w.lower() for w in a.allow_word}

    any_fail = False
    for path in a.files:
        try:
            text, css = extract(path)
        except Exception as e:  # unreadable file is a fail, not a silent pass
            print(f"FAIL  {path}: could not read ({e})")
            any_fail = True
            continue
        fails, warns = check_text(text, allow)
        if css is not None:
            f2, w2 = check_css(css, extra)
            fails += f2
            seen = set()
            for w in w2:
                if w[2] not in seen:
                    seen.add(w[2])
                    warns.append(w)
        print("=" * 72)
        print(f"{'PASS' if not fails else 'FAIL'}  {path}")
        print(f"      words: {len(text.split())}   fails: {len(fails)}   warnings: {len(warns)}")
        for kind, ln, s in fails:
            print(f"  FAIL  {kind}" + (f" (line {ln})" if ln else "") + f": {s}")
        for kind, ln, s in warns:
            print(f"  warn  {kind}" + (f" (line {ln})" if ln else "") + f": {s}")
        any_fail = any_fail or bool(fails)
    print("=" * 72)
    print("RESULT:", "FAIL" if any_fail else "PASS")
    sys.exit(1 if any_fail else 0)


if __name__ == "__main__":
    main()
