# Unslop

Clean the AI slop out of any document. It rewrites the words in plain English, keeps every fact, number and link exactly as written, and then marks its own work with a pass or fail check.

I built it after one of my own documents came back full of dashes, shouty capitals and words no person says.

## Install

**Claude Code.** Paste this in:

```
Install this skill for me: https://github.com/thomaswightt/unslop
```

**Claude in the browser or desktop app.** Download [unslop.zip](https://github.com/thomaswightt/unslop/releases/latest/download/unslop.zip), then open Settings, Capabilities, Skills and upload it.

**ChatGPT, or no skills.** Copy the prompt in [prompt.md](prompt.md) and paste it under your document.

## Use it

Say "unslop this" and attach the document. You get a new clean copy next to your original and a short pass or fail list. If a line says fail, say "fix the fails and check again".

## What's inside

- `unslop/SKILL.md`: the skill.
- `unslop/scripts/check_slop.py`: the checker. Plain Python, no installs. It fails a file on dashes used as punctuation, words from the never list and emoji, and warns on filler words. Run it yourself: `python3 unslop/scripts/check_slop.py yourfile.md`
- `prompt.md`: the same rules as one prompt, for any AI.

Made by Thomas Wight. Free guides and the Wednesday newsletter: [learnaiwiththomas.com](https://learnaiwiththomas.com/?utm_source=github&utm_medium=readme&utm_campaign=unslop)

MIT licence.
