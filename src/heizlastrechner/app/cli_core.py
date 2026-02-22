from __future__ import annotations

import argparse
import json
from pathlib import Path

from heizlastrechner.app.factory import get_importer_for_source
from heizlastrechner.model import (
    AdjacentType,
    BuildingComponent,
    ComponentType,
    Orientation,
    Project,
    Room,
    Storey,
    UsageUnit,
    parse_room_type,
)
from heizlastrechner.runner import run_from_project
from heizlastrechner.adapters.importers.xlsx import write_xlsx_template


def _parse_room(d: dict, storeys: dict[str, Storey] | None = None) -> Room:
    sh = float(d["storey_height_m"]) if "storey_height_m" in d else None
    ct = float(d["ceiling_thickness_m"]) if "ceiling_thickness_m" in d else None
    storey = None
    if storeys and d["floor"] in storeys and sh is None:
        storey = storeys[d["floor"]]
    r = Room(
        id=d["id"],
        name=d["name"],
        floor=d["floor"],
        room_width_m=float(d["room_width_m"]),
        room_length_m=float(d["room_length_m"]),
        room_type=parse_room_type(d.get("room_type") or d.get("name", "")),
        storey_height_m=sh,
        ceiling_thickness_m=ct,
        storey=storey,
        theta_i_c=float(d["theta_i_c"]) if "theta_i_c" in d else None,
        n_min_h1=float(d["n_min_h1"]) if d.get("n_min_h1") is not None else None,
        q_v_env_min_m3h=float(d["q_v_env_min_m3h"])
        if d.get("q_v_env_min_m3h") is not None
        else None,
        heating_up_allowance_w=float(d["heating_up_allowance_w"])
        if d.get("heating_up_allowance_w") is not None
        else None,
    )
    for c in d.get("components", []):
        adj = AdjacentType(c.get("adjacent", "e"))
        lh = c.get("length_height_m")
        length_height_m = None if lh is None else float(lh)
        openings_list = [
            BuildingComponent(
                orientation=Orientation.N,
                component_type=ComponentType(o["component_type"]),
                label=o.get("label", ""),
                width_m=0,
                length_height_m=0.0,
                brutto_m2=float(o.get("brutto_m2", 0)),
                abzug_m2=0.0,
                openings=[],
                adjacent=AdjacentType.EXTERNAL,
                theta_adjacent_c=float(o.get("theta_adjacent_c", -10.3)),
                f_ix=float(o["f_ix"]) if o.get("f_ix") is not None else None,
                u_value=float(o.get("u_value", 0)),
                delta_u_tb=float(o.get("delta_u_tb", 0)),
            )
            for o in c.get("openings", [])
        ]
        comp = BuildingComponent(
            orientation=Orientation(c["orientation"]),
            component_type=ComponentType(c["component_type"]),
            label=c.get("label", ""),
            width_m=float(c.get("width_m", 0)),
            length_height_m=length_height_m if length_height_m is not None else 0.0,
            brutto_m2=float(c.get("brutto_m2", 0)),
            abzug_m2=float(c.get("abzug_m2", 0)),
            openings=openings_list,
            adjacent=adj,
            theta_adjacent_c=float(c.get("theta_adjacent_c", -10.3)),
            f_ix=float(c["f_ix"]) if c.get("f_ix") is not None else None,
            u_value=float(c["u_value"]),
            delta_u_tb=float(c.get("delta_u_tb", 0)),
        )
        r.components.append(comp)
    return r


def _parse_storeys(data: list | None) -> dict[str, Storey]:
    if not data:
        return {}
    out = {}
    for s in data:
        st = Storey(
            id=s["id"],
            storey_height_m=float(s["storey_height_m"]),
            ceiling_thickness_m=float(s.get("ceiling_thickness_m", 0.2)),
            fb_theta_adjacent_c=float(s.get("fb_theta_adjacent_c", 10.0)),
            fb_u_value=float(s.get("fb_u_value", 1.60)),
            fb_f_ix=float(s.get("fb_f_ix", 0.33)),
            de_theta_adjacent_c=float(s.get("de_theta_adjacent_c", 20.0)),
            de_u_value=float(s.get("de_u_value", 0.97)),
        )
        out[st.id] = st
    return out


def _parse_project(data: dict) -> Project:
    storeys = _parse_storeys(data.get("storeys"))
    proj = Project(
        project_id=data.get("project_id", ""),
        description=data.get("description", ""),
        address=data.get("address", ""),
        storeys=storeys,
    )
    for u in data.get("usage_units", []):
        unit = UsageUnit(number=int(u["number"]), name=u["name"])
        for r in u.get("rooms", []):
            unit.rooms.append(_parse_room(r, storeys=storeys))
        proj.usage_units.append(unit)
    return proj


def run_cli() -> int:
    parser = argparse.ArgumentParser(
        description="Heizlastberechnung DIN EN 12831 – calculate and export Markdown report."
    )
    parser.add_argument(
        "--insulated",
        action="store_true",
        help="Use insulated EG floors default (6 cm Resol, U 0.3) and output exports/Heizlastberechnung-Insulated.md.",
    )
    parser.add_argument(
        "input",
        nargs="?",
        type=Path,
        help="Input JSON file with project/rooms/components. If omitted, run built-in example.",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=argparse.SUPPRESS,
        help="Output file: .md or .pdf (default: exports/Heizlastberechnung.md or ...-Insulated.md with --insulated). PDF requires pip install heizlastrechner[pdf]",
    )
    parser.add_argument(
        "--theta-e",
        type=float,
        default=-10.3,
        help="Design outdoor temperature °C (default: -10.3)",
    )
    parser.add_argument(
        "--compact",
        action="store_true",
        help="Compact report (no per-room transmission tables)",
    )
    parser.add_argument(
        "--from-gbxml",
        type=Path,
        metavar="FILE",
        help="Load project from gbXML file instead of JSON.",
    )
    parser.add_argument(
        "--from-xlsx",
        type=Path,
        metavar="FILE",
        help="Load project from Excel template (.xlsx) instead of JSON.",
    )
    parser.add_argument(
        "--write-xlsx-template",
        type=Path,
        nargs="?",
        metavar="FILE",
        const=Path("Heizlastrechner_Vorlage.xlsx"),
        help="Write Excel template and exit. Default: Heizlastrechner_Vorlage.xlsx",
    )
    args = parser.parse_args()

    if getattr(args, "output", None) is None:
        args.output = (
            Path("exports/Heizlastberechnung-Insulated.md")
            if args.insulated
            else Path("exports/Heizlastberechnung.md")
        )
    if args.insulated:
        from heizlastrechner.examples import get_example_project_insulated

        get_example_project = get_example_project_insulated
    else:
        from heizlastrechner.examples import get_example_project

    if args.write_xlsx_template is not None:
        write_xlsx_template(args.write_xlsx_template)
        print(f"Template written to {args.write_xlsx_template.resolve()}")
        return 0

    if args.from_gbxml is not None:
        if not args.from_gbxml.exists():
            raise SystemExit(f"gbXML file not found: {args.from_gbxml}")
        importer = get_importer_for_source(args.from_gbxml)
        project = importer.load(args.from_gbxml)
    elif args.from_xlsx is not None:
        if not args.from_xlsx.exists():
            raise SystemExit(f"xlsx file not found: {args.from_xlsx}")
        importer = get_importer_for_source(args.from_xlsx)
        project = importer.load(args.from_xlsx)
    elif args.input is not None and args.input.exists():
        with open(args.input, encoding="utf-8") as f:
            data = json.load(f)
        project = _parse_project(data)
    else:
        project = get_example_project()

    run_from_project(
        project,
        args.output,
        theta_e_c=args.theta_e,
        include_room_pages=not args.compact,
    )
    print(f"Report written to {args.output.resolve()}")
    return 0
