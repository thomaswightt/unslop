---
name: unslop
description: Cleans the AI slop out of any document (md, txt, html, docx, or pasted text). Rewrites it in plain, short, human English with no dashes and no AI tells, keeps every fact, number, name, link, checkbox and legal meaning exactly as written, saves a new clean copy next to the original and runs a pass or fail check on it. Use when someone says "unslop", "clean this up", "this sounds like AI", "remove the AI slop", or complains about dashes, buzzwords or a robotic tone.
---

# Unslop

Rewrite a document so it reads like a person wrote it, without changing what it says. Then prove it with a check.

## Pass 1: the words

- Write it in plain, short, human English. Sentence case headings. Short lists where a list is clearer than a paragraph.
- No em dashes or en dashes, and no spaced hyphens used as dashes. Use a full stop, a comma, a colon, brackets or the word "to".
- Explain every acronym in brackets the first time it appears.
- Cut the AI tells: throat clearing openers, "this isn't X, it's Y" reveals, groups of three written for rhythm, filler adverbs, jargon, all caps shouting, and arrows or symbols used as grammar.
- Never use these words: leverage, delve, robust, seamless, elevate, empower, landscape, journey, game changer, unlock, supercharge, revolutionary. The full list is in `scripts/check_slop.py`.

## What must not change

- Every fact, number, date, name, email and link stays exactly as written. If one looks out of date, say so in your reply. Don't fix it in the document.
- Legal meaning and commitments stay the same. Keep the hedges that carry weight ("generally", "where relevant").
- Every checkbox, table row and sign off field survives. Count them before and after and report both numbers.
- Add nothing new except plain explanations of acronyms.

## Pass 2: the look (only if a designed file was asked for)

- One typeface. Size and weight do the work. No second display font.
- White cards on a calm page, soft corners, no borders, no coloured stripes, no gradients, no emoji.
- Nothing smaller than 14px.

## Save and check

1. Never overwrite the original. Save the clean version next to it as `NAME (clean)`.
2. Run the checker on the clean file:
   `python3 scripts/check_slop.py "NAME (clean).md"`
   For html with brand colours, add them: `--palette "#123456,#abcdef"`.
3. Fix every FAIL and run it again until it says PASS.
4. Reply with a short list, PASS or FAIL for each line:
   - any dash used as punctuation
   - any word from the never list
   - any emoji
   - any fact, number or link that changed
   - the checkbox and row count, before and after

Nothing gets sent, posted or published by this skill.
