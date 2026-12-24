"""Rallye Côte d'Ivoire 1988: a laterite road in the rain forest 5 km south of Aké-Béfiat, north-west of Abidjan. The stage Aka Befiat of 20 to 24 September has the name of the village; whether it used this very road is not known. Real: the course of the road, the heights, the forest and plantations without a gap (land cover of 2020).
Westwards is `there` in the game. Tracks and villages are left out."""
import os
import numpy as np
DEM = os.environ.get("DEM", "/tmp/dem.npz"); VIEW = os.environ.get("VIEW", "/tmp/view.npz"); ORIGIN = 5.6205, -4.1781
FROM, SMOOTH, PROFILE, START_Z = 58.0, (6, 5, 4), 5.0, 7.0
TIERS, CLIMB, CRESTS, EVEN = True, (-.11, .11), (1, 3), 3.0                              # one leg only, but the profile of core.py
HALF, CROWN, RUT, DITCH, WASH = 2.8, .045, .050, .40, .60                                      # 5.6 m of laterite, washed out by the rains
SUN = dict(azimuth=75.0, elevation=52.0, power=3.7, color=(1.0, .95, .86)); HAZE = .34        # true north; a hazy morning in September
GRID, DRY = 1024.0, 1.0
FINE, GROUND = (.6, 1.0), (.2, .3)
ZENITH, HORIZON, SEEN = (.300, .470, .80), (1.10, 1.18, 1.22), (.190, .270, .420)
EYE = 800.0, 230.0                                                                            # where on the road the horizon is seen from
WOOD, ROCK, HILLS = "selva", (.16, .11, .08), ((.052, .064, .030), (.028, .040, .020))            # forest to the horizon
BLOCKS = [(-1, 9999, -999, 999, "wood")]
OPEN = [(-1, 30), (1385, 1412), (1470, 1512), (1590, 1610)]
ARROWS, STACKS = [], []
# © OpenStreetMap contributors, by way of Overture Maps; metres east and north of ORIGIN, westwards
A = [(745.9, -129.8), (724.0, -132.6), (682.4, -137.0), (604.7, -155.7), (572.6, -165.7), (553.2, -169.2), (525.4, -171.6), (510.9, -172.3), (456.4, -165.1), (433.1, -159.6), (409.9, -155.1), (381.6, -151.4), (368.9, -152.2), (356.4, -154.2), (338.9, -159.7), (328.8, -164.0), (317.7, -165.8), (284.5, -170.3), (252.5, -174.3), (228.1, -180.1), (193.6, -192.2), (182.3, -197.1), (170.5, -200.4), (160.5, -202.2), (150.2, -202.0), (140.4, -201.1), (126.6, -196.7), (117.8, -190.4), (113.5, -185.8), (92.9, -116.8), (52.2, -43.2), (-32.3, 23.5), (-81.9, 33.0), (-144.8, 65.4), (-339.5, 95.7), (-537.2, 183.7), (-618.1, 253.7), (-747.5, 323.7), (-787.0, 364.8)]


def line(): return np.array(A, float)
