"""
Materials graphics drawn with numpy + Pillow.

- ``grain_structure``: a simulated etched microstructure (Voronoi grains with
  dark grain boundaries), the way polished and etched metal looks under an
  optical microscope.
- ``cross_section``: a schematic cross-section of the coating system:
  environment / coating layer (with a thickness dimension) / substrate.
- ``banner``: the dashboard header, itself drawn as a coating cross-section.
- ``logo``: the sidebar mark (a three-layer coating stack).

The microstructures are generated, not photographs, and are labelled
"simulated" wherever they appear.
"""

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from gui import theme as t

_cache = {}


# --- helpers ---------------------------------------------------------------------------
def _rgb(hex_color):
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


CHEM_FONTS = {"Regular": r"C:\Windows\Fonts\segoeui.ttf",
              "SemiBold": r"C:\Windows\Fonts\seguisb.ttf"}
SUBSCRIPTS = set("\u2080\u2081\u2082\u2083\u2084\u2093\u207a\u207b")


def _chem_font(size, weight="Regular"):
    """Segoe UI, which has the subscript/superscript glyphs Bahnschrift lacks."""
    key = ("chem", size, weight)
    if key not in _cache:
        try:
            _cache[key] = ImageFont.truetype(CHEM_FONTS[weight], size)
        except OSError:
            _cache[key] = _font(size, weight)
    return _cache[key]


def _text_font(text, size, weight="Regular"):
    """Bahnschrift, or Segoe UI when the text contains chemical sub/superscripts."""
    if SUBSCRIPTS & set(text):
        return _chem_font(size, weight)
    return _font(size, weight)


def _font(size, weight="Regular"):
    """Bahnschrift at a given pixel size; weight is a named variation."""
    key = ("font", size, weight)
    if key not in _cache:
        try:
            f = ImageFont.truetype(t.FONT_FILE, size)
            try:
                f.set_variation_by_name(weight)
            except (OSError, ValueError):
                pass
        except OSError:
            f = ImageFont.load_default()
        _cache[key] = f
    return _cache[key]


def grain_structure(width, height, grain_px, seed=1, base=(150, 150, 150),
                    spread=28, boundary=(40, 40, 40), elongation=1.0):
    """
    Simulated microstructure as an RGB uint8 array.

    Seeds sit on a jittered grid (one per cell), so each pixel only needs to
    check the 3 x 3 neighbouring cells to find its nearest seed: fast enough
    to draw at start-up.  ``elongation`` > 1 stretches grains horizontally
    (as in rolled sheet).
    """
    rng = np.random.default_rng(seed)
    gx_size, gy_size = grain_px * elongation, grain_px
    nx, ny = int(width / gx_size) + 3, int(height / gy_size) + 3
    jitter = rng.random((ny, nx, 2))
    seeds_x = (np.arange(nx)[None, :] - 1 + jitter[..., 0]) * gx_size
    seeds_y = (np.arange(ny)[:, None] - 1 + jitter[..., 1]) * gy_size

    ys, xs = np.mgrid[0:height, 0:width].astype(np.float32)
    cx = (xs // gx_size).astype(int) + 1
    cy = (ys // gy_size).astype(int) + 1
    best = np.full((height, width), np.inf, dtype=np.float32)
    label = np.zeros((height, width), dtype=np.int32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            j = np.clip(cy + dy, 0, ny - 1)
            i = np.clip(cx + dx, 0, nx - 1)
            d = ((xs - seeds_x[j, i]) / elongation) ** 2 + (ys - seeds_y[j, i]) ** 2
            closer = d < best
            best[closer] = d[closer]
            label[closer] = (j * nx + i)[closer]

    # Each grain etches to a slightly different shade.
    shade = rng.normal(0, spread, nx * ny)
    img = np.array(base, dtype=np.float32)[None, None, :] + shade[label][..., None]
    img += rng.normal(0, 4, (height, width, 1))  # fine polishing noise

    edge = np.zeros((height, width), dtype=bool)
    edge[:, :-1] |= label[:, :-1] != label[:, 1:]
    edge[:-1, :] |= label[:-1, :] != label[1:, :]
    img[edge] = boundary
    return np.clip(img, 0, 255).astype(np.uint8)


def _columnar(width, height, color, seed=3, column_px=6):
    """Columnar grains, typical of PVD and sprayed ceramic coatings."""
    rng = np.random.default_rng(seed)
    base = np.array(_rgb(color), dtype=np.float32)
    img = np.empty((height, width, 3), dtype=np.float32)
    x = 0
    while x < width:
        w = int(rng.integers(column_px // 2 + 1, column_px * 2))
        img[:, x:x + w] = base * (0.82 + 0.3 * rng.random())
        img[:, x:x + 1] = base * 0.55          # column boundary
        x += w
    img += rng.normal(0, 5, (height, width, 1))
    return np.clip(img, 0, 255).astype(np.uint8)


def _environment_band(width, height, environment, dark):
    top = (24, 30, 38) if dark else (214, 226, 236)
    bottom = (32, 40, 50) if dark else (232, 239, 245)
    grad = np.linspace(0, 1, height)[:, None, None]
    band = np.array(top) * (1 - grad) + np.array(bottom) * grad
    return np.repeat(band, width, axis=1).astype(np.uint8)


SPECIES = {
    "Atmospheric": ["O₂", "H₂O", "CO₂", "O₂", "H₂O"],
    "Marine": ["Cl⁻", "H₂O", "Na⁺", "O₂", "Cl⁻"],
    "Industrial": ["SO₂", "H₂O", "O₂", "NOₓ", "SO₂"],
}

SUBSTRATE_LOOK = {
    # base colour, grain size (px), elongation
    "Steel": ((150, 154, 160), 26, 1.0),
    "Aluminum": ((196, 200, 206), 44, 2.2),
}


# --- cross-section diagram ---------------------------------------------------------------
def cross_section(coating, thickness_um, substrate, environment, status="ok",
                  mode="light", size=(520, 300), scale=2):
    """
    Schematic coating cross-section as a PIL image (size in logical px).

    The coating layer height grows with log(thickness) so both a 2 um PVD
    film and a 300 um sprayed coating stay visible; the drawing says it is
    not to scale.
    """
    dark = mode == "dark"
    w, h = size[0] * scale, size[1] * scale
    s = scale
    card = _rgb(t.CHART[mode]["surface"])
    text = _rgb(t.CHART[mode]["text"])
    muted = _rgb(t.CHART[mode]["muted"])
    cat_color = t.CHART[mode]["category"][coating.category]

    env_h = int(h * 0.24)
    t_um = max(0.1, float(thickness_um or 1))
    frac = (math.log10(t_um) - math.log10(0.5)) / (math.log10(1000) - math.log10(0.5))
    coat_h = int((10 + 62 * min(1, max(0, frac))) * s)
    sub_top = env_h + coat_h

    key = ("sub", substrate.name, w, h - sub_top, dark)
    if key not in _cache:
        base, grain, elong = SUBSTRATE_LOOK.get(substrate.name, SUBSTRATE_LOOK["Steel"])
        if dark:
            base = tuple(int(c * 0.62) for c in base)
        _cache[key] = grain_structure(w, h - sub_top, grain * s, seed=7, base=base,
                                      spread=18, boundary=tuple(int(c * 0.45) for c in base),
                                      elongation=elong)
    canvas = np.zeros((h, w, 3), dtype=np.uint8)
    canvas[:env_h] = _environment_band(w, env_h, environment, dark)
    if coating.category == "Ceramic":
        canvas[env_h:sub_top] = _columnar(w, coat_h, cat_color, column_px=5 * s)
    else:
        c = _rgb(cat_color)
        canvas[env_h:sub_top] = grain_structure(w, coat_h, 7 * s, seed=11, base=c, spread=14,
                                                boundary=tuple(int(v * 0.6) for v in c))
    canvas[sub_top:] = _cache[key]

    img = Image.fromarray(canvas)
    d = ImageDraw.Draw(img)
    d.line([(0, env_h), (w, env_h)], fill=(0, 0, 0), width=1)          # surface
    d.line([(0, sub_top), (w, sub_top)], fill=(20, 20, 20), width=s)   # interface

    # Environment species
    species = SPECIES.get(environment, SPECIES["Atmospheric"])
    for k, sp in enumerate(species):
        # Species sit below the environment label so they never overlap it.
        x = int(w * (0.08 + 0.17 * k))
        y = int(env_h * (0.48 if k % 2 else 0.74))
        d.text((x, y), sp, font=_chem_font(11 * s), fill=muted)
    label = _font(10 * s, "SemiBold")
    d.text((10 * s, 8 * s), f"ENVIRONMENT  ·  {environment.upper()}", font=label, fill=text)

    # Coating label (inside the layer if it fits, otherwise in the environment band)
    symbol = t.SYMBOLS.get(coating.name, coating.name)
    coat_text = f"{symbol}  ·  {coating.category.upper()} COATING"
    if coat_h >= 18 * s:
        d.text((10 * s, env_h + coat_h // 2), coat_text,
               font=_text_font(coat_text, 10 * s, "SemiBold"), fill=(255, 255, 255),
               anchor="lm", stroke_width=s, stroke_fill=(0, 0, 0))
    else:
        d.text((10 * s, env_h - 4 * s), coat_text,
               font=_text_font(coat_text, 10 * s, "SemiBold"), fill=text, anchor="lb")

    # Substrate label on a plate
    sub_text = f"SUBSTRATE  ·  {substrate.name.upper()}"
    box = d.textbbox((10 * s, h - 12 * s), sub_text, font=label, anchor="lb")
    d.rectangle([box[0] - 4 * s, box[1] - 3 * s, box[2] + 4 * s, box[3] + 3 * s], fill=card)
    d.text((10 * s, h - 12 * s), sub_text, font=label, fill=text, anchor="lb")

    # Thickness dimension line on the right
    # Orange-amber when the thickness is outside the typical range.
    warning = _rgb(t.WARNING[1] if dark else t.WARNING[0])
    x = w - 70 * s
    top, bot = env_h, sub_top
    dim = warning if status == "outside" else (255, 255, 255) if dark else (20, 20, 20)
    d.line([(x, top), (x, bot)], fill=dim, width=s)
    for y in (top, bot):
        d.line([(x - 6 * s, y), (x + 6 * s, y)], fill=dim, width=s)
    tag = f"{t_um:g} µm"
    tag_font = _font(13 * s, "SemiBold")
    tb = d.textbbox((x + 10 * s, (top + bot) // 2), tag, font=tag_font, anchor="lm")
    d.rectangle([tb[0] - 4 * s, tb[1] - 3 * s, tb[2] + 4 * s, tb[3] + 3 * s], fill=card)
    d.text((x + 10 * s, (top + bot) // 2), tag, font=tag_font,
           fill=warning if status == "outside" else text, anchor="lm")

    cap = _font(9 * s)
    # Short note on small drawings so it does not run into the substrate label.
    note = ("Schematic, not to scale  ·  simulated microstructure" if size[0] >= 460
            else "Not to scale")
    nb = d.textbbox((w - 8 * s, h - 6 * s), note, font=cap, anchor="rb")
    d.rectangle([nb[0] - 3 * s, nb[1] - 2 * s, nb[2] + 3 * s, nb[3] + 2 * s], fill=card)
    d.text((w - 8 * s, h - 6 * s), note, font=cap, fill=muted, anchor="rb")
    return img


# --- dashboard banner -----------------------------------------------------------------
def banner(width_px, height_px, scale=1.0):
    """
    Dashboard header drawn as a cross-section: atmosphere, a glowing coating
    layer and a ferritic steel microstructure, with the title on top.
    Rendered once at full width; the widget crops it to the window.
    """
    key = ("banner", width_px, height_px)
    if key in _cache:
        return _cache[key]
    w, h = width_px, height_px
    env_h, coat_h = int(h * 0.56), max(4, int(h * 0.06))
    sub_top = env_h + coat_h
    canvas = np.zeros((h, w, 3), dtype=np.uint8)

    grad = np.linspace(0, 1, env_h)[:, None, None]
    canvas[:env_h] = (np.array((14, 17, 21)) * (1 - grad) + np.array((30, 26, 24)) * grad).astype(np.uint8)
    canvas[env_h:sub_top] = _columnar(w, coat_h, "#FF7A1A", seed=5, column_px=int(7 * scale))
    canvas[sub_top:] = grain_structure(w, h - sub_top, int(30 * scale), seed=21,
                                       base=(92, 96, 102), spread=16, boundary=(28, 30, 33))

    img = Image.fromarray(canvas).convert("RGBA")
    # Left-to-right shade so the title stays readable.
    shade = np.zeros((h, w, 4), dtype=np.uint8)
    alpha = np.clip(1.15 - np.linspace(0, 1.6, w), 0, 0.85)
    shade[..., 3] = (alpha * 255).astype(np.uint8)[None, :]
    shade[..., :3] = (12, 14, 17)
    img = Image.alpha_composite(img, Image.fromarray(shade, "RGBA"))

    d = ImageDraw.Draw(img)
    x0 = int(32 * scale)
    d.text((x0, int(h * 0.13)), "MATERIALS ENGINEERING SUITE", font=_font(int(12 * scale), "SemiBold"),
           fill=(255, 154, 71))
    d.text((x0, int(h * 0.22)), "SurfaceCoat Pro", font=_font(int(40 * scale), "SemiBold"),
           fill=(240, 242, 244))
    d.text((x0, int(h * 0.72)), "Select, analyze and optimize surface coatings for steel and aluminum",
           font=_font(int(15 * scale)), fill=(214, 218, 222))
    d.text((w - int(16 * scale), h - int(10 * scale)), "Simulated ferrite microstructure",
           font=_font(int(10 * scale)), fill=(160, 166, 172), anchor="rb")
    _cache[key] = img
    return img


# --- logo --------------------------------------------------------------------------------
def logo(size_px=56):
    """Three-layer coating stack: molten coating, bond layer, steel substrate."""
    key = ("logo", size_px)
    if key in _cache:
        return _cache[key]
    s = size_px
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = s // 8
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=r, fill=(36, 41, 48))
    pad = s // 7
    inner = s - 2 * pad
    d.rectangle([pad, pad, s - pad, pad + inner * 0.22], fill=(255, 122, 26))
    d.rectangle([pad, pad + inner * 0.30, s - pad, pad + inner * 0.42], fill=(242, 166, 0))
    sub = grain_structure(inner, int(inner * 0.5), max(4, s // 6), seed=4,
                          base=(150, 154, 160), spread=14, boundary=(60, 62, 66))
    img.paste(Image.fromarray(sub), (pad, pad + int(inner * 0.50)))
    _cache[key] = img
    return img
