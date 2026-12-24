"""Safari Rally 1988: the Mt. Suswa Road in the Rift Valley of Kenya, on the slope of the volcano, 1570 to 1585 m. The rally of 31 March to 4 April passed Suswa; which roads it took there is not known. Real: the course of the road, the heights, the mountains around, scrub and bare ground (land cover of 2020).
Eastwards is `there` in the game. Tracks that join are left out."""
import os
import numpy as np
DEM = os.environ.get("DEM", "/tmp/dem.npz"); VIEW = os.environ.get("VIEW", "/tmp/view.npz"); ORIGIN = -1.0743, 36.4334
FROM, SMOOTH, PROFILE, START_Z = 58.0, (6, 5, 4), 5.0, 7.0
TIERS, CLIMB, CRESTS, EVEN = True, (-.11, .11), (1, 3), 3.0                              # one leg only, but the profile of core.py
HALF, CROWN, RUT, DITCH, WASH = 3.0, .035, .050, .25, .55                                      # 6 m of murram and volcanic ash
SUN = dict(azimuth=78.0, elevation=44.0, power=4.2, color=(1.0, .94, .83)); HAZE = .24        # true north; ten in the morning at the beginning of April
GRID, DRY = 1024.0, 1.0
FINE, GROUND = (.6, 1.0), (.2, .3)
ZENITH, HORIZON, SEEN = (.200, .400, .84), (.98, 1.12, 1.24), (.155, .240, .415)
EYE = 800.0, 230.0                                                                            # where on the road the horizon is seen from
WOOD, ROCK, HILLS = "savanna", (.150, .125, .105), ((.150, .128, .066), (.074, .076, .040))        # dry grass and thorn bush
BLOCKS = [(-1, 9999, -999, 999, "open")]                                                       # bare ground and shrub in the land cover of 2020
OPEN = [(-1, 30), (1385, 1412), (1470, 1512), (1590, 1610)]
ARROWS, STACKS = [], []
# © OpenStreetMap contributors, by way of Overture Maps; metres east and north of ORIGIN, eastwards
A = [(-813.8, 203.8), (-697.4, 153.7), (-157.8, -56.7), (12.7, 3.8), (22.1, 8.6), (67.8, 102.6), (116.3, 188.1), (152.8, 282.4), (151.6, 360.8), (159.8, 383.4), (186.0, 413.3), (200.6, 441.3), (199.4, 471.9), (208.1, 524.1), (232.7, 559.1), (249.3, 610.6), (269.3, 791.8), (269.3, 814.0)]


def line(): return np.array(A, float)
