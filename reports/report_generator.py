"""
PDF report generation with ReportLab.

The report contains: selection, coating properties, input parameters and
results of every calculation run in this session, material comparison
charts, optimization ranking, the final recommendation, data sources and
limitations.
"""

from datetime import datetime
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

from core.optimization import CRITERIA, REFERENCE_DISTANCE_M, REFERENCE_LOAD_N

ACCENT = colors.HexColor("#C94F0A")      # molten orange, as in the app
TEXT = colors.HexColor("#14171A")
MUTED = colors.HexColor("#5A626C")
LINE = colors.HexColor("#D5DAE0")
HEADER_BG = colors.HexColor("#F1F3F5")

LIMITATIONS = [
    "Illustrative values are typical figures for demonstration only. They are not "
    "measured results and must be replaced with cited data or the user's own "
    "measurements before engineering use.",
    "Published zinc corrosion rates are midpoints of the ISO 9223 ranges; matching "
    "Atmospheric, Industrial and Marine to categories C3, C4 and C5 is an assumption.",
    "Real coating performance depends on the deposition process, porosity, adhesion, "
    "surface preparation and service conditions, none of which are modelled.",
    "The Archard equation gives an estimate. The wear coefficient depends strongly on "
    "the counterface, lubrication, load and test method.",
    "Weight-loss corrosion rates assume uniform corrosion; pitting and galvanic "
    "effects are not captured.",
    "Ceramic and PVD coatings have no comparable weight-loss corrosion rate in the "
    "database, so they are excluded from rankings that weight corrosion.",
    "Cost covers coating material only. Process, labour, preparation, energy and "
    "deposition losses are not included. Prices are estimates.",
]


class ReportGenerator:
    def __init__(self, *, selection, coating, substrate, analyses, engine,
                 sources, measurements, charts, cross_section=None):
        """
        selection:    dict with substrate, coating, environment, application
        coating:      CoatingMaterial;  substrate: Substrate
        analyses:     {"thickness"|"corrosion"|"wear"|"cost": Analyzer}
        engine:       OptimizationEngine after run() (or None)
        sources:      DataFrame from Database.sources_dataframe()
        measurements: DataFrame from Database.measurements_dataframe()
        charts:       {name: matplotlib Figure}
        cross_section: PIL image of the coating cross-section (optional)
        """
        self.selection = selection
        self.coating = coating
        self.substrate = substrate
        self.analyses = analyses
        self.engine = engine
        self.sources = sources
        self.measurements = measurements
        self.charts = charts
        self.cross_section = cross_section
        self._styles()

    # --- styles -------------------------------------------------------------------
    def _styles(self):
        base = getSampleStyleSheet()
        self.s_title = ParagraphStyle("T", parent=base["Title"], fontName="Helvetica-Bold",
                                      fontSize=22, textColor=TEXT, alignment=TA_LEFT,
                                      spaceAfter=2 * mm)
        self.s_h1 = ParagraphStyle("H1", parent=base["Heading2"], fontName="Helvetica-Bold",
                                   fontSize=14, textColor=TEXT, spaceBefore=6 * mm,
                                   spaceAfter=2 * mm)
        self.s_eyebrow = ParagraphStyle("E", parent=base["BodyText"], fontName="Helvetica-Bold",
                                        fontSize=8, textColor=ACCENT, spaceAfter=0)
        self.s_body = ParagraphStyle("B", parent=base["BodyText"], fontName="Helvetica",
                                     fontSize=9.5, leading=13, textColor=TEXT)
        self.s_muted = ParagraphStyle("M", parent=self.s_body, textColor=MUTED, fontSize=8.5,
                                      leading=11)
        self.s_cell = ParagraphStyle("C", parent=self.s_body, fontSize=8, leading=10)

    def _table(self, rows, widths, header=True):
        data = [[Paragraph(str(c), self.s_cell) for c in row] for row in rows]
        table = Table(data, colWidths=widths, repeatRows=1 if header else 0)
        style = [("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
                 ("VALIGN", (0, 0), (-1, -1), "TOP"),
                 ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
        if header:
            style += [("BACKGROUND", (0, 0), (-1, 0), HEADER_BG),
                      ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
        table.setStyle(TableStyle(style))
        return table

    def _kv(self, pairs):
        return self._table([[k, v] for k, v in pairs], [55 * mm, 115 * mm], header=False)

    def _chart(self, name, width=170 * mm):
        fig = self.charts.get(name)
        if fig is None:
            return Spacer(1, 1)
        buf = BytesIO()
        fig.savefig(buf, format="png", dpi=200, facecolor=fig.get_facecolor())
        buf.seek(0)
        w, h = fig.get_size_inches()
        return Image(buf, width=width, height=width * h / w)

    def _analysis(self, key, heading):
        story = [Paragraph(heading, self.s_h1)]
        analyzer = self.analyses.get(key)
        if analyzer is None or analyzer.result is None:
            story.append(Paragraph("Not calculated in this session.", self.s_muted))
            return story
        lines = analyzer.summary_lines()
        story.append(self._kv([line.split(": ", 1) for line in lines]))
        return [KeepTogether(story)]   # heading and table stay on the same page

    # --- sections -----------------------------------------------------------------
    def _selection(self):
        s, c = self.selection, self.coating
        story = [Paragraph("Selection", self.s_h1), self._kv([
            ("Substrate", f"{self.substrate.name}: {self.substrate.description}"),
            ("Coating", f"{c.name} ({c.kind()})"),
            ("Operating environment", s["environment"]),
            ("Application", s["application"]),
            ("Typical applications", c.applications),
        ])]
        if self.cross_section is not None:
            buf = BytesIO()
            self.cross_section.save(buf, format="PNG")
            buf.seek(0)
            w, h = self.cross_section.size
            story += [Spacer(1, 3 * mm), Image(buf, width=120 * mm, height=120 * mm * h / w)]
        rows = [["Property", "Value", "Unit", "Data", "Source / conditions"]]
        for name, prop in (("Density", c.density), ("Hardness", c.hardness),
                           ("Price", c.price), ("Wear coefficient", c.wear_coefficient)):
            if prop:
                rows.append([name, f"{prop.value:g}", prop.unit, prop.data_type, prop.source])
        rate = c.corrosion_rate(s["environment"])
        if rate:
            rows.append([f"Corrosion rate ({s['environment']})", f"{rate.value:g}", rate.unit,
                         rate.data_type, f"{rate.source}; {rate.conditions}"])
        for r in c.thickness_ranges:
            rows.append([f"Thickness ({r.process})", f"{r.min_um:g}-{r.max_um:g}", "um",
                         r.data_type, r.source])
        story += [Spacer(1, 3 * mm), Paragraph("Selected coating properties", self.s_body),
                  self._table(rows, [38 * mm, 20 * mm, 16 * mm, 22 * mm, 74 * mm])]
        return story

    def _ranking(self):
        story = [PageBreak(), Paragraph("Optimization ranking", self.s_h1)]
        engine = self.engine
        if engine is None or engine.ranking is None:
            story.append(Paragraph("The ranking was not run.", self.s_muted))
            return story
        w = engine.weights
        story.append(self._kv([
            ("Weights", f"Corrosion {w['corrosion']:.0%}, wear {w['wear']:.0%}, cost {w['cost']:.0%}"),
            ("Common conditions", f"Area {engine.area_m2:g} m2, thickness {engine.thickness_um:g} um, "
                                  f"wear at {REFERENCE_LOAD_N:g} N over {REFERENCE_DISTANCE_M:g} m"),
            ("Illustrative data", "Included (demonstration)" if engine.include_illustrative
             else "Excluded"),
            ("Normalization", "Score = 100 x best value / value (lower is better for all three)"),
        ]))
        df = engine.ranking
        if df.empty:
            story.append(Paragraph("No coating could be ranked.", self.s_body))
        else:
            rows = [["Rank", "Coating", "Corrosion (mm/y)", "Wear (mm3)", "Cost (Rs)",
                     "Corr.", "Wear", "Cost", "Total", "Data"]]
            for _, r in df.iterrows():
                data = sorted({r[f"{n}_data"] for n in CRITERIA if w[n] > 0})
                rows.append([r["Rank"], r["Coating"], _num(r["corrosion"]), _num(r["wear"]),
                             _num(r["cost"]), _num(r["corrosion_score"], 3),
                             _num(r["wear_score"], 3), _num(r["cost_score"], 3),
                             f"{r['total_score']:.1f}", ", ".join(data)])
            story += [Spacer(1, 3 * mm),
                      self._table(rows, [12 * mm, 22 * mm, 20 * mm, 18 * mm, 16 * mm,
                                         12 * mm, 12 * mm, 12 * mm, 12 * mm, 34 * mm])]
        if engine.excluded:
            story += [Spacer(1, 2 * mm), Paragraph(
                "Not ranked: " + "; ".join(f"{n} ({r})" for n, r in engine.excluded), self.s_muted)]
        story += [Spacer(1, 4 * mm), self._chart("Scores")]
        story += [Paragraph("Final recommendation", self.s_h1),
                  Paragraph(engine.explanation(), self.s_body)]
        return story

    def _sources(self):
        story = [PageBreak(), Paragraph("Data sources", self.s_h1),
                 Paragraph("Every value used by the software, with its unit, data label and "
                           "source.", self.s_muted), Spacer(1, 2 * mm)]
        rows = [["Coating", "Property", "Value", "Unit", "Data", "Source / conditions"]]
        for _, r in self.sources.iterrows():
            source = r["Source"] + (f"; {r['Conditions']}" if r["Conditions"] else "")
            rows.append([r["Coating"], r["Property"], f"{r['Value']:g}", r["Unit"], r["Data"], source])
        story.append(self._table(rows, [20 * mm, 30 * mm, 16 * mm, 17 * mm, 20 * mm, 67 * mm]))
        if not self.measurements.empty:
            story += [Paragraph("User measurements (experimental)", self.s_h1)]
            rows = [["Coating", "Type", "Value", "Unit", "Environment", "Conditions", "Date"]]
            for _, r in self.measurements.iterrows():
                rows.append([r["Coating"], r["Type"], f"{r['Value']:.4g}", r["Unit"],
                             r["Environment"] or "-", r["Conditions"] or "-", r["Date"]])
            story.append(self._table(rows, [20 * mm, 16 * mm, 18 * mm, 16 * mm, 22 * mm,
                                            50 * mm, 28 * mm]))
        story += [Paragraph("Limitations", self.s_h1)]
        story += [Paragraph(f"• {text}", self.s_body) for text in LIMITATIONS]
        return story

    # --- build --------------------------------------------------------------------
    def generate(self, path):
        doc = SimpleDocTemplate(path, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm,
                                topMargin=18 * mm, bottomMargin=18 * mm,
                                title="SurfaceCoat Pro report", author="SurfaceCoat Pro")
        s = self.selection
        story = [
            Paragraph("MATERIALS ENGINEERING SUITE  \u00b7  COATING SELECTION REPORT", self.s_eyebrow),
            Paragraph("SurfaceCoat Pro report", self.s_title),
            Paragraph(f"{s['coating']} on {s['substrate']}, {s['environment']} environment, "
                      f"{s['application']}. Generated {datetime.now():%d %B %Y, %H:%M}.",
                      self.s_muted),
        ]
        story += self._selection()
        story += self._analysis("thickness", "Thickness analysis")
        if self.analyses.get("thickness") and self.analyses["thickness"].result:
            story.append(KeepTogether([Spacer(1, 3 * mm), self._chart("Thickness vs cost")]))
        story += self._analysis("corrosion", "Corrosion rate (weight-loss method)")
        story += self._analysis("wear", "Wear volume (Archard equation)")
        story += self._analysis("cost", "Estimated cost")
        story += [PageBreak(), Paragraph("Material comparison", self.s_h1)]
        for name in ("Hardness", "Corrosion", "Wear"):
            story += [self._chart(name), Spacer(1, 4 * mm)]
        story += self._ranking()
        story += self._sources()
        doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
        return path


def _num(value, digits=4):
    if value is None or value != value:  # None or NaN
        return "-"
    if value != 0 and (abs(value) < 1e-3 or abs(value) >= 1e5):
        return f"{value:.{digits - 1}e}"
    return f"{value:.{digits}g}"


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(ACCENT)
    canvas.rect(0, A4[1] - 4 * mm, A4[0], 4 * mm, stroke=0, fill=1)   # accent strip
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(20 * mm, 10 * mm, "SurfaceCoat Pro")
    canvas.drawRightString(A4[0] - 20 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()
