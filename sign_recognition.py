"""Recognise whether the player drew an X (or a +) or an O.

We use a simple geometric rule instead of a trained classifier:
the two lines of an X always cross in the middle of the sign,
while an O is a ring with an empty centre. So we only measure
how much of the ink lies close to the centre of the drawing.
"""
import numpy as np

STEP = 4.0             # resampling distance between points (px)
CENTER_RADIUS = 0.25   # "centre" = inside this fraction of the sign's radius
CENTER_INK_MIN = 0.08  # an X has at least this fraction of its ink in the centre


def resample(stroke, step=STEP):
    """Place points at equal distances along the stroke, so fast and slow parts count the same."""
    stroke = np.asarray(stroke, dtype=float)
    if len(stroke) < 2:
        return stroke
    lengths = np.linalg.norm(np.diff(stroke, axis=0), axis=1)
    arc = np.concatenate([[0.0], np.cumsum(lengths)])
    samples = np.arange(0.0, arc[-1] + 1e-9, step)
    return np.column_stack([np.interp(samples, arc, stroke[:, 0]),
                            np.interp(samples, arc, stroke[:, 1])])


def recognize_mark(strokes):
    """Return ('X' or 'O', info) for a list of strokes, each a list of (x, y) points."""
    strokes = [s for s in strokes if len(s) > 0]
    if not strokes:
        return None, {}
    points = np.vstack([resample(s) for s in strokes])
    center = (points.min(axis=0) + points.max(axis=0)) / 2
    distances = np.linalg.norm(points - center, axis=1)
    radius = distances.max()
    if radius < 1.0:
        return 'O', {'reason': 'only a dot, counted as O'}
    center_ink = float(np.mean(distances < CENTER_RADIUS * radius))
    mark = 'X' if center_ink >= CENTER_INK_MIN else 'O'
    return mark, {'center_ink': center_ink, 'reason': f'{center_ink:.0%} of the ink is in the centre'}
