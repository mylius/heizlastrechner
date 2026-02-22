from __future__ import annotations

from pathlib import Path

from heizlastrechner.adapters.exporters.markdown import MarkdownExporter
from heizlastrechner.adapters.exporters.pdf import PdfExporter
from heizlastrechner.adapters.importers.gbxml import GbxmlImporter
from heizlastrechner.adapters.importers.xlsx import XlsxImporter
from heizlastrechner.ports.exporter import ReportExporter
from heizlastrechner.ports.importer import ProjectImporter


def get_importer_for_source(source: str | Path) -> ProjectImporter:
    path = Path(source) if isinstance(source, str) else source
    suffix = path.suffix.lower()
    if suffix == ".gbxml" or (suffix == ".xml" and "gbxml" in path.name.lower()):
        return GbxmlImporter()
    if suffix in (".xlsx", ".xls"):
        return XlsxImporter()
    raise ValueError(f"No importer for source: {source}")


def get_exporter_for_path(output_path: str | Path) -> ReportExporter:
    path = Path(output_path)
    if path.suffix.lower() == ".pdf":
        return PdfExporter()
    return MarkdownExporter()
