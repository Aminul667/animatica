"""Reshape: flat shapes stretch, move and recolour into new places. Here map streets slide and
thin into the lines of a coordinate grid, then the axes grow out of it.

    animatica map_to_grid.py -p
    animatica map_to_grid.py --at 0.5,2.2,4
"""
from animatica import *  # noqa: F403
from animatica.axes import Grid

DEFAULT.update(font="sans", background="#0E1216", bloom=0.9, vignette=1.0, floor=False)

STREET = "#1A2029"
W = DEFAULT.stroke * 0.55 * 2              # a major grid line's width on screen


class MapToGrid(Scene):
    def construct(self):
        self.camera.flat(center=(0, 0), width=12)
        verticals = {-3.3: -3, 0.4: 0, 3.1: 3}           # street x -> the grid line it becomes
        horizontals = {-1.2: -1, 1.5: 2}
        streets = [(strip, x) for x in verticals
                   for strip in [RoundedRect(0.32, 7, STREET, r=0.16, depth=-0.002).move_to((x, -0.002, 0))]]
        streets += [(strip, z) for z in horizontals
                    for strip in [RoundedRect(13, 0.32, STREET, r=0.16, depth=-0.002).move_to((0, -0.002, z))]]
        self.play(*[FadeIn(s) for s, _ in streets], duration=0.6)
        self.wait(0.4)

        ax = Axes(x_range=(-6, 6, 1), y_range=(-3.5, 3.5, 1), tips=False)
        grid = Grid(ax, minor=False)
        moves = [Reshape(s, centre=(verticals[v], 0), size=(W, 7), color=DEFAULT.grid, glow=DEFAULT.grid_glow)
                 for s, v in streets[:3]]
        moves += [Reshape(s, centre=(0, horizontals[v]), size=(12, W), color=DEFAULT.grid, glow=DEFAULT.grid_glow)
                  for s, v in streets[3:]]
        self.play(*moves, duration=1.4)
        self.play(FadeIn(grid), *[FadeOut(s) for s, _ in streets], duration=0.4)
        self.play(Create(ax), duration=1.0)
        self.wait(1)
