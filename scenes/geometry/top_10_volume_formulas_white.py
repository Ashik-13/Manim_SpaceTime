"""
Top 10 Volume Formulas  |  Manim Community Edition  |  2:00 min

Preview (low quality) :  manim -pql top_10_volume_formulas_white.py VolumeFormulas
Final 4K 60fps        :  manim -pqk top_10_volume_formulas_white.py VolumeFormulas
এক shape পরীক্ষা (PowerShell): $env:ONLY="3"; manim -pql top_10_volume_formulas.py VolumeFormulas

LaTeX লাগবে না। Font: Cambria Math (Windows / MS Office এ থাকে)।
"""
import os

import numpy as np
from manim import *
from manim import config

# ─────────────────────────── SETTINGS ───────────────────────────
FONT = os.environ.get("VFONT", "Cambria Math")
config.background_color = "#FFFFFF"

# একই variable = সব shape এ একই color
COL = {
    "V": "#F0A500",   # golden yellow
    "a": "#2F6FEB",   # royal blue
    "l": "#12B24A",   # vivid green
    "b": "#06B6AA",   # teal
    "h": "#F58A0A",   # orange
    "r": "#9B4DDB",   # purple
    "R": "#E5382B",   # red orange
    "π": "#5B6478",   # slate (সাদায় cream দেখা যায় না)
}
GLYPH = {"V": "𝑉", "a": "𝑎", "l": "𝑙", "b": "𝑏", "h": "ℎ", "r": "𝑟", "R": "𝑅", "π": "𝜋"}
WHITE_SOFT = "#12183B"          # গাঢ় navy (সাদা background এ লেখার রঙ)
GRAD = ("#1D6BFF", "#8B3DFF")  # নামের gradient: blue -> purple

TILT = 22 * DEGREES                       # উপর থেকে দেখার কোণ
CENTER = np.array([-3.35, -0.45, 0.0])    # shape এর কেন্দ্র (বাম পাশ)
LIGHT = np.array([-0.45, 0.60, 0.66])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


# ─────────────────────────── TEXT HELPERS ───────────────────────────
def txt(s, size: float = 36, color=WHITE_SOFT):
    """Cambria Math text। baseline ঠিক রাখতে সামনে 'H' বসিয়ে পরে সরানো হয়।"""
    t = Text("H" + s, font=FONT, font_size=48, disable_ligatures=True)
    t.scale(size / 48)
    base = t[0].get_bottom()[1]
    g = VGroup(*t.submobjects[1:]).set_fill(color, 1).set_stroke(width=0)
    g.shift(DOWN * base)                  # baseline -> y = 0
    return g


def var(name, size=36):
    return txt(GLYPH[name], size, COL[name])


def place_row(items, gap):
    """baseline বরাবর বাম থেকে ডানে সাজানো"""
    x = 0
    for m, extra in items:
        m.shift(RIGHT * (x + extra - m.get_left()[0]))
        x = m.get_right()[0] + gap + extra
    return VGroup(*[m for m, _ in items])


def build_formula(tokens, size=60):
    """
    tokens:  "V" | "=" | ("frac","4","3") | ("pow","r","3") | "(" ...
    ফেরত দেয়: (পুরো formula, [(variable নাম, mobject)], অন্যান্য অংশ)
    """
    items, variables, others = [], [], VGroup()
    axis = 0.0065 * size                  # ভগ্নাংশ রেখার উচ্চতা
    for tk in tokens:
        extra = 0
        if isinstance(tk, tuple) and tk[0] == "frac":
            num, den = txt(tk[1], size * 0.72), txt(tk[2], size * 0.72)
            bar = Line(LEFT, RIGHT, stroke_width=3, color=WHITE_SOFT)
            bar.set_length(max(num.width, den.width) + 0.12).move_to((0, axis, 0))
            num.next_to(bar, UP, buff=0.08)
            den.next_to(bar, DOWN, buff=0.08)
            m = VGroup(num, bar, den)
            others.add(m)
        elif isinstance(tk, tuple) and tk[0] == "pow":
            base = var(tk[1], size)
            sup = txt(tk[2], size * 0.62, COL[tk[1]])
            sup.shift(RIGHT * (base.get_right()[0] + 0.04 - sup.get_left()[0])
                      + UP * 0.0058 * size)
            m = VGroup(base, sup)
            variables.append((tk[1], m))
        elif tk in COL:
            m = var(tk, size)
            variables.append((tk, m))
        else:
            m = txt(tk, size)
            others.add(m)
            if tk == "=":
                extra = 0.1
        items.append((m, extra))
    whole = place_row(items, gap=0.075)
    return whole, variables, others


# ─────────────────────────── 3D ENGINE ───────────────────────────
def project(p, yaw):
    """3D বিন্দু -> (screen বিন্দু, depth)"""
    x, y, z = p
    xr = x * np.cos(yaw) + z * np.sin(yaw)
    zr = -x * np.sin(yaw) + z * np.cos(yaw)
    sy = y * np.cos(TILT) - zr * np.sin(TILT)
    depth = y * np.sin(TILT) + zr * np.cos(TILT)
    return CENTER + np.array([xr, sy, 0]), depth


def pt(p, yaw):
    return project(p, yaw)[0]


class Solid:
    """convex solid: faces (3D polygon), edges (3D polyline)"""

    def __init__(self, faces, edges, color):
        self.faces = [np.array(f, float) for f in faces]
        self.meridians: list[list[tuple[float, float, float]]] = []
        self.rings: list[list[tuple[float, float, float]]] = []
        center = np.mean(np.vstack(self.faces), axis=0)
        self.normals = []
        for f in self.faces:
            # Newell পদ্ধতিতে normal
            n = sum(np.cross(f[i], f[(i + 1) % len(f)]) for i in range(len(f)))
            n = n / (np.linalg.norm(n) + 1e-12)
            if np.dot(n, f.mean(axis=0) - center) < 0:
                n = -n
            self.normals.append(n)
        self.edges = edges                # (points, adjacent face index list)
        base = ManimColor(color)
        self.ramp = [interpolate_color(base, ManimColor("#050520"), 0.62), base,
                     interpolate_color(base, ManimColor("#FFFFFF"), 0.55)]
        self.color = base

    def view_normal(self, n, yaw):
        x, y, z = n
        xr = x * np.cos(yaw) + z * np.sin(yaw)
        zr = -x * np.sin(yaw) + z * np.cos(yaw)
        return np.array([xr, y * np.cos(TILT) - zr * np.sin(TILT),
                         y * np.sin(TILT) + zr * np.cos(TILT)])

    def shade(self, nv):
        d = max(0.0, float(np.dot(nv, LIGHT)))
        if d < 0.62:
            c = interpolate_color(self.ramp[0], self.ramp[1], d / 0.62)
        else:
            c = interpolate_color(self.ramp[1], self.ramp[2], ((d - 0.62) / 0.38) ** 2)
        return c

    def draw(self, yaw, wire, fill):
        g = VGroup()
        front = []
        for f, n in zip(self.faces, self.normals):
            nv = self.view_normal(n, yaw)
            vis = nv[2] > 1e-6
            front.append(vis)
            if vis and fill > 0.001:
                pts = [pt(p, yaw) for p in f]
                col = self.shade(nv)
                poly = Polygon(*pts)
                poly.set_fill(col, opacity=fill)
                poly.set_stroke(col, width=0.9, opacity=fill ** 3)
                g.add(poly)
        if wire > 0.001:
            light = interpolate_color(self.color, ManimColor("#0B1033"), 0.22)
            for pts3, adj in self.edges:
                pts = [pt(p, yaw) for p in pts3]
                line = VMobject().set_points_as_corners(pts)
                if adj and not any(front[i] for i in adj):      # পেছনের edge
                    if wire < 1:
                        part = VMobject().pointwise_become_partial(line, 0, wire)
                        g.add(part.set_stroke(light, 2, 0.35))
                    else:
                        g.add(DashedVMobject(line, num_dashes=16).set_stroke(light, 2, 0.45))
                else:
                    part = VMobject().pointwise_become_partial(line, 0, wire)
                    g.add(part.set_stroke(light, 2.6, 0.95))
        return g


# ─────────────── shape বানানোর ফাংশন ───────────────
def box(w, h, d, color):
    x, y, z = w / 2, h / 2, d / 2
    v = [(-x, -y, z), (x, -y, z), (x, -y, -z), (-x, -y, -z),
         (-x, y, z), (x, y, z), (x, y, -z), (-x, y, -z)]
    fi = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return polyhedron(v, fi, color)


def polyhedron(v, fi, color):
    faces = [[v[i] for i in f] for f in fi]
    adj = {}
    for k, f in enumerate(fi):
        for i in range(len(f)):
            adj.setdefault(frozenset((f[i], f[(i + 1) % len(f)])), []).append(k)
    edges = [([v[i] for i in sorted(e)], a) for e, a in adj.items()]
    return Solid(faces, edges, color)


def pyramid(w, h, d, color):
    x, y, z = w / 2, h / 2, d / 2
    v = [(-x, -y, z), (x, -y, z), (x, -y, -z), (-x, -y, -z), (0, y, 0)]
    fi = [(0, 1, 2, 3), (0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    return polyhedron(v, fi, color)


def prism(L, H, B, color):
    x, y, z = L / 2, H / 2, B / 2
    v = [(-x, -y, z), (-x, -y, -z), (-x, y, 0), (x, -y, z), (x, -y, -z), (x, y, 0)]
    fi = [(0, 1, 2), (3, 4, 5), (0, 1, 4, 3), (0, 2, 5, 3), (1, 2, 5, 4)]
    return polyhedron(v, fi, color)


def ring(r, y, n=72):
    return [(r * np.cos(t), y, r * np.sin(t)) for t in np.linspace(0, TAU, n + 1)]


def revolve(profile, color, n=64, meridians=6, rings=()):
    """profile = [(radius, y), ...] কে y অক্ষ ঘিরে ঘোরানো"""
    faces = []
    for (r1, y1), (r2, y2) in zip(profile[:-1], profile[1:]):
        for i in range(n):
            t1, t2 = TAU * i / n, TAU * (i + 1) / n
            quad = []
            for r, y, t in ((r1, y1, t1), (r1, y1, t2), (r2, y2, t2), (r2, y2, t1)):
                p = (r * np.cos(t), y, r * np.sin(t))
                if not quad or np.linalg.norm(np.subtract(p, quad[-1])) > 1e-6:
                    quad.append(p)
            faces.append(quad)
    for r, y in (profile[0], profile[-1]):          # দুই প্রান্তের ঢাকনা
        if r > 1e-6:
            faces.append(ring(r, y, n)[:-1])
    s = Solid(faces, [], color)
    s.meridians = [[(r * np.cos(t), y, r * np.sin(t)) for r, y in profile]
                   for t in np.arange(meridians) * TAU / meridians]
    s.rings = [ring(r, y) for r, y in rings]
    return s


class Round(Solid):
    """cylinder / cone / sphere এর outline + ঘূর্ণন বোঝানোর রেখা"""


def draw_round(s, yaw, wire, fill):
    g = Solid.draw(s, yaw, 0, fill)
    if wire <= 0.001:
        return g
    light = interpolate_color(s.color, ManimColor("#0B1033"), 0.28)
    for line3, is_ring in [(m, False) for m in s.meridians] + [(c, True) for c in s.rings]:
        run, front_run = [], None
        runs = []
        for a, b in zip(line3[:-1], line3[1:]):
            mid = (np.array(a) + np.array(b)) / 2
            radial = np.array([mid[0], 0, mid[2]])
            radial = radial / (np.linalg.norm(radial) + 1e-9)
            f = s.view_normal(radial, yaw)[2] > -0.02
            if f != front_run and run:
                runs.append((run, front_run))
                run = []
            if not run:
                run = [pt(a, yaw)]
            run.append(pt(b, yaw))
            front_run = f
        runs.append((run, front_run))
        for pts, f in runs:
            line = VMobject().set_points_as_corners(pts)
            line.pointwise_become_partial(line.copy(), 0, wire)
            if is_ring:
                if f:
                    line.set_stroke(light, 2.6, 0.9)
                else:
                    line.set_stroke(light, 1.8, 0.30)
            elif f:
                line.set_stroke(light, 1.4, 0.40 if fill > 0.5 else 0.9)
            else:
                line.set_stroke(light, 1.0, 0.25 * (1 - fill))
            g.add(line)
    return g


# ─────────────────────────── SCENE ───────────────────────────
class VolumeFormulas(Scene):

    # ---------- সাধারণ জিনিস ----------
    def until(self, t):
        """timeline ঠিক রাখতে নির্দিষ্ট সময় পর্যন্ত অপেক্ষা"""
        left = t - self.renderer.time
        if left > 1 / config.frame_rate:
            self.wait(left)

    def blob(self, color, pos, r, op=0.07):
        return VGroup(*[Circle(radius=r * k, stroke_width=0).set_fill(color, op / 9)
                        for k in np.linspace(0.3, 1, 9)]).move_to(pos)

    def background(self):
        bg = Rectangle(width=config.frame_width, height=config.frame_height, stroke_width=0)
        bg.set_fill(color="#FFFFFF", opacity=1)
        bg.set_sheen_direction(UR)
        dots = VGroup(*[Dot((float(x), float(y), 0.0), radius=0.014, color="#C3CAEE")
                        for x in np.arange(-6.8, 7.0, 0.8) for y in np.arange(-3.6, 3.8, 0.8)])
        dots.set_opacity(0.55)
        blobs = VGroup(self.blob("#3D7BFF", [-6.3, 3.6, 0], 3.6),
                       self.blob("#A24BFF", [6.6, -3.3, 0], 3.8),
                       self.blob("#FF4FA3", [6.8, 3.9, 0], 2.6, 0.05))
        self.add(bg, blobs, dots)

    def glow(self, color):
        return VGroup(*[Circle(radius=r, stroke_width=0).set_fill(color, 0.02)
                        for r in np.linspace(0.7, 2.7, 14)]).move_to(CENTER)

    def panel(self, w, h, color, pos, fill=0.97, fc="#FFFFFF"):
        box_ = RoundedRectangle(width=w, height=h, corner_radius=0.22)
        box_.set_fill(fc, fill).set_stroke(color, 3).move_to(pos)
        halo = VGroup(*[box_.copy().set_fill(opacity=0).set_stroke(color, wd, op)
                        for wd, op in ((16, 0.07), (9, 0.14))])
        shadow = box_.copy().set_stroke(width=0).set_fill("#1B2460", 0.07).shift(DOWN * 0.09)
        return VGroup(shadow, halo, box_)

    def pill(self, name, pos, size=40):
        letter = var(name, size)
        letter.move_to(pos)
        back = RoundedRectangle(width=max(letter.width + 0.22, 0.44),
                                height=letter.height + 0.2, corner_radius=0.12)
        back.set_fill("#FFFFFF", 0.97).set_stroke(COL[name], 1.8).move_to(pos)
        return VGroup(back, letter)

    # ---------- dimension ----------
    def arrow(self, p, q, color):
        u = (q - p) / np.linalg.norm(q - p)
        n = np.array([-u[1], u[0], 0])
        g = VGroup(Line(p + u * 0.1, q - u * 0.1, color=color, stroke_width=4.5))
        for tip, s in ((p, 1), (q, -1)):
            g.add(Polygon(tip, tip + s * u * 0.2 + n * 0.085, tip + s * u * 0.2 - n * 0.085,
                          stroke_width=0, fill_color=color, fill_opacity=1))
        return g

    def dim(self, name, a, b, direction, off=0.34, gap=0.34):
        """a-b প্রান্তের বাইরে direction দিকে dimension arrow"""
        d = np.array(direction, float)
        d = d / np.linalg.norm(d)
        p, q = a + d * off, b + d * off
        ext = VGroup(*[DashedLine(s + d * 0.05, e + d * 0.1, dash_length=0.07,
                                  color=COL[name], stroke_width=2) for s, e in ((a, p), (b, q))])
        lab = self.pill(name, (p + q) / 2 + d * gap)
        return {"name": name, "lines": ext, "arrow": self.arrow(p, q, COL[name]), "label": lab}

    def side_height(self, name, y_low, y_high, x_edge, anchor_low, anchor_high):
        """ডান পাশে খাড়া height dimension"""
        x = x_edge + 0.42
        p, q = np.array([x, y_low, 0]), np.array([x, y_high, 0])
        ext = VGroup(*[DashedLine(a, e + RIGHT * 0.1, dash_length=0.07,
                                  color=COL[name], stroke_width=2)
                       for a, e in ((anchor_low, p), (anchor_high, q))])
        lab = self.pill(name, (p + q) / 2 + RIGHT * 0.38)
        return {"name": name, "lines": ext, "arrow": self.arrow(p, q, COL[name]), "label": lab}

    def inner(self, name, a, b, label_dir, gap=0.28, dashed=False, label=True):
        """ভেতরের রেখা: radius বা altitude"""
        d = np.array(label_dir, float)
        d = d / np.linalg.norm(d)
        under = Line(a, b, color="#FFFFFF", stroke_width=10)
        if dashed:
            line = DashedLine(a, b, color=COL[name], stroke_width=5, dash_length=0.12)
        else:
            line = Line(a, b, color=COL[name], stroke_width=5)
        dots = VGroup(Dot(a, 0.065, color=WHITE).set_stroke("#12183B", 1.5), Dot(b, 0.065, color=COL[name]))
        lab = self.pill(name, (a + b) / 2 + d * gap, 34) if label else None
        return {"name": name, "lines": VGroup(under), "arrow": VGroup(line, dots), "label": lab}

    def show_dim(self, d, rt):
        anims = [Create(d["lines"]), GrowFromCenter(d["arrow"])]
        if d["label"] is not None:
            anims.append(FadeIn(d["label"], scale=1.8))
        self.play(*anims, run_time=rt, rate_func=smooth)

    # ---------- প্রতিটা shape এর data ----------
    def shapes(self):
        S = []
        Y = lambda y: CENTER + UP * y

        # 1. Cube ------------------------------------------------
        def cube_dims(yw):
            e = 1.25
            P = lambda x, y, z: pt((x, y, z), yw)
            right = P(e, -e, -e)[0]
            return [
                self.dim("a", P(-e, -e, e), P(e, -e, e), (-0.25, -1, 0)),
                self.dim("a", P(e, -e, e), P(e, -e, -e), (0.75, -0.65, 0)),
                self.side_height("a", P(e, -e, -e)[1], P(e, e, -e)[1], right,
                                 P(e, -e, -e), P(e, e, -e)),
            ]
        S.append(dict(
            title="Cube", color="#1E88FF", solid=box(2.5, 2.5, 2.5, "#1E88FF"), yaw=-30,
            dims=cube_dims,
            formula=["V", "=", ("pow", "a", "3")],
            where=[("V", "Volume"), ("a", "Side length")]))

        # 2. Cuboid ----------------------------------------------
        def cuboid_dims(yw):
            P = lambda x, y, z: pt((x, y, z), yw)
            x, y, z = 1.65, 0.95, 1.05
            return [
                self.dim("l", P(-x, -y, z), P(x, -y, z), (-0.25, -1, 0)),
                self.dim("b", P(x, -y, z), P(x, -y, -z), (0.75, -0.65, 0)),
                self.side_height("h", P(x, -y, -z)[1], P(x, y, -z)[1], P(x, -y, -z)[0],
                                 P(x, -y, -z), P(x, y, -z)),
            ]
        S.append(dict(
            title="Rectangular Cuboid", color="#22C55E", solid=box(3.3, 1.9, 2.1, "#22C55E"),
            yaw=-28, dims=cuboid_dims,
            formula=["V", "=", "l", "b", "h"],
            where=[("V", "Volume"), ("l", "Length"), ("b", "Breadth"), ("h", "Height")]))

        # 3. Cylinder --------------------------------------------
        def cyl_dims(yw):
            R, y = 1.45, 1.4
            c = pt((0, y, 0), 0)
            lo, hi = pt((0, -y, 0), 0), c
            return [
                self.inner("r", c, c + RIGHT * R, UP, gap=0.23),
                self.side_height("h", lo[1], hi[1], CENTER[0] + R,
                                 lo + RIGHT * R, hi + RIGHT * R),
            ]
        S.append(dict(
            title="Cylinder", color="#A63CF0",
            solid=revolve([(1.45, -1.4), (1.45, 1.4)], "#A63CF0", meridians=8,
                          rings=[(1.45, 1.4), (1.45, -1.4)]),
            yaw=0, dims=cyl_dims,
            formula=["V", "=", "π", ("pow", "r", "2"), "h"],
            where=[("V", "Volume"), ("r", "Radius of base"), ("h", "Height")]))

        # 4. Sphere ----------------------------------------------
        def sphere_prof(a0, a1, R, n=34):
            return [(R * np.cos(a), R * np.sin(a)) for a in np.linspace(a0, a1, n + 1)]

        def sph_dims(yw):
            R = 1.85
            end = pt((R * np.cos(0.5), 0, R * np.sin(0.5)), 0)
            return [self.inner("r", CENTER.copy(), end, (0.35, 1, 0), gap=0.34)]
        pr = sphere_prof(-PI / 2, PI / 2, 1.85)
        pr[0], pr[-1] = (0, -1.85), (0, 1.85)
        S.append(dict(
            title="Sphere", color="#FF8A00",
            solid=revolve(pr, "#FF8A00", n=72, meridians=6, rings=[(1.85, 0)]),
            yaw=0, dims=sph_dims,
            formula=["V", "=", ("frac", "4", "3"), "π", ("pow", "r", "3")],
            where=[("V", "Volume"), ("r", "Radius")]))

        # 5. Cone ------------------------------------------------
        def cone_dims(yw):
            R, y = 1.6, 1.6
            base, apex = pt((0, -y, 0), 0), pt((0, y, 0), 0)
            axis = self.inner("h", base, apex, LEFT, dashed=True, label=False)
            side = self.side_height("h", base[1], apex[1], CENTER[0] + R,
                                    base + RIGHT * R, apex)
            return [self.inner("r", base, base + RIGHT * R, DOWN, gap=0.25), axis, side]
        S.append(dict(
            title="Cone", color="#06C7CC",
            solid=revolve([(1.6, -1.6), (0, 1.6)], "#06C7CC", meridians=8, rings=[(1.6, -1.6)]),
            yaw=0, dims=cone_dims,
            formula=["V", "=", ("frac", "1", "3"), "π", ("pow", "r", "2"), "h"],
            where=[("V", "Volume"), ("r", "Radius of base"), ("h", "Height")]))

        # 6 & 7. Pyramids ----------------------------------------
        def pyr_dims(x, y, z, n1, n2):
            def f(yw):
                P = lambda a, b, c: pt((a, b, c), yw)
                base, apex = P(0, -y, 0), P(0, y, 0)
                return [
                    self.dim(n1, P(-x, -y, z), P(x, -y, z), (-0.25, -1, 0)),
                    self.dim(n2, P(x, -y, z), P(x, -y, -z), (0.8, -0.6, 0)),
                    self.inner("h", base, apex, LEFT, dashed=True, label=False),
                    self.side_height("h", base[1], apex[1],
                                     max(P(x, -y, -z)[0], P(x, -y, z)[0]), base, apex),
                ]
            return f
        S.append(dict(
            title="Square Pyramid", color="#FF2E93", solid=pyramid(2.7, 3.0, 2.7, "#FF2E93"),
            yaw=-28, dims=pyr_dims(1.35, 1.5, 1.35, "a", "a"),
            formula=["V", "=", ("frac", "1", "3"), ("pow", "a", "2"), "h"],
            where=[("V", "Volume"), ("a", "Side length of base"), ("h", "Height")]))
        S.append(dict(
            title="Rectangular Pyramid", color="#7ED321", solid=pyramid(3.4, 3.0, 2.0, "#7ED321"),
            yaw=-28, dims=pyr_dims(1.7, 1.5, 1.0, "l", "b"),
            formula=["V", "=", ("frac", "1", "3"), "l", "b", "h"],
            where=[("V", "Volume"), ("l", "Length of base"),
                   ("b", "Breadth of base"), ("h", "Height")]))

        # 8. Hemisphere ------------------------------------------
        def hemi_dims(yw):
            R, y = 2.0, 0.85
            c = pt((0, y, 0), 0)
            return [self.inner("r", c, c + RIGHT * R, UP, gap=0.28)]
        hp = [(2.0 * np.cos(a), 0.85 + 2.0 * np.sin(a)) for a in np.linspace(-PI / 2, 0, 20)]
        hp[0] = (0, -1.15)
        S.append(dict(
            title="Hemisphere", color="#00A8FF",
            solid=revolve(hp, "#00A8FF", n=72, meridians=8, rings=[(2.0, 0.85)]),
            yaw=0, dims=hemi_dims,
            formula=["V", "=", ("frac", "2", "3"), "π", ("pow", "r", "3")],
            where=[("V", "Volume"), ("r", "Radius")]))

        # 9. Triangular prism ------------------------------------
        def prism_dims(yw):
            P = lambda a, b, c: pt((a, b, c), yw)
            x, y, z = 1.7, 1.05, 1.15
            return [
                self.dim("b", P(-x, -y, -z), P(-x, -y, z), (-0.55, -0.85, 0)),
                self.dim("l", P(-x, -y, z), P(x, -y, z), (0.55, -0.85, 0)),
                self.inner("h", P(-x, -y, 0), P(-x, y, 0), RIGHT, gap=0.25, dashed=True),
            ]
        S.append(dict(
            title="Triangular Prism", color="#E8368F", solid=prism(3.4, 2.1, 2.3, "#E8368F"),
            yaw=52, dims=prism_dims,
            formula=["V", "=", ("frac", "1", "2"), "b", "h", "l"],
            where=[("V", "Volume"), ("b", "Base of triangle"),
                   ("h", "Height of triangle"), ("l", "Length of prism")]))

        # 10. Frustum --------------------------------------------
        def frus_dims(yw):
            R, r, y = 1.85, 1.0, 1.3
            lo, hi = pt((0, -y, 0), 0), pt((0, y, 0), 0)
            return [
                self.inner("r", hi, hi + RIGHT * r, UP, gap=0.23),
                self.inner("R", lo, lo + RIGHT * R, UP, gap=0.3),
                self.side_height("h", lo[1], hi[1], CENTER[0] + R,
                                 lo + RIGHT * R, hi + RIGHT * r),
            ]
        S.append(dict(
            title="Frustum of a Cone", color="#E6A400",
            solid=revolve([(1.85, -1.3), (1.0, 1.3)], "#E6A400", meridians=8,
                          rings=[(1.0, 1.3), (1.85, -1.3)]),
            yaw=0, dims=frus_dims,
            formula=["V", "=", ("frac", "1", "3"), "π", "h", "(", ("pow", "R", "2"), "+",
                     "R", "r", "+", ("pow", "r", "2"), ")"],
            where=[("V", "Volume"), ("R", "Radius of larger base"),
                   ("r", "Radius of smaller base"), ("h", "Height")]))
        return S

    # ---------- একটা shape এর পুরো scene ----------
    def shape_scene(self, index, s, start, length):
        k = 1.0 if length <= 10 else 1.5           # frustum পায় ২০ সেকেন্ড

        def sec(x):                                # সব fps এ সময় একই রাখতে 1/15 এর গুণিতক
            return max(1, round(x * k * 15)) / 15
        color = s["color"]
        solid = s["solid"]
        is_round = hasattr(solid, "meridians")

        # header
        badge = Circle(0.36).set_fill(color, 1).set_stroke(WHITE, 2.5)
        num = txt(str(index), 32, "#FFFFFF").move_to(badge)
        title = txt(s["title"], 46, "#FFFFFF").set_color_by_gradient(*GRAD)
        head = VGroup(VGroup(badge, num), title.move_to(ORIGIN)).arrange(RIGHT, buff=0.3)
        head.move_to(UP * 3.28)
        under = Line(LEFT, RIGHT, color=color, stroke_width=5).set_length(head.width + 0.5)
        under.next_to(head, DOWN, buff=0.18)
        glow = self.glow(color)
        self.play(FadeIn(glow), FadeIn(head, shift=DOWN * 0.3), Create(under), run_time=sec(0.5))

        # build + rotate + (solid) — সব tracker দিয়ে, তাই খুব smooth
        end_yaw = s["yaw"] * DEGREES
        yaw = ValueTracker(end_yaw - TAU)
        wire, fill = ValueTracker(0), ValueTracker(0)

        def render():
            f = fill.get_value() * (1.0 if is_round else 0.95)   # গোল shape এ জোড়ার দাগ থাকে না
            if is_round:
                return draw_round(solid, yaw.get_value(), wire.get_value(), f)
            return solid.draw(yaw.get_value(), wire.get_value(), f)

        body = always_redraw(render)
        self.add(body)
        self.play(wire.animate.set_value(1), run_time=sec(0.8))
        self.play(fill.animate.set_value(1), run_time=sec(0.5))
        self.play(yaw.animate.set_value(end_yaw), run_time=sec(2.2),
                  rate_func=rate_functions.ease_in_out_sine)
        body.clear_updaters()

        # dimensions
        dims = s["dims"](end_yaw)
        rt = sec(min(1.8 / len(dims), 0.8))
        for d in dims:
            self.show_dim(d, rt)

        # formula (variable গুলো figure থেকে উড়ে আসে)
        formula, variables, others = build_formula(s["formula"], 66)
        if formula.width > 5.9:
            formula.scale_to_fit_width(5.9)
        formula.move_to((3.55, 1.45, 0.0))
        frame = self.panel(6.4, 1.9, color, [3.55, 1.45, 0])
        self.play(FadeIn(frame, scale=0.92), run_time=sec(0.3))

        source = {}
        for d in dims:
            if d["label"] is None:
                continue
            source[d["name"]] = d["label"][1]       # পরেরটা (বাইরেরটা) থাকবে
        anims = []
        for name, m in variables:
            glyph = m[0] if len(m) and name != "V" and isinstance(m[0], VGroup) else m
            if name in source:
                anims.append(TransformFromCopy(source[name], glyph, path_arc=-PI / 4))
                if glyph is not m:
                    anims.append(FadeIn(m[1], shift=DOWN * 0.25))
            else:
                anims.append(FadeIn(m, scale=2.2))
        self.play(LaggedStart(*anims, lag_ratio=0.22), FadeIn(others), run_time=sec(1.2))
        self.add(formula)

        # Where, ...
        head_w = txt("Where,", 32, "#5A66B0")
        rows = VGroup()
        for name, meaning in s["where"]:
            sym = var(name, 36)
            eq = txt("=", 32)
            word = txt(meaning, 32)
            sym.shift(RIGHT * (0.18 - sym.get_center()[0]))
            eq.shift(RIGHT * (0.55 - eq.get_left()[0]))
            word.shift(RIGHT * (1.05 - word.get_left()[0]))
            rows.add(VGroup(sym, eq, word))
        for i, row in enumerate(rows):
            row.shift(DOWN * (0.58 * (i + 1)))
        info = VGroup(head_w.shift(RIGHT * (0 - head_w.get_left()[0])), *rows)
        card_h = info.height + 0.55
        info.move_to((3.55, 0.2 - card_h / 2, 0.0))
        card = self.panel(max(4.9, info.width + 0.8), card_h, "#AEB8EC", info.get_center(), fill=1, fc="#F2F4FF")
        self.play(FadeIn(card), FadeIn(head_w), run_time=sec(0.25))
        for row, (name, _) in zip(rows, s["where"]):
            hits = [Indicate(m, scale_factor=1.35, color=COL[name])
                    for n, m in variables if n == name]
            self.play(FadeIn(row, shift=LEFT * 0.35), *hits,
                      run_time=sec(min(1.2 / len(rows), 0.45)))

        self.play(ShowPassingFlash(frame[2].copy().set_fill(opacity=0).set_stroke(COL["V"], 7),
                                   time_width=0.5), run_time=sec(0.5))
        self.until(start + length - 0.5)
        self.progress_to(index)
        everything = [m for m in self.mobjects if m not in self.static]
        self.play(*[FadeOut(m) for m in everything], run_time=0.5)

    # ---------- progress dots ----------
    def make_progress(self, shapes):
        dots = VGroup(*[Dot(radius=0.085, color="#D5DAF0") for _ in shapes]).arrange(RIGHT, buff=0.28)
        dots.move_to(DOWN * 3.65)
        self.progress = dots
        self.colors = [s["color"] for s in shapes]

    def progress_to(self, index):
        self.progress[index - 1].set_color(self.colors[index - 1]).scale(1.25)

    # ---------- title / outro ----------
    def intro(self, shapes):
        t1 = txt("Top 10 Volume Formulas", 66).set_color_by_gradient(*GRAD)
        t1.move_to(UP * 2.2)
        t2 = txt("Build   →   Rotate   →   Measure   →   Formula", 30, "#5A66B0")
        t2.next_to(t1, DOWN, buff=0.45)
        line = Line(LEFT * 3.6, RIGHT * 3.6, stroke_width=6).set_color_by_gradient(*GRAD)
        line.next_to(t2, DOWN, buff=0.35)

        # ১০টা shape এর ছোট রঙিন preview
        minis = VGroup()
        for i, s_ in enumerate(shapes):
            g = (draw_round if hasattr(s_["solid"], "meridians") else None)
            if g:
                m = draw_round(s_["solid"], s_["yaw"] * DEGREES, 1, 1)
            else:
                m = s_["solid"].draw(s_["yaw"] * DEGREES, 1, 1)
            m.scale(1.15 / max(m.width, m.height))
            halo = Circle(radius=0.78, stroke_width=0).set_fill(s_["color"], 0.12)
            item = VGroup(halo, m)
            pos = np.array([-5.94 + 1.32 * i, -1.0, 0])
            halo.move_to(pos)
            m.move_to(pos)
            ph = i * 0.7

            def floaty(mob, dt, ph=ph):
                mob.t = getattr(mob, "t", 0) + dt
                mob.shift(UP * 0.35 * dt * np.cos(2.2 * mob.t + ph))
            item.add_updater(floaty)
            minis.add(item)

        chips = VGroup(*[self.pill(n, ORIGIN, 44) for n in ["V", "a", "l", "b", "h", "r", "R", "π"]])
        chips.arrange(RIGHT, buff=0.42).move_to(DOWN * 2.9)

        self.play(LaggedStart(*[FadeIn(m, shift=UP * 0.3) for m in t1], lag_ratio=0.05),
                  run_time=1.2)
        self.play(FadeIn(t2, shift=UP * 0.25), Create(line), run_time=0.8)
        self.play(LaggedStart(*[FadeIn(m, scale=0.4) for m in minis], lag_ratio=0.12),
                  run_time=1.6)
        self.play(LaggedStart(*[FadeIn(c, shift=UP * 0.4, scale=0.5) for c in chips],
                              lag_ratio=0.12), run_time=1.2)
        self.until(5.4)
        for m in minis:
            m.clear_updaters()
        self.play(FadeOut(VGroup(t1, t2, line, minis, chips), shift=UP * 0.3), run_time=0.6)

    def outro(self, shapes):
        title = txt("10 Volume Formulas", 48).set_color_by_gradient(*GRAD).move_to(UP * 3.25)
        cards = VGroup()
        for i, s in enumerate(shapes):
            f = build_formula(s["formula"], 36)[0]
            if f.width > 6.0:
                f.scale_to_fit_width(6.0)
            pos = np.array([-3.45 if i < 5 else 3.45, 2.1 - 1.28 * (i % 5), 0])
            card = self.panel(6.5, 1.1, s["color"], pos)
            f.move_to(pos)
            cards.add(VGroup(card, f))
        self.play(FadeIn(title), LaggedStart(*[FadeIn(c, scale=0.85) for c in cards],
                                             lag_ratio=0.08),
                  FadeOut(self.progress), run_time=1.5)
        self.until(119.5)
        self.play(FadeOut(title), FadeOut(cards), run_time=0.5)
        self.until(120)

    def construct(self):
        self.background()
        shapes = self.shapes()
        only = os.environ.get("ONLY")
        self.make_progress(shapes)
        if only:                                    # দ্রুত পরীক্ষা
            self.static = list(self.mobjects)
            i = int(only)
            self.shape_scene(i, shapes[i - 1], 0, 20 if i == 10 else 10)
            return

        self.intro(shapes)
        self.add(self.progress)
        self.static = list(self.mobjects)
        start = 6.0
        for i, s in enumerate(shapes, 1):
            length = 20.0 if i == 10 else 10.0
            self.shape_scene(i, s, start, length)
            start += length
            self.until(start)
        self.outro(shapes)
