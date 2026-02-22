from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from heizlastrechner.model import (
    AdjacentType,
    BuildingComponent,
    ComponentType,
    Orientation,
    Project,
    Room,
    Storey,
    UsageUnit,
)

GBXML_NS = "http://www.gbxml.org/schema"


def _tag(name: str) -> str:
    return f"{{{GBXML_NS}}}{name}" if GBXML_NS else name


def _text(el: ET.Element | None, default: str = "") -> str:
    return (el.text or "").strip() if el is not None else default


def _float(el: ET.Element | None, default: float = 0.0) -> float:
    if el is None or el.text is None:
        return default
    try:
        return float(el.text.strip())
    except ValueError:
        return default


def _surface_type_to_component(surface_type: str) -> tuple[ComponentType, Orientation]:
    mapping = {
        "ExteriorWall": (ComponentType.AW, Orientation.N),
        "InteriorWall": (ComponentType.IW, Orientation.N),
        "Roof": (ComponentType.DA, Orientation.H),
        "Ceiling": (ComponentType.DE, Orientation.H),
        "InteriorFloor": (ComponentType.DE, Orientation.H),
        "ExposedFloor": (ComponentType.FB, Orientation.H),
        "SlabOnGrade": (ComponentType.FB, Orientation.H),
        "UndergroundWall": (ComponentType.AW, Orientation.N),
        "UndergroundSlab": (ComponentType.FB, Orientation.H),
        "UndergroundCeiling": (ComponentType.DE, Orientation.H),
        "RaisedFloor": (ComponentType.FB, Orientation.H),
        "Shade": (ComponentType.AW, Orientation.N),
        "Air": (ComponentType.IW, Orientation.N),
    }
    ct, orient = mapping.get(surface_type, (ComponentType.AW, Orientation.N))
    return ct, orient


def _azimuth_to_orientation(azimuth_deg: float) -> Orientation:
    a = azimuth_deg % 360
    if a < 45 or a >= 315:
        return Orientation.N
    if a < 135:
        return Orientation.E
    if a < 225:
        return Orientation.S
    return Orientation.W


def _surface_area(surface_el: ET.Element) -> float:
    rect = surface_el.find(_tag("RectangularGeometry"))
    if rect is not None:
        w = _float(rect.find(_tag("Width")))
        h = _float(rect.find(_tag("Height")))
        if w > 0 and h > 0:
            return round(w * h, 2)
    planar = surface_el.find(_tag("PlanarGeometry"))
    if planar is not None:
        poly = planar.find(_tag("PolyLoop"))
        if poly is not None:
            points = []
            for cp in poly.findall(_tag("CartesianPoint")):
                coords = cp.findall(_tag("Coordinate"))
                if len(coords) >= 3:
                    points.append((_float(coords[0]), _float(coords[1]), _float(coords[2])))
            if len(points) >= 3:
                area = 0.0
                for i in range(len(points)):
                    j = (i + 1) % len(points)
                    area += points[i][0] * (points[j][1] - points[i][1])
                return round(abs(area) / 2.0, 2)
    return 0.0


def _surface_azimuth(surface_el: ET.Element) -> float | None:
    rect = surface_el.find(_tag("RectangularGeometry"))
    if rect is not None:
        az = rect.find(_tag("Azimuth"))
        if az is not None and az.text:
            try:
                return float(az.text.strip())
            except ValueError:
                pass
    return None


def _build_u_value_map(root: ET.Element) -> dict[str, float]:
    out: dict[str, float] = {}
    for const in root.iter(_tag("Construction")):
        cid = const.get("id")
        if not cid:
            continue
        u_el = const.find(_tag("U-value"))
        if u_el is not None and u_el.text:
            try:
                out[cid] = float(u_el.text.strip())
                continue
            except ValueError:
                pass
        r_total = 0.0
        for layer_ref in const.findall(_tag("LayerId")):
            layer_id = layer_ref.get("layerIdRef") or _text(layer_ref)
            if not layer_id:
                continue
            for layer in root.iter(_tag("Layer")):
                if layer.get("id") == layer_id:
                    for mat_ref in layer.findall(_tag("MaterialId")):
                        mat_id = mat_ref.get("materialIdRef") or _text(mat_ref)
                        if not mat_id:
                            continue
                        for mat in root.iter(_tag("Material")):
                            if mat.get("id") == mat_id:
                                r_el = mat.find(_tag("R-value"))
                                th_el = mat.find(_tag("Thickness"))
                                cond_el = mat.find(_tag("Conductivity"))
                                if r_el is not None and r_el.text:
                                    try:
                                        r_total += float(r_el.text.strip())
                                    except ValueError:
                                        pass
                                elif th_el is not None and cond_el is not None:
                                    try:
                                        th = float(th_el.text.strip())
                                        cond = float(cond_el.text.strip())
                                        if cond > 0:
                                            r_total += th / cond
                                    except (ValueError, TypeError):
                                        pass
                                break
                    break
        if r_total > 0:
            out[cid] = round(1.0 / r_total, 2)
    return out


def _default_u_for_type(component_type: ComponentType) -> float:
    defaults = {
        ComponentType.AW: 1.4,
        ComponentType.AF: 1.05,
        ComponentType.IW: 3.19,
        ComponentType.DA: 0.3,
        ComponentType.DE: 0.97,
        ComponentType.FB: 1.6,
    }
    return defaults.get(component_type, 1.0)


def load_project_gbxml(path: Path | str) -> Project:
    tree = ET.parse(path)
    root = tree.getroot()
    campus = root.find(_tag("Campus"))
    if campus is None:
        campus = root
    building = campus.find(_tag("Building"))
    if building is None:
        building = campus
    building_id = building.get("id", "")
    project = Project(
        project_id=building_id or "gbxml-import",
        description="Imported from gbXML",
        address=_text(building.find(_tag("StreetAddress"))),
    )
    u_values = _build_u_value_map(root)
    storeys: dict[str, Storey] = {}
    for level in building.findall(_tag("BuildingStorey")):
        sid = level.get("id") or _text(level.find(_tag("Level")))
        if sid:
            storeys[sid] = Storey(
                id=sid,
                storey_height_m=2.5,
                ceiling_thickness_m=0.2,
            )
    spaces_by_id: dict[str, ET.Element] = {}
    for space in building.iter(_tag("Space")):
        sid = space.get("id")
        if sid:
            spaces_by_id[sid] = space
    surfaces_by_space: dict[str, list[ET.Element]] = {}
    for surface in root.iter(_tag("Surface")):
        for adj in surface.findall(_tag("AdjacentSpaceId")):
            ref = adj.get("spaceIdRef")
            if ref and ref in spaces_by_id:
                surfaces_by_space.setdefault(ref, []).append(surface)
                break
    unit = UsageUnit(number=1, name="Building")
    for space_id, space_el in spaces_by_id.items():
        name = _text(space_el.find(_tag("Name"))) or space_id
        volume = _float(space_el.find(_tag("Volume")))
        area = _float(space_el.find(_tag("Area")))
        storey_ref = space_el.get("buildingStoreyIdRef") or _text(space_el.find(_tag("Level")))
        floor_id = storey_ref or "Level0"
        if floor_id not in storeys:
            storeys[floor_id] = Storey(
                id=floor_id,
                storey_height_m=2.5,
                ceiling_thickness_m=0.2,
            )
        storey = storeys[floor_id]
        if area <= 0 and volume > 0:
            area = round(volume ** (2.0 / 3.0), 2)
        if area <= 0:
            area = 10.0
        width = length = round(area**0.5, 2)
        room = Room(
            id=space_id,
            name=name,
            floor=floor_id,
            room_width_m=width,
            room_length_m=length,
            storey=storey,
            components=[],
        )
        for surf_el in surfaces_by_space.get(space_id, []):
            stype = surf_el.get("surfaceType") or ""
            if not stype:
                surf_type_el = surf_el.find(_tag("SurfaceType"))
                if surf_type_el is not None and surf_type_el.text:
                    stype = surf_type_el.text.strip()
            if not stype:
                adj_list = surf_el.findall(_tag("AdjacentSpaceId"))
                first_adj = adj_list[0] if adj_list else None
                stype = (
                    first_adj.get("surfaceType", "ExteriorWall")
                    if first_adj is not None
                    else "ExteriorWall"
                )
            comp_type, orient = _surface_type_to_component(stype)
            az = _surface_azimuth(surf_el)
            if az is not None and orient != Orientation.H:
                orient = _azimuth_to_orientation(az)
            area_m2 = _surface_area(surf_el)
            if area_m2 <= 0:
                continue
            cid_ref = surf_el.get("constructionIdRef")
            u_val = (
                u_values.get(cid_ref, _default_u_for_type(comp_type))
                if cid_ref
                else _default_u_for_type(comp_type)
            )
            adjacent = (
                AdjacentType.INTERNAL
                if comp_type == ComponentType.IW or "Interior" in stype
                else AdjacentType.EXTERNAL
            )
            theta_adj = 20.0 if adjacent == AdjacentType.INTERNAL else -10.3
            f_ix = 0.0 if adjacent == AdjacentType.INTERNAL else 1.0
            openings: list[BuildingComponent] = []
            for open_el in surf_el.findall(_tag("Opening")):
                open_area = _surface_area(open_el)
                if open_area > 0:
                    openings.append(
                        BuildingComponent(
                            orientation=orient,
                            component_type=ComponentType.AF,
                            label="AF",
                            brutto_m2=open_area,
                            abzug_m2=0.0,
                            openings=[],
                            adjacent=AdjacentType.EXTERNAL,
                            theta_adjacent_c=-10.3,
                            f_ix=1.0,
                            u_value=1.05,
                        )
                    )
            abzug = sum(o.brutto_m2 for o in openings)
            room.components.append(
                BuildingComponent(
                    orientation=orient,
                    component_type=comp_type,
                    label=stype,
                    brutto_m2=area_m2,
                    abzug_m2=abzug,
                    openings=openings,
                    adjacent=adjacent,
                    theta_adjacent_c=theta_adj,
                    f_ix=f_ix,
                    u_value=u_val,
                )
            )
        unit.rooms.append(room)
    project.usage_units.append(unit)
    project.storeys = storeys
    return project


class GbxmlImporter:
    def load(self, path: Path | str) -> Project:
        return load_project_gbxml(path)
