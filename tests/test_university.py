import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "university.json"


def run_cli(*arguments):
    return subprocess.run(
        [sys.executable, "-m", "university", *map(str, arguments)],
        cwd=ROOT, capture_output=True, encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )


class UniversityCliTest(unittest.TestCase):
    def test_show_all(self):
        result = run_cli("show", EXAMPLE)
        self.assertEqual(result.returncode, 0, result.stderr)
        for item in ("Сотрудников: 4", "Кафедра информационных систем", "Декан: Ольга Соколова",
                     "P-01", "36 ч", "Математические модели ИС", "Ирина Белова, Никита Волков"):
            self.assertIn(item, result.stdout)

    def test_assign_and_reload_then_reject_duplicate(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "university.json"
            result = run_cli("assign", EXAMPLE, "1003", "P-01", "18", "--output", output)
            self.assertEqual(result.returncode, 0, result.stderr)
            reloaded = run_cli("show", output, "--section", "projects")
            self.assertEqual(reloaded.returncode, 0, reloaded.stderr)
            self.assertIn("Максим Орлов — 18 ч", reloaded.stdout)
            previous = output.read_bytes()
            result = run_cli("assign", output, "1003", "P-01", "9", "--output", output)
            self.assertEqual(result.returncode, 2)
            self.assertIn("уже участвует", result.stderr)
            self.assertEqual(output.read_bytes(), previous)

    def test_assign_rejects_non_researcher_unknown_project_and_nonpositive_hours(self):
        for researcher, project, hours, error in (
            (1001, "P-01", 18, "не является научным сотрудником"),
            (1003, "P-99", 18, "Проект P-99 не найден"),
            (1003, "P-01", 0, "Часы участия должны быть положительными"),
        ):
            with self.subTest(error=error), tempfile.TemporaryDirectory() as folder:
                output = Path(folder) / "missing.json"
                result = run_cli("assign", EXAMPLE, researcher, project, hours, "--output", output)
                self.assertEqual(result.returncode, 2)
                self.assertIn(error, result.stderr)
                self.assertFalse(output.exists())

    def test_invalid_input_rejected_before_display(self):
        changes = {
            "Код сотрудника 1001 повторяется": lambda d: d["employees"].append(d["employees"][0]),
            "Код курса 201 повторяется": lambda d: d["courses"].append(d["courses"][0]),
            "Декан 9999 не найден": lambda d: d["faculties"][0].update(dean=9999),
            "нужна хотя бы одна кафедра": lambda d: d["employees"][1].update(institutes=[]),
            "дата окончания раньше даты начала": lambda d: d["projects"][0].update(end="2026-01-01"),
            "нужен хотя бы один преподаватель": lambda d: d["courses"][0].update(lecturers=[]),
        }
        for error, change in changes.items():
            with self.subTest(error=error), tempfile.TemporaryDirectory() as folder:
                source = Path(folder) / "bad.json"
                data = json.loads(EXAMPLE.read_text(encoding="utf-8"))
                change(data)
                source.write_text(json.dumps(data), encoding="utf-8")
                result = run_cli("show", source)
                self.assertEqual(result.returncode, 2)
                self.assertIn(error, result.stderr)
                self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
