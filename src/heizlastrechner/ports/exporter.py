from __future__ import annotations

from pathlib import Path
from typing import Protocol

from heizlastrechner.model import CalculationParams, Project


class ReportExporter(Protocol):
    def export(
        self,
        project: Project,
        output_path: Path | str,
        params: CalculationParams,
        *,
        include_room_pages: bool = True,
    ) -> None: ...
