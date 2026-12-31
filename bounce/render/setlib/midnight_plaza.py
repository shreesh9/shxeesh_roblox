"""AAA New Year (Jan 1) Midnight Clocktower Plaza district set."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(HERE)
if R not in sys.path:
    sys.path.insert(0, R)

import aaa_world  # noqa: E402


def build(rng, lk):
    aaa_world.build_midnight_plaza(rng, lk)
