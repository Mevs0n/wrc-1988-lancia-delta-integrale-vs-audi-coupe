"""Rallye de Portugal 1988: the Estrada da Lagoa Azul in the hills of Sintra above Estoril, 135 to 210 m, a road of the tarmac stages around Sintra for many years. Whether the rally of 1988 used it is not known. Real: the course of the road, the heights, the forest on both sides.
Eastwards and up is `there` in the game. The lake and the junctions are left out."""
import os
import numpy as np
DEM = os.environ.get("DEM", "/tmp/dem.npz"); VIEW = os.environ.get("VIEW", "/tmp/view.npz"); ORIGIN = 38.7606, -9.4077
FROM, SMOOTH, PROFILE, START_Z = 58.0, (3.5, 3, 2.5), 90.0, 7.0
FIT, EVEN, TIERS, CLIMB = 120.0, 9.0, True, (-.10, .10)                                      # one leg only, but the profile of core.py
HALF, CROWN, RUT, DITCH, PAVED, WIDE = 2.9, .018, .008, .20, True, .05                          # 5.8 m of rough tarmac
SUN = dict(azimuth=112.0, elevation=27.0, power=4.0, color=(1.0, .91, .78)); HAZE = .24        # true north; a morning at the beginning of March
GRID, DRY = 1024.0, 1.0
FINE, GROUND = (.6, 1.0), (.2, .3)
ZENITH, HORIZON, SEEN = (.200, .400, .84), (.98, 1.12, 1.24), (.155, .240, .415)
EYE = 800.0, 230.0                                                                            # where on the road the horizon is seen from
WOOD, ROCK, HILLS = "sintra", (.215, .205, .190), ((.066, .072, .040), (.032, .042, .024))          # wooded granite hills
BLOCKS = [(-1, 9999, -999, 999, "wood")]                                                       # forest on both sides all the way in the land cover of 2020
OPEN = [(-1, 30), (1385, 1412), (1470, 1512), (1590, 1610)]
ARROWS, STACKS = [], []
# © OpenStreetMap contributors, by way of Overture Maps; metres east and north of ORIGIN, uphill
A = [(-711.6, -284.4), (-654.0, -281.5), (-600.8, -269.5), (-532.1, -251.4), (-488.5, -243.2), (-477.7, -239.7), (-471.6, -235.2), (-467.9, -232.1), (-464.2, -228.2), (-457.1, -220.7), (-441.2, -197.5), (-427.6, -174.4), (-420.0, -156.4), (-406.5, -106.8), (-400.3, -95.4), (-393.9, -85.8), (-388.6, -82.1), (-377.6, -75.7), (-371.6, -73.6), (-360.9, -71.8), (-353.1, -72.1), (-347.2, -73.8), (-340.6, -75.9), (-332.4, -79.8), (-317.1, -89.6), (-278.0, -114.5), (-268.3, -119.0), (-254.7, -124.4), (-243.5, -126.8), (-233.5, -127.9), (-221.0, -127.5), (-210.3, -127.1), (-181.7, -125.0), (-166.2, -122.1), (-156.2, -118.6), (-146.3, -113.8), (-107.1, -83.4), (-76.9, -60.0), (-71.7, -56.3), (-52.6, -42.6), (-33.4, -28.8), (46.0, 23.2), (88.7, 53.4), (199.2, 148.0), (208.8, 156.1), (222.1, 167.6), (232.8, 174.5), (240.1, 177.9), (248.8, 181.1), (262.1, 185.0), (275.7, 188.0), (299.8, 192.5), (312.3, 195.4), (327.0, 200.2), (333.3, 203.7), (339.6, 208.3), (345.0, 213.1), (349.0, 217.9), (375.1, 249.4), (394.2, 266.2), (406.2, 276.8), (461.3, 327.6), (483.3, 356.1), (524.7, 409.6), (536.2, 422.0), (555.0, 432.8), (577.4, 440.8), (664.1, 465.1), (685.4, 471.0), (714.5, 484.6), (718.6, 486.9)]


def line(): return np.array(A, float)
