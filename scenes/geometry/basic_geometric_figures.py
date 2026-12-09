"""Basic Geometric Figures: 0D -> 1D -> 2D -> 3D (Manim Community Edition).

4K render (3840x2160, 60 FPS):
    manim -pqk basic_geometric_figures.py BasicGeometricFigures

Fast preview while editing:
    manim -pql basic_geometric_figures.py BasicGeometricFigures
"""

from __future__ import annotations

import math
import textwrap

import manimpango
import numpy as np
from manim import *

# The only font used in the whole video.
FONT = "Cambria Math"

BG = "#F5F7FB"
INK = "#101828"
MUTED = "#475467"
CARD_BORDER = "#DCE3EC"
CARD_WHITE = "#FFFFFF"

config.background_color = BG

# Layout (the frame is 14.22 x 8 units)
CIRCLE_CENTER = np.array([0.0, 0.80, 0.0])
CIRCLE_RADIUS = 1.55
FIGURE_RADIUS = CIRCLE_RADIUS * 0.80   # every figure stays inside this radius
NAME_Y = -1.17
UNDERLINE_Y = -1.66
DESCRIPTION_Y = -2.34
PROGRESS_Y = -3.60
FOOTER_Y = -3.82

SOLIDS = {"cube", "prism", "pyramid", "cone", "cylinder", "sphere"}


def make_section(dimension, title, tagline, accent, items):
    keys = ("name", "kind", "color", "description")
    return {
        "dimension": dimension,
        "title": title,
        "tagline": tagline,
        "accent": accent,
        "items": [dict(zip(keys, item)) for item in items],
    }


SECTIONS = [
    make_section(
        "0D", "POINT GEOMETRY",
        "A point marks a position — it has no dimensions.", "#F15B5A",
        [
            ("Point", "point", "#F15B5A",
             "A precise location in space. It has no length, width, or height."),
        ],
    ),
    make_section(
        "1D", "LINEAR ELEMENTS",
        "One-dimensional figures extend along a straight path.", "#2563EB",
        [
            ("Line", "line", "#2563EB",
             "A straight path that extends forever in both directions."),
            ("Ray", "ray", "#F97316",
             "Part of a line with one endpoint; it extends forever in one direction."),
            ("Line Segment", "segment", "#0F9D8A",
             "A part of a line bounded by two endpoints."),
        ],
    ),
    make_section(
        "2D", "PLANE GEOMETRY & CURVES",
        "Explore relationships, angles, polygons, and plane curves.", "#7C3AED",
        [
            ("Parallel Lines", "parallel", "#22C55E",
             "Coplanar lines that remain the same distance apart and never meet."),
            ("Perpendicular Lines", "perpendicular", "#0EA5E9",
             "Two lines that intersect to form a right angle of exactly 90°."),
            ("Angle", "angle", "#A16207",
             "A figure formed by two rays that share a common endpoint, called the vertex."),
            ("Acute Angle", "acute", "#EAB308",
             "An angle greater than 0° and less than 90°."),
            ("Right Angle", "right_angle", "#06B6D4",
             "An angle that measures exactly 90°."),
            ("Obtuse Angle", "obtuse", "#8B5CF6",
             "An angle greater than 90° and less than 180°."),
            ("Straight Angle", "straight", "#EC4899",
             "An angle that measures exactly 180° and forms a straight line."),
            ("Reflex Angle", "reflex", "#14B8A6",
             "An angle greater than 180° and less than 360°."),
            ("Full Angle", "full_angle", "#FB923C",
             "One complete turn around a point, measuring exactly 360°."),
            ("Triangle", "triangle", "#38BDF8",
             "A polygon with 3 sides, 3 angles, and 3 vertices."),
            ("Quadrilateral", "quadrilateral", "#A78BFA",
             "A polygon with 4 sides and 4 vertices."),
            ("Pentagon", "pentagon", "#34D399",
             "A polygon with 5 sides and 5 vertices."),
            ("Hexagon", "hexagon", "#FACC15",
             "A polygon with 6 sides and 6 vertices."),
            ("Heptagon", "heptagon", "#F472B6",
             "A polygon with 7 sides and 7 vertices."),
            ("Octagon", "octagon", "#818CF8",
             "A polygon with 8 sides and 8 vertices."),
            ("Circle", "circle", "#C084FC",
             "A plane curve whose points are all equally distant from its center."),
            ("Ellipse", "ellipse", "#60A5FA",
             "A closed oval curve; the sum of distances to its two foci is constant."),
            ("Parabola", "parabola", "#10B981",
             "A U-shaped curve whose points are equally distant from a focus and a directrix."),
            ("Hyperbola", "hyperbola", "#F43F5E",
             "A curve with two separate branches, defined by a constant difference of distances to two foci."),
            ("Spiral", "spiral", "#A3E635",
             "A curve that winds around a center while moving farther away (or closer)."),
        ],
    ),
    make_section(
        "3D", "SOLID GEOMETRY",
        "Three-dimensional solids have length, width, and height.", "#0F9D8A",
        [
            ("Cube", "cube", "#F87171",
             "A solid with 6 equal square faces, 12 edges, and 8 vertices."),
            ("Prism", "prism", "#B45309",
             "A solid with two congruent, parallel polygonal bases and flat side faces."),
            ("Pyramid", "pyramid", "#D946EF",
             "A solid with a polygonal base and triangular faces that meet at one vertex."),
            ("Cone", "cone", "#7C3AED",
             "A solid with a circular base that narrows to a single vertex."),
            ("Cylinder", "cylinder", "#64748B",
             "A solid with two parallel, congruent circular bases and one curved surface."),
            ("Sphere", "sphere", "#4DABF7",
             "A solid whose surface points are all equally distant from its center."),
        ],
    ),
]


def label(text, size, color=INK, bold=False):
    """Single-line text in Cambria Math.

    Text is built large and scaled down for clean letter spacing. Cambria Math
    has no bold face, so bold is made with a thin outline of the same color.
    """
    mob = Text(text, font=FONT, font_size=48, color=color, disable_ligatures=True)
    mob.scale(size / 48)
    if bold:
        mob.set_stroke(color, width=size * 0.025)
    return mob


# ----------------------------------------------------------------------
# 3D solids, projected by hand so that colors, layering and size are exact
# ----------------------------------------------------------------------
def ring(radius, y, n):
    return [
        np.array([radius * math.cos(TAU * i / n), y, radius * math.sin(TAU * i / n)])
        for i in range(n)
    ]


def solid_faces(kind):
    """Faces (lists of vertices) of a convex solid centred on the origin."""
    if kind == "cube":
        v = [np.array([x, y, z]) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        order = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
                 (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        return [[v[i] for i in face] for face in order]

    if kind == "prism":  # triangular prism
        tri = [(0.0, 1.0), (-1.05, -0.8), (1.05, -0.8)]
        front = [np.array([x, y, 1.15]) for x, y in tri]
        back = [np.array([x, y, -1.15]) for x, y in tri]
        sides = [
            [front[i], front[(i + 1) % 3], back[(i + 1) % 3], back[i]]
            for i in range(3)
        ]
        return [front, back] + sides

    if kind == "pyramid":
        base = [np.array([x, -0.9, z]) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        apex = np.array([0.0, 1.3, 0.0])
        return [base] + [[base[i], base[(i + 1) % 4], apex] for i in range(4)]

    n = 48
    if kind == "cone":
        base = ring(1.0, -0.9, n)
        apex = np.array([0.0, 1.3, 0.0])
        return [base] + [[base[i], base[(i + 1) % n], apex] for i in range(n)]

    if kind == "cylinder":
        low, high = ring(1.0, -1.05, n), ring(1.0, 1.05, n)
        sides = [
            [low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]] for i in range(n)
        ]
        return [low, high] + sides

    # sphere
    rows, cols = 16, 32
    bands = [
        ring(math.cos(lat), math.sin(lat), cols)
        for lat in np.linspace(-PI / 2, PI / 2, rows + 1)
    ]
    return [
        [bands[r][c], bands[r][(c + 1) % cols],
         bands[r + 1][(c + 1) % cols], bands[r + 1][c]]
        for r in range(rows)
        for c in range(cols)
    ]


def make_solid(kind, color, spin=0.0):
    """One view of a solid, turned by `spin` radians about its vertical axis."""
    faces = solid_faces(kind)
    # Scaled by the 3D radius, so it never leaves the circle while rotating.
    scale = FIGURE_RADIUS / max(np.linalg.norm(p) for f in faces for p in f)
    matrix = rotation_matrix(22 * DEGREES, RIGHT) @ rotation_matrix(spin - 32 * DEGREES, UP)
    light = np.array([-0.45, 0.65, 0.62])
    light = light / np.linalg.norm(light)
    base = ManimColor(color)
    curved = kind in {"cone", "cylinder", "sphere"}

    drawn = []
    for face in faces:
        local_center = sum(face) / len(face)
        normal = np.zeros(3)
        for i in range(len(face)):  # Newell's method, safe at the sphere's poles
            normal += np.cross(face[i], face[(i + 1) % len(face)])
        if np.dot(normal, local_center) < 0:
            normal = -normal
        normal = matrix @ (normal / max(np.linalg.norm(normal), 1e-9))

        points = [CIRCLE_CENTER + scale * (matrix @ p) for p in face]
        shade = float(np.dot(normal, light))
        if shade >= 0.5:
            tone = interpolate_color(base, WHITE, (shade - 0.5) * 0.5)
        else:
            tone = interpolate_color(base, BLACK, min((0.5 - shade) * 0.4, 0.45))

        visible = normal[2] > 0
        edge = tone if curved else interpolate_color(base, BLACK, 0.35)
        poly = VMobject()
        poly.set_points_as_corners(points + [points[0]])
        poly.set_fill(tone, opacity=1 if visible else 0)
        poly.set_stroke(
            edge,
            width=0.8 if curved else 3,
            opacity=1 if visible else 0,
        )
        depth = (matrix @ local_center)[2]
        drawn.append((visible, depth, poly))

    drawn.sort(key=lambda entry: (entry[0], entry[1]))
    group = VGroup(*[entry[2] for entry in drawn])

    if kind == "sphere":
        # A white meridian that shows the rotation.
        steps = 72
        circle = [
            matrix @ (1.003 * np.array([0.0, math.sin(a), math.cos(a)]))
            for a in np.linspace(0, TAU, steps + 1)
        ]
        for a, b in zip(circle[:-1], circle[1:]):
            segment = Line(
                CIRCLE_CENTER + scale * a, CIRCLE_CENTER + scale * b,
                color=WHITE, stroke_width=3,
            )
            segment.set_stroke(opacity=1 if a[2] + b[2] > 0 else 0)
            group.add(segment)

    return group


# ----------------------------------------------------------------------
# 0D, 1D and 2D figures
# ----------------------------------------------------------------------
def make_angle(theta, color, right_angle=False):
    origin = ORIGIN
    arm = 1.85
    tips = [RIGHT * arm, arm * np.array([math.cos(theta), math.sin(theta), 0])]
    group = VGroup(*[
        Arrow(origin, tip, buff=0, color=color, stroke_width=8, tip_length=0.22)
        for tip in tips
    ])
    if right_angle:
        marker = Square(side_length=0.36, color=color, stroke_width=7)
        marker.move_to(RIGHT * 0.18 + UP * 0.18)
        group.add(marker)
    else:
        group.add(Arc(radius=0.55, start_angle=0, angle=theta,
                      color=color, stroke_width=7))
    group.add(Dot(origin, radius=0.09, color=color))
    return group


def make_flat_figure(kind, color):
    if kind == "point":
        return Dot(ORIGIN, radius=0.17, color=color)

    if kind == "line":
        return DoubleArrow(LEFT * 2, RIGHT * 2, buff=0, color=color,
                           stroke_width=10, tip_length=0.23)

    if kind == "ray":
        return VGroup(
            Arrow(LEFT * 1.85, RIGHT * 2, buff=0, color=color,
                  stroke_width=10, tip_length=0.25),
            Dot(LEFT * 1.85, radius=0.11, color=color),
        )

    if kind == "segment":
        return VGroup(
            Line(LEFT * 1.9, RIGHT * 1.9, color=color, stroke_width=10),
            Dot(LEFT * 1.9, radius=0.13, color=color),
            Dot(RIGHT * 1.9, radius=0.13, color=color),
        )

    if kind == "parallel":
        return VGroup(*[
            DoubleArrow(LEFT * 2 + shift, RIGHT * 2 + shift, buff=0, color=color,
                        stroke_width=8, tip_length=0.20)
            for shift in (UP * 0.55, DOWN * 0.55)
        ])

    if kind == "perpendicular":
        marker = Square(side_length=0.38, color=color, stroke_width=7)
        marker.move_to(RIGHT * 0.19 + UP * 0.19)
        return VGroup(
            Line(LEFT * 1.8, RIGHT * 1.8, color=color, stroke_width=9),
            Line(DOWN * 1.8, UP * 1.8, color=color, stroke_width=9),
            marker,
        )

    angles = {"angle": 65, "acute": 40, "right_angle": 90,
              "obtuse": 128, "straight": 180, "reflex": 232}
    if kind in angles:
        return make_angle(angles[kind] * DEGREES, color, kind == "right_angle")

    if kind == "full_angle":
        turn = Arc(radius=0.9, start_angle=0, angle=TAU - 0.45,
                   color=color, stroke_width=8)
        turn.add_tip(tip_length=0.22, tip_width=0.22)
        return VGroup(
            turn,
            Arrow(ORIGIN, RIGHT * 1.75, buff=0, color=color,
                  stroke_width=8, tip_length=0.22),
            Dot(ORIGIN, radius=0.09, color=color),
        )

    sides = {"triangle": 3, "pentagon": 5, "hexagon": 6,
             "heptagon": 7, "octagon": 8}
    if kind in sides:
        polygon = RegularPolygon(n=sides[kind], start_angle=PI / 2,
                                 color=color, stroke_width=9)
        polygon.set_fill(color, opacity=0.28)
        return polygon

    if kind == "quadrilateral":
        polygon = Polygon(
            [-1.55, -0.90, 0], [1.35, -0.90, 0],
            [1.70, 0.90, 0], [-1.20, 0.90, 0],
            color=color, stroke_width=9,
        )
        polygon.set_fill(color, opacity=0.30)
        return polygon

    if kind == "circle":
        circle = Circle(radius=1.38, color=color, stroke_width=10)
        circle.set_fill(color, opacity=0.20)
        return VGroup(
            circle,
            Line(ORIGIN, RIGHT * 1.38, color=color, stroke_width=6),
            Dot(ORIGIN, radius=0.09, color=color),
        )

    if kind == "ellipse":
        ellipse = Ellipse(width=3.75, height=2.35, color=color, stroke_width=10)
        ellipse.set_fill(color, opacity=0.22)
        return ellipse

    if kind == "parabola":
        return ParametricFunction(
            lambda t: np.array([0.78 * t, 0.50 * t ** 2 - 0.55, 0]),
            t_range=[-2.0, 2.0], color=color, stroke_width=11,
        )

    if kind == "hyperbola":
        return VGroup(*[
            ParametricFunction(
                lambda t, s=sign: np.array(
                    [s * 0.66 * math.sqrt(1 + (t / 0.66) ** 2), t, 0]
                ),
                t_range=[-1.25, 1.25], color=color, stroke_width=10,
            )
            for sign in (-1, 1)
        ])

    if kind == "spiral":
        return ParametricFunction(
            lambda t: np.array([0.125 * t * math.cos(t), 0.125 * t * math.sin(t), 0]),
            t_range=[0, 5 * PI], color=color, stroke_width=10,
        )

    raise ValueError(f"Unknown figure kind: {kind}")


def make_figure(item):
    """A figure placed inside the circle."""
    kind, color = item["kind"], item["color"]
    if kind in SOLIDS:
        return make_solid(kind, color)

    figure = make_flat_figure(kind, color)
    figure.move_to(ORIGIN)
    if kind != "point":
        radius = max(np.linalg.norm(p) for p in figure.get_all_points())
        figure.scale(FIGURE_RADIUS / radius, about_point=ORIGIN)
    return figure.shift(CIRCLE_CENTER)


class BasicGeometricFigures(Scene):
    def construct(self):
        if FONT not in manimpango.list_fonts():
            raise RuntimeError(f"The font '{FONT}' is not installed on this computer.")

        self.camera.background_color = BG
        total = sum(len(section["items"]) for section in SECTIONS)
        index = 0

        self.play_intro()
        static_ui = self.make_static_ui()
        on_screen = []

        for section in SECTIONS:
            divider = self.make_section_divider(section)
            if on_screen:
                self.play(*[FadeOut(m) for m in on_screen], run_time=0.7)
            self.play(FadeIn(divider, shift=UP * 0.2), run_time=0.8)
            self.wait(0.9)
            self.play(FadeOut(divider, shift=UP * 0.2), run_time=0.6)

            section_label = label(
                f'{section["dimension"]}  |  {section["title"]}', 24, bold=True
            ).move_to(UP * 2.83)

            for position, item in enumerate(section["items"]):
                index += 1
                figure = make_figure(item)
                caption = self.make_caption(item, index, total)
                end_x = -5.35 + 10.7 * index / total
                bar = Line([-5.35, PROGRESS_Y, 0], [end_x, PROGRESS_Y, 0],
                           color=item["color"], stroke_width=7)

                if position == 0:
                    halo = Circle(radius=CIRCLE_RADIUS).move_to(CIRCLE_CENTER)
                    halo.set_stroke(item["color"], width=4, opacity=0.4)
                    self.play(
                        FadeIn(static_ui), FadeIn(section_label),
                        Create(halo), FadeIn(figure, scale=0.7),
                        FadeIn(caption, shift=UP * 0.12), FadeIn(bar),
                        run_time=1.0,
                    )
                else:
                    previous = section["items"][position - 1]
                    self.play(FadeOut(old_caption, shift=DOWN * 0.08), run_time=0.35)
                    if item["kind"] in SOLIDS or previous["kind"] in SOLIDS:
                        change = [FadeOut(old_figure, scale=0.7),
                                  FadeIn(figure, scale=0.7)]
                    else:
                        change = [ReplacementTransform(old_figure, figure)]
                    self.play(
                        *change,
                        halo.animate.set_stroke(color=item["color"]),
                        ReplacementTransform(old_bar, bar),
                        FadeIn(caption, shift=UP * 0.12),
                        run_time=1.0,
                        rate_func=smooth,
                    )

                if item["kind"] in SOLIDS:
                    self.play(
                        UpdateFromAlphaFunc(
                            figure,
                            lambda mob, alpha, it=item: mob.become(
                                make_solid(it["kind"], it["color"], alpha * TAU)
                            ),
                        ),
                        run_time=3.2,
                        rate_func=smooth,
                    )
                    self.wait(0.8)
                else:
                    self.wait(1.8)

                old_figure, old_caption, old_bar = figure, caption, bar

            on_screen = [section_label, halo, old_figure, old_caption, old_bar]

        outro = self.make_outro()
        self.play(*[FadeOut(m) for m in on_screen], FadeOut(static_ui), run_time=0.8)
        self.play(FadeIn(outro, shift=UP * 0.12), run_time=0.8)
        self.wait(2)
        self.play(FadeOut(outro), run_time=0.8)

    # ------------------------------------------------------------------
    def play_intro(self):
        title = label("BASIC GEOMETRIC FIGURES", 62, bold=True).move_to(UP * 0.55)
        subtitle = label("A VISUAL JOURNEY FROM 0D TO 3D", 29).move_to(DOWN * 0.45)
        line = Line(LEFT * 2.25, RIGHT * 2.25, color="#2563EB", stroke_width=7)
        line.move_to(DOWN * 1.05)
        dots = VGroup(*[
            Dot([x, 1.95, 0], radius=0.09, color=color)
            for x, color in zip(
                (-2.9, -1.95, 1.95, 2.9),
                ("#F15B5A", "#22C55E", "#8B5CF6", "#FACC15"),
            )
        ])
        self.play(Write(title), FadeIn(subtitle, shift=UP * 0.15),
                  Create(line), FadeIn(dots, scale=0.7), run_time=1.8)
        self.wait(1.2)
        self.play(FadeOut(VGroup(title, subtitle, line, dots)), run_time=0.7)

    def make_section_divider(self, section):
        dimension = label(section["dimension"], 140, section["accent"], bold=True)
        dimension.move_to(UP * 1.05)
        title = label(section["title"], 43, bold=True).next_to(dimension, DOWN, buff=0.3)
        line = Line(LEFT * 1.65, RIGHT * 1.65, color=section["accent"], stroke_width=7)
        line.next_to(title, DOWN, buff=0.32)
        tagline = label(section["tagline"], 27).next_to(line, DOWN, buff=0.32)
        return VGroup(dimension, title, line, tagline)

    def make_static_ui(self):
        header = label("BASIC GEOMETRIC FIGURES", 38, bold=True).move_to(UP * 3.55)
        rule = Line([-5.75, 3.18, 0], [5.75, 3.18, 0],
                    color=CARD_BORDER, stroke_width=2)
        card = RoundedRectangle(
            width=12.35, height=5.85, corner_radius=0.2,
            stroke_color=CARD_BORDER, stroke_width=1.5,
            fill_color=CARD_WHITE, fill_opacity=1,
        ).move_to(DOWN * 0.42)
        track = Line([-5.35, PROGRESS_Y, 0], [5.35, PROGRESS_Y, 0],
                     color="#E4E9F0", stroke_width=7)
        footer = label("GEOMETRY  |  VISUAL LEARNING SERIES", 17, MUTED)
        footer.move_to([-3.8, FOOTER_Y, 0])
        return VGroup(header, rule, card, track, footer)

    def make_caption(self, item, index, total):
        name = label(item["name"], 44, bold=True).move_to(UP * NAME_Y)
        underline = Line(LEFT * 0.72, RIGHT * 0.72, color=item["color"], stroke_width=6)
        underline.move_to(UP * UNDERLINE_Y)

        rows = textwrap.wrap(item["description"], width=62)
        description = VGroup()
        for number, row in enumerate(rows):
            line = label(row, 27)
            if line.width > 11:
                line.scale_to_fit_width(11)
            offset = (number - (len(rows) - 1) / 2) * 0.46
            line.move_to(UP * (DESCRIPTION_Y - offset))
            description.add(line)

        counter = label(f"{index:02d} / {total:02d}", 18).move_to([5.0, FOOTER_Y, 0])
        return VGroup(name, underline, description, counter)

    def make_outro(self):
        title = label("FROM A POINT TO A SPHERE", 54, bold=True).move_to(UP * 0.45)
        subtitle = label("0D  •  1D  •  2D  •  3D", 35).move_to(DOWN * 0.5)
        line = Line(LEFT * 2, RIGHT * 2, color="#7C3AED", stroke_width=7)
        line.move_to(DOWN * 1.15)
        return VGroup(title, subtitle, line)
