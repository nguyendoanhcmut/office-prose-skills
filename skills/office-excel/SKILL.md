---
name: office-excel
description: "Inspect, slice, edit, and create styled Microsoft Excel (.xlsx, .xls) workbooks locally via excel_tool.py."
---

# Office Excel

Inspect, slice, edit, and generate local Microsoft Excel (`.xlsx`, `.xls`) workbooks with [`scripts/excel_tool.py`](scripts/excel_tool.py) (`python-calamine` fast reader + `openpyxl` writer).

## 1. Tool Selection & Workbook Rules

- **Context guard when reading**: Run `info` first to check sheet names and row/column counts, then run `slice` with `--range` or `--head` (default `100` rows).
- **Single-table reports**: Use `excel_tool.py create` (auto-applies `#1F497D` title banner fill, `#2F5597` navy header fill, `#F2F5F9` zebra row fill, thin borders, frozen header row, `#,##0` / `#,##0.00` number formats, and column width auto-fit).
- **In-place cell updates, formulas, or row appends**: Use `excel_tool.py edit` (prefix formulas with `=`, e.g., `=SUM(B4:B15)`, and verify with `slice --show-formulas`).
- **Multi-sheet financial models, charts, pivot tables, or currency/percent formats (`$#,##0.00`, `0.0%`)**: Run a custom `openpyxl` script or `officecli`.
- **Cloud Google Sheets**: Use [`gsheets`](../../plugins/gsheets/skills/gsheets/SKILL.md).
- **Human-readable output filenames**: Name user-facing `.xlsx` workbooks and output folders in natural Vietnamese or English with spaces and standard capitalization (e.g., `Số liệu Bài 1 và Bài 2.xlsx`, `Quarterly Revenue.xlsx`); never use underscores (`_`) in deliverable filenames or folders, reserving ASCII `snake_case` strictly for internal scripts and build directories.

## 2. CLI Cheat Sheet (`excel_tool.py`)

Let `<tool>` be `"~/.gemini/config/skills/office-excel\scripts\excel_tool.py"`.

```text
# Inspect file size, engine, sheet names, row counts, and column counts
python <tool> info <file.xlsx> [--json]

# Slice a cell range or top N rows (--show-formulas forces openpyxl data_only=False)
python <tool> slice <file.xlsx> [--sheet <name>] [--range <A1:E20>] [--head <n>=100] [--format markdown|csv|json] [--show-formulas] [--has-header|--no-has-header]

# Create a styled .xlsx workbook from JSON or CSV file/inline string
python <tool> create <output.xlsx> [--sheet <title>=Data] [--title <banner>] [--headers <Col1,Col2>] [--data-json <json_or_path>] [--data-csv <csv_or_path>] [--has-header|--no-has-header]

# Update a 1-indexed cell value/formula or append a styled row
python <tool> edit <file.xlsx> [--sheet <name>] [--cell <C5> --value <val_or_formula>] [--append-row <json_array_or_csv>]
```

### Hard Shape: PowerShell Quoting Guard
PowerShell 5 strips unescaped double quotes when calling native executables. Prefer passing a `.json` or `.csv` file path to `--data-json` / `--data-csv`, or escape quotes in a single-quoted variable:
```powershell
$rows = '[{"Month": "Jan", "Sales": 15000}, {"Month": "Feb", "Sales": 18200}]'
python "~/.gemini/config/skills/office-excel\scripts\excel_tool.py" create "sales.xlsx" --headers "Month,Sales" --data-json ($rows.Replace('"', '\"'))
```

## 3. Verification

After creating or editing a workbook, run `info` and `slice --head 15` (plus `--show-formulas` when formulas were written) to confirm headers, row counts, and formula strings.
