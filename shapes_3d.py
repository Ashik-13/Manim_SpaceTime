from manim import *
import numpy as np
import os

# =========================================================
# RENDER SETTINGS
#   Final render  :  manim -qh shapes_3d.py Shapes2DTo3DSolid   (4K / 60fps)
#   Quick preview :  SHAPES_PREVIEW=1 manim -ql shapes_3d.py Shapes2DTo3DSolid
# =========================================================
PREVIEW = os.environ.get("SHAPES_PREVIEW") == "1"
if PREVIEW:
    config.pixel_width = 1280
    config.pixel_height = 720
    config.frame_rate = 30
else:
    config.pixel_width = 3840
    config.pixel_height = 2160
    config.frame_rate = 60

# =========================================================
# GLOBAL STYLES
# =========================================================
FONT_NAME = "Cambria Math"

BG_COLOR = "#F1F1F1"
TITLE_COLOR = "#2B2B2B"
SUBTITLE_COLOR = "#5A5A5A"
PANEL_FILL = "#FFFFFF"
PANEL_STROKE = "#D4D4D4"
ARROW_COLOR = "#666666"
EDGE_COLOR = "#000000"

SQUARE_COLOR = "#FF6F00"
TRIANGLE_COLOR = "#00D400"
CIRCLE_COLOR = "#F5C400"
RECTANGLE_COLOR = "#1A33FF"
OVAL_COLOR = "#D600A9"
RHOMBUS_COLOR = "#B300FF"
PARALLELOGRAM_COLOR = "#1E6DF0"
PENTAGON_COLOR = "#D000FF"
HEXAGON_COLOR = "#6B6BF4"

# Final camera orientation of the 3D solid (radians)
FINAL_YAW = -0.62     # negative -> right side face becomes visible
FINAL_PITCH = 0.42    # positive -> top face becomes visible


# =========================================================
# COLOUR / LIGHTING HELPERS
# =========================================================
def to_rgb(color):
    return np.array(ManimColor(color).to_rgb(), dtype=float)


def rgb_to_hex(rgb):
    rgb = np.clip(rgb, 0, 1)
    return "#%02X%02X%02X" % tuple(int(round(v * 255)) for v in rgb)


def darken(color, amount=0.25):
    return rgb_to_hex(to_rgb(color) * (1 - amount))


# Light comes from the upper-left, in front of the object (camera space).
LIGHT = np.array([-0.40, 0.55, 0.75])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
LZ = LIGHT[2]


def shade(base_rgb, d):
    """
    Flat/Lambert shading calibrated so that a face looking straight at the
    camera (d == LZ) has EXACTLY the base colour -> the 2D shape and the
    front face of the 3D solid match perfectly at the start of the morph.
    """
    d = np.asarray(d, dtype=float)
    hi = np.clip((d - LZ) / (1 - LZ), 0, 1)[..., None]
    lo = np.clip((LZ - d) / (LZ + 1), 0, 1)[..., None]
    out = base_rgb + (1 - base_rgb) * 0.38 * hi
    out = out * (1 - 0.62 * lo)
    return np.clip(out, 0, 1)


def rot_matrix(yaw, pitch):
    cy, sy = np.cos(yaw), np.sin(yaw)
    cx, sx = np.cos(pitch), np.sin(pitch)
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    return rx @ ry


# =========================================================
# GEOMETRY BUILDERS (all solids are convex -> back-face culling is exact,
# so every visible face is fully opaque and no depth sorting is needed)
# =========================================================
def prism_faces(outline, depth):
    """Faces (vertices, outward normal) of a prism extruded along z."""
    h = depth / 2.0
    outline = [np.array(p, dtype=float) for p in outline]
    # make the outline counter-clockwise so side normals always point outward
    area = sum(outline[i][0] * outline[(i + 1) % len(outline)][1]
               - outline[(i + 1) % len(outline)][0] * outline[i][1]
               for i in range(len(outline)))
    if area < 0:
        outline = outline[::-1]
    n = len(outline)
    front = [np.array([p[0], p[1], h]) for p in outline]
    back = [np.array([p[0], p[1], -h]) for p in outline]

    faces = [
        (np.array(front), np.array([0.0, 0.0, 1.0])),
        (np.array(back[::-1]), np.array([0.0, 0.0, -1.0])),
    ]
    for i in range(n):
        j = (i + 1) % n
        edge = np.array(outline[j]) - np.array(outline[i])
        normal = np.array([edge[1], -edge[0], 0.0])
        normal /= np.linalg.norm(normal)
        quad = np.array([front[i], back[i], back[j], front[j]])
        faces.append((quad, normal))
    return faces


# Unit-sphere grid for ellipsoids / spheres (poles along the y axis)
NU, NV = 104, 60
_TH = np.linspace(0, np.pi, NV + 1)
_PH = np.linspace(0, TAU, NU + 1)
UNIT_GRID = np.stack(
    [
        np.outer(np.sin(_TH), np.cos(_PH)),
        np.outer(np.cos(_TH), np.ones_like(_PH)),
        np.outer(np.sin(_TH), np.sin(_PH)),
    ],
    axis=-1,
)
_thm = (_TH[:-1] + _TH[1:]) / 2
_phm = (_PH[:-1] + _PH[1:]) / 2
UNIT_CENTER = np.stack(
    [
        np.outer(np.sin(_thm), np.cos(_phm)),
        np.outer(np.cos(_thm), np.ones_like(_phm)),
        np.outer(np.sin(_thm), np.sin(_phm)),
    ],
    axis=-1,
)


def scale_spec(spec, k):
    if spec["kind"] == "prism":
        return {"kind": "prism",
                "outline": [np.array(p) * k for p in spec["outline"]],
                "depth": spec["depth"] * k}
    return {"kind": "ellipsoid", "axes": tuple(a * k for a in spec["axes"])}


def solid_extent(spec):
    """Max half-width / half-height of the solid over the whole spin."""
    hw = hh = 0.0
    for yaw in np.linspace(0, TAU, 73):
        R = rot_matrix(yaw, FINAL_PITCH)
        if spec["kind"] == "prism":
            h = spec["depth"] / 2
            v = np.array([[p[0], p[1], z] for p in spec["outline"] for z in (h, -h)])
            pr = v @ R.T
            hw = max(hw, np.abs(pr[:, 0]).max())
            hh = max(hh, np.abs(pr[:, 1]).max())
        else:
            A = (R @ np.diag(spec["axes"]))[:2, :]
            sig = A @ A.T
            hw = max(hw, np.sqrt(sig[0, 0]))
            hh = max(hh, np.sqrt(sig[1, 1]))
    return hw, hh


def build_solid(spec, base_rgb, t, yaw, pitch, center):
    """
    Build the 3D solid for the current animation state.
        t     : 0 -> flat 2D shape, 1 -> full 3D depth
        yaw   : rotation around vertical axis
        pitch : tilt toward the camera
    """
    R = rot_matrix(yaw, pitch)
    center = np.array(center, dtype=float)
    group = VGroup()

    def to_scene(v):
        return np.array([v[0], v[1], 0.0]) + center

    if spec["kind"] == "prism":
        faces = prism_faces(spec["outline"], spec["depth"] * t)
        for verts, normal in faces:
            nr = R @ normal
            if nr[2] <= 1e-3:          # back-facing -> hidden
                continue
            vr = verts @ R.T
            color = rgb_to_hex(shade(base_rgb, float(nr @ LIGHT)))
            poly = Polygon(*[to_scene(v) for v in vr])
            poly.set_fill(color, opacity=1.0)
            poly.set_stroke(EDGE_COLOR, width=2.3, opacity=1.0)
            group.add(poly)

    else:  # ellipsoid / sphere
        a, b, c0 = spec["axes"]
        c = max(c0 * t, 0.03)
        axes = np.array([a, b, c])

        verts = (UNIT_GRID * axes) @ R.T                  # (NV+1, NU+1, 3)
        normals = UNIT_CENTER / axes
        normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
        normals = normals @ R.T                           # (NV, NU, 3)
        colors = shade(base_rgb, normals @ LIGHT)

        for i in range(NV):
            for j in range(NU):
                if normals[i, j, 2] <= 1e-3:
                    continue
                quad = [verts[i, j], verts[i, j + 1], verts[i + 1, j + 1], verts[i + 1, j]]
                hexc = rgb_to_hex(colors[i, j])
                poly = Polygon(*[to_scene(v) for v in quad])
                poly.set_fill(hexc, opacity=1.0)
                # same-colour hairline stroke hides anti-aliasing seams
                poly.set_stroke(hexc, width=1.0, opacity=1.0)
                group.add(poly)

        # Crisp silhouette outline (projection of an ellipsoid is an ellipse)
        M = R @ np.diag(axes)
        A = M[:2, :]
        sigma = A @ A.T + 1e-9 * np.eye(2)
        L = np.linalg.cholesky(sigma)
        ang = np.linspace(0, TAU, 160, endpoint=False)
        pts = (L @ np.stack([np.cos(ang), np.sin(ang)])).T
        outline = Polygon(*[to_scene([p[0], p[1]]) for p in pts])
        outline.set_fill(opacity=0)
        outline.set_stroke(EDGE_COLOR, width=2.3, opacity=1.0)
        group.add(outline)

    return group


# =========================================================
# UI HELPERS
# =========================================================
def make_panel(width=5.1, height=4.5):
    panel = RoundedRectangle(corner_radius=0.2, width=width, height=height)
    panel.set_fill(PANEL_FILL, opacity=0.95)
    panel.set_stroke(PANEL_STROKE, width=2)
    return panel


def make_text(txt, size=44, color=TITLE_COLOR, weight=BOLD):
    return Text(txt, font=FONT_NAME, font_size=size, color=color, weight=weight)


def centered(points):
    pts = np.array(points, dtype=float)
    mid = (pts.min(axis=0) + pts.max(axis=0)) / 2
    return [p - mid for p in pts]


def regular_polygon_points(n, radius, start_deg):
    return [
        np.array([radius * np.cos(np.radians(start_deg + k * 360 / n)),
                  radius * np.sin(np.radians(start_deg + k * 360 / n)), 0.0])
        for k in range(n)
    ]


# =========================================================
# MAIN SCENE
# =========================================================
class Shapes2DTo3DSolid(Scene):
    def construct(self):
        self.camera.background_color = BG_COLOR
        self.show_intro()

        shapes = self.get_shapes()
        only = os.environ.get("SHAPES_ONLY")
        if only:
            shapes = [shapes[int(i)] for i in only.split(",")]

        total = len(shapes)
        for i, data in enumerate(shapes, start=1):
            self.show_shape_page(i, total, data)

        self.show_outro()

    # -----------------------------------------------------
    # INTRO / OUTRO
    # -----------------------------------------------------
    def show_intro(self):
        title = make_text("Geometric Shapes", size=72, color="#8A00B8")
        subtitle = make_text("2D to 3D Transformation", size=34, color=SUBTITLE_COLOR, weight=MEDIUM)
        subtitle.next_to(title, DOWN, buff=0.25)
        line = Line(LEFT * 2.8, RIGHT * 2.8, color="#B0B0B0", stroke_width=3)
        line.next_to(subtitle, DOWN, buff=0.4)
        group = VGroup(title, subtitle, line).move_to(ORIGIN)

        self.play(FadeIn(title, shift=UP * 0.3), run_time=1.2)
        self.play(FadeIn(subtitle, shift=UP * 0.2), Create(line), run_time=1.0)
        self.wait(1.2)
        self.play(FadeOut(group), run_time=0.8)

    def show_outro(self):
        title = make_text("All Shapes Completed", size=58)
        subtitle = make_text("2D shapes become solid 3D forms", size=30, color=SUBTITLE_COLOR, weight=MEDIUM)
        subtitle.next_to(title, DOWN, buff=0.3)
        self.play(FadeIn(title, shift=UP * 0.2), run_time=1.0)
        self.play(FadeIn(subtitle, shift=UP * 0.2), run_time=1.0)
        self.wait(2.0)

    # -----------------------------------------------------
    # PAGE TEMPLATE
    # -----------------------------------------------------
    def show_shape_page(self, index, total, data):
        name2d, name3d = data["name2d"], data["name3d"]
        color = data["color"]
        base_rgb = to_rgb(color)
        text_color = darken(color, 0.12)

        page_counter = make_text(f"{index:02d} / {total:02d}", size=26, color=SUBTITLE_COLOR, weight=MEDIUM)
        page_counter.to_corner(UR).shift(LEFT * 0.3 + DOWN * 0.2)

        page_title = make_text(f"{name2d} (2D)  →  {name3d} (3D)", size=46, color=text_color)
        if page_title.width > 10.2:
            page_title.scale_to_fit_width(10.2)
        page_title.to_edge(UP, buff=0.3)

        page_subtitle = make_text(f"{name2d} transforms into {name3d}", size=22,
                                  color=SUBTITLE_COLOR, weight=MEDIUM)
        if page_subtitle.width > 10.2:
            page_subtitle.scale_to_fit_width(10.2)
        page_subtitle.next_to(page_title, DOWN, buff=0.08)

        left_panel, right_panel = make_panel(), make_panel()
        left_panel.move_to(LEFT * 3.7 + DOWN * 0.45)
        right_panel.move_to(RIGHT * 3.7 + DOWN * 0.45)

        left_tag = make_text("2D", size=24, color=SUBTITLE_COLOR)
        right_tag = make_text("3D", size=24, color=SUBTITLE_COLOR)
        left_tag.next_to(left_panel, UP, buff=0.15)
        right_tag.next_to(right_panel, UP, buff=0.15)

        arrow = Arrow(
            left_panel.get_right() + RIGHT * 0.15,
            right_panel.get_left() + LEFT * 0.15,
            buff=0.1, color=ARROW_COLOR, stroke_width=5,
            max_tip_length_to_length_ratio=0.12,
        )

        # ---- 2D shape ------------------------------------------------
        shape_2d = data["make_2d"]()
        shape_2d.set_fill(color, opacity=1)
        shape_2d.set_stroke(EDGE_COLOR, width=2.3)
        # Auto-fit: shrink shape + solid together so nothing overlaps labels/panel
        hw, hh = solid_extent(data["spec"])
        k = min(1.0, 2.15 / hw, 1.45 / hh)
        shape_2d.scale(k)
        shape_2d.move_to(left_panel.get_center() + UP * 0.3)

        label_2d = make_text(f"{name2d} (2D)", size=32, color=text_color)
        if label_2d.width > 4.5:
            label_2d.scale_to_fit_width(4.5)
        label_2d.move_to(left_panel.get_bottom() + UP * 0.45)

        # ---- 3D solid ------------------------------------------------
        center_r = right_panel.get_center() + UP * 0.3
        spec = scale_spec(data["spec"], k)

        t_tr, yaw_tr, pitch_tr = ValueTracker(0), ValueTracker(0), ValueTracker(0)

        def make_solid():
            return build_solid(spec, base_rgb, t_tr.get_value(), yaw_tr.get_value(),
                               pitch_tr.get_value(), center_r)

        solid = always_redraw(make_solid)

        shadow = Ellipse(width=2.8, height=0.34)
        shadow.set_fill("#000000", opacity=0.11)
        shadow.set_stroke(width=0)
        shadow.move_to(right_panel.get_center() + DOWN * 1.35)
        shadow.set_z_index(-1)

        label_3d = make_text(f"{name3d} (3D)", size=32, color=text_color)
        if label_3d.width > 4.5:
            label_3d.scale_to_fit_width(4.5)
        label_3d.move_to(right_panel.get_bottom() + UP * 0.45)

        # ---- Animations ---------------------------------------------
        self.play(
            FadeIn(page_counter),
            FadeIn(page_title, shift=UP * 0.15),
            FadeIn(page_subtitle, shift=UP * 0.1),
            run_time=0.8,
        )
        self.play(
            FadeIn(left_panel, scale=0.98), FadeIn(right_panel, scale=0.98),
            FadeIn(left_tag), FadeIn(right_tag), GrowArrow(arrow),
            run_time=0.9,
        )
        self.play(DrawBorderThenFill(shape_2d), FadeIn(label_2d, shift=UP * 0.08), run_time=1.0)
        self.wait(0.4)

        # 2D copy travels to the 3D panel
        flat = shape_2d.copy().move_to(center_r)
        self.play(TransformFromCopy(shape_2d, flat), run_time=1.0)
        self.remove(flat)
        self.add(solid)          # at t = 0 it is pixel-identical to `flat`
        self.wait(0.15)

        # Extrude + rotate into view (always fully opaque, fully solid)
        self.play(
            t_tr.animate.set_value(1),
            yaw_tr.animate.set_value(FINAL_YAW),
            pitch_tr.animate.set_value(FINAL_PITCH),
            FadeIn(shadow),
            FadeIn(label_3d, shift=UP * 0.08),
            run_time=2.0,
            rate_func=smooth,
        )

        # Slow turntable spin so every face can be seen
        if spec["kind"] == "prism" or data.get("spin", True):
            self.play(
                yaw_tr.animate.set_value(FINAL_YAW - TAU),
                run_time=4.0,
                rate_func=smooth,
            )
        else:
            self.wait(1.2)
        self.wait(0.6)

        # Freeze the solid before fading (always_redraw would reset opacity)
        solid.clear_updaters()
        everything = VGroup(
            page_counter, page_title, page_subtitle,
            left_panel, right_panel, left_tag, right_tag, arrow,
            shape_2d, label_2d, shadow, solid, label_3d,
        )
        self.play(FadeOut(everything), run_time=0.75)

    # -----------------------------------------------------
    # SHAPE DEFINITIONS (9 shapes, correct 3D names)
    # -----------------------------------------------------
    def poly_shape(self, pts):
        pts = centered(pts)
        return pts, (lambda: Polygon(*pts))

    def prism_entry(self, name2d, name3d, color, pts, depth):
        outline, maker = self.poly_shape(pts)
        return {
            "name2d": name2d, "name3d": name3d, "color": color,
            "make_2d": maker,
            "spec": {"kind": "prism", "outline": outline, "depth": depth},
        }

    def get_shapes(self):
        s = 1.1
        square = self.prism_entry(
            "Square", "Cube", SQUARE_COLOR,
            [[-s, -s, 0], [s, -s, 0], [s, s, 0], [-s, s, 0]], depth=2 * s)

        triangle = self.prism_entry(
            "Triangle", "Triangular Prism", TRIANGLE_COLOR,
            [[-1.5, -1.1, 0], [1.5, -1.1, 0], [0, 1.4, 0]], depth=1.8)

        circle = {
            "name2d": "Circle", "name3d": "Sphere", "color": CIRCLE_COLOR,
            "make_2d": lambda: Circle(radius=1.3),
            "spec": {"kind": "ellipsoid", "axes": (1.3, 1.3, 1.3)},
            "spin": False,
        }

        rectangle = self.prism_entry(
            "Rectangle", "Rectangular Prism", RECTANGLE_COLOR,
            [[-1.5, -0.9, 0], [1.5, -0.9, 0], [1.5, 0.9, 0], [-1.5, 0.9, 0]], depth=1.5)

        oval = {
            "name2d": "Oval", "name3d": "Ellipsoid", "color": OVAL_COLOR,
            "make_2d": lambda: Ellipse(width=3.0, height=1.9),
            "spec": {"kind": "ellipsoid", "axes": (1.5, 0.95, 0.85)},
        }

        rhombus = self.prism_entry(
            "Rhombus", "Rhombic Prism", RHOMBUS_COLOR,
            [[0, 1.5, 0], [1.0, 0, 0], [0, -1.5, 0], [-1.0, 0, 0]], depth=1.5)

        parallelogram = self.prism_entry(
            "Parallelogram", "Parallelepiped", PARALLELOGRAM_COLOR,
            [[-1.7, -0.95, 0], [1.0, -0.95, 0], [1.7, 0.95, 0], [-1.0, 0.95, 0]], depth=1.5)

        pentagon = self.prism_entry(
            "Pentagon", "Pentagonal Prism", PENTAGON_COLOR,
            regular_polygon_points(5, 1.4, 90), depth=1.6)

        hexagon = self.prism_entry(
            "Hexagon", "Hexagonal Prism", HEXAGON_COLOR,
            regular_polygon_points(6, 1.4, 0), depth=1.6)

        return [square, triangle, circle, rectangle, oval,
                rhombus, parallelogram, pentagon, hexagon]
