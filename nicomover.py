"""Motor control for NICO. Falls back to the simulator if the real robot is not available."""
import os
import time

from headlimiter import head_z_limits

try:
    from nicomotion.Motion import Motion
    MOTOR_CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'nico_humanoid_upper_rh7d_ukba.json')
    robot = Motion(motorConfig=MOTOR_CONFIG)
    simulated = False
    print('robot ready')
except Exception as error:
    print('real robot not available (', error, ') - using the simulator')
    from nicodummy import DummyRobot
    robot = DummyRobot()
    simulated = True

PARK_POSTURE = {
    'l_shoulder_z': 0.0, 'l_shoulder_y': 0.0, 'l_arm_x': 0.0, 'l_elbow_y': 89.0,
    'l_wrist_z': 0.0, 'l_wrist_x': -56.0, 'l_thumb_z': -57.0, 'l_thumb_x': -180.0,
    'l_indexfinger_x': -180.0, 'l_middlefingers_x': -180.0,
    'r_shoulder_z': 0.0, 'r_shoulder_y': 0.0, 'r_arm_x': 0.0, 'r_elbow_y': 89.0,
    'r_wrist_z': 0.0, 'r_wrist_x': -56.0, 'r_thumb_z': -57.0, 'r_thumb_x': -180.0,
    'r_indexfinger_x': -180.0, 'r_middlefingers_x': -180.0,
    'head_z': 0.0, 'head_y': 0.0,
}


def enableTorque():
    for dof in robot.getJointNames():
        if dof != 'timestamp':
            robot.enableTorque(dof)


def getAngle(dof):
    return robot.getAngle(dof)


def setAngle(dof, angle, speed=0.04):
    """Like robot.setAngle, but keeps the head away from the shoulder counterweights."""
    if dof == 'head_z':
        low, high = head_z_limits(getAngle('head_y'))
        angle = min(max(angle, low), high)
    if dof == 'head_y':
        current_y, z = getAngle('head_y'), getAngle('head_z')
        for _ in range(5):  # move less down until the current head_z is allowed
            low, high = head_z_limits(angle)
            if low <= z <= high:
                break
            angle = 0.75 * angle + 0.25 * current_y
        else:
            return
    robot.setAngle(dof, float(angle), speed)


def move_to_posture(posture, speed=0.04, wait=False):
    """Send all joints to `posture` (dict dof -> angle). With wait=True, sleep until they arrive."""
    start = {dof: getAngle(dof) for dof in posture}
    for dof, angle in posture.items():
        setAngle(dof, angle, speed)
    if wait:
        time.sleep(max(abs(start[dof] - posture[dof]) for dof in posture) / (1260 * speed))


def park():
    move_to_posture(PARK_POSTURE)
