"""Olympus Rally 1988: C-Line, the main road along the ridge of Capitol State Forest west of Olympia, close to the place called Wedekind. Stages Wedekind (SS8 and SS10, 18.78 km) and Larch Mountain (SS4 and SS12, 18.57 km) of 23 to 26 June ran in this forest; whether on this very piece is not known. Real: the course of the road, the heights (a survey of 3 to 10 m), the forest without a gap.
West is `there` in the game: up to the ridge and over it. Roads that join are left out."""
import os
import numpy as np
DEM = os.environ.get("DEM", "/tmp/dem.npz"); VIEW = os.environ.get("VIEW", "/tmp/view.npz"); ORIGIN = 46.950, -123.197
FROM, SMOOTH, PROFILE, START_Z = 58.0, (6, 5, 4), 5.0, 7.0
TIERS, CLIMB, CRESTS, EVEN = True, (-.11, .11), (1, 3), 3.0                              # one leg only, but the profile of core.py
HALF, CROWN, RUT, DITCH, WASH = 3.1, .045, .035, .45, .30                                      # 6.2 m of crushed basalt, built for log trucks
SUN = dict(azimuth=196.0, elevation=60.0, power=.14, color=(1.0, .97, .92)); HAZE = .10         # true north; a grey noon in June, the sun stays behind the clouds (weather and hour are estimates)
GRID, DRY = 1024.0, 1.0
FINE, GROUND = (.6, 1.0), (.2, .3)
GREY, SEEN = ((.74, .77, .80), (1.0, 1.04, 1.10)), (.46, .47, .49)                              # the closed clouds near the horizon and overhead (light.py)
EYE = 800.0, 230.0                                                                            # where on the road the horizon is seen from
WOOD, ROCK, HILLS = "douglas", (.12, .12, .12), ((.034, .044, .026), (.018, .026, .018))         # ridge behind ridge, all of it forest
BLOCKS = [(-1, 9999, -999, 999, "wood")]                                                       # forest on both sides all the way in the land cover of 2020
OPEN = [(-1, 30), (1385, 1412), (1470, 1512), (1590, 1610)]
ARROWS, STACKS = [], []
# © OpenStreetMap contributors, by way of Overture Maps; metres east and north of ORIGIN, westwards
A = [(1426.1, 630.2), (1422.0, 632.0), (1407.7, 647.9), (1386.3, 671.7), (1348.6, 700.1), (1329.6, 719.5), (1316.3, 741.7), (1313.9, 761.7), (1318.8, 792.5), (1312.9, 819.1), (1280.4, 871.4), (1254.9, 928.2), (1234.0, 992.9), (1224.7, 1043.2), (1247.1, 1066.2), (1261.9, 1089.4), (1249.2, 1124.3), (1214.8, 1163.9), (1199.6, 1209.7), (1158.2, 1254.4), (1084.3, 1244.7), (1021.2, 1249.6), (1007.2, 1256.7), (995.0, 1265.2), (980.4, 1284.4), (965.8, 1289.4), (953.6, 1293.1), (934.5, 1298.2), (911.5, 1302.4), (890.0, 1298.7), (869.8, 1297.0), (841.3, 1294.2), (805.5, 1291.4), (776.9, 1284.4), (759.7, 1274.2), (745.6, 1263.6), (728.2, 1245.1), (702.4, 1218.1), (679.5, 1196.2), (653.2, 1174.6), (622.2, 1150.5), (595.1, 1133.5), (565.9, 1117.7), (516.5, 1090.4), (473.0, 1070.1), (453.6, 1064.5), (439.1, 1063.5), (421.4, 1065.6), (389.9, 1078.0), (371.6, 1084.4), (354.4, 1087.0), (335.9, 1085.8), (307.6, 1077.7), (277.7, 1063.4), (255.5, 1043.9), (247.4, 1033.7)]


def line(): return np.array(A, float)
