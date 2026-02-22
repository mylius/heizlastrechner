"""
Data models for DIN EN 12831 heating load calculation.

Aligns with the official RAUMHEIZLAST layout: dimensions, components
(Orientierung, Bauteil, Breite, L/H, Bruttofläche, Abzugsfläche, Bauteilfläche,
grenzt an, Temperaturanpassung f_ix, U-Wert, Φ_T,k).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Orientation(str, Enum):
    """Himmelsrichtung / orientation of the building component."""

    N = "N"
    S = "S"
    E = "E"
    W = "W"
    O = "O"  # noqa: E741  # alias for E (Ost)
    H = "H"  # horizontal (floor, ceiling, roof)


class ComponentType(str, Enum):
    """Bauteil type (AW, AF, IW, IT, AT, DE, DA, DF, FB, HTW, BA, ...)."""

    AW = "AW"  # Außenwand
    AF = "AF"  # Außenfenster
    IW = "IW"  # Innenwand
    IT = "IT"  # Innentür
    AT = "AT"  # Außentür / Haustür
    DE = "DE"  # Decke (über beheizt)
    DA = "DA"  # Dachschräge
    DF = "DF"  # Dachfenster
    FB = "FB"  # Bodenplatte / Fußboden
    HTW = "HTW"  # Haustrennwand (DHH)
    BA = "BA"  # Boden gegen Außenluft


class AdjacentType(str, Enum):
    """grenzt an: internal (ij) or external (e)."""

    INTERNAL = "ij"
    EXTERNAL = "e"


class RoomType(str, Enum):
    """Raumart (room type) for checklist and default design temperature θ_i."""

    WOHNRAUM = "Wohnraum"
    SCHLAFEN = "Schlafen"
    BAD = "Bad"
    KUECHE = "Küche"
    ABSTELLRAUM = "Abstellraum"
    FLUR = "Flur"
    WC = "WC"
    KELLER = "Keller"
    DACH = "Dach"
    ESSEN = "Essen"


DEFAULT_THETA_I_BY_ROOM_TYPE: dict[RoomType, float] = {
    RoomType.WOHNRAUM: 20.0,
    RoomType.SCHLAFEN: 20.0,
    RoomType.BAD: 24.0,
    RoomType.KUECHE: 20.0,
    RoomType.ABSTELLRAUM: 15.0,
    RoomType.FLUR: 15.0,
    RoomType.WC: 20.0,
    RoomType.KELLER: 10.0,
    RoomType.DACH: 20.0,
    RoomType.ESSEN: 20.0,
}


def default_theta_i_for_room_type(room_type: RoomType | None) -> float:
    """Default design indoor temperature θ_i [°C] from room type (Raumart)."""
    if room_type is None:
        return 20.0
    return DEFAULT_THETA_I_BY_ROOM_TYPE.get(room_type, 20.0)


def parse_room_type(s: str) -> RoomType | None:
    """Parse string to RoomType; returns None if unknown or empty."""
    key = (s or "").strip()
    if not key:
        return None
    for rt in RoomType:
        if rt.value == key:
            return rt
    return None


DEFAULT_N_MIN_BY_ROOM_TYPE: dict[RoomType | None, float] = {
    RoomType.ABSTELLRAUM: 0.0,
}
DEFAULT_N_MIN_FALLBACK: float = 0.5


def default_n_min_for_room_type(room_type: RoomType | None) -> float:
    """Default n_min [1/h] from room type (EN 12831-1 Eq. 33). 0 for Abstellraum, 0.5 else (norm: “half room volume per hour”)."""
    if room_type in DEFAULT_N_MIN_BY_ROOM_TYPE:
        return DEFAULT_N_MIN_BY_ROOM_TYPE[room_type]
    return DEFAULT_N_MIN_FALLBACK


@dataclass
class BuildingComponent:
    """
    Single building component (wall, window, floor, etc.) for one room.

    Area can be given as brutto_m2, or derived from width_m and length_height_m.
    For walls, length_height_m=None means use room height at calculation time.
    Abzug can be given as abzug_m2, or derived from openings (window/door components; orientation from wall).
    """

    orientation: Orientation
    component_type: ComponentType
    label: str = ""  # e.g. "HTW (DHH)", "AW (Giebel)"
    width_m: float = 0.0
    length_height_m: float | None = 0.0  # None for walls => use room height
    brutto_m2: float = 0.0
    abzug_m2: float = 0.0
    openings: list["BuildingComponent"] = field(
        default_factory=list
    )  # window/door components; abzug = sum of their areas
    adjacent: AdjacentType = AdjacentType.EXTERNAL
    theta_adjacent_c: float = -10.3  # design outdoor or adjacent room temp
    f_ix: float | None = None  # temperature adjustment; None => derived
    u_value: float = 0.0  # U_k [W/(m²K)]
    delta_u_tb: float = 0.0  # Wärmebrückenzuschlag [W/(m²K)]

    @property
    def a_k_m2(self) -> float:
        """Bauteilfläche (net area) [m²]."""
        a = self.brutto_m2 - self.abzug_m2
        return max(0.0, round(a, 2))

    @property
    def u_corrected(self) -> float:
        """korrigierter U-Wert U_cequiv,k = U_k + ΔU_TB,k."""
        return round(self.u_value + self.delta_u_tb, 2)

    def effective_f_ix(self, theta_i_c: float) -> float:
        """Effective f_ix for transmission formula (internal components may use 0 or 0.17 etc.)."""
        if self.f_ix is not None:
            return self.f_ix
        if self.adjacent == AdjacentType.INTERNAL:
            return 0.0
        return 1.0


@dataclass
class Storey:
    """
    Storey (Geschoss) with common attributes for all rooms on that level.

    Rooms can reference a storey to inherit storey_height_m, ceiling_thickness_m,
    and default U/theta/f_ix for floor (FB) and ceiling (DE) components.
    """

    id: str  # e.g. "EG", "OG1", "DG"
    storey_height_m: float
    ceiling_thickness_m: float = 0.20
    # Defaults for floor (FB) – e.g. EG: Keller 10 °C, U 1.60; OG: heated below 20 °C, U 0.97
    fb_theta_adjacent_c: float = 10.0
    fb_u_value: float = 1.60
    fb_f_ix: float = 0.33
    fb_adjacent: AdjacentType = AdjacentType.EXTERNAL
    # Defaults for ceiling (DE) – e.g. heated above 20 °C, U 0.97
    de_theta_adjacent_c: float = 20.0
    de_u_value: float = 0.97
    de_f_ix: float | None = None  # internal → typically None (0)
    de_adjacent: AdjacentType = AdjacentType.INTERNAL
    # When True, rooms on this storey get default DE/FB from storey unless they define their own
    add_default_de: bool = True
    add_default_fb: bool = True

    def make_fb(self, brutto_m2: float, u_value: float | None = None) -> BuildingComponent:
        """Build floor (FB) component with storey defaults; u_value overrides storey default."""
        return BuildingComponent(
            Orientation.H,
            ComponentType.FB,
            "",
            0,
            0,
            brutto_m2,
            0,
            [],
            self.fb_adjacent,
            self.fb_theta_adjacent_c,
            self.fb_f_ix,
            u_value if u_value is not None else self.fb_u_value,
            0.0,
        )

    def make_de(
        self,
        brutto_m2: float,
        u_value: float | None = None,
        theta_adjacent_c: float | None = None,
        adjacent: AdjacentType | None = None,
    ) -> BuildingComponent:
        """Build ceiling (DE) component with storey defaults; args override storey defaults."""
        return BuildingComponent(
            Orientation.H,
            ComponentType.DE,
            "",
            0,
            0,
            brutto_m2,
            0,
            [],
            adjacent if adjacent is not None else self.de_adjacent,
            theta_adjacent_c if theta_adjacent_c is not None else self.de_theta_adjacent_c,
            self.de_f_ix,
            u_value if u_value is not None else self.de_u_value,
            0.0,
        )


@dataclass
class Room:
    """
    Room for heating load calculation (one row in RAUMHEIZLAST).

    Dimensions: room width b_i, length l_i, storey height h_GI, ceiling thickness d_i.
    Room height h_i = h_GI - d_i; volume V_i = A_NGI * h_i.

    If storey is set and storey_height_m/ceiling_thickness_m are None, they are
    inherited from the storey.
    """

    id: str  # e.g. "EG-R1"
    name: str  # e.g. "Wohnraum"
    floor: str  # e.g. "EG", "OG1", "DG"
    room_width_m: float
    room_length_m: float
    room_type: RoomType | None = None  # Raumart; if None, report uses name
    storey_height_m: float | None = None
    ceiling_thickness_m: float | None = None
    storey: Storey | None = (
        None  # when set, room inherits height/ceiling from it if own values are None
    )
    # Design temperature; if None, derived from room_type
    theta_i_c: float | None = None
    delta_theta_comfort_k: float = 0.0
    # Ventilation
    n_min_h1: float | None = None  # Mindest-Außenluftwechsel [1/h]; if None, default from room_type
    q_v_env_min_m3h: float | None = None  # if set, overrides computed q_V,min,i
    heating_up_allowance_w: float | None = None  # Aufheizzuschlag [W] per DIN EN 12831-1
    # Components (filled in by user or parser)
    components: list[BuildingComponent] = field(default_factory=list)

    @property
    def effective_storey_height_m(self) -> float:
        """Geschosshöhe h_G,i [m]; from room or inherited from storey."""
        if self.storey_height_m is not None:
            return self.storey_height_m
        if self.storey is not None:
            return self.storey.storey_height_m
        return 0.0

    @property
    def effective_ceiling_thickness_m(self) -> float:
        """Deckendicke d_i [m]; from room or inherited from storey."""
        if self.ceiling_thickness_m is not None:
            return self.ceiling_thickness_m
        if self.storey is not None:
            return self.storey.ceiling_thickness_m
        return 0.20

    @property
    def a_floor_m2(self) -> float:
        """Raumfläche A_NGI [m²]."""
        return round(self.room_width_m * self.room_length_m, 2)

    @property
    def h_i_m(self) -> float:
        """Raumhöhe (lichte Höhe) h_i [m]."""
        return round(
            self.effective_storey_height_m - self.effective_ceiling_thickness_m,
            2,
        )

    @property
    def v_i_m3(self) -> float:
        """Raumvolumen V_i [m³]."""
        return round(self.a_floor_m2 * self.h_i_m, 2)

    def effective_components(self) -> list[BuildingComponent]:
        """
        Components for transmission: room.components plus default DE and FB from storey
        when the room has a storey and does not already define DE/FB (unless storey disables defaults).
        """
        out = list(self.components)
        if self.storey is None:
            return out
        st = self.storey
        has_de = any(c.component_type == ComponentType.DE for c in out)
        has_fb = any(c.component_type == ComponentType.FB for c in out)
        if st.add_default_de and not has_de:
            out.append(st.make_de(self.a_floor_m2))
        if st.add_default_fb and not has_fb:
            out.append(st.make_fb(self.a_floor_m2))
        return out

    @property
    def effective_theta_i_c(self) -> float:
        """Design indoor temperature θ_i [°C]; from theta_i_c if set, else from room_type."""
        if self.theta_i_c is not None:
            return self.theta_i_c
        return default_theta_i_for_room_type(self.room_type)

    @property
    def theta_design_c(self) -> float:
        """Auslegungsinnentemperatur θ_i,ausleg [°C]."""
        return self.effective_theta_i_c + self.delta_theta_comfort_k

    @property
    def effective_n_min_h1(self) -> float:
        """n_min [1/h] used for ventilation: n_min_h1 if set, else default from room_type."""
        if self.n_min_h1 is not None:
            return self.n_min_h1
        return default_n_min_for_room_type(self.room_type)

    def q_v_min_m3h(self) -> float:
        """Mindestaußenluftvolumenstrom q_V,min,i [m³/h]. EN 12831-1 Eq. 33: q_V = n_min × V_i if not overridden."""
        if self.q_v_env_min_m3h is not None:
            return self.q_v_env_min_m3h
        return round(self.v_i_m3 * self.effective_n_min_h1, 1)


@dataclass
class UsageUnit:
    """Nutzungseinheit (e.g. Wohneinheit 1) containing several rooms."""

    number: int
    name: str
    rooms: list[Room] = field(default_factory=list)


@dataclass
class Project:
    """Top-level project (one building / one calculation)."""

    project_id: str = ""
    description: str = ""
    address: str | None = ""
    storeys: dict[str, Storey] = field(default_factory=dict)  # id -> Storey for inheritance
    usage_units: list[UsageUnit] = field(default_factory=list)


@dataclass
class CalculationParams:
    """Global calculation parameters (design outdoor temp, etc.)."""

    theta_e_c: float = -10.3  # Auslegungs-Außentemperatur [°C]
    rho_cp_air_wh_m3k: float = 0.34  # Luft: ρ·c_p [Wh/(m³K)] for Φ_V = q_V * this * Δθ
