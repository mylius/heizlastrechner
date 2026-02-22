from __future__ import annotations

from pathlib import Path
from typing import Any

from heizlastrechner.components import list_components_full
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


def _cell(ws: Any, row: int, col: int) -> Any:
    return ws.cell(row=row, column=col)


def _val(ws: Any, row: int, col: int, default: Any = None) -> Any:
    c = _cell(ws, row, col)
    if c.value is None or (isinstance(c.value, str) and not c.value.strip()):
        return default
    return c.value


def _float_val(ws: Any, row: int, col: int, default: float | None = None) -> float | None:
    v = _val(ws, row, col)
    if v is None:
        return default
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def write_xlsx_template(path: Path | str) -> None:
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font
        from openpyxl.worksheet.datavalidation import DataValidation
    except ImportError as e:
        raise ImportError(
            "xlsx support requires openpyxl; install with: pip install heizlastrechner[xlsx]"
        ) from e
    wb = Workbook()
    wb.remove(wb.active)
    bold = Font(bold=True)
    project_headers = ["project_id", "description", "address"]
    ws_p = wb.create_sheet("Project", 0)
    for c, h in enumerate(project_headers, 1):
        _cell(ws_p, 1, c).value = h
        _cell(ws_p, 1, c).font = bold
    _cell(ws_p, 2, 1).value = "Beispiel"
    _cell(ws_p, 2, 2).value = "Heizlastberechnung"
    storey_headers = [
        "id",
        "storey_height_m",
        "ceiling_thickness_m",
        "fb_theta_adjacent_c",
        "fb_u_value",
        "fb_f_ix",
        "de_theta_adjacent_c",
        "de_u_value",
    ]
    ws_s = wb.create_sheet("Storeys", 1)
    for c, h in enumerate(storey_headers, 1):
        _cell(ws_s, 1, c).value = h
        _cell(ws_s, 1, c).font = bold
    _cell(ws_s, 2, 1).value = "EG"
    _cell(ws_s, 2, 2).value = 2.58
    _cell(ws_s, 2, 3).value = 0.2
    _cell(ws_s, 2, 4).value = 10
    _cell(ws_s, 2, 5).value = 1.6
    _cell(ws_s, 2, 6).value = 0.33
    _cell(ws_s, 2, 7).value = 20
    _cell(ws_s, 2, 8).value = 0.97
    usage_headers = ["number", "name"]
    ws_u = wb.create_sheet("UsageUnits", 2)
    for c, h in enumerate(usage_headers, 1):
        _cell(ws_u, 1, c).value = h
        _cell(ws_u, 1, c).font = bold
    _cell(ws_u, 2, 1).value = 1
    _cell(ws_u, 2, 2).value = "Wohneinheit 1"
    room_headers = [
        "id",
        "name",
        "floor",
        "room_width_m",
        "room_length_m",
        "storey_height_m",
        "ceiling_thickness_m",
        "room_type",
        "theta_i_c",
        "n_min_h1",
        "q_v_env_min_m3h",
        "heating_up_allowance_w",
        "usage_unit_number",
    ]
    ws_r = wb.create_sheet("Rooms", 3)
    for c, h in enumerate(room_headers, 1):
        _cell(ws_r, 1, c).value = h
        _cell(ws_r, 1, c).font = bold
    _cell(ws_r, 2, 1).value = "EG-R1"
    _cell(ws_r, 2, 2).value = "Wohnraum"
    _cell(ws_r, 2, 3).value = "EG"
    _cell(ws_r, 2, 4).value = 4.11
    _cell(ws_r, 2, 5).value = 6.67
    _cell(ws_r, 2, 8).value = "Wohnraum"
    _cell(ws_r, 2, 13).value = 1
    dv_floor = DataValidation(type="list", formula1="Storeys!$A$2:$A$20", allow_blank=True)
    dv_floor.add("C2:C500")
    ws_r.add_data_validation(dv_floor)
    bauteile_headers = [
        "id",
        "name",
        "component_type",
        "label",
        "u_value",
        "adjacent",
        "theta_adjacent_c",
        "f_ix",
        "delta_u_tb",
    ]
    ws_bt = wb.create_sheet("Bauteile", 4)
    for c, h in enumerate(bauteile_headers, 1):
        _cell(ws_bt, 1, c).value = h
        _cell(ws_bt, 1, c).font = bold
    for row, preset in enumerate(list_components_full(), 2):
        _cell(ws_bt, row, 1).value = preset["id"]
        _cell(ws_bt, row, 2).value = preset["name"]
        _cell(ws_bt, row, 3).value = preset["component_type"]
        _cell(ws_bt, row, 4).value = preset["label"]
        _cell(ws_bt, row, 5).value = preset["u_value"]
        _cell(ws_bt, row, 6).value = preset["adjacent"]
        _cell(ws_bt, row, 7).value = preset["theta_adjacent_c"]
        _cell(ws_bt, row, 8).value = preset["f_ix"]
        _cell(ws_bt, row, 9).value = preset["delta_u_tb"]
    ws_or = wb.create_sheet("Orientations", 5)
    _cell(ws_or, 1, 1).value = "orientation"
    _cell(ws_or, 1, 1).font = bold
    for row, orient in enumerate(["N", "S", "E", "W", "O", "H"], 2):
        _cell(ws_or, row, 1).value = orient
    comp_headers = [
        "room_id",
        "orientation",
        "component_preset",
        "brutto_m2",
        "abzug_m2",
        "width_m",
        "length_height_m",
        "label_override",
        "u_value_override",
        "f_ix_override",
        "theta_adjacent_c_override",
        "adjacent_override",
        "delta_u_tb",
        "opening_of",
    ]
    ws_c = wb.create_sheet("Components", 6)
    for c, h in enumerate(comp_headers, 1):
        _cell(ws_c, 1, c).value = h
        _cell(ws_c, 1, c).font = bold
    _cell(ws_c, 2, 1).value = "EG-R1"
    _cell(ws_c, 2, 2).value = "N"
    _cell(ws_c, 2, 3).value = "Außenwand ungedämmt (Altbau)"
    _cell(ws_c, 2, 4).value = 15.36
    _cell(ws_c, 2, 5).value = 0
    _cell(ws_c, 3, 1).value = "EG-R1"
    _cell(ws_c, 3, 2).value = "N"
    _cell(ws_c, 3, 3).value = "Außenfenster modern (2-Scheiben)"
    _cell(ws_c, 3, 4).value = 3.4
    _cell(ws_c, 3, 5).value = 0
    _cell(ws_c, 3, 14).value = "N"
    n = 500
    dv_room = DataValidation(type="list", formula1=f"Rooms!$A$2:$A${n}", allow_blank=False)
    dv_room.add(f"A2:A{n}")
    ws_c.add_data_validation(dv_room)
    dv_orient = DataValidation(type="list", formula1="Orientations!$A$2:$A$7", allow_blank=False)
    dv_orient.add(f"B2:B{n}")
    ws_c.add_data_validation(dv_orient)
    bt_count = len(list_components_full()) + 1
    dv_preset = DataValidation(
        type="list", formula1=f"Bauteile!$B$2:$B${bt_count}", allow_blank=True
    )
    dv_preset.add(f"C2:C{n}")
    ws_c.add_data_validation(dv_preset)
    dv_opening = DataValidation(type="list", formula1="Orientations!$A$2:$A$7", allow_blank=True)
    dv_opening.add(f"N2:N{n}")
    ws_c.add_data_validation(dv_opening)
    wb.save(path)


def load_project_xlsx(path: Path | str) -> Project:
    try:
        from openpyxl import load_workbook
    except ImportError as e:
        raise ImportError(
            "xlsx support requires openpyxl; install with: pip install heizlastrechner[xlsx]"
        ) from e
    wb = load_workbook(path, data_only=True)
    project_id = ""
    description = ""
    address = ""
    if "Project" in wb.sheetnames:
        ws = wb["Project"]
        project_id = str(_val(ws, 2, 1) or "").strip()
        description = str(_val(ws, 2, 2) or "").strip()
        address = str(_val(ws, 2, 3) or "").strip()
    storeys: dict[str, Storey] = {}
    if "Storeys" in wb.sheetnames:
        ws = wb["Storeys"]
        for row in range(2, ws.max_row + 1):
            sid = _val(ws, row, 1)
            if not sid:
                continue
            storeys[str(sid).strip()] = Storey(
                id=str(sid).strip(),
                storey_height_m=float(_val(ws, row, 2) or 2.5),
                ceiling_thickness_m=float(_val(ws, row, 3) or 0.2),
                fb_theta_adjacent_c=float(_val(ws, row, 4) or 10.0),
                fb_u_value=float(_val(ws, row, 5) or 1.60),
                fb_f_ix=float(_val(ws, row, 6) or 0.33),
                de_theta_adjacent_c=float(_val(ws, row, 7) or 20.0),
                de_u_value=float(_val(ws, row, 8) or 0.97),
            )
    usage_units: list[UsageUnit] = []
    if "UsageUnits" in wb.sheetnames:
        ws = wb["UsageUnits"]
        for row in range(2, ws.max_row + 1):
            num = _val(ws, row, 1)
            name = _val(ws, row, 2)
            if num is None and name is None:
                continue
            usage_units.append(
                UsageUnit(
                    number=int(num) if num is not None else len(usage_units) + 1,
                    name=str(name).strip() if name else f"Unit {len(usage_units) + 1}",
                )
            )
    if not usage_units:
        usage_units = [UsageUnit(number=1, name="Building")]
    rooms_by_id: dict[str, Room] = {}
    unit_by_number: dict[int, UsageUnit] = {u.number: u for u in usage_units}
    if "Rooms" in wb.sheetnames:
        ws = wb["Rooms"]
        for row in range(2, ws.max_row + 1):
            rid = _val(ws, row, 1)
            if not rid:
                continue
            rid = str(rid).strip()
            floor = str(_val(ws, row, 3) or "").strip() or "EG"
            storey = storeys.get(floor)
            unit_num = int(_val(ws, row, 13) or 1)
            unit = unit_by_number.get(unit_num) or usage_units[0]
            sh = _float_val(ws, row, 6)
            ct = _float_val(ws, row, 7)
            room = Room(
                id=rid,
                name=str(_val(ws, row, 2) or rid).strip(),
                floor=floor,
                room_width_m=float(_val(ws, row, 4) or 0),
                room_length_m=float(_val(ws, row, 5) or 0),
                storey_height_m=sh,
                ceiling_thickness_m=ct,
                storey=storey,
                room_type=parse_room_type(str(_val(ws, row, 8) or "").strip()),
                theta_i_c=_float_val(ws, row, 9),
                n_min_h1=_float_val(ws, row, 10),
                q_v_env_min_m3h=_float_val(ws, row, 11),
                heating_up_allowance_w=_float_val(ws, row, 12),
            )
            rooms_by_id[rid] = room
            unit.rooms.append(room)
    bauteile_lookup: dict[str, dict[str, Any]] = {}
    if "Bauteile" in wb.sheetnames:
        ws_bt = wb["Bauteile"]
        for r in range(2, ws_bt.max_row + 1):
            name = _val(ws_bt, r, 2)
            if not name:
                continue
            name = str(name).strip()
            bauteile_lookup[name] = {
                "component_type": ComponentType(str(_val(ws_bt, r, 3) or "AW").strip()),
                "label": str(_val(ws_bt, r, 4) or "").strip(),
                "u_value": float(_val(ws_bt, r, 5) or 0),
                "adjacent": AdjacentType(str(_val(ws_bt, r, 6) or "e").strip()),
                "theta_adjacent_c": float(_val(ws_bt, r, 7) or -10.3),
                "f_ix": _float_val(ws_bt, r, 8),
                "delta_u_tb": float(_val(ws_bt, r, 9) or 0),
            }

    if "Components" in wb.sheetnames:
        ws = wb["Components"]
        comp_col = {
            str(_val(ws, 1, c)).strip(): c for c in range(1, ws.max_column + 1) if _val(ws, 1, c)
        }

        def col(name: str) -> int:
            return comp_col.get(name, 0)

        def v(row: int, name: str, default: Any = None) -> Any:
            c = col(name)
            return _val(ws, row, c) if c > 0 else default

        def vf(row: int, name: str, default: float | None = None) -> float | None:
            c = col(name)
            return _float_val(ws, row, c) if c > 0 else default

        opening_rows: list[tuple[int, dict[str, Any]]] = []
        for row in range(2, ws.max_row + 1):
            room_id = v(row, "room_id")
            if not room_id:
                continue
            room_id = str(room_id).strip()
            opening_of = v(row, "opening_of")
            if opening_of is not None and str(opening_of).strip():
                orient_str = str(opening_of).strip().upper()
                if orient_str == "O":
                    orient_str = "E"
                try:
                    orient = Orientation(orient_str)
                except ValueError:
                    continue
                preset_name = v(row, "component_preset")
                if preset_name and str(preset_name).strip() in bauteile_lookup:
                    p = bauteile_lookup[str(preset_name).strip()]
                    ct, lab, uval = p["component_type"], p["label"], p["u_value"]
                else:
                    ct = ComponentType(str(v(row, "component_type") or "AF").strip())
                    lab = str(v(row, "label") or "").strip()
                    uval = float(v(row, "u_value") or 1.05)
                opening_rows.append(
                    (
                        row,
                        {
                            "room_id": room_id,
                            "orientation": orient,
                            "component_type": ct,
                            "label": lab,
                            "brutto_m2": float(v(row, "brutto_m2") or 0),
                            "u_value": uval,
                            "theta_adjacent_c": float(v(row, "theta_adjacent_c") or -10.3),
                            "f_ix": vf(row, "f_ix"),
                        },
                    )
                )
                continue
            room = rooms_by_id.get(room_id)
            if not room:
                continue
            orient_str = str(v(row, "orientation") or "N").strip().upper()
            if orient_str == "O":
                orient_str = "E"
            try:
                orientation = Orientation(orient_str)
            except ValueError:
                orientation = Orientation.N
            preset_name = v(row, "component_preset")
            if preset_name and str(preset_name).strip() in bauteile_lookup:
                p = bauteile_lookup[str(preset_name).strip()]
                component_type = p["component_type"]
                label = str(v(row, "label_override") or p["label"]).strip()
                u_value = (
                    vf(row, "u_value_override")
                    if vf(row, "u_value_override") is not None
                    else p["u_value"]
                )
                adjacent = AdjacentType(
                    str(v(row, "adjacent_override") or p["adjacent"].value).strip()
                )
                theta_adjacent_c = (
                    vf(row, "theta_adjacent_c_override")
                    if vf(row, "theta_adjacent_c_override") is not None
                    else p["theta_adjacent_c"]
                )
                f_ix = (
                    vf(row, "f_ix_override") if vf(row, "f_ix_override") is not None else p["f_ix"]
                )
                delta_u_tb = (
                    vf(row, "delta_u_tb") if vf(row, "delta_u_tb") is not None else p["delta_u_tb"]
                )
            else:
                try:
                    component_type = ComponentType(str(v(row, "component_type") or "AW").strip())
                except ValueError:
                    component_type = ComponentType.AW
                label = str(v(row, "label") or v(row, "label_override") or "").strip()
                u_value = float(v(row, "u_value") or v(row, "u_value_override") or 0)
                adj_str = (
                    str(v(row, "adjacent") or v(row, "adjacent_override") or "e").strip().lower()
                )
                adjacent = AdjacentType.EXTERNAL if adj_str == "e" else AdjacentType.INTERNAL
                theta_adjacent_c = float(
                    v(row, "theta_adjacent_c") or v(row, "theta_adjacent_c_override") or -10.3
                )
                f_ix = vf(row, "f_ix") or vf(row, "f_ix_override")
                delta_u_tb = float(v(row, "delta_u_tb") or 0)
            lh = vf(row, "length_height_m")
            comp = BuildingComponent(
                orientation=orientation,
                component_type=component_type,
                label=label,
                width_m=float(v(row, "width_m") or 0),
                length_height_m=lh if lh is not None else 0.0,
                brutto_m2=float(v(row, "brutto_m2") or 0),
                abzug_m2=float(v(row, "abzug_m2") or 0),
                openings=[],
                adjacent=adjacent,
                theta_adjacent_c=theta_adjacent_c,
                f_ix=f_ix,
                u_value=u_value,
                delta_u_tb=delta_u_tb,
            )
            room.components.append(comp)
        for _row, od in opening_rows:
            room = rooms_by_id.get(od["room_id"])
            if not room:
                continue
            for c in room.components:
                if c.orientation == od["orientation"] and c.component_type in (
                    ComponentType.AW,
                    ComponentType.IW,
                    ComponentType.DA,
                ):
                    opening = BuildingComponent(
                        orientation=od["orientation"],
                        component_type=od["component_type"],
                        label=od["label"],
                        brutto_m2=od["brutto_m2"],
                        abzug_m2=0.0,
                        openings=[],
                        adjacent=AdjacentType.EXTERNAL,
                        theta_adjacent_c=od["theta_adjacent_c"],
                        f_ix=od.get("f_ix"),
                        u_value=od["u_value"],
                    )
                    c.openings.append(opening)
                    break
    return Project(
        project_id=project_id,
        description=description,
        address=address,
        storeys=storeys,
        usage_units=usage_units,
    )


class XlsxImporter:
    def load(self, path: Path | str) -> Project:
        return load_project_xlsx(path)
