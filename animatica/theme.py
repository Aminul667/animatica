"""The visual identity: change it here and every video follows."""
from dataclasses import dataclass, field


def rgba(c, a=1.0):
    """'#RRGGBB' or (r, g, b[, a]) in sRGB -> linear RGBA for Blender."""
    if isinstance(c, (tuple, list)):
        r, g, b = c[:3]
        a = c[3] if len(c) > 3 else a
    else:
        h = c.lstrip("#")
        r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

    def lin(x):
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4

    return (lin(r), lin(g), lin(b), a)


# LaTeX font setups (all verified to compile with MiKTeX + dvisvgm). The maths font is the
# single biggest factor in how "Manim-like" a video looks; Manim uses "computer-modern".
FONTS = {
    "computer-modern": "",
    "euler": r"\usepackage{mathpazo}\usepackage{eulervm}",          # Palatino text + Euler maths
    "libertine": r"\usepackage{libertine}\usepackage[libertine]{newtxmath}",
    "sans": r"\usepackage[sfdefault]{FiraSans}\usepackage{newtxsf}",  # Fira Sans (cmbright is bitmap-only here)
    "arev": r"\usepackage{arev}",
    "fourier": r"\usepackage{fourier}",
    "times": r"\usepackage{newtxtext,newtxmath}",
    "kp": r"\usepackage{kpfonts}",
}

TIPS = ("triangle", "slim", "chevron", "dot", "none")


@dataclass
class Theme:
    """The default is the house look: pure white lines that glow softly on near-black, a dim white
    grid, a dark glossy floor under 3D axes. Theme(look="flat", bloom=0, ...) gives plain graphics."""
    background: str = "#060607"
    text: str = "#FFFFFF"
    axis: str = "#FFFFFF"
    grid: str = "#FFFFFF"         # major grid lines (dimmed by grid_glow)
    grid_minor: str = "#FFFFFF"   # minor grid lines (dimmed by grid_minor_glow)
    palette: list = field(default_factory=lambda: ["#FFFFFF", "#FFD27A", "#8FD3FF", "#FF8F8F", "#A8E6A1"])
    look: str = "glow"            # "glow": self-lit, brighter than white, bloom | "flat": unlit | "lit": shaded
    stroke: float = 0.011         # default line radius (world units)
    tex_scale: float = 1.0        # multiplies every Tex height
    font: str = "libertine"       # key of FONTS (house style, option B)
    tip: str = "slim"             # axis/arrow tip style, one of TIPS
    number_size: float = 0.13     # axis numbers: line height (world units); Axes(number_size=) overrides
    label_size: float = 0.36      # axis labels (x, y, z): line height; Axes(label_size=) overrides
    text_3d: float = 1.8          # ThreeDAxes numbers are this much bigger (3D is seen from further away)
    label_3d: float = 1.15        # ThreeDAxes labels (x, y, z) and point labels: this much bigger
    number_italic: bool = True    # italic axis numbers
    number_color: str = "#FFFFFF" # None = same as the axis colour
    # brightness of each kind of line (look="glow"; 1 = exactly the colour, more = glows)
    axis_glow: float = 3.0
    text_glow: float = 1.15
    grid_glow: float = 0.22
    grid_minor_glow: float = 0.08
    plot_glow: float = 2.4        # graphs (ax.plot)
    plot_stroke: float = 1.5      # graph line radius, times stroke
    surface_glow: float = 0.9     # surface skin (ax.surface); its silhouette glows brighter
    # after-effects (compositor), 0 = off
    bloom: float = 0.9            # glow around everything brighter than white
    vignette: float = 0.55        # brightness left in the corners (1 = no vignette)
    floor: bool = True            # dark glossy floor under ThreeDAxes (reflections)

    @property
    def tex_preamble(self):
        return FONTS.get(self.font, self.font)   # a raw preamble string also works

    def color(self, i):
        return self.palette[i % len(self.palette)]


DEFAULT = Theme()
