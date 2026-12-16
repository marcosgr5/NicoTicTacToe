"""Tic-tac-toe rules, the computer player (minimax) and the grid geometry on the screen."""
import json
import math
import os
import random
from functools import lru_cache

SCREEN_WIDTH = 2400
SCREEN_HEIGHT = 1350

# Orientation defaults. calibrate_screen.py / calibrate_robot.py can override them with json files.
SCREEN_FLIP_X = False    # image mirrored compared to the touch panel
SCREEN_FLIP_Y = False
TEXT_ROTATED_180 = True  # the player sits opposite the robot
ROBOT_FLIP_X = True      # NICO's arm model uses reversed axes
ROBOT_FLIP_Y = True

FOLDER = os.path.dirname(os.path.abspath(__file__))
CALIBRATION_FILE = os.path.join(FOLDER, 'screen_calibration.json')
ROBOT_CALIBRATION_FILE = os.path.join(FOLDER, 'robot_calibration.json')


def load_settings(path):
    """Overwrite the module settings above with the values saved in `path`, if it exists."""
    if not os.path.exists(path):
        return
    try:
        with open(path) as f:
            globals().update({name.upper(): bool(value) for name, value in json.load(f).items()})
    except (OSError, ValueError):
        print('WARNING: ignoring damaged file', path)


def save_settings(path, **settings):
    globals().update({name.upper(): bool(value) for name, value in settings.items()})
    with open(path, 'w') as f:
        json.dump({name: bool(value) for name, value in settings.items()}, f, indent=2)


def save_screen_calibration(flip_x, flip_y, text_rotated_180):
    save_settings(CALIBRATION_FILE, screen_flip_x=flip_x, screen_flip_y=flip_y, text_rotated_180=text_rotated_180)


def save_robot_calibration(flip_x, flip_y):
    save_settings(ROBOT_CALIBRATION_FILE, robot_flip_x=flip_x, robot_flip_y=flip_y)


def detect_flips(targets, touches):
    """For each axis, check whether the touches fit the targets better as they are or mirrored."""
    keep_x = sum(abs(t[0] - p[0]) for t, p in zip(touches, targets))
    flip_x = sum(abs(t[0] - (SCREEN_WIDTH - p[0])) for t, p in zip(touches, targets))
    keep_y = sum(abs(t[1] - p[1]) for t, p in zip(touches, targets))
    flip_y = sum(abs(t[1] - (SCREEN_HEIGHT - p[1])) for t, p in zip(touches, targets))
    return bool(flip_x < keep_x), bool(flip_y < keep_y)


load_settings(CALIBRATION_FILE)
load_settings(ROBOT_CALIBRATION_FILE)

# grid placed at the bottom centre of the screen (closest to NICO)
GRID_SIZE = 1000
GRID_LEFT = (SCREEN_WIDTH - GRID_SIZE) // 2
GRID_TOP = SCREEN_HEIGHT - GRID_SIZE
CELL_SIZE = GRID_SIZE / 3

X = 'X'
O = 'O'
EMPTY = ' '
DRAW = 'draw'

LINES = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6),
]


def empty_board():
    return [EMPTY] * 9


def other(mark):
    return X if mark == O else O


def legal_moves(board):
    return [i for i, mark in enumerate(board) if mark == EMPTY]


def winner(board):
    for a, b, c in LINES:
        if board[a] != EMPTY and board[a] == board[b] == board[c]:
            return board[a], (a, b, c)
    if EMPTY not in board:
        return DRAW, None
    return None, None


def _play(board, cell, player):
    return board[:cell] + (player,) + board[cell + 1:]


@lru_cache(maxsize=None)
def _minimax(board, to_move, me):
    """Score of `board` for player `me`. Faster wins score higher."""
    result, _ = winner(board)
    if result == DRAW:
        return 0
    if result is not None:
        bonus = 1 + board.count(EMPTY)
        return bonus if result == me else -bonus
    scores = [_minimax(_play(board, i, to_move), other(to_move), me) for i in legal_moves(board)]
    return max(scores) if to_move == me else min(scores)


def best_moves(board, player):
    board = tuple(board)
    scored = [(_minimax(_play(board, i, player), other(player), player), i) for i in legal_moves(board)]
    top = max(score for score, _ in scored)
    return [i for score, i in scored if score == top]


def winning_moves(board, player):
    board = tuple(board)
    return [i for i in legal_moves(board) if winner(_play(board, i, player))[0] == player]


def choose_move(board, player, skill=1.0, rng=random):
    """Always take a win; otherwise play the best move with probability `skill`, else a random one."""
    moves = legal_moves(board)
    if not moves:
        return None
    wins = winning_moves(board, player)
    if wins:
        return rng.choice(wins)
    if rng.random() < skill:
        return rng.choice(best_moves(board, player))
    return rng.choice(moves)


def cell_center(cell):
    row, col = divmod(cell, 3)
    return (GRID_LEFT + (col + 0.5) * CELL_SIZE, GRID_TOP + (row + 0.5) * CELL_SIZE)


def cell_at(x, y):
    col = math.floor((x - GRID_LEFT) / CELL_SIZE)
    row = math.floor((y - GRID_TOP) / CELL_SIZE)
    if 0 <= col < 3 and 0 <= row < 3:
        return row * 3 + col
    return None


def cell_from_points(points):
    votes = [0] * 9
    for x, y in points:
        cell = cell_at(x, y)
        if cell is not None:
            votes[cell] += 1
    if max(votes) == 0:
        return None
    return votes.index(max(votes))


def grid_lines():
    lines = []
    for i in range(1, 3):
        x = GRID_LEFT + i * CELL_SIZE
        lines.append(((x, GRID_TOP), (x, GRID_TOP + GRID_SIZE)))
        y = GRID_TOP + i * CELL_SIZE
        lines.append(((GRID_LEFT, y), (GRID_LEFT + GRID_SIZE, y)))
    return lines


def circle_trajectory(cell, radius_ratio=0.3, num_points=24):
    cx, cy = cell_center(cell)
    radius = CELL_SIZE * radius_ratio
    return [
        (cx + radius * math.cos(2 * math.pi * i / num_points),
         cy + radius * math.sin(2 * math.pi * i / num_points))
        for i in range(num_points + 1)
    ]


def cross_trajectories(cell, half_ratio=0.3, steps=4):
    cx, cy = cell_center(cell)
    h = CELL_SIZE * half_ratio
    first = [(cx - h + 2 * h * k / steps, cy - h + 2 * h * k / steps) for k in range(steps + 1)]
    second = [(cx + h - 2 * h * k / steps, cy - h + 2 * h * k / steps) for k in range(steps + 1)]
    return [first, second]


def mark_trajectories(mark, cell):
    if mark == O:
        return [circle_trajectory(cell)]
    return cross_trajectories(cell)


def to_display(point):
    x, y = point
    if SCREEN_FLIP_X:
        x = SCREEN_WIDTH - x
    if SCREEN_FLIP_Y:
        y = SCREEN_HEIGHT - y
    return (x, y)


def to_viewer(point):
    x, y = point
    if TEXT_ROTATED_180:
        return (SCREEN_WIDTH - x, SCREEN_HEIGHT - y)
    return (x, y)


def status_text_center(text_height, margin=40):
    corners = [to_viewer(to_display(p)) for p in ((GRID_LEFT, GRID_TOP), (GRID_LEFT + GRID_SIZE, GRID_TOP + GRID_SIZE))]
    viewer_x = (corners[0][0] + corners[1][0]) / 2
    viewer_y = SCREEN_HEIGHT - margin - text_height / 2
    return to_viewer((viewer_x, viewer_y))


def to_robot(point):
    """Screen coordinates -> coordinates used by NICO's arm model."""
    x, y = point
    if ROBOT_FLIP_X:
        x = SCREEN_WIDTH - x
    if ROBOT_FLIP_Y:
        y = SCREEN_HEIGHT - y
    return (x, y)


def robot_trajectories(trajectories):
    return [[to_robot(point) for point in trajectory] for trajectory in trajectories]
