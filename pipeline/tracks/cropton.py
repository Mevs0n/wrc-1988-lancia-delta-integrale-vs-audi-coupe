"""RAC Rally 1988: a stage after the forest roads of Cropton, North Yorkshire (SS49, 24 November 1988, first car 10:11). Real: the course of the road, the heights, the direction of the sun. Shortened to the length that the game knows; the junction is rounded and two gentle bends lie in the last straight."""
import os
import numpy as np
from core import fillet
DEM = os.environ.get("DEM", "/tmp/dem.npz"); VIEW = os.environ.get("VIEW", "/tmp/view.npz"); ORIGIN = 54.32, -.84                             # latitude and longitude of the local metres below
FROM, SMOOTH, PROFILE, START_Z = 58.0, (9, 7, 5), 12.0, 7.0
HALF, CROWN, RUT, DITCH = 2.35, .030, .045, .55                                               # 3.2 m between the outer wheels, 4.7 m of gravel with the shoulders
BENDS = 1235.0, 1600.0
WASH = .15                                                                                    # graded once a year, waves stand only where the cars brake
EDGE = dict(verge=1.0, trees=6.9, thick=.75, skirts=.22)                                       # bracken, gorse and bramble right up to the verge, bare trunks behind (compared with a photograph: glen.py)
FAR_WOOD = 5.0, .42, .6                                                                         # a wooded hill behind the plantation: height in degrees, haze, light
FAR_LAND = dict(SEEN=(.34, .50, .82), EYE=(420.0, 230.0), WOOD="moors", AIR=.32, ROCK=(.20, .20, .19), HILLS=((.060, .058, .048), (.038, .040, .036)))          # for the horizon only (far.py): plantations and moor, by eye
SUN = dict(azimuth=152.0, elevation=12.0, power=3.9, color=(1.0, .80, .58)); HAZE = .30          # true north, at 10:11 on that day; power = light on a plate that faces the sun
FINE, GROUND = (.6, 1.25), (.2, .4)                                                             # texels of the sun volume and of the map on the ground, across and along the light
# forest road from Spiers House down the valley side, square junction, then the road along the edge of the moor (© OpenStreetMap contributors, by way of Overture Maps)
A = [(618, 1645), (629, 1615), (658, 1557), (674, 1517), (684, 1480), (686, 1467), (689, 1428), (688, 1381), (681, 1323), (674, 1311), (636, 1275), (625, 1266), (604, 1241), (574, 1217), (540, 1193), (508, 1171), (489, 1152), (472, 1128)]
B = [(579, 1051), (646, 1068), (748, 1120), (782, 1144), (810, 1172), (835, 1223), (868, 1293), (914, 1396), (931, 1451), (943, 1499), (949, 1530), (964, 1612)]


def line():
    a, b = np.array(A, float), np.array(B, float); u = np.array([14.0, -30.0]); u /= np.hypot(*u); e = np.array([14.0, 82.0]); e /= np.hypot(*e)
    P = np.concatenate([a[:1] - u * 70, a[:1] - u * 30, a[1:], [(436, 1040)], b, b[-1:] + e * 45, b[-1:] + e * 190]); P = fillet(P, len(A) + 1, 25.0)
    # the last half of a kilometre is nearly straight in the forest: two gentle bends more, 5 m to either side
    l = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; s = np.arange(0, l[-1], 4.0); Q = np.stack([np.interp(s, l, P[:, k]) for k in (0, 1)], 1); g = np.gradient(Q, axis=0); g /= np.hypot(*g.T)[:, None]; a, b = BENDS; u = np.clip((s - a) / (b - a), 0, 1)
    return Q + np.stack([g[:, 1], -g[:, 0]], 1) * (5.2 * np.sin(u * 4 * np.pi) * np.sin(u * np.pi))[:, None]


# compartments of the forest: from s, to s, from d, to d, what stands there; the first that fits counts, the last one is the rest. Right (+d) is downhill on the way up, uphill after the hairpin.
ROWS = .62                                                                                     # direction of the planting rows, radians
BLOCKS = [(330, 610, 9, 78, "felled"), (215, 330, -70, -8, "young"), (850, 1075, 8.5, 82, "felled"), (820, 1090, -95, 95, "pine"), (1150, 1330, 8.5, 60, "felled"), (1385, 1530, 8, 60, "young"), (1330, 1480, -62, -8, "young"), (640, 790, -40, -8, "young"), (-1, 9999, -999, 999, "spruce")]
# warning arrows on the outside of the bends: s, d, way as the driver sees it (-1 left, +1 right), 1 = for the stage driven the other way round; the road has no other signs. test/arrows.test.ts compares them with the road
ARROWS = [(318, -3.0, 1, 0), (636, 3.0, -1, 0), (690, 3.15, -1, 0), (704, 3.2, -1, 0), (1062, 3.0, -1, 0), (1120, 3.0, 1, 1), (754, 3.0, 1, 1), (716, 3.2, 1, 1), (700, 3.15, 1, 1), (380, -3.0, -1, 1)]
STACKS = [(352, 8.6), (358, 8.6), (1172, 11.0)]                                                # timber beside the clear-felled ground
