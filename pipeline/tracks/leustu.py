"""1000 Lakes Rally 1988: the forest road Leustuntie west of Korpilahti, on which the stage Leustu (SS14, 27 August, 23.22 km) has its name. Real: the course of the road, the heights with their crests, where wood and where fields lie.
Shortened to the length that the game knows; tracks and farms that join are left out. North is `there` in the game."""
import os
import numpy as np
DEM = os.environ.get("DEM", "/tmp/dem.npz"); VIEW = os.environ.get("VIEW", "/tmp/view.npz"); ORIGIN = 62.0, 25.405
FROM, SMOOTH, PROFILE, START_Z = 58.0, (6, 5, 4), 5.0, 7.0                                    # the road keeps its crests; DEM has to go through fetch.py bare
TIERS, CLIMB, CRESTS, EVEN = True, (-.11, .11), (1, 3), 3.0                              # one leg only, but the profile of core.py
HALF, CROWN, RUT, DITCH, WASH = 2.9, .040, .030, .42, .25                                      # 5.8 m of fine gravel, high in the middle, smooth and hard
SUN = dict(azimuth=228.0, elevation=29.0, power=4.0, color=(1.0, .91, .77)); HAZE = .24        # true north; an afternoon at the end of August, the hour of the stage is not known
GRID, DRY = 1024.0, 1.0
FINE, GROUND = (.6, 1.0), (.2, .3)
ZENITH, HORIZON, SEEN = (.200, .400, .84), (.98, 1.12, 1.24), (.155, .240, .415)
EYE = 1200.0, 230.0                                                                           # where on the road the horizon is seen from: among the fields
WOOD, ROCK, HILLS = "taiga", (.20, .20, .19), ((.040, .050, .026), (.027, .036, .022))          # nothing but forest to the horizon
BLOCKS = [(1440, 1545, -999, 0, "open"), (-1, 9999, -999, 999, "wood")]          # the land cover of 2020 has fields on both sides from 905 to 1545; most of them stand full of trees here, because the rally is known for its forest
OPEN = [(-1, 30), (1385, 1412), (1470, 1512), (1590, 1610)]
ARROWS, STACKS = [], []
# © OpenStreetMap contributors, by way of Overture Maps; metres east and north of ORIGIN, northwards
A = [(-183.8, -192.4), (-197.1, -164.9), (-210.5, -130.4), (-217.0, -95.9), (-224.6, -72.2), (-227.1, -64.6), (-238.2, -40.6), (-253.8, -18.4), (-278.3, 0.3), (-280.2, 1.8), (-301.7, 17.1), (-314.4, 31.4), (-327.8, 53.9), (-334.9, 80.2), (-339.2, 99.8), (-340.2, 141.8), (-339.8, 185.4), (-331.4, 217.9), (-319.0, 246.9), (-299.1, 270.3), (-276.3, 291.8), (-262.9, 309.7), (-247.3, 340.3), (-224.5, 399.2), (-221.9, 406.1), (-198.7, 483.2), (-186.0, 517.1), (-177.9, 541.8), (-173.0, 566.9), (-169.1, 588.7), (-162.2, 611.5), (-152.8, 629.4), (-138.4, 650.5), (-106.4, 685.8), (-80.5, 714.4), (-54.9, 754.5), (-41.8, 774.7), (-34.0, 792.8), (-28.0, 802.1), (-20.1, 824.4), (-6.1, 873.5), (-2.1, 885.5), (1.1, 895.3), (11.2, 912.2), (27.1, 936.3), (32.0, 951.9), (33.8, 962.6), (34.6, 967.5), (34.6, 987.6), (34.6, 1003.7), (32.4, 1045.0), (26.2, 1087.3), (25.8, 1105.8), (28.4, 1129.0), (35.9, 1150.1), (50.3, 1186.9), (55.8, 1209.7), (61.0, 1232.1), (64.7, 1242.2), (67.9, 1251.0), (77.0, 1262.7), (93.3, 1281.3), (108.6, 1298.5), (125.6, 1324.9), (140.2, 1353.2), (143.7, 1359.3)]


def line(): return np.array(A, float)
