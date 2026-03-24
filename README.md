# md2json

**Markdown to Blog JSON formatter for [bellis.tech](https://bellis.tech)**

Write blog posts in markdown. Convert to structured JSON. Drop into your blog.

Zero dependencies. Python 3.8+ stdlib only. One file.

```
./md2json.py post.md              →  post.json
./md2json.py post.md -o out.json  →  out.json
./md2json.py post.md --validate   →  structure report
cat post.md | ./md2json.py -      →  stdout
```

---

## Install

```bash
git clone https://github.com/bellistech/md2json.git
cd md2json
chmod +x md2json.py

# optional: symlink to PATH
ln -s $(pwd)/md2json.py ~/.local/bin/md2json
```

No `pip install`. No `node_modules`. No docker. Just Python.

---

## Markdown Format

Posts use standard markdown with a YAML frontmatter block and a simple convention for Q&A-style entries.

### Frontmatter

Every post starts with a `---` fenced metadata block:

```markdown
---
title: My Blog Post Title
slug: my-blog-post-title
date: 2026-03-12
author: Stevie Bellis (Muck)
license: GPL-3.0-or-later
summary: A one-liner describing this post.
series: Unheaded Kingdom
tags:
  - networking
  - ebpf
  - linux
---
```

**Required fields**: `title`

**Optional fields** (defaults applied if missing):

| Field | Default |
|-------|---------|
| `slug` | Auto-generated from title |
| `date` | Today's date |
| `author` | `Stevie Bellis (Muck)` |
| `license` | `GPL-3.0-or-later` |
| `tags` | `[]` |
| `summary` | `""` |

Any extra fields you add get passed through to the JSON `metadata` object.

Tags can also be inline: `tags: [networking, ebpf, linux]`

### Body Structure

The body uses these conventions:

#### Section Breaks — `##` headings

```markdown
## Part 1: The Beginning
```

Becomes:

```json
{ "id": 1, "type": "section_break", "title": "Part 1: The Beginning" }
```

#### Questions — `**Q:**` prefix

```markdown
**Q:** How does BGP work?
```

Becomes:

```json
{ "id": 2, "type": "question", "speaker": "muck", "text": "How does BGP work?" }
```

Aliases: `**Question:**`, `**Ask:**`, `**Muck:**` all work.

Multiline questions are supported — keep writing on the next lines without a blank line break.

#### Answers — everything else

Everything between questions gets grouped into an answer entry with sections.

**Labeled sections** use bold labels:

```markdown
**Physical Layer**: 27 MHz band, 40 channels, AM modulation.

**Propagation**: Ground wave gives ~5-15 mile range.
```

Becomes:

```json
{
  "id": 3,
  "type": "answer",
  "speaker": "claude",
  "sections": [
    { "label": "Physical Layer", "text": "27 MHz band, 40 channels, AM modulation." },
    { "label": "Propagation", "text": "Ground wave gives ~5-15 mile range." }
  ]
}
```

**Unlabeled paragraphs** get `"label": null`.

#### Code Blocks

````markdown
```rust
fn main() {
    println!("hello");
}
```
````

Attached to the current answer entry as:

```json
"code_blocks": [{ "language": "rust", "code": "fn main() {\n    println!(\"hello\");\n}" }]
```

#### Tables

```markdown
| Name | Speed | Status |
|------|-------|--------|
| XDP  | Fast  | Active |
| TC   | Med   | Active |
```

Attached to the current answer entry as:

```json
"tables": [{
  "headers": ["Name", "Speed", "Status"],
  "rows": [
    { "Name": "XDP", "Speed": "Fast", "Status": "Active" },
    { "Name": "TC", "Speed": "Med", "Status": "Active" }
  ]
}]
```

---

## Full Example

### Input: `post.md`

```markdown
---
title: How eBPF Changed Everything
slug: ebpf-changed-everything
date: 2026-03-12
summary: From packet filtering to building computers inside protocols.
tags:
  - ebpf
  - linux
  - networking
---

## The Old World

**Q:** What did we have before eBPF?

**Packet Filtering**: Berkeley Packet Filter (BPF) was a simple bytecode VM
in the kernel for tcpdump. It could match packets and that was about it.

**The Problem**: Any real work required kernel modules — dangerous, unstable,
version-locked. One bad pointer dereference and the whole machine panics.

## The New World

**Q:** So what changed?

**Extended BPF**: The Linux kernel team (led by Alexei Starovoitov) extended
BPF into a general-purpose in-kernel VM. Verified at load time. Safe. Fast.
Zero-copy. Runs at native speed.

Key programs types:

| Type | Hook Point | Use Case |
|------|-----------|----------|
| XDP  | NIC driver | DDoS mitigation, load balancing |
| TC   | Traffic control | Packet mangling, policy |
| kprobe | Any kernel function | Tracing, debugging |

```c
SEC("xdp")
int drop_all(struct xdp_md *ctx) {
    return XDP_DROP;
}
```

**The Result**: You can now instrument, secure, and network an entire
operating system without ever leaving the kernel safety sandbox.
```

### Convert

```bash
./md2json.py post.md
```

### Output: `post.json`

```json
{
  "metadata": {
    "title": "How eBPF Changed Everything",
    "slug": "ebpf-changed-everything",
    "date": "2026-03-12",
    "author": "Stevie Bellis (Muck)",
    "license": "GPL-3.0-or-later",
    "tags": ["ebpf", "linux", "networking"],
    "summary": "From packet filtering to building computers inside protocols."
  },
  "entries": [
    { "id": 1, "type": "section_break", "title": "The Old World" },
    { "id": 2, "type": "question", "speaker": "muck", "text": "What did we have before eBPF?" },
    {
      "id": 3,
      "type": "answer",
      "speaker": "claude",
      "sections": [
        { "label": "Packet Filtering", "text": "Berkeley Packet Filter (BPF) was a simple bytecode VM in the kernel for tcpdump. It could match packets and that was about it." },
        { "label": "The Problem", "text": "Any real work required kernel modules — dangerous, unstable, version-locked. One bad pointer dereference and the whole machine panics." }
      ]
    },
    { "id": 4, "type": "section_break", "title": "The New World" },
    { "id": 5, "type": "question", "speaker": "muck", "text": "So what changed?" },
    {
      "id": 6,
      "type": "answer",
      "speaker": "claude",
      "sections": [
        { "label": "Extended BPF", "text": "The Linux kernel team (led by Alexei Starovoitov) extended BPF into a general-purpose in-kernel VM. Verified at load time. Safe. Fast. Zero-copy. Runs at native speed." },
        { "label": null, "text": "Key programs types:" },
        { "label": "The Result", "text": "You can now instrument, secure, and network an entire operating system without ever leaving the kernel safety sandbox." }
      ],
      "code_blocks": [{ "language": "c", "code": "SEC(\"xdp\")\nint drop_all(struct xdp_md *ctx) {\n    return XDP_DROP;\n}" }],
      "tables": [{
        "headers": ["Type", "Hook Point", "Use Case"],
        "rows": [
          { "Type": "XDP", "Hook Point": "NIC driver", "Use Case": "DDoS mitigation, load balancing" },
          { "Type": "TC", "Hook Point": "Traffic control", "Use Case": "Packet mangling, policy" },
          { "Type": "kprobe", "Hook Point": "Any kernel function", "Use Case": "Tracing, debugging" }
        ]
      }]
    }
  ]
}
```

---

## CLI Reference

```
usage: md2json [-h] [-o OUTPUT] [--pretty] [--compact] [--validate] [--version] input

positional arguments:
  input                 Path to markdown file (use - for stdin)

options:
  -o, --output OUTPUT   Output JSON file path (default: input.json)
  --pretty              Pretty-print JSON (default)
  --compact             Compact JSON, no indentation
  --validate            Parse and report structure without writing
  --version             Show version
```

### Examples

```bash
# basic conversion
./md2json.py my-post.md

# custom output path
./md2json.py my-post.md -o blog/posts/my-post.json

# validate structure before converting
./md2json.py my-post.md --validate

# pipe from stdin to stdout
cat draft.md | ./md2json.py - -o -

# compact for production
./md2json.py my-post.md --compact -o dist/post.json

# batch convert all posts
for f in posts/*.md; do ./md2json.py "$f"; done
```

### Validate Output

```bash
$ ./md2json.py post.md --validate
✓ Parsed: post.md
  Title:      How eBPF Changed Everything
  Slug:       ebpf-changed-everything
  Date:       2026-03-12
  Tags:       3
  Sections:   2
  Questions:  2
  Answers:    2
  Entries:    6 total
```

Warnings show for missing title, tags, or summary.

---

## Integration with bellis.tech

The md2json output is designed for **Q&A-style technical posts** with deep conversation structure. Each post's JSON output can be added as a blog entry to bellis.tech.

**Post Structure Usage**:
- `metadata.title` → blog entry title
- `metadata.date` → blog entry date
- `metadata.summary` → blog entry intro/category
- `entries` array → becomes the detailed post content

When adding to bellis.tech's `blog-entries.json`, map md2json output:

```javascript
{
  "id": metadata.slug,
  "title": metadata.title,
  "date": metadata.date,
  "category": metadata.summary || "Technical post",
  "intro": ["/* post intro or summary paragraphs */"],
  "conversation": entries.filter(e => e.type === "question" || e.type === "answer")
    // Convert Q&A entries to conversation format with role/content
}
```

Or keep the structured `entries` format if using a post renderer that understands the full md2json schema.

**Related Tools**:
- **rss_feed daemon**: Generates RSS feeds from published blog entries
- **weather_daemon**: (if in www_bellis_tech) manages environmental data display
- **blog.js**: (www_bellis_tech/html/js/blog.js) Renders blog entries with support for intro, conversation, body, and content fields

## Workflow

```
1. Write post in markdown using the format above
2. ./md2json.py post.md --validate    (check structure)
3. ./md2json.py post.md               (convert)
4. Map post.json to bellis.tech blog entry format (see Integration above)
5. Add to bellis.tech blog-entries.json or create individual blog-{slug}.json file
6. Ship it
```

---

## JSON Schema

The output JSON follows this structure:

```
{
  "metadata": {
    "title": string,
    "slug": string,
    "date": "YYYY-MM-DD",
    "author": string,
    "license": string,
    "tags": string[],
    "summary": string,
    ...extra fields pass through
  },
  "entries": [
    // section_break
    { "id": int, "type": "section_break", "title": string },

    // question
    { "id": int, "type": "question", "speaker": "muck", "text": string },

    // answer
    {
      "id": int,
      "type": "answer",
      "speaker": "claude",
      "sections": [
        { "label": string|null, "text": string }
      ],
      "code_blocks": [                    // optional
        { "language": string|null, "code": string }
      ],
      "tables": [                         // optional
        { "headers": string[], "rows": object[] }
      ]
    }
  ],
  "arc": { "description": string }        // optional
}
```

---

## License

GPL-3.0-or-later

```
md2json — Markdown to Blog JSON formatter for bellis.tech
Copyright (C) 2026 Stevie Bellis

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
GNU General Public License for more details.
```
