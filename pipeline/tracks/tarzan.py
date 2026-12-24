"""Acropolis Rally 1988: the mountain road of the stage called Tarzan, between Zacharaki and Palaia Giannitsou north of Mount Tymfristos, 1060 to 1140 m. Real: the course of the road, the heights, the forest, the mountains around.
Shortened to the length that the game knows; tracks that join are left out. Towards Giannitsou, uphill, is `there` in the game."""
import os
import numpy as np
DEM = os.environ.get("DEM", "/tmp/dem.npz"); VIEW = os.environ.get("VIEW", "/tmp/view.npz"); ORIGIN = 39.0155, 21.9838
FROM, SMOOTH, PROFILE, START_Z = 58.0, (4, 3.5, 3), 80.0, 7.0
FIT, EVEN, TIERS, CLIMB = 110.0, 9.0, True, (-.05, .11)                                       # one leg only, but the profile and the smooth hillside of core.py
HALF, CROWN, RUT, DITCH, WIDE, WASH = 3.0, .022, .050, .18, .06, .6                            # 6 m of earth and stones
SUN = dict(azimuth=250.0, elevation=48.0, power=4.0, color=(1.0, .93, .81)); HAZE = .24        # true north; an afternoon at the end of May, the hour of the stage is not known
GRID, DRY = 1024.0, 1.0                                                                        # no water in the ditches
FINE, GROUND = (.6, 1.0), (.2, .3)
ZENITH, HORIZON, SEEN = (.200, .400, .86), (.96, 1.12, 1.26), (.155, .240, .415)
EYE = 800.0, 230.0                                                                            # where on the road the mountains are seen from, and how near they begin
WOOD, ROCK = "firs", (.250, .222, .178)                                                         # plants.py; colour of the rock in the mountains of the sky
BLOCKS = [(-1, 9999, -999, 999, "wood")]                                                       # forest everywhere in the land cover of 2020
OPEN = [(-1, 30), (1385, 1412), (1470, 1512), (1590, 1610)]
ARROWS, STACKS = [], []
# © OpenStreetMap contributors, by way of Overture Maps; metres east and north of ORIGIN, uphill
A = [(610.4, 438.8), (586.6, 421.9), (583.4, 412.7), (573.6, 374.7), (538.8, 312.6), (524.0, 298.2), (493.8, 279.2), (477.1, 250.5), (461.3, 226.4), (430.7, 200.9), (408.4, 191.6), (382.5, 190.7), (353.7, 197.6), (337.4, 206.9), (284.1, 271.8), (269.7, 279.7), (252.1, 277.8), (213.6, 262.0), (187.1, 240.7), (176.0, 214.8), (149.5, 106.3), (143.0, 95.2), (135.1, 91.0), (66.9, 79.4), (53.5, 66.5), (2.9, -3.0), (-20.7, -42.9), (-47.2, -47.1), (-70.9, -51.7), (-93.6, -49.9), (-117.7, -37.4), (-154.5, -19.9), (-166.9, -16.1), (-176.2, -18.1), (-218.1, -49.4), (-228.2, -54.2), (-242.8, -69.7), (-252.7, -92.0), (-259.0, -120.6), (-263.6, -132.4), (-273.3, -140.2), (-286.9, -141.9), (-306.5, -136.2), (-318.3, -135.0), (-348.1, -141.9), (-364.6, -143.1), (-440.9, -138.4), (-448.2, -140.0), (-481.3, -160.6), (-487.7, -161.4), (-494.6, -159.8), (-520.4, -145.3), (-528.6, -142.7), (-547.5, -140.6), (-553.1, -138.9), (-559.0, -134.1), (-570.2, -120.1), (-584.3, -105.2), (-599.9, -96.8), (-664.3, -74.9), (-678.3, -73.3), (-692.2, -75.2), (-710.7, -88.3), (-723.7, -90.2), (-732.5, -82.3), (-750.1, -37.8), (-767.8, -5.8), (-785.4, 7.1), (-798.4, 5.8)]


def line(): return np.array(A, float)
