"""독립된 폴더에서 실제 명령을 매번 새 프로세스로 실행한다."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from budget_app.repository import Repository
from budget_app.service import BudgetService


class AppTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.file = self.root / "transactions.jsonl"

    def cli(self, *args, data="", error=False):
        result = subprocess.run([sys.executable, "-B", "-m", "budget_app", "--data-dir",
                                 str(self.root), *args], input=data, capture_output=True, text=True)
        self.assertEqual(result.returncode != 0, error, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        if error:
            self.assertIn("힌트", result.stderr)
        return result.stdout + result.stderr

    def sample(self):
        self.assertIn("imported=4", self.cli("import", "--from", "examples/sample.csv"))

    def test_add_update_delete(self):
        out = self.cli("add", data="2024-02-29\nexpense\nfood\n1200\n가상항목A\n데모,테스트\n")
        key = out.split("id=")[1].strip()
        self.sample()
        self.cli("update", "--id", key, "--date", "2027-01-01", "--amount", "5555", "--memo", "")
        self.assertIn("5,555", self.cli("list", "--limit", "1"))
        self.cli("delete", "--id", key)
        self.assertNotIn(key, self.cli("list"))
        self.cli("delete", "--id", key, error=True)
        self.cli("update", "--id", key, "--amount", "10", error=True)

    def test_search_budget(self):
        self.sample()
        out = self.cli("search", "--from", "2000-12-05", "--to", "2000-12-05",
                       "--type", "expense", "--category", "food", "--q", "항목", "--tag", "데모")
        self.assertIn("가상항목A", out)
        self.assertNotIn("가상항목C", out)
        self.cli("budget", "set", "--month", "2000-12", "--amount", "100")
        out = self.cli("summary", "--month", "2000-12", "--top", "1")
        for expected in ("890", "110.0%", "초과 10", "food 90"):
            self.assertIn(expected, out)
        self.assertNotIn("transport", out)
        self.assertIn("데이터 없음", self.cli("summary", "--month", "1999-12"))

    def test_categories(self):
        self.cli("category", "add", data="공부\n")
        self.assertIn("공부", self.cli("category", "list"))
        self.cli("category", "remove", "--name", "공부")
        self.sample()
        self.cli("category", "remove", "--name", "food", error=True)

    def test_csv(self):
        self.sample()
        path = str(self.root / "out.csv")
        self.cli("export", "--out", path, error=True)
        self.cli("export", "--out", path, "--from", "2000-12-05", "--to", "2000-12-05")
        with open(path, encoding="utf-8") as source:
            records = list(csv.DictReader(source))
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["tags"], "데모,테스트")
        self.assertIn("imported=2", self.cli("import", "--from", path))
        self.cli("backup")
        with zipfile.ZipFile(next(self.root.glob("*.zip"))) as archive:
            self.assertEqual(archive.read(self.file.name), self.file.read_bytes())

    def test_invalid(self):
        for data in ("2026-02-29\n", "2000-12-01\nbad\n", "2000-12-01\nexpense\nx\n",
                     "2000-12-01\nexpense\nfood\n0\n", "2000-12-01\nexpense\nfood\n-1\n"):
            self.cli("add", data=data, error=True)
        self.assertEqual(self.file.read_bytes(), b"")
        self.cli("summary", "--month", "2026-13", error=True)
        self.cli("list", "--limit", "0", error=True)
        self.cli("delete", error=True)

    def test_import_rollback_and_sort(self):
        self.sample()
        before = self.file.read_bytes()
        source = self.root / "many.csv"
        contents = "date,type,category,amount\n" + "2025-01-01,expense,food,1\n" * 1000
        source.write_text(contents + "2027-01-01,expense,food,-1\n", encoding="utf-8")
        self.cli("import", "--from", str(source), error=True)
        self.assertEqual(before, self.file.read_bytes())
        source.write_text(contents + "2027-01-01,expense,food,1\n", encoding="utf-8")
        self.cli("import", "--from", str(source))
        self.assertIn("2027-01-01", self.cli("list", "--limit", "1"))

    def test_replace_failure(self):
        self.sample()
        before = self.file.read_bytes()
        key = json.loads(before.splitlines()[0])["id"]
        with patch("budget_app.repository.os.replace", side_effect=OSError("쓰기 실패")):
            with self.assertRaises(OSError):
                BudgetService(Repository(self.root)).change(key, None)
        self.assertEqual(self.file.read_bytes(), before)

    def test_limit_stops_reading(self):
        self.sample()
        with self.file.open("a") as f:
            f.write("bad json\n")
        self.assertIn("가상항목A", self.cli("list", "--limit", "1"))
        self.cli("list", error=True)
