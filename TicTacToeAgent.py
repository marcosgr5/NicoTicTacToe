"""Runs the game: turns, speech, recognising the player's sign and NICO's drawing."""
import threading
import time

from agentspace import Agent, space, Trigger
import tictactoe as ttt
from sign_recognition import recognize_mark

TEXTS = {
    'welcome': "Let's play tic-tac-toe!",
    'first_turn': "You start. Draw an X or an O in any cell.",
    'you_are_x': "You chose X, so I will be O.",
    'you_are_o': "You chose O, so I will be X.",
    'your_turn': "Your turn.",
    'my_turn': "My turn. Let me think.",
    'taken': "That cell is already taken. Try another one.",
    'outside': "Please draw inside the grid.",
    'wrong_x': "That is not an X. You are playing with X, please draw an X.",
    'wrong_o': "That is not an O. You are playing with O, please draw an O.",
    'robot_wins': "I win! Good game.",
    'human_wins': "You win! Well played.",
    'draw': "It's a draw.",
    'again': "Let's play again.",
}


def robot_draw(trajectories):
    from drawingExecution import draw_trajectories
    draw_trajectories(trajectories)


class TicTacToeAgent(Agent):

    def __init__(self, skill=1.0, human_idle=1.5, robot_settle=1.0, pause_after_game=6.0, read_pause=2.0):
        self.skill = skill                        # 0..1, 1 = always plays the best move
        self.human_idle = human_idle              # seconds without touching that end the human move
        self.robot_settle = robot_settle
        self.pause_after_game = pause_after_game
        self.read_pause = read_pause
        super().__init__()

    def init(self):
        self.lock = threading.Lock()
        self.accepting = False
        self.strokes = []
        self.last_touch = 0.0
        self.view_version = 0
        self.ink_seq = 0
        self.ink_log = []
        self.robot_mark = None
        self.check_reach()
        space.attach_trigger('touch_down', self, Trigger.NAMES_AND_VALUES)
        space.attach_trigger('touch', self, Trigger.NAMES_AND_VALUES)
        self.loopit = True

    def check_reach(self):
        """Warn if NICO's arm cannot reach every cell of the grid."""
        from drawingExecution import points2postures
        unreachable = []
        for cell in range(9):
            points = ttt.robot_trajectories([ttt.circle_trajectory(cell)])[0]
            if len(points2postures(points)) < len(points):
                unreachable.append(cell)
        if unreachable:
            print('WARNING: NICO cannot fully reach cells', unreachable,
                  '- move the grid with GRID_LEFT / GRID_TOP in tictactoe.py')

    def senseSelectAct(self):
        """Collect the touches of the human, split into strokes."""
        item = self.triggered()
        if not isinstance(item, tuple) or item[1] is None:
            return
        name, (x, y) = item
        with self.lock:
            if not self.accepting:
                return
            if name == 'touch_down' or not self.strokes:
                self.strokes.append([])
            if name == 'touch':
                self.strokes[-1].append((x * ttt.SCREEN_WIDTH, y * ttt.SCREEN_HEIGHT))
            self.last_touch = time.time()

    def loop(self):
        self.play_game()

    def say(self, key, pause=None):
        """The message is shown on the screen (see show); here we print it and give time to read it."""
        print('NICO:', TEXTS[key])
        time.sleep(self.read_pause if pause is None else pause)

    def show(self, board, status_key, line=None, ink=None):
        """Send the board to the TouchAgent. `ink` is 'keep', 'discard' or 'clear' for the human's ink."""
        if ink:
            self.ink_seq += 1
            self.ink_log = (self.ink_log + [(self.ink_seq, ink)])[-50:]
        self.view_version += 1
        space['tictactoe_view'] = {
            'version': self.view_version,
            'board': list(board),
            'clean_cells': [cell for cell, mark in enumerate(board) if self.robot_mark and mark == self.robot_mark],
            'line': line,
            'status': TEXTS[status_key],
            'ink_log': list(self.ink_log),
        }

    def listen(self, on):
        with self.lock:
            self.accepting = on
            self.strokes = []

    def play_game(self):
        board = ttt.empty_board()
        human_mark = None
        self.robot_mark = None
        self.show(board, 'welcome', ink='clear')
        self.say('welcome')
        human_turn = True
        result, line = None, None
        while not self.stopped:
            if human_turn:
                move = self.human_move(board, 'first_turn' if human_mark is None else 'your_turn', human_mark)
                if move is None:
                    return
                cell, mark = move
                if human_mark is None:  # the first sign decides who is X and who is O
                    human_mark = mark
                    self.robot_mark = ttt.other(mark)
                    key = 'you_are_x' if mark == ttt.X else 'you_are_o'
                    board[cell] = human_mark
                    self.show(board, key, ink='keep')
                    self.say(key)
                else:
                    board[cell] = human_mark
                    self.show(board, 'my_turn', ink='keep')
            else:
                cell = self.robot_move(board)
                board[cell] = self.robot_mark
                self.show(board, 'your_turn', ink='discard')
            result, line = ttt.winner(board)
            if result is not None:
                break
            human_turn = not human_turn
        if result is None:
            return
        if result == ttt.DRAW:
            key = 'draw'
        else:
            key = 'human_wins' if result == human_mark else 'robot_wins'
        self.show(board, key, line)
        self.say(key)
        time.sleep(self.pause_after_game)
        self.say('again')

    def human_move(self, board, status_key, expected_mark=None):
        """Wait until the human draws their sign in a free cell. Returns (cell, mark).
        After the first move the human must keep drawing the same sign (`expected_mark`)."""
        self.show(board, status_key, ink='discard')
        self.listen(True)
        self.say(status_key, 0.5)
        while not self.stopped:
            time.sleep(0.1)
            with self.lock:
                if not any(self.strokes) or time.time() - self.last_touch < self.human_idle:
                    continue
                strokes = [stroke for stroke in self.strokes if stroke]
                self.strokes = []
            cell = ttt.cell_from_points([p for stroke in strokes for p in stroke])
            mark, info = recognize_mark(strokes)
            print('recognized', mark, '-', info.get('reason', ''))
            if cell is None:
                problem = 'outside'
            elif board[cell] != ttt.EMPTY:
                problem = 'taken'
            elif expected_mark is not None and mark != expected_mark:
                problem = 'wrong_x' if expected_mark == ttt.X else 'wrong_o'
            else:
                self.listen(False)
                return cell, mark
            # wrong move: erase the ink and ask again
            self.listen(False)
            self.show(board, problem, ink='discard')
            self.listen(True)
            self.say(problem)
        return None

    def robot_move(self, board):
        self.listen(False)
        self.show(board, 'my_turn')
        self.say('my_turn', 0.5)
        cell = ttt.choose_move(board, self.robot_mark, self.skill)
        space(priority=5)['dontLook'] = True  # touches now come from NICO's finger
        try:
            robot_draw(ttt.robot_trajectories(ttt.mark_trajectories(self.robot_mark, cell)))
        finally:
            space(priority=5)['dontLook'] = None
        time.sleep(self.robot_settle)
        return cell
