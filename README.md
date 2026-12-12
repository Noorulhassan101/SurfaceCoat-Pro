# SurfaceCoat Pro

A Windows desktop application for selecting, analyzing, comparing and optimizing
surface coating materials by corrosion resistance, wear resistance, coating
thickness and estimated cost.

Semester project for CSC-214 MATLAB and Python (B.Sc. Metallurgy & Materials
Engineering).

## Features

- **Dashboard**: microstructure banner, a coating library shown as
  periodic-table-style tiles, a cross-section of the current coating system,
  and the workflow as a process route. Light and dark appearance.
- **Material database** (SQLite + pandas): Zinc, Nickel, Chromium, Zinc-Nickel,
  Ni-Cr, Alumina, Zirconia, TiN, CrN and WC-Co, each value stored with its unit,
  data label (published / illustrative / estimated / experimental), source and
  test conditions.
- **Material selection**: substrate (Steel, Aluminum), coating, environment
  (Atmospheric, Marine, Industrial) and application (Corrosion Protection, Wear
  Resistance, General Protection). Substrate and environment filter the
  suitable coatings.
- **Thickness analysis**: µm / mm input with conversion, validation against the
  typical range, coating volume and material required, thickness vs cost graph.
- **Corrosion rate calculator** (weight-loss method).
- **Wear calculator** (Archard equation).
- **Cost calculator**.
- **Optimization**: user weights for corrosion, wear and cost, 0-100
  normalization, weighted ranking, recommendation with explanation. Coatings
  with missing or non-comparable data are excluded and the reason is shown.
- **Your own measurements**: save corrosion and wear results as experimental
  data; they take priority over database values in the ranking.
- **Charts** (Matplotlib, embedded in the window): hardness, corrosion rate,
  wear performance, thickness vs cost and optimization scores. Hover a bar to
  read its exact value.
- **Coating cross-section diagrams**: environment, coating layer (with its
  thickness) and substrate microstructure, redrawn as the selection changes.
- **Error handling**: invalid inputs show a message next to the form;
  unexpected errors are logged to `surfacecoat.log` and the app keeps running.
- **PDF report** (ReportLab) with all inputs, results, charts, ranking,
  recommendation, data sources and limitations.

## Installation

Requires Windows 10/11 and Python 3.13.

```powershell
cd "SurfaceCoat Pro"
py -3.13 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Running

```powershell
python main.py
```

The database file (`database/surfacecoat.db`) is created and filled
automatically on first run. Delete it to reset all data to the defaults.

## Tests

```powershell
python -m pytest
```

The tests cover every formula, unit conversion, boundary values (zero,
negative, empty, text and out-of-range inputs), the optimization rules and the
database.

## Building the Windows executable

```powershell
pyinstaller SurfaceCoatPro.spec
```

The program is written to `dist\SurfaceCoatPro\SurfaceCoatPro.exe`. Copy the
whole `dist\SurfaceCoatPro` folder to share it. The packaged app stores its
database in `%LOCALAPPDATA%\SurfaceCoatPro`.

## Design

The interface is designed to read as a materials-engineering tool:

- **Microstructures**: the banner and the cross-sections show simulated
  etched grain structures (Voronoi grains with dark boundaries), the way metals
  look under an optical microscope. They are labelled "simulated".
- **Coating tiles** in the style of the periodic table: chemical symbol,
  index, family code (MET / ALY / CER), density and hardness.
- **Family colour code** used everywhere (tiles, charts, cross-sections):
  metallic = steel blue, alloy = brass gold, ceramic = teal. The palette was
  checked for colour-blind readers; illustrative data is also hatched so it
  never relies on colour alone.
- **Molten-metal orange** accent, graphite surfaces, and Bahnschrift (Windows'
  DIN-style industrial typeface) with Cascadia Mono for numeric readouts.
- **Formula plates** show each governing equation with a legend of symbols
  and units, as in an engineering handbook.

All colours, fonts and spacing live in `gui/theme.py`; the drawings are in
`gui/graphics.py`.

## Engineering methods

| Calculation | Formula | Units |
|---|---|---|
| Thickness conversion | 1 mm = 1000 µm | |
| Coating volume | V = A × t | m², m → m³ |
| Coating mass | m = V × ρ | m³, kg/m³ → kg |
| Cost | C = m × price | kg, Rs/kg → Rs |
| Weight loss | W = Wi − Wf | g |
| Corrosion rate | CR = (K × W) / (A × T × D), K = 87 600 | g, cm², h, g/cm³ → mm/year |
| Archard wear | V = (Kw × F × L) / H, 1 HV = 9.80665 × 10⁶ Pa | –, N, m, Pa → m³ |

K = 87 600 comes from converting the thickness loss W / (A × D) from cm to mm
(× 10) and from hours to years (× 8760).

### Optimization

1. Keep coatings listed for the selected substrate and environment.
2. For each criterion with a weight above zero, use the most reliable value
   available: experimental, then published, then illustrative. A coating
   missing any weighted criterion is not ranked.
3. Compare under identical conditions: corrosion rate in the selected
   environment, Archard wear volume at 10 N over 1000 m, and material cost at
   the same area and thickness.
4. Normalize each criterion to 0-100: **score = 100 × best value / value**
   (lower is better for all three), so the best coating scores 100.
5. Total = Σ weight × score, with weights rescaled to add up to 1.

The Application dropdown sets default weights (corrosion / wear / cost):
Corrosion Protection 60/20/20, Wear Resistance 0/70/30, General Protection
50/30/20. Wear Resistance gives corrosion zero weight so that ceramic and PVD
coatings, which have no comparable weight-loss corrosion rate, can be ranked.

## Data policy

- **published**: from a named handbook or standard (densities from the CRC
  Handbook of Chemistry and Physics, zinc corrosion rates from ISO 9223, zinc
  electroplating thickness from ISO 2081).
- **illustrative**: typical values for demonstration only, never presented as
  measured results. The ranking can exclude them with the *Include
  illustrative values* switch.
- **estimated**: rough raw-material prices in Rs, editable by the user.
- **experimental**: the user's own measurements.

All seed data is in `database/seed_data.py`. Replace illustrative values with
cited ones there (and change their label to `published`).

## Limitations

- Illustrative values are not measured data; verify before engineering use.
- Coating performance also depends on process, porosity, adhesion, surface
  preparation and service conditions, which are not modelled.
- The weight-loss method assumes uniform corrosion.
- Wear coefficients depend strongly on the test conditions.
- Cost covers coating material only.

## Boundary-value testing

`tests/test_calculations.py` checks that out-of-range input gives a clear
message instead of a crash:

| Input | Boundary case | Expected behaviour |
|---|---|---|
| Any number field | empty, text, `nan`, `inf` | "… is required / must be a number" |
| Area, time, density, load, distance, hardness | 0 or negative | "… must be greater than zero" |
| Final weight | greater than initial weight | "Final weight cannot be greater than initial weight" |
| Final weight | equal to initial weight | corrosion rate = 0 |
| Wear coefficient | ≥ 1 | "must be less than 1" |
| Thickness | exactly at the range limits | accepted ("within the typical range") |
| Thickness | just outside the range | warning, still calculated |
| Thickness unit | not µm / mm | "Unknown thickness unit" |
| Very large inputs (e.g. 1e308) | result overflows | "inputs are too large or too small" |
| Weights | all zero | "At least one weight must be greater than zero" |
| Measurement | unknown coating, no environment, negative value | rejected with a message |

## Course brief compliance (CSC-214 MatEIS project)

| Requirement from the brief | Where it is met |
|---|---|
| Desktop GUI in Python solving a materials-engineering problem | CustomTkinter app; surface engineering (coating selection) |
| Formulas defined (weeks 1-2) | Engineering methods table above; `core/` |
| numpy / pandas for data processing | `core/thickness.py`, `core/optimization.py`, `gui/graphics.py`, `database/database.py` |
| Tkinter / CustomTkinter GUI (weeks 3-4) | `gui/` |
| matplotlib charts embedded in the window | `visualization/charts.py`, `gui/widgets.py` (ChartView) |
| UI connected to the calculation engine (weeks 5-6) | every calculator page calls the `core` classes |
| sqlite3 storage of material properties / historical data | `database/database.py` (properties and user measurements) |
| Boundary-value testing (weeks 7-8) | table above, `tests/` |
| Materials science accuracy (30%) | unit-checked formulas, cited data, data labels, limitations |
| OOP, libraries, error handling (25%) | class table below; `InputError`; global error handler and log |
| UI/UX (15%) | consistent design system, sidebar navigation, inline validation |
| README, installation, user guide, comments (10%) | this file, `docs/USER_GUIDE.md`, docstrings |
| Presentation & demo, video (20%) | `docs/DEMO_SCRIPT.md` |

## Project structure

```text
main.py                     start the application
gui/
  dashboard.py              main window, sidebar, shared state, dashboard page
  material_page.py          selection, coating details, prices, measurements
  analysis_page.py          thickness, corrosion, wear and cost calculators
  results_page.py           optimization, charts, PDF export
  theme.py                  colours, fonts, spacing (design tokens)
  graphics.py               microstructure, cross-section, banner and logo drawings
  widgets.py                panels, formula plates, readouts, coating tiles,
                            tables, interactive embedded charts
core/
  base.py                   Analyzer base class, input validation
  material.py               CoatingMaterial, Substrate, PropertyValue
  thickness.py              ThicknessAnalyzer
  corrosion.py              CorrosionAnalyzer
  wear.py                   WearAnalyzer
  cost.py                   CostCalculator
  optimization.py           OptimizationEngine
database/
  database.py               SQLite storage and pandas DataFrames
  seed_data.py              initial material data with sources
visualization/charts.py     Matplotlib charts
reports/report_generator.py ReportGenerator (PDF)
tests/test_calculations.py  automated tests
docs/USER_GUIDE.md          step-by-step user guide
docs/DEMO_SCRIPT.md         live demo and video walkthrough script
```

## Object-oriented design

| Class | Role | OOP concept |
|---|---|---|
| `Material` | abstract base with name, density, hardness | abstraction |
| `CoatingMaterial`, `Substrate` | concrete materials | inheritance, polymorphism (`kind()`) |
| `PropertyValue` | value + unit + data label + source | encapsulation |
| `Analyzer` | abstract base with `calculate()` and `summary_lines()` | abstraction |
| `ThicknessAnalyzer`, `CorrosionAnalyzer`, `WearAnalyzer`, `CostCalculator` | calculators | inheritance, polymorphism |
| `OptimizationEngine` | filtering, normalization, ranking | |
| `ReportGenerator` | PDF report | |
| `Database` | SQLite access | encapsulation |

Attributes are private (`_name`) and exposed through read-only properties.
The report treats every calculator the same way through `summary_lines()`.
