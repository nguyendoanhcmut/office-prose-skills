# Office & Prose Agent Skills

A curated collection of local-first Microsoft Office / PDF document engineering skills and a bilingual (EN/VI) prose drafting & anti-slop polishing skill for AI coding agents (Antigravity, Claude Code, Codex, Gemini CLI).

## Included Skills

| Skill | Description |
| :--- | :--- |
| [`skills/office-word`](skills/office-word/SKILL.md) | Inspect, read, edit, and create Microsoft Word (`.docx`) documents locally via `word_tool.py`. |
| [`skills/office-excel`](skills/office-excel/SKILL.md) | Inspect, slice, edit, and create styled Microsoft Excel (`.xlsx`, `.xls`) workbooks locally via `excel_tool.py`. |
| [`skills/office-powerpoint`](skills/office-powerpoint/SKILL.md) | Inspect, validate, render, and create 16:9 PowerPoint (`.pptx`) decks via templates, Pandoc, or `pptx_tool.py`. |
| [`skills/office-pdf`](skills/office-pdf/SKILL.md) | Inspect, read, render, split, merge, watermark, and compile PDFs via `pdf_tool.py` / Typst. |
| [`skills/prose`](skills/prose/SKILL.md) | Draft, compose, and polish natural English or Vietnamese prose (chat, essays/reports, Stage 6 academic papers) with `prose_verify.py` verification. |

## Quick Install

Copy the folders under `skills/` into your agent's global skills directory (for example `~/.gemini/config/skills/` for Antigravity or `~/.claude/skills/` for Claude Code):

```bash
cp -r skills/* ~/.gemini/config/skills/
```

On Windows PowerShell:

```powershell
Copy-Item -Recurse -Force .\skills\* "$HOME\.gemini\config\skills\"
```

## Notes

- Rendered preview images (`office-powerpoint/templates/previews/`) are omitted to keep the repository lightweight; all `.pptx` templates and scripts are included.
- `skills/prose/scripts/prose_verify.py` provides automated `lint`, `telemetry`, `candidates`, and `diff` checks for claim preservation and AI-slop reduction.
