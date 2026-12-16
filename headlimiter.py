"""Head movement limits.

Lead counterweights were added to NICO's shoulders so it can reach far points
without overloading. Now the head can hit them, so the left/right range of the
head (head_z) depends on how far down it looks (head_y).
"""
import numpy as np

# measured pairs: head_y -> largest safe |head_z|
HEAD_Y = [-50, -46, -40, -35, -30, -25, -20, -16]
HEAD_Z_LIMIT = [2, 13, 27, 30, 33, 40, 51, 89]


def head_z_limits(head_y):
    if head_y > -15:
        return -90, 90
    limit = round(float(np.interp(head_y, HEAD_Y, HEAD_Z_LIMIT)))
    return -limit, limit
