import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from audit import load_inventory, reconcile, write_report

ROOT = Path(__file__).resolve().parent


class AuditTest(unittest.TestCase):
    def test_two_example_csvs_cover_all_categories(self):
        rows = reconcile(load_inventory(ROOT / "registro.csv"), load_inventory(ROOT / "observado.csv"))
        self.assertEqual([(r["asset_id"], r["result"]) for r in rows], [
            ("LAB-01", "match"), ("LAB-02", "hostname_difference"),
            ("LAB-03", "registry_only"), ("LAB-04", "observed_only"), ("LAB-05", "duplicate_id"),
        ])
        self.assertEqual((rows[1]["registry_hostname"], rows[1]["observed_hostname"]), ("DEMO-B", "DEMO-B2"))
        self.assertEqual((rows[4]["registry_rows"], rows[4]["observed_rows"]), (1, 2))

    def load_text(self, value):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data.csv"
            path.write_text(value, encoding="utf-8")
            return load_inventory(path)

    def test_normalizes_header_id_and_spaces(self):
        self.assertEqual(self.load_text("\ufeff Inventory_ID , HOSTNAME \n lab-10 , DEMO-Z \n"), {"LAB-10": ["DEMO-Z"]})

    def test_rejects_missing_and_ambiguous_id_headers(self):
        for header in ["id,hostname", "asset_id,inventory_id,hostname", "asset_id,hostname,hostname"]:
            with self.subTest(header=header), self.assertRaisesRegex(ValueError, "expected exactly one"):
                self.load_text(header + "\n")

    def test_rejects_blank_id_and_irregular_rows(self):
        for row, error in [(",DEMO-A", "must not be blank"), ("LAB-01", "number of columns")]:
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, error):
                self.load_text("asset_id,hostname\n" + row + "\n")

    def test_duplicate_on_registry_side_has_priority(self):
        rows = reconcile({"A": ["X", "Y"]}, {})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["result"], "duplicate_id")
        self.assertEqual(rows[0]["observed_rows"], 0)

    def test_cli_writes_report_and_protects_inputs(self):
        command = [sys.executable, str(ROOT / "audit.py"), str(ROOT / "registro.csv"), str(ROOT / "observado.csv")]
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "report.csv"
            ok = subprocess.run(command + ["-o", str(output)], capture_output=True, text=True)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertIn("1 coincide(n) · 4 por revisar", ok.stdout)
            with output.open(encoding="utf-8", newline="") as report:
                self.assertEqual(len(list(csv.DictReader(report))), 5)
            blocked = subprocess.run(command + ["-o", str(ROOT / "registro.csv")], capture_output=True, text=True)
            self.assertEqual(blocked.returncode, 2)
            self.assertIn("must not overwrite", blocked.stderr)

    def test_report_neutralizes_spreadsheet_formulas(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "report.csv"
            write_report(output, reconcile({"=1+2": ["@DEMO"]}, {}))
            with output.open(encoding="utf-8", newline="") as report:
                row = next(csv.DictReader(report))
            self.assertEqual(row["asset_id"], "'=1+2")
            self.assertEqual(row["registry_hostname"], "'@DEMO")


if __name__ == "__main__":
    unittest.main()
