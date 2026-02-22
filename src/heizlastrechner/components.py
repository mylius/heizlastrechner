"""
Building component presets (Bauteile) with typical U-values by construction era.

Call a component class to get a BuildingComponent, e.g.:
  DachSparrendaemmung(Orientation.N, 26.5, abzug_m2=0.6)
  AwAltbau(Orientation.W, width_m=5.0, length_height_m=None, openings=[AfModern(0.6)])

Area: pass brutto_m2, or width_m and length_height_m (for walls, length_height_m=None uses room height).
Abzug: pass abzug_m2, or openings (list of window/door BuildingComponents; orientation from parent wall).
Presets used as openings can be called with area only, e.g. DfModern(0.6).
"""

from __future__ import annotations

from typing import Iterable

from .model import (
    BuildingComponent,
    Orientation,
    ComponentType,
    AdjacentType,
)


class ComponentMeta(type):
    def __call__(
        cls,
        orientation_or_brutto: Orientation | float,
        brutto_m2: float = 0.0,
        abzug_m2: float = 0.0,
        width_m: float = 0.0,
        length_height_m: float | None = 0.0,
        theta_e_c: float = -10.3,
        u_value_override: float | None = None,
        label_override: str | None = None,
        theta_adjacent_c_override: float | None = None,
        f_ix_override: float | None = None,
        openings: Iterable[BuildingComponent] = (),
    ) -> BuildingComponent:
        if isinstance(orientation_or_brutto, Orientation):
            orientation = orientation_or_brutto
        else:
            orientation = Orientation.N
            brutto_m2 = float(orientation_or_brutto)
        return cls.build_component(
            orientation=orientation,
            brutto_m2=brutto_m2,
            abzug_m2=abzug_m2,
            width_m=width_m,
            length_height_m=length_height_m,
            theta_e_c=theta_e_c,
            u_value_override=u_value_override,
            label_override=label_override,
            theta_adjacent_c_override=theta_adjacent_c_override,
            f_ix_override=f_ix_override,
            openings=openings,
        )


class Component(metaclass=ComponentMeta):
    _registry: list[type[Component]] = []

    name: str = ""
    component_type: ComponentType = ComponentType.AW
    label: str = ""
    u_value: float = 0.0
    delta_u_tb: float = 0.0
    adjacent: AdjacentType = AdjacentType.EXTERNAL
    theta_adjacent_c: float = -10.3
    f_ix: float | None = 1.0

    def __init_subclass__(cls, **kwargs: object) -> None:
        super().__init_subclass__(**kwargs)
        Component._registry.append(cls)

    @classmethod
    def build_component(
        cls,
        orientation: Orientation,
        brutto_m2: float = 0.0,
        abzug_m2: float = 0.0,
        width_m: float = 0.0,
        length_height_m: float | None = 0.0,
        theta_e_c: float = -10.3,
        u_value_override: float | None = None,
        label_override: str | None = None,
        theta_adjacent_c_override: float | None = None,
        f_ix_override: float | None = None,
        openings: Iterable[BuildingComponent] = (),
    ) -> BuildingComponent:
        u = u_value_override if u_value_override is not None else cls.u_value
        label = label_override if label_override is not None else cls.label
        theta = (
            theta_adjacent_c_override
            if theta_adjacent_c_override is not None
            else cls.theta_adjacent_c
        )
        if cls.adjacent == AdjacentType.EXTERNAL and theta == -10.3:
            theta = theta_e_c
        f_ix = f_ix_override if f_ix_override is not None else cls.f_ix
        return BuildingComponent(
            orientation=orientation,
            component_type=cls.component_type,
            label=label,
            width_m=width_m,
            length_height_m=length_height_m,
            brutto_m2=brutto_m2,
            abzug_m2=abzug_m2 if not openings else 0.0,
            openings=list(openings),
            adjacent=cls.adjacent,
            theta_adjacent_c=theta,
            f_ix=f_ix,
            u_value=u,
            delta_u_tb=cls.delta_u_tb,
        )


class DachSparrendaemmung(Component):
    """Dachschräge (DA) mit Zwischensparrendämmung. Typisch für Nachrüstung ab WSchVO 1977 bis EnEV-Ära."""

    name = "Dach mit Sparrendämmung"
    component_type = ComponentType.DA
    label = "DA (Sparrendämmung)"
    u_value = 0.30


class DachAltbau(Component):
    """Dachschräge (DA) ungedämmt oder nur leichte Dämmung. Vor WSchVO 1977 bzw. älterer Bestand."""

    name = "Dach ungedämmt (Altbau)"
    component_type = ComponentType.DA
    label = "DA (Altbau)"
    u_value = 0.90


class DachModern(Component):
    """Dachschräge (DA) nach aktuellem GEG/EnEV-Neubaustandard (z.B. Aufsparrendämmung)."""

    name = "Dach nach GEG/EnEV (modern)"
    component_type = ComponentType.DA
    label = "DA (GEG)"
    u_value = 0.20


class AwAltbau(Component):
    """Außenwand (AW) ungedämmt. Vor WSchVO 1977 bzw. älterer Bestand."""

    name = "Außenwand ungedämmt (Altbau)"
    component_type = ComponentType.AW
    label = "AW (Altbau)"
    u_value = 1.40


class AwWsvo1977(Component):
    """Außenwand (AW) nach Wärmeschutzverordnung 1977 (Neubau ab Nov 1977)."""

    name = "Außenwand WSchVO 1977"
    component_type = ComponentType.AW
    label = "AW (WSchVO 77)"
    u_value = 1.00


class AwModern(Component):
    """Außenwand (AW) nach GEG/EnEV-Neubaustandard (EnEV 2002+ / GEG)."""

    name = "Außenwand nach GEG/EnEV (modern)"
    component_type = ComponentType.AW
    label = "AW (GEG)"
    u_value = 0.24


class AfAltbau(Component):
    """Außenfenster (AF), Einfachverglasung oder alter Kasten. Vor WSchVO 1977 / älterer Bestand."""

    name = "Außenfenster Altbau"
    component_type = ComponentType.AF
    label = "AF (Altbau)"
    u_value = 2.80


class AfModern(Component):
    """Außenfenster (AF), 2-Scheiben-Wärmeschutzverglasung. EnEV- bis GEG-typisch."""

    name = "Außenfenster modern (2-Scheiben)"
    component_type = ComponentType.AF
    label = "AF (modern)"
    u_value = 1.05


class AfPassivhaus(Component):
    """Außenfenster (AF) nach Passivhaus-Standard (3-Scheiben, hochwärmedämmend)."""

    name = "Außenfenster Passivhaus"
    component_type = ComponentType.AF
    label = "AF (Passivhaus)"
    u_value = 0.80


class DfAltbau(Component):
    """Dachfenster (DF), ältere Bauart. Vor WSchVO 1977 / älterer Bestand."""

    name = "Dachfenster Altbau"
    component_type = ComponentType.DF
    label = "DF (Altbau)"
    u_value = 2.50


class DfModern(Component):
    """Dachfenster (DF), wärmedämmend. EnEV-/GEG-typisch."""

    name = "Dachfenster modern"
    component_type = ComponentType.DF
    label = "DF (modern)"
    u_value = 1.00


class BaAltbau(Component):
    """Boden gegen Außenluft (BA): beheizte Fläche gegen Außenluft (z.B. Kellerdecke, Kriechkeller). Ungedämmt / älterer Bestand."""

    name = "Boden gegen Außenluft (Altbau)"
    component_type = ComponentType.BA
    label = "BA (Altbau)"
    u_value = 1.70


class BaModern(Component):
    """Boden gegen Außenluft (BA) mit Dämmung. GEG-/EnEV-Niveau."""

    name = "Boden gegen Außenluft (modern)"
    component_type = ComponentType.BA
    label = "BA (GEG)"
    u_value = 0.50


class HtwGedaemmt(Component):
    """Haustrennwand (HTW) zwischen Wohneinheiten (DHH). Gedämmt, grenzt an Nachbar (intern)."""

    name = "Haustrennwand gedämmt"
    component_type = ComponentType.HTW
    label = "HTW (DHH)"
    u_value = 0.30
    adjacent = AdjacentType.INTERNAL
    theta_adjacent_c = 10.9
    f_ix = 1.0


class Iw(Component):
    """Innenwand (IW) zwischen beheizten Räumen. Zeitunabhängig; theta_adjacent_c/f_ix ggf. pro Raum anpassen."""

    name = "Innenwand"
    component_type = ComponentType.IW
    label = "IW"
    u_value = 3.19
    adjacent = AdjacentType.INTERNAL
    theta_adjacent_c = 20.0
    f_ix = None


class Innentuer(Component):
    """Innentür (IT) zwischen beheizten Räumen. Standard, zeitunabhängig."""

    name = "Innentür (Standard)"
    component_type = ComponentType.IT
    label = "IT"
    u_value = 2.0
    adjacent = AdjacentType.INTERNAL
    theta_adjacent_c = 20.0
    f_ix = None


class InnentuerGedaemmt(Component):
    """Innentür (IT) mit besserer Wärmedämmung (z.B. zum unbeheizten Abstellraum)."""

    name = "Innentür gedämmt"
    component_type = ComponentType.IT
    label = "IT (gedämmt)"
    u_value = 1.0
    adjacent = AdjacentType.INTERNAL
    theta_adjacent_c = 20.0
    f_ix = None


class HaustuerAltbau(Component):
    """Außentür / Haustür (AT). Alte Bauart, vor WSchVO 1977 / älterer Bestand."""

    name = "Haustür Altbau"
    component_type = ComponentType.AT
    label = "AT (Altbau)"
    u_value = 2.80
    adjacent = AdjacentType.EXTERNAL
    theta_adjacent_c = -10.3
    f_ix = 1.0


class HaustuerModern(Component):
    """Außentür / Haustür (AT) nach EnEV-/GEG-Standard (wärmedämmend)."""

    name = "Haustür modern"
    component_type = ComponentType.AT
    label = "AT (modern)"
    u_value = 1.20
    adjacent = AdjacentType.EXTERNAL
    theta_adjacent_c = -10.3
    f_ix = 1.0


class HaustuerPassivhaus(Component):
    """Außentür / Haustür (AT) im Passivhaus-Standard."""

    name = "Haustür Passivhaus"
    component_type = ComponentType.AT
    label = "AT (Passivhaus)"
    u_value = 0.80
    adjacent = AdjacentType.EXTERNAL
    theta_adjacent_c = -10.3
    f_ix = 1.0


def create_component(
    component: type[Component],
    orientation: Orientation,
    brutto_m2: float = 0.0,
    abzug_m2: float = 0.0,
    width_m: float = 0.0,
    length_height_m: float | None = 0.0,
    theta_e_c: float = -10.3,
    u_value_override: float | None = None,
    label_override: str | None = None,
    theta_adjacent_c_override: float | None = None,
    f_ix_override: float | None = None,
    openings: Iterable[BuildingComponent] = (),
) -> BuildingComponent:
    """Build a BuildingComponent from a component class. Same as component(orientation, brutto_m2, ...)."""
    return component(
        orientation,
        brutto_m2,
        abzug_m2=abzug_m2,
        width_m=width_m,
        length_height_m=length_height_m,
        theta_e_c=theta_e_c,
        u_value_override=u_value_override,
        label_override=label_override,
        theta_adjacent_c_override=theta_adjacent_c_override,
        f_ix_override=f_ix_override,
        openings=openings,
    )


def list_components() -> list[tuple[type[Component], str, str]]:
    """Return (component_class, name, component_type) for all components, sorted by type then name."""
    out = [(cls, cls.name, cls.component_type.value) for cls in Component._registry]
    out.sort(key=lambda x: (x[2], x[1]))
    return out


def list_components_full() -> list[dict[str, object]]:
    """Return full preset data for all components (id, name, component_type, label, u_value, adjacent, theta_adjacent_c, f_ix, delta_u_tb), sorted by type then name."""
    out = []
    for cls in Component._registry:
        out.append(
            {
                "id": cls.__name__,
                "name": cls.name,
                "component_type": cls.component_type.value,
                "label": cls.label,
                "u_value": cls.u_value,
                "adjacent": cls.adjacent.value,
                "theta_adjacent_c": cls.theta_adjacent_c,
                "f_ix": cls.f_ix,
                "delta_u_tb": cls.delta_u_tb,
            }
        )
    out.sort(key=lambda x: (str(x["component_type"]), str(x["name"])))
    return out
