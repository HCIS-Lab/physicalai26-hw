"""Course reference constants of the UR5 (classic D-H, same values as
fk.get_ur5_DH_params()). Used by the semantic grounding program."""
import math

UR5_DH = [
    {'a': 0.0,    'd': 0.0892,  'alpha':  math.pi / 2},   # joint1
    {'a': -0.425, 'd': 0.0,     'alpha': 0.0},            # joint2
    {'a': -0.392, 'd': 0.0,     'alpha': 0.0},            # joint3
    {'a': 0.0,    'd': 0.1093,  'alpha':  math.pi / 2},   # joint4
    {'a': 0.0,    'd': 0.09475, 'alpha': -math.pi / 2},   # joint5
    {'a': 0.0,    'd': 0.2023,  'alpha': 0.0},            # joint6
]
