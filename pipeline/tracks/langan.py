"""Rallye Sanremo 1988: the tarmac over the Colla di Langan, Liguria (SS2, 40 and 42; the second run on 14 October, first car 10:27). Real: the course of the road with its hairpin below the pass, the heights, the mountains around and the direction of the sun. Shortened to the length that the game knows; the road that joins in the hairpin is left out."""
import os
import numpy as np
DEM = os.environ.get("DEM", "/tmp/dem.npz"); VIEW = os.environ.get("VIEW", "/tmp/view.npz"); ORIGIN = 43.963, 7.72       # heights near the road, heights to the horizon; latitude and longitude of the local metres below
FROM, SMOOTH, PROFILE, START_Z = 58.0, (6, 5, 4), 80.0, 7.0
FIT, EVEN = 75.0, 6.0                                                                          # the heights are coarse here (about 30 m): within FIT metres the hillside follows the profile of the road; EVEN = pixels of blur against the steps of the survey
HALF, CROWN, RUT, DITCH, PAVED = 2.65, .018, .010, .22, True                                   # 5.3 m of tarmac with a shallow gutter
SUN = dict(azimuth=147.6, elevation=32.3, power=4.5, color=(1.0, .91, .77)); HAZE = .22        # true north, at 10:27 (UTC + 1) on that day
GRID = 1024.0                                                                                  # points of the land beside the road per metre: steep pieces are too large for 2048
FINE, GROUND = (.6, 1.0), (.2, .3)
ZENITH, HORIZON, SEEN = (.240, .440, .85), (.99, 1.15, 1.31), (.150, .235, .410)               # colours of the sky as a light, and how much of them the camera sees (Road.light.seen)
EYE = 1470.0, 600.0                                                                            # the mountains are seen from the pass; the band of far.py and the older sky must share this place, or two ranges stand behind each other
WOOD = "south"                                                                                 # plants of south.py
# open ground with bushes behind the pass, wood everywhere else: from the land cover of 2020 (ESA WorldCover by way of Overture Maps), which knows cells of 10 m
BLOCKS = [(1325, 9999, -999, -40, "open"), (1350, 9999, -40, 10, "open"), (1385, 9999, 10, 45, "open"), (1425, 9999, 45, 999, "open"), (-1, 9999, -999, 999, "wood")]
OPEN = [(-1, 30), (1385, 1412), (1470, 1512), (1590, 1610)]                                       # no walls where boards and tape stand
ARROWS, STACKS = [], []
# provincial road from the side of Molini up to the pass and down the other side (© OpenStreetMap contributors, by way of Overture Maps)
A = [(1937, 577), (1943, 566), (1942, 554), (1940, 539), (1935, 527), (1925, 522), (1912, 520), (1888, 516), (1863, 501), (1849, 502), (1836, 507), (1823, 515), (1808, 519), (1801, 514), (1796, 507), (1795, 498), (1799, 485), (1810, 450), (1817, 426), (1815, 419), (1808, 416), (1784, 416), (1772, 417), (1751, 412), (1735, 408), (1717, 407), (1700, 418), (1685, 424), (1671, 421), (1658, 420), (1646, 428), (1640, 441), (1639, 456), (1633, 473), (1614, 481), (1587, 490), (1576, 495), (1549, 530), (1532, 546), (1516, 562), (1501, 583), (1494, 598), (1489, 619), (1488, 630), (1490, 647), (1489, 663), (1484, 691), (1485, 714), (1489, 729), (1493, 753), (1488, 774), (1481, 778), (1469, 780), (1448, 768), (1411, 754), (1397, 733), (1380, 701), (1366, 676), (1357, 657), (1334, 618), (1312, 602), (1295, 595), (1295, 554), (1287, 522), (1261, 515), (1234, 512), (1207, 504), (1174, 506), (1151, 513), (1126, 524), (1105, 530), (1079, 528), (1065, 526), (1033, 538), (994, 547), (968, 548), (953, 547), (931, 542), (919, 539), (901, 533), (885, 532), (856, 538), (826, 543), (790, 541), (771, 538), (753, 543), (731, 550), (711, 553), (699, 553), (683, 557), (671, 569), (652, 587), (643, 590), (622, 594), (600, 599), (579, 615), (565, 620), (558, 618), (548, 612), (544, 592), (538, 578), (532, 573), (515, 570), (491, 569), (471, 562), (429, 550), (389, 548), (360, 552), (349, 551), (339, 546), (332, 536), (329, 522), (325, 493), (320, 456), (315, 432), (306, 426), (295, 416), (266, 362), (252, 345), (233, 340), (195, 348), (160, 377), (143, 389), (103, 403), (84, 423), (67, 430)]
FIRST = 26                                                                                     # index of the point where the stage begins


def line(): return np.array(A[FIRST:], float)
