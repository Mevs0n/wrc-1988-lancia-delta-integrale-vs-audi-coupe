"""Rally of New Zealand 1988: Motu Road between Matawai and Toatoa, the old coach road through the bush of the East Cape. The stage Motu Road of 9 to 12 July 1988 has its name; this is a piece of its lower part, near the coast. Real: the course of the road, the heights, the forest without a gap.
North-west, towards the sea, is `there` in the game. Tracks that join are left out."""
import os
import numpy as np
DEM = os.environ.get("DEM", "/tmp/dem.npz"); VIEW = os.environ.get("VIEW", "/tmp/view.npz"); ORIGIN = -38.0525, 177.4565
FROM, SMOOTH, PROFILE, START_Z = 58.0, (6, 5, 4), 5.0, 7.0
TIERS, CLIMB, CRESTS, EVEN = True, (-.11, .11), (1, 3), 3.0                              # one leg only, but the profile of core.py
HALF, CROWN, RUT, DITCH, WASH = 2.7, .045, .030, .40, .35                                      # 5.4 m of grey gravel
SUN = dict(azimuth=340.0, elevation=28.0, power=.13, color=(1.0, .97, .92)); HAZE = .10        # true north; a grey noon in July, the sun stands in the north behind the clouds (weather and hour are estimates)
GRID, DRY = 1024.0, 1.0
FINE, GROUND = (.6, 1.0), (.2, .3)
GREY, SEEN = ((.74, .77, .80), (1.0, 1.04, 1.10)), (.46, .47, .49)                              # the closed clouds near the horizon and overhead (light.py)
THICK = dict(kind="fern", reach=16.0, steep=.32, gap=.85)          # banks closed with ferns (thicken.py)
EYE = 800.0, 230.0                                                                            # where on the road the horizon is seen from
AIR, MISTY = 6.0, .00                                                                          # washed air after rain: the near slopes are not misty (view.py)
WOOD, ROCK, HILLS = "bush", (.13, .13, .12), ((.040, .050, .028), (.022, .032, .020))            # bush on every ridge
BLOCKS = [(-1, 9999, -999, 999, "wood")]                                                       # forest on both sides all the way in the land cover of 2020
OPEN = [(-1, 30), (1385, 1412), (1470, 1512), (1590, 1610)]
ARROWS, STACKS = [], []
# © OpenStreetMap contributors, by way of Overture Maps; metres east and north of ORIGIN, towards the sea
A = [(-600.2, 390.3), (-595.0, 451.1), (-576.4, 498.9), (-570.0, 518.9), (-569.3, 539.5), (-573.3, 562.5), (-589.1, 613.6), (-613.3, 646.5), (-642.2, 668.5), (-675.6, 686.4), (-730.4, 710.1), (-776.7, 729.6), (-801.6, 748.6), (-821.2, 775.2), (-832.9, 816.0), (-843.5, 857.9), (-850.1, 871.7), (-859.0, 884.2), (-869.8, 892.9), (-950.5, 926.5), (-969.0, 936.4), (-981.6, 953.7), (-990.2, 974.6), (-1003.2, 986.2), (-1017.2, 994.1), (-1034.9, 1006.8), (-1041.5, 1023.9), (-1048.3, 1107.9), (-1054.8, 1188.7), (-1061.2, 1225.2), (-1089.7, 1306.0), (-1101.4, 1350.4), (-1100.7, 1393.6), (-1101.9, 1406.2), (-1108.9, 1418.8), (-1122.3, 1425.8), (-1136.2, 1427.8), (-1173.4, 1421.3), (-1196.1, 1427.1), (-1215.2, 1435.2), (-1230.7, 1445.1), (-1251.4, 1468.6), (-1271.2, 1493.9), (-1281.5, 1531.5), (-1296.8, 1559.8), (-1307.4, 1596.8), (-1312.5, 1638.1), (-1329.5, 1705.3), (-1343.8, 1739.1), (-1350.3, 1768.3)]


def line(): return np.array(A, float)
