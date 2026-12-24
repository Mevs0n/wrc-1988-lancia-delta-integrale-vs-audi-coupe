"""One place after one photograph, to compare the two (Poly Haven, barnaslingan_02, CC0): a gravel track between walls of bracken and gorse, tall bare trunks behind, a high white sky. Course and heights are those of Cropton."""
from cropton import *
HALF, DITCH, CROWN, RUT = 1.60, .10, .03, .018
WOOD, EDGE = "plantation", dict(verge=.75, trees=6.2, summer=True, middle=1, wood=(.16, .62))
BLOCKS = [(-1, 9999, -999, 999, "spruce")]; ARROWS, STACKS = [], []
DRY = 1                                                                                        # no water in the ditches
SUN = dict(azimuth=152.0, elevation=55.0, power=.02, color=(1.0, .97, .92)); HAZE = .3
HORIZON, ZENITH = (1.02, 1.04, 1.06), (.70, .76, .84)
FAR_WOOD = 5.0, .42, 1.0
WASH = .3                                                                                     # nobody races here: hardly any waves across the road
