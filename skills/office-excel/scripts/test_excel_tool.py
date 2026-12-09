"""Automated test suite for office-excel excel_tool.py."""

import csv
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

import openpyxl

# Paths
TOOL_SCRIPT = Path(__file__).resolve().parent / "excel_tool.py"
TMP_DIR = Path(__file__).resolve().parent / "_test_tmp"


class TestExcelTool(unittest.TestCase):
    """Test cases for Excel CLI tool."""

    @classmethod
    def setUpClass(cls):
        TMP_DIR.mkdir(parents=True, exist_ok=True)
        cls.sample_basic = TMP_DIR / "sample_basic.xlsx"
        cls.sample_multi = TMP_DIR / "sample_multi.xlsx"
        cls.sample_large = TMP_DIR / "sample_large.xlsx"
        cls.sample_formulas = TMP_DIR / "sample_formulas.xlsx"

        cls._create_sample_basic(cls.sample_basic)
        cls._create_sample_multi(cls.sample_multi)
        cls._create_sample_large(cls.sample_large)
        cls._create_sample_formulas(cls.sample_formulas)

    @classmethod
    def tearDownClass(cls):
        if TMP_DIR.exists():
            for item in TMP_DIR.glob("*"):
                try:
                    if item.is_file():
                        item.unlink()
                except Exception:
                    pass
            try:
                TMP_DIR.rmdir()
            except Exception:
                pass

    @classmethod
    def _create_sample_basic(cls, path: Path):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Sheet1"
        ws.append(["Item", "Cost", "Quantity"])
        ws.append(["Compute", 1200, 4])
        ws.append(["Storage", 450, 10])
        ws.append(["Network", 300, 2])
        wb.save(path)
        wb.close()

    @classmethod
    def _create_sample_multi(cls, path: Path):
        wb = openpyxl.Workbook()
        ws1 = wb.active
        ws1.title = "Summary"
        ws1.append(["Metric", "Value"])
        ws1.append(["Revenue", 50000])

        ws2 = wb.create_sheet(title="Details")
        ws2.append(["ID", "Name", "Score"])
        ws2.append([1, "Alpha", 95])
        ws2.append([2, "Beta", 88])

        ws3 = wb.create_sheet(title="Archive")
        ws3.append(["Log", "Timestamp"])
        ws3.append(["Init", "2026-01-01"])

        wb.save(path)
        wb.close()

    @classmethod
    def _create_sample_large(cls, path: Path):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Data"
        ws.append(["Index", "Value"])
        for i in range(1, 151):
            ws.append([i, f"Val_{i}"])
        wb.save(path)
        wb.close()

    @classmethod
    def _create_sample_formulas(cls, path: Path):
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Sheet1"
        ws.append(["Item", "Amount"])
        ws.append(["A", 100])
        ws.append(["B", 200])
        ws.append(["Total", "=SUM(B2:B3)"])
        wb.save(path)
        wb.close()

    def run_tool(self, *args) -> subprocess.CompletedProcess:
        """Helper to invoke excel_tool.py CLI."""
        cmd = [sys.executable, str(TOOL_SCRIPT)] + list(args)
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8")

    # --- CLI Basics ---

    def test_help(self):
        """Test help output contains command names."""
        res = self.run_tool("--help")
        self.assertEqual(res.returncode, 0)
        self.assertIn("excel_tool", res.stdout)
        self.assertIn("info", res.stdout)
        self.assertIn("slice", res.stdout)
        self.assertIn("create", res.stdout)
        self.assertIn("edit", res.stdout)

    # --- Info Command ---

    def test_info_text(self):
        """Verify info command outputs workbook summary and table."""
        res = self.run_tool("info", str(self.sample_basic))
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertIn("File:", res.stdout)
        self.assertIn("Total Sheets: 1", res.stdout)
        self.assertIn("Sheet1", res.stdout)
        self.assertIn("| Sheet Name | Rows | Columns |", res.stdout)

    def test_info_json(self):
        """Verify info command outputs valid JSON with required keys."""
        res = self.run_tool("info", str(self.sample_basic), "--json")
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        data = json.loads(res.stdout)
        self.assertEqual(data["sheet_count"], 1)
        self.assertIn("sheets", data)
        self.assertEqual(data["sheets"][0]["name"], "Sheet1")
        self.assertEqual(data["sheets"][0]["rows"], 4)
        self.assertEqual(data["sheets"][0]["columns"], 3)

    def test_info_multisheet(self):
        """Verify info handles multi-sheet workbooks in text and JSON."""
        res_json = self.run_tool("info", str(self.sample_multi), "--json")
        self.assertEqual(res_json.returncode, 0, msg=f"Error: {res_json.stderr}")
        data = json.loads(res_json.stdout)
        self.assertEqual(data["sheet_count"], 3)
        sheet_names = [s["name"] for s in data["sheets"]]
        self.assertEqual(sheet_names, ["Summary", "Details", "Archive"])

        res_text = self.run_tool("info", str(self.sample_multi))
        self.assertEqual(res_text.returncode, 0)
        self.assertIn("Summary", res_text.stdout)
        self.assertIn("Details", res_text.stdout)
        self.assertIn("Archive", res_text.stdout)

    # --- Slice Command ---

    def test_slice_range(self):
        """Verify slice with --range extracts exact rectangular region."""
        res = self.run_tool(
            "slice",
            str(self.sample_basic),
            "--sheet",
            "Sheet1",
            "--range",
            "A1:B2",
            "--format",
            "json",
            "--no-has-header",
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        rows = json.loads(res.stdout)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0], ["Item", "Cost"])
        self.assertEqual(rows[1], ["Compute", 1200])

    def test_slice_head(self):
        """Verify slice with --head limits row count."""
        res = self.run_tool(
            "slice",
            str(self.sample_basic),
            "--sheet",
            "Sheet1",
            "--head",
            "2",
            "--format",
            "json",
            "--no-has-header",
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        rows = json.loads(res.stdout)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0], ["Item", "Cost", "Quantity"])
        self.assertEqual(rows[1], ["Compute", 1200, 4])

    def test_slice_default_100_row_guard(self):
        """Verify slice defaults to 100 rows on larger files without --range or --head."""
        res = self.run_tool(
            "slice",
            str(self.sample_large),
            "--sheet",
            "Data",
            "--format",
            "json",
            "--no-has-header",
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        rows = json.loads(res.stdout)
        self.assertEqual(len(rows), 100)

    def test_slice_format_markdown(self):
        """Verify slice outputs Markdown table syntax."""
        res = self.run_tool(
            "slice",
            str(self.sample_basic),
            "--sheet",
            "Sheet1",
            "--head",
            "3",
            "--format",
            "markdown",
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertIn("**Sheet: `Sheet1`**", res.stdout)
        self.assertIn("| Item | Cost | Quantity |", res.stdout)
        self.assertIn("| --- | --- | --- |", res.stdout)
        self.assertIn("Compute", res.stdout)

    def test_slice_format_csv(self):
        """Verify slice outputs valid CSV format."""
        res = self.run_tool(
            "slice",
            str(self.sample_basic),
            "--sheet",
            "Sheet1",
            "--head",
            "3",
            "--format",
            "csv",
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        lines = list(csv.reader(res.stdout.strip().splitlines()))
        self.assertEqual(len(lines), 3)
        self.assertEqual(lines[0], ["Item", "Cost", "Quantity"])
        self.assertEqual(lines[1], ["Compute", "1200", "4"])

    def test_slice_format_json_with_header(self):
        """Verify slice outputs list of dicts when headers are present."""
        res = self.run_tool(
            "slice",
            str(self.sample_basic),
            "--sheet",
            "Sheet1",
            "--head",
            "3",
            "--format",
            "json",
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        items = json.loads(res.stdout)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["Item"], "Compute")
        self.assertEqual(items[0]["Cost"], 1200)

    def test_slice_show_formulas(self):
        """Verify --show-formulas retrieves raw formula string."""
        res = self.run_tool(
            "slice",
            str(self.sample_formulas),
            "--sheet",
            "Sheet1",
            "--show-formulas",
            "--range",
            "A4:B4",
            "--format",
            "json",
            "--no-has-header",
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        rows = json.loads(res.stdout)
        self.assertEqual(rows[0][0], "Total")
        self.assertEqual(rows[0][1], "=SUM(B2:B3)")

    # --- Create Command ---

    def test_create_data_json_dict(self):
        """Verify create generates workbook from JSON dict array."""
        out_file = TMP_DIR / "created_dict.xlsx"
        data_payload = '[{"Item": "Compute", "Cost": 1200}, {"Item": "Storage", "Cost": 450}]'
        res = self.run_tool(
            "create",
            str(out_file),
            "--sheet",
            "Budget",
            "--data-json",
            data_payload,
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertTrue(out_file.is_file())

        wb = openpyxl.load_workbook(out_file)
        self.assertIn("Budget", wb.sheetnames)
        ws = wb["Budget"]
        self.assertEqual(ws.cell(row=1, column=1).value, "Item")
        self.assertEqual(ws.cell(row=1, column=2).value, "Cost")
        self.assertEqual(ws.cell(row=2, column=1).value, "Compute")
        self.assertEqual(ws.cell(row=2, column=2).value, 1200)
        wb.close()

    def test_create_with_headers_and_title(self):
        """Verify create adds styled title banner and custom headers."""
        out_file = TMP_DIR / "created_title.xlsx"
        data_payload = '[["Jan", 15000], ["Feb", 18200]]'
        res = self.run_tool(
            "create",
            str(out_file),
            "--title",
            "Q1 Performance",
            "--headers",
            "Month,Sales",
            "--data-json",
            data_payload,
            "--no-has-header",
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")
        self.assertTrue(out_file.is_file())

        wb = openpyxl.load_workbook(out_file)
        ws = wb.active
        self.assertEqual(ws.cell(row=1, column=1).value, "Q1 Performance")
        self.assertEqual(ws.cell(row=3, column=1).value, "Month")
        self.assertEqual(ws.cell(row=3, column=2).value, "Sales")
        self.assertEqual(ws.cell(row=4, column=1).value, "Jan")
        self.assertEqual(ws.cell(row=4, column=2).value, 15000)
        wb.close()

    def test_create_no_has_header(self):
        """Verify --no-has-header preserves the first row as data."""
        out_file = TMP_DIR / "created_no_header.xlsx"
        data_payload = '[[10, 20], [30, 40]]'
        res = self.run_tool(
            "create",
            str(out_file),
            "--data-json",
            data_payload,
            "--no-has-header",
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")

        wb = openpyxl.load_workbook(out_file)
        ws = wb.active
        self.assertEqual(ws.cell(row=1, column=1).value, 10)
        self.assertEqual(ws.cell(row=1, column=2).value, 20)
        self.assertEqual(ws.cell(row=2, column=1).value, 30)
        self.assertEqual(ws.cell(row=2, column=2).value, 40)
        wb.close()

    # --- Edit Command ---

    def test_edit_cell_value(self):
        """Verify editing cell value updates targeted cell."""
        edit_file = TMP_DIR / "edit_cell.xlsx"
        self._create_sample_basic(edit_file)

        res = self.run_tool(
            "edit",
            str(edit_file),
            "--sheet",
            "Sheet1",
            "--cell",
            "B2",
            "--value",
            "1350",
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")

        wb = openpyxl.load_workbook(edit_file)
        ws = wb["Sheet1"]
        self.assertEqual(ws["B2"].value, 1350)
        wb.close()

    def test_edit_append_row_json(self):
        """Verify appending row via JSON array."""
        edit_file = TMP_DIR / "edit_append_json.xlsx"
        self._create_sample_basic(edit_file)

        res = self.run_tool(
            "edit",
            str(edit_file),
            "--sheet",
            "Sheet1",
            "--append-row",
            '["Backup", 150, 1]',
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")

        wb = openpyxl.load_workbook(edit_file)
        ws = wb["Sheet1"]
        self.assertEqual(ws.cell(row=5, column=1).value, "Backup")
        self.assertEqual(ws.cell(row=5, column=2).value, 150)
        self.assertEqual(ws.cell(row=5, column=3).value, 1)
        wb.close()

    def test_edit_append_row_csv(self):
        """Verify appending row via comma-separated string."""
        edit_file = TMP_DIR / "edit_append_csv.xlsx"
        self._create_sample_basic(edit_file)

        res = self.run_tool(
            "edit",
            str(edit_file),
            "--sheet",
            "Sheet1",
            "--append-row",
            "Security, 600, 3",
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")

        wb = openpyxl.load_workbook(edit_file)
        ws = wb["Sheet1"]
        self.assertEqual(ws.cell(row=5, column=1).value, "Security")
        self.assertEqual(ws.cell(row=5, column=2).value, 600)
        self.assertEqual(ws.cell(row=5, column=3).value, 3)
        wb.close()

    def test_edit_formula_behavior(self):
        """Verify edit sets formula cell when value starts with '='."""
        formula_file = TMP_DIR / "edit_formula.xlsx"
        self._create_sample_basic(formula_file)

        # Set formula in cell B5
        res = self.run_tool(
            "edit",
            str(formula_file),
            "--sheet",
            "Sheet1",
            "--cell",
            "B5",
            "--value",
            "=SUM(B2:B4)",
        )
        self.assertEqual(res.returncode, 0, msg=f"Error: {res.stderr}")

        # Check raw workbook cell is formula type
        wb = openpyxl.load_workbook(formula_file, data_only=False)
        ws = wb["Sheet1"]
        self.assertEqual(ws["B5"].value, "=SUM(B2:B4)")
        self.assertEqual(ws["B5"].data_type, "f")
        wb.close()

        # Check slice with --show-formulas reads it back
        res_slice = self.run_tool(
            "slice",
            str(formula_file),
            "--sheet",
            "Sheet1",
            "--show-formulas",
            "--range",
            "B5",
            "--format",
            "json",
            "--no-has-header",
        )
        self.assertEqual(res_slice.returncode, 0, msg=f"Error: {res_slice.stderr}")
        rows = json.loads(res_slice.stdout)
        self.assertEqual(rows[0][0], "=SUM(B2:B4)")

    # --- CLI Error Handling ---

    def test_error_missing_file(self):
        """Verify missing file triggers error and non-zero exit code."""
        res_info = self.run_tool("info", "missing_file_xyz123.xlsx")
        self.assertNotEqual(res_info.returncode, 0)
        self.assertIn("Error:", res_info.stderr)

        res_slice = self.run_tool("slice", "missing_file_xyz123.xlsx")
        self.assertNotEqual(res_slice.returncode, 0)
        self.assertIn("Error:", res_slice.stderr)

        res_edit = self.run_tool(
            "edit",
            "missing_file_xyz123.xlsx",
            "--cell",
            "A1",
            "--value",
            "test",
        )
        self.assertNotEqual(res_edit.returncode, 0)
        self.assertIn("Error:", res_edit.stderr)

    def test_error_bad_range(self):
        """Verify invalid ranges return error and non-zero exit code."""
        res_bad1 = self.run_tool(
            "slice",
            str(self.sample_basic),
            "--range",
            "INVALID_RANGE",
        )
        self.assertNotEqual(res_bad1.returncode, 0)
        self.assertIn("Error:", res_bad1.stderr)

        res_bad2 = self.run_tool(
            "slice",
            str(self.sample_basic),
            "--range",
            "A0:B5",
        )
        self.assertNotEqual(res_bad2.returncode, 0)
        self.assertIn("Error:", res_bad2.stderr)

        res_bad3 = self.run_tool(
            "slice",
            str(self.sample_basic),
            "--range",
            "A1:B2:C3",
        )
        self.assertNotEqual(res_bad3.returncode, 0)
        self.assertIn("Error:", res_bad3.stderr)

    def test_error_missing_sheet(self):
        """Verify querying nonexistent sheet returns error."""
        res = self.run_tool(
            "slice",
            str(self.sample_basic),
            "--sheet",
            "NoSuchSheet",
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Error:", res.stderr)

    def test_error_edit_validation(self):
        """Verify edit without proper action returns error."""
        res_no_action = self.run_tool("edit", str(self.sample_basic))
        self.assertNotEqual(res_no_action.returncode, 0)
        self.assertIn("Error:", res_no_action.stderr)

        res_cell_no_val = self.run_tool(
            "edit",
            str(self.sample_basic),
            "--cell",
            "B2",
        )
        self.assertNotEqual(res_cell_no_val.returncode, 0)
        self.assertIn("Error:", res_cell_no_val.stderr)


if __name__ == "__main__":
    unittest.main()
