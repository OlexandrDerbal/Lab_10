"""Ізольовані приклади. Очікувані падіння не входять у робочий набір."""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

CODE = """
def discount(price, percent):
    return price * (100 + percent) / 100  # навмисний дефект


def classify_grade(grade):
    if grade >= 90:
        return "excellent"
    if grade >= 60:
        return "passed"
    return "failed"
"""

TESTS = """
import random
import pytest
from probe import discount, classify_grade

def test_weak():
    discount(100, 10)

def test_strong():
    assert discount(100, 10) == pytest.approx(90)

def test_two():
    assert classify_grade(95) == "excellent"
    assert classify_grade(70) == "passed"

def test_third():
    assert classify_grade(50) == "failed"

@pytest.mark.parametrize("attempt", range(30))
def test_random_bad(attempt):
    assert random.randint(1, 2) == 1

@pytest.mark.parametrize("attempt", range(30))
def test_fixed(attempt, monkeypatch):
    monkeypatch.setattr(random, "randint", lambda a, b: a)
    assert random.randint(1, 2) == 1
"""


def main():
    with TemporaryDirectory() as work:
        folder = Path(work)
        module = folder / "probe.py"
        module.write_text(CODE, encoding="utf-8")
        (folder / "test_probe.py").write_text(TESTS, encoding="utf-8")

        def check(pattern, expected):
            args = [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "--tb=no",
                "-k",
                pattern,
                "--cov=probe",
                "--cov-branch",
                "--cov-report=json:probe.json",
            ]
            result = subprocess.run(args, cwd=folder, capture_output=True, text=True)
            if result.returncode not in expected:
                raise RuntimeError(result.stdout + result.stderr)
            print(pattern, result.stdout.strip().splitlines()[-1])
            return json.loads((folder / "probe.json").read_text())["totals"]

        for name, codes in [
            ("weak or two or third", (0,)),
            ("strong or two or third", (1,)),
            ("two", (0,)),
            ("two or third", (0,)),
        ]:
            stats = check(name, codes)
            print(
                "  Рядки",
                stats["covered_lines"],
                "/",
                stats["num_statements"],
                "| Гілки",
                stats["covered_branches"],
                "/",
                stats["num_branches"],
            )
        module.write_text(
            CODE.replace("100 + percent", "100 - percent") + "\n# Виправлено\n", encoding="utf-8"
        )
        check("strong", (0,))
        check("random_bad", (0, 1))
        check("fixed", (0,))


if __name__ == "__main__":
    main()
