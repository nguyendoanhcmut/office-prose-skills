# CLI Reference (`pptx_tool.py` & `officecli`)

Let `<tool>` be `"~/.gemini/config/skills/office-powerpoint\scripts\pptx_tool.py"`.

## `pptx_tool.py` Commands

```text
# Whole-deck templates & Vision contact sheet (ALL_TEMPLATES_GALLERY.png + montages)
python <tool> templates list|info <id>|gallery [--json]

# Native slide-element components (process_flow, comparison_grid, table, chart_data, figure_split, agenda_section, cover, narrative_closing)
python <tool> components list|gallery [--category <cat>] [--json]
python <tool> components add <pack.pptx> --category <cat> [--slides 1,3,5] [--id <slug>] [--json]
python <tool> components graft <target.pptx> --component <id> [--out <out.pptx>] [--font Arial] [--json]

# Inspect, deep-inspect (comments, groups, AlternateContent, media contact sheet), read, audit & build
python <tool> info <deck.pptx> [--json]
python <tool> inspect-deep <deck.pptx> [--media-sheet <out.png>] [--json]
python <tool> read <deck.pptx> [--slides <1-5,8>] [--max-slides <n>=20] [--no-notes] [--format markdown|json] [--out <file>]
python <tool> build-from-template <out.pptx> [--template <id_or_pptx>=hcmut-minimal-canva] [--from-json <spec.json>] [--from-md <spec.md>]  # alias: clone-template
python <tool> create <out.pptx> [--from-json <spec.json>] [--from-md <spec.md>]
python <tool> template-audit <ref.pdf_or_pptx> [--extract-images <dir>] [--format markdown|json] [--out <report.md>]
python <tool> font-sync [--fonts "Cabin,Arial"] [--from-file <ref.pdf_or_pptx>] [--json]
python <tool> pandoc <in.md> <out.pptx> [--template <id_or_pptx>] [--slide-level <n>=2]
python <tool> validate <deck.pptx>
python <tool> render <deck.pptx> [--pdf <out.pdf>] [--out-dir <png_dir>] [--dpi <n>=150] [--slides <1..5>] [--json]
```

## `officecli` Atomic Shape, Image & OpenXML Edits

Run `officecli help pptx` for the full element schema.

```text
officecli open <deck.pptx>                       # Optional resident mode; always `save`/`close` before external reads
officecli get <deck.pptx> "/slide[1]" --json
officecli query <deck.pptx> "shape[bold=true]"
officecli add <deck.pptx> "/slide[1]" --type shape --prop text="Note" --prop x="1cm" --prop y="2cm"
officecli set <deck.pptx> "/slide[1]/shape[1]" --prop text="Updated Title"
officecli move <deck.pptx> "/slide[1]/shape[2]" --to "/slide[1]"
officecli swap <deck.pptx> "/slide[15]/shape[1]" "/slide[15]/shape[2]"
officecli remove <deck.pptx> "/slide[3]/shape[2]"
officecli add-part <deck.pptx> "/slide[1]" ...   # + raw-set for custom OpenXML
officecli batch <deck.pptx> --commands '[{"command":"set","path":"/slide[2]/shape[1]","props":{"text":"New Header"}}]'
officecli save <deck.pptx> && officecli close <deck.pptx>
```
