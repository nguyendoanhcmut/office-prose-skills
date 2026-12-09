#!/usr/bin/env python3
"""
excel_tool.py - Fast, token-efficient Excel CLI for AI agents and automation.

Commands:
  info     Inspect sheets, dimensions, and metadata without loading full data.
  slice    Extract targeted cell ranges or head rows to Markdown, CSV, or JSON.
  create   Create styled workbooks with headers, borders, and formulas.
  edit     Safely update specific cells or append rows to existing workbooks.
"""

import argparse
import csv
import json
import os
import re
import sys
import zipfile
from typing import Any, List, Tuple

# Check for fast calamine reader
try:
    import python_calamine
    HAS_CALAMINE = True
except ImportError:
    HAS_CALAMINE = False

try:
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False


def check_dependencies(require_write: bool = False):
    """Ensure required packages are available."""
    if not HAS_OPENPYXL and not HAS_CALAMINE:
        print("Error: Neither 'openpyxl' nor 'python-calamine' is installed.", file=sys.stderr)
        print("Install at least openpyxl: pip install openpyxl", file=sys.stderr)
        sys.exit(1)
    if require_write and not HAS_OPENPYXL:
        print("Error: 'openpyxl' is required for write operations.", file=sys.stderr)
        print("Install openpyxl: pip install openpyxl", file=sys.stderr)
        sys.exit(1)


def check_file_readable(file_path: str):
    """Verify file exists and is not zero bytes."""
    if not os.path.exists(file_path):
        print(f"Error: File not found: {file_path}", file=sys.stderr)
        sys.exit(1)
    if os.path.getsize(file_path) == 0:
        print(f"Error: File is empty (0 bytes): {file_path}", file=sys.stderr)
        sys.exit(1)


def parse_cell_coordinate(coord: str) -> Tuple[int, int]:
    """Convert coordinate like 'B3' into (row, col) (1-indexed)."""
    clean_coord = coord.strip().replace("$", "")
    match = re.match(r"^([A-Za-z]+)([0-9]+)$", clean_coord)
    if not match:
        raise ValueError(f"Invalid cell coordinate: {coord}")
    col_str, row_str = match.groups()
    col = 0
    for char in col_str.upper():
        col = col * 26 + (ord(char) - ord('A') + 1)
    row = int(row_str)
    if row < 1:
        raise ValueError(f"Invalid cell coordinate (row must be >= 1): {coord}")
    return row, col


def parse_range(range_str: str) -> Tuple[int, int, int, int]:
    """Convert range like 'A1:C10' to (min_row, min_col, max_row, max_col)."""
    parts = range_str.split(":")
    if len(parts) == 1:
        r, c = parse_cell_coordinate(parts[0])
        return r, c, r, c
    elif len(parts) == 2:
        r1, c1 = parse_cell_coordinate(parts[0])
        r2, c2 = parse_cell_coordinate(parts[1])
        return min(r1, r2), min(c1, c2), max(r1, r2), max(c1, c2)
    else:
        raise ValueError(f"Invalid range specification: {range_str}")


def format_cell_value(val: Any) -> str:
    """Format cell value for display, converting integer floats to int strings."""
    if val is None:
        return ""
    if isinstance(val, float) and val.is_integer():
        return str(int(val))
    return str(val)


def try_parse_numeric(val: Any) -> Any:
    """Parse numeric string to int or float, preserving strings with leading zeros."""
    if not isinstance(val, str):
        return val
    if val.startswith("="):
        return val
    v_clean = val.strip().replace(",", "")
    if not v_clean:
        return val
    stripped_sign = v_clean[1:] if v_clean.startswith(("+", "-")) else v_clean
    if stripped_sign.startswith("0") and len(stripped_sign) > 1 and not stripped_sign.startswith("0."):
        return val
    try:
        if "." in v_clean:
            f = float(v_clean)
            return int(f) if f.is_integer() else f
        return int(v_clean)
    except ValueError:
        return val


def cmd_info(args: argparse.Namespace):
    """Display workbook metadata, sheet names, and dimensions."""
    check_dependencies()
    file_path = args.file
    check_file_readable(file_path)

    file_size_kb = os.path.getsize(file_path) / 1024.0
    sheets_info = []

    try:
        if HAS_CALAMINE:
            reader = python_calamine.CalamineWorkbook.from_path(file_path)
            for sheet_name in reader.sheet_names:
                sheet = reader.get_sheet_by_name(sheet_name)
                data = sheet.to_python()
                row_count = len(data)
                col_count = max((len(r) for r in data), default=0)
                sheets_info.append({
                    "name": sheet_name,
                    "rows": row_count,
                    "columns": col_count
                })
            engine = "python-calamine (fast)"
        else:
            wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                sheets_info.append({
                    "name": sheet_name,
                    "rows": ws.max_row or 0,
                    "columns": ws.max_column or 0
                })
            wb.close()
            engine = "openpyxl (read_only)"
    except zipfile.BadZipFile:
        print(f"Error: Invalid or corrupted Excel file (BadZipFile): {file_path}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error reading workbook: {e}", file=sys.stderr)
        sys.exit(1)

    if args.json:
        output = {
            "file": file_path,
            "size_kb": round(file_size_kb, 2),
            "engine": engine,
            "sheet_count": len(sheets_info),
            "sheets": sheets_info
        }
        print(json.dumps(output, indent=2, ensure_ascii=False))
    else:
        print(f"File: {file_path}")
        print(f"Size: {file_size_kb:.2f} KB | Engine: {engine}")
        print(f"Total Sheets: {len(sheets_info)}")
        print("\n| Sheet Name | Rows | Columns |")
        print("|---|---|---|")
        for s in sheets_info:
            print(f"| {s['name']} | {s['rows']} | {s['columns']} |")


def cmd_slice(args: argparse.Namespace):
    """Slice a range or head rows from a sheet and output as Markdown, CSV, or JSON."""
    check_dependencies()
    file_path = args.file
    check_file_readable(file_path)

    show_formulas = getattr(args, "show_formulas", False)
    if show_formulas and not HAS_OPENPYXL:
        print("Error: 'openpyxl' is required to inspect formulas with --show-formulas.", file=sys.stderr)
        sys.exit(1)

    sheet_name = args.sheet
    rows: List[List[Any]] = []

    # Fast calamine path (only when not inspecting formulas)
    use_calamine = HAS_CALAMINE and not show_formulas

    try:
        if use_calamine:
            reader = python_calamine.CalamineWorkbook.from_path(file_path)
            if not sheet_name:
                sheet_name = reader.sheet_names[0]
            elif sheet_name not in reader.sheet_names:
                print(f"Error: Sheet '{sheet_name}' not found. Available: {reader.sheet_names}", file=sys.stderr)
                sys.exit(1)

            raw_sheet = reader.get_sheet_by_name(sheet_name)
            data = raw_sheet.to_python()

            if args.range:
                try:
                    min_r, min_c, max_r, max_c = parse_range(args.range)
                except ValueError as e:
                    print(f"Error: {e}", file=sys.stderr)
                    sys.exit(1)
                for r_idx in range(min_r - 1, min(max_r, len(data))):
                    row_slice = []
                    current_row = data[r_idx]
                    for c_idx in range(min_c - 1, max_c):
                        val = current_row[c_idx] if c_idx < len(current_row) else None
                        row_slice.append(format_cell_value(val))
                    rows.append(row_slice)
            else:
                limit = args.head if args.head is not None else 100
                for r_idx in range(min(limit, len(data))):
                    current_row = data[r_idx]
                    rows.append([format_cell_value(val) for val in current_row])
        else:
            wb = openpyxl.load_workbook(file_path, read_only=True, data_only=not show_formulas)
            if not sheet_name:
                sheet_name = wb.sheetnames[0]
            elif sheet_name not in wb.sheetnames:
                print(f"Error: Sheet '{sheet_name}' not found. Available: {wb.sheetnames}", file=sys.stderr)
                wb.close()
                sys.exit(1)

            ws = wb[sheet_name]

            if args.range:
                try:
                    min_r, min_c, max_r, max_c = parse_range(args.range)
                except ValueError as e:
                    print(f"Error: {e}", file=sys.stderr)
                    wb.close()
                    sys.exit(1)
                for row in ws.iter_rows(min_row=min_r, max_row=max_r, min_col=min_c, max_col=max_c, values_only=True):
                    rows.append([format_cell_value(val) for val in row])
            else:
                limit = args.head if args.head is not None else 100
                for idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
                    if idx > limit:
                        break
                    rows.append([format_cell_value(val) for val in row])
            wb.close()
    except zipfile.BadZipFile:
        print(f"Error: Invalid or corrupted Excel file (BadZipFile): {file_path}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error reading workbook: {e}", file=sys.stderr)
        sys.exit(1)

    if not rows:
        print("Empty slice.", file=sys.stderr)
        return

    # Output formatting
    fmt = args.format.lower()
    if fmt == "csv":
        writer = csv.writer(sys.stdout, lineterminator="\n")
        for r in rows:
            writer.writerow(r)
    elif fmt == "json":
        if len(rows) > 1 and args.has_header:
            headers = rows[0]
            items = []
            for r in rows[1:]:
                item = {}
                for h_idx, h in enumerate(headers):
                    val = r[h_idx] if h_idx < len(r) else ""
                    item[str(h)] = try_parse_numeric(val)
                items.append(item)
            print(json.dumps(items, indent=2, ensure_ascii=False))
        else:
            parsed_rows = [[try_parse_numeric(c) for c in r] for r in rows]
            print(json.dumps(parsed_rows, indent=2, ensure_ascii=False))
    else:  # markdown
        col_count = max(len(r) for r in rows)
        normalized_rows = [r + [""] * (col_count - len(r)) for r in rows]

        header = normalized_rows[0]
        sep = ["---"] * col_count
        data_rows = normalized_rows[1:] if len(normalized_rows) > 1 else []

        def sanitize_md(val: Any) -> str:
            s = "" if val is None else str(val)
            s = s.replace("\r\n", "<br>").replace("\n", "<br>").replace("\r", "<br>")
            return s.replace("|", "\\|")

        lines = [
            "| " + " | ".join(sanitize_md(h) for h in header) + " |",
            "| " + " | ".join(sep) + " |"
        ]
        for r in data_rows:
            lines.append("| " + " | ".join(sanitize_md(c) for c in r) + " |")

        print(f"**Sheet: `{sheet_name}`**\n")
        print("\n".join(lines))


def cmd_create(args: argparse.Namespace):
    """Create a new formatted Excel workbook with styling."""
    check_dependencies(require_write=True)
    file_path = args.file

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = args.sheet or "Sheet1"

    data: List[List[Any]] = []
    headers: List[str] = [h.strip() for h in args.headers.split(",")] if args.headers else []

    if args.data_json:
        try:
            if os.path.exists(args.data_json):
                with open(args.data_json, "r", encoding="utf-8") as f:
                    raw = json.load(f)
            else:
                raw = json.loads(args.data_json)
        except Exception as e:
            print(f"Error: Invalid JSON data or file not found: {e}", file=sys.stderr)
            sys.exit(1)

        if isinstance(raw, list):
            if raw and isinstance(raw[0], dict):
                # Dict rows: --headers pick and order the keys.
                if not headers:
                    headers = list(raw[0].keys())
                data = [[item.get(h, "") for h in headers] for item in raw]
            elif raw and isinstance(raw[0], list):
                if args.has_header:
                    if not headers:
                        headers = [str(x) for x in raw[0]]
                    data = raw[1:]
                else:
                    data = raw

    elif args.data_csv:
        if os.path.exists(args.data_csv):
            with open(args.data_csv, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                all_rows = list(reader)
        else:
            reader = csv.reader(args.data_csv.splitlines())
            all_rows = list(reader)

        if all_rows:
            if args.has_header:
                if not headers:
                    headers = all_rows[0]
                data = all_rows[1:]
            else:
                data = all_rows

    current_row = 1

    # Optional Title Banner
    if args.title:
        max_cols = max(len(headers), max((len(r) for r in data), default=1))
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max_cols)
        title_cell = ws.cell(row=1, column=1, value=args.title)
        title_cell.font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
        title_cell.fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 28
        current_row = 3

    # Header styling
    if headers:
        thin_border = Border(
            left=Side(style='thin', color='D9D9D9'),
            right=Side(style='thin', color='D9D9D9'),
            top=Side(style='thin', color='B0B0B0'),
            bottom=Side(style='medium', color='1F497D')
        )
        for col_idx, h in enumerate(headers, start=1):
            cell = ws.cell(row=current_row, column=col_idx, value=h)
            cell.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = thin_border
        ws.row_dimensions[current_row].height = 22
        current_row += 1
        ws.freeze_panes = f"A{current_row}"

    # Data styling
    alt_fill = PatternFill(start_color="F2F5F9", end_color="F2F5F9", fill_type="solid")
    regular_border = Border(
        left=Side(style='thin', color='E0E0E0'),
        right=Side(style='thin', color='E0E0E0'),
        top=Side(style='thin', color='E0E0E0'),
        bottom=Side(style='thin', color='E0E0E0')
    )

    for r_idx, row_values in enumerate(data):
        row_num = current_row + r_idx
        for col_idx, val in enumerate(row_values, start=1):
            parsed_val = try_parse_numeric(val)
            if (
                not getattr(args, "allow_formulas", False)
                and isinstance(parsed_val, str)
                and parsed_val.startswith(("=", "+", "-", "@"))
            ):
                parsed_val = "'" + parsed_val

            cell = ws.cell(row=row_num, column=col_idx, value=parsed_val)
            cell.font = Font(name="Calibri", size=10)
            cell.border = regular_border
            if r_idx % 2 == 1:
                cell.fill = alt_fill

            # Alignment and number formatting
            if isinstance(parsed_val, (int, float)) and not isinstance(parsed_val, bool):
                cell.alignment = Alignment(horizontal="right", vertical="center")
                cell.number_format = "#,##0" if isinstance(parsed_val, int) else "#,##0.00"
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

    # Auto-adjust column widths
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col:
            # Skip title merged cell row 1 if exists
            if cell.row == 1 and args.title:
                continue
            val_str = str(cell.value or "")
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)

    os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
    wb.save(file_path)
    wb.close()
    print(f"Success: Workbook saved at {file_path}")


def cmd_edit(args: argparse.Namespace):
    """Edit cell value or append row to existing workbook."""
    check_dependencies(require_write=True)
    file_path = args.file
    check_file_readable(file_path)

    try:
        wb = openpyxl.load_workbook(file_path)
    except zipfile.BadZipFile:
        print(f"Error: Invalid or corrupted Excel file (BadZipFile): {file_path}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error opening workbook: {e}", file=sys.stderr)
        sys.exit(1)

    sheet_name = args.sheet or wb.sheetnames[0]
    if sheet_name not in wb.sheetnames:
        print(f"Error: Sheet '{sheet_name}' not found. Available: {wb.sheetnames}", file=sys.stderr)
        wb.close()
        sys.exit(1)

    ws = wb[sheet_name]

    if not args.cell and not args.append_row:
        print("Error: Specify either --cell and --value, or --append-row.", file=sys.stderr)
        wb.close()
        sys.exit(1)

    if args.cell and args.value is None:
        print("Error: --value is required when --cell is specified.", file=sys.stderr)
        wb.close()
        sys.exit(1)

    if args.value is not None and not args.cell:
        print("Error: --cell is required when --value is specified.", file=sys.stderr)
        wb.close()
        sys.exit(1)

    if args.cell and args.value is not None:
        try:
            r, c = parse_cell_coordinate(args.cell)
        except ValueError as e:
            print(f"Error: {e}", file=sys.stderr)
            wb.close()
            sys.exit(1)
        val = try_parse_numeric(args.value)
        ws.cell(row=r, column=c, value=val)
        print(f"Updated cell {args.cell} on sheet '{sheet_name}' to: {val}")

    if args.append_row:
        try:
            row_data = json.loads(args.append_row)
        except json.JSONDecodeError:
            row_data = [try_parse_numeric(x.strip()) for x in args.append_row.split(",")]

        ws.append(row_data)
        print(f"Appended row to sheet '{sheet_name}': {row_data}")

    wb.save(file_path)
    wb.close()
    print(f"Changes saved to {file_path}")


def main():
    parser = argparse.ArgumentParser(
        description="excel_tool: High-performance, token-efficient Excel CLI for AI agents."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Info Command
    p_info = subparsers.add_parser("info", help="Get workbook metadata and sheets.")
    p_info.add_argument("file", help="Path to .xlsx / .xls file")
    p_info.add_argument("--json", action="store_true", help="Output as JSON")

    # Slice Command
    p_slice = subparsers.add_parser("slice", help="Extract range or rows to Markdown/CSV/JSON.")
    p_slice.add_argument("file", help="Path to .xlsx file")
    p_slice.add_argument("--sheet", help="Sheet name (defaults to first sheet)")
    p_slice.add_argument("--range", help="Cell range, e.g., A1:D20")
    p_slice.add_argument("--head", type=int, help="Limit number of rows from top")
    p_slice.add_argument("--format", choices=["markdown", "csv", "json"], default="markdown", help="Output format")
    p_slice.add_argument("--show-formulas", action="store_true", help="Display formula strings instead of calculated values")
    p_slice.add_argument("--has-header", action=argparse.BooleanOptionalAction, default=True, help="Treat first row as header in JSON")

    # Create Command
    p_create = subparsers.add_parser("create", help="Create a styled Excel workbook.")
    p_create.add_argument("file", help="Target output file path")
    p_create.add_argument("--sheet", default="Data", help="Active sheet title")
    p_create.add_argument("--title", help="Optional banner title text")
    p_create.add_argument("--headers", help="Comma-separated header names")
    p_create.add_argument("--data-json", help="JSON string or file path containing rows")
    p_create.add_argument("--data-csv", help="CSV string or file path containing rows")
    p_create.add_argument("--has-header", action=argparse.BooleanOptionalAction, default=True, help="Input has header row")
    p_create.add_argument("--allow-formulas", action="store_true", help="Allow leading =, +, -, @ formula strings without escaping")

    # Edit Command
    p_edit = subparsers.add_parser("edit", help="Update cells or append rows.")
    p_edit.add_argument("file", help="Path to target .xlsx file")
    p_edit.add_argument("--sheet", help="Sheet name")
    p_edit.add_argument("--cell", help="Cell coordinate, e.g., B5")
    p_edit.add_argument("--value", help="New value for cell")
    p_edit.add_argument("--append-row", help="JSON array or comma-separated row to append")

    args = parser.parse_args()

    if args.command == "info":
        cmd_info(args)
    elif args.command == "slice":
        cmd_slice(args)
    elif args.command == "create":
        cmd_create(args)
    elif args.command == "edit":
        cmd_edit(args)


if __name__ == "__main__":
    main()
