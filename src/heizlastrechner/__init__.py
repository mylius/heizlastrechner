"""
Heizlastrechner – Heating load calculation according to DIN EN 12831.

Computes room and building heating loads (transmission and ventilation)
and can export results to Markdown reports in the style of official
Heizlastberechnung (e.g. TGAHeizlast) output.
"""

from .model import (
    Orientation,
    ComponentType,
    AdjacentType,
    RoomType,
    BuildingComponent,
    Storey,
    Room,
    UsageUnit,
    Project,
    CalculationParams,
    DEFAULT_THETA_I_BY_ROOM_TYPE,
    default_theta_i_for_room_type,
    DEFAULT_N_MIN_BY_ROOM_TYPE,
    default_n_min_for_room_type,
    parse_room_type,
)
from .calc import (
    compute_component_transmission,
    compute_room_transmission,
    compute_room_ventilation_loss,
    compute_room_heating_load,
    compute_usage_unit_totals,
)
from heizlastrechner.adapters.exporters.markdown import (
    build_report_md,
    run_calculation_and_report,
)
from heizlastrechner.adapters.importers.gbxml import load_project_gbxml
from heizlastrechner.adapters.importers.xlsx import load_project_xlsx, write_xlsx_template
from .components import (
    Component,
    AfAltbau,
    AfModern,
    AfPassivhaus,
    AwAltbau,
    AwModern,
    AwWsvo1977,
    BaAltbau,
    BaModern,
    DachAltbau,
    DachModern,
    DachSparrendaemmung,
    DfAltbau,
    DfModern,
    HaustuerAltbau,
    HaustuerModern,
    HaustuerPassivhaus,
    HtwGedaemmt,
    Iw,
    Innentuer,
    InnentuerGedaemmt,
    create_component,
    list_components,
)

__all__ = [
    "Orientation",
    "ComponentType",
    "AdjacentType",
    "RoomType",
    "BuildingComponent",
    "Storey",
    "Room",
    "UsageUnit",
    "Project",
    "CalculationParams",
    "DEFAULT_THETA_I_BY_ROOM_TYPE",
    "default_theta_i_for_room_type",
    "DEFAULT_N_MIN_BY_ROOM_TYPE",
    "default_n_min_for_room_type",
    "parse_room_type",
    "compute_component_transmission",
    "compute_room_transmission",
    "compute_room_ventilation_loss",
    "compute_room_heating_load",
    "compute_usage_unit_totals",
    "build_report_md",
    "run_calculation_and_report",
    "load_project_gbxml",
    "load_project_xlsx",
    "write_xlsx_template",
    "Component",
    "AfAltbau",
    "AfModern",
    "AfPassivhaus",
    "AwAltbau",
    "AwModern",
    "AwWsvo1977",
    "BaAltbau",
    "BaModern",
    "DachAltbau",
    "DachModern",
    "DachSparrendaemmung",
    "DfAltbau",
    "DfModern",
    "HaustuerAltbau",
    "HaustuerModern",
    "HaustuerPassivhaus",
    "HtwGedaemmt",
    "Iw",
    "Innentuer",
    "InnentuerGedaemmt",
    "create_component",
    "list_components",
]

__version__ = "0.1.0"
