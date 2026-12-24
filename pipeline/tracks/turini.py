"""Rallye Monte-Carlo 1988: the hairpins of the Route du Col de Turini above La Bollène-Vésubie, 940 to 1075 m (stages 19 and 23; first car of the 19th on 20 January at 16:39). Real: the course of the road with its four hairpins, the heights, the mountains around. The hairpins are drawn a few metres wider than on the map, whose lines are too narrow for a road with width; a track that joins below is left out.
The stage ran from Moulinet over the pass and down here to La Bollène (taken from the order of the stages of that day, not found in writing): downhill, which is `back` in the game."""
import os
import numpy as np
DEM = os.environ.get("DEM", "/tmp/dem.npz"); VIEW = os.environ.get("VIEW", "/tmp/view.npz"); ORIGIN = 43.9862, 7.3565
FROM, SMOOTH, PROFILE, START_Z = 58.0, (2.5, 2.0, 1.5), 60.0, 7.0
FIT, EVEN, TIERS, CLIMB = 130.0, 9.0, True, (.015, .105)                                                             # TIERS: the road lies above itself on the same slope, so the ground between its legs belongs to both (core.py)
HALF, CROWN, RUT, DITCH, PAVED, WIDE = 3.0, .018, .008, .24, True, .12                          # 6 m of tarmac, up to 2.4 m wider inside a hairpin
SUN = dict(azimuth=155.3, elevation=22.0, power=4.4, color=(1.0, .89, .72)); HAZE = .20        # true north; Sisteron, 21 January at 11:10 (UTC + 1)
EYE = 800.0, 230.0                                                                            # where on the road the mountains are seen from, and how near they begin
GRID = 1024.0
FINE, GROUND = (.6, 1.0), (.2, .3)
ZENITH, HORIZON, SEEN = (.170, .315, .62), (.86, .90, .98), (.190, .280, .460)
FAR_TOP = 37.0                                                                                # far.py
WOOD, SNOW = "winter", 1450.0                                                                   # plants.py; snow line of the mountains in the sky
BLOCKS = [(-1, 9999, -999, 999, "wood")]
OPEN = [(-1, 30), (1385, 1412), (1470, 1512), (1590, 1610)]
ARROWS, STACKS = [], []
# © OpenStreetMap contributors, by way of Overture Maps; metres east and north of ORIGIN, uphill
A = [(-303.8, -122.2), (-300.9, -149.7), (-297.3, -160.3), (-288.2, -168.7), (-280.3, -171.1), (-271.5, -170.9), (-262.8, -167.2), (-236.6, -150.5), (-222, -145.5), (-142, -132.8), (-129.8, -133), (-97.5, -146.2), (-66, -157), (-56, -158.5), (-42, -157.5), (-33, -161), (-23.5, -173), (-18.5, -193), (7, -219.5),
     (14.5, -227.5), (23, -232.5), (32, -232), (38.5, -226.5), (40, -217.5), (35.5, -210), (27, -205.5), (13, -198), (4, -185), (-1, -160), (-6.5, -140), (-15, -126), (-26, -118), (-34.3, -116.5), (-42.1, -118.5), (-60.2, -126), (-78.2, -128), (-93.2, -121), (-106.4, -93.3), (-124.5, -80.2), (-138.3, -77.5), (-158.5, -78), (-185.7, -80), (-203, -78.5),
     (-214, -75.5), (-224, -70), (-230, -61.5), (-228.5, -52), (-220.5, -47), (-210.5, -49.5), (-199, -56), (-187, -59), (-137, -50.5), (-124.4, -50.5), (-106.8, -57), (-76.1, -74), (-64.7, -76.5), (-56.9, -74.2), (-49.9, -69.1), (-33.7, -53.5), (-20.1, -48.5), (-10.4, -48), (-3, -50), (21.9, -64), (35.2, -66), (55.3, -62), (70, -55),
     (85, -51.5), (96, -47), (102.5, -39), (101.5, -29.5), (94, -23.5), (84, -24.5), (56.1, -38.5), (48.3, -40), (40.2, -39), (27.6, -33.5), (3.1, -16), (-9.6, -11), (-21, -11), (-33.9, -14), (-44.6, -20), (-56, -31.5),
     (-64, -38.5), (-74, -41.5), (-83, -37.5), (-87, -28.5), (-83.5, -19), (-75, -13), (-52.9, -4), (-29.3, 9.5), (-18.7, 13.5), (-8.2, 15), (1.2, 14.2), (8.6, 11.5), (34, -5), (41.7, -9), (53.5, -10), (65.1, -6.5), (113.9, 32.3), (119, 46.3), (128, 67.9), (137.3, 80.9), (170.8, 115.6), (175.5, 123.1), (185, 143.4), (190, 148.5), (200.7, 153.7), (208.6, 154.5), (243.6, 146.4), (250.5, 146.6), (268.6, 158.1), (281.5, 161.8), (338.6, 160.6)]


def line(): return np.array(A, float)
