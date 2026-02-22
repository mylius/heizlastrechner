# Heizlastrechner

Heating load calculation (**Heizlastberechnung**) according to **DIN EN 12831**, with Markdown report output in the style of official software (e.g. TGAHeizlast / RAUMHEIZLAST).

## Features

- **Standard-Transmissionswärmeverlust** per building component:  
  Φ_T,k = A_k · U_k · f_ix · (θ_i − θ_adj)
- **Standard-Lüftungswärmeverlust** from air volume flow:  
  Φ_V = q_V · ρ·c_p · (θ_i − θ_supply)
- **Normheizlast** per room and per usage unit
- **Party wall (Haustrennwand, HTW)** to neighboring buildings: per DIN EN 12831-1, transmission to adjacent buildings uses a **temperature correction factor f_ix** (e.g. **0.3**) with the **design outdoor temperature** θ_e, so Φ_T,k = A_k · U_k · f_ix · (θ_i − θ_e). The norm does **not** give a fixed "10.9 °C"; that value is the **effective adjacent temperature** from the formula **θ_adj,eff = θ_i − f_ix·(θ_i − θ_e)** (with θ_i = 20 °C, θ_e = −10.3 °C, f_ix = 0.3 → 10.9 °C). The example uses θ_adj = 10.9 °C and f_ix = 1 so the report matches the usual layout (angrenz. Temp. +10.9 °C). For other θ_e or f_ix, recalculate θ_adj,eff.
- **Markdown or PDF report** with:
  - Berechnungsparameter (θ_e), optional Adresse
  - Checkliste Vereinbarungen, **Zonenübersicht** (all rooms with A_NGI, V_i, θ_i, Φ_T, Φ_V, Φ_HL)
  - Per-room: Abmessungen, full transmission table, Lüftung, Normheizlast
  - **Ergebnis Zusammenstellung Nutzungseinheiten** (one table: one row per Wohneinheit + Summe Gebäude gesamt)
- **Room type (Raumart)** drives default design temperature θ_i when `theta_i_c` is omitted in JSON (e.g. Bad → 24 °C, Abstellraum → 15 °C)
- **Multiple usage units** per building; building total (Summe) in Ergebniszusammenstellung

## Install

From the project root.

**With uv** (recommended):

```bash
uv sync
```

This installs the package in editable mode and dev dependencies (pytest, ruff, pre-commit). For PDF or XLSX support:

```bash
uv sync --extra pdf
uv sync --extra xlsx
```

**With pip:**

```bash
pip install -e .
pip install -e ".[pdf]"   # optional: PDF export
pip install -e ".[xlsx]"  # optional: Excel import/export and template
```

To run without installing (e.g. in a sandbox), set `PYTHONPATH=src` and run the module:

```bash
cd /path/to/heizlastrechner
PYTHONPATH=src python -m heizlastrechner.cli -o report.md
```

### Project layout

- `src/heizlastrechner/` – main package: `model`, `calc`, `components` (domain); `ports/` (importer/exporter protocols); `adapters/importers/` (gbXML, XLSX), `adapters/exporters/` (Markdown, PDF); `app/` (CLI wiring, factory).
- `examples/` – sample inputs and templates (tracked in git).
- `exports/` – generated reports (local only; ignored by git).

### Generated reports

Reports written with `-o exports/...` are kept in `exports/`. That directory is git-ignored so generated files stay local and do not clutter the repo.

### Linting and pre-commit

Ruff is used for lint and format; type hints are enforced in Python 3.10 style (PEP 585/604). With uv, dev deps are already installed after `uv sync`. Enable the pre-commit hook:

```bash
pre-commit install
```

With pip: `pip install -e ".[dev]"` then `pre-commit install`. Run manually: `ruff check src/ tests/` and `ruff format src/ tests/`.

## Usage

### Command line

Run with the built-in example (one room EG-R1, similar to the official RAUMHEIZLAST example):

```bash
heizlastrechner -o report.md
```

With a JSON input file:

```bash
heizlastrechner project.json -o exports/Heizlastberechnung.md --theta-e -10.3
```

PDF output (requires `pip install heizlastrechner[pdf]`):

```bash
heizlastrechner -o Heizlastberechnung.pdf
```

Options:

- `--insulated`: Use insulated EG floors default (6 cm Resol, U 0.3) and default output `exports/Heizlastberechnung-Insulated.md`
- `--output`, `-o`: Output path: `.md` or `.pdf` (default: `exports/Heizlastberechnung.md`, or `...-Insulated.md` with `--insulated`)
- `--theta-e`: Design outdoor temperature in °C (default: -10.3)
- `--compact`: Omit per-room transmission tables (only checklist and unit totals)

### Python API

Use **component presets** (e.g. `AwAltbau`, `DfModern`) for U-value, adjacent, f_ix; override with keyword args if needed. Call a preset with orientation and area (or width/length_height); use `openings=[...]` for windows/doors in a wall.

```python
from heizlastrechner import (
    Project, UsageUnit, Room, Orientation,
    AwAltbau, DfModern,
    CalculationParams,
    run_calculation_and_report,
)

room = Room(
    id="EG-R1",
    name="Wohnraum",
    floor="EG",
    room_width_m=4.01,
    room_length_m=6.67,
    storey_height_m=3.76,
    ceiling_thickness_m=0.20,
    theta_i_c=20.0,
    n_min_h1=0.5,
    q_v_env_min_m3h=72.53,
)
room.components = [
    AwAltbau(Orientation.W, width_m=7.27, length_height_m=3.76, openings=[DfModern(3.4)]),
]

unit = UsageUnit(number=5, name="Wohneinheit 1")
unit.rooms.append(room)
project = Project(project_id="MyProject", description="Heizlastberechnung")
project.usage_units.append(unit)

params = CalculationParams(theta_e_c=-10.3)
run_calculation_and_report(project, params, "output.md")
```

All presets: `list_components()` returns `(component_class, name, component_type)`; see `src/heizlastrechner/components.py`.

### Templates and component presets

- **JSON**: Sample input in `examples/` (e.g. `examples/eg_r1_example.json`).
- **Excel**: Generate a workbook with sheets Project, Storeys, UsageUnits, Rooms, **Bauteile** (component presets), Orientations, Components. Run:
  ```bash
  heizlastrechner --write-xlsx-template Heizlastrechner_Vorlage.xlsx
  ```
  The **Bauteile** sheet lists all built-in component presets (name, component_type, u_value, adjacent, etc.). Presets are defined in `src/heizlastrechner/components.py` (`list_components_full()`). In the **Components** sheet you reference a preset by name in the `component_preset` column instead of filling every field.

### JSON input format

For `heizlastrechner project.json`, the JSON structure is:

```json
{
  "project_id": "ID_115986",
  "description": "Eigentümer Projekt",
  "address": "Musterstraße 1, 12345 Ort",
  "usage_units": [
    {
      "number": 5,
      "name": "Wohneinheit 1",
      "rooms": [
        {
          "id": "EG-R1",
          "name": "Wohnraum",
          "floor": "EG",
          "room_width_m": 4.01,
          "room_length_m": 6.67,
          "storey_height_m": 3.76,
          "ceiling_thickness_m": 0.2,
          "theta_i_c": 20,
          "n_min_h1": 0.5,
          "q_v_env_min_m3h": 72.53,
          "components": [
            {
              "orientation": "W",
              "component_type": "AW",
              "width_m": 7.27,
              "length_height_m": 3.76,
              "brutto_m2": 27.3,
              "abzug_m2": 3.4,
              "adjacent": "e",
              "theta_adjacent_c": -10.3,
              "f_ix": 1.0,
              "u_value": 1.3,
              "delta_u_tb": 0.1
            }
          ]
        }
      ]
    }
  ]
}
```

**Sleek variant (Excel, floor + preset):** Define **Storeys** (floors) and **Rooms** with a `floor` dropdown; then in **Components** add rows with `room_id`, `orientation`, `component_preset` (choose a name from the Bauteile sheet), and `brutto_m2` (and optionally `abzug_m2`). The preset supplies component_type, u_value, adjacent, theta_adjacent_c, f_ix; override with `u_value_override`, `label_override`, etc. if needed.

- **adjacent**: `"e"` (external) or `"ij"` (internal).
- **orientation**: `N`, `S`, `E`, `W`, `O`, `H`.
- **component_type**: `AW`, `AF`, `IW`, `IT`, `DE`, `DA`, `DF`, `FB`, `HTW`, `BA`.
- **Area**: use `brutto_m2`, or `width_m` and `length_height_m` (for walls, omit or null `length_height_m` to use room height).
- **Abzug**: use `abzug_m2`, or `openings`: list of `{width_m, height_m, optional area_m2}` (windows/doors).
- Optional per room: `room_type` (Raumart: one of `Wohnraum`, `Schlafen`, `Bad`, `Küche`, `Abstellraum`, `Flur`, `WC`, `Keller`, `Dach`, `Essen`; also used to derive default θ_i if `theta_i_c` is omitted); `heating_up_allowance_w` (Aufheizzuschlag [W]).
- Optional on project: `address` (shown in report header).

### How to add a new importer or exporter

1. Implement the port: for an importer, implement `ProjectImporter` (method `load(path) -> Project`); for an exporter, implement `ReportExporter` (method `export(project, output_path, params, *, include_room_pages=...)`).
2. Put the implementation in `adapters/importers/` or `adapters/exporters/` and register it in `app/factory.py` (`get_importer_for_source` or `get_exporter_for_path`).
3. Add a smoke or contract test in `tests/`.

## References

- DIN EN 12831 (heating systems in buildings – method for calculation of the design heat load)
- Official example layout: RAUMHEIZLAST DIN EN 12831 (e.g. Hottgenroth TGAHeizlast)
