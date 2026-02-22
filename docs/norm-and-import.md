# Norm compliance and construction file import

## 1. Do we export and accept all required/relevant information (DIN EN 12831)?

### What the norm expects (EN 12831-1:2017 / DIN)

- **Design heat load** = transmission losses + ventilation losses + (optionally) **heating-up allowance** (Aufheizzuschlag) for interrupted operation.
- **Inputs**: building/room division, design temperatures (internal, external), **U-values** for all envelope components, **ventilation** (minimum air exchange, infiltration, external air terminals), **temperature correction factors** (e.g. unheated adjacent rooms, neighboring buildings).
- **Outputs**: Room-level and building/unit-level design heat load; typically a **RAUMHEIZLAST**-style report with room list, dimensions, transmission table per room, ventilation, and totals.

### What we export (output)

| Item | In report? | Note |
|------|------------|------|
| Project ID / description, date | Yes | Header |
| **Design outdoor temperature θ_e** | **Yes** | In "Berechnungsparameter" section in report header. |
| Checklist: Geschoss, Nr, Bezeichnung, Raumart, θ_i, n_min | Yes | Raumart from `room_type`; if empty, uses room name. |
| Per room: Kopfangaben, θ_i,ausleg, Abmessungen (b_i, l_i, A_NGI, h_G,i, d_i, h_i, V_i) | Yes | |
| Per room: full transmission table (Orientierung, Bauteil, Breite, L/H, Brutto, Abzug, A_k, grenzt an, θ_adj, f_ix, U_k, ΔU_TB, U_korr, Φ_T,k), Σ Φ_T,stand,i | Yes | |
| Per room: q_V,min,i, Φ_V,env/min,i, Σ Φ_V, Φ_HL,i | Yes | |
| Unit totals: Σ Φ_T, Σ Φ_V, Normheizlast | Yes | |
| **Heating-up allowance (Aufheizzuschlag)** | **Yes** | Optional per-room `heating_up_allowance_w`; added to Φ_HL and shown in report when set. |
| **Building total** (if several usage units) | Yes | One "Ergebnis Zusammenstellung Nutzungseinheiten" table: one row per unit + Summe (Gebäude gesamt). |
| **Zonenübersicht** (room summary table) | Yes | Section "2. Zonenübersicht" with all rooms: Geschoss, Nr., Bezeichnung, Raumart, A_NGI, V_i, θ_i, n_min, Φ_T, Φ_V, Φ_HL. |
| **Address** | Yes | Optional `address` on Project; shown in report header. |

**Status:** θ_e in "Berechnungsparameter"; Raumart from `room_type`; θ_i can be derived from `room_type` when omitted in JSON; optional Aufheizzuschlag; one Ergebniszusammenstellung table (all units + Summe); Zonenübersicht; address.

### What we accept (input)

| Item | In model? | Note |
|------|-----------|------|
| Rooms: id, name, floor, dimensions, storey height, ceiling thickness | Yes | |
| Storeys: defaults for FB/DE (U, θ_adj, f_ix) | Yes | |
| Design internal temp θ_i, comfort offset Δθ_comf | Yes | |
| Ventilation: n_min [1/h], or q_V,env/min [m³/h] | Yes | Single value per room; norm can split (Leckage, ALD, Mindestluft). |
| Components: orientation, type, label, dimensions, brutto, abzug, adjacent, θ_adj, f_ix, U_k, ΔU_TB | Yes | |
| **Design outdoor temperature θ_e** | Yes | Global only (CalculationParams). |
| **Room type (Raumart)** as separate field | Yes | `room_type` on Room: enum `RoomType` (Wohnraum, Schlafen, Bad, Küche, Abstellraum, Flur, WC, Keller, Dach, Essen); optional in JSON (string value). When set, used to derive default θ_i if `theta_i_c` is omitted. |
| **Heating-up allowance** parameters | Yes | `heating_up_allowance_w` on Room; optional in JSON. |
| **Address** | Yes | `address` on Project; optional in JSON. |
| **Pipe/installation losses** (DIN EN 12831-2) | No | System design; out of scope for space heating load only. |

So: we cover the **core** of EN 12831-1 (transmission + ventilation → design heat load per room and per unit). Implemented: θ_e in report; optional Raumart and Aufheizzuschlag; building total. Ventilation remains simplified (one q_V or n_min per room).

### How ventilation heat loss is calculated in the norm (EN 12831-1)

- **Eq. 32a (DIN SPEC 12831-1):** Ventilation heat loss Φ_V = q_V × (ρ·c_p) × (θ_i − θ_supply). With ρ·c_p = 0.34 Wh/(m³K): Φ_V [W] = q_V [m³/h] × 0.34 × Δθ.
- **Eq. 32b / 17:** The external air volume flow q_V into the room is the sum of:
  - minimum air exchange **required by use** (Mindestluftwechsel);
  - air through the **building envelope** (infiltration, Leckagen; and if applicable external air terminals);
  - air through **large openings** (e.g. regularly opened doors).
  The norm states that either the minimum-by-use flow or the infiltration flow is applied (the one that is governing), not necessarily both added.
- **Eq. 33:** The minimum air flow **required by use** is: **q_V,min,i = n_min × V_i**, where:
  - n_min = minimum air change rate [1/h] for the room (air quality, hygiene, comfort);
  - V_i = interior volume of the room [m³].
  So **q_V,min,i [m³/h] = n_min [1/h] × V_i [m³]**.

The norm does not fix a single n_min for all rooms. In practice (e.g. DIN/Beiblatt, Haustec): for simple residential rooms the norm is often interpreted as **“at least half the room volume per hour”**, i.e. **n_min = 0.5 1/h**. Room-type-specific values are used in many tools (e.g. Wohnraum/Schlafen/Bad/WC 0.5; Küche sometimes 1.0 for small volume; Abstellraum/Flur 0). Infiltration can be calculated separately (envelope tightness, height, location); the design value is then taken as the **greater** of (minimum by use) and (infiltration) where applicable.

**In this project:** If `q_v_env_min_m3h` is not set, we **compute** q_V,min,i as **V_i × n_min**, with n_min from `n_min_h1` if set, otherwise from **room type** (`default_n_min_for_room_type`): Abstellraum 0, others 0.5. So the norm’s usual formula q_V = n_min × V_i is applied; only n_min (or the final q_V) can be overridden by the user.

---

## 2. Construction file formats and import

### Formats that combine building data with “blueprint” information

- **gbXML** (Green Building XML): widely used for **energy/BEM** (Building Energy Modeling). Contains **Spaces** (rooms/zones) with volume, area, and **Surfaces** (walls, roofs, floors, etc.) with surface type (ExteriorWall, InteriorWall, Roof, ExposedFloor, …), area, and reference to **Construction** (layers/materials). U-values are often derived from construction layers, not always a single U. Supports zones, sometimes infiltration/ventilation. Export from many CAD/BIM and energy tools (Revit, ArchiCAD, DesignBuilder, etc.).
- **IFC** (Industry Foundation Classes): **BIM** exchange format (geometry + properties). Contains spaces, building elements, and can carry thermal/property sets. More generic and heavier; extraction of “room + envelope surfaces + U-values” requires more mapping and often an IFC library (e.g. python-ifcopenshell).

So yes: there are standard formats (especially **gbXML**) that store room/envelope data in a form that can support heating load calculations, often in combination with drawings (same BIM model that produces plans).

### Would gbXML/IFC import make sense?

**Yes, as a partial import / starting point.**

- **Use case:** Engineer has a BIM or energy model (Revit, ArchiCAD, etc.) and gets a gbXML (or IFC). Instead of retyping rooms and surfaces, they **import** → get rooms (volume, area) and envelope surfaces (type, area, possibly construction/U) → then complete or correct data in heizlastrechner (U-values, f_ix, θ_adj, ventilation, component types).
- **What gbXML can provide:** Space names, volumes, floor areas; Surface list per space with type (e.g. ExteriorWall, Roof, ExposedFloor) and area; optional Construction with layers → U-value. That maps **partially** to our model: Space → Room (id, name, dimensions/volume); Surface → BuildingComponent (orientation inferred from surface type, area, component type from mapping).
- **What’s usually missing or different:**  
  - DIN-specific **Bauteil** types (DA, AF, DF, HTW, etc.) and **orientation** (N/S/E/W) – gbXML has surface type and geometry, not necessarily “Dachfläche Nord”.  
  - **f_ix**, **θ_adj** (e.g. HTW to neighbor 10.9 °C), **ΔU_TB**.  
  - **Ventilation** (n_min, q_V) – sometimes in gbXML, often not or different.  
  - **Abzugsfläche** (window/door in wall) – possible if openings are modeled as child surfaces.  
  So import would be **best-effort**: create Room + components from Spaces/Surfaces, map surface types to our ComponentType and Orientation where possible, fill U from Construction if available; **leave the rest for the user** (or defaults).

**Practical approach:** Add an optional **gbXML import** (e.g. `load_project_gbxml(path)` or CLI `--from-gbxml`): parse Spaces and Surfaces, map to `Project`/`Room`/`BuildingComponent`, then let the user run the normal calculation/report and edit JSON or use the API to complete. IFC can follow later if needed (often via ifcopenshell and similar mapping). That way the product accepts the kind of file engineers already have (gbXML with the building/blueprint-related data) and reduces double entry while staying within the current, simple data model.
