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
    background: str = "#10131C"
    text: str = "#ECEFF4"
    axis: str = "#9AA3B5"
    grid: str = "#2E3547"         # major grid lines
    grid_minor: str = "#1B2030"   # minor grid lines
    palette: list = field(default_factory=lambda: ["#4FC3F7", "#FFB74D", "#81C784", "#E57373", "#BA68C8"])
    look: str = "flat"            # "flat": unlit, graphic colours | "lit": shaded by the scene lights
    stroke: float = 0.018         # default line radius (world units)
    tex_scale: float = 1.0        # multiplies every Tex height
    font: str = "libertine"       # key of FONTS (chosen house style, option B)
    tip: str = "slim"             # axis/arrow tip style, one of TIPS
    number_size: float = 0.094    # axis numbers height (world units); Axes(number_size=) overrides
    label_size: float = 0.19      # axis labels (x, y, z) height; Axes(label_size=) overrides
    number_italic: bool = True    # italic axis numbers
    number_color: str = "#7D8597" # dimmer than the axis lines; None = same as the axis colour

    @property
    def tex_preamble(self):
        return FONTS.get(self.font, self.font)   # a raw preamble string also works

    def color(self, i):
        return self.palette[i % len(self.palette)]


DEFAULT = Theme()
