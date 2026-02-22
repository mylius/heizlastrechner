"""
Built-in example with insulated EG floors (6 cm Resol, U ≈ 0.3).

Same as default.get_example_project() but EG storey default FB (Kellerdecke)
uses U = 0.3 and f_ix = 0. Used by CLI with --insulated when run without input.
"""

from __future__ import annotations

from heizlastrechner.model import Project

from heizlastrechner.examples.default import get_example_project


def get_example_project_insulated() -> Project:
    """Example project with insulated EG floors: Kellerdecke U ≈ 0.3 (6 cm Resol)."""
    project = get_example_project()
    if "EG" in project.storeys:
        project.storeys["EG"].fb_u_value = 0.3
    return project
