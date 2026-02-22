from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def test_cli_help() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "heizlastrechner.cli", "--help"],
        capture_output=True,
        text=True,
        cwd=Path(__file__).resolve().parent.parent,
        env={
            **__import__("os").environ,
            "PYTHONPATH": str(Path(__file__).resolve().parent.parent / "src"),
        },
    )
    assert result.returncode == 0
    assert "Heizlastberechnung" in result.stdout


def test_cli_default_output_to_exports(tmp_path: Path) -> None:
    env = {
        **__import__("os").environ,
        "PYTHONPATH": str(Path(__file__).resolve().parent.parent / "src"),
    }
    result = subprocess.run(
        [sys.executable, "-m", "heizlastrechner.cli", "-o", str(tmp_path / "out.md")],
        capture_output=True,
        text=True,
        cwd=Path(__file__).resolve().parent.parent,
        env=env,
    )
    assert result.returncode == 0
    assert (tmp_path / "out.md").exists()
    content = (tmp_path / "out.md").read_text()
    assert "RAUMHEIZLAST" in content
    assert "Normheizlast" in content or "Zonenübersicht" in content
