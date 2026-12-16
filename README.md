# NICO plays tic-tac-toe

NICO plays tic-tac-toe with you on its touchscreen. You always start: draw an
**X** or an **O** in any cell. NICO recognises which sign you drew and plays the
other one, drawing it with its own finger.

## Requirements

- **Windows** is recommended (on Windows the touch window does not steal the keyboard focus).
- The **touchscreen** connected as the **second display** (e.g. over HDMI). The window fills that monitor at its real
  resolution; the game draws in 2400 × 1350 coordinates and the picture is scaled to fit.
- **Python 3.9 or newer**.
- For the real robot: the **nicomotion** library from the official NICO software
  (https://github.com/knowledgetechnologyuhh/NICO-software). If it is not installed,
  the program starts in **simulator mode** automatically.

## Installation

```
git clone https://github.com/marcosgr5/NicoTicTacToe.git
cd NicoTicTacToe
python -m venv .venv
.venv\Scripts\activate        # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
```

## How to play

```
python play_tictactoe.py
```

1. NICO says hello and the grid appears.
2. **First turn (always yours):** draw an X or an O in a cell and lift your finger.
   After 1.5 s without touching, NICO recognises the sign and says which one it
   will use (for example: "You chose O, so I will be X").
3. **Next turns:** draw your sign in another cell. You must keep the sign of your first
   move: if you started with O and draw an X, NICO erases it and asks you to draw an O.
4. **Your drawings stay exactly as you drew them.** Only NICO's moves are replaced
   by a clean X or O once it has finished drawing.
5. **Touches are drawn as connected lines.** Points are joined only within the same
   stroke, so the two lines of an X are never joined to each other. If the finger
   briefly loses contact in the middle of a line (NICO's finger is not very precise),
   the small gap is filled in; a real new stroke, far away or much later, starts
   separately.
6. **NICO's turn:** it draws its sign with its arm. Each line is split into points
   8 px apart and all joints are timed to reach every point together, so the finger
   glides along the line instead of stopping and jerking at each point.
7. When the game ends, a yellow line marks the three in a row and a new game starts.

The status message is shown at the bottom of the screen, centred under the board.

To quit: `Ctrl + C` in the terminal.

## Settings

| What | Where | Default |
|---|---|---|
| Difficulty (`skill`, 0 to 1; 1 = unbeatable) | `play_tictactoe.py` | 1.0 |
| Grid position (`GRID_LEFT`, `GRID_TOP`) | `tictactoe.py` | 700, 350 |
| Screen mirroring (`SCREEN_FLIP_X`, `SCREEN_FLIP_Y`) | set by `calibrate_screen.py` | `False`, `False` |
| Text rotated 180° (`TEXT_ROTATED_180`) | `tictactoe.py` | `True` |
| Robot axes reversed (`ROBOT_FLIP_X`, `ROBOT_FLIP_Y`) | set by `calibrate_robot.py` | `True`, `True` |
| Pause that ends your move (`human_idle`) | `play_tictactoe.py` / `TicTacToeAgent.py` | 1.5 s |
| Gap filled inside your stroke (`HUMAN_BRIDGE`: seconds, pixels) | `TouchAgent.py` | 0.4 s, 40 px |
| Gap filled inside NICO's stroke (`ROBOT_BRIDGE`: seconds, pixels) | `TouchAgent.py` | 2.0 s, 120 px |
| Longest jump drawn as a line (`MAX_SEGMENT`) | `TouchAgent.py` | 150 px |
| Distance between NICO's drawing points (`DRAW_SPACING`) | `drawingExecution.py` | 8 px |
| NICO's drawing speed (`DRAW_SPEED`) | `drawingExecution.py` | 120 px/s |
| Fastest joint speed while drawing (`MAX_JOINT_SPEED`) | `drawingExecution.py` | 0.03 |

## Orientation (calibration)

Three coordinate systems must agree:

1. **The touch panel:** where a touch is registered. The game works in this system.
2. **The image:** where something is drawn. On this screen it matches the touch panel.
3. **NICO's arm:** where its model aims. Both axes are reversed:
   x becomes 2400 − x and y becomes 1350 − y (`ROBOT_FLIP_X = True`, `ROBOT_FLIP_Y = True`).

The text is also rotated 180° (`TEXT_ROTATED_180 = True`) because you sit opposite
the robot.

The defaults already match this setup. If something is mirrored again, measure it
instead of guessing:

```
python calibrate_screen.py
```

You touch two circles. It saves `screen_calibration.json`. Then, for 30 s, the trace
must appear right under your finger.

```
python calibrate_robot.py
```

NICO taps two points by itself and the screen records where it really touched. It
saves `robot_calibration.json` and prints the remaining error in pixels; if it is
larger than half a cell, it warns you.

To go back to the defaults, delete both `.json` files. **A `.json` file from an older
calibration overrides the defaults**, so delete it after updating.

## Files

| File | Purpose |
|---|---|
| `play_tictactoe.py` | Starts the game |
| `calibrate_screen.py` | Measures whether the image matches the touch panel (you touch) |
| `calibrate_robot.py` | Measures whether the robot's axes are reversed (NICO touches) |
| `TicTacToeAgent.py` | Runs the turns, speech and the robot's drawing |
| `tictactoe.py` | Rules, AI (minimax), grid geometry and calibration settings |
| `sign_recognition.py` | Recognises X (or +) vs O: an X has ink in its centre, an O does not |
| `TouchAgent.py` | Touch window: reads touches and draws the board |
| `drawingExecution.py` | Turns screen points into arm movements |
| `nico-touch-right-arm.onnx` | Pretrained neural network: screen point -> right arm joint angles |
| `nicomover.py`, `headlimiter.py` | Motor control and head limits |
| `nicodummy.py`, `simulator.py` | Simulated robot (downloads the 3D model the first time) |
| `nico_humanoid_upper_rh7d_ukba.json` | Motor configuration of the real robot |
| `agentspace.py` | Small agent system (threads + shared blackboard `space`) |
| `tests/` | Unit tests for the rules, the AI and the X / O recognition |

## How X / O recognition works

The strokes are resampled so that points are evenly spaced. If at least 8 % of the
ink lies in the middle quarter of the sign, it is an X (the two lines cross there);
otherwise it is an O (a ring is empty in the middle). Tune `CENTER_INK_MIN` in
`sign_recognition.py` if needed.

## Tests

The game logic can be tested without the robot or the touchscreen:

```
python -m unittest discover -s tests -v
```

## Notes

- NICO's messages are shown at the bottom of the screen and printed in the terminal.
- In simulator mode, the NICO 3D model is downloaded from agentspace.org the first
  time (internet required). It is saved next to the code and ignored by git.
- The calibration files (`screen_calibration.json`, `robot_calibration.json`) are
  specific to each setup and are not committed.
