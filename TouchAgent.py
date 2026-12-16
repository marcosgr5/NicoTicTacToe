"""Touch window: reads the touchscreen and draws the board, the ink and the status text."""
import math
import sys
import time
import pygame

from agentspace import Agent, space
import tictactoe as ttt

GRID_COLOR = (255, 255, 255)
X_COLOR = (80, 80, 255)
O_COLOR = (255, 80, 80)
WIN_COLOR = (255, 255, 0)
BLACK = (0, 0, 0)
INK_COLORS = [(255, 0, 0), (0, 255, 0), (0, 255, 255), (80, 80, 255)]
INK_RADIUS = 3
MAX_SEGMENT = 150          # longer jumps are not drawn as a line
HUMAN_BRIDGE = (0.4, 40)   # (seconds, px) gap filled inside a human stroke
ROBOT_BRIDGE = (2.0, 120)  # (seconds, px) gap filled inside NICO's stroke


def new_layer(size, transparent=True):
    layer = pygame.Surface(size)
    layer.fill(BLACK)
    if transparent:
        layer.set_colorkey(BLACK)
    return layer


class InkTracker:
    """Joins touch points into strokes and gives each stroke its own colour."""

    def __init__(self):
        self.color_index = 0
        self.fingers = {}    # finger id -> (last position, colour)
        self.last_up = None  # (position, colour, time) of the last lifted finger

    def next_color(self):
        self.color_index += 1
        return INK_COLORS[self.color_index % len(INK_COLORS)]

    def down(self, finger, position, now, robot):
        """Returns (colour, segments to draw, is_new_stroke)."""
        max_time, max_distance = ROBOT_BRIDGE if robot else HUMAN_BRIDGE
        last, self.last_up = self.last_up, None
        if last and now - last[2] <= max_time and math.dist(position, last[0]) <= max_distance:
            # the finger only lost contact for a moment: continue the same stroke
            self.fingers[finger] = (position, last[1])
            return last[1], [(last[0], position)], False
        color = self.next_color()
        self.fingers[finger] = (position, color)
        return color, [], True

    def motion(self, finger, position, now, robot):
        if finger not in self.fingers:
            return self.down(finger, position, now, robot)
        previous, color = self.fingers[finger]
        self.fingers[finger] = (position, color)
        segments = [(previous, position)] if math.dist(previous, position) <= MAX_SEGMENT else []
        return color, segments, False

    def up(self, finger, now):
        if finger in self.fingers:
            position, color = self.fingers.pop(finger)
            self.last_up = (position, color, now)


class Board:
    """The picture on the screen, made of layers: grid + marks, kept ink, current ink, win line."""

    def __init__(self, size, font):
        self.font = font
        self.status = None
        self.screen = new_layer(size, transparent=False)
        self.base = new_layer(size, transparent=False)
        self.kept_ink = new_layer(size)
        self.pending_ink = new_layer(size)
        self.overlay = new_layer(size)
        self.last_ink_seq = 0
        self.draw_grid()
        self.compose()

    def compose(self):
        for layer in (self.base, self.kept_ink, self.pending_ink, self.overlay):
            self.screen.blit(layer, (0, 0))

    def present(self, window):
        frame = pygame.transform.flip(self.screen, ttt.SCREEN_FLIP_X, ttt.SCREEN_FLIP_Y)
        if self.status:
            text = self.font.render(self.status, True, GRID_COLOR)
            if ttt.TEXT_ROTATED_180:
                text = pygame.transform.rotate(text, 180)
            x, y = ttt.status_text_center(text.get_height())
            frame.blit(text, text.get_rect(center=(int(x), int(y))))
        show_frame(window, frame)

    def draw_grid(self):
        for start, end in ttt.grid_lines():
            pygame.draw.line(self.base, GRID_COLOR, start, end, 8)

    def draw_mark(self, mark, cell):
        cx, cy = ttt.cell_center(cell)
        h = ttt.CELL_SIZE * 0.3
        if mark == ttt.X:
            pygame.draw.line(self.base, X_COLOR, (cx - h, cy - h), (cx + h, cy + h), 14)
            pygame.draw.line(self.base, X_COLOR, (cx + h, cy - h), (cx - h, cy + h), 14)
        elif mark == ttt.O:
            pygame.draw.circle(self.base, O_COLOR, (int(cx), int(cy)), int(h), 14)

    def draw_ink(self, segments, position, color):
        for layer in (self.pending_ink, self.screen):
            for start, end in segments:
                pygame.draw.line(layer, color, start, end, INK_RADIUS * 2)
                pygame.draw.circle(layer, color, start, INK_RADIUS)
            pygame.draw.circle(layer, color, position, INK_RADIUS)

    def apply_ink_log(self, log):
        """Ink actions from the game: 'keep' the current ink, 'discard' it or 'clear' everything."""
        if log and max(seq for seq, _ in log) < self.last_ink_seq:
            self.last_ink_seq = 0  # the game was restarted
        for seq, action in log:
            if seq <= self.last_ink_seq:
                continue
            self.last_ink_seq = seq
            if action == 'keep':
                self.kept_ink.blit(self.pending_ink, (0, 0))
            if action == 'clear':
                self.kept_ink.fill(BLACK)
            self.pending_ink.fill(BLACK)

    def render(self, view):
        self.apply_ink_log(view.get('ink_log') or [])
        self.base.fill(BLACK)
        self.draw_grid()
        for cell in view['clean_cells']:
            self.draw_mark(view['board'][cell], cell)
        self.overlay.fill(BLACK)
        if view.get('line'):
            a, _, c = view['line']
            pygame.draw.line(self.overlay, WIN_COLOR, ttt.cell_center(a), ttt.cell_center(c), 18)
        self.compose()
        self.status = view.get('status')


def make_dpi_aware():
    """On Windows, use real pixels. Without this, Windows display scaling (e.g. 150 %)
    makes the window bigger than the screen and stretches the picture."""
    if sys.platform == 'win32':
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()


def open_touch_window():
    """Open a borderless window that exactly covers the touchscreen (the second monitor).

    The game always works in SCREEN_WIDTH x SCREEN_HEIGHT coordinates; show_frame()
    scales the picture to the real resolution of the monitor, so nothing is cut or stretched.
    """
    make_dpi_aware()
    pygame.display.init()
    sizes = pygame.display.get_desktop_sizes()
    index = 1 if len(sizes) > 1 else 0  # use the second monitor if there is one
    window = pygame.display.set_mode(sizes[index], flags=pygame.NOFRAME, display=index)
    for event_type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONUP, pygame.MOUSEBUTTONDOWN):
        pygame.event.set_blocked(event_type)
    return window


def show_frame(window, frame):
    """Draw a SCREEN_WIDTH x SCREEN_HEIGHT picture scaled to the window."""
    if frame.get_size() != window.get_size():
        frame = pygame.transform.smoothscale(frame, window.get_size())
    window.blit(frame, (0, 0))
    pygame.display.flip()


def make_window_not_steal_focus():
    """On Windows, keep the keyboard focus on the terminal when the screen is touched."""
    if sys.platform != 'win32':
        return
    import ctypes
    hwnd = pygame.display.get_wm_info()['window']
    GWL_EXSTYLE, WS_EX_NOACTIVATE = -20, 0x08000000
    styles = ctypes.windll.user32.GetWindowLongA(hwnd, GWL_EXSTYLE)
    ctypes.windll.user32.SetWindowLongA(hwnd, GWL_EXSTYLE, styles | WS_EX_NOACTIVATE)


class TouchAgent(Agent):

    def init(self):
        pygame.font.init()
        display = open_touch_window()
        pygame.display.set_caption("NICO's touchscreen")
        make_window_not_steal_focus()
        width, height = ttt.SCREEN_WIDTH, ttt.SCREEN_HEIGHT  # game coordinates

        board = Board((width, height), pygame.font.SysFont('Comic Sans MS', 60))
        tracker = InkTracker()
        board.present(display)
        last_version = None
        kinds = {pygame.FINGERDOWN: 'down', pygame.FINGERMOTION: 'motion', pygame.FINGERUP: 'up'}

        while not self.stopped:
            dirty = False
            view = space['tictactoe_view']
            if view is not None and view['version'] != last_version:
                last_version = view['version']
                board.render(view)
                dirty = True
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.stopped = True
                elif event.type in kinds:
                    kind, now = kinds[event.type], time.time()
                    if kind == 'up':
                        tracker.up(event.finger_id, now)
                        continue
                    position = (int(width * event.x), int(height * event.y))
                    robot = bool(space['dontLook'])  # NICO is drawing right now
                    step = tracker.down if kind == 'down' else tracker.motion
                    color, segments, new_stroke = step(event.finger_id, position, now, robot)
                    board.draw_ink(segments, position, color)
                    if new_stroke:
                        space['touch_down'] = (event.x, event.y)
                    space['touch'] = (event.x, event.y)
                    dirty = True
            if dirty:
                board.present(display)
            time.sleep(0.025)
        pygame.quit()

    def senseSelectAct(self):
        pass
