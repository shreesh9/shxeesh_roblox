"""AAA Citadel Bastion & Alpine Canyon Horizon district set (R2 Unlimited Aura)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.dirname(HERE)
if R not in sys.path:
    sys.path.insert(0, R)

import aaa_world  # noqa: E402


def build(rng, lk):
    aaa_world.build_citadel_bastion(rng, lk)
