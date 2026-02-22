"""
Built-in example project: Wohneinheit 1 with all rooms (DG, OG1, EG).

Data from Heizlastberechnung-Korrigierte-Tabellen.md. Used when the CLI
is run without an input file. Kept separate from CLI and JSON parsing.
"""

from __future__ import annotations

from heizlastrechner.model import (
    Project,
    UsageUnit,
    Room,
    RoomType,
    Storey,
    BuildingComponent,
    Orientation,
    ComponentType,
    AdjacentType,
)
from heizlastrechner.components import (
    AfModern,
    AwAltbau,
    BaAltbau,
    DachSparrendaemmung,
    DfModern,
    HtwGedaemmt,
    Iw,
)


def get_example_project() -> Project:
    """Example project with all rooms of Wohneinheit 1 (DG, OG1, EG).
    Storeys provide common storey_height_m, ceiling_thickness_m and default FB/DE values."""
    theta_e = -10.3
    storeys = {
        "EG": Storey(
            id="EG",
            storey_height_m=2.58,
            ceiling_thickness_m=0.20,
            fb_theta_adjacent_c=10.0,
            fb_u_value=1.60,
            fb_f_ix=0.33,
            fb_adjacent=AdjacentType.EXTERNAL,
            de_theta_adjacent_c=20.0,
            de_u_value=0.97,
            de_adjacent=AdjacentType.INTERNAL,
        ),
        "OG1": Storey(
            id="OG1",
            storey_height_m=2.58,
            ceiling_thickness_m=0.20,
            fb_theta_adjacent_c=20.0,
            fb_u_value=0.97,
            fb_f_ix=0.0,
            fb_adjacent=AdjacentType.INTERNAL,
            de_theta_adjacent_c=20.0,
            de_u_value=0.97,
            de_adjacent=AdjacentType.INTERNAL,
        ),
        "DG": Storey(
            id="DG",
            storey_height_m=2.06,  # effective (mittlere) Höhe für Volumen V≈68,4 m³; First 3,3 m, Kniestock 0,42 m
            ceiling_thickness_m=0.20,
            add_default_de=False,
            add_default_fb=False,
        ),
    }
    eg_st, og1_st, dg_st = storeys["EG"], storeys["OG1"], storeys["DG"]

    unit = UsageUnit(number=5, name="Wohneinheit 1")

    # --- DG-R1
    dg_r1 = Room(
        id="DG-R1",
        name="Wohnraum Dach",
        floor="DG",
        room_width_m=5.57,
        room_length_m=6.60,
        room_type=RoomType.DACH,
        storey=dg_st,
    )
    dg_r1.components = [
        HtwGedaemmt(Orientation.O, width_m=18.38 / 2.06, length_height_m=None),
        AwAltbau(
            Orientation.W, width_m=18.38 / 2.06, length_height_m=None, openings=[AfModern(0.6)]
        ),
        DachSparrendaemmung(
            Orientation.N, width_m=6.60, length_height_m=4.02, openings=[DfModern(0.6)]
        ),
        DachSparrendaemmung(
            Orientation.S,
            width_m=6.60,
            length_height_m=4.02,
            openings=[DfModern(0.6), DfModern(0.6)],
        ),
    ]
    unit.rooms.append(dg_r1)

    # --- OG1-R1
    og1_r1 = Room(
        id="OG1-R1",
        name="Schlafen",
        floor="OG1",
        room_width_m=3.24,
        room_length_m=4.20,
        room_type=RoomType.SCHLAFEN,
        storey=og1_st,
    )
    og1_r1.components = [
        HtwGedaemmt(Orientation.O, width_m=11.49 / 2.58, length_height_m=None),
        AwAltbau(
            Orientation.N, width_m=9.23 / 2.58, length_height_m=None, openings=[AfModern(1.0)]
        ),
        Iw(Orientation.S, 9.23, f_ix_override=-0.13),
    ]
    unit.rooms.append(og1_r1)

    # --- OG1-R2 (North side is roof slope, not wall)
    og1_r2 = Room(
        id="OG1-R2",
        name="Schlafen 2",
        floor="OG1",
        room_width_m=3.28,
        room_length_m=4.20,
        room_type=RoomType.SCHLAFEN,
        storey=og1_st,
    )
    og1_r2.components = [
        HtwGedaemmt(Orientation.O, width_m=11.49 / 2.58, length_height_m=None),
        DachSparrendaemmung(Orientation.N, width_m=9.89 / 2.58, length_height_m=None),
        AwAltbau(
            Orientation.W, width_m=9.99 / 2.58, length_height_m=None, openings=[AfModern(1.5)]
        ),
        Iw(Orientation.S, 1.89),
        Iw(Orientation.S, 6.29, abzug_m2=1.7, theta_adjacent_c_override=15.0, f_ix_override=0.17),
    ]
    unit.rooms.append(og1_r2)

    # --- OG1-R3
    og1_r3 = Room(
        id="OG1-R3",
        name="Bad/Dusche/Umkl.",
        floor="OG1",
        room_width_m=3.70,
        room_length_m=3.12,
        room_type=RoomType.BAD,
        storey=og1_st,
    )
    og1_r3.components = [
        HtwGedaemmt(Orientation.O, width_m=7.43 / 2.58, length_height_m=None),
        Iw(Orientation.N, 8.81),
        Iw(Orientation.W, 7.43),
        AwAltbau(
            Orientation.S, width_m=3.33 / 2.58, length_height_m=None, openings=[AfModern(1.03)]
        ),
    ]
    unit.rooms.append(og1_r3)

    # --- OG1-R5
    og1_r5 = Room(
        id="OG1-R5",
        name="Abstellraum",
        floor="OG1",
        room_width_m=1.83,
        room_length_m=3.45,
        room_type=RoomType.ABSTELLRAUM,
        storey_height_m=2.27,
        ceiling_thickness_m=0.20,
        storey=og1_st,
        n_min_h1=None,
    )
    og1_r5.components = [
        HtwGedaemmt(Orientation.O, width_m=3.79 / 2.27, length_height_m=None),
        Iw(Orientation.N, 7.14, abzug_m2=1.5),
        AwAltbau(
            Orientation.S, width_m=7.14 / 2.27, length_height_m=None, openings=[AfModern(1.5)]
        ),
        BuildingComponent(
            Orientation.H,
            ComponentType.DE,
            "",
            0,
            0,
            6.31,
            0,
            [],
            AdjacentType.EXTERNAL,
            theta_e,
            1.0,
            0.97,
            0,
        ),
    ]
    unit.rooms.append(og1_r5)

    # --- EG-R1 (South wall all interior)
    eg_r1 = Room(
        id="EG-R1",
        name="Wohnraum",
        floor="EG",
        room_width_m=4.11,
        room_length_m=6.67,
        room_type=RoomType.WOHNRAUM,
        storey=eg_st,
    )
    eg_r1.components = [
        HtwGedaemmt(Orientation.O, width_m=11.27 / 2.58, length_height_m=None),
        AwAltbau(
            Orientation.N, width_m=18.76 / 2.58, length_height_m=None, openings=[AfModern(3.4)]
        ),
        AwAltbau(
            Orientation.W, width_m=11.27 / 2.58, length_height_m=None, openings=[AfModern(1.6)]
        ),
        Iw(Orientation.S, 18.76),
    ]
    unit.rooms.append(eg_r1)

    # --- EG-R2
    eg_r2 = Room(
        id="EG-R2",
        name="Essen",
        floor="EG",
        room_width_m=5.13,
        room_length_m=3.24,
        room_type=RoomType.ESSEN,
        storey=eg_st,
    )
    eg_r2.components = [
        HtwGedaemmt(Orientation.O, width_m=13.36 / 2.58, length_height_m=None),
        AwAltbau(
            Orientation.W, width_m=4.39 / 2.58, length_height_m=None, openings=[AfModern(1.40)]
        ),
        Iw(Orientation.N, 9.16, abzug_m2=1.6),
        Iw(Orientation.S, 9.00, abzug_m2=1.9),
    ]
    unit.rooms.append(eg_r2)

    # --- EG-R4
    eg_r4 = Room(
        id="EG-R4",
        name="WC-Raum",
        floor="EG",
        room_width_m=1.80,
        room_length_m=2.18,
        room_type=RoomType.WC,
        storey=eg_st,
    )
    eg_r4.components = [
        HtwGedaemmt(Orientation.O, width_m=7.84 / 2.58, length_height_m=None),
        Iw(Orientation.N, 4.64),
        AwAltbau(Orientation.W, width_m=7.84 / 2.58, length_height_m=None),
        AwAltbau(
            Orientation.S, width_m=4.14 / 2.58, length_height_m=None, openings=[AfModern(0.5)]
        ),
        BaAltbau(Orientation.H, 3.9),
    ]
    unit.rooms.append(eg_r4)

    # --- EG-R5
    eg_r5 = Room(
        id="EG-R5",
        name="Wohnraum 2",
        floor="EG",
        room_width_m=3.23,
        room_length_m=4.47,
        room_type=RoomType.WOHNRAUM,
        storey=eg_st,
    )
    eg_r5.components = [
        HtwGedaemmt(Orientation.O, width_m=17.7 / 2.58, length_height_m=None),
        Iw(Orientation.N, 7.28, abzug_m2=1.9),
        AwAltbau(
            Orientation.W,
            width_m=9.56 / 2.58,
            length_height_m=None,
            openings=[AfModern(1.3), AfModern(1.3)],
            u_value_override=0.8,
        ),
        Iw(Orientation.S, 8.07, abzug_m2=1.9),
        BuildingComponent(
            Orientation.H,
            ComponentType.DE,
            "",
            0,
            0,
            14.44,
            0,
            [],
            AdjacentType.EXTERNAL,
            theta_e,
            1.0,
            0.3,
            0,
        ),
    ]
    unit.rooms.append(eg_r5)

    # --- EG-R6
    eg_r6 = Room(
        id="EG-R6",
        name="Wohnraum 3",
        floor="EG",
        room_width_m=3.23,
        room_length_m=4.52,
        room_type=RoomType.WOHNRAUM,
        storey=eg_st,
    )
    eg_r6.components = [
        HtwGedaemmt(Orientation.O, width_m=12.81 / 2.58, length_height_m=None),
        Iw(Orientation.N, 8.07, abzug_m2=1.9),
        AwAltbau(
            Orientation.W,
            width_m=11.51 / 2.58,
            length_height_m=None,
            openings=[AfModern(1.3)],
            u_value_override=0.8,
        ),
        AwAltbau(Orientation.S, width_m=9.97 / 2.58, length_height_m=None, u_value_override=0.8),
        BuildingComponent(
            Orientation.H,
            ComponentType.DE,
            "",
            0,
            0,
            14.60,
            0,
            [],
            AdjacentType.EXTERNAL,
            theta_e,
            1.0,
            0.3,
            0,
        ),
    ]
    unit.rooms.append(eg_r6)

    project = Project(
        project_id="ID_115986", description="Bespielprojekt – alle Räume", storeys=storeys
    )
    project.usage_units.append(unit)
    return project
