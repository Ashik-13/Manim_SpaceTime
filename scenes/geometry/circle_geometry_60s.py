"""
Circle Geometry in 60 seconds  --  a Manim Community animation (4K, 60 fps)
===========================================================================

SETUP (once)
------------
    pip install manim            # Manim Community Edition 0.18 or newer
    # FFmpeg and Pango come with the standard Manim install guides.
    # LaTeX is NOT required: every formula is typeset directly in Cambria Math.

FONT
----
Every visible text element uses "Cambria Math".
  * Windows / macOS with Microsoft Office: already installed.
  * Otherwise install cambria.ttc / cambriamath.ttf, then restart VS Code.
If it is missing, the script prints a warning and falls back to the first
available of: STIX Two Math, Cambria, Noto Serif, DejaVu Serif.
Force a font with the environment variable CIRCLE_FONT="Some Font".

RENDER
------
    # final: 3840x2160 @ 60 fps  ->  media/videos/circle_geometry_60s/2160p60/
    manim -pqk circle_geometry_60s.py CircleGeometry

    # quick preview: 854x480 @ 15 fps (same layout, same exact 60.000 s)
    manim -pql circle_geometry_60s.py CircleGeometry

    # or just press "Run" in VS Code (renders 4K/60 through the block at the bottom)
    python circle_geometry_60s.py

TIMING
------
Every beat is converted to a whole number of frames and every section ends at
an absolute timestamp, so the clip is exactly 60.000 s at any frame rate.
If an edit makes a section overrun, the script stops and tells you by how much.
"""

from __future__ import annotations

import os

import numpy as np
from manim import *

# ============================================================================
# FONT
# ============================================================================
FONT_PREFERRED = "Cambria Math"
_FALLBACKS = ["STIX Two Math", "Cambria", "Noto Serif", "DejaVu Serif"]


def _resolve_font() -> str:
    forced = os.environ.get("CIRCLE_FONT")
    if forced:
        return forced
    try:
        import manimpango

        installed = set(manimpango.list_fonts())
    except Exception:  # pragma: no cover - font probing is best effort
        return FONT_PREFERRED
    if FONT_PREFERRED in installed:
        return FONT_PREFERRED
    for name in _FALLBACKS:
        if name in installed:
            print(
                f"[circle_geometry] WARNING: '{FONT_PREFERRED}' is not installed; "
                f"using '{name}' instead. Install Cambria Math for the intended look."
            )
            return name
    print(
        f"[circle_geometry] WARNING: '{FONT_PREFERRED}' is not installed and no known "
        "fallback was found; the system default font will be substituted."
    )
    return FONT_PREFERRED


FONT = _resolve_font()
AUDIT = bool(os.environ.get("CIRCLE_AUDIT"))  # debug: report anything leaving the frame

# ============================================================================
# PALETTE  (one colour per quantity, used everywhere that quantity appears)
# ============================================================================
BG = "#F8FAFC"
INK = "#0F172A"
MUTED = "#475569"
RULE = "#CBD5E1"

COL_R = "#EA580C"  # radius            (orange)
COL_D = "#0E7490"  # diameter          (teal)
COL_C = "#2563EB"  # circumference / arc length  (blue)
COL_TH = "#DB2777"  # angle theta       (pink)
COL_PI = "#7C3AED"  # pi                (violet)
COL_CEN = "#059669"  # center, h, k      (green)
COL_A = "#B45309"  # area (text)       (amber)
FILL_A = "#FBBF24"  # area (fill)       (amber)

COLOR_OF = {
    "r": COL_R,
    "d": COL_D,
    "C": COL_C,
    "L": COL_C,
    "π": COL_PI,
    "θ": COL_TH,
    "A": COL_A,
    "h": COL_CEN,
    "k": COL_CEN,
}

# ============================================================================
# LAYOUT  (Manim frame is 14.222 x 8 units; 4K only changes the pixel count)
# ============================================================================
STAGE_C = np.array([-3.55, -0.1, 0.0])  # diagram centre (left half)
PX = 3.55  # panel centre x (right half)
PANEL_C = np.array([PX, -0.1, 0.0])
PANEL_W, PANEL_H = 6.5, 5.7
R = 1.7  # circle radius on stage
TITLE_Y, DEF_Y = 2.2, 1.65


def P(angle_deg: float, r: float = R, c=STAGE_C):
    a = np.deg2rad(angle_deg)
    return c + r * np.array([np.cos(a), np.sin(a), 0.0])


# ============================================================================
# TEXT / FORMULA HELPERS  (everything is Text in FONT; no LaTeX anywhere)
# ============================================================================
def T(s: str, size: float = 28, color: str = INK) -> Text:
    return Text(s, font=FONT, font_size=size, color=color)


def fit(m, max_w=None, max_h=None):
    if max_w and m.width > max_w:
        m.scale_to_fit_width(max_w)
    if max_h and m.height > max_h:
        m.scale_to_fit_height(max_h)
    return m


def grad(m, colors=(COL_C, COL_PI, COL_C), width=8, direction=UR):
    """Stroke gradient across the shape."""
    m.set_stroke(color=list(colors), width=width)
    m.set_sheen_direction(direction)
    return m


def gtext(m, colors=(COL_C, COL_PI)):
    m.set_color_by_gradient(*colors)
    return m


def fx(s: str, size: float = 40, default: str = INK) -> Text:
    """Formula text with per-symbol colour coding (r orange, π violet, ...)."""
    t = T(s, size, default)
    if len(t) != len(s):  # glyph merging: skip per-symbol colours rather than crash
        return t
    for i, ch in enumerate(s):
        if ch == "²":
            col = COLOR_OF.get(s[i - 1]) if i else None
        else:
            col = COLOR_OF.get(ch)
        if col:
            t[i].set_color(col)
    return t


def frac(num: str, den: str, size: float = 38) -> VGroup:
    n, d = fx(num, size), fx(den, size)
    w = max(n.width, d.width) + 0.16
    bar = Line(LEFT * w / 2, RIGHT * w / 2, stroke_width=3.5, color=INK)
    n.next_to(bar, UP, buff=0.09)
    d.next_to(bar, DOWN, buff=0.09)
    g = VGroup(n, bar, d)
    g.bar = bar
    return g


def paren(ch: str, fr: VGroup, size: float = 40) -> Text:
    p = T(ch, size)
    p.stretch_to_fit_height(fr.height * 1.12)
    p.follow = fr
    return p


def row(*items, buff: float = 0.1) -> VGroup:
    """Left-to-right formula row; fraction bars sit on the same axis as '='."""
    g = VGroup(*items).arrange(RIGHT, buff=buff)
    ref = None
    for it in items:
        if not hasattr(it, "bar") and not hasattr(it, "follow"):
            ref = it.get_y()
            break
    if ref is None:
        return g
    for it in items:
        if hasattr(it, "bar"):
            it.shift(UP * (ref - it.bar.get_y()))
    for it in items:
        if hasattr(it, "follow"):
            it.match_y(it.follow.bar)
    return g


def a_sector(size: float = 40) -> VGroup:
    a = fx("A", size)
    s = T("sector", size * 0.45, COL_A)
    s.next_to(a, RIGHT, buff=0.04, aligned_edge=DOWN).shift(DOWN * 0.05)
    return VGroup(a, s)


def bracket(m, color=MUTED, drop=0.14, tick=0.07) -> VMobject:
    y = m.get_bottom()[1] - drop
    x0, x1 = m.get_left()[0], m.get_right()[0]
    b = VMobject(stroke_width=3, stroke_color=color)
    b.set_points_as_corners(
        [[x0, y + tick, 0], [x0, y, 0], [x1, y, 0], [x1, y + tick, 0]]
    )
    return b


def make_panel() -> VGroup:
    shadow = RoundedRectangle(
        corner_radius=0.22, width=PANEL_W, height=PANEL_H,
        fill_color="#E2E8F0", fill_opacity=1, stroke_width=0,
    ).move_to(PANEL_C + np.array([0.06, -0.07, 0]))
    rect = RoundedRectangle(
        corner_radius=0.22, width=PANEL_W, height=PANEL_H,
        fill_color=WHITE, fill_opacity=1, stroke_color=RULE, stroke_width=2,
    ).move_to(PANEL_C)
    g = VGroup(shadow, rect)
    g.set_z_index(-2)
    return g


def head(title: str, definition: str):
    t = gtext(T(title, 34)).move_to([PX, TITLE_Y, 0])
    d = fit(T(definition, 21, MUTED), 5.8).move_to([PX, DEF_Y, 0])
    return t, d


def keys(rows, y0: float, dy: float = 0.68, dx: float = 1.6) -> VGroup:
    """Symbol column + description column, absolutely positioned in the panel."""
    left = PX - PANEL_W / 2
    grp = VGroup()
    for i, (sym, col, desc) in enumerate(rows):
        s = T(sym, 30, col) if col else fx(sym, 30)
        d = fit(T(desc, 20, INK), PANEL_W - dx - 0.35)
        y = y0 - i * dy
        s.move_to([left + 0.85, y, 0])
        d.move_to([left + dx + d.width / 2, y, 0])
        grp.add(VGroup(s, d))
    return grp


def note(text: str, y: float, size: float = 17) -> Text:
    t = T(text, size, MUTED)
    t.move_to([PX - PANEL_W / 2 + 0.45 + t.width / 2, y, 0])
    return t


# ============================================================================
# THE SCENE
# ============================================================================
class CircleGeometry(Scene):
    # ------------------------------------------------------------------ timing
    def _n(self, seconds: float) -> int:
        return max(1, int(round(seconds * self.fps)))

    def go(self, *anims, t: float = 1.0, rate=None):
        """Play animations for exactly round(t*fps) frames."""
        n = self._n(t)
        kw = {"run_time": (n - 0.5) / self.fps}
        if rate is not None:
            kw["rate_func"] = rate
        self.play(*anims, **kw)
        self.frames += n
        self._audit()

    def hold(self, seconds: float):
        # Still moment. (None of this scene's updaters depend on dt, so a frozen
        # frame is exact; (n + 0.25) / fps yields precisely n frames.)
        n = self._n(seconds)
        self.wait((n + 0.25) / self.fps, frozen_frame=True)
        self.frames += n

    def until(self, end_s: float):
        """Pad with a still moment until absolute time end_s (never overruns)."""
        target = int(round(end_s * self.fps))
        pad = target - self.frames
        if pad < 0:
            raise RuntimeError(
                f"Section overran its budget by {-pad / self.fps:.3f}s "
                f"(at {self.frames / self.fps:.3f}s, budget ends at {end_s:.3f}s). "
                "Shorten a beat in that section."
            )
        if pad > 0:
            self.hold(pad / self.fps)

    def _audit(self):
        if not AUDIT:
            return
        hw, hh = config.frame_width / 2 - 0.15, config.frame_height / 2 - 0.12
        for m in self.mobjects:
            if not m.has_points() and not m.submobjects:
                continue
            if m.width > 30:
                continue
            if (m.get_left()[0] < -hw or m.get_right()[0] > hw
                    or m.get_top()[1] > hh or m.get_bottom()[1] < -hh):
                print(f"[audit] t={self.frames/self.fps:6.2f}s  out of safe area: "
                      f"{type(m).__name__} x[{m.get_left()[0]:.2f},{m.get_right()[0]:.2f}] "
                      f"y[{m.get_bottom()[1]:.2f},{m.get_top()[1]:.2f}]")

    # --------------------------------------------------------------- construct
    def construct(self):
        self.camera.background_color = BG
        self.fps = config.frame_rate
        self.frames = 0

        self.sec_intro()  # 0.0 ->  3.5
        self.sec_key()  # 3.5 ->  8.0
        self.sec_formulas()  # 8.0 -> 42.0   (six formulas)
        self.sec_facts()  # 42.0 -> 48.5
        self.sec_real_world()  # 48.5 -> 56.0
        self.sec_outro()  # 56.0 -> 60.0
        self.until(60.0)

    # ------------------------------------------------------------------ intro
    def sec_intro(self):
        ring = grad(Circle(radius=0.95), width=11)
        pi = T("π", 100, COL_PI).move_to(ring)
        emblem = VGroup(ring, pi)

        title = gtext(T("Circle Geometry", 76), (COL_C, COL_PI, COL_TH))
        sub = T("Six formulas, one constant:  π ≈ 3.14159", 28, MUTED)
        rule = Line(LEFT, RIGHT, stroke_width=6)
        grad(rule, (COL_C, COL_PI, COL_TH), 6, RIGHT)
        block = VGroup(title, rule, sub).arrange(DOWN, aligned_edge=LEFT, buff=0.28)
        rule.stretch_to_fit_width(title.width)
        rule.align_to(title, LEFT)
        hero = VGroup(emblem, block).arrange(RIGHT, buff=0.8).move_to(ORIGIN)

        self.go(Create(ring), FadeIn(pi, scale=0.6), t=1.0)
        self.go(FadeIn(title, shift=RIGHT * 0.4), t=0.7)
        self.go(Create(rule), FadeIn(sub, shift=UP * 0.15), t=0.6)
        self.until(3.0)
        self.go(FadeOut(hero), t=0.5)

    # -------------------------------------------------------------------- key
    def sec_key(self):
        title = gtext(T("Variable Key", 44)).move_to([0, 3.1, 0])

        def card(sym, col, name, hint, x, y, sym_size=64, sym_dx=2.1):
            box = RoundedRectangle(
                corner_radius=0.2, width=6.1, height=1.7,
                fill_color=WHITE, fill_opacity=1, stroke_color=RULE, stroke_width=2,
            ).move_to([x, y, 0])
            s = T(sym, sym_size, col).move_to([x - sym_dx, y, 0])
            n = T(name, 30, INK)
            h = fit(T(hint, 21, MUTED), 3.3)
            txt = VGroup(n, h).arrange(DOWN, aligned_edge=LEFT, buff=0.14)
            txt.move_to([x + 0.75, y, 0])
            return VGroup(box, s, txt)

        c_r = card("r", COL_R, "Radius", "center to the edge", -3.3, 1.2)
        c_pi = card("π", COL_PI, "Pi  ≈ 3.14159", "circumference ÷ diameter", 3.3, 1.2)
        c_th = card("θ", COL_TH, "Theta", "central angle of a slice", -3.3, -0.85)
        c_hk = card("(h, k)", COL_CEN, "Center", "where the circle sits", 3.3, -0.85, 40, 1.95)

        banner_t = fx("π ≈ 3.14159", 56)
        banner = VGroup(
            RoundedRectangle(
                corner_radius=0.3, width=banner_t.width + 1.0, height=1.05,
                fill_color=WHITE, fill_opacity=1, stroke_color=COL_PI, stroke_width=3,
            ),
            banner_t,
        ).move_to([0, -2.85, 0])
        cards = VGroup(c_r, c_pi, c_th, c_hk)

        self.go(FadeIn(title, shift=DOWN * 0.2), t=0.4)
        self.go(
            LaggedStart(*[FadeIn(c, shift=UP * 0.25) for c in cards], lag_ratio=0.3),
            t=2.0,
        )
        self.go(FadeIn(banner, scale=0.9), t=0.5)
        self.go(
            Indicate(c_pi[1], color=COL_PI, scale_factor=1.25),
            Indicate(banner_t, color=COL_PI, scale_factor=1.08),
            t=0.7,
        )
        self.until(7.5)
        self.go(FadeOut(VGroup(title, cards, banner)), t=0.5)

    # --------------------------------------------------------------- formulas
    def sec_formulas(self):
        c0 = STAGE_C

        # persistent furniture ------------------------------------------------
        self.hdr = gtext(T("Six Fundamental Circle Formulas", 32)).move_to([0, 3.4, 0])
        self.panel = make_panel()
        self.circle = grad(Circle(radius=R).move_to(c0), width=8).set_z_index(2)
        self.cdot = Dot(c0, radius=0.085, color=COL_CEN).set_z_index(7)
        self.dots = VGroup(
            *[Dot([(i - 2.5) * 0.45, -3.55, 0], radius=0.07, color=RULE) for i in range(6)]
        )
        self.marker = Dot(self.dots[0].get_center(), radius=0.12, color=COL_PI)

        self.f1_diameter()  #  8.0 -> 12.5
        self.f2_circumference()  # 12.5 -> 18.5
        self.f3_area()  # 18.5 -> 23.5
        self.f4_arc()  # 23.5 -> 30.0
        self.f5_sector()  # 30.0 -> 36.0
        self.f6_equation()  # 36.0 -> 42.0

    def next_dot(self, i):
        return self.marker.animate.move_to(self.dots[i].get_center())

    # ---- 1. diameter --------------------------------------------------------
    def f1_diameter(self):
        c0 = STAGE_C
        self.rad = Line(c0, P(40), color=COL_R, stroke_width=7).set_z_index(5)
        self.dia = Line(P(180), P(0), color=COL_D, stroke_width=7).set_z_index(4)
        nrm = np.array([-np.sin(np.deg2rad(40)), np.cos(np.deg2rad(40)), 0])
        self.r_lab = T("r", 36, COL_R).move_to(P(40, R / 2) + nrm * 0.3).set_z_index(8)
        self.d_lab = T("d", 36, COL_D).move_to(c0 + LEFT * 0.85 + DOWN * 0.32).set_z_index(8)

        t, d = head("1 · Diameter", "Distance across, through the center")
        f = fx("d=2r", 76).move_to([PX, 0.5, 0])
        k = keys(
            [("d", COL_D, "diameter: edge to edge via the center"),
             ("r", COL_R, "radius: center to the edge"),
             ("2", INK, "the diameter is two radii long")],
            y0=-0.85, dy=0.66,
        )
        self.go(
            FadeIn(self.hdr, shift=DOWN * 0.2), FadeIn(self.panel),
            Create(self.circle), FadeIn(self.cdot),
            FadeIn(self.dots), FadeIn(self.marker), FadeIn(t),
            t=0.9,
        )
        self.go(AnimationGroup(Create(self.rad), FadeIn(self.r_lab), lag_ratio=0.5), FadeIn(d), t=0.6)
        self.go(AnimationGroup(Create(self.dia), FadeIn(self.d_lab), lag_ratio=0.5), t=0.6)
        self.go(Write(f), t=0.9)
        self.go(
            LaggedStart(
                AnimationGroup(FadeIn(k[0], shift=RIGHT * 0.2),
                               Indicate(self.d_lab, color=COL_D, scale_factor=1.5)),
                AnimationGroup(FadeIn(k[1], shift=RIGHT * 0.2),
                               Indicate(self.r_lab, color=COL_R, scale_factor=1.5)),
                FadeIn(k[2], shift=RIGHT * 0.2),
                lag_ratio=0.5,
            ),
            t=1.3,
        )
        self.until(12.5)
        self.page = VGroup(t, d, f, k)

    # ---- 2. circumference ---------------------------------------------------
    def f2_circumference(self):
        c0 = STAGE_C
        t, d = head("2 · Circumference", "Distance around the circle")
        fa = fx("C=2πr", 60).move_to([PX, 0.85, 0])
        fb = fx("C=πd", 60).move_to([PX, -0.15, 0])
        k = keys(
            [("C", COL_C, "circumference: distance around"),
             ("π", COL_PI, "≈ 3.14159 for every circle"),
             ("r, d", None, "2r = d, so C = 2πr = πd")],
            y0=-1.2, dy=0.62,
        )
        self.circ_hl = Circle(radius=R).move_to(c0).set_stroke(COL_C, width=13).set_z_index(3)
        self.tracer = Dot(P(0), radius=0.11, color=COL_C).set_z_index(9)
        self.C_lab = T("C", 40, COL_C).move_to(c0 + UP * (R + 0.42))

        self.go(FadeOut(self.page), FadeIn(t), FadeIn(d), self.next_dot(1), t=0.5)
        self.go(
            Create(self.circ_hl, rate_func=linear),
            MoveAlongPath(self.tracer, self.circle, rate_func=linear),
            FadeIn(self.C_lab),
            t=1.4,
        )
        self.go(
            Write(fa),
            Indicate(self.r_lab, color=COL_R, scale_factor=1.5),
            Indicate(self.rad, color=COL_R, scale_factor=1.08),
            t=1.0,
        )
        self.go(
            Write(fb),
            Indicate(self.d_lab, color=COL_D, scale_factor=1.5),
            Indicate(self.dia, color=COL_D, scale_factor=1.04),
            t=1.0,
        )
        self.go(LaggedStart(*[FadeIn(r_, shift=RIGHT * 0.2) for r_ in k], lag_ratio=0.35), t=1.3)
        self.until(18.5)
        self.page = VGroup(t, d, fa, fb, k)

    # ---- 3. area ------------------------------------------------------------
    def f3_area(self):
        c0 = STAGE_C
        self.fill = (
            Circle(radius=R).move_to(c0).set_fill(FILL_A, opacity=0.55).set_stroke(width=0)
            .set_z_index(1)
        )
        a_lab = fx("A", 50).move_to(c0 + np.array([-0.6, -0.55, 0])).set_z_index(8)
        t, d = head("3 · Area", "Space enclosed by the circle")
        f = fx("A=πr²", 72).move_to([PX, 0.55, 0])
        k = keys(
            [("A", COL_A, "area: the space inside the circle"),
             ("r²", COL_R, "r × r, measured in square units"),
             ("π", COL_PI, "≈ 3.14159 squares of side r fit")],
            y0=-0.75, dy=0.7,
        )
        self.go(
            FadeOut(self.page), FadeOut(self.circ_hl), FadeOut(self.tracer),
            FadeOut(self.C_lab), FadeOut(self.dia), FadeOut(self.d_lab),
            FadeIn(t), FadeIn(d), self.next_dot(2), FadeIn(self.fill),
            t=0.7,
        )
        self.go(Write(f), FadeIn(a_lab), Indicate(self.fill, color=FILL_A, scale_factor=1.04), t=1.1)
        self.go(
            LaggedStart(
                AnimationGroup(FadeIn(k[0], shift=RIGHT * 0.2), Indicate(a_lab, color=COL_A, scale_factor=1.4)),
                AnimationGroup(FadeIn(k[1], shift=RIGHT * 0.2), Indicate(self.r_lab, color=COL_R, scale_factor=1.5)),
                FadeIn(k[2], shift=RIGHT * 0.2),
                lag_ratio=0.45,
            ),
            t=1.5,
        )
        self.until(23.5)
        self.page = VGroup(t, d, f, k, a_lab)

    # ---- 4. arc length ------------------------------------------------------
    def f4_arc(self):
        c0 = STAGE_C
        self.th = ValueTracker(np.deg2rad(2))
        th = self.th
        self.r0 = Line(c0, P(0), color=COL_R, stroke_width=7).set_z_index(5)
        self.r1 = always_redraw(
            lambda: Line(c0, P(np.rad2deg(th.get_value())), color=COL_R, stroke_width=7).set_z_index(5)
        )
        self.arc = always_redraw(
            lambda: Arc(radius=R, start_angle=0, angle=th.get_value(), arc_center=c0,
                        color=COL_C, stroke_width=13).set_z_index(4)
        )
        self.wedge = always_redraw(
            lambda: Sector(radius=0.45, angle=th.get_value(), start_angle=0, arc_center=c0,
                           fill_color=COL_TH, fill_opacity=0.4, stroke_width=0).set_z_index(3)
        )
        self.th_lab = T("θ", 30, COL_TH).set_z_index(8)
        self.th_lab.add_updater(
            lambda m: m.move_to(P(np.rad2deg(th.get_value()) / 2, 0.74))
        )
        self.th_lab.move_to(P(1, 0.74))
        self.L_lab = T("L", 38, COL_C).set_z_index(8)
        self.L_lab.add_updater(
            lambda m: m.move_to(P(np.rad2deg(th.get_value()) / 2, R + 0.4))
        )
        self.L_lab.move_to(P(1, R + 0.4))
        self.r0_lab = T("r", 34, COL_R).move_to(c0 + np.array([R * 0.5, -0.3, 0])).set_z_index(8)

        t, d = head("4 · Arc Length", "A portion of the circumference")
        n1, n2 = note("Degrees", 1.18), note("Radians", -0.22)
        fr = frac("θ", "360°", 38)
        f_deg = row(fx("L=", 42), paren("(", fr), fr, paren(")", fr), fx("×2πr", 42))
        f_deg.move_to([PX, 0.55, 0])
        f_rad = fx("L=rθ", 56).move_to([PX, -0.82, 0])
        k = keys(
            [("L", COL_C, "arc length: part of the circumference"),
             ("θ", COL_TH, "central angle: 60° = π/3 radians")],
            y0=-1.85, dy=0.62,
        )

        self.go(
            FadeOut(self.page), FadeOut(self.fill), FadeOut(self.rad), FadeOut(self.r_lab),
            FadeIn(t), FadeIn(d), FadeIn(self.r0), FadeIn(self.r0_lab), self.next_dot(3),
            t=0.5,
        )
        self.add(self.r1, self.arc, self.wedge)
        self.go(
            th.animate.set_value(np.deg2rad(60)),
            FadeIn(self.th_lab), FadeIn(self.L_lab),
            t=1.3,
        )
        self.go(FadeIn(n1), Write(f_deg), t=1.1)
        self.go(
            FadeIn(n2), Write(f_rad),
            Indicate(self.L_lab, color=COL_C, scale_factor=1.5),
            t=1.0,
        )
        self.go(
            LaggedStart(
                AnimationGroup(FadeIn(k[0], shift=RIGHT * 0.2), Indicate(self.L_lab, color=COL_C, scale_factor=1.5)),
                AnimationGroup(FadeIn(k[1], shift=RIGHT * 0.2), Indicate(self.th_lab, color=COL_TH, scale_factor=1.5)),
                lag_ratio=0.6,
            ),
            t=1.2,
        )
        self.until(30.0)
        self.page = VGroup(t, d, n1, n2, f_deg, f_rad, k)

    # ---- 5. sector area -----------------------------------------------------
    def f5_sector(self):
        c0 = STAGE_C
        th = self.th
        self.slice = always_redraw(
            lambda: Sector(radius=R, angle=th.get_value(), start_angle=0, arc_center=c0,
                           fill_color=FILL_A, fill_opacity=0.75, stroke_width=0).set_z_index(1)
        )
        self.pale = (
            Circle(radius=R).move_to(c0).set_fill(FILL_A, opacity=0.14).set_stroke(width=0).set_z_index(0)
        )
        self.A_lab = fx("A", 40).set_z_index(8)
        self.A_lab.add_updater(lambda m: m.move_to(P(np.rad2deg(th.get_value()) / 2, 1.32)))
        self.A_lab.move_to(P(30, 1.32))

        t, d = head("5 · Sector Area", "A pie-slice region of the circle")
        n1, n2 = note("Degrees", 1.18), note("Radians", -0.22)
        fr = frac("θ", "360°", 38)
        f_deg = row(a_sector(40), fx("=", 42), paren("(", fr), fr, paren(")", fr), fx("×πr²", 42))
        f_deg.move_to([PX, 0.55, 0])
        fr2 = frac("1", "2", 38)
        f_rad = row(a_sector(44), fx("=", 46), fr2, fx("r²θ", 46)).move_to([PX, -0.82, 0])
        k = keys(
            [("A", COL_A, "area of the slice (shaded amber)"),
             ("θ", COL_TH, "its central angle, in ° or radians")],
            y0=-1.85, dy=0.62,
        )

        self.go(
            FadeOut(self.page), FadeOut(self.L_lab),
            FadeIn(t), FadeIn(d), FadeIn(self.pale), self.next_dot(4),
            t=0.5,
        )
        self.add(self.slice)
        self.go(
            th.animate.set_value(np.deg2rad(105)), FadeIn(self.A_lab),
            t=1.1,
        )
        self.go(FadeIn(n1), Write(f_deg), t=1.1)
        self.go(
            FadeIn(n2), Write(f_rad),
            Indicate(self.A_lab, color=COL_A, scale_factor=1.4),
            t=1.0,
        )
        self.go(
            LaggedStart(
                AnimationGroup(FadeIn(k[0], shift=RIGHT * 0.2), Indicate(self.slice, color=FILL_A, scale_factor=1.03)),
                AnimationGroup(FadeIn(k[1], shift=RIGHT * 0.2), Indicate(self.th_lab, color=COL_TH, scale_factor=1.5)),
                lag_ratio=0.6,
            ),
            t=1.2,
        )
        self.until(36.0)
        self.page = VGroup(t, d, n1, n2, f_deg, f_rad, k)

    # ---- 6. standard equation ----------------------------------------------
    def f6_equation(self):
        # freeze everything that was driven by the angle tracker
        for m in (self.r1, self.arc, self.wedge, self.slice, self.th_lab, self.A_lab, self.L_lab):
            m.clear_updaters()
        stage_old = VGroup(
            self.circle, self.cdot, self.r0, self.r0_lab, self.r1, self.arc, self.wedge,
            self.slice, self.pale, self.th_lab, self.A_lab,
        )

        h_, k_, r_ = 1.6, 1.0, 1.4
        axes = Axes(
            x_range=[-1.5, 4.5, 1], y_range=[-1.5, 3.5, 1], x_length=6.0, y_length=5.0,
            tips=False, axis_config={"color": MUTED, "stroke_width": 3, "include_ticks": True,
                                     "tick_size": 0.06},
        ).move_to(STAGE_C)
        x_lab = T("x", 26, MUTED).next_to(axes.x_axis.get_end(), UP, buff=0.12)
        y_lab = T("y", 26, MUTED).next_to(axes.y_axis.get_end(), RIGHT, buff=0.12)
        cen = axes.c2p(h_, k_)
        circ = grad(Circle(radius=r_).move_to(cen), width=7).set_z_index(2)
        cdot = Dot(cen, radius=0.09, color=COL_CEN).set_z_index(7)
        hk_lab = T("(h, k)", 28, COL_CEN).next_to(cdot, DL, buff=0.08).set_z_index(8)
        gh = DashedLine(cen, axes.c2p(h_, 0), color=COL_CEN, stroke_width=3.5, dash_length=0.1)
        gk = DashedLine(cen, axes.c2p(0, k_), color=COL_CEN, stroke_width=3.5, dash_length=0.1)
        h_lab = T("h", 28, COL_CEN).move_to(axes.c2p(h_, 0) + np.array([0.22, 0.24, 0]))
        k_lab = T("k", 28, COL_CEN).next_to(axes.c2p(0, k_), LEFT, buff=0.1)

        ang = ValueTracker(35)

        def pt():
            return cen + r_ * np.array([np.cos(np.deg2rad(ang.get_value())),
                                        np.sin(np.deg2rad(ang.get_value())), 0])

        rline = always_redraw(lambda: Line(cen, pt(), color=COL_R, stroke_width=6).set_z_index(5))
        pdot = always_redraw(lambda: Dot(pt(), radius=0.1, color=INK).set_z_index(9))
        xy_lab = T("(x, y)", 26, INK)
        xy_lab.add_updater(
            lambda m: m.move_to(
                cen + (r_ + 0.5) * np.array([np.cos(np.deg2rad(ang.get_value())),
                                             np.sin(np.deg2rad(ang.get_value())), 0])
            )
        )
        xy_lab.move_to(cen + (r_ + 0.5) * np.array([np.cos(np.deg2rad(35)), np.sin(np.deg2rad(35)), 0]))
        rl = T("r", 30, COL_R)
        rl.add_updater(
            lambda m: m.move_to(
                cen + 0.5 * r_ * np.array([np.cos(np.deg2rad(ang.get_value())),
                                           np.sin(np.deg2rad(ang.get_value())), 0])
                + 0.28 * np.array([-np.sin(np.deg2rad(ang.get_value())),
                                   np.cos(np.deg2rad(ang.get_value())), 0])
            ).set_z_index(8)
        )
        rl.move_to(cen + 0.5 * r_ * np.array([np.cos(np.deg2rad(35)), np.sin(np.deg2rad(35)), 0])
                   + 0.28 * np.array([-np.sin(np.deg2rad(35)), np.cos(np.deg2rad(35)), 0]))

        t, d = head("6 · Standard Equation", "All points a distance r from (h, k)")
        s = "(x−h)²+(y−k)²=r²"
        f = fit(fx(s, 42), 5.4).move_to([PX - 0.05, 0.7, 0])
        p1 = VGroup(*[f[i] for i in range(0, 6)])
        p2 = VGroup(*[f[i] for i in range(7, 13)])
        p3 = VGroup(*[f[i] for i in range(14, 16)])
        b1, b2, b3 = bracket(p1), bracket(p2), bracket(p3)
        l1 = T("horizontal gap²", 17, MUTED).next_to(b1, DOWN, buff=0.06)
        l2 = T("vertical gap²", 17, MUTED).next_to(b2, DOWN, buff=0.06)
        l3 = T("radius²", 17, MUTED).next_to(b3, DOWN, buff=0.06)
        k = keys(
            [("(x, y)", INK, "any point on the circle"),
             ("(h, k)", COL_CEN, "the center"),
             ("r", COL_R, "the radius")],
            y0=-0.85, dy=0.62, dx=2.0,
        )

        self.go(
            FadeOut(self.page), FadeOut(stage_old),
            FadeIn(axes), FadeIn(x_lab), FadeIn(y_lab),
            FadeIn(t), FadeIn(d), self.next_dot(5),
            t=0.6,
        )
        self.go(Create(circ), FadeIn(cdot), t=0.8)
        self.go(
            Create(gh), Create(gk), FadeIn(hk_lab), FadeIn(h_lab), FadeIn(k_lab),
            FadeIn(rline), FadeIn(pdot), FadeIn(xy_lab), FadeIn(rl),
            t=0.8,
        )
        self.go(Write(f), t=1.0)
        self.go(
            Create(b1), Create(b2), Create(b3),
            FadeIn(l1), FadeIn(l2), FadeIn(l3),
            t=0.7,
        )
        self.go(
            LaggedStart(*[FadeIn(r__, shift=RIGHT * 0.2) for r__ in k], lag_ratio=0.3),
            ang.animate.set_value(35 + 360),
            t=1.6,
            rate=smooth,
        )
        self.until(41.5)
        for m in (rline, pdot, xy_lab, rl):
            m.clear_updaters()
        self.go(
            FadeOut(VGroup(self.hdr, self.panel, self.dots, self.marker, t, d, f, b1, b2, b3,
                           l1, l2, l3, k, axes, x_lab, y_lab, circ, cdot, hk_lab, gh, gk,
                           h_lab, k_lab, rline, pdot, xy_lab, rl)),
            t=0.5,
        )

    # ------------------------------------------------------------------ facts
    def sec_facts(self):
        hdr = gtext(T("The Essential Facts About π", 40)).move_to([0, 3.35, 0])

        gy, wr = 0.5, 0.8
        s0 = -5.7
        Ccirc = TAU * wr
        s1 = s0 + Ccirc
        roll = ValueTracker(0)

        ground = Line([s0 - 0.45, gy, 0], [s1 + 0.95, gy, 0], color=RULE, stroke_width=5)

        def wheel():
            a = roll.get_value()
            xc = s0 + a * Ccirc
            ring = Circle(radius=wr, stroke_color=COL_C, stroke_width=8, fill_color=WHITE,
                          fill_opacity=1).move_to([xc, gy + wr, 0])
            ang0 = -PI / 2 - a * TAU
            sp = VGroup(*[
                Line([xc, gy + wr, 0],
                     [xc + wr * np.cos(ang0 + j * PI / 2), gy + wr + wr * np.sin(ang0 + j * PI / 2), 0],
                     color=COL_D, stroke_width=4)
                for j in range(4)
            ])
            mk = Dot([xc + wr * np.cos(ang0), gy + wr + wr * np.sin(ang0), 0], radius=0.09, color=COL_R)
            hub = Dot([xc, gy + wr, 0], radius=0.07, color=COL_CEN)
            return VGroup(ring, sp, hub, mk).set_z_index(4)

        def trail():
            a = max(roll.get_value(), 1e-3)
            return Line([s0, gy, 0], [s0 + a * Ccirc, gy, 0], color=COL_C, stroke_width=12).set_z_index(3)

        wheel_m = always_redraw(wheel)
        trail_m = always_redraw(trail)
        c_lab = T("C", 36, COL_C).move_to([(s0 + s1) / 2, gy + 0.4, 0])

        # diameters laid along the unrolled circumference
        bar_y, d_len = gy - 0.75, 2 * wr
        bars = VGroup()
        bar_labs = VGroup()
        for i in range(3):
            x0 = s0 + i * d_len
            bars.add(Line([x0 + 0.04, bar_y, 0], [x0 + d_len - 0.04, bar_y, 0], color=COL_D, stroke_width=12))
            bar_labs.add(T("d", 28, COL_D).move_to([x0 + d_len / 2, bar_y - 0.38, 0]))
        x_rem = s0 + 3 * d_len
        bars.add(Line([x_rem + 0.02, bar_y, 0], [s1, bar_y, 0], color=COL_PI, stroke_width=12))
        rem_lab = T("0.14 d", 22, COL_PI).move_to([s1 + 0.1, bar_y - 0.42, 0])
        bar_labs.add(rem_lab)
        eq = fx("C ÷ d  =  π ≈ 3.14159".replace(" ", ""), 52).move_to([(s0 + s1) / 2 + 0.2, -1.95, 0])
        eq = fit(eq, 6.2).move_to([(s0 + s1) / 2 + 0.2, -1.95, 0])

        def chip(text, y, col):
            box = RoundedRectangle(corner_radius=0.16, width=6.0, height=0.95,
                                   fill_color=WHITE, fill_opacity=1, stroke_color=RULE, stroke_width=2)
            acc = RoundedRectangle(corner_radius=0.05, width=0.11, height=0.6,
                                   fill_color=col, fill_opacity=1, stroke_width=0)
            acc.move_to(box.get_left() + RIGHT * 0.3)
            tt = fit(T(text, 23, INK), 5.1)
            tt.move_to(acc.get_right() + RIGHT * 0.3 + RIGHT * tt.width / 2)
            return VGroup(box, acc, tt).move_to([3.75, y, 0])

        chips = VGroup(
            chip("π is C ÷ d, the same for every circle", 1.7, COL_C),
            chip("Irrational: digits never end or repeat", 0.5, COL_PI),
            chip("Archimedes trapped π with polygons", -0.7, COL_TH),
        )
        digits = T("3.14159265358979…", 36, COL_PI).move_to([3.75, -1.95, 0])

        self.go(FadeIn(hdr, shift=DOWN * 0.2), FadeIn(ground), FadeIn(wheel_m), t=0.5)
        self.add(trail_m)
        self.go(roll.animate.set_value(1.0), FadeIn(c_lab, shift=DOWN * 0.1), t=1.7, rate=smooth)
        wheel_m.clear_updaters()
        trail_m.clear_updaters()
        self.go(
            LaggedStart(*[GrowFromEdge(b, LEFT) for b in bars], lag_ratio=0.35),
            LaggedStart(*[FadeIn(b) for b in bar_labs], lag_ratio=0.35),
            t=1.1,
        )
        self.go(Write(eq), t=0.6)
        self.go(
            LaggedStart(
                *[AnimationGroup(FadeIn(c, shift=LEFT * 0.3)) for c in chips], lag_ratio=0.3,
            ),
            AddTextLetterByLetter(digits),
            t=1.4,
        )
        self.go(Indicate(digits, color=COL_PI, scale_factor=1.08), t=0.4)
        self.until(48.0)
        self.go(
            FadeOut(VGroup(hdr, ground, wheel_m, trail_m, c_lab, bars, bar_labs, eq, chips, digits)),
            t=0.5,
        )

    # ------------------------------------------------------------- real world
    def sec_real_world(self):
        hdr = gtext(T("Pi in the Real World", 44)).move_to([0, 3.3, 0])
        card_y, W, H = -0.2, 4.2, 4.9
        icon_y = 1.05

        def card_static(cx, heading, formula_s, desc, ff=48):
            bg = RoundedRectangle(corner_radius=0.22, width=W, height=H,
                                  fill_color=WHITE, fill_opacity=1, stroke_color=RULE, stroke_width=2)
            bg.move_to([cx, card_y, 0])
            hd = fit(T(heading, 28, INK), W - 0.5).move_to([cx, -0.1, 0])
            fm = fx(formula_s, ff).move_to([cx, -0.8, 0])
            ds = Text(desc, font=FONT, font_size=19, color=MUTED, line_spacing=1.25)
            ds = fit(ds, W - 0.5).move_to([cx, -1.88, 0])
            return bg, hd, fm, ds

        # --- icon 1: wheel -------------------------------------------------
        cx1 = -4.6
        wr_ = 0.42
        s0_ = cx1 - 1.45
        C_ = TAU * wr_
        gy_ = 0.62

        def make_wheel(a):
            a = max(a, 1e-3)
            xc = s0_ + a * C_
            ring = Circle(radius=wr_, stroke_color=COL_C, stroke_width=7, fill_color=WHITE,
                          fill_opacity=1).move_to([xc, gy_ + wr_, 0])
            a0 = -PI / 2 - a * TAU
            sp = VGroup(*[
                Line([xc, gy_ + wr_, 0],
                     [xc + wr_ * np.cos(a0 + j * PI / 2), gy_ + wr_ + wr_ * np.sin(a0 + j * PI / 2), 0],
                     color=COL_D, stroke_width=3.5)
                for j in range(4)
            ])
            mk = Dot([xc + wr_ * np.cos(a0), gy_ + wr_ + wr_ * np.sin(a0), 0], radius=0.07, color=COL_R)
            tr = Line([s0_, gy_, 0], [s0_ + a * C_, gy_, 0], color=COL_C, stroke_width=10)
            return VGroup(tr, ring, sp, mk)

        ground1 = Line([cx1 - 1.75, gy_, 0], [cx1 + 1.75, gy_, 0], color=RULE, stroke_width=4)

        # --- icon 2: pipe / tank cross-section -----------------------------
        cx2 = 0.0
        pr = 0.74
        pc = np.array([cx2, icon_y + 0.05, 0])

        def make_pipe(a):
            fill = Circle(radius=pr).move_to(pc).set_fill(FILL_A, opacity=0.6 * min(1.0, a * 2.5)).set_stroke(width=0)
            ring = grad(Circle(radius=pr).move_to(pc), width=7)
            ang = max(a, 1e-3) * TAU
            rl_ = Line(pc, pc + pr * np.array([np.cos(ang), np.sin(ang), 0]), color=COL_R, stroke_width=6)
            dot = Dot(pc, radius=0.07, color=COL_CEN)
            return VGroup(fill, ring, rl_, dot)

        # --- icon 3: rotating part -----------------------------------------
        cx3 = 4.6
        gc = np.array([cx3, icon_y + 0.05, 0])

        def make_gear(a):
            ang = max(a, 1e-3) * PI / 2
            gear = Star(n=12, outer_radius=0.72, inner_radius=0.6, start_angle=ang,
                        fill_color=WHITE, fill_opacity=1, stroke_color=COL_PI, stroke_width=5).move_to(gc)
            slice_ = Sector(radius=0.58, angle=ang, start_angle=0, arc_center=gc,
                            fill_color=FILL_A, fill_opacity=0.75, stroke_width=0)
            arc = Arc(radius=0.8, start_angle=0, angle=ang, arc_center=gc, color=COL_C, stroke_width=9)
            hub = Dot(gc, radius=0.06, color=COL_CEN)
            ref = Line(gc, gc + 0.72 * RIGHT, color=COL_R, stroke_width=4)
            return VGroup(gear, slice_, arc, ref, hub)

        specs = [
            (cx1, "Wheels & distance", "C=πd",
             "One full turn moves it forward\nby its circumference, so\ndistance = turns × πd.", make_wheel, ground1),
            (cx2, "Pipes & tanks", "A=πr²",
             "A round cross-section has area\nπr², which sets how much a\npipe carries or a tank holds.", make_pipe, None),
            (cx3, "Gears & structures", "L=rθ",
             "A part turning by θ moves a rim\npoint along arc rθ and sweeps\na slice of area ½r²θ.", make_gear, None),
        ]
        cols = []
        for cx, heading, fs, desc, mk, extra in specs:
            bg, hd, fm, ds = card_static(cx, heading, fs, desc)
            icon = mk(0.0)
            static = VGroup(bg, hd, icon) if extra is None else VGroup(bg, hd, extra, icon)
            stage1 = FadeIn(static, shift=UP * 0.25, run_time=0.6)
            stage2 = AnimationGroup(
                Write(fm, run_time=1.0),
                FadeIn(ds, run_time=1.0),
                UpdateFromAlphaFunc(icon, (lambda m, a, mk=mk: m.become(mk(a))), run_time=2.4,
                                    rate_func=smooth),
            )
            cols.append(Succession(stage1, stage2))
            cols.append((bg, hd, fm, ds, icon, extra))

        anims = [cols[0], cols[2], cols[4]]
        allm = []
        for i in (1, 3, 5):
            bg, hd, fm, ds, icon, extra = cols[i]
            allm += [bg, hd, fm, ds, icon] + ([extra] if extra is not None else [])

        self.go(FadeIn(hdr, shift=DOWN * 0.2), t=0.5)
        self.go(AnimationGroup(*anims, lag_ratio=0.35), t=5.0)
        self.until(55.5)
        self.go(FadeOut(VGroup(hdr, *allm)), t=0.5)

    # ------------------------------------------------------------------ outro
    def sec_outro(self):
        title = gtext(T("Six formulas, one constant", 46), (COL_C, COL_PI, COL_TH)).move_to([0, 3.15, 0])

        def tile(name, formula, x, y):
            box = RoundedRectangle(corner_radius=0.2, width=4.2, height=1.8,
                                   fill_color=WHITE, fill_opacity=1, stroke_color=RULE, stroke_width=2)
            nm = T(name, 22, MUTED).move_to(box.get_top() + DOWN * 0.38)
            fm = fit(formula, 3.7).move_to(box.get_center() + DOWN * 0.22)
            return VGroup(box, nm, fm).move_to([x, y, 0])

        fr_d = frac("θ", "360°", 28)
        tiles = VGroup(
            tile("Diameter", fx("d=2r", 48), -4.6, 1.2),
            tile("Circumference", fx("C=2πr", 48), 0, 1.2),
            tile("Area", fx("A=πr²", 48), 4.6, 1.2),
            tile("Arc length", fx("L=rθ", 48), -4.6, -0.95),
            tile("Sector area", row(a_sector(36), fx("=", 38), frac("1", "2", 30), fx("r²θ", 38)), 0, -0.95),
            tile("Standard equation", fx("(x−h)²+(y−k)²=r²", 38), 4.6, -0.95),
        )
        foot_t = fx("π ≈ 3.14159", 58)
        foot = VGroup(
            RoundedRectangle(corner_radius=0.3, width=foot_t.width + 1.0, height=1.05,
                             fill_color=WHITE, fill_opacity=1, stroke_color=COL_PI, stroke_width=3),
            foot_t,
        ).move_to([0, -2.85, 0])

        self.go(FadeIn(title, shift=DOWN * 0.2), t=0.5)
        self.go(LaggedStart(*[FadeIn(tl, shift=UP * 0.2) for tl in tiles], lag_ratio=0.18), t=1.4)
        self.go(FadeIn(foot, scale=0.92), t=0.5)
        self.until(59.5)
        self.go(FadeOut(VGroup(title, tiles, foot)), t=0.5)


# ============================================================================
# Run directly from VS Code:  python circle_geometry_60s.py   (4K, 60 fps)
# ============================================================================
if __name__ == "__main__":
    config.pixel_width = 3840
    config.pixel_height = 2160
    config.frame_rate = 60
    config.background_color = BG
    CircleGeometry().render()
