#!/usr/bin/env python3
"""Deterministic Prose & Format Linter for Romance Factory (Stage 3).

Usage:
    python3 scripts/prose_linter.py drafts/<slug>

Checks every chapter in drafts/<slug>/chapters/ and drafts/<slug>/README.md,
writes drafts/<slug>/qa/lint_report.json, and exits 0 iff critical_flags == 0.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HARD_BANS: list[tuple[str, str, bool]] = [
    # (id, regex, narration_only)
    ("radiator_noise", r"\b(?:radiators?|boilers?|steam pipes?|space heaters?|heating pipes?)\b", False),
    ("pipe_knock_hiss", r"\b(?:pipes?|vents?|heater|heating|steam)\W+(?:\w+\W+){0,3}(?:knock\w*|bang\w*|hiss\w*|rattl\w*|clank\w*|clunk\w*)", False),
    ("cane", r"\b(?:canes?|walking sticks?)\b", False),
    ("wheeze", r"\bwheez\w*", False),
    ("espresso_trouble", r"(?:broken|dead|busted|jammed|out of order|temperamental)\W+(?:\w+\W+){0,2}espresso", False),
    ("dress_pockets", r"dress(?:es)? (?:with|has|had|have) pockets|pockets? (?:on|in) (?:her|the|a|my) (?:\w+ )?(?:dress|skirt)", False),
    ("pearls", r"\bpearls?\b", False),
    ("cufflinks_light", r"gold cufflinks?|cufflinks?\W+(?:\w+\W+){0,4}(?:catch\w*|caught|glint\w*|gleam\w*|flash\w*)", False),
    ("office_fern", r"\bferns?\b", False),
    ("betting_whiteboard", r"whiteboard\W+(?:\w+\W+){0,6}(?:bet\w*|pool|odds)", False),
    ("cedar", r"\bcedar\w*", False),
    ("heirloom_watch", r"\b(?:plain|brushed(?:-steel)?|steel|vintage|mechanical|heirloom|antique)\s+(?:\w+\s+){0,2}watch(?:es)?\b", False),
    ("coat_on_shoulders", r"(?:drap\w+|settl\w+|slip\w+|lay\w*|laid|put|puts|plac\w+|wrap\w*|wrapped)\s+(?:\w+\s+){0,4}(?:coat|jacket|overcoat|blazer)\s+(?:\w+\s+){0,2}(?:over|around|across|on)\s+(?:my|her|his)\s+shoulders?", False),
    ("pen_fidget", r"(?:caps?|capped|capping|uncaps?|uncapped|uncapping|chews?|chewed|chewing|sharpens?|sharpened|sharpening)\s+(?:\w+\s+){0,2}(?:pen|pencil)\b|(?:pen|pencil)\W+(?:\w+\W+){0,3}behind (?:his|her|my) ear", False),
    ("low_knot", r"\blow knot\b|(?:tucks?|tucked|tucking)\s+(?:a|the|one)\s+(?:loose\s+)?(?:strand|lock|wisp|piece)\s+(?:of hair\s+)?behind\s+(?:her|his|my)\s+ear", False),
    ("door_hands_width", r"hand(?:'|’)?s[- ](?:width|breadth)", False),
    ("locked_drawer_notebook", r"locked\s+(?:\w+\s+){0,2}drawers?|bottom drawers?|black notebooks?|recipe tins?", False),
    ("work_smudge", r"\b(?:ink|dust|paint|flour|chalk|graphite|charcoal|grease|clay|plaster)\s+(?:\w+\s+){0,2}(?:on|along|across|at)\s+(?:his|her|my|the|a)\s+(?:\w+\s+){0,2}(?:hands?|fingers?|knuckles?|collarbone|wrists?|cheek|jaw|forearms?|thumb|temple|chin|neck)\b|smudges? of (?:ink|dust|paint|flour|chalk|graphite|charcoal|grease|clay)", False),
    ("straighten_collar_tie", r"(?:straighten\w*|adjust\w*|fix\w*|smooth\w*)\s+(?:\w+\s+){0,1}(?:his|her|my|the)\s+(?:crooked\s+|loosened\s+)?(?:collar|tie|lapels?)\b", False),
    ("not_x_y", r"(?m)(?:^|[.!?][ \t]+)Not [a-z][a-z'’ -]{1,35}\.[ \t]+[A-Z]", True),
    ("accounting_minutes", r"for the minutes\b", False),
    ("quarter_turn", r"quarter[- ]turn", False),
    ("square_to_edge", r"squar(?:es|ed|ing)\s+(?:\w+\s+){1,4}(?:to|with|against|on)\s+(?:the\s+)?(?:edge|desk|corner)", False),
    ("counting_tic", r"\bcount(?:s|ed|ing)\s+(?:the\s+|my\s+|her\s+|his\s+)?(?:exits|seconds|blocks|breaths)\b", False),
    ("handled", r"it(?:'|’)s handled|i(?:'|’)ll handle it", False),
    ("not_the_same_thing", r"those aren(?:'|’)t the same thing", False),
    ("not_asking_informing", r"i(?:'|’)m not asking\W+i(?:'|’)m informing", False),
    ("youre_impossible", r"you(?:'|’)re impossible|i(?:'|’)ve been told", False),
    ("for_the_record", r"for the record", False),
    ("room_goes_still", r"the room (?:goes|went) (?:still|quiet|silent)", False),
    ("no_shrinking", r"shrink(?:ing)?\s+(?:myself|herself|yourself|to fit|small)|make (?:myself|herself) small|(?:won|wouldn)(?:'|’)?t shrink", False),
    ("did_you_eat_loop", r"half a granola bar|that(?:'|’)s not a meal|did you eat\b", False),
    ("bled_colour", r"\bbled (?:gold|amber|orange|silver|red|white)\b", False),
    ("weight_of_every", r"\b(?:carry|carrying|carried|carries) the weight of (?:every|all|each)\b", False),
    ("feel_like_a_trap", r"(?:start|starts|started|starting|begins?|began) to feel like a trap", False),
    ("coming_home", r"(?:felt|feels|feel|like) (?:\w+ ){0,3}coming home", False),
    ("hung_between_raw", r"\bhung between (?:us|them)\W+(?:\w+\W+){0,2}raw\b|\braw and bare\b", False),
    ("intimacy_waves_shatter", r"\bwaves? of (?:pleasure|heat|desire|sensation)\b|\b(?:i|she|he) shatter(?:s|ed)?\b(?! (?:the|a|my|his|her|glass))", False),
    ("breath_didnt_realize", r"breath (?:i|he|she) didn(?:'|’)t (?:know|realize) (?:i|he|she) (?:was|were) holding", False),
    ("temp_drops", r"temperature (?:drops?|dropped) (?:ten|twenty|\d+) degrees", False),
    ("without_raising_voice", r"without raising (?:my|his|her) voice", False),
    ("razor_mod", r"\brazor[- ](?:sharp|thin|edged|keen)\b", False),
    ("electricity_shot", r"electricity (?:shot|coursed|sparked|jolted)|sent (?:a )?shivers? down", False),
    ("slop_romance_words", r"\b(?:ministrations|orbs|smirks?|smirked|smirking|growls?|growled|growling|purrs?|purred|purring|minx|vixen)\b", False),
]

CAPS: list[tuple[str, int, int, str]] = [
    # (id, chapter_cap, book_cap, regex)
    ("corner_of_mouth", 1, 2, r"corner of (?:his|her|my) mouth"),
    ("breath_through_nose", 1, 2, r"(?:breathes?|breathed|exhales?|exhaled|breath)\s+(?:\w+\s+){0,2}through (?:his|her|my) nose"),
    ("ribs_sternum", 1, 2, r"(?:behind|under|beneath) (?:my|his|her) (?:ribs|sternum)"),
    ("throat_works", 1, 2, r"throat works"),
    ("small_of_back", 1, 2, r"small of (?:her|my|his) back"),
    ("long_moment", 1, 2, r"for a long (?:moment|time)|quiet for a moment"),
    ("half_beat", 1, 2, r"half a beat|\b(?:two|three|four|five|six) full seconds\b"),
    ("goes_still", 1, 2, r"\b(?:goes|went|going|gone) still\b"),
    ("says_nothing", 1, 2, r"(?:doesn(?:'|’)t|didn(?:'|’)t) say anything|\bsays? nothing\b|\bsaid nothing\b"),
    ("doesnt_move", 1, 2, r"(?:doesn(?:'|’)t|didn(?:'|’)t) move\b"),
    ("small_sound", 1, 2, r"small sound|very quietly"),
    ("stacked_without", 1, 2, r"without (?:looking up|blinking|turning|answering)"),
    ("cough", 1, 1, r"\bcough(?:s|ed|ing)?\b"),
    ("tuck_behind_ear", 1, 2, r"tuck\w*\s+(?:\w+\s+){0,4}behind (?:her|his|my) ear"),
    ("bare_hiss_clank", 1, 2, r"\b(?:hiss(?:es|ed|ing)?|clank(?:s|ed|ing)?|bang(?:s|ed|ing)? (?:on|against))\b"),
    ("ledger_clause", 1, 1, r"\b(?:ledgers?|clauses?)\b"),
    ("of_a_man_who", 1, 1, r"\bof an? (?:man|woman|person)\s+who\b"),
    ("the_way_simile", 1, 2, r"\bthe way (?:a|an|someone|somebody|one)\b"),
    ("like_a_man", 1, 2, r"\blike an? (?:man|woman|person)\b"),
    ("exact_noun", 1, 3, r"\bthe exact\b"),
    ("hyper_precise", 1, 1, r"\b(?:a|one) millimet(?:er|re)\b"),
]

CLOCK_OPENER_RE = re.compile(
    r"\b(?:\d{1,2}:\d{2}\s*(?:a\.?m\.?|p\.?m\.?)?|(?:at|by|past|before)\s+(?:five|six|seven|eight|nine|ten|eleven|twelve|\d{1,2})\s*(?:a\.?m\.?|p\.?m\.?|o'clock|in the morning))\b",
    re.IGNORECASE,
)


def strip_dialogue_lines(text: str) -> str:
    kept = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith(('"', "“", "'")):
            continue
        kept.append(line)
    return "\n".join(kept)


def dialogue_word_ratio(text: str) -> float:
    words_total = len(re.findall(r"\b\w+\b", text))
    if words_total == 0:
        return 0.0
    quoted = re.findall(r'["“]([^"”]+)["”]', text)
    d_words = sum(len(re.findall(r"\b\w+\b", q)) for q in quoted)
    return round(d_words / words_total, 3)


def _parse_markdown_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|"):
        stripped = stripped[:-1]
    return [cell.strip() for cell in stripped.split("|")]


def _is_separator_row(cells: list[str]) -> bool:
    return bool(cells) and all(bool(re.fullmatch(r":?-{3,}:?", c)) for c in cells)


def check_name_lock_table(book_dir: Path, critical: list[dict]) -> None:
    bible_path = book_dir / "01_story_bible.md"
    if not bible_path.exists():
        critical.append({
            "file": "01_story_bible.md",
            "rule": "missing_story_bible",
            "detail": "01_story_bible.md missing (required for Name Lock Table check)",
        })
        return

    lines = bible_path.read_text(encoding="utf-8").splitlines()
    heading_idx: int | None = None
    for i, line in enumerate(lines):
        if re.match(r"^#{1,6}\s+.*\bname\s+lock\s+table\b", line.strip(), re.IGNORECASE):
            heading_idx = i
            break

    if heading_idx is None:
        critical.append({
            "file": "01_story_bible.md",
            "rule": "missing_name_lock_table",
            "detail": "No 'Name Lock Table' section found in 01_story_bible.md",
        })
        return

    # Collect markdown table lines under the Name Lock Table heading until next heading
    table_lines: list[str] = []
    for line in lines[heading_idx + 1:]:
        stripped = line.strip()
        if re.match(r"^#{1,6}\s+", stripped):
            break
        if stripped.startswith("|") and "|" in stripped[1:]:
            table_lines.append(stripped)
        elif table_lines:
            # Stop after the first contiguous markdown table block
            break

    if len(table_lines) < 2:
        critical.append({
            "file": "01_story_bible.md",
            "rule": "missing_name_lock_table",
            "detail": "Name Lock Table heading found, but no markdown table rows were detected",
        })
        return

    header_cells = _parse_markdown_row(table_lines[0])
    name_col = 0
    for idx, col in enumerate(header_cells):
        col_clean = re.sub(r"[*_`]", "", col).strip().lower()
        if "character" in col_clean or "name" in col_clean:
            name_col = idx
            break

    data_rows = []
    for raw_line in table_lines[1:]:
        cells = _parse_markdown_row(raw_line)
        if _is_separator_row(cells):
            continue
        data_rows.append(cells)

    if not data_rows:
        critical.append({
            "file": "01_story_bible.md",
            "rule": "empty_name_lock_table",
            "detail": "Name Lock Table contains no character rows",
        })
        return

    for row in data_rows:
        if name_col >= len(row):
            continue
        raw_name = re.sub(r"[*_`]", "", row[name_col]).strip()
        if not raw_name:
            continue
        name_parts = re.findall(r"[A-Za-z][A-Za-z'’.-]*", raw_name)
        if len(name_parts) < 2:
            critical.append({
                "file": "01_story_bible.md",
                "rule": "single_word_character_name",
                "detail": f"Name Lock Table entry must have first AND last name, got: {raw_name!r}",
            })


def lint_book(book_dir: Path) -> dict:
    critical: list[dict] = []
    warnings: list[dict] = []
    stats: dict[str, dict] = {}
    book_cap_counts: dict[str, list[str]] = {cid: [] for cid, _, _, _ in CAPS}

    readme_path = book_dir / "README.md"
    if not readme_path.exists():
        critical.append({"file": "README.md", "rule": "missing_readme", "detail": "README.md missing"})
    else:
        lines = readme_path.read_text(encoding="utf-8").splitlines()
        if not lines or not lines[0].startswith("# "):
            critical.append({"file": "README.md", "rule": "readme_h1", "detail": "Line 1 must start with '# <Book Title>'"})
        elif len(lines[0]) > 82:
            critical.append({"file": "README.md", "rule": "readme_title_len", "detail": f"Title exceeds 80 chars: {len(lines[0]) - 2}"})
        blurb = "\n".join(lines[1:]).strip()
        if len(blurb) < 40:
            critical.append({"file": "README.md", "rule": "readme_blurb", "detail": "README.md blurb is too short"})

    chapters_dir = book_dir / "chapters"
    chapter_files = sorted(chapters_dir.glob("ch_*.md")) if chapters_dir.exists() else []
    if len(chapter_files) < 22:
        critical.append({"file": "chapters/", "rule": "chapter_count", "detail": f"Expected 22-26 chapters, found {len(chapter_files)}"})

    prev_narrator: str | None = None
    total_words = 0

    for idx, ch_path in enumerate(chapter_files, start=1):
        rel = f"chapters/{ch_path.name}"
        text = ch_path.read_text(encoding="utf-8")
        lines = text.splitlines()
        if not lines:
            critical.append({"file": rel, "rule": "empty_chapter", "detail": "Chapter file is empty"})
            continue

        # 1. Line 1 header check: # Chapter N — <Narrator>
        m_hdr = re.match(r"^# Chapter (\d+) — ([A-Za-z][A-Za-z ]+)$", lines[0].strip())
        if not m_hdr:
            critical.append({
                "file": rel,
                "rule": "header_format",
                "detail": f"Line 1 must match '# Chapter N — <Narrator>', got: {lines[0]!r}",
            })
        else:
            ch_num = int(m_hdr.group(1))
            narrator = m_hdr.group(2).strip()
            if ch_num != idx:
                critical.append({
                    "file": rel,
                    "rule": "chapter_number_sequence",
                    "detail": f"Expected Chapter {idx}, header has Chapter {ch_num}",
                })
            if prev_narrator and narrator == prev_narrator:
                critical.append({
                    "file": rel,
                    "rule": "alternating_pov",
                    "detail": f"Narrator '{narrator}' repeated consecutively",
                })
            prev_narrator = narrator

        body = "\n".join(lines[1:]).strip()
        words = re.findall(r"\b\w+(?:['’]\w+)?\b", body)
        wc = len(words)
        total_words += wc
        d_ratio = dialogue_word_ratio(body)
        scene_breaks = sum(1 for ln in lines[1:] if ln.strip() == "---")

        stats[rel] = {
            "words": wc,
            "dialogue_ratio": d_ratio,
            "scene_breaks": scene_breaks,
        }

        if wc < 1300:
            critical.append({"file": rel, "rule": "min_word_count", "detail": f"Only {wc} words (minimum 1300)"})
        elif wc < 1600:
            warnings.append({"file": rel, "rule": "target_word_count", "detail": f"{wc} words (target 1600+)"})

        if d_ratio < 0.25:
            critical.append({"file": rel, "rule": "low_dialogue", "detail": f"Dialogue ratio {d_ratio} < 0.25"})

        # Check paragraph lengths
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip() and p.strip() != "---"]
        long_paras = [
            (i + 1, len(p.split()))
            for i, p in enumerate(paragraphs)
            if len(p.split()) > 110
        ]
        if long_paras:
            warnings.append({
                "file": rel,
                "rule": "long_paragraphs",
                "detail": f"Paragraphs > 110 words: {long_paras[:5]}",
            })

        # Clock opener in first 60 words
        opener_chunk = " ".join(body.split()[:60])
        m_clock = CLOCK_OPENER_RE.search(opener_chunk)
        if m_clock:
            critical.append({
                "file": rel,
                "rule": "clock_opener",
                "detail": f"Clock time in opening 60 words: {m_clock.group(0)!r}",
            })

        # One-word chapter ending
        last_line = next((ln.strip() for ln in reversed(lines) if ln.strip() and ln.strip() != "---"), "")
        last_words = re.findall(r"\b\w+\b", last_line)
        if len(last_words) == 1:
            critical.append({
                "file": rel,
                "rule": "one_word_ending",
                "detail": f"One-word ending: {last_line!r}",
            })

        # Hard bans
        narration_body = strip_dialogue_lines(body)
        for ban_id, pattern, narration_only in HARD_BANS:
            target = narration_body if narration_only else body
            for hit in re.finditer(pattern, target, re.IGNORECASE):
                snippet = target[max(0, hit.start() - 30): min(len(target), hit.end() + 30)].replace("\n", " ")
                critical.append({
                    "file": rel,
                    "rule": f"hard_ban:{ban_id}",
                    "detail": f"Matched {hit.group(0)!r} in: ...{snippet}...",
                })

        # Caps
        for cap_id, ch_cap, _bk_cap, pattern in CAPS:
            hits = list(re.finditer(pattern, body, re.IGNORECASE))
            if hits:
                book_cap_counts[cap_id].extend([f"{rel}:{h.group(0)}" for h in hits])
            if len(hits) > ch_cap:
                critical.append({
                    "file": rel,
                    "rule": f"chapter_cap:{cap_id}",
                    "detail": f"Found {len(hits)} hits (chapter cap {ch_cap})",
                })

    # Name Lock Table check in 01_story_bible.md
    check_name_lock_table(book_dir, critical)

    # Book-wide total word count check
    if total_words < 58000:
        critical.append({
            "file": "BOOK_WIDE",
            "rule": "min_total_word_count",
            "detail": f"Total word count {total_words} is under hard minimum 58000",
        })
    elif total_words < 60000:
        warnings.append({
            "file": "BOOK_WIDE",
            "rule": "target_total_word_count",
            "detail": f"Total word count {total_words} is under target 60000",
        })

    # Book-wide caps
    for cap_id, _ch_cap, bk_cap, _pattern in CAPS:
        hits = book_cap_counts[cap_id]
        if len(hits) > bk_cap:
            critical.append({
                "file": "BOOK_WIDE",
                "rule": f"book_cap:{cap_id}",
                "detail": f"Found {len(hits)} hits across book (book cap {bk_cap}): {hits}",
            })

    report = {
        "book_dir": str(book_dir),
        "chapter_count": len(chapter_files),
        "total_words": total_words,
        "critical_count": len(critical),
        "warning_count": len(warnings),
        "passed": len(critical) == 0,
        "critical_flags": critical,
        "warnings": warnings,
        "chapter_stats": stats,
    }
    return report


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: python3 scripts/prose_linter.py drafts/<slug>", file=sys.stderr)
        return 2
    book_dir = Path(sys.argv[1])
    if not book_dir.exists():
        print(f"Error: {book_dir} does not exist", file=sys.stderr)
        return 2

    report = lint_book(book_dir)
    qa_dir = book_dir / "qa"
    qa_dir.mkdir(parents=True, exist_ok=True)
    out_path = qa_dir / "lint_report.json"
    out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(
        f"Lint complete: {report['chapter_count']} chapters, "
        f"{report['total_words']} total words, "
        f"{report['critical_count']} critical flags, "
        f"{report['warning_count']} warnings."
    )
    print(f"Report written to {out_path}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
