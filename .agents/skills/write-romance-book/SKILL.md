---
name: write-romance-book
description: Plan, draft, lint, and publish a full-length Western contemporary romance novel in romance-factory using manual batch-by-batch drafting.
---

# Write Romance Book

Follow these contracts and stages strictly for every book in `romance-factory`.

## Core Contracts

- **LENGTH CONTRACT**: Target 60,000–80,000 words total (hard minimum 58,000 words; warn under 60,000), 24–30 chapters + Epilogue (~2,200–2,800 words/chapter average, flexible by scene).
- **DRAFTING MODE**: Manual batch-by-batch drafting. Pause after each batch (Ch. 1–5, 6–11, 12–17, 18–23, 24–28 + Epilogue) and wait for the user's prompt.
- **PREMISE DEFAULT**: Stage 0 pitches 3 Western contemporary CEO/Executive + Secretary/Executive Assistant romance premises (unless the user explicitly asks for historical), with zero ideological/activist framing or lecture-y subtext.
- **WESTERN NAME LOCK**: Every named character must have a Western first name AND last name in a Name Lock Table in `01_story_bible.md` before drafting chapters.

## Stage 0 — Premise Pitch

1. Pitch **3** Western contemporary CEO/Executive + Secretary/Executive Assistant romance premises (unless the user explicitly asks for historical).
2. Keep every premise free of ideological/activist framing and lecture-y subtext.
3. Pause and wait for the user to select or refine a premise.

## Stage 1 — Story Bible & Name Lock Table

1. Create `drafts/<slug>/01_story_bible.md` and `drafts/<slug>/README.md` (line 1 `# <Book Title>` + blurb).
2. Include a `## Name Lock Table` section in `01_story_bible.md` listing every named character with both a Western first name AND last name:

   ```markdown
   ## Name Lock Table

   | Character Name | Role | Notes |
   | --- | --- | --- |
   | First Last | Heroine / Hero / Supporting | Brief note |
   ```

3. Do not draft chapters until every named character is locked in this table.

## Stage 2 — Manual Batch-by-Batch Drafting

Draft chapters in `drafts/<slug>/chapters/` (`ch_01.md`, `ch_02.md`, ...), targeting 24–30 chapters + Epilogue (~2,200–2,800 words/chapter average, flexible by scene) for 60,000–80,000 total words.

Use these exact batches, pausing after each batch to wait for the user's prompt:

1. Ch. 1–5
2. Ch. 6–11
3. Ch. 12–17
4. Ch. 18–23
5. Ch. 24–28 + Epilogue (adjust final batch if drafting 29–30 chapters + Epilogue)

Each chapter file must start on line 1 with `# Chapter N — <Narrator>` and follow alternating POV.

## Stage 3 — Lint & QA

Run:

```bash
python3 scripts/prose_linter.py drafts/<slug>
```

Resolve all critical flags before publishing. In particular:

- Hard fail (exit 1) if total word count is under 58,000 words.
- Warn if total word count is under 60,000 words.
- Fail if `01_story_bible.md` is missing, lacks a Name Lock Table, or contains single-word character entries.

## Stage 4 — Publish

Once approved and `qa/lint_report.json` passes:

```bash
python3 scripts/publish_to_bookbird.py <slug> [--push]
```
