# SurfaceCoat Pro

A Windows desktop application for selecting, analyzing, comparing and optimizing
surface coating materials by corrosion resistance, wear resistance, coating
thickness and estimated cost.

Semester project for CSC-214 MATLAB and Python (B.Sc. Metallurgy & Materials
Engineering).

## Features

- **Dashboard** with navigation to every module, light and dark appearance.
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
- **Charts** (Matplotlib): hardness, corrosion rate, wear performance,
  thickness vs cost and optimization scores.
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

## Project structure

```text
main.py                     start the application
gui/
  dashboard.py              main window, sidebar, shared state, dashboard page
  material_page.py          selection, coating details, prices, measurements
  analysis_page.py          thickness, corrosion, wear and cost calculators
  results_page.py           optimization, charts, PDF export
  theme.py                  colors, fonts, spacing (Apple-style design)
  widgets.py                cards, form rows, tables, embedded charts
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
