# SurfaceCoat Pro user guide

## 1. Start the application

Run `python main.py` (or open `SurfaceCoatPro.exe`). The sidebar on the left
opens the four pages. The **Appearance** switch at the bottom changes between
light, dark and the Windows setting.

## 2. Dashboard

- **Coating library**: one tile per coating, like a periodic-table cell
  (index, chemical symbol, family, density ρ and hardness HV). The colour band
  shows the family: blue metallic, gold alloy, teal ceramic. Click a tile to
  select that coating. Dimmed tiles are not listed for the current substrate
  and environment.
- **Current coating system**: a cross-section of the selected system
  (environment, coating layer with its thickness, substrate microstructure).
  The microstructure is simulated and the drawing is not to scale.
- **Database at a glance**: number of coatings, published and illustrative
  values, and your saved measurements.
- **Process route**: the three stages of the workflow. Press **Open** on a
  stage to go to that page.

## 3. Materials: choose what to analyze

1. Pick the **Substrate** (Steel or Aluminum).
2. Pick the **Environment** (Atmospheric, Marine or Industrial).
3. Pick the **Coating**. The list only contains coatings suited to the chosen
   substrate and environment; the note below the dropdowns says how many.
4. Pick the **Application**. It sets the default weights on the Results page.

**Coating details** lists every property with its value, unit, data label and
source. Corrosion rates are shown for each environment; "no data" means there
is no comparable weight-loss value (for example ceramic and PVD coatings).

**Typical thickness** shows the range used to check your thickness input.

**Price**: type your own price per kg and press **Save price**. The label
changes from *estimated* to *user*.

**Material database** lists all ten coatings. **My measurements** lists your
saved results; select one and press **Delete selected** to remove it.

## 4. Analysis: run the calculators

Choose a calculator with the buttons at the top. Each one shows its
**governing equation** with a legend of the symbols and units. Density,
hardness, wear coefficient and price are filled in from the selected coating;
you can change them. Press **Calculate**. The main result appears as a large
readout. If an input is missing or invalid, a red message explains what to fix.

### Thickness
Enter the thickness, choose **µm** or **mm**, and the surface area in m².
The result shows the thickness in both units, coating volume, material mass
and whether the thickness is inside the typical range (green tick) or outside
it (orange warning). The cross-section is redrawn at your thickness (the
dimension line turns amber when it is outside the range), and the graph shows
material cost across the thickness range.

### Corrosion (weight-loss method)
Enter initial and final weight (g), exposed area (cm²), exposure time (hours)
and density (g/cm³). The result is the corrosion rate in mm/year, compared
with the database value for the selected environment.

To use your result in the ranking, describe the test (for example
"3.5% NaCl immersion, 30 days") and press **Save measurement**. It is stored
for the selected coating and environment as *experimental*.

### Wear (Archard equation)
Enter the wear coefficient Kw, load (N), sliding distance (m) and hardness (HV
or GPa). The result is the wear volume in mm³ and m³.

If you measured a wear volume in a test, enter it under **Save my measured
wear** together with the test conditions. The program calculates
Kw = V × H / (F × L) from the load, distance and hardness on the left and
saves it as *experimental*.

### Cost
Enter area (m²), thickness, density and price per kg. The result is the
coating volume, material mass and estimated cost in Rs (material only).

## 5. Results & Report: rank the coatings

1. Adjust the three **weight sliders** (corrosion resistance, wear resistance,
   cost). They start from the Application choice; **Reset weights** restores
   them. Weights do not need to add up to 100; they are rescaled.
2. Set the **surface area** and **thickness** used to compare cost.
3. Leave **Include illustrative values** on for a demonstration. Turn it off to
   rank only on published and experimental data.
4. Press **Rank coatings**.

The **Recommendation** names the best coating and explains why. Coatings that
could not be ranked are listed with the reason (not suited to the selection,
or no comparable data). The **Ranking** table shows the values, the 0-100
score for each criterion, the total, the least reliable data label used, and
whether the comparison thickness is inside the coating's typical range.

**Comparison charts**: switch between Scores, Hardness, Corrosion, Wear and
Thickness vs cost. Bars are coloured by coating family; hatched bars use
illustrative data. Hover over a bar to see its exact value.

If something unexpected goes wrong, a message tells you where the error log
(`surfacecoat.log`) was saved, and the program keeps running.

## 6. Export the PDF report

Press **Export PDF report…**, choose where to save, then **Open report**. The
report contains the selection, coating properties, the inputs and results of
every calculation you ran, comparison charts, the ranking, the recommendation,
all data sources and the limitations. Calculations you did not run are marked
"Not calculated in this session".

## 7. Reset the data

Close the program and delete `database/surfacecoat.db` (or
`%LOCALAPPDATA%\SurfaceCoatPro\surfacecoat.db` for the .exe). It is rebuilt
with the default data on the next start.
