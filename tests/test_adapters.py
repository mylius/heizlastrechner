from __future__ import annotations

from pathlib import Path

from heizlastrechner.adapters.exporters.markdown import MarkdownExporter
from heizlastrechner.adapters.importers.gbxml import GbxmlImporter
from heizlastrechner.model import CalculationParams


def test_markdown_exporter_satisfies_port(tmp_path: Path) -> None:
    from heizlastrechner.examples import get_example_project

    project = get_example_project()
    params = CalculationParams(theta_e_c=-10.3)
    exporter = MarkdownExporter()
    out = tmp_path / "report.md"
    exporter.export(project, out, params, include_room_pages=False)
    assert out.exists()
    assert "RAUMHEIZLAST" in out.read_text()


def test_gbxml_importer_satisfies_port() -> None:
    importer = GbxmlImporter()
    assert hasattr(importer, "load")
    assert callable(importer.load)
