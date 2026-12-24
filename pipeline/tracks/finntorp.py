"""Swedish Rally 1988: the forest road south of Finntorp in western Värmland. The stage of that name was SS1 of 4 to 6 February in the season of the game; Värmland has several places called Finntorp, and which one the stage was named after has not been found: this road is a choice. Real: the course of the road, the heights, the forest without a gap.
Little snow lay that winter, and the thin ice was worn through to the gravel. Tracks that join are left out. South is `there` in the game."""
import os
import numpy as np
DEM = os.environ.get("DEM", "/tmp/dem.npz"); VIEW = os.environ.get("VIEW", "/tmp/view.npz"); ORIGIN = 59.377, 12.502
FROM, SMOOTH, PROFILE, START_Z = 58.0, (6, 5, 4), 5.0, 7.0
TIERS, CLIMB, CRESTS, EVEN = True, (-.11, .11), (1, 3), 3.0                              # one leg only, but the profile of core.py
HALF, CROWN, RUT, DITCH, WASH = 2.8, .035, .025, .40, .15                                      # 5.6 m of frozen gravel
SUN = dict(azimuth=196.0, elevation=14.0, power=.12, color=(1.0, .95, .88)); HAZE = .10         # true north; 5 February, an hour after noon behind dark clouds; the hour of the stage is not known
GRID, DRY = 1024.0, 1.0
FINE, GROUND = (.6, 1.0), (.2, .3)
GREY, SEEN = ((.58, .61, .65), (.80, .84, .90)), (.52, .53, .55)                                # the closed clouds near the horizon and overhead (light.py)
EYE = 800.0, 230.0                                                                            # where on the road the horizon is seen from
WOOD, ROCK, HILLS = "vinter", (.22, .22, .22), ((.30, .32, .35), (.040, .046, .040))             # spruces and pines to the horizon, snow on the bogs and clearings
BLOCKS = [(-1, 9999, -999, 999, "wood")]                                                       # forest on both sides all the way in the land cover of 2020
OPEN = [(-1, 30), (1385, 1412), (1470, 1512), (1590, 1610)]
ARROWS, STACKS = [], []
# © OpenStreetMap contributors, by way of Overture Maps; metres east and north of ORIGIN, southwards
A = [(352.7, 847.5), (353.6, 834.0), (353.7, 822.5), (355.2, 808.9), (357.5, 794.7), (361.0, 778.2), (366.7, 758.3), (371.3, 745.0), (377.4, 732.1), (383.7, 723.1), (392.6, 712.8), (407.2, 697.0), (416.8, 686.7), (427.6, 673.4), (434.3, 663.7), (441.2, 651.7), (445.9, 638.8), (448.6, 627.5), (451.3, 603.4), (452.4, 582.3), (451.7, 566.7), (449.3, 547.4), (443.9, 517.0), (439.0, 491.8), (435.1, 473.2), (429.0, 449.2), (424.1, 432.3), (420.6, 422.2), (416.4, 413.5), (411.4, 406.5), (405.6, 400.8), (398.4, 395.3), (385.9, 387.6), (370.3, 378.7), (344.5, 362.8), (328.3, 351.7), (299.4, 334.2), (273.2, 320.1), (244.4, 306.0), (119.0, 252.7), (103.0, 244.8), (88.3, 236.7), (68.0, 224.0), (53.6, 213.3), (42.2, 204.4), (25.0, 188.9), (12.5, 176.2), (-8.7, 151.0), (-29.7, 124.6), (-48.4, 99.2), (-58.8, 83.1), (-68.4, 65.0), (-80.9, 37.2), (-90.7, 16.8), (-97.6, 2.5), (-108.7, -22.2), (-115.5, -32.9), (-121.9, -40.7), (-130.6, -48.6), (-140.8, -57.0), (-153.5, -66.2), (-169.0, -76.1), (-178.1, -81.0), (-203.3, -90.0), (-211.8, -93.4), (-217.3, -96.6), (-221.8, -101.4), (-225.3, -107.4), (-230.3, -120.3), (-237.0, -141.3), (-246.7, -170.3), (-250.7, -181.4), (-255.9, -193.8), (-261.9, -204.6), (-270.5, -216.0), (-278.6, -225.4), (-288.7, -236.7), (-301.2, -250.1), (-314.0, -260.1), (-335.0, -276.0), (-345.2, -287.6), (-349.3, -295.8), (-350.8, -302.3), (-351.6, -315.2), (-351.9, -324.5), (-352.6, -336.5), (-352.9, -348.4), (-352.3, -363.7), (-350.6, -374.8), (-348.3, -386.3), (-345.7, -396.1), (-344.3, -403.0), (-343.2, -410.0), (-342.4, -416.8), (-341.4, -427.3), (-340.3, -432.2), (-340.1, -433.1), (-337.6, -438.1), (-333.5, -443.4), (-328.1, -448.7), (-322.6, -453.4), (-315.5, -458.2), (-304.7, -463.7), (-287.7, -471.9), (-285.1, -473.6)]


def line(): return np.array(A, float)
