#!/usr/bin/env python3
"""
md2json — Markdown to Blog JSON formatter for bellis.tech

Converts structured markdown blog posts into the bellis.tech JSON format.
Write in markdown, convert, drop into your blog.

Zero dependencies. Python 3.8+ stdlib only.

SPDX-License-Identifier: GPL-3.0-or-later
Copyright (C) 2026 Stevie Bellis — bellis.tech
"""

import json
import re
import sys
import os
import argparse
from datetime import date
from typing import Dict, List, Tuple, Optional, Any

__version__ = "1.0.0"

# ============================================================================
# FRONTMATTER PARSER (no PyYAML needed)
# ============================================================================

def parse_frontmatter(content: str) -> Tuple[Dict[str, Any], str]:
    """Extract YAML-ish frontmatter between --- delimiters.
    
    Supports:
      key: value           → str
      key: [a, b, c]       → list (inline)
      key:                  → list (multiline)
        - item1
        - item2
    """
    meta: Dict[str, Any] = {}
    body = content

    stripped = content.strip()
    if not stripped.startswith("---"):
        return meta, content

    # find closing ---
    lines = stripped.split("\n")
    end_line = -1
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_line = i
            break

    if end_line == -1:
        return meta, content

    fm_lines = lines[1:end_line]
    body = "\n".join(lines[end_line + 1:]).strip()

    current_key: Optional[str] = None

    for line in fm_lines:
        # list item under current key
        if line.startswith("  - ") or line.startswith("  -\t"):
            if current_key and isinstance(meta.get(current_key), list):
                meta[current_key].append(line.strip().lstrip("- ").strip())
            continue

        # key: value
        match = re.match(r'^([a-zA-Z_][a-zA-Z0-9_]*)\s*:\s*(.*)', line)
        if match:
            key = match.group(1).strip()
            val = match.group(2).strip()

            # inline list [a, b, c]
            if val.startswith("[") and val.endswith("]"):
                items = [x.strip().strip('"').strip("'") for x in val[1:-1].split(",")]
                meta[key] = [x for x in items if x]
                current_key = key
            # empty value = upcoming list
            elif val == "":
                meta[key] = []
                current_key = key
            # boolean
            elif val.lower() in ("true", "false"):
                meta[key] = val.lower() == "true"
                current_key = key
            # number
            elif re.match(r'^\d+$', val):
                meta[key] = int(val)
                current_key = key
            # string
            else:
                meta[key] = val.strip('"').strip("'")
                current_key = key

    return meta, body


# ============================================================================
# BODY PARSER
# ============================================================================

def parse_body(body: str) -> List[Dict[str, Any]]:
    """Parse markdown body into structured entries.
    
    Recognizes:
      ## Section Title          → section_break
      **Q:** or **Question:**   → question
      > blockquote              → answer section
      ```lang ... ```           → code block
      | col | col |             → table
      - list items              → list
      plain paragraphs          → text in answer sections
      
    The main convention:
      ## headings are section breaks
      Lines starting with **Q:** are questions from the author
      Everything else between questions is the answer/content
    """
    entries: List[Dict[str, Any]] = []
    lines = body.split("\n")
    entry_id = 0

    i = 0
    current_answer_sections: List[Dict[str, Any]] = []
    current_code_blocks: List[Dict[str, Any]] = []
    current_tables: List[Dict[str, Any]] = []

    def flush_answer():
        """Flush accumulated answer sections into an entry."""
        nonlocal entry_id, current_answer_sections, current_code_blocks, current_tables
        if current_answer_sections or current_code_blocks or current_tables:
            entry_id += 1
            entry: Dict[str, Any] = {
                "id": entry_id,
                "type": "answer",
                "speaker": "claude",
                "sections": current_answer_sections[:]
            }
            if current_code_blocks:
                entry["code_blocks"] = current_code_blocks[:]
            if current_tables:
                entry["tables"] = current_tables[:]
            entries.append(entry)
            current_answer_sections = []
            current_code_blocks = []
            current_tables = []

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # --- Section break: ## Heading ---
        if stripped.startswith("## "):
            flush_answer()
            entry_id += 1
            entries.append({
                "id": entry_id,
                "type": "section_break",
                "title": stripped[3:].strip()
            })
            i += 1
            continue

        # --- Question: **Q:** text ---
        q_match = re.match(
            r'^\*\*(?:Q|Question|Ask|Muck)\s*[:\-]?\*\*\s*(.*)',
            stripped, re.IGNORECASE
        )
        if q_match:
            flush_answer()
            entry_id += 1
            question_text = q_match.group(1).strip()

            # collect multiline question (consecutive non-empty, non-heading lines)
            i += 1
            while i < len(lines) and lines[i].strip() and not lines[i].strip().startswith("##") \
                    and not lines[i].strip().startswith("**") and not lines[i].strip().startswith("```"):
                question_text += " " + lines[i].strip()
                i += 1

            entries.append({
                "id": entry_id,
                "type": "question",
                "speaker": "muck",
                "text": question_text
            })
            continue

        # --- Code block: ```lang ... ``` ---
        if stripped.startswith("```"):
            lang = stripped[3:].strip() or None
            code_lines = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # skip closing ```
            current_code_blocks.append({
                "language": lang,
                "code": "\n".join(code_lines)
            })
            continue

        # --- Table: | col | col | ---
        if stripped.startswith("|") and "|" in stripped[1:]:
            table_rows = []
            headers = []

            # parse header row
            cells = [c.strip() for c in stripped.split("|")[1:-1]]
            headers = cells
            i += 1

            # skip separator row (| --- | --- |)
            if i < len(lines) and re.match(r'^\s*\|[\s\-:|]+\|', lines[i]):
                i += 1

            # parse data rows
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().split("|")[1:-1]]
                if cells:
                    row = {}
                    for idx, header in enumerate(headers):
                        row[header] = cells[idx] if idx < len(cells) else ""
                    table_rows.append(row)
                i += 1

            current_tables.append({
                "headers": headers,
                "rows": table_rows
            })
            continue

        # --- Labeled section: **Label**: text or **Label** — text ---
        label_match = re.match(r'^\*\*([^*]+)\*\*\s*[:\-—–]+\s*(.*)', stripped)
        if label_match and not stripped.startswith("**Q"):
            label = label_match.group(1).strip()
            text = label_match.group(2).strip()

            # collect continuation lines
            i += 1
            while i < len(lines):
                next_line = lines[i].strip()
                # stop at: empty line, new label, heading, question, code, table
                if (not next_line or next_line.startswith("**") or
                        next_line.startswith("##") or next_line.startswith("```") or
                        next_line.startswith("|")):
                    break
                text += " " + next_line
                i += 1

            current_answer_sections.append({
                "label": label,
                "text": text.strip()
            })
            continue

        # --- Plain paragraph ---
        if stripped and not stripped.startswith("#"):
            para = stripped
            i += 1
            while i < len(lines):
                next_line = lines[i].strip()
                if (not next_line or next_line.startswith("**") or
                        next_line.startswith("##") or next_line.startswith("```") or
                        next_line.startswith("|") or next_line.startswith("- ")):
                    break
                para += " " + next_line
                i += 1

            current_answer_sections.append({
                "label": None,
                "text": para.strip()
            })
            continue

        # --- Empty line or unrecognized ---
        i += 1

    # flush remaining
    flush_answer()
    return entries


# ============================================================================
# ASSEMBLER
# ============================================================================

def assemble_json(meta: Dict[str, Any], entries: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Assemble final bellis.tech blog JSON structure."""

    # defaults
    today = date.today().isoformat()

    metadata = {
        "title": meta.get("title", "Untitled Post"),
        "slug": meta.get("slug", slugify(meta.get("title", "untitled"))),
        "date": meta.get("date", today),
        "author": meta.get("author", "Stevie Bellis (Muck)"),
        "license": meta.get("license", "GPL-3.0-or-later"),
        "tags": meta.get("tags", []),
        "summary": meta.get("summary", ""),
    }

    # pass through any extra metadata fields
    known_keys = {"title", "slug", "date", "author", "license", "tags", "summary"}
    for k, v in meta.items():
        if k not in known_keys:
            metadata[k] = v

    output: Dict[str, Any] = {
        "metadata": metadata,
        "entries": entries
    }

    # add arc if present in frontmatter
    if "arc" in meta:
        output["arc"] = {"description": meta["arc"]}

    return output


def slugify(text: str) -> str:
    """Convert text to URL-safe slug."""
    slug = text.lower().strip()
    slug = re.sub(r'[^\w\s-]', '', slug)
    slug = re.sub(r'[\s_]+', '-', slug)
    slug = re.sub(r'-+', '-', slug)
    return slug.strip("-")


# ============================================================================
# CLI
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        prog="md2json",
        description="Convert structured markdown blog posts to bellis.tech JSON format.",
        epilog="SPDX-License-Identifier: GPL-3.0-or-later | bellis.tech"
    )
    parser.add_argument(
        "input",
        help="Path to markdown file (use - for stdin)"
    )
    parser.add_argument(
        "-o", "--output",
        help="Output JSON file path (default: same name with .json extension, or stdout with -)",
        default=None
    )
    parser.add_argument(
        "--pretty",
        action="store_true",
        default=True,
        help="Pretty-print JSON with indentation (default: true)"
    )
    parser.add_argument(
        "--compact",
        action="store_true",
        help="Compact JSON output (no indentation)"
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Validate only — parse and report structure without writing output"
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}"
    )

    args = parser.parse_args()

    # read input
    if args.input == "-":
        content = sys.stdin.read()
        default_output = "-"
    else:
        if not os.path.isfile(args.input):
            print(f"Error: file not found: {args.input}", file=sys.stderr)
            sys.exit(1)
        with open(args.input, "r", encoding="utf-8") as f:
            content = f.read()
        base = os.path.splitext(args.input)[0]
        default_output = base + ".json"

    output_path = args.output or default_output

    # parse
    meta, body = parse_frontmatter(content)
    entries = parse_body(body)
    result = assemble_json(meta, entries)

    indent = None if args.compact else 2

    # validate mode
    if args.validate:
        section_count = sum(1 for e in entries if e["type"] == "section_break")
        question_count = sum(1 for e in entries if e["type"] == "question")
        answer_count = sum(1 for e in entries if e["type"] == "answer")

        print(f"✓ Parsed: {args.input}")
        print(f"  Title:      {result['metadata']['title']}")
        print(f"  Slug:       {result['metadata']['slug']}")
        print(f"  Date:       {result['metadata']['date']}")
        print(f"  Tags:       {len(result['metadata']['tags'])}")
        print(f"  Sections:   {section_count}")
        print(f"  Questions:  {question_count}")
        print(f"  Answers:    {answer_count}")
        print(f"  Entries:    {len(entries)} total")

        if not result["metadata"]["title"] or result["metadata"]["title"] == "Untitled Post":
            print("  ⚠  Missing title in frontmatter", file=sys.stderr)
        if not result["metadata"]["tags"]:
            print("  ⚠  No tags defined", file=sys.stderr)
        if not result["metadata"]["summary"]:
            print("  ⚠  No summary defined", file=sys.stderr)
        if question_count == 0:
            print("  ⚠  No questions found — use **Q:** prefix for Q&A format", file=sys.stderr)

        sys.exit(0)

    # output
    json_str = json.dumps(result, indent=indent, ensure_ascii=False)

    if output_path == "-":
        print(json_str)
    else:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(json_str)
            f.write("\n")
        print(f"✓ {output_path} ({len(entries)} entries)", file=sys.stderr)


if __name__ == "__main__":
    main()
