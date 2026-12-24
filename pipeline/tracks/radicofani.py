"""Rallye Sanremo 1988: a white road below Radicofani in the south of Tuscany, from the ridge down towards the Via Cassia, 680 to 545 m. Stage Radicofani (SS26 and SS33, 9.57 km) of 12 October has the name of the village; whether it used this very road is not known. Real: the course of the road, the heights, where wood, scrub and fields lie (land cover of 2020).
Westwards and down is `there` in the game. Farms and tracks that join are left out."""
import os
import numpy as np
DEM = os.environ.get("DEM", "/tmp/dem.npz"); VIEW = os.environ.get("VIEW", "/tmp/view.npz"); ORIGIN = 42.8956, 11.7455
FROM, SMOOTH, PROFILE, START_Z = 58.0, (6, 5, 4), 5.0, 7.0
TIERS, CLIMB, CRESTS, EVEN = True, (-.11, .11), (1, 3), 3.0                              # one leg only, but the profile of core.py
HALF, CROWN, RUT, DITCH, WASH = 2.7, .040, .030, .35, .25                                      # 5.4 m of pale gravel
SUN = dict(azimuth=215.0, elevation=32.0, power=4.1, color=(1.0, .91, .77)); HAZE = .26        # true north; an afternoon in October, the hour is not known
GRID, DRY = 1024.0, 1.0
FINE, GROUND = (.6, 1.0), (.2, .3)
ZENITH, HORIZON, SEEN = (.200, .400, .84), (1.00, 1.12, 1.22), (.155, .240, .415)
EYE = 800.0, 230.0                                                                            # where on the road the horizon is seen from
ROOTED = .30          # shrubs begin at the ground, see settle.py
WOOD, ROCK, HILLS = "crete", (.250, .225, .180), ((.150, .128, .074), (.058, .056, .032))          # stubble and clay with dark woods
BLOCKS = [(230, 720, 0, 999, "wood"), (490, 690, -999, 0, "wood"), (880, 1165, 0, 999, "wood"), (890, 1170, -45, 0, "wood"), (1190, 1500, -999, 0, "open"), (1315, 9999, 0, 999, "open"), (-1, 9999, -999, 999, "scrub")]
OPEN = [(-1, 30), (1385, 1412), (1470, 1512), (1590, 1610)]
ARROWS, STACKS = [], []
# © OpenStreetMap contributors, by way of Overture Maps; metres east and north of ORIGIN, downhill
A = [(741.2, 240.3), (728.1, 231.6), (719.9, 222.6), (676.1, 142.8), (633.7, 55.5), (604.1, 43.5), (548.0, 32.0), (458.4, 36.1), (395.7, 21.0), (282.4, -6.3), (186.8, -24.4), (71.5, -27.9), (49.6, -28.7), (8.0, -4.4), (-7.9, -3.3), (-59.9, -21.9), (-106.4, -20.0), (-205.0, -58.0), (-261.4, -93.0), (-430.9, -133.2), (-466.2, -143.3), (-471.4, -146.1), (-499.9, -190.4), (-525.4, -257.4), (-528.8, -286.7), (-532.8, -321.9), (-533.3, -341.4), (-525.7, -411.1), (-526.9, -454.0), (-534.5, -490.5), (-562.1, -513.2)]


def line(): return np.array(A, float)
