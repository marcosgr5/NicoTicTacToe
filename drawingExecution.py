"""Turn screen points into arm movements and draw them with NICO's finger.

A small pretrained neural network (nico-touch-right-arm.onnx) maps a point on
the touchscreen to the joint angles that put NICO's finger on that point.
"""
import math
import os
import time
import numpy as np
import onnxruntime as ort

from nicomover import setAngle, enableTorque, park, move_to_posture

SCREEN_SIZE = (2400, 1350)
ARM_DOFS = ['r_shoulder_z', 'r_shoulder_y', 'r_arm_x', 'r_elbow_y', 'r_wrist_z', 'r_wrist_x', 'r_indexfinger_x']
DOFS = ARM_DOFS + ['head_z', 'head_y']  # the head follows the finger

DRAW_SPACING = 8.0       # distance between drawing points (px)
DRAW_SPEED = 120.0       # finger speed while drawing (px/s)
MAX_JOINT_SPEED = 0.03
MIN_JOINT_SPEED = 0.005
LIFT_ELBOW = 30.0        # degrees the elbow is raised to lift the finger

MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'nico-touch-right-arm.onnx')
touch_model = ort.InferenceSession(MODEL_PATH, providers=['CPUExecutionProvider'])


def points2postures(points, resolution=SCREEN_SIZE):
    """Return one posture (9 angles) per reachable point. Unreachable points are skipped."""
    inputs = np.asarray(points, np.float32) / np.array([resolution], np.float32)
    outputs = touch_model.run(None, {'input': inputs})[0]
    postures = []
    for angles, (x, y) in zip(outputs, inputs):
        if angles[3] > 1.0:  # elbow out of range: NICO cannot reach this point
            continue
        angles[5] = min(angles[5], 1.0)  # limit the wrist
        head = [(x - 0.5) * 35, (y - 0.5) * 5 - 30]
        postures.append([float(a) for a in angles[:7] * 180] + head)
    return postures


def lifted(posture):
    posture = list(posture)
    posture[3] -= LIFT_ELBOW
    return posture


def move_arm(posture):
    move_to_posture(dict(zip(DOFS, posture)), speed=MAX_JOINT_SPEED, wait=True)


def form_hand():
    """Close the hand and point with the index finger."""
    hand = {'r_thumb_z': -70.0, 'r_thumb_x': 26.0, 'r_indexfinger_x': -180.0, 'r_middlefingers_x': 172.0}
    move_to_posture(hand, speed=0.04)


def get_ready():
    """Move both arms to a safe position above the screen."""
    setAngle('r_elbow_y', 55.0, speed=0.04)
    time.sleep(1)
    left = {'l_shoulder_z': -25.0, 'l_shoulder_y': 9.0, 'l_arm_x': 5.0, 'l_elbow_y': 96.0,
            'l_wrist_z': -13.0, 'l_wrist_x': 53.0}
    move_to_posture(left, speed=0.04)
    right = {'r_shoulder_z': 13.0, 'r_shoulder_y': 24.0, 'r_arm_x': 13.0, 'r_elbow_y': 93.0,
             'r_wrist_z': 122.0, 'r_wrist_x': 180.0, 'head_z': 1.0, 'head_y': -40.0}
    move_to_posture(right, speed=0.04, wait=True)


def densify(points, spacing=DRAW_SPACING):
    """Add points along each segment so they are at most `spacing` px apart."""
    dense = [tuple(points[0])]
    for a, b in zip(points, points[1:]):
        steps = max(1, math.ceil(math.dist(a, b) / spacing))
        dense += [(a[0] + (b[0] - a[0]) * i / steps, a[1] + (b[1] - a[1]) * i / steps) for i in range(1, steps + 1)]
    return dense


def stream_step(previous, posture, step_time):
    """Move all joints so that they arrive at the next posture at the same time."""
    largest = max(abs(b - a) for a, b in zip(previous, posture))
    duration = max(step_time, largest / (1260 * MAX_JOINT_SPEED))
    for dof, a, b in zip(DOFS, previous, posture):
        speed = abs(b - a) / (1260 * duration)
        setAngle(dof, b, speed=min(max(speed, MIN_JOINT_SPEED), MAX_JOINT_SPEED))
    time.sleep(duration)


def draw_trajectories(trajectories):
    """Draw each trajectory (a list of (x, y) screen points) as one continuous stroke."""
    enableTorque()
    form_hand()
    get_ready()
    step_time = DRAW_SPACING / DRAW_SPEED
    for trajectory in trajectories:
        postures = points2postures(densify(trajectory))
        if not postures:
            continue
        move_arm(lifted(postures[0]))
        time.sleep(0.7)
        move_arm(postures[0])
        for previous, posture in zip(postures, postures[1:]):
            stream_step(previous, posture, step_time)
        time.sleep(0.3)
        move_arm(lifted(postures[-1]))
        get_ready()
    park()
