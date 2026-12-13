"""Geometry in Motion v5 | 16 shapes, 4 minutes (Manim CE 0.19).

VS Code terminal (PowerShell), from the folder that holds this file.

  One-time setup (LaTeX is NOT needed)
    winget install --id Python.Python.3.12 -e
    py -3.12 -m venv .venv
    .venv\\Scripts\\python.exe -m pip install manim==0.19.0

  Quick test: one 3D shape (numbers 1 to 16, or intro / outro)
    .venv\\Scripts\\python.exe geometry_motion_v5.py --only 11 -q 720p --fps 30 --preview
  Full video, 1080p 60 fps
    .venv\\Scripts\\python.exe geometry_motion_v5.py -q 1080p --fps 60
  4K 60 fps
    .venv\\Scripts\\python.exe geometry_motion_v5.py -q 4k --fps 60
  Cover picture
    .venv\\Scripts\\python.exe geometry_motion_v5.py --thumbnail -q 4k

Timing: intro 23 s + 16 shapes x 13.25 s + ending 5 s = 240 s. There is no audio.
Fonts: Cambria and Cambria Math (both come with Windows).
Results are saved in the "renders" folder.
"""

import argparse
import textwrap
from functools import lru_cache
from pathlib import Path

import manimpango
import numpy as np
from manim import *  # pyright: ignore[reportWildcardImportFromLibrary]
from manim.camera.camera import Camera
from PIL import Image as PILImage
from manim.utils.iterables import list_update
from manim.scene.scene_file_writer import SceneFileWriter

# Manim 0.19 queues rendered frames for the video encoder without any limit. A 4K
# frame is 33 MB, so a slow encoder can exhaust memory. Make the renderer wait.
_open_stream = SceneFileWriter.open_partial_movie_stream


def _open_bounded_stream(self, *, animation_index: int, file_path=None):
    _open_stream(self, animation_index=animation_index, file_path=file_path)
    if hasattr(self, "queue"):
        self.queue.maxsize = 8


SceneFileWriter.open_partial_movie_stream = _open_bounded_stream  # pyright: ignore[reportAttributeAccessIssue]


def _paste_image(self, image_mobject, pixel_array):
    """Draws an upright picture straight onto the frame.

    Manim 0.19's own routine fails with current Pillow versions and redraws the
    whole frame for every picture; this one only touches the covered pixels and
    keeps sub-pixel positions, so moving pictures glide.
    """
    ul, ur, dl = image_mobject.points[:3]
    px = self.pixel_width / self.frame_width
    py = self.pixel_height / self.frame_height
    x0 = (ul[0] - self.frame_center[0]) * px + self.pixel_width / 2
    y0 = self.pixel_height / 2 - (ul[1] - self.frame_center[1]) * py
    w, h = (ur[0] - ul[0]) * px, (ul[1] - dl[1]) * py
    if w < 1 or h < 1:
        return
    left, top = max(0, int(np.floor(x0))), max(0, int(np.floor(y0)))
    right = min(self.pixel_width, int(np.ceil(x0 + w)))
    bottom = min(self.pixel_height, int(np.ceil(y0 + h)))
    if right <= left or bottom <= top:
        return
    source = PILImage.fromarray(np.asarray(image_mobject.pixel_array, np.uint8), "RGBA")
    kx, ky = source.width / w, source.height / h
    piece = source.transform((right - left, bottom - top), PILImage.Transform.AFFINE,
                             (kx, 0, (left - x0) * kx, 0, ky, (top - y0) * ky), PILImage.Resampling.BILINEAR)
    under = PILImage.fromarray(np.ascontiguousarray(pixel_array[top:bottom, left:right]), "RGBA")
    under.alpha_composite(piece)
    pixel_array[top:bottom, left:right] = np.asarray(under)


Camera.display_image_mobject = _paste_image

config.frame_width, config.frame_height = 16, 9
config.background_color = "#FFFFFF"

_FONTS = set(manimpango.list_fonts())
MATH_FONT = next((f for f in ("Cambria Math", "Latin Modern Math", "STIX Two Math", "DejaVu Math TeX Gyre")
                  if f in _FONTS), "Serif")
TEXT_FONT = next((f for f in ("Cambria", "Caladea", "Times New Roman") if f in _FONTS), "Serif")

# ---------------------------------------------------------------- colours
INK, MUTED = "#14183A", "#5C6590"
SAPPHIRE, EMERALD, RUBY, AMBER = "#1D4FC4", "#07875F", "#C21F4E", "#E59A0B"
AMETHYST, TEAL, COPPER, ROSE, INDIGO = "#6D35C9", "#07839B", "#BE6530", "#C9357C", "#3A47BE"
TERRA, JADE, GOLD, SAND, OCEAN, LAPIS = "#D2573B", "#0C9478", "#D4940F", "#C4843F", "#1767C9", "#2347B8"

# the same variable always has the same colour
COL = {"V": "#C97A00", "A": "#0F766E", "C": "#C2410C", "P": "#7C3AED", "S": "#1D4ED8", "L": "#C2410C",
       "a": "#2563EB", "b": "#0D9488", "c": "#DB2777", "d": "#8B5CF6", "h": "#E8690B", "l": "#15994A",
       "w": "#0891B2", "r": "#9333EA", "θ": "#DB2777", "π": "#475569", "B": "#0369A1",
       "d1": "#7C3AED", "d2": "#E8690B"}
GLYPH = {"V": "𝑉", "A": "𝐴", "C": "𝐶", "P": "𝑃", "S": "𝑆", "L": "𝐿", "B": "𝐵", "a": "𝑎", "b": "𝑏", "c": "𝑐",
         "d": "𝑑", "h": "ℎ", "l": "𝑙", "w": "𝑤", "r": "𝑟", "θ": "𝜃", "π": "𝜋"}


# ---------------------------------------------------------------- time
def clamp(x):
    return min(1.0, max(0.0, float(x)))


def prog(t, a, b):
    return clamp((t - a) / (b - a)) if b > a else float(t >= b)


def ease(t, a, b):
    x = prog(t, a, b)
    return x * x * x * (x * (6 * x - 15) + 10)


def settle(t, a, b):
    return 1 - (1 - prog(t, a, b)) ** 4


def pop(t, a, b):
    """Arrives slightly too big and springs back."""
    x = prog(t, a, b)
    return 1 + 2.70158 * (x - 1) ** 3 + 1.70158 * (x - 1) ** 2


def at(x, y):
    return np.array([float(x), float(y), 0.0])


def V(p):
    return at(p[0], p[1])


def mix(a, b, k):
    return interpolate_color(ManimColor(a), ManimColor(b), clamp(k))


# ---------------------------------------------------------------- appearance
def faded(m, k):
    if k >= 0.999:
        return m
    c = m.copy()
    for s in c.get_family():
        if isinstance(s, ImageMobject):
            px = np.array(s.pixel_array)
            px[:, :, 3] = (px[:, :, 3] * clamp(k)).astype(px.dtype)
            s.pixel_array = px
            continue
        for name in ("fill_rgbas", "stroke_rgbas", "background_stroke_rgbas"):
            arr = getattr(s, name, None)
            if arr is not None:
                arr = np.array(arr)
                arr[:, 3] *= k
                setattr(s, name, arr)
    return c


def enter(m, k, offset=(0, 0), grow=0.0):
    if k >= 0.999:
        return m
    c = faded(m, clamp(k)).copy()
    if grow:
        c.scale(1 - grow * (1 - k))
    return c.shift(V(offset) * (1 - k))


def draw_in(m, k):
    """Trace the outline first, then let the fill flow in."""
    if k >= 0.999:
        return m
    if isinstance(m, (DashedLine, DashedVMobject)):
        parts = list(m.submobjects)
        n = k * len(parts)
        out = VGroup(*(parts[i] for i in range(int(n))))
        if int(n) < len(parts):
            out.add(faded(parts[int(n)], n - int(n)))
        return out
    c = m.copy()
    line = clamp(k / 0.75)
    for s, o in zip(c.family_members_with_points(), m.family_members_with_points()):
        s.pointwise_become_partial(o, 0, line)
        arr = np.array(s.fill_rgbas)
        arr[:, 3] *= ease(k, 0.45, 1.0)
        s.fill_rgbas = arr
    return c


def written(m, k):
    if k >= 0.999:
        return m
    c = m.copy()
    glyphs = c.family_members_with_points()
    for i, g in enumerate(glyphs):
        a = clamp((k * (len(glyphs) + 4) - i) / 4)
        g.shift(DOWN * 0.12 * (1 - a) ** 2)
        for name in ("fill_rgbas", "stroke_rgbas", "background_stroke_rgbas"):
            arr = np.array(getattr(g, name))
            arr[:, 3] *= a
            setattr(g, name, arr)
    return c


# ---------------------------------------------------------------- lettering
@lru_cache(maxsize=None)
def _txt(s, size, color):
    """Math-font text. An invisible 'H' keeps every piece on one baseline."""
    t = Text("H" + s, font=MATH_FONT, font_size=96, disable_ligatures=True)
    t.scale(size / 96)
    base = t[0].get_bottom()[1]
    g = VGroup(*t.submobjects[1:]).set_fill(color, 1).set_stroke(width=0)
    g.shift(DOWN * base)
    return g


def txt(s, size: float = 36, color=INK):
    return _txt(s, size, str(color)).copy()


def var(name, size: float = 36, color=None):
    """A variable in its own colour. Names like d1 get a small index."""
    color = color or COL.get(name, INK)
    if name in ("d1", "d2"):
        base = txt(GLYPH["d"], size, color)
        sub = txt(name[1], int(size * 0.6), color)
        sub.shift(RIGHT * (base.get_right()[0] + 0.03 - sub.get_left()[0]) + DOWN * 0.0022 * size)
        return VGroup(base, sub)
    return txt(GLYPH.get(name, name), size, color)


@lru_cache(maxsize=None)
def _words(s, size, color, bold):
    m = Text(s, font=TEXT_FONT, font_size=96, color=color, weight=BOLD if bold else NORMAL, line_spacing=0.8)
    return m.scale(size / 96)


def words(s, size=28, color=INK, bold=False, width=None):
    m = _words(s, size, str(color), bold).copy()
    if width and m.width > width:
        m.scale_to_fit_width(width)
    return m


def text(s, pos, size, color=INK, bold=False, width=None, edge=None):
    m = words(s, size, color, bold, width)
    return m.move_to(V(pos)) if edge is None else m.move_to(V(pos), edge)


def build_formula(tokens, size=60):
    """Lays tokens out on one baseline. Returns (group, [(mobject, variable or None)]).

    A token is a variable, plain text, ("frac", top, bottom), ("pow", name, "2")
    or ("sub", name, "c"). Pieces stay separate so that letters can fly in.
    """
    items = []
    axis = 0.0065 * size
    for tk in tokens:
        extra = 0
        if isinstance(tk, tuple) and tk[0] == "frac":
            small = size * 0.74
            num = var(tk[1], small) if tk[1] in COL else txt(tk[1], small)
            den = txt(tk[2], small)
            bar = Line(LEFT, RIGHT, stroke_width=size * 0.05, color=INK)
            bar.set_length(max(num.width, den.width) + 0.14).move_to((0, axis, 0))
            num.next_to(bar, UP, buff=0.08)
            den.next_to(bar, DOWN, buff=0.08)
            m = VGroup(num, bar, den)
            parts = [(num, tk[1] if tk[1] in COL else None), (bar, None), (den, None)]
        elif isinstance(tk, tuple):
            kind, name, mark = tk
            base = var(name, size)
            low = txt(mark, size * 0.6, COL.get(name, INK))
            low.shift(RIGHT * (base.get_right()[0] + 0.04 - low.get_left()[0])
                      + (UP * 0.0058 * size if kind == "pow" else DOWN * 0.0022 * size))
            m = VGroup(base, low)
            parts = [(base, name), (low, None)]
        elif tk in COL:
            m = var(tk, size)
            parts = [(m, tk)]
        else:
            m = txt(tk, size)
            parts = [(m, None)]
            if tk == "=":
                extra = 0.1
        items.append((m, extra, parts))
    x = 0
    for m, extra, _ in items:
        m.shift(RIGHT * (x + extra - m.get_left()[0]))
        x = m.get_right()[0] + 0.085 + extra
    return VGroup(*(m for m, _, _ in items)), [p for _, _, parts in items for p in parts]


# ---------------------------------------------------------------- panels
def rbox(x, y, w, h, fill, stroke=None, sw: float = 0, op=1.0, radius=0.2):
    m = RoundedRectangle(width=w, height=h, corner_radius=min(radius, h / 2 - 0.001, w / 2 - 0.001))
    m.set_fill(fill, op).set_stroke(stroke or fill, sw).move_to(at(x, y))
    return m


def panel(x, y, w, h, color, fill: str | ManimColor = "#FFFFFF", radius=0.22):
    """Card with a soft shadow and a coloured halo."""
    box_ = rbox(x, y, w, h, fill, color, 2.6, 0.97, radius)
    halo = [box_.copy().set_fill(opacity=0).set_stroke(color, wd, op) for wd, op in ((17, 0.055), (8, 0.12))]
    shade = [rbox(x, y - off, w, h, "#1B2460", op=op, radius=radius) for off, op in ((0.14, 0.035), (0.07, 0.05))]
    return VGroup(*shade, *halo, box_)


def pill(name, pos, size=34):
    letter = var(name, size)
    letter.move_to(V(pos))
    back = rbox(pos[0], pos[1], max(letter.width + 0.26, 0.5), letter.height + 0.22, "#FFFFFF", COL[name], 2, 0.97, 0.13)
    shade = back.copy().set_fill("#1B2460", 0.10).set_stroke(width=0).shift(DOWN * 0.05)
    return VGroup(shade, back, letter)


def background():
    """White paper with a faint dot grid and three soft colour washes."""
    def blob(color, pos, r, op):
        return VGroup(*(Circle(radius=r * k, stroke_width=0).set_fill(color, op / 9)
                        for k in np.linspace(0.3, 1, 9))).move_to(pos)
    blobs = VGroup(blob("#3D7BFF", at(-7.4, 4.1), 3.6, 0.09), blob("#A24BFF", at(7.6, -3.9), 3.8, 0.09),
                   blob("#FFB020", at(7.7, 4.3), 2.7, 0.08), blob("#14C9A0", at(-7.6, -4.3), 2.6, 0.07))
    dots = VGroup(*(Dot((float(x), float(y), 0.0), radius=0.014, color="#C6CCEC")
                    for x in np.arange(-7.6, 7.7, 0.8) for y in np.arange(-4.0, 4.1, 0.8)))
    dots.set_opacity(0.5)
    return VGroup(blobs, dots)


# ---------------------------------------------------------------- arrows and dimensions
def arrow2(p, q, color, k=1.0):
    """Double headed arrow that grows out from its middle."""
    mid = (p + q) / 2
    p, q = mid + (p - mid) * k, mid + (q - mid) * k
    length = np.linalg.norm(q - p)
    if length < 0.05:
        return VGroup()
    u = (q - p) / length
    n = np.array([-u[1], u[0], 0])
    s = min(0.21, length * 0.3)
    g = VGroup(Line(p + u * s * 0.5, q - u * s * 0.5, color=color, stroke_width=4.6))
    for tip, d in ((p, 1), (q, -1)):
        g.add(Polygon(tip, tip + d * u * s + n * s * 0.43, tip + d * u * s - n * s * 0.43,
                      stroke_width=0, fill_color=color, fill_opacity=1))
    return g


def dim(name, a, b, direction, off=0.34, gap=0.33):
    """Measurement outside the figure: extension lines, arrow and pill."""
    a, b = V(a), V(b)
    d = V(direction)
    d = d / np.linalg.norm(d)
    p, q = a + d * off, b + d * off
    return dict(name=name, p=p, q=q, ext=[(a + d * 0.05, p + d * 0.1), (b + d * 0.05, q + d * 0.1)],
                label=(p + q) / 2 + d * gap, inner=False, dashed=False)


def side_dim(name, y_low, y_high, x_edge, low, high):
    """Vertical height to the right of a solid."""
    x = x_edge + 0.42
    p, q = at(x, y_low), at(x, y_high)
    return dict(name=name, p=p, q=q, ext=[(V(low), p + RIGHT * 0.1), (V(high), q + RIGHT * 0.1)],
                label=(p + q) / 2 + RIGHT * 0.37, inner=False, dashed=False)


def inner(name, a, b, label_dir, gap=0.3, dashed=False, label=True, along=0.5):
    """A line inside the figure: radius, altitude, diagonal or slant height."""
    a, b = V(a), V(b)
    d = V(label_dir)
    d = d / np.linalg.norm(d)
    return dict(name=name, p=a, q=b, ext=[], label=a + (b - a) * along + d * gap if label else None,
                inner=True, dashed=dashed)


def draw_dim(m, k, beat=0.0):
    """k runs from 0 to 1. beat makes the label jump when its letter is used."""
    out = []
    if k <= 0:
        return out
    color = COL[m["name"]]
    for s, e in m["ext"]:
        j = ease(k, 0.0, 0.5)
        if j > 0.02 and np.linalg.norm(e - s) > 0.05:
            out.append(DashedLine(s, s + (e - s) * j, dash_length=0.07, color=color, stroke_width=2.2))
    j = ease(k, 0.15, 0.8)
    if m["inner"]:
        if j > 0.02:
            end = m["p"] + (m["q"] - m["p"]) * j
            out.append(Line(m["p"], end, color="#FFFFFF", stroke_width=10))
            if m["dashed"]:
                out.append(DashedLine(m["p"], end, color=color, stroke_width=5, dash_length=0.12))
            else:
                out.append(Line(m["p"], end, color=color, stroke_width=5))
            out.append(Dot(m["p"], 0.065, color="#FFFFFF").set_stroke(INK, 1.5))
            out.append(Dot(end, 0.065, color=color))
    elif j > 0:
        out.append(arrow2(m["p"], m["q"], color, j))
    if m["label"] is not None:
        x = prog(k, 0.5, 1.0)
        if x > 0:
            size = pop(k, 0.5, 1.0) * (1 + 0.3 * np.sin(PI * clamp(beat)))
            tag = pill(m["name"], m["label"])
            if abs(size - 1) > 1e-3:
                tag.scale(max(size, 0.05), about_point=m["label"])
            out.append(faded(tag, clamp(x * 2.5)))
            if 0 < beat < 1:
                out.append(Circle(radius=0.28 + 0.45 * beat).set_stroke(color, 4, 1 - beat).move_to(m["label"]))
    return out


def fit(m, w, h):
    if m.width > w:
        m.scale_to_fit_width(w)
    if m.height > h:
        m.scale_to_fit_height(h)
    return m


class Drive(Animation):
    """Advances the timeline by exactly one rendered frame per time step."""

    def __init__(self, holder, render, frames, fps):
        self.render_at, self.fps = render, fps
        super().__init__(holder, run_time=(frames - 0.5) / fps, rate_func=linear)

    def interpolate_mobject(self, alpha):
        i = int(round(alpha * self.run_time * self.fps))
        self.mobject.submobjects = self.render_at(i / self.fps)


def glossy(m, col):
    """Light from the upper left: a three tone fill."""
    m.set_fill([mix(col, "#FFFFFF", 0.42), ManimColor(col), mix(col, "#0B1033", 0.3)], opacity=m.get_fill_opacity())
    m.set_sheen_direction(DOWN + RIGHT)
    return m


CORAL, SUN, PURPLE, MAGENTA, SKY = "#E4572E", "#F2A900", "#6D35C9", "#C21F6E", "#2AA8E8"


def poly(pts, fill, stroke=None, sw=0, op=1):
    return Polygon(*(at(*p) for p in pts), fill_color=fill, fill_opacity=op,
                   stroke_color=stroke or fill, stroke_width=sw)


def disc(x, y, r, fill, stroke=None, sw=0, op=1):
    return Circle(r, fill_color=fill, fill_opacity=op,
                  stroke_color=stroke or fill, stroke_width=sw).move_to(at(x, y))


def box(x, y, w, h, fill, stroke=None, sw=0, op=1, radius=0.0):
    stroke = stroke or fill
    if radius:
        m = RoundedRectangle(
            corner_radius=radius,
            width=w,
            height=h,
            fill_color=fill,
            fill_opacity=op,
            stroke_color=stroke,
            stroke_width=sw,
        )
    else:
        m = Rectangle(
            width=w,
            height=h,
            fill_color=fill,
            fill_opacity=op,
            stroke_color=stroke,
            stroke_width=sw,
        )
    return m.move_to(at(x, y))


def seg(a, b, color: str | ManimColor = INK, w=4, op=1):
    return Line(at(*a), at(*b), color=color, stroke_width=w, stroke_opacity=op)


def oval(x, y, w, h, fill, stroke=None, sw=0, op: float = 1.0):
    return Ellipse(width=w, height=h, fill_color=fill, fill_opacity=op,
                   stroke_color=stroke or fill, stroke_width=sw).move_to(at(x, y))


FRIENDS = [("circle", CORAL), ("triangle", SUN), ("square", SAPPHIRE),
           ("rhombus", EMERALD), ("hexagon", PURPLE), ("star", MAGENTA)]


def body_points(kind):
    def reg(n, r, a0):
        return [(r * np.cos(a0 + k * TAU / n), r * np.sin(a0 + k * TAU / n)) for k in range(n)]
    if kind == "triangle":
        return [(-.9, -.72), (.9, -.72), (0, .93)]
    if kind == "square":
        return reg(4, 1.0, PI / 4)
    if kind == "rhombus":
        return [(0, -.96), (.8, 0), (0, .96), (-.8, 0)]
    if kind == "hexagon":
        return reg(6, .88, 0)
    if kind == "star":
        return [((1.0 if k % 2 == 0 else .55) * np.cos(PI / 2 + k * PI / 5),
                 (1.0 if k % 2 == 0 else .55) * np.sin(PI / 2 + k * PI / 5)) for k in range(10)]
    return reg(48, .83, 0)


def friends(t):
    """Six shapes with eyes: they drop in, squash, blink, look around and jump."""
    g = VGroup(seg((-7.2, -1.7), (7.2, -1.7), "#DCE3F1", 6))
    for i, (kind, col) in enumerate(FRIENDS):
        x = -5.75 + 2.3 * i
        local = t - 0.22 * i
        pts = np.array(body_points(kind))
        low = -pts[:, 1].min()
        height, sx, sy = 0.0, 1.0, 1.0
        if local < 0.8:
            height = 6.5 * (1 - (max(local, 0) / 0.8) ** 2)
            sx, sy = 0.86, 1.14
        else:
            s = local - 0.8
            squash = 0.38 * np.exp(-5 * s) * np.cos(14 * s)
            sx, sy = 1 + squash, 1 - squash
            height = 0.04 * max(0, np.sin(5 * t + i))
        for start in (2.4,):
            q = (t - start - 0.13 * i) / 0.75
            if 0 < q < 1:
                height += 1.5 * np.sin(PI * q)
                sx, sy = 1 - 0.13 * np.sin(PI * q), 1 + 0.17 * np.sin(PI * q)
        base = -1.7 + height
        g.add(oval(x, -1.82, max(0.35, 1.5 - 0.35 * height), 0.2, "#C9D2E6", op=0.8))
        world = [(x + a * sx, base + (b + low) * sy) for a, b in pts]
        g.add(glossy(poly(world, col, mix(col, INK, 0.35), 5), col))
        eye_y = base + (low - (0.12 if kind == "triangle" else -0.08)) * sy
        blink = 0.12 if (t + i * 0.63) % 2.3 < 0.13 else 1.0
        look = 0.065 * np.sin(1.8 * t - 0.5 * i)
        for side in (-1, 1):
            ex = x + side * 0.22 * sx
            g.add(oval(ex, eye_y, 0.34, 0.4 * blink, WHITE))
            if blink == 1.0:
                g.add(disc(ex + look, eye_y - 0.02, 0.085, INK), disc(ex + look + .03, eye_y + .02, 0.028, WHITE))
        g.add(ArcBetweenPoints(at(x - .2, eye_y - .32), at(x + .2, eye_y - .32),
                               angle=PI * (.75 if height > .4 else .5), color=INK, stroke_width=4))
    return g


def town():
    """Named parts of a little world built only from basic shapes."""
    sun = VGroup(disc(-5.9, 2.2, .62, SUN))
    ground = VGroup(box(0, -2.55, 16.2, .7, "#41C98B"), box(0, -3.45, 16.2, 1.1, "#35415F"))
    house = VGroup(box(-4.7, -1.2, 2.4, 2.0, "#FF8A5B"), poly([(-6.2, -.2), (-3.2, -.2), (-4.7, 1.25)], MAGENTA),
                   box(-4.7, -1.65, .6, 1.1, "#5B2A86"), box(-5.4, -.85, .48, .48, "#FFF1B8"),
                   box(-4.0, -.85, .48, .48, "#FFF1B8"), disc(-4.7, .35, .25, "#FFF1B8"))
    towers = VGroup(box(-1.9, -.65, 1.25, 3.1, SAPPHIRE), box(-.55, -1.15, 1.15, 2.1, TEAL),
                    poly([(-2.52, .9), (-1.28, .9), (-1.9, 1.55)], PURPLE))
    for x, rows in [(-2.17, 5), (-1.63, 5), (-.8, 3), (-.3, 3)]:
        for k in range(rows):
            towers.add(box(x, -1.75 + .52 * k, .27, .3, "#D9F4FF"))
    trees = VGroup()
    for x, s in [(1.0, 1.0), (6.7, .85)]:
        trees.add(box(x, -1.95, .24 * s, .5, "#8A5230"),
                  *(poly([(x - (.75 - .15 * k) * s, -1.75 + .55 * k * s), (x + (.75 - .15 * k) * s, -1.75 + .55 * k * s),
                          (x, -.65 + .55 * k * s)], ["#0E8F62", EMERALD, "#3BD39B"][k]) for k in range(3)))
    pyramid = VGroup(poly([(1.9, -2.2), (3.1, -2.2), (3.1, -.55)], "#E58A1F"),
                     poly([(3.1, -2.2), (4.3, -2.2), (3.1, -.55)], "#B86410"))
    rocket = VGroup(poly([(4.65, -1.75), (5.05, -.75), (5.05, -1.75)], CORAL),
                    poly([(6.05, -1.75), (5.65, -.75), (5.65, -1.75)], CORAL),
                    box(5.35, -.8, .72, 1.9, "#E3E9F8", INK, 3),
                    poly([(4.99, .15), (5.71, .15), (5.35, 1.0)], CORAL),
                    disc(5.35, -.35, .23, SKY, INK, 4), disc(5.35, -.98, .14, SKY, INK, 4))
    return sun, ground, house, towers, trees, pyramid, rocket


def car(x, spin):
    g = VGroup(poly([(x - .72, -2.85), (x - .42, -2.36), (x + .38, -2.36), (x + .72, -2.85)], "#FFD34D"),
               box(x, -3.02, 2.1, .5, CORAL, radius=.2), box(x - .2, -2.6, .4, .3, "#D9F4FF"),
               box(x + .27, -2.6, .34, .3, "#D9F4FF"))
    for dx in (-.65, .65):
        g.add(disc(x + dx, -3.3, .3, INK), disc(x + dx, -3.3, .13, WHITE))
        g.add(seg((x + dx, -3.3), (x + dx + .27 * np.cos(spin), -3.3 + .27 * np.sin(spin)), SUN, 4))
    return g


def living(t):
    """Everything that keeps moving once the little world has been assembled."""
    g = VGroup()
    for k in range(12):
        a = k * TAU / 12 + 0.6 * t
        ln = 1.02 + .14 * np.sin(5 * t + k)
        g.add(seg((-5.9 + .78 * np.cos(a), 2.2 + .78 * np.sin(a)),
                  (-5.9 + ln * np.cos(a), 2.2 + ln * np.sin(a)), SUN, 8))
    for x0, y, s in [(-3.0, 2.55, 1.0), (2.0, 3.1, .75), (6.0, 2.1, .9)]:
        x = -7.2 + (x0 + 7.2 + .55 * t) % 14.6
        g.add(*(disc(x + dx * s, y + dy * s, r * s, "#DDEEFF") for dx, dy, r in
                [(0, 0, .46), (.5, -.08, .34), (-.5, -.1, .32)]))
    for k in range(12):
        g.add(seg((-7.8 + (k * 1.4 - 1.7 * t) % 15.6, -3.55), (-7.2 + (k * 1.4 - 1.7 * t) % 15.6, -3.55), WHITE, 6))
    dy = living_lift(t)
    if t > 0.6:
        for k in range(14):
            age = (2.2 * t + k / 14) % 1
            x = 5.35 + .5 * age * np.sin(k * 2.4)
            y = -1.85 - 1.0 * age + dy
            if y < 4.4:
                g.add(disc(x, y, .08 + .2 * age, [SUN, CORAL, "#FFD97A"][k % 3], op=1 - .7 * age))
    g.add(car(-8.6 + 4.6 * t, -15.3 * t))
    return g


def living_lift(t):
    return 1.0 * max(0.0, t - 0.9) ** 2.2


def ring_points(n, r=2.0):
    """Every outline has 120 points, so one shape flows into the next."""
    ang = PI / 2 + np.linspace(0, TAU, n, endpoint=False)
    corners = [r * np.array([np.cos(a), np.sin(a), 0]) for a in ang]
    return np.array([interpolate(corners[i], corners[(i + 1) % n], j / (120 // n))
                     for i in range(n) for j in range(120 // n)])


MORPHS = [(3, CORAL, "a triangle"), (4, SUN, "a square"), (5, EMERALD, "a pentagon"),
          (6, TEAL, "a hexagon"), (120, MAGENTA, "and a circle!")]


# ===========================================================================
# Realistic solids. Every solid is convex, so each pixel is found by casting a
# ray through the body; this gives smooth shading, gloss, glass and liquid.
# ===========================================================================
TILT = 22 * DEGREES
FIG = at(-3.75, 0.55)
LIGHT = np.array([-0.45, 0.60, 0.66])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
HALF = (LIGHT + np.array([0, 0, 1.0])) / np.linalg.norm(LIGHT + np.array([0, 0, 1.0]))
NAVY_RGB = np.array([11, 16, 48], np.float32)


def rgb(c):
    h = str(ManimColor(c).to_hex()).lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def matrix(yaw):
    c, s = np.cos(yaw), np.sin(yaw)
    ct, st = np.cos(TILT), np.sin(TILT)
    return np.array([[1, 0, 0], [0, ct, -st], [0, st, ct]]) @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


class Solid:
    """kind: hull, sphere, bowl, cylinder or cone, centred on the origin."""

    def __init__(self, kind, r=1.0, half=1.0, verts=None, faces=None, center=(0, 0)):
        self.kind, self.r, self.h = kind, r, half
        self.center = V(center)
        if kind == "hull":
            if verts is None:
                raise ValueError("Hull solids require verts")
            if faces is None:
                raise ValueError("Hull solids require faces")
            self.verts = np.array(verts, float)
            self.faces = faces
            self.planes = []
            mid = self.verts.mean(axis=0)
            for f in faces:
                p = self.verts[list(f)]
                n = np.cross(p[1] - p[0], p[2] - p[0])
                n /= np.linalg.norm(n)
                if np.dot(n, p.mean(axis=0) - mid) < 0:
                    n = -n
                self.planes.append((n, float(np.dot(n, p[0]))))
            self.y_low, self.y_high = self.verts[:, 1].min(), self.verts[:, 1].max()
        elif kind == "sphere":
            self.y_low, self.y_high = -r, r
        elif kind == "bowl":  # a half sphere with its flat face on top
            self.y_low, self.y_high = half - r, half
        else:
            self.y_low, self.y_high = -half, half

    def pt(self, p, yaw=0.0):
        q = matrix(yaw) @ np.array(p, float)
        return self.center + at(q[0], q[1])

    # ---- ray casting ----------------------------------------------------------
    def cast(self, gx, gy, yaw, level=None, shrink=1.0):
        """Returns hit mask and, for the near and far hit, (surface id, normal, point)."""
        M = matrix(yaw)
        d = M.T @ np.array([0.0, 0.0, -1.0])
        o = np.stack([gx, gy, np.full_like(gx, 10.0)], axis=-1) @ M  # M.T applied to each point
        t0 = np.full(gx.shape, -1e9)
        t1 = np.full(gx.shape, 1e9)
        id0 = np.zeros(gx.shape, np.int8)
        id1 = np.zeros(gx.shape, np.int8)
        miss = np.zeros(gx.shape, bool)

        def clip(a, b, ida, idb):
            nonlocal t0, t1, id0, id1
            near, far = a > t0, b < t1
            t0, id0 = np.where(near, a, t0), np.where(near, ida, id0)
            t1, id1 = np.where(far, b, t1), np.where(far, idb, id1)

        def plane(n, c, ident):
            nonlocal miss
            den = float(np.dot(n, d))
            num = c - o @ n
            if abs(den) < 1e-9:
                miss |= num < 0
                return
            t = num / den
            big = np.full(gx.shape, 1e9)
            if den < 0:
                clip(t, big, ident, ident)
            else:
                clip(-big, t, ident, ident)

        def quadric(A, B, C):
            nonlocal miss
            disc = B * B - 4 * A * C
            miss |= disc <= 0
            root = np.sqrt(np.maximum(disc, 0))
            clip((-B - root) / (2 * A), (-B + root) / (2 * A), 0, 0)

        r = self.r * shrink
        if self.kind == "hull":
            mid = self.verts.mean(axis=0)
            for i, (n, c) in enumerate(self.planes):
                base = float(np.dot(n, mid))
                plane(n, base + (c - base) * shrink, i)
        elif self.kind in ("sphere", "bowl"):
            y0 = self.h if self.kind == "bowl" else 0.0
            p = o - np.array([0, y0, 0])
            quadric(float(d @ d), 2 * (p @ d), (p * p).sum(-1) - r * r)
            if self.kind == "bowl":
                plane(np.array([0, 1.0, 0]), y0 - (1 - shrink), 1)
        else:
            h = self.h
            if self.kind == "cylinder":
                A = d[0] ** 2 + d[2] ** 2
                B = 2 * (o[..., 0] * d[0] + o[..., 2] * d[2])
                C = o[..., 0] ** 2 + o[..., 2] ** 2 - r * r
            else:
                k2 = (r / (2 * h)) ** 2
                e = h - o[..., 1]
                A = d[0] ** 2 + d[2] ** 2 - k2 * d[1] ** 2
                B = 2 * (o[..., 0] * d[0] + o[..., 2] * d[2] + k2 * e * d[1])
                C = o[..., 0] ** 2 + o[..., 2] ** 2 - k2 * e * e
            quadric(A, B, C)
            plane(np.array([0, 1.0, 0]), h - (1 - shrink), 1)
            plane(np.array([0, -1.0, 0]), h * shrink, 2)
        if level is not None:
            plane(np.array([0, 1.0, 0]), level, 9)
        hit = (t1 > t0) & ~miss

        def surface(t, ids):
            p = o[hit] + d * t[hit][:, None]
            ident = ids[hit]
            n = np.zeros_like(p)
            if self.kind == "hull":
                for i, (nn, _) in enumerate(self.planes):
                    n[ident == i] = nn
            else:
                curved = ident == 0
                q = p[curved]
                if self.kind in ("sphere", "bowl"):
                    m = q - np.array([0, self.h if self.kind == "bowl" else 0.0, 0])
                elif self.kind == "cylinder":
                    m = q * np.array([1, 0, 1])
                else:
                    k2 = (r / (2 * self.h)) ** 2
                    m = np.stack([q[:, 0], k2 * (self.h - q[:, 1]), q[:, 2]], axis=-1)
                n[curved] = m / np.maximum(np.linalg.norm(m, axis=-1, keepdims=True), 1e-9)
                n[ident == 1] = (0, 1, 0)
                n[ident == 2] = (0, -1, 0)
            n[ident == 9] = (0, 1, 0)
            return ident, n @ M.T, p

        return hit, surface(t0, id0), surface(t1, id1)


def shade(base, normal, gloss=1.0):
    """Dark to light ramp, a sharp highlight and a little reflected light at the rim."""
    lit = np.clip(normal @ LIGHT, 0, 1).astype(np.float32)[:, None]
    base = rgb(base)
    dark = base * 0.45 + NAVY_RGB * 0.55
    pale = base * 0.45 + 255 * 0.55
    low = dark + (base - dark) * np.clip(lit / 0.62, 0, 1)
    high = base + (pale - base) * np.clip((lit - 0.62) / 0.38, 0, 1) ** 2
    out = np.where(lit < 0.62, low, high)
    spec = np.clip(normal @ HALF, 0, 1).astype(np.float32)[:, None] ** 48
    rim = (1 - np.clip(normal[:, 2], 0, 1)).astype(np.float32)[:, None] ** 3
    out = out + (255 - out) * np.clip(gloss * (0.72 * spec + 0.28 * rim), 0, 1)
    return out


def over(dst, a_dst, src, a_src):
    """Porter Duff 'over' for straight alpha colour arrays."""
    a = a_src + a_dst * (1 - a_src)
    c = (src * a_src + dst * a_dst * (1 - a_src)) / np.maximum(a, 1e-6)
    return c, a


def render_solid(solid, yaw, color, alpha=1.0, paint=(), liquid=None, window=(5.4, 4.7), scale=1.0):
    """One ImageMobject of the solid.

    paint  : list of (surface id, colour, fraction) - highlights faces, curved
             faces sweep round.
    liquid : (fraction of height, colour) - fills the body.
    """
    ppu = config.pixel_width / 16
    W, H = max(8, int(round(window[0] * ppu * scale))), max(8, int(round(window[1] * ppu * scale)))
    ww, wh = W / ppu / scale, H / ppu / scale
    xs = ((np.arange(W) + 0.5) / W - 0.5) * ww
    ys = (0.5 - (np.arange(H) + 0.5) / H) * wh
    gx, gy = np.meshgrid(xs, ys)
    hit, (id_f, n_f, p_f), (id_b, n_b, p_b) = solid.cast(gx, gy, yaw)
    count = int(hit.sum())
    col = np.zeros((count, 3), np.float32)
    a = np.zeros((count, 1), np.float32)

    def painted(ident, p, normal, front):
        c = np.zeros((count, 3), np.float32)
        m = np.zeros((count, 1), np.float32)
        for sid, hue, k, weight in paint:
            if k <= 0 or weight <= 0:
                continue
            sel = ident == sid
            if sid == 0 and solid.kind != "hull":
                turn = (np.arctan2(p[:, 0], p[:, 2]) + np.pi) / (2 * np.pi)
                sel = sel & (turn <= k)
                strength = weight
            else:
                strength = min(1.0, k) * weight
            if sel.any():
                face_n = normal[sel] if front else -normal[sel]
                c[sel] = shade(hue, face_n, 0.8)
                m[sel] = strength
        return c, m

    glass = 0.0
    if paint:
        glass = max(min(1.0, k * 3) * w for _, _, k, w in paint)
    if liquid and liquid[0] > 0:
        glass = max(glass, min(1.0, liquid[0] * 6))

    # far side first, so faces at the back show through the glass
    if glass > 0:
        c, m = painted(id_b, p_b, n_b, False)
        col, a = over(col, a, c, m * 0.92)
    if liquid and liquid[0] > 0:
        level = solid.y_low + (solid.y_high - solid.y_low) * min(liquid[0], 1.0)
        wet, (lid, ln, lp), _ = solid.cast(gx, gy, yaw, level=level, shrink=0.975)
        both = wet & hit
        if both.any():
            sel_w = both[wet]
            sel_h = both[hit]
            normal = ln[sel_w]
            lc = shade(liquid[1], normal, 0.6) * 0.62 + rgb(liquid[1]) * 0.38
            top = lid[sel_w] == 9
            lc[top] = rgb(liquid[1]) * 0.55 + 255 * 0.45
            c = np.zeros_like(col)
            m = np.zeros_like(a)
            c[sel_h], m[sel_h] = lc, 0.97
            col, a = over(col, a, c, m)
    front = shade(color, n_f)
    front_a = np.full((count, 1), alpha * (1 - 0.87 * glass), np.float32)
    col, a = over(col, a, front, front_a)
    if paint:
        c, m = painted(id_f, p_f, n_f, True)
        col, a = over(col, a, c, m * 0.86)
    if glass > 0:  # reflections stay on top of the glass
        spec = np.clip(n_f @ HALF, 0, 1).astype(np.float32)[:, None] ** 40
        col, a = over(col, a, np.full_like(col, 255), spec * 0.55 * glass)

    img = np.zeros((H, W, 4), np.uint8)
    img[hit, :3] = np.clip(col, 0, 255).astype(np.uint8)
    img[hit, 3] = np.clip(a[:, 0] * 255, 0, 255).astype(np.uint8)
    out = ImageMobject(img)
    out.set_resampling_algorithm(RESAMPLING_ALGORITHMS["linear"])
    out.stretch_to_fit_width(ww)
    out.stretch_to_fit_height(wh)
    out.move_to(solid.center)
    return out


def path_of(points, color, width, op=1.0):
    m = VMobject(stroke_color=color, stroke_width=width, stroke_opacity=op, fill_opacity=0)
    m.set_points_as_corners(points)
    return m


def outlines(solid, yaw, color, k=1.0):
    """Crisp edges over the shaded body; hidden edges are dashed."""
    line = mix(color, "#0B1033", 0.42)
    soft = mix(color, "#FFFFFF", 0.35)
    out = []
    if k <= 0:
        return out

    def stroke(points, width=2.8, op=1.0, hidden=False):
        if hidden:
            m = DashedVMobject(path_of(points, line, 2.0, 0.5 * op), num_dashes=max(6, len(points) // 3 or 12))
            out.append(faded(m, k))
        else:
            m = path_of(points, line, width, op)
            if k < 1:
                m.pointwise_become_partial(m.copy(), 0, k)
            out.append(m)

    def circle(r, y, a0=0.0, a1=TAU, n=72):
        return [solid.pt((r * np.sin(u), y, r * np.cos(u)), yaw) for u in np.linspace(a0, a1, n)]

    def meridians(radius_at, count=8, ys=(0, 1)):
        for u in np.arange(count) * TAU / count:
            pts, front = [], []
            for y in np.linspace(ys[0], ys[1], 18):
                r = radius_at(y)
                pts.append(solid.pt((r * np.sin(u), y, r * np.cos(u)), yaw))
            if np.cos(u + yaw) > 0.05:
                out.append(faded(path_of(pts, soft, 1.8, 0.75), k))

    if solid.kind == "hull":
        M = matrix(yaw)
        seen = {}
        for f, (n, _) in zip(solid.faces, solid.planes):
            vis = (M @ n)[2] > 1e-6
            for i in range(len(f)):
                key = tuple(sorted((f[i], f[(i + 1) % len(f)])))
                seen[key] = seen.get(key, False) or vis
        for (i, j), vis in seen.items():
            pts = [solid.pt(solid.verts[i] * (1 - s) + solid.verts[j] * s, yaw) for s in np.linspace(0, 1, 7)]
            stroke([pts[0], pts[-1]] if vis else pts, hidden=not vis)
    elif solid.kind == "cylinder":
        r, h = solid.r, solid.h
        meridians(lambda y: r, ys=(-h, h))
        stroke(circle(r, h))
        front = -yaw
        stroke(circle(r, -h, front - PI / 2, front + PI / 2))
        stroke(circle(r, -h, front + PI / 2, front + 3 * PI / 2), hidden=True)
        for side in (-1, 1):
            stroke([solid.center + at(side * r, -h * np.cos(TILT)), solid.center + at(side * r, h * np.cos(TILT))])
    elif solid.kind == "cone":
        r, h = solid.r, solid.h
        meridians(lambda y: r * (h - y) / (2 * h), ys=(-h, h))
        apex, base = solid.pt((0, h, 0)), solid.pt((0, -h, 0))
        b, dist = r * np.sin(TILT), apex[1] - base[1]
        tx, ty = r * np.sqrt(1 - (b / dist) ** 2), b * b / dist
        stroke([base + at(-tx, ty), apex])
        stroke([apex, base + at(tx, ty)])
        u0 = np.arctan2(tx, -ty / np.sin(TILT))
        front = -yaw
        stroke(circle(r, -h, front - u0, front + u0))
        stroke(circle(r, -h, front + u0, front + TAU - u0), hidden=True)
    else:
        r = solid.r
        c = solid.pt((0, solid.h if solid.kind == "bowl" else 0, 0))
        if solid.kind == "sphere":
            stroke([c + at(r * np.cos(a), r * np.sin(a)) for a in np.linspace(0, TAU, 96)])
            front = -yaw
            stroke(circle(r, 0, front - PI / 2, front + PI / 2), 2.2, 0.8)
            stroke(circle(r, 0, front + PI / 2, front + 3 * PI / 2), hidden=True)
            for u in np.arange(5) * TAU / 5:
                pts = [solid.pt((r * np.cos(p) * np.sin(u), r * np.sin(p), r * np.cos(p) * np.cos(u)), yaw)
                       for p in np.linspace(-PI / 2, PI / 2, 30)]
                if np.cos(u + yaw) > 0.15:
                    out.append(faded(path_of(pts, soft, 1.6, 0.55), k))
        else:
            y = solid.h
            stroke(circle(r, y))
            stroke([c + at(r * np.cos(a), r * np.sin(a)) for a in np.linspace(PI, TAU, 60)])
            for u in np.arange(7) * TAU / 7:
                pts = [solid.pt((r * np.cos(p) * np.sin(u), y + r * np.sin(p), r * np.cos(p) * np.cos(u)), yaw)
                       for p in np.linspace(-PI / 2, -0.04, 20)]
                if np.cos(u + yaw) > 0.15:
                    out.append(faded(path_of(pts, soft, 1.6, 0.6), k))
    return out


def box_solid(x, y, z, center):
    v = [(-x, -y, z), (x, -y, z), (x, -y, -z), (-x, -y, -z), (-x, y, z), (x, y, z), (x, y, -z), (-x, y, -z)]
    # 0 bottom, 1 top, 2 front, 3 back, 4 left, 5 right
    f = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (3, 2, 6, 7), (0, 3, 7, 4), (1, 2, 6, 5)]
    return Solid("hull", verts=v, faces=f, center=center)


def prism_solid(r, h, center):
    ang = [PI / 2 - PI / 6 + i * PI / 3 for i in range(6)]
    low = [(r * np.cos(a), -h, r * np.sin(a)) for a in ang]
    high = [(x, h, z) for x, _, z in low]
    f = [tuple(range(6)), tuple(range(6, 12))]
    f += [(i, (i + 1) % 6, (i + 1) % 6 + 6, i + 6) for i in range(6)]
    return Solid("hull", verts=low + high, faces=f, center=center)


def pyramid_solid(x, y, center):
    v = [(-x, -y, x), (x, -y, x), (x, -y, -x), (-x, -y, -x), (0, y, 0)]
    f = [(0, 1, 2, 3), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    return Solid("hull", verts=v, faces=f, center=center)


# ===========================================================================
# The sixteen figures with their measurements and formulas.
# ===========================================================================
F = FIG


K = 1.08  # size of the flat figures


def P2(x, y):
    return F + K * at(x, y)


def circle_pts(cx, cy, r, a0=0.0, a1=TAU, n=120):
    return [P2(cx + r * np.cos(a), cy + r * np.sin(a)) for a in np.linspace(a0, a1, n + 1)]


FR = lambda top, bottom: ("frac", top, bottom)
PW = lambda name, p="2": ("pow", name, p)
SB = lambda name, s: ("sub", name, s)


def plane_shapes():
    out = []
    # 1 circle
    r = 1.75
    ring = circle_pts(0, 0, r)
    wedges = [[P2(0, 0)] + circle_pts(0, 0, r, PI / 2 + i * TAU / 16, PI / 2 + (i + 1) * TAU / 16, 6)
              for i in range(16)]
    out.append(dict(
        name="CIRCLE", sub="From the centre to the edge", color=EMERALD, outline=ring,
        dims=[inner("r", P2(0, 0), P2(r, 0), UP, 0.34)],
        formulas=[("Circumference", ["C", "=", "2", "π", "r"], "#C8501A", ("trace", [(ring, "#F07A1E")])),
                  ("Area", ["A", "=", "π", PW("r")], "#0E7C86",
                   ("area", [(w, ["#FFC233", "#FF7A59"][i % 2]) for i, w in enumerate(wedges)]))],
        where=[("C", "Circumference"), ("A", "Area"), ("r", "Radius"), ("π", "3.1416")]))
    # 2 triangle
    A, B, C, D = P2(-0.55, 1.6), P2(-2.4, -1.25), P2(2.4, -1.25), P2(-0.55, -1.25)
    out.append(dict(
        name="TRIANGLE", sub="The height meets the base at 90°", color=TERRA, outline=[B, C, A, B],
        dims=[dim("b", B, C, DOWN, 0.3), inner("h", A, D, RIGHT, 0.3, True),
              dim("a", C, A, (2.85, 2.95), 0.26), dim("c", A, B, (-2.85, 1.85), 0.26)],
        formulas=[("Area", ["A", "=", FR("1", "2"), "b", "h"], "#0E7C86",
                   ("area", [([B, D, A], "#2FBFA5"), ([D, C, A], "#FFC233")])),
                  ("Perimeter", ["P", "=", "a", "+", "b", "+", "c"], "#C8501A",
                   ("trace", [([C, A], COL["a"]), ([B, C], COL["b"]), ([A, B], COL["c"])]))],
        where=[("A", "Area"), ("b", "Base"), ("h", "Height"), ("a", "Side"), ("c", "Side"), ("P", "Perimeter")]))
    # 3 rectangle
    x, y = 2.35, 1.4
    pts = [P2(-x, -y), P2(x, -y), P2(x, y), P2(-x, y)]
    cells = []
    for j in range(3):
        for i in range(5):
            u, v = -x + 2 * x * i / 5, -y + 2 * y * j / 3
            cells.append(([P2(u, v), P2(u + 0.4 * x, v), P2(u + 0.4 * x, v + 2 * y / 3), P2(u, v + 2 * y / 3)],
                          ["#35C3A8", "#FFC845"][(i + j) % 2]))
    sides = [(pts[0], pts[1]), (pts[1], pts[2]), (pts[2], pts[3]), (pts[3], pts[0])]
    out.append(dict(
        name="RECTANGLE", sub="Opposite sides have equal lengths", color=SAPPHIRE, outline=pts + pts[:1],
        dims=[dim("l", pts[0], pts[1], DOWN, 0.3), dim("w", pts[1], pts[2], RIGHT, 0.3)],
        formulas=[("Area", ["A", "=", "l", "×", "w"], "#0E7C86", ("area", cells)),
                  ("Perimeter", ["P", "=", "2", "(", "l", "+", "w", ")"], "#C8501A",
                   ("trace", [(list(s), COL["l" if i % 2 == 0 else "w"]) for i, s in enumerate(sides)]))],
        where=[("A", "Area"), ("P", "Perimeter"), ("l", "Length"), ("w", "Width")]))
    # 4 square
    a = 1.55
    pts = [P2(-a, -a), P2(a, -a), P2(a, a), P2(-a, a)]
    cells = []
    for j in range(4):
        for i in range(4):
            u, v, s = -a + a * i / 2, -a + a * j / 2, a / 2
            cells.append(([P2(u, v), P2(u + s, v), P2(u + s, v + s), P2(u, v + s)],
                          ["#FFC845", "#FF7A8A"][(i + j) % 2]))
    sides = [(pts[0], pts[1]), (pts[1], pts[2]), (pts[2], pts[3]), (pts[3], pts[0])]
    out.append(dict(
        name="SQUARE", sub="Four equal sides and four right angles", color=AMETHYST, outline=pts + pts[:1],
        dims=[dim("a", pts[0], pts[1], DOWN, 0.28), dim("a", pts[1], pts[2], RIGHT, 0.3),
              dim("a", pts[3], pts[0], LEFT, 0.3)],
        formulas=[("Area", ["A", "=", PW("a")], "#0E7C86", ("area", cells)),
                  ("Perimeter", ["P", "=", "4", "a"], "#C8501A",
                   ("trace", [(list(s), c) for s, c in zip(sides, ["#F07A1E", "#16A085", "#2563EB", "#DB2777"])]))],
        where=[("A", "Area"), ("P", "Perimeter"), ("a", "Side length")]))
    # 5 parallelogram
    A, B, C, E, Ft = P2(-2.75, -1.25), P2(1.35, -1.25), P2(2.45, 1.35), P2(-1.65, 1.35), P2(-1.65, -1.25)
    out.append(dict(
        name="PARALLELOGRAM", sub="Use the perpendicular height", color=ROSE, outline=[A, B, C, E, A],
        dims=[dim("b", A, B, DOWN, 0.3), inner("h", E, Ft, RIGHT, 0.3, True),
              dim("a", B, C, (2.6, -1.1), 0.26)],
        formulas=[("Area", ["A", "=", "b", "h"], "#0E7C86",
                   ("shear", ([Ft, B, C, E], "#35C3A8"), ([A, Ft, E], "#FFB52E"), K * at(4.1, 0))),
                  ("Perimeter", ["P", "=", "2", "(", "a", "+", "b", ")"], "#C8501A",
                   ("trace", [([A, B], COL["b"]), ([B, C], COL["a"]), ([C, E], COL["b"]), ([E, A], COL["a"])]))],
        where=[("A", "Area"), ("P", "Perimeter"), ("b", "Base"), ("h", "Height"), ("a", "Slant side")]))
    # 6 rhombus
    L_, T, R_, Bm, O = P2(-2.55, 0), P2(0, 1.7), P2(2.55, 0), P2(0, -1.7), P2(0, 0)
    sides = [(T, R_), (R_, Bm), (Bm, L_), (L_, T)]
    out.append(dict(
        name="RHOMBUS", sub="The diagonals meet at 90°", color=TEAL, outline=[L_, Bm, R_, T, L_],
        dims=[inner("d1", T, Bm, LEFT, 0.36, along=0.3), inner("d2", L_, R_, DOWN, 0.34, True, along=0.72),
              dim("a", T, R_, (1.7, 2.55), 0.24)],
        formulas=[("Area", ["A", "=", FR("1", "2"), "d1", "d2"], "#0E7C86",
                   ("area", [([O, T, R_], "#FFC845"), ([O, R_, Bm], "#FF7A8A"), ([O, Bm, L_], "#A78BFA"),
                             ([O, L_, T], "#38BDF8")])),
                  ("Perimeter", ["P", "=", "4", "a"], "#C8501A",
                   ("trace", [(list(s), c) for s, c in zip(sides, ["#F07A1E", "#16A085", "#2563EB", "#DB2777"])]))],
        where=[("A", "Area"), ("P", "Perimeter"), ("d1", "Diagonal"), ("d2", "Diagonal"), ("a", "Side")]))
    # 7 trapezium
    A, B, C, E, Ft = P2(-2.6, -1.25), P2(2.6, -1.25), P2(1.35, 1.35), P2(-1.45, 1.35), P2(-1.45, -1.25)
    out.append(dict(
        name="TRAPEZIUM", sub="The parallel sides are a and b", color=GOLD, outline=[A, B, C, E, A],
        dims=[dim("b", A, B, DOWN, 0.3), dim("a", E, C, UP, 0.24, 0.3), inner("h", E, Ft, RIGHT, 0.3, True),
              dim("d", B, C, (2.6, 1.25), 0.26), dim("c", A, E, (-2.6, 1.1), 0.26)],
        formulas=[("Area", ["A", "=", FR("1", "2"), "(", "a", "+", "b", ")", "h"], "#0E7C86",
                   ("area", [([E, A, B], "#2FBFA5"), ([E, B, C], "#A78BFA")])),
                  ("Perimeter", ["P", "=", "a", "+", "b", "+", "c", "+", "d"], "#C8501A",
                   ("trace", [([E, C], COL["a"]), ([A, B], COL["b"]), ([A, E], COL["c"]), ([B, C], COL["d"])]))],
        where=[("A", "Area"), ("a", "Top"), ("b", "Base"), ("h", "Height"), ("c", "Side"), ("d", "Side")]))
    # 8 sector
    rr, a0, a1, oy = 3.3, PI / 4, 3 * PI / 4, -1.55
    O = P2(0, oy)
    arc = circle_pts(0, oy, rr, a0, a1, 60)
    wedges = [[O] + circle_pts(0, oy, rr, a1 - (i + 1) * (a1 - a0) / 9, a1 - i * (a1 - a0) / 9, 8) for i in range(9)]
    right, left = arc[0], arc[-1]
    theta = dict(name="θ", p=O, q=O, ext=[], label=P2(0, oy + 1.25), inner=True, dashed=False,
                 arc=circle_pts(0, oy, 0.8, a0, a1, 30))
    out.append(dict(
        name="CIRCLE SECTOR", sub="The central angle θ is measured in degrees", color=INDIGO,
        outline=[O] + arc + [O],
        dims=[inner("r", O, right, (1, -1), 0.33), inner("r", O, left, (-1, -1), 0.33), theta],
        formulas=[("Arc length", ["L", "=", FR("θ", "360"), "×", "2", "π", "r"], "#C8501A",
                   ("trace", [(arc[::-1], "#F07A1E")])),
                  ("Area", ["A", "=", FR("θ", "360"), "×", "π", PW("r")], "#0E7C86",
                   ("area", [(w, ["#FFC845", "#35C3A8", "#FF7A8A"][i % 3]) for i, w in enumerate(wedges)]))],
        where=[("L", "Arc length"), ("A", "Area"), ("r", "Radius"), ("θ", "Angle in degrees")]))
    return out


def solid_shapes():
    out = []
    cx, cy = F[0], F[1]
    hues = ["#F5A623", "#E8476A", "#22B8A6", "#8B5CF6", "#38A3F5", "#84C441"]

    def D(solid, yaw, p):
        return solid.pt(p, yaw)

    # 9 cube
    e = 1.2
    s = box_solid(e, e, e, (cx - 0.15, cy + 0.02))

    def cube_dims(yw, s=s, e=e):
        P = lambda *p: s.pt(p, yw)
        return [dim("a", P(-e, -e, e), P(e, -e, e), (-0.2, -1), 0.3),
                dim("a", P(e, -e, e), P(e, -e, -e), (0.75, -0.65), 0.28),
                side_dim("a", P(e, -e, -e)[1], P(e, e, -e)[1], P(e, -e, -e)[0], P(e, -e, -e), P(e, e, -e))]
    out.append(dict(
        name="CUBE", sub="Six identical square faces", color=LAPIS, solid=s, yaw=-30 * DEGREES, dims=cube_dims,
        window=(5.1, 4.7),
        formulas=[("Surface area", ["S", "=", "6", PW("a")], "#1D4ED8",
                   ("paint", [(2, hues[0]), (5, hues[1]), (1, hues[2]), (4, hues[3]), (3, hues[4]), (0, hues[5])])),
                  ("Volume", ["V", "=", PW("a", "3")], "#C98200", ("liquid", "#FFB000"))],
        where=[("S", "Surface area"), ("V", "Volume"), ("a", "Edge length")]))
    # 10 cuboid
    x, y, z = 1.74, 1.02, 1.04
    s = box_solid(x, y, z, (cx - 0.15, cy + 0.02))

    def cuboid_dims(yw, s=s, x=x, y=y, z=z):
        P = lambda *p: s.pt(p, yw)
        return [dim("l", P(-x, -y, z), P(x, -y, z), (-0.2, -1), 0.3),
                dim("b", P(x, -y, z), P(x, -y, -z), (0.75, -0.65), 0.28),
                side_dim("h", P(x, -y, -z)[1], P(x, y, -z)[1], P(x, -y, -z)[0], P(x, -y, -z), P(x, y, -z))]
    out.append(dict(
        name="CUBOID", sub="Three pairs of opposite faces", color="#0A8E78", solid=s, yaw=-28 * DEGREES,
        dims=cuboid_dims, window=(5.7, 4.4),
        formulas=[("Surface area", ["S", "=", "2", "(", "l", "b", "+", "b", "h", "+", "h", "l", ")"], "#1D4ED8",
                   ("paint", [((1, 0), "#F5A623"), ((5, 4), "#E8476A"), ((2, 3), "#8B5CF6")])),
                  ("Volume", ["V", "=", "l", "b", "h"], "#0877C4", ("liquid", "#14A0F0"))],
        where=[("S", "Surface area"), ("V", "Volume"), ("l", "Length"), ("b", "Breadth"), ("h", "Height")]))
    # 11 cylinder
    r, h = 1.48, 1.5
    s = Solid("cylinder", r, h, center=(cx - 0.2, cy))

    def cyl_dims(yw, s=s, r=r, h=h):
        top, low = s.pt((0, h, 0)), s.pt((0, -h, 0))
        return [inner("r", top, top + RIGHT * r, UP, 0.27),
                side_dim("h", low[1], top[1], top[0] + r, low + RIGHT * r, top + RIGHT * r)]
    out.append(dict(
        name="CYLINDER", sub="Add both circular ends for total area", color=COPPER, solid=s, yaw=0, dims=cyl_dims,
        window=(3.4, 4.4), spin=True,
        formulas=[("Curved surface area", [SB("S", "c"), "=", "2", "π", "r", "h"], "#1D4ED8",
                   ("paint", [(0, "#2F7BF0")])),
                  ("Total surface area", [SB("S", "t"), "=", "2", "π", "r", "(", "r", "+", "h", ")"], "#A32E8E",
                   ("paint", [(0, "#C4459F"), (1, "#FFB52E"), (2, "#FFB52E")])),
                  ("Volume", ["V", "=", "π", PW("r"), "h"], "#06798C", ("liquid", "#10C4D8"))],
        where=[("S", "Surface area"), ("V", "Volume"), ("r", "Radius of base"), ("h", "Height")]))
    # 12 cone
    r, h = 1.7, 1.62
    s = Solid("cone", r, h, center=(cx, cy + 0.08))

    def cone_dims(yw, s=s, r=r, h=h):
        base, apex = s.pt((0, -h, 0)), s.pt((0, h, 0))
        return [inner("r", base, base + RIGHT * r, DOWN, 0.27),
                inner("h", base, apex, RIGHT, 0.27, True, along=0.42),
                inner("l", apex, base + LEFT * r, (-1, 0.5), 0.33),
                side_dim("h", base[1], apex[1], base[0] + r, base + RIGHT * r, apex)]
    out.append(dict(
        name="CONE", sub="l is slant height  •  h is vertical height", color=RUBY, solid=s, yaw=0, dims=cone_dims,
        window=(3.8, 4.7), spin=True,
        formulas=[("Curved surface area", [SB("S", "c"), "=", "π", "r", "l"], "#1D4ED8",
                   ("paint", [(0, "#2F7BF0")])),
                  ("Total surface area", [SB("S", "t"), "=", "π", "r", "(", "l", "+", "r", ")"], "#6D35C9",
                   ("paint", [(0, "#8B5CF6"), (2, "#FFB52E")])),
                  ("Volume", ["V", "=", FR("1", "3"), "π", PW("r"), "h"], "#B77900", ("liquid", "#FFBE0B"))],
        where=[("S", "Surface area"), ("V", "Volume"), ("r", "Radius"), ("h", "Height"), ("l", "Slant height")]))
    # 13 sphere
    r = 1.95
    s = Solid("sphere", r, center=(cx, cy + 0.02))

    def sph_dims(yw, s=s, r=r):
        c = s.pt((0, 0, 0))
        return [inner("r", c, s.pt((r * np.cos(0.5), 0, r * np.sin(0.5))), (0.35, 1), 0.34)]
    out.append(dict(
        name="SPHERE", sub="Every surface point is r from the centre", color=OCEAN, solid=s, yaw=0, dims=sph_dims,
        window=(4.2, 4.2), spin=True,
        formulas=[("Surface area", ["S", "=", "4", "π", PW("r")], "#0F766E", ("paint", [(0, "#14B89A")])),
                  ("Volume", ["V", "=", FR("4", "3"), "π", PW("r", "3")], "#B8245F", ("liquid", "#F0447E"))],
        where=[("S", "Surface area"), ("V", "Volume"), ("r", "Radius")]))
    # 14 hemisphere (bowl, flat face up)
    r = 2.15
    s = Solid("bowl", r, 0.9, center=(cx, cy + 0.02))

    def bowl_dims(yw, s=s, r=r):
        c = s.pt((0, 0.9, 0))
        return [inner("r", c, c + RIGHT * r, UP, 0.29)]
    out.append(dict(
        name="HEMISPHERE", sub="Total area includes the circular base", color=JADE, solid=s, yaw=0,
        dims=bowl_dims, window=(4.6, 4.3), spin=True,
        formulas=[("Curved surface area", [SB("S", "c"), "=", "2", "π", PW("r")], "#1D4ED8",
                   ("paint", [(0, "#2F7BF0")])),
                  ("Total surface area", [SB("S", "t"), "=", "3", "π", PW("r")], "#6D35C9",
                   ("paint", [(0, "#8B5CF6"), (1, "#FFB52E")])),
                  ("Volume", ["V", "=", FR("2", "3"), "π", PW("r", "3")], "#C2590A", ("liquid", "#FF8A1F"))],
        where=[("S", "Surface area"), ("V", "Volume"), ("r", "Radius")]))
    # 15 right prism
    r, h = 1.62, 1.3
    s = prism_solid(r, h, (cx - 0.1, cy + 0.2))

    def prism_dims(yw, s=s, h=h):
        v = s.verts
        P = lambda i: s.pt(v[i], yw)
        pts = [P(i) for i in range(12)]
        front = max(range(6), key=lambda i: (matrix(yw) @ ((v[i] + v[(i + 1) % 6]) / 2))[2])
        i, j = front, (front + 1) % 6
        a_, b_ = sorted([pts[i], pts[j]], key=lambda p: p[0])
        far = max(range(6), key=lambda k: pts[k][0])
        top_left = min(range(6, 12), key=lambda k: pts[k][0])
        mid = s.pt((0, h, 0), yw)
        return [dim("a", a_, b_, DOWN, 0.3),
                side_dim("h", pts[far][1], pts[far + 6][1], pts[far][0], pts[far], pts[far + 6]),
                dict(name="P", p=mid, q=mid, ext=[], inner=True, dashed=False,
                     label=pts[top_left] + at(-0.35, 0.3), arc=[pts[k] for k in (6, 7, 8, 9, 10, 11, 6)]),
                dict(name="B", p=mid, q=mid, ext=[], inner=True, dashed=False, label=mid)]
    out.append(dict(
        name="RIGHT PRISM", sub="P = perimeter of base     B = area of base", color=GOLD, solid=s,
        yaw=10 * DEGREES, dims=prism_dims, window=(4.1, 4.6),
        formulas=[("Lateral surface area", [SB("S", "l"), "=", "P", "h"], "#1D4ED8",
                   ("paint", [(2 + i, c) for i, c in enumerate(
                       ["#2F7BF0", "#22B8A6", "#84C441", "#E8476A", "#8B5CF6", "#38A3F5"])])),
                  ("Volume", ["V", "=", "B", "h"], "#6D35C9", ("liquid", "#8E4EE6"))],
        where=[("S", "Surface area"), ("V", "Volume"), ("P", "Base perimeter"), ("B", "Base area"),
               ("h", "Height")]))
    # 16 square pyramid
    x, y = 1.48, 1.56
    s = pyramid_solid(x, y, (cx - 0.2, cy + 0.2))

    def pyr_dims(yw, s=s, x=x, y=y):
        P = lambda *p: s.pt(p, yw)
        base, apex, mid = P(0, -y, 0), P(0, y, 0), P(0, -y, x)
        corners = [P(-x, -y, x), P(x, -y, x), P(x, -y, -x), P(-x, -y, -x)]
        edge_x = max(c[0] for c in corners)
        return [dim("a", corners[0], corners[1], (-0.2, -1), 0.28),
                inner("h", base, apex, RIGHT, 0.27, True, along=0.5),
                inner("l", apex, mid, LEFT, 0.3, along=0.55),
                side_dim("h", base[1], apex[1], edge_x, base, apex),
                dict(name="P", p=base, q=base, ext=[], inner=True, dashed=False,
                     label=corners[0] + at(-0.4, 0.22), arc=corners + corners[:1]),
                dict(name="B", p=base, q=base, ext=[], inner=True, dashed=False,
                     label=P(x * 0.45, -y, x * 0.45))]
    out.append(dict(
        name="PYRAMID", sub="P = perimeter of base     B = area of base", color=SAND, solid=s,
        yaw=-24 * DEGREES, dims=pyr_dims, window=(5.0, 4.8),
        formulas=[("Lateral surface area", [SB("S", "l"), "=", FR("1", "2"), "P", "l"], "#1D4ED8",
                   ("paint", [(1, "#2F7BF0"), (2, "#E8476A"), (3, "#8B5CF6"), (4, "#22B8A6")])),
                  ("Volume", ["V", "=", FR("1", "3"), "B", "h"], "#06798C", ("liquid", "#12B5A8"))],
        where=[("S", "Surface area"), ("V", "Volume"), ("P", "Base perimeter"), ("B", "Base area"),
               ("h", "Height"), ("l", "Slant height")]))
    return out


FACTS = [
    ["The diameter d = 2r is the longest chord.",
     "π = circumference ÷ diameter ≈ 3.1416",
     "A tangent meets the radius at 90°."],
    ["The three inside angles add up to 180°.",
     "Any two sides together are longer than the third.",
     "Right triangle:\na² + b² = c²"],
    ["All four inside angles are 90°.",
     "The diagonals are equal and bisect each other.",
     "Length of a diagonal: √(l² + w²)"],
    ["All sides are equal and all angles are 90°.",
     "The diagonals are equal and cross at 90°.",
     "Length of a diagonal: a√2"],
    ["Opposite sides are equal and parallel.",
     "Opposite angles are equal; neighbours add to 180°.",
     "The two diagonals bisect each other."],
    ["All four sides are equal in length.",
     "The diagonals bisect each other at 90°.",
     "Opposite angles are equal."],
    ["The sides a and b are parallel.",
     "Called a trapezoid in American English.",
     "The midline length is (a + b) ÷ 2."],
    ["It is bounded by two radii and one arc.",
     "θ = 90° gives a quarter of a circle.",
     "Its area also equals ½ × radius × arc length."],
    ["It has 6 faces, 12 edges and 8 vertices.",
     "Length of a face diagonal: a√2",
     "Length of a space diagonal: a√3"],
    ["It has 6 faces, 12 edges and 8 vertices.",
     "Opposite faces are identical rectangles.",
     "Space diagonal:\n√(l² + b² + h²)"],
    ["Its two circular bases are equal and parallel.",
     "The curved surface unrolls into a rectangle.",
     "A volume of 1000 cm³ holds 1 litre."],
    ["Slant height: l² = r² + h²",
     "It holds one third of a matching cylinder.",
     "It has one circular base and one apex."],
    ["Every surface point is r from the centre.",
     "It encloses the most volume for its surface area.",
     "Its surface equals four great circles."],
    ["It is exactly half of a sphere.",
     "It has one curved face and one flat circle.",
     "Its volume is twice a cone with the same r and h = r."],
    ["Its two bases are identical and parallel.",
     "The side faces of a right prism are rectangles.",
     "Euler's rule:\nV − E + F = 2"],
    ["Its triangular faces meet at one apex.",
     "It holds one third of a matching prism.",
     "Square pyramid:\nl² = h² + r²"],
]


# ===========================================================================
# One page for each shape.
# ===========================================================================
INTRO, SHAPE, OUTRO = 23.0, 13.25, 5.0
SHAPES = None


def shapes():
    global SHAPES
    if SHAPES is None:
        SHAPES = plane_shapes() + solid_shapes()
    return SHAPES


def soft_glow(center, color, pulse=1.0):
    return VGroup(*(Circle(radius=r * pulse).set_fill(color, 0.011).set_stroke(width=0).move_to(center)
                    for r in np.linspace(0.8, 2.9, 11)))


def plate(points, color, width=4.0, op=1.0):
    """A flat figure with a lit gradient."""
    m = Polygon(*points)
    m.set_fill(mix(color, "#FFFFFF", 0.62), opacity=op)
    m.set_sheen(0.35, DOWN + RIGHT)
    m.set_stroke(mix(color, "#0B1033", 0.25), width)
    m.set_sheen_direction(DOWN + RIGHT)
    return m


def flat_figure(spec, t):
    color, pts = spec["color"], spec["outline"]
    out = []
    grown = 0.82 + 0.18 * pop(t, 0.1, 1.3)
    turn = -0.22 * (1 - settle(t, 0.1, 1.5))
    fill = ease(t, 0.9, 1.9)
    if fill > 0:
        lift = Polygon(*pts).set_fill("#1B2460", 0.13 * fill).set_stroke(width=0).shift(at(0.1, -0.13))
        out.append(lift)
        body = plate(pts, color, 4, fill)
        body.set_stroke(opacity=fill)
        body.set_sheen_direction(rotate_vector(DOWN + RIGHT, 0.45 * np.sin(0.9 * t)))
        out.append(body)
    trace = ease(t, 0.15, 1.45)
    if fill < 1 and trace > 0:
        pen = path_of(list(pts), mix(color, "#0B1033", 0.2), 5)
        samples = [pen.point_from_proportion(i / 160) for i in range(int(160 * trace) + 1)]
        if len(samples) > 1:
            out.append(path_of(samples, mix(color, "#0B1033", 0.2), 5))
            out.append(Dot(samples[-1], radius=0.22, color=color, fill_opacity=0.25 * (1 - fill)))
            out.append(Dot(samples[-1], radius=0.09, color=color, fill_opacity=1 - fill))
    if abs(grown - 1) > 1e-3 or abs(turn) > 1e-3:
        for m in out:
            m.scale(grown, about_point=FIG).rotate(turn, about_point=FIG)
    return out


def flat_action(action, a, keep):
    """Shows on the figure what a formula measures. a runs from 0 to 1."""
    out = []
    if a <= 0 or keep <= 0:
        return out
    kind = action[0]
    if kind == "trace":
        segments = action[1]
        x = a * len(segments)
        for i, (pts, color) in enumerate(segments):
            k = clamp(x - i)
            if k <= 0:
                continue
            line = path_of(list(pts), color, 1)
            n = max(2, int(120 * k))
            samples = [line.point_from_proportion(min(1.0, k * j / n)) for j in range(n + 1)]
            out.append(path_of(samples, color, 24, 0.22 * keep))
            out.append(path_of(samples, color, 10, keep))
            if k < 1:
                out.append(Dot(samples[-1], radius=0.24, color=color, fill_opacity=0.3 * keep))
                out.append(Dot(samples[-1], radius=0.1, color="#FFFFFF", fill_opacity=keep)
                           .set_stroke(color, 4, keep))
    elif kind == "area":
        pieces = action[1]
        step = 0.62 / max(len(pieces) - 1, 1)
        for i, (pts, color) in enumerate(pieces):
            q = ease(a, i * step, i * step + 0.38)
            if q <= 0:
                continue
            piece = Polygon(*pts).set_stroke("#FFFFFF", 2.5, q * keep)
            piece.set_fill(mix(color, "#FFFFFF", 0.25), opacity=0.93 * q * keep)
            piece.set_sheen_direction(DOWN + RIGHT)
            size = 0.55 + 0.45 * pop(a, i * step, i * step + 0.38)
            out.append(piece.scale(size, about_point=np.mean(pts, axis=0)))
    else:  # "shear": cut a triangle off and slide it across
        (rect, c1), (tri, c2), move = action[1], action[2], action[3]
        q1, q2 = ease(a, 0.0, 0.25), ease(a, 0.35, 0.85)
        out.append(Polygon(*rect).set_fill(c1, 0.9 * q1 * keep).set_stroke("#FFFFFF", 2.5, q1 * keep))
        if q2 > 0:
            ghost = path_of(list(tri) + [tri[0]], mix(c2, "#0B1033", 0.3), 2.5, keep * q2)
            out.append(DashedVMobject(ghost, num_dashes=28))
        piece = Polygon(*tri).set_fill(c2, 0.95 * q1 * keep).set_stroke("#FFFFFF", 3, q1 * keep)
        out.append(piece.shift(move * q2 + UP * 0.35 * np.sin(PI * q2)))
    return out


def along_edge(edge, point):
    """Where on a card's outline (0 to 1) the running light is closest to a point."""
    count = edge.get_num_curves()
    spots = [((i + u) / count, edge.get_nth_curve_function(i)(u)) for i in range(count) for u in (0, 0.25, 0.5, 0.75)]
    return min(spots, key=lambda spot: np.linalg.norm(spot[1] - point))[0]


class ShapePage:
    def __init__(self, n):
        self.n = n
        self.spec = spec = shapes()[n]
        self.solid = spec.get("solid")
        color = spec["color"]
        self.color = color
        rows = spec["formulas"]
        self.three = len(rows) == 3
        self.cache = (None, None)

        badge = VGroup(Circle(0.34).set_fill(mix(color, "#FFFFFF", 0.3), 1)
                       .set_stroke("#FFFFFF", 2.5).set_sheen_direction(DOWN + RIGHT),
                       words(str(n + 1), 27, "#FFFFFF", True))
        title = words(spec["name"], 44, INK, True, 9.0)
        title.set_color_by_gradient(mix(color, "#0B1033", 0.15), mix(color, "#6A2FD0", 0.45))
        head = VGroup(badge, title).arrange(RIGHT, buff=0.28).move_to(at(0, 3.72))
        self.badge, self.title = head[0], head[1]
        self.under = head.width + 0.6
        self.sub = text(spec["sub"], (0, 3.04), 21, MUTED)
        kind = "2D  SHAPE" if n < 8 else "3D  SOLID"
        self.chip = VGroup(rbox(-6.55, 3.74, 1.85, 0.46, color, op=0.12),
                           text(kind, (-6.55, 3.74), 19, mix(color, "#0B1033", 0.15).to_hex(), True))
        self.count = text(f"{n + 1} / 16", (6.75, 3.74), 20, MUTED, True)
        self.dots = VGroup(*(Dot(at((k - 7.5) * 0.3, -4.27), radius=0.092 if k == n else 0.055,
                                 color=color if k <= n else "#D3D9EE") for k in range(16)))

        # formulas
        self.starts = [3.6, 5.4, 7.2] if self.three else [3.7, 6.2]
        ys = [1.95, 0.55, -0.85] if self.three else [1.48, -0.5]
        height = 1.1 if self.three else 1.6
        size = 50 if self.three else 62
        self.forms = []
        for (name, tokens, accent, action), y in zip(rows, ys):
            group, pieces = build_formula(tokens, size)
            if group.width > 6.2:
                group.scale(6.2 / group.width)
            scale = min(1.0, 6.2 / max(group.width, 0.1))
            group.move_to(at(3.75, y - 0.07))
            card = panel(3.75, y, 7.0, height, accent, mix("#FFFFFF", accent, 0.035))
            label = words(name.upper(), 20, "#FFFFFF", True)
            tab = rbox(0, 0, label.width + 0.5, 0.42, accent)
            tab.set_fill(mix(accent, "#FFFFFF", 0.2), 1).set_sheen_direction(DOWN + RIGHT)
            head_ = VGroup(tab, label.move_to(tab)).move_to(at(0.55, y + height / 2), LEFT)
            self.forms.append((card, head_, pieces, action, accent, y, height, size, scale))

        # key to the letters
        items, self.where_at = [], []
        for name, meaning in spec["where"]:
            m = VGroup(var(name, 31), words("= " + meaning, 22, INK)).arrange(RIGHT, buff=0.12)
            items.append(m)
        row = VGroup(*items).arrange(RIGHT, buff=0.55)
        if row.width > 14.4:
            row.scale_to_fit_width(14.4)
        row.move_to(at(0, -2.2))
        self.row_back = rbox(0, -2.2, row.width + 0.7, 0.54, mix("#FFFFFF", color, 0.07),
                             mix("#FFFFFF", color, 0.35), 2)
        self.where = items

        # key facts
        self.facts = []
        for i, (fact, x) in enumerate(zip(FACTS[n], (-5.05, 0.0, 5.05))):
            y = -3.28
            card = panel(x, y, 4.85, 1.36, mix(color, "#FFFFFF", 0.35), mix("#FFFFFF", color, 0.06))
            bar = rbox(x - 2.27, y, 0.11, 1.0, color)
            num = VGroup(Circle(0.25).set_fill(color, 1).set_stroke(width=0).move_to(at(x - 1.85, y)),
                         text(str(i + 1), (x - 1.85, y), 20, "#FFFFFF", True))
            body = words(fact if "\n" in fact else textwrap.fill(fact, 27), 24, INK)
            fit(body, 3.7, 1.14)
            body.move_to(at(x - 1.45, y), LEFT)
            self.facts.append(VGroup(card, bar, num, body))
        self.fact_times = [8.3, 8.8, 9.3] if self.three else [7.5, 8.1, 8.7]

    # ---- the figure -------------------------------------------------------
    def yaw(self, t):
        end = self.spec["yaw"]
        if self.spec.get("spin"):
            return 0.55 * t
        entry = TAU * (1 - ease(t, 0.5, 2.6))
        return end - entry + 0.085 * np.sin(1.3 * (t - 2.6)) * ease(t, 2.6, 3.8)

    def action_state(self, t):
        """(formula index, progress, strength) for every formula now on show."""
        out = []
        span = 1.35 if self.three else 1.7
        for j, s in enumerate(self.starts):
            a = prog(t, s + 0.55, s + 0.55 + span)
            keep = 1.0
            if j + 1 < len(self.starts):
                keep = 1 - ease(t, self.starts[j + 1] + 0.2, self.starts[j + 1] + 0.7)
            if a > 0 and keep > 0:
                out.append((j, a, keep))
        return out

    def solid_image(self, t, yaw):
        spec, solid = self.spec, self.solid
        paint, liquid = [], None
        for j, a, keep in self.action_state(t):
            action = self.forms[j][3]
            if action[0] == "liquid":
                level = ease(a, 0.0, 1.0)
                liquid = (round(level * 0.93, 4), action[1])
            else:
                groups = action[1]
                n = len(groups)
                for i, (sid, hue) in enumerate(groups):
                    k = a if n == 1 else clamp((a * (n + 0.6) - i) / 1.6)
                    for one in (sid if isinstance(sid, tuple) else (sid,)):
                        paint.append((one, hue, round(k, 3), round(keep, 3)))
        alpha = round(ease(t, 0.7, 1.6), 3)
        cast_yaw = 0.0 if spec.get("spin") else round(yaw, 4)
        key = (cast_yaw, alpha, tuple(paint), liquid)
        cached = self.cache[1]
        if key != self.cache[0] or cached is None:
            cached = render_solid(solid, cast_yaw, self.color, alpha, paint, liquid, spec["window"])
            self.cache = (key, cached)
        return cached.copy()

    def figure(self, t):
        if self.solid is None:
            out = flat_figure(self.spec, t)
            for j, a, keep in self.action_state(t):
                out += flat_action(self.forms[j][3], a, keep)
            return out
        solid, yaw = self.solid, self.yaw(t)
        out = []
        grow = ease(t, 0.3, 1.4)
        if self.spec.get("spin"):
            if solid.kind == "sphere":
                low = -solid.r
            elif solid.kind == "bowl":
                low = solid.h * np.cos(TILT) - solid.r
            else:
                low = -(solid.h * np.cos(TILT) + solid.r * np.sin(TILT))
        else:
            low = min(solid.pt(v, yaw)[1] for v in solid.verts) - solid.center[1]
        half = self.spec["window"][0] / 2
        for w, op in ((1.7, 0.04), (1.35, 0.05), (1.0, 0.07)):
            out.append(Ellipse(width=half * w * grow + 0.01, height=half * w * 0.14 * grow + 0.01)
                       .set_fill("#1B2460", op * grow).set_stroke(width=0)
                       .move_to(solid.center + at(0, low - 0.02)))
        image = self.solid_image(t, yaw) if t > 0.7 else None
        if image is not None:
            out.append(image)
        out += outlines(solid, yaw, self.color, ease(t, 0.1, 1.2))
        return out

    # ---- one frame ----------------------------------------------------------
    def render(self, t):
        spec, color = self.spec, self.color
        out = []
        out.append(faded(soft_glow(FIG, color, 1 + 0.03 * np.sin(1.4 * t)), ease(t, 0.0, 1.0)))

        k = settle(t, 0.05, 0.75)
        out += [enter(self.badge, pop(t, 0.05, 0.7), (0, 0.5), 0.6), enter(self.title, k, (0, 0.45)),
                enter(self.sub, settle(t, 0.25, 0.95), (0, -0.2)), enter(self.chip, k, (-0.6, 0)),
                enter(self.count, k, (0.6, 0)), enter(self.dots, settle(t, 0.3, 1.0), (0, -0.3))]
        r = ease(t, 0.15, 1.0)
        if r > 0:
            out.append(Line(at(-self.under / 2 * r, 3.33), at(self.under / 2 * r, 3.33), stroke_width=5)
                       .set_color_by_gradient(color, mix(color, "#6A2FD0", 0.5)))

        bob = 0.03 * np.sin(1.6 * t) * ease(t, 3.0, 4.0)
        fig = self.figure(t)

        # measurements
        yaw = self.yaw(t) if self.solid is not None else 0.0
        dims = spec["dims"](yaw) if callable(spec["dims"]) else spec["dims"]
        source = {}
        for d in dims:
            if d["label"] is not None and d["name"] not in source:
                source[d["name"]] = d["label"]
        # when does each letter leave for a formula
        flights = {}
        for j, s in enumerate(self.starts):
            i = 0
            for _, name in self.forms[j][2]:
                if name in source:
                    flights.setdefault(name, []).append(s + 0.3 + 0.13 * i)
                    i += 1
        gap = 0.9 / max(len(dims), 1)
        for i, d in enumerate(dims):
            start = 2.35 + gap * i
            q = prog(t, start, start + 0.85)
            if q <= 0:
                continue
            beat = 0.0
            for when in flights.get(d["name"], []):
                if when < t < when + 0.6:
                    beat = prog(t, when, when + 0.6)
            if "arc" in d:
                col = COL[d["name"]]
                n = max(2, int(len(d["arc"]) * ease(q, 0.0, 0.7)))
                fig.append(path_of(d["arc"][:n], col, 6))
                m = dict(d, inner=False, p=d["label"], q=d["label"], ext=[])
                fig += draw_dim(m, q, beat)
            elif d["inner"] and np.linalg.norm(d["q"] - d["p"]) < 0.05:
                fig += draw_dim(dict(d, inner=False), q, beat)
            else:
                fig += draw_dim(d, q, beat)
        out.append(Group(*fig).shift(UP * bob))

        # key to the letters
        shown = []
        for i, item in enumerate(self.where):
            start = 3.0 + 0.3 * i
            q = settle(t, start, start + 0.55)
            if q > 0:
                shown.append(enter(item, q, (0, -0.25), 0.2))
        if shown:
            out.append(enter(self.row_back, settle(t, 2.9, 3.5), (0, -0.2)))
            out += shown

        # formulas
        flying = []
        for j, (card, head_, pieces, action, accent, y, height, size, scale) in enumerate(self.forms):
            s = self.starts[j]
            if t < s:
                continue
            out.append(enter(card, settle(t, s, s + 0.55), (1.1, 0), 0.06))
            i = 0
            for c, (piece, name) in enumerate(pieces):
                if name in source:
                    begin = s + 0.3 + 0.13 * i
                    i += 1
                    q = ease(t, begin, begin + 0.85)
                    if t <= begin:
                        continue
                    if q >= 0.999:
                        out.append(piece)
                        landed = prog(t, begin + 0.85, begin + 1.25)
                        if 0 < landed < 1:
                            flying.append(Circle(radius=0.18 + 0.4 * landed).set_stroke(COL[name], 4, 1 - landed)
                                          .move_to(piece))
                        continue
                    home = piece.get_center()
                    start_at = source[name] + UP * bob
                    pos = start_at * (1 - q) + home * q + UP * 1.0 * np.sin(PI * q)
                    size_now = (34 / size) / scale * (1 - q) + q
                    size_now *= 1 + 0.5 * np.sin(PI * q)
                    ghost = piece.copy().scale(size_now).move_to(pos)
                    trail = start_at * (1 - q * 0.85) + home * q * 0.85 + UP * 1.0 * np.sin(PI * q * 0.85)
                    flying.append(Dot(trail, radius=0.14, color=COL[name], fill_opacity=0.25))
                    flying.append(ghost.set_stroke("#FFFFFF", 6, background=True))
                else:
                    begin = s + 0.25 + 0.06 * c
                    q = prog(t, begin, begin + 0.4)
                    if q <= 0:
                        continue
                    if q >= 1:
                        out.append(piece)
                    else:
                        out.append(faded(piece, q).copy().scale(1 + 0.7 * (1 - settle(t, begin, begin + 0.4))))
            # a light runs once round the card
            run = prog(t, s + 1.0, s + 2.2)
            edge = card[-1]
            if 0 < run < 1:
                seg_ = edge.copy().set_fill(opacity=0).set_stroke(accent, 8, 0.9)
                seg_.pointwise_become_partial(edge, max(0.0, run * 1.25 - 0.25), min(1.0, run * 1.25))
                out.append(seg_)
            # the name sits above the light, and jumps as the light reaches it
            tab = enter(head_, pop(t, s + 0.15, s + 0.65), (0.3, 0), 0.4)
            reach = s + 1.0 + 1.2 * along_edge(edge, head_.get_center()) / 1.25
            beat = prog(t, reach - 0.15, reach + 0.55)
            if 0 < beat < 1:
                swell = np.sin(PI * beat)
                centre = head_.get_center()
                ring = rbox(centre[0], centre[1], head_.width + 0.5 * beat, head_.height + 0.4 * beat, accent, op=0)
                out.append(ring.set_stroke(accent, 3 + 5 * (1 - beat), 0.8 * (1 - beat)))
                glow = rbox(centre[0], centre[1], head_.width + 0.14, head_.height + 0.14, accent, op=0.3 * swell)
                out.append(glow.scale(1 + 0.16 * swell))
                tab = tab.copy().scale(1 + 0.16 * swell, about_point=centre)
                tab[1].set_fill(mix("#FFFFFF", "#FFE27A", swell))
            out.append(tab)

        for card, start in zip(self.facts, self.fact_times):
            q = settle(t, start, start + 0.7)
            if q > 0:
                out.append(enter(card, q, (0, -0.6), 0.08))
        return out + flying


# ===========================================================================
# Intro, outro, timeline and command line.
# ===========================================================================
def icon(n, size=1.2):
    """A small still picture of shape n."""
    spec = shapes()[n]
    if "solid" not in spec:
        m = Group(plate(spec["outline"], spec["color"], 3))
    else:
        yaw = spec["yaw"] if not spec.get("spin") else 0.4
        lines = outlines(spec["solid"], yaw, spec["color"])
        for line in lines:
            for part in line.get_family():
                part.set_stroke(width=part.get_stroke_width() * 0.45)
        m = Group(render_solid(spec["solid"], yaw, spec["color"], window=spec["window"], scale=0.5), *lines)
    body = m[0] if "solid" not in spec else Group(*m[1:])
    m.scale(size / max(body.width, body.height))
    return m.shift(-(m[0] if "solid" not in spec else Group(*m[1:])).get_center())


class Intro:
    CUTS = [(0.0, 4.6), (4.6, 9.2), (9.2, 14.0), (14.0, 18.0), (18.0, 23.0)]

    def __init__(self):
        self.rings = [ring_points(n) for n, _, _ in MORPHS]
        self.hello = text("Meet the shapes!", (0, 2.75), 58, INK, True)
        self.hello.set_color_by_gradient(SAPPHIRE, PURPLE, MAGENTA, CORAL)
        self.build = text("Shapes build our world", (0, 3.85), 46, INK, True)
        self.build.set_stroke(WHITE, width=12, background=True)
        self.solid_title = text("...from flat shapes to 3D solids", (0, 2.9), 46, INK, True)
        self.solid_title.set_color_by_gradient(SAPPHIRE, PURPLE, MAGENTA)
        sun, ground, house, towers, trees, pyramid, rocket = town()
        for part in [*sun, *ground, *house, *towers, *trees, *pyramid]:
            col = part.get_fill_color()
            if part.width < 10 and col.to_hex().upper() not in ("#FFFFFF", "#D9F4FF", "#FFF1B8"):
                glossy(part, col)
        self.parts = [*ground, *sun, *house, *towers, *trees, *pyramid]
        self.flying = list(rocket)
        rng = np.random.default_rng(7)
        self.flights = [(np.array([rng.choice([-1, 1]) * rng.uniform(8.5, 11), rng.uniform(-0.5, 4.5), 0]),
                         rng.uniform(-PI, PI), rng.uniform(-1.2, 1.2)) for _ in self.parts + self.flying]
        self.icons = [icon(n, 1.05) for n in range(16)]
        self.title = text("GEOMETRY", (0, 0.75), 112, INK, True, 12.0)
        self.title.set_color_by_gradient(SAPPHIRE, PURPLE, MAGENTA)
        self.lower = text("IN  MOTION", (0, -0.45), 56, CORAL, True)
        self.lower.set_color_by_gradient(CORAL, SUN)
        self.tag = text("Build   →   Rotate   →   Measure   →   Formula", (0, -1.35), 27, MUTED)
        names = ["V", "A", "a", "l", "b", "h", "r", "π"]
        self.chips = [pill(n, ((i - 3.5) * 1.05, -2.25), 36) for i, n in enumerate(names)]

    def morph(self, t):
        out = []
        caption, born, colour = "A point...", 0.25, SAPPHIRE
        if t < 0.95:
            x = prog(t, 0.0, 0.85)
            y = 4.8 * (1 - rate_functions.ease_out_bounce(x))
            out.append(Dot(at(0, y), radius=0.22, color=SAPPHIRE))
        elif t < 1.6:
            k = ease(t, 0.95, 1.5)
            out.append(Line(at(-2.2 * k - 0.001, 0), at(2.2 * k + 0.001, 0), color=PURPLE, stroke_width=12))
            caption, born, colour = "becomes a line...", 0.95, PURPLE
        else:
            i = min(int((t - 1.6) / 0.55), len(MORPHS) - 1)
            start = 1.6 + 0.55 * i
            k = ease(t, start, start + 0.45)
            n, col, caption = MORPHS[i]
            born, colour = start, col
            if i == 0:
                xs = np.linspace(-2.2, 2.2, 60)
                a = np.array([[x, 0, 0] for x in np.concatenate([xs[::-1], xs])])
                old = PURPLE
            else:
                a, old = self.rings[i - 1], MORPHS[i - 1][1]
            pts = a * (1 - k) + self.rings[i] * k
            now = mix(old, col, k)
            shape = Polygon(*pts, stroke_color=now, stroke_width=9)
            shape.set_fill(mix(now, "#FFFFFF", 0.7), 0.75).set_sheen_direction(DOWN + RIGHT)
            shape.rotate(0.12 * np.sin(PI * k), about_point=ORIGIN).scale(1 + 0.05 * np.sin(PI * k),
                                                                         about_point=ORIGIN)
            out.append(shape)
            burst = prog(t, start + 0.1, start + 0.55)
            if 0 < burst < 1:
                for a_ in np.arange(0, TAU, TAU / 16):
                    v = np.array([np.cos(a_), np.sin(a_), 0])
                    out.append(Line((2.25 + 0.8 * burst) * v, (2.6 + 0.9 * burst) * v, color=col,
                                    stroke_width=7 * (1 - burst), stroke_opacity=1 - burst))
        q = settle(t, born, born + 0.35)
        if q > 0:
            out.append(enter(text(caption, (0, -3.5), 39, str(colour), True), q, (0, -0.25)))
        return out

    def meet(self, t):
        return [friends(t), enter(self.hello, settle(t, 1.1, 1.9), (0, 0.4), 0.25)]

    def world(self, t):
        out, moving = [], []
        life = max(0.0, t - 2.0)
        lift = living_lift(life)
        total = len(self.parts) + len(self.flying)
        for i, (piece, (start, spin, bend)) in enumerate(zip(self.parts + self.flying, self.flights)):
            a = 0.9 * i / total
            q = ease(t, a, a + 1.25)
            if q <= 0:
                continue
            m = piece
            if q < 0.999 and piece.width > 10:
                m = faded(piece, q).copy().shift(DOWN * 1.6 * (1 - q))
            elif q < 0.999:
                m = piece.copy()
                pos = start * (1 - q) + piece.get_center() * q + at(bend * np.sin(PI * q), 0)
                m.scale(0.35 + 0.65 * q).rotate(spin * (1 - q)).move_to(pos)
                m = faded(m, min(1, 3 * q))
            if i >= len(self.parts):
                moving.append(m.copy().shift(UP * lift))
            else:
                out.append(m)
        alive = ease(t, 1.5, 2.2)
        if alive > 0:
            out.append(faded(living(life), alive))
        return out + moving + [enter(self.build, settle(t, 0.1, 0.8), (0, 0.35))]

    def space(self, t):
        out = [enter(self.solid_title, settle(t, 0.05, 0.7), (0, 0.35))]
        for i, n in enumerate(range(8, 16)):
            spec = shapes()[n]
            q = settle(t, 0.12 * i, 0.12 * i + 0.9)
            if q <= 0:
                continue
            x = (i - 3.5) * 1.9
            y = -0.45 + 0.28 * np.sin(2.3 * t + 0.8 * i) - 3.5 * (1 - pop(t, 0.12 * i, 0.12 * i + 0.9))
            solid = spec["solid"]
            yaw = 1.3 * t + 0.6 * i
            keep = solid.center
            solid.center = ORIGIN.copy()
            image = render_solid(solid, 0.0 if spec.get("spin") else yaw, spec["color"],
                                 window=spec["window"], scale=0.45)
            lines = outlines(solid, yaw, spec["color"])
            solid.center = keep
            for line in lines:
                for part in line.get_family():
                    part.set_stroke(width=part.get_stroke_width() * 0.5)
            body = Group(image, *lines).scale(0.45 * q + 0.01, about_point=ORIGIN).shift(at(x, y))
            out.append(Ellipse(width=1.3 - 0.5 * (y + 0.45), height=0.18).set_fill("#1B2460", 0.12 * q)
                       .set_stroke(width=0).move_to(at(x, -1.75)))
            out.append(body)
        return out

    def finale(self, t):
        out = []
        home = ease(t, 1.3, 2.5)
        turn = 1.15 * t
        radius = 0.25 + 0.75 * settle(t, 0.0, 1.3)
        for i, picture in enumerate(self.icons):
            q = settle(t, 0.04 * i, 0.04 * i + 0.6)
            if q <= 0:
                continue
            a = i * TAU / 16 + turn
            orbit = at(6.6 * radius * np.cos(a), 3.4 * radius * np.sin(a))
            goal = at((i % 8 - 3.5) * 1.85, (3.05 if i < 8 else -3.45) + 0.12 * np.sin(2.4 * t + 0.7 * i))
            pos = orbit * (1 - home) + goal * home
            beat = prog(t, 3.2 + 0.045 * i, 3.8 + 0.045 * i)
            size = (0.3 + 0.7 * q) * (1 + 0.25 * np.sin(PI * beat))
            out.append(faded(picture, q).copy().scale(size, about_point=ORIGIN).shift(pos))
        for j, letter in enumerate(self.title):
            q = settle(t, 2.1 + 0.07 * j, 2.7 + 0.07 * j)
            if q > 0:
                out.append(faded(letter, q).copy().shift(UP * 0.7 * (1 - q)).scale(1 + 0.5 * (1 - q)))
        out.append(enter(self.lower, settle(t, 2.8, 3.4), (0, -0.35)))
        out.append(enter(self.tag, settle(t, 3.1, 3.7), (0, -0.25)))
        for i, chip in enumerate(self.chips):
            q = prog(t, 3.3 + 0.07 * i, 3.8 + 0.07 * i)
            if q > 0:
                out.append(enter(chip, min(1.0, pop(t, 3.3 + 0.07 * i, 3.8 + 0.07 * i)), (0, -0.4), 0.4))
        return out

    def render(self, t):
        parts = [self.morph, self.meet, self.world, self.space, self.finale]
        out = []
        for scene, (a, b) in zip(parts, self.CUTS):
            if a <= t < b or (b == INTRO and t >= b):
                made = scene(t - a)
                gone = ease(t, b - 0.4, b) if b < INTRO else 0.0
                if gone > 0:
                    made = [faded(Group(*made), 1 - gone).copy().scale(1 + 0.06 * gone, about_point=ORIGIN)]
                if a > 0 and t - a < 0.35:
                    made = [faded(Group(*made), ease(t - a, 0.0, 0.35))]
                out += made
        return out


class Outro:
    """The eight volume formulas together, then goodbye."""

    def __init__(self):
        self.head = text("Eight Volume Formulas", (0, 3.55), 46, INK, True)
        self.head.set_color_by_gradient(SAPPHIRE, PURPLE, MAGENTA)
        self.cards = []
        for i, n in enumerate(range(8, 16)):
            spec = shapes()[n]
            name, tokens, accent, _ = spec["formulas"][-1]
            x, y = (-3.7 if i < 4 else 3.7), 2.3 - 1.32 * (i % 4)
            card = panel(x, y, 6.9, 1.12, accent)
            picture = icon(n, 0.82).shift(at(x - 2.75, y))
            title = text(spec["name"].title(), (x - 2.05, y), 23, INK, True, 2.3, LEFT)
            formula, _ = build_formula(tokens, 38)
            fit(formula, 2.7, 0.9)
            formula.move_to(at(x + 1.85, y))
            self.cards.append(Group(card, picture, title, formula))
        self.thanks = text("Thank you for watching!", (0, -3.15), 46, INK, True)
        self.thanks.set_color_by_gradient(SAPPHIRE, PURPLE, MAGENTA, CORAL)
        self.line = text("Shapes are everywhere. Look around and find one today.", (0, -3.9), 24, MUTED)

    def render(self, t):
        out = [enter(self.head, settle(t, 0.05, 0.7), (0, 0.4))]
        for i, card in enumerate(self.cards):
            q = settle(t, 0.25 + 0.14 * i, 0.95 + 0.14 * i)
            if q > 0:
                out.append(enter(card, q, (-0.9 if i < 4 else 0.9, 0), 0.1))
        out.append(written(self.thanks, prog(t, 1.7, 2.9)))
        out.append(enter(self.line, settle(t, 2.6, 3.3), (0, -0.25)))
        return out


def schedule(wanted=None):
    parts = [("intro", INTRO)] + [(n + 1, SHAPE) for n in range(16)] + [("outro", OUTRO)]
    clock, out = 0.0, []
    for key, length in parts:
        if wanted is None or key in wanted:
            out.append((key, clock, clock + length))
        clock += length
    return out


def make_page(key):
    if key == "intro":
        return Intro()
    if key == "outro":
        return Outro()
    return ShapePage(key - 1)


class Timeline:
    """Plays the chosen parts and cross-fades from each one into the next."""

    def __init__(self, wanted, fps):
        self.fps, self.segments, total, first = fps, [], 0.0, 0
        for key, start, end in schedule(wanted):
            total += end - start
            last = round(total * fps)
            self.segments.append((key, first, last))
            first = last
        self.total = first
        self.index, self.page, self.old = None, None, []

    def render(self, t):
        frame = min(int(round(t * self.fps)), self.total - 1)
        i = next(j for j, (_, a, b) in enumerate(self.segments) if a <= frame < b)
        if i != self.index:
            if self.page is not None and self.index is not None:
                _, a, b = self.segments[self.index]
                self.old = self.page.render((b - 1 - a) / self.fps)
            self.index, self.page = i, make_page(self.segments[i][0])
        _, a, b = self.segments[i]
        local = (frame - a) / self.fps
        page = self.page
        if page is None:
            page = make_page(self.segments[i][0])
            self.page = page
        made = page.render(local)
        if self.old and local < 0.6:
            gone = ease(local, 0.0, 0.5)
            if gone < 1:
                made = [faded(Group(*self.old), 1 - gone).copy().shift(LEFT * 0.7 * gone), *made]
        if i == len(self.segments) - 1 and self.segments[i][0] == "outro":
            gone = ease(local, OUTRO - 0.55, OUTRO - 0.05)
            if gone > 0:
                made = [faded(Group(*made), 1 - gone)]
        return made


class Thumbnail(Scene):
    def construct(self):
        page = Intro()
        self.add(background(), *page.finale(4.9))


class GeometryInMotion(Scene):
    wanted: set[str | int] | None = None  # None renders everything.

    def get_moving_and_static_mobjects(self, animations):
        # The timeline swaps its children every frame, so the whole top-level
        # group has to be redrawn (Manim 0.19 would otherwise keep the old ones).
        everything = list_update(self.mobjects, self.foreground_mobjects)
        animated = [a.mobject for a in animations]
        for i, mob in enumerate(everything):
            if any(m in animated for m in mob.get_family()) or mob.get_family_updaters():
                return everything[i:], everything[:i]
        return [], everything

    def construct(self):
        fps = config.frame_rate
        line = Timeline(self.wanted, fps)
        holder = Group(*line.render(0))
        self.add(background(), holder)
        self.play(Drive(holder, line.render, line.total, fps))


def parse_only(value, parser):
    chosen = set()
    for part in value.lower().split(","):
        part = part.strip()
        if part in ("intro", "outro"):
            chosen.add(part)
            continue
        try:
            first, _, last = part.partition("-")
            numbers = range(int(first), int(last or first) + 1)
        except ValueError:
            parser.error("--only takes intro, outro or shape numbers such as 1,9-11")
        if not numbers or numbers[0] < 1 or numbers[-1] > 16:
            parser.error("Shape numbers run from 1 to 16")
        chosen.update(numbers)
    return chosen


def main():
    parser = argparse.ArgumentParser(description="Render Geometry in Motion v5")
    parser.add_argument("--quality", "-q", default="1080p",
                        help="480p, 720p, 1080p, 1440p, 4k or WIDTHxHEIGHT (16:9)")
    parser.add_argument("--fps", type=int, default=60)
    parser.add_argument("--only", help="intro, outro and/or shape numbers, e.g. intro,1,9-11")
    parser.add_argument("--thumbnail", action="store_true", help="Save the cover as a PNG")
    parser.add_argument("--preview", action="store_true", help="Open the result after rendering")
    args = parser.parse_args()
    sizes = {"480p": (854, 480), "720p": (1280, 720), "1080p": (1920, 1080),
             "1440p": (2560, 1440), "4k": (3840, 2160)}
    key = args.quality.lower()
    if key in sizes:
        w, h = sizes[key]
    else:
        try:
            w, h = map(int, key.split("x"))
        except ValueError:
            parser.error("Use a preset or a size such as 1920x1080")
        if min(w, h) <= 0 or w % 2 or h % 2 or 9 * w != 16 * h:
            parser.error("Choose even 16:9 dimensions")
    if args.fps <= 0:
        parser.error("--fps must be positive")
    print("Text font:", TEXT_FONT, "| Formula font:", MATH_FONT)

    folder = Path(__file__).resolve().parent / "renders"
    folder.mkdir(exist_ok=True)
    name = f"Geometry_in_Motion_v5_{w}x{h}"
    if args.thumbnail:
        name += "_cover"
    else:
        name += f"_{args.fps}fps" + ("_" + args.only.replace(",", "_").replace(" ", "") if args.only else "")
    config.pixel_width, config.pixel_height = w, h
    config.frame_rate = args.fps
    config.disable_caching = True  # moving pictures change every frame
    config.media_dir = str(folder / "cache")
    config.video_dir = config.images_dir = str(folder)
    config.partial_movie_dir = str(folder / "cache" / name)
    config.output_file = name
    config.preview = args.preview
    setattr(config, "write_to_movie", not args.thumbnail)
    config.save_last_frame = args.thumbnail
    config.format = "png" if args.thumbnail else "mp4"
    if args.only and not args.thumbnail:
        GeometryInMotion.wanted = parse_only(args.only, parser)
    (Thumbnail if args.thumbnail else GeometryInMotion)().render()
    print("Output:", folder / (name + (".png" if args.thumbnail else ".mp4")))


if __name__ == "__main__":
    main()
