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
    """The default is the house look, Whiteboard: marker colours on an off-white board, near-black
    axes and text, a light grey grid, no glow (glow needs a dark background: see GLOW). Curves take green, blue, orange, purple, red in turn
    (green never next to red, so colour-blind viewers can tell neighbours apart)."""
    background: str = "#FAFAF8"
    text: str = "#222222"
    axis: str = "#222222"
    grid: str = "#E6E6E6"         # major grid lines
    grid_minor: str = "#E6E6E6"   # minor grid lines
    # named colours, usable in Tex as \color{orange}{...} / \textcolor{green}{...}
    named: dict = field(default_factory=lambda: {"white": "#FFFFFF", "black": "#222222", "green": "#2E9E5B",
                                                 "blue": "#1F77D0", "orange": "#D96C12", "purple": "#7E57C2",
                                                 "red": "#D64545"})
    # palette[0] is the axes' colour; curves, dots and vectors take the rest in turn (green first)
    palette: list = field(default_factory=lambda: ["#222222", "#2E9E5B", "#1F77D0", "#D96C12", "#7E57C2",
                                                   "#D64545"])
    look: str = "flat"            # "flat": exactly the colours | "glow": self-lit, brighter than white | "lit": shaded
    stroke: float = 0.011         # default line radius (world units)
    tex_scale: float = 1.0        # multiplies every Tex height
    font: str = "libertine"       # key of FONTS (house style, option B)
    tip: str = "slim"             # axis/arrow tip style, one of TIPS
    number_size: float = 0.13     # axis numbers: line height (world units); Axes(number_size=) overrides
    label_size: float = 0.36      # axis labels (x, y, z): line height; Axes(label_size=) overrides
    text_3d: float = 1.8          # ThreeDAxes numbers are this much bigger (3D is seen from further away)
    label_3d: float = 1.15        # ThreeDAxes labels (x, y, z) and point labels: this much bigger
    number_italic: bool = True    # italic axis numbers
    number_color: str = "#222222" # None = same as the axis colour
    # brightness of each kind of line, used by look="glow" (1 = exactly the colour, more = glows)
    axis_glow: float = 3.0
    text_glow: float = 1.15
    grid_glow: float = 0.22
    grid_minor_glow: float = 0.08
    plot_glow: float = 2.4        # graphs (ax.plot)
    plot_stroke: float = 1.5      # graph line radius, times stroke
    surface_glow: float = 0.9     # surface skin (ax.surface); its silhouette glows brighter
    # after-effects (compositor), 0 = off
    bloom: float = 0.0            # glow around everything brighter than white (GLOW: 0.9)
    vignette: float = 1.0         # brightness left in the corners (1 = no vignette; GLOW: 0.55)
    floor: bool = False           # dark glossy floor under ThreeDAxes (reflections)

    @property
    def tex_preamble(self):
        font = FONTS.get(self.font, self.font)   # a raw preamble string also works
        cols = "".join(rf"\definecolor{{{k}}}{{HTML}}{{{v.lstrip('#').upper()}}}" for k, v in self.named.items())
        return font + "\n" + r"\usepackage{xcolor}" + cols

    def __getitem__(self, name):
        """theme["orange"] -> the theme's orange."""
        return self.named[name]

    def color(self, i):
        return self.palette[i % len(self.palette)]

    def update(self, **changes):
        """Change several settings at once, e.g. DEFAULT.update(**GLOW) at the top of a file."""
        for k, v in changes.items():
            if not hasattr(self, k):
                raise AttributeError(f"Theme has no setting {k!r}")
            setattr(self, k, v)
        return self


DEFAULT = Theme()

# the glowing look, for dark backgrounds only: lines brighter than white with a halo, darkened
# corners, glossy floor under 3D axes, white ink, a white grid dimmed by its glow. Accent colours
# stay as they are. On a light background glow only washes the colours out.
GLOW = dict(look="glow", bloom=0.9, vignette=0.55, floor=True, background="#060607", text="#FFFFFF",
            axis="#FFFFFF", number_color="#FFFFFF", grid="#FFFFFF", grid_minor="#FFFFFF")
