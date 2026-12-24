"""Rallye de Portugal 1988: a gravel track in the hills of Lameirinha, north-east of Fafe, 630 to 740 m. Real: the course of the track, the heights, the bare hills with scrub, the mountains around. Not known: whether the stage of 1988 used just this track; it lies in the area whose name the stage has.
Shortened to the length that the game knows; tracks that join are left out. Uphill, southwards, is `there` in the game."""
import os
import numpy as np
DEM = os.environ.get("DEM", "/tmp/dem.npz"); VIEW = os.environ.get("VIEW", "/tmp/view.npz"); ORIGIN = 41.484, -8.069
FROM, SMOOTH, PROFILE, START_Z = 58.0, (4, 3.5, 3), 30.0, 7.0
FIT, EVEN, TIERS, CLIMB, CRESTS = 100.0, 7.0, True, (-.10, .12), (6, 5)                        # one leg only, but the profile and the smooth hillside of core.py
HALF, CROWN, RUT, DITCH, WIDE, WASH = 2.9, .022, .050, .22, .05, .6                            # 5.8 m of sandy gravel from granite
SUN = dict(azimuth=140.0, elevation=33.0, power=4.0, color=(1.0, .91, .78)); HAZE = .24        # true north; a morning at the beginning of March, the hour of the stage is not known
GRID, DRY = 1024.0, 1.0
FINE, GROUND = (.6, 1.0), (.2, .3)
ZENITH, HORIZON, SEEN = (.200, .400, .85), (.97, 1.12, 1.25), (.155, .240, .415)
EYE = 1000.0, 230.0                                                                           # where on the road the mountains are seen from, and how near they begin
AIR = 1.9                                                                                     # a clear day after rain: the far ridges keep their colour
ROOTED = .30          # shrubs begin at the ground, see settle.py
UNEVEN = .38          # sizes of the pines
WOOD, ROCK, HILLS = "mato", (.215, .205, .190), ((.088, .086, .046), (.050, .058, .032))         # scrub and granite; the hills are green and brown
BLOCKS = [(-1, 9999, -999, 999, "open")]                                                       # shrub in the land cover of 2020
OPEN = [(-1, 30), (1385, 1412), (1470, 1512), (1590, 1610)]
ARROWS, STACKS = [], []
# © OpenStreetMap contributors, by way of Overture Maps; metres east and north of ORIGIN, uphill
A = [(-579.6, 1484.6), (-576.2, 1468.7), (-569.0, 1447.7), (-562.1, 1438.4), (-555.5, 1434.7), (-541.6, 1430.5), (-526.5, 1428.6), (-511.3, 1428.3), (-500.4, 1430.3), (-492.3, 1434.3), (-479.5, 1443.7), (-467.1, 1452.4), (-457.3, 1458.6), (-446.2, 1461.6), (-437.4, 1459.3), (-431.4, 1453.9), (-427.1, 1446.5), (-425.2, 1433.7), (-423.7, 1422.6), (-419.7, 1415.8), (-412.2, 1409.6), (-405.8, 1408.1), (-399.8, 1408.7), (-375.7, 1423.4), (-364.4, 1430.3), (-354.7, 1431.7), (-341.5, 1429.8), (-323.6, 1424.9), (-297.5, 1417.0), (-272.9, 1410.0), (-260.6, 1404.0), (-253.1, 1397.4), (-249.7, 1391.0), (-235.6, 1332.3), (-235.1, 1321.3), (-237.7, 1311.9), (-244.8, 1301.0), (-258.0, 1287.6), (-270.0, 1272.4), (-275.7, 1259.0), (-278.9, 1245.3), (-276.4, 1219.1), (-270.8, 1184.1), (-270.4, 1150.0), (-265.3, 1116.1), (-273.1, 1050.4), (-278.2, 1008.0), (-278.9, 1001.5), (-276.6, 988.1), (-265.9, 971.5), (-261.0, 963.9), (-229.6, 914.9), (-221.5, 904.9), (-206.3, 888.5), (-160.0, 849.6), (-147.6, 838.3), (-98.0, 793.8), (-89.0, 781.8), (-65.6, 760.5), (-61.9, 755.3), (-59.8, 750.2), (-59.2, 728.5), (-60.2, 712.3), (-59.4, 701.8), (-55.9, 689.0), (-51.0, 682.4), (-38.9, 673.7), (-8.3, 665.5), (6.8, 659.4), (16.0, 653.6), (28.8, 643.1), (50.0, 629.5), (77.5, 612.2), (92.3, 600.3), (94.2, 597.8), (153.8, 519.8), (168.1, 501.3), (182.6, 483.8), (199.3, 467.2), (210.4, 456.5), (218.1, 445.8), (222.8, 438.8), (230.5, 421.3), (237.5, 405.7), (247.3, 388.2), (254.6, 370.5), (258.2, 359.0), (259.3, 347.5), (259.7, 319.3), (259.7, 318.1)]


def line(): return np.array(A, float)
