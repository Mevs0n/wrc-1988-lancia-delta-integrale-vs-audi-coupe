"""Rally Argentina 1988: the old mountain road between Copina and El Cóndor in the Sierras Grandes of Córdoba, 1860 to 1900 m. Real: the course of the road, the heights, the bare country, the mountains around.
Shortened to the length that the game knows; its small bridges are left out. Towards El Cóndor, uphill, is `there` in the game."""
import os
import numpy as np
DEM = os.environ.get("DEM", "/tmp/dem.npz"); VIEW = os.environ.get("VIEW", "/tmp/view.npz"); ORIGIN = -31.5873, -64.7205
FROM, SMOOTH, PROFILE, START_Z = 58.0, (3, 2.6, 2.2), 70.0, 7.0
FIT, EVEN, TIERS, CLIMB = 100.0, 7.0, True, (-.04, .11)                                       # one leg only, but the profile and the smooth hillside of core.py
HALF, CROWN, RUT, DITCH, WIDE, WASH = 2.7, .020, .045, .24, .05, .7                            # 5.4 m of crushed granite
SUN = dict(azimuth=35.0, elevation=37.0, power=4.1, color=(1.0, .92, .80)); HAZE = .24         # true north; a winter day late in the morning, the sun stands in the north
GRID, DRY = 1024.0, 1.0
FINE, GROUND = (.6, 1.0), (.2, .3)
ZENITH, HORIZON, SEEN = (.185, .390, .88), (.94, 1.12, 1.28), (.150, .235, .415)
EYE = 800.0, 230.0                                                                            # where on the road the mountains are seen from, and how near they begin
AIR = 3.0                                                                                     # view.py: the clear air of winter, 1800 m up; the plain below stays land and does not become a sea of haze
WOOD, ROCK = "pampa", (.235, .205, .170)                                                        # plants.py; colour of the rock in the mountains of the sky
HILLS = (.158, .132, .080), (.126, .108, .067)                                                # their grass in winter, pale and in the hollows
BLOCKS = [(-1, 9999, -999, 999, "open")]                                                       # shrub, grass and bare rock in the land cover of 2020, no forest
OPEN = [(-1, 30), (1385, 1412), (1470, 1512), (1590, 1610)]
ARROWS, STACKS = [], []
# © OpenStreetMap contributors, by way of Overture Maps; metres east and north of ORIGIN, uphill
A = [(27.7, -7.0), (27.3, -6.6), (2.5, 2.2), (-2.2, 2.2), (-10.9, 1.6), (-17.7, -2.2), (-26.4, -12.7), (-35.8, -25.0), (-44.5, -43.1), (-51.0, -50.1), (-62.9, -57.4), (-85.1, -64.7), (-98.6, -67.6), (-114.7, -65.8), (-128.7, -62.6), (-139.2, -60.0), (-146.2, -60.9), (-150.6, -63.5), (-157.3, -73.7), (-163.7, -82.2), (-191.2, -113.1), (-194.7, -116.0), (-200.8, -119.2), (-211.1, -121.3), (-236.2, -122.7), (-247.3, -125.4), (-255.2, -130.9), (-259.9, -138.8), (-261.3, -148.7), (-260.7, -176.7), (-258.1, -218.7), (-259.6, -262.2), (-261.6, -272.7), (-267.8, -286.4), (-288.2, -322.1), (-292.3, -330.5), (-296.1, -343.6), (-298.1, -349.5), (-346.6, -419.5), (-372.3, -464.5), (-383.7, -483.7), (-401.6, -530.7), (-405.1, -545.0), (-410.0, -583.0), (-411.2, -590.2), (-414.1, -598.7), (-420.0, -604.8), (-424.1, -607.5), (-430.8, -608.0), (-437.4, -607.2), (-442.8, -602.8), (-447.7, -594.3), (-450.4, -584.1), (-464.1, -529.0), (-484.5, -471.2), (-490.4, -462.4), (-496.5, -456.9), (-500.0, -452.2), (-503.2, -441.1), (-504.4, -430.0), (-502.6, -419.2), (-502.4, -409.9), (-504.4, -397.3), (-508.5, -385.4), (-514.3, -377.5), (-531.6, -361.2), (-541.5, -357.4), (-552.9, -358.2), (-566.0, -364.1), (-611.0, -400.3), (-616.0, -406.4), (-622.4, -414.6), (-633.5, -446.1), (-635.9, -458.3), (-634.1, -482.6), (-633.0, -500.7), (-632.4, -562.2), (-632.1, -575.4), (-630.3, -584.4), (-630.0, -593.4), (-633.5, -603.7), (-660.4, -646.3), (-665.1, -656.5), (-669.5, -666.7), (-679.7, -725.6), (-679.7, -739.9), (-678.8, -751.9), (-669.2, -786.0), (-667.1, -801.5), (-669.5, -819.6), (-680.0, -863.1), (-681.5, -870.1), (-682.0, -878.3), (-679.1, -920.3), (-676.2, -955.9), (-677.1, -964.1), (-679.4, -973.4), (-685.0, -980.4), (-707.5, -993.2), (-746.0, -1022.5)]


def line(): return np.array(A, float)
