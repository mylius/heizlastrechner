from __future__ import annotations

from pathlib import Path

from heizlastrechner.app.factory import get_exporter_for_path
from heizlastrechner.model import CalculationParams, Project
from heizlastrechner.ports.exporter import ReportExporter


def run_from_project(
    project: Project,
    output_path: str | Path,
    *,
    theta_e_c: float = -10.3,
    include_room_pages: bool = True,
    exporter: ReportExporter | None = None,
) -> None:
    if exporter is None:
        exporter = get_exporter_for_path(output_path)
    params = CalculationParams(theta_e_c=theta_e_c)
    path = Path(output_path).resolve()
    if path.parent:
        path.parent.mkdir(parents=True, exist_ok=True)
    exporter.export(
        project,
        path,
        params,
        include_room_pages=include_room_pages,
    )
