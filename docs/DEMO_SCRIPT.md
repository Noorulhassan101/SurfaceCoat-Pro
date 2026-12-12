# SurfaceCoat Pro: demo and video script

A walkthrough for the final presentation (live demo, 10%) and the video
tutorial (10%). About 6-8 minutes. Each step lists what to click and what to
say.

## Before you start

- Delete `database/surfacecoat.db` so the demo starts from the default data.
- Open the app with `python main.py` (or the .exe) and maximize the window.
- Choose **Light** in Appearance if projecting in a bright room.

## 1. The problem (30 s): Dashboard

Show the banner and the coating library.

> "Steel rusts and wears. A coating protects it, but choosing one means
> answering five questions: which coating, how thick, how much corrosion
> protection, how much wear resistance, and at what cost. SurfaceCoat Pro
> answers them for ten coatings in three families: metallic, alloy and
> ceramic."

Point at the tiles: symbol, density ρ and hardness HV, and the colour code.
Point at the cross-section: environment, coating layer, steel microstructure.

## 2. Data you can trust (1 min): Materials

Open **01 Materials**. Choose *Steel*, *Marine*, *Zinc*, *General Protection*.

> "Substrate and environment filter the coatings: only six suit steel in a
> marine environment. Every value has a unit, a label and a source. Zinc's
> marine corrosion rate comes from ISO 9223; values marked illustrative are
> for demonstration only."

Scroll to the material database and point at the data columns.

## 3. The engineering calculations (3 min): Analysis

Open **02 Analysis**.

1. **Thickness**: enter 25 µm, area 1 m², Calculate.
   > "25 µm is inside zinc's electroplating range of 5-25 µm. The app converts
   > units, computes volume and mass, and redraws the cross-section."
   Then try 0.3 mm to show the range warning and the amber dimension line.
2. **Corrosion**: Wi = 25 g, Wf = 24.98 g, A = 20 cm², T = 720 h, Calculate.
   > "This is the weight-loss method, CR = K·W/(A·T·D) with K = 87 600 for
   > grams, square centimetres, hours and g/cm³, giving mm/year."
   Save it as a measurement ("3.5% NaCl immersion").
3. **Wear**: keep the defaults, Calculate.
   > "Archard's equation, V = Kw·F·L/H. Hardness in HV is converted to pascals."
4. **Cost**: Calculate.
   > "Material cost only: volume × density × price."

Show error handling: type `abc` in a field and press Calculate.
> "Invalid input gives a message, never a crash."

## 4. Optimization (1.5 min): Results & Report

Open **03 Results & Report**.

> "The application preset gives corrosion 50%, wear 30%, cost 20%. Each
> criterion is normalized so the best coating scores 100. Coatings without
> comparable data are not ranked, and the reason is listed."

- Move the sliders and press **Rank coatings**: the ranking changes.
- Switch Application to *Wear Resistance* on the Materials page, return:
  ceramic and PVD coatings now lead.
- Turn off **Include illustrative values**: only published and experimental
  data are ranked.
- Switch charts and hover bars to show exact values.

## 5. The report (30 s)

Press **Export PDF report…**, then **Open report**. Scroll through: selection,
cross-section, calculations, charts, ranking, recommendation, sources and
limitations.

## 6. How it is built (1 min)

Show the folder structure and `README.md`.

> "The code follows the required structure: classes for materials, each
> calculator inheriting from an abstract Analyzer, an OptimizationEngine and a
> ReportGenerator. Data is stored in SQLite and handled with pandas; numpy is
> used for the calculations. There are automated tests for every formula and
> for boundary values."

Run `python -m pytest` to show the tests passing.

## Video tutorial checklist

- Record the screen at 1920 × 1080 with a microphone.
- Follow sections 1-5 above (skip 6 or keep it short).
- Introduce the team members and their roles at the start.
- Keep it under the time limit set by the instructor.
