"""Tests for the lint plugin real implementation."""
import tempfile
from pathlib import Path
from strata_agent.plugins.lint_plugin import LintPlugin


def test_lint_clean_file():
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "good.py"
        p.write_text("import os\n\n\ndef run():\n    return os.getcwd()\n")
        result = LintPlugin().execute({"workspace": tmp})
        assert result["linted_files"] == 1
        assert result["issues"] == []


def test_lint_detects_syntax_error():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "bad.py").write_text("def broken(:\n    pass\n")
        result = LintPlugin().execute({"workspace": tmp})
        assert len(result["issues"]) == 1
        assert result["issues"][0]["severity"] == "error"


def test_lint_detects_unused_import():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "unused.py").write_text("import os\n\n\ndef run():\n    return 1\n")
        result = LintPlugin().execute({"workspace": tmp})
        assert any(i["severity"] == "warning" and "Unused import" in i["message"] for i in result["issues"])
