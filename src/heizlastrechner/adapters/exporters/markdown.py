from __future__ import annotations

from datetime import date
from pathlib import Path

from heizlastrechner.calc import (
    RoomResult,
    compute_room_heating_load,
    compute_usage_unit_totals,
)
from heizlastrechner.model import (
    AdjacentType,
    CalculationParams,
    ComponentType,
    Orientation,
    Project,
    UsageUnit,
)


def _fmt(x: float | None, decimals: int = 2, empty: str = "-") -> str:
    if x is None:
        return empty
    if decimals == 0:
        return str(int(round(x, 0)))
    return f"{round(x, decimals):.{decimals}f}".replace(".", ",")


def _orientation_str(o: Orientation) -> str:
    return o.value


def _component_str(comp: ComponentType, label: str) -> str:
    if label:
        return f"{comp.value} ({label})"
    return comp.value


def _adjacent_str(a: AdjacentType) -> str:
    return a.value


def _build_room_transmission_table(room_result: RoomResult) -> str:
    room = room_result.room
    lines = [
        "| Orientierung | Bauteil | Breite | L/H | Bruttofläche | Abzugsfläche | Bauteilfläche | grenzt an | angrenz. Temp. | $f_{ix}$ | $U_k$ | $\\Delta U_{TB}$ | $U_{korr}$ | $\\Phi_{T,k}$ (W) |",
        "|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|",
    ]
    for r in room_result.component_results:
        c = r.component
        br = r.effective_brutto_m2
        ab = r.effective_abzug_m2
        orient = _orientation_str(
            r.effective_orientation if r.effective_orientation is not None else c.orientation
        )
        comp_label = _component_str(c.component_type, c.label)
        if c.width_m and (c.length_height_m or c.orientation == Orientation.H):
            width_s = _fmt(c.width_m)
            lh_s = (
                _fmt(c.length_height_m)
                if c.length_height_m
                else _fmt(room.effective_storey_height_m)
            )
        elif c.orientation != Orientation.H and br and room.effective_storey_height_m:
            lh_s = _fmt(room.effective_storey_height_m)
            width_s = _fmt(br / room.effective_storey_height_m)
        elif c.orientation == Orientation.H and br and room.room_width_m and room.room_length_m:
            lh_s = _fmt(room.room_length_m)
            width_s = _fmt(room.room_width_m)
        else:
            width_s = "-"
            lh_s = "-"
        br_s = _fmt(br)
        ab_s = _fmt(ab) if ab else "-"
        ak_s = _fmt(r.a_k_m2)
        adj_s = _adjacent_str(c.adjacent)
        theta_adj_s = _fmt(c.theta_adjacent_c, 2)
        fix_s = _fmt(r.f_ix) if r.f_ix != 0 or c.adjacent == AdjacentType.EXTERNAL else "-"
        u_s = _fmt(c.u_value)
        du_s = _fmt(c.delta_u_tb) if c.delta_u_tb else "-"
        ucorr_s = _fmt(r.u_corrected)
        phi_s = _fmt(r.phi_t_k_w, 0) if r.phi_t_k_w != 0 else "-"
        lines.append(
            f"| {orient} | {comp_label} | {width_s} | {lh_s} | {br_s} | {ab_s} | {ak_s} | {adj_s} | {theta_adj_s} | {fix_s} | {u_s} | {du_s} | {ucorr_s} | {phi_s} |"
        )
    lines.append(
        f"| | | | | | | | | | | **$\\Sigma \\Phi_{{T,stand,i}}$** | | | **{int(room_result.phi_t_stand_w)} W** |"
    )
    return "\n".join(lines)


def _build_room_ventilation_section(room_result: RoomResult) -> str:
    room = room_result.room
    q_min = room.q_v_min_m3h()
    lines = [
        "**Lüftungswärmeverluste:**",
        f"- Mindestaußenluftvolumenstrom $q_{{V,min,i}}$: **{_fmt(q_min, 1)} m³/h**",
        f"- Leckagen, ALD, Mindestwert $\\Phi_{{V,env/min,i}}$: **{int(room_result.phi_v_stand_w)} W**",
        f"- $\\Sigma \\Phi_{{V,stand,i}}$ = **{int(room_result.phi_v_stand_w)} W**",
    ]
    aufheiz = room.heating_up_allowance_w or 0.0
    if aufheiz > 0:
        lines.append("")
        lines.append(f"**Aufheizzuschlag:** **{int(aufheiz)} W**")
    phi_hl = room_result.phi_hl_w
    if aufheiz > 0:
        lines.append("")
        lines.append(
            f"**Normheizlast $\\Phi_{{HL,i}}$** = $\\Phi_{{T,stand,i}}$ + $\\Phi_{{V,stand,i}}$ + Aufheizzuschlag = **{int(phi_hl)} W**"
        )
    else:
        lines.append("")
        lines.append(
            f"**Normheizlast $\\Phi_{{HL,i}}$** = $\\Phi_{{T,stand,i}}$ + $\\Phi_{{V,stand,i}}$ = **{int(phi_hl)} W**"
        )
    return "\n".join(lines)


def _build_room_section(
    room_result: RoomResult,
    page_label: str,
    page_num: int,
    total_pages: int,
) -> str:
    room = room_result.room
    sections = [
        f"# RAUMHEIZLAST DIN EN 12831 — {room.id} {room.name}",
        f"*Seite {page_label} ({page_num}/{total_pages})*",
        "",
        "## Kopfangaben",
        f"- **Geschoss:** {room.floor}",
        f"- **Raum-Nr.:** {room.id}",
        f"- **Bezeichnung:** {room.name}",
        "",
        "## Auslegungsinnentemperatur",
        f"- $\\theta_{{i,stand,i}}$ = {_fmt(room.effective_theta_i_c)} °C",
        f"- $+ \\Delta\\theta_{{comf,i}}$ = {_fmt(room.delta_theta_comfort_k)} K",
        f"- $\\theta_{{i,ausleg,i}}$ = **{_fmt(room.theta_design_c)} °C**",
        "",
        "## Abmessungen",
        "| Größe | Wert |",
        "|:---|:---|",
        f"| Raumbreite $b_i$ | {_fmt(room.room_width_m)} m |",
        f"| Raumlänge $l_i$ | {_fmt(room.room_length_m)} m |",
        f"| Raumfläche $A_{{NGI}}$ | {_fmt(room.a_floor_m2)} m² |",
        f"| Geschosshöhe $h_{{G,i}}$ | {_fmt(room.effective_storey_height_m)} m |",
        f"| Deckendicke $d_i$ | {_fmt(room.effective_ceiling_thickness_m)} m |",
        f"| Raumhöhe $h_i$ | {_fmt(room.h_i_m)} m |",
        f"| Raumvolumen $V_i$ | {_fmt(room.v_i_m3)} m³ |",
        "",
        "## Standard-Transmissionswärmeverlust",
        "",
        _build_room_transmission_table(room_result),
        "",
        "## Lüftung und Normheizlast",
        "",
        _build_room_ventilation_section(room_result),
    ]
    return "\n".join(sections)


def _build_checklist_table(units: list[UsageUnit]) -> str:
    lines = [
        "| Geschoss | Nr. | Bezeichnung | Raumart | Innentemp. °C | Mindest-Außenluftwechsel $h^{-1}$ |",
        "|:---|:---|:---|:---|:---|:---|",
    ]
    for u in units:
        for r in u.rooms:
            n_min = _fmt(r.effective_n_min_h1) if r.effective_n_min_h1 != 0 else "-"
            raumart = r.room_type.value if r.room_type is not None else r.name
            lines.append(
                f"| {r.floor} | {r.id} | {r.name} | {raumart} | {_fmt(r.effective_theta_i_c)} | {n_min} |"
            )
    return "\n".join(lines)


def _build_zonenuebersicht(
    all_room_results: list[RoomResult],
    units: list[UsageUnit],
) -> str:
    lines = [
        "## 2. Zonenübersicht",
        "",
        "| Geschoss | Nr. | Bezeichnung | Raumart | $A_{NGI}$ (m²) | $V_i$ (m³) | $\\theta_i$ (°C) | $n_{min}$ ($h^{-1}$) | $\\Phi_{T}$ (W) | $\\Phi_{V}$ (W) | $\\Phi_{HL}$ (W) |",
        "|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|:---|",
    ]
    idx = 0
    for u in units:
        for r in u.rooms:
            res = all_room_results[idx]
            idx += 1
            raumart = r.room_type.value if r.room_type is not None else r.name
            n_min = _fmt(r.effective_n_min_h1) if r.effective_n_min_h1 != 0 else "-"
            lines.append(
                f"| {r.floor} | {r.id} | {r.name} | {raumart} | {_fmt(r.a_floor_m2)} | {_fmt(r.v_i_m3)} | {_fmt(r.effective_theta_i_c)} | {n_min} | {int(res.phi_t_stand_w)} | {int(res.phi_v_stand_w)} | **{int(res.phi_hl_w)}** |"
            )
    return "\n".join(lines)


def _build_ergebniszusammenstellung(
    units: list[UsageUnit],
    unit_totals: list[tuple[float, float, float]],
    total_phi_t: float,
    total_phi_v: float,
    total_phi_hl: float,
) -> str:
    lines = [
        "## Ergebnis Zusammenstellung Nutzungseinheiten",
        "",
        "| Nr. | Bezeichnung | $\\Sigma \\Phi_{T}$ (W) | $\\Sigma \\Phi_{V}$ (W) | **Normheizlast (W)** |",
        "|:---|:---|:---|:---|:---|",
    ]
    for unit, (phi_t, phi_v, phi_hl) in zip(units, unit_totals):
        lines.append(
            f"| {unit.number} | {unit.name} | **{int(phi_t)}** | **{int(phi_v)}** | **{int(phi_hl)}** |"
        )
    lines.append(
        f"| **Summe** | **Gebäude gesamt** | **{int(total_phi_t)}** | **{int(total_phi_v)}** | **{int(total_phi_hl)}** |"
    )
    return "\n".join(lines)


def build_report_md(
    project: Project,
    params: CalculationParams,
    *,
    project_date: date | None = None,
    include_room_pages: bool = True,
) -> str:
    if project_date is None:
        project_date = date.today()
    date_str = project_date.strftime("%d.%m.%Y")

    all_room_results: list[RoomResult] = []
    for unit in project.usage_units:
        for room in unit.rooms:
            all_room_results.append(compute_room_heating_load(room, params))

    header_lines = [
        "# RAUMHEIZLAST DIN EN 12831",
        "",
        f"**Projekt:** {project.project_id or '-'} / {project.description or 'Heizlastberechnung'}",
        f"**Datum:** {date_str}",
    ]
    if project.address:
        header_lines.append(f"**Adresse:** {project.address}")
    header_lines.extend(
        [
            "",
            "",
            "## Berechnungsparameter",
            "",
            f"- Auslegungs-Außentemperatur $\\theta_{{e}}$ = {_fmt(params.theta_e_c)} °C",
            "",
            "---",
            "",
            "## 1. Checkliste Vereinbarungen",
            "",
            _build_checklist_table(project.usage_units),
            "",
            "---",
            "",
        ]
    )
    parts = list(header_lines)
    parts.append("")
    parts.append(_build_zonenuebersicht(all_room_results, project.usage_units))
    parts.append("")
    parts.append("---")
    parts.append("")

    if include_room_pages:
        idx = 0
        for unit in project.usage_units:
            for room in unit.rooms:
                idx += 1
                room_result = all_room_results[idx - 1]
                page_label = f"REG-{room.id}"
                total_pages = len(all_room_results) + 1
                parts.append(
                    _build_room_section(
                        room_result,
                        page_label=page_label,
                        page_num=idx,
                        total_pages=total_pages,
                    )
                )
                parts.append("")
                parts.append("---")
                parts.append("")

    parts.append("")
    unit_totals_list: list[tuple[float, float, float]] = []
    total_phi_t = 0.0
    total_phi_v = 0.0
    total_phi_hl = 0.0
    for unit in project.usage_units:
        unit_room_results = [r for r in all_room_results if r.room in unit.rooms]
        phi_t, phi_v, phi_hl = compute_usage_unit_totals(
            unit, params, room_results=unit_room_results
        )
        unit_totals_list.append((phi_t, phi_v, phi_hl))
        total_phi_t += phi_t
        total_phi_v += phi_v
        total_phi_hl += phi_hl
    if project.usage_units:
        parts.append(
            _build_ergebniszusammenstellung(
                project.usage_units,
                unit_totals_list,
                total_phi_t,
                total_phi_v,
                total_phi_hl,
            )
        )
        parts.append("")

    return "\n".join(parts).strip()


def run_calculation_and_report(
    project: Project,
    params: CalculationParams,
    output_path: str,
    *,
    project_date: date | None = None,
    include_room_pages: bool = True,
) -> None:
    md = build_report_md(
        project,
        params,
        project_date=project_date,
        include_room_pages=include_room_pages,
    )
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(md)
        f.write("\n")


class MarkdownExporter:
    def export(
        self,
        project: Project,
        output_path: Path | str,
        params: CalculationParams,
        *,
        include_room_pages: bool = True,
    ) -> None:
        run_calculation_and_report(
            project,
            params,
            str(output_path),
            include_room_pages=include_room_pages,
        )
