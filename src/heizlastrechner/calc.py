"""
DIN EN 12831 heating load calculations.

- Standard-Transmissionswärmeverlust: Φ_T,k = A_k · U_k · f_ix · (θ_i − θ_adj)
- Standard-Lüftungswärmeverlust: Φ_V from q_V and (θ_i − θ_supply)
- Normheizlast = Σ Φ_T,stand,i + Σ Φ_V,stand,i (per room, then per unit).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .model import (
    BuildingComponent,
    Orientation,
    Room,
    UsageUnit,
    CalculationParams,
)


@dataclass
class ComponentResult:
    """Result for one building component (one row in the transmission table)."""

    component: BuildingComponent
    effective_brutto_m2: float
    effective_abzug_m2: float
    a_k_m2: float
    f_ix: float
    u_corrected: float
    phi_t_k_w: float
    effective_orientation: Orientation | None = (
        None  # when set (e.g. opening row), report uses this instead of component.orientation
    )


def get_effective_component_areas(
    comp: BuildingComponent,
    room: Room,
) -> tuple[float, float, float]:
    """
    (effective_brutto, effective_abzug, effective_a_k) in m².
    Brutto from comp.brutto_m2, or width_m * length_height_m, or (walls) width_m * room height.
    Abzug from comp.openings sum or comp.abzug_m2.
    """
    if comp.brutto_m2 > 0:
        brutto = comp.brutto_m2
    elif comp.orientation != Orientation.H and comp.width_m > 0:
        lh = comp.length_height_m if comp.length_height_m else room.effective_storey_height_m
        brutto = round(comp.width_m * lh, 2)
    elif comp.orientation == Orientation.H and comp.width_m > 0 and comp.length_height_m:
        brutto = round(comp.width_m * comp.length_height_m, 2)
    else:
        brutto = 0.0
    if comp.openings:
        abzug = sum(get_effective_component_areas(op, room)[0] for op in comp.openings)
    else:
        abzug = comp.abzug_m2
    a_k = max(0.0, round(brutto - abzug, 2))
    return (brutto, abzug, a_k)


def compute_component_transmission(
    comp: BuildingComponent,
    room: Room,
    theta_i_c: float,
) -> ComponentResult:
    """
    Standard-Transmissionswärmeverlust for one component.

    Φ_T,k = A_k · U_cequiv,k · f_ix · (θ_i − θ_adj)  [W]

    DIN EN 12831; θ in °C, A_k in m², U in W/(m²K).
    """
    brutto, abzug, a_k = get_effective_component_areas(comp, room)
    u = comp.u_corrected
    f_ix = comp.effective_f_ix(theta_i_c)
    delta_theta = theta_i_c - comp.theta_adjacent_c
    phi = a_k * u * f_ix * delta_theta
    return ComponentResult(
        component=comp,
        effective_brutto_m2=brutto,
        effective_abzug_m2=abzug,
        a_k_m2=a_k,
        f_ix=f_ix,
        u_corrected=u,
        phi_t_k_w=round(phi, 0),
        effective_orientation=None,
    )


@dataclass
class RoomResult:
    """Full result for one room (transmission sum, ventilation, normheizlast)."""

    room: Room
    component_results: list[ComponentResult] = field(default_factory=list)
    phi_t_stand_w: float = 0.0
    phi_v_stand_w: float = 0.0
    phi_hl_w: float = 0.0  # Normheizlast

    @property
    def q_v_env_min_m3h(self) -> float:
        return self.room.q_v_min_m3h()


def compute_room_transmission(
    room: Room,
) -> tuple[list[ComponentResult], float]:
    """
    Compute transmission heat loss for all components and return
    component results and Σ Φ_T,stand,i [W].
    Uses room.effective_components() so default DE/FB from storey are included when applicable.
    """
    results = []
    for comp in room.effective_components():
        res = compute_component_transmission(comp, room, room.theta_design_c)
        results.append(res)
        if comp.openings:
            for op in comp.openings:
                op_res = compute_component_transmission(op, room, room.theta_design_c)
                results.append(
                    ComponentResult(
                        component=op_res.component,
                        effective_brutto_m2=op_res.effective_brutto_m2,
                        effective_abzug_m2=op_res.effective_abzug_m2,
                        a_k_m2=op_res.a_k_m2,
                        f_ix=op_res.f_ix,
                        u_corrected=op_res.u_corrected,
                        phi_t_k_w=op_res.phi_t_k_w,
                        effective_orientation=comp.orientation,
                    )
                )
    total = sum(r.phi_t_k_w for r in results)
    return results, round(total, 0)


def compute_room_ventilation_loss(
    room: Room,
    params: CalculationParams,
    q_v_m3h: float | None = None,
    theta_supply_c: float | None = None,
) -> float:
    """
    Standard-Lüftungswärmeverlust Φ_V,stand,i [W].

    Φ_V = q_V [m³/h] · ρ·c_p [Wh/(m³K)] · (θ_i − θ_supply).

    If q_v_m3h is not given, uses room.q_v_min_m3h() (Leckagen, ALD, Mindestwert).
    If theta_supply_c is not given, uses params.theta_e_c (Außenluft).
    """
    q = q_v_m3h if q_v_m3h is not None else room.q_v_min_m3h()
    theta_sup = theta_supply_c if theta_supply_c is not None else params.theta_e_c
    delta_theta = room.theta_design_c - theta_sup
    phi_v = q * params.rho_cp_air_wh_m3k * delta_theta
    return round(max(0.0, phi_v), 0)


def compute_room_heating_load(
    room: Room,
    params: CalculationParams,
    q_v_env_m3h: float | None = None,
) -> RoomResult:
    """
    Full room heating load: transmission, ventilation, normheizlast.
    """
    comp_results, phi_t = compute_room_transmission(room)
    phi_v = compute_room_ventilation_loss(room, params, q_v_m3h=q_v_env_m3h)
    phi_hl = phi_t + phi_v + (room.heating_up_allowance_w or 0.0)
    return RoomResult(
        room=room,
        component_results=comp_results,
        phi_t_stand_w=phi_t,
        phi_v_stand_w=phi_v,
        phi_hl_w=round(phi_hl, 0),
    )


def compute_usage_unit_totals(
    unit: UsageUnit,
    params: CalculationParams,
    room_results: list[RoomResult] | None = None,
) -> tuple[float, float, float]:
    """
    Sum transmission, ventilation and normheizlast for a usage unit.

    If room_results is None, computes them for all rooms in the unit.
    Returns (Σ Φ_T, Σ Φ_V, Normheizlast).
    """
    if room_results is None:
        room_results = [compute_room_heating_load(r, params) for r in unit.rooms]
    phi_t = sum(r.phi_t_stand_w for r in room_results)
    phi_v = sum(r.phi_v_stand_w for r in room_results)
    phi_hl = phi_t + phi_v
    return (round(phi_t, 0), round(phi_v, 0), round(phi_hl, 0))
