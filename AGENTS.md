# Romance Factory — Agent Instructions

These rules apply to every book drafted in this repository.

## Non-Negotiable Contracts

- **LENGTH CONTRACT**: Target 60,000–80,000 words total (hard minimum 58,000 words; warn under 60,000), 24–30 chapters + Epilogue (~2,200–2,800 words/chapter average, flexible by scene).
- **DRAFTING MODE**: Manual batch-by-batch drafting. Pause after each batch (Ch. 1–5, 6–11, 12–17, 18–23, 24–28 + Epilogue) and wait for the user's prompt before drafting the next batch.
- **PREMISE DEFAULT**: Stage 0 pitches 3 Western contemporary CEO/Executive + Secretary/Executive Assistant romance premises (unless the user explicitly asks for historical), with zero ideological/activist framing or lecture-y subtext.
- **WESTERN NAME LOCK**: Every named character must have a Western first name AND last name in a Name Lock Table in `01_story_bible.md` before drafting chapters.

## Repository Workflow

- Work-in-progress books live in `drafts/<slug>/` (`README.md`, `01_story_bible.md`, `chapters/ch_*.md`).
- Run QA with `python3 scripts/prose_linter.py drafts/<slug>`. It exits non-zero if there are critical flags (including total word count under 58,000 or missing/single-word entries in `01_story_bible.md`'s Name Lock Table) and warns if total word count is under 60,000.
- Publish approved books with `python3 scripts/publish_to_bookbird.py <slug> [--push]`, which copies `README.md` and `chapters/ch_*.md` to `books/<slug>/`.
- **AUTO COMMIT & PUSH**: Automatically stage, commit with a clear message, and push completed, verified changes to GitHub without waiting to be asked. If direct push to `main` is rejected (HTTP 403), push to a feature branch and open a pull request.
