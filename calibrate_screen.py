"""Check whether the image is mirrored compared to the touch panel: you touch two circles."""
import time
import pygame
import tictactoe as ttt
from TouchAgent import open_touch_window, show_frame

W, H = ttt.SCREEN_WIDTH, ttt.SCREEN_HEIGHT
TARGETS = [(600, 300), (1800, 1000)]
COLORS = [(255, 80, 80), (80, 255, 80)]
TEST_SECONDS = 30
window = None


def show_text(display, font, text):
    rendered = font.render(text, True, (255, 255, 255))
    if ttt.TEXT_ROTATED_180:
        rendered = pygame.transform.rotate(rendered, 180)
    center = ttt.status_text_center(rendered.get_height())
    display.blit(rendered, rendered.get_rect(center=(int(center[0]), int(center[1]))))


def draw_target(display, center, color):
    x, y = center
    pygame.draw.circle(display, color, center, 70, 8)
    pygame.draw.line(display, color, (x - 100, y), (x + 100, y), 4)
    pygame.draw.line(display, color, (x, y - 100), (x, y + 100), 4)


def wait_touch(timeout=None):
    start = time.time()
    while timeout is None or time.time() - start < timeout:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                return 'quit'
            if event.type == pygame.FINGERDOWN:
                return (event.x * W, event.y * H)
        time.sleep(0.01)
    return None


def calibrate(display, font):
    touches = []
    for number, (target, color) in enumerate(zip(TARGETS, COLORS), start=1):
        display.fill((0, 0, 0))
        draw_target(display, target, color)
        show_text(display, font, f"Touch the centre of circle {number} of 2")
        show_frame(window, display)
        print(f"Touch the centre of circle {number} of 2")
        touch = wait_touch()
        if touch == 'quit':
            return None
        print(f"  touch received at {tuple(round(v) for v in touch)}")
        touches.append(touch)
        time.sleep(0.8)
        pygame.event.clear()
    return ttt.detect_flips(TARGETS, touches)


def test_drawing(display, font):
    canvas = pygame.Surface((W, H))
    start = time.time()
    color = (0, 255, 255)
    while time.time() - start < TEST_SECONDS:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                return
            if event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION):
                pygame.draw.circle(canvas, color, (int(event.x * W), int(event.y * H)), 6)
        display.blit(pygame.transform.flip(canvas, ttt.SCREEN_FLIP_X, ttt.SCREEN_FLIP_Y), (0, 0))
        remaining = int(TEST_SECONDS - (time.time() - start))
        show_text(display, font, f"Draw: the trace must appear under your finger ({remaining} s)")
        show_frame(window, display)
        time.sleep(0.02)


def main():
    global window
    pygame.init()
    font = pygame.font.SysFont('Comic Sans MS', 60)
    window = open_touch_window()
    display = pygame.Surface((W, H))  # we draw in game coordinates, show_frame() scales it
    result = calibrate(display, font)
    if result is None:
        print("Calibration cancelled. Nothing was changed.")
        pygame.quit()
        return None
    flip_x, flip_y = result
    ttt.save_screen_calibration(flip_x, flip_y, ttt.TEXT_ROTATED_180)
    print(f"Saved to {ttt.CALIBRATION_FILE}: flip_x={flip_x}, flip_y={flip_y}")
    test_drawing(display, font)
    pygame.quit()
    return result


if __name__ == "__main__":
    main()
