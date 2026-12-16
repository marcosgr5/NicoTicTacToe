"""Check whether NICO's arm axes are reversed: NICO taps two points and the screen records them."""
import os
import threading
import time
import numpy as np
from agentspace import Agent, space, Trigger
import tictactoe as ttt

W, H = ttt.SCREEN_WIDTH, ttt.SCREEN_HEIGHT
TARGETS = [(900, 300), (1500, 800)]
TAP_SETTLE = 1.0


class TouchRecorder(Agent):

    def init(self):
        self.lock = threading.Lock()
        self.points = []
        space.attach_trigger('touch', self, Trigger.NAMES_AND_VALUES)

    def senseSelectAct(self):
        item = self.triggered()
        if not isinstance(item, tuple) or len(item) != 2 or item[1] is None:
            return
        with self.lock:
            self.points.append((item[1][0] * W, item[1][1] * H))

    def take(self):
        with self.lock:
            points, self.points = self.points, []
        return points


def residual(targets, touches, flip_x, flip_y):
    errors = []
    for (rx, ry), (tx, ty) in zip(targets, touches):
        ex = (W - rx) if flip_x else rx
        ey = (H - ry) if flip_y else ry
        errors.append(float(np.hypot(tx - ex, ty - ey)))
    return max(errors)


def tap(draw, recorder, target):
    recorder.take()
    draw([[target]])
    time.sleep(TAP_SETTLE)
    points = recorder.take()
    if not points:
        return None
    return tuple(np.median(np.array(points), axis=0))


def calibrate(draw, recorder):
    touches = []
    for number, target in enumerate(TARGETS, start=1):
        print(f"NICO taps point {number} of {len(TARGETS)}: {target} (robot coordinates)")
        touch = tap(draw, recorder, target)
        if touch is None:
            print("  The screen registered no touch. Check that NICO's finger actually reaches the screen.")
            return None
        print(f"  the screen registered it at {tuple(round(v) for v in touch)}")
        touches.append(touch)
    flip_x, flip_y = ttt.detect_flips(TARGETS, touches)
    error = residual(TARGETS, touches, flip_x, flip_y)
    ttt.save_robot_calibration(flip_x, flip_y)
    print(f"Saved to {ttt.ROBOT_CALIBRATION_FILE}: robot_flip_x={flip_x}, robot_flip_y={flip_y}")
    print(f"Maximum error after correction: {error:.0f} px")
    if error > ttt.CELL_SIZE / 2:
        print("WARNING: the error is larger than half a cell; the arm model may need retraining.")
    return flip_x, flip_y, error


def main():
    from TouchAgent import TouchAgent
    from drawingExecution import draw_trajectories
    TouchAgent()
    time.sleep(1)
    recorder = TouchRecorder()
    time.sleep(0.5)
    calibrate(draw_trajectories, recorder)
    os._exit(0)


if __name__ == "__main__":
    main()
