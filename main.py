"""
ASCII Camera — Live webcam-to-ASCII art renderer for the terminal.

Controls:
  q       — Quit
  i       — Toggle invert mode
  c       — Toggle color mode (neon green ↔ true ANSI color)
  +/-     — Increase / decrease density
  1-4     — Switch character sets
"""

import os
import sys
import time
import cv2
import numpy as np


# ---------------------------------------------------------------------------
# Character sets  (ordered dense → light so index 0 = darkest)
# ---------------------------------------------------------------------------
CHAR_SETS = {
    1: {
        "name": "Detailed",
        "chars": "$@B%8&WM#*oahkbdpqwmZO0QLCJUYXzcvunxrjft/\\|()1{}[]?-_+~<>i!lI;:,\"^`'. ",
    },
    2: {
        "name": "Simple",
        "chars": "@#S%?*+;:,. ",
    },
    3: {
        "name": "Blocks",
        "chars": "█▓▒░ ",
    },
    4: {
        "name": "Matrix",
        "chars": "ﾊﾐﾋｰｳｼﾅﾓﾆｻﾜﾂｵﾘｱﾎﾃﾏｹﾒｴｶｷﾑﾕﾗｾﾈｪｷﾌﾔｾﾖｵ01 ",
    },
}

# ---------------------------------------------------------------------------
# ANSI constants
# ---------------------------------------------------------------------------
RESET       = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"

# Neon phosphor green — the classic hacker terminal color
NEON_GREEN  = "\033[38;2;0;230;80m"

# Character cell aspect ratio  (width / height).
# Most monospace terminal fonts are roughly half as wide as they are tall.
CHAR_ASPECT = 0.5


# ---------------------------------------------------------------------------
# Terminal helpers
# ---------------------------------------------------------------------------
def get_terminal_size() -> tuple[int, int]:
    """Return (columns, rows) of the current terminal."""
    try:
        s = os.get_terminal_size()
        return s.columns, s.lines
    except OSError:
        return 80, 24


def setup_terminal() -> None:
    sys.stdout.write(HIDE_CURSOR)
    sys.stdout.write("\033[2J\033[H")   # clear once at startup
    sys.stdout.flush()


def restore_terminal() -> None:
    sys.stdout.write(SHOW_CURSOR)
    sys.stdout.write(RESET + "\n")
    sys.stdout.flush()


# ---------------------------------------------------------------------------
# Image processing helpers
# ---------------------------------------------------------------------------
def compute_render_size(
    frame_w: int, frame_h: int,
    max_cols: int, max_rows: int,
) -> tuple[int, int]:
    """
    Return (cols, rows) that fit inside (max_cols, max_rows) while preserving
    the webcam frame's aspect ratio, accounting for the non-square character cell.
    """
    # How many char rows does the frame need if we use max_cols?
    ideal_rows = int(max_cols * frame_h / frame_w * CHAR_ASPECT)

    if ideal_rows <= max_rows:
        return max_cols, ideal_rows
    else:
        # Rows are the limiting dimension — compute cols from rows
        ideal_cols = int(max_rows * frame_w / frame_h / CHAR_ASPECT)
        return min(ideal_cols, max_cols), max_rows


def enhance_frame(gray: np.ndarray) -> np.ndarray:
    """
    Apply CLAHE (local contrast) + unsharp masking (sharpness) to a grayscale
    image so ASCII characters use the full tonal range and edges are crisp.
    """
    # CLAHE — boosts local contrast, pulls out shadow/highlight detail
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)

    # Unsharp mask — sharpens edges so character boundaries are cleaner
    blurred   = cv2.GaussianBlur(enhanced, (0, 0), sigmaX=1.5)
    sharpened = cv2.addWeighted(enhanced, 1.6, blurred, -0.6, 0)

    return sharpened


def pixel_to_char(brightness: int, char_set: str) -> str:
    """Map a 0-255 brightness value to a character using a slight gamma curve."""
    # Mild gamma (<1) expands midtones → more characters used, finer detail
    gamma = 0.85
    normalized = (brightness / 255.0) ** gamma
    index = int(normalized * (len(char_set) - 1))
    return char_set[index]


# ---------------------------------------------------------------------------
# Core render function
# ---------------------------------------------------------------------------
def frame_to_ascii(
    frame:      np.ndarray,
    char_set:   str,
    cols:       int,
    rows:       int,
    invert:     bool,
    color_mode: bool,
) -> str:
    """
    Convert a BGR frame to a styled ASCII string.

    color_mode=False → neon green ANSI color (hacker look)
    color_mode=True  → true per-pixel ANSI 24-bit color
    """
    frame_h, frame_w = frame.shape[:2]
    display_rows = max(rows - 1, 1)        # reserve one row for status bar

    # --- Compute properly aspect-ratio-corrected render dimensions ----------
    target_cols, target_rows = compute_render_size(
        frame_w, frame_h, cols, display_rows
    )
    target_cols = max(target_cols, 1)
    target_rows = max(target_rows, 1)

    # --- Resize (INTER_AREA = best quality for downscaling) -----------------
    small = cv2.resize(frame, (target_cols, target_rows),
                       interpolation=cv2.INTER_AREA)

    # --- Grayscale + enhancement --------------------------------------------
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    gray = enhance_frame(gray)

    if invert:
        gray = 255 - gray

    # --- Build ASCII rows ---------------------------------------------------
    lines: list[str] = []

    for r in range(target_rows):
        row_chars: list[str] = []
        for c in range(target_cols):
            brightness = int(gray[r, c])
            ch = pixel_to_char(brightness, char_set)

            if color_mode:
                b, g, red = small[r, c]
                row_chars.append(f"\033[38;2;{red};{g};{b}m{ch}")
            else:
                row_chars.append(ch)

        lines.append("".join(row_chars))

    separator = RESET + "\n" if color_mode else "\n"
    body = separator.join(lines)

    if color_mode:
        return body + RESET
    else:
        # Wrap entire frame in a single neon green escape — very efficient
        return NEON_GREEN + body + RESET


# ---------------------------------------------------------------------------
# Status bar
# ---------------------------------------------------------------------------
def render_status_bar(
    cols:        int,
    char_set_id: int,
    invert:      bool,
    color_mode:  bool,
    density:     int,
    fps:         float,
    render_w:    int,
    render_h:    int,
) -> str:
    char_name = CHAR_SETS[char_set_id]["name"]
    inv_str   = "INV:ON " if invert     else "INV:OFF"
    col_str   = "CLR:TRUE" if color_mode else "CLR:NEON"
    bar = (
        f"  SET:{char_set_id}({char_name:<8}) │ "
        f"{inv_str} │ {col_str} │ "
        f"DENSITY:{density:+d} │ "
        f"RENDER:{render_w}×{render_h} │ "
        f"FPS:{fps:5.1f}  │ "
        f"[q]uit [i]nv [c]olor [+/-]density [1-4]set  "
    )
    if len(bar) < cols:
        bar += " " * (cols - len(bar))
    else:
        bar = bar[:cols]

    # Bright neon green on black — consistent hacker aesthetic
    return f"\033[1;38;2;0;230;80m\033[40m{bar}{RESET}"


# ---------------------------------------------------------------------------
# Non-blocking keyboard input  (cross-platform)
# ---------------------------------------------------------------------------
if sys.platform == "win32":
    import msvcrt

    def key_pressed() -> str | None:
        if msvcrt.kbhit():
            return msvcrt.getwch()
        return None

else:
    import termios, tty, select

    _old_settings = None

    def _setup_raw() -> None:
        global _old_settings
        fd = sys.stdin.fileno()
        _old_settings = termios.tcgetattr(fd)
        tty.setraw(fd)

    def _restore_raw() -> None:
        if _old_settings is not None:
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, _old_settings)

    def key_pressed() -> str | None:
        dr, _, _ = select.select([sys.stdin], [], [], 0)
        return sys.stdin.read(1) if dr else None


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------
def main() -> None:
    char_set_id = 1
    invert      = False
    color_mode  = False   # False = neon green, True = true color
    density     = 0

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("ERROR: Could not open webcam.", file=sys.stderr)
        sys.exit(1)

    # Bump capture resolution for better source quality
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    if sys.platform != "win32":
        _setup_raw()

    setup_terminal()

    fps         = 0.0
    frame_count = 0
    t_start     = time.perf_counter()
    render_w    = 0
    render_h    = 0

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            frame = cv2.flip(frame, 1)   # mirror for natural webcam feel

            # Terminal dimensions + density adjustment
            cols, rows = get_terminal_size()
            max_cols = max(10, cols  + density * 4)
            max_rows = max(5,  rows  + density * 2)

            char_set = CHAR_SETS[char_set_id]["chars"]

            ascii_art = frame_to_ascii(
                frame, char_set, max_cols, max_rows, invert, color_mode
            )

            # Track actual render size for status bar
            fh, fw = frame.shape[:2]
            render_w, render_h = compute_render_size(fw, fh, max_cols, max_rows - 1)

            # FPS calculation
            frame_count += 1
            elapsed = time.perf_counter() - t_start
            if elapsed >= 0.5:
                fps         = frame_count / elapsed
                frame_count = 0
                t_start     = time.perf_counter()

            status = render_status_bar(
                cols, char_set_id, invert, color_mode, density,
                fps, render_w, render_h
            )

            # Write: move to home, dump frame, then status — no full clear = no flicker
            sys.stdout.write("\033[H" + ascii_art + "\n" + status)
            sys.stdout.flush()

            # Keyboard input
            key = key_pressed()
            if key:
                k = key.lower()
                if   k == "q":                      break
                elif k == "i":                      invert     = not invert
                elif k == "c":                      color_mode = not color_mode
                elif key == "+":                    density    = min(density + 1, 10)
                elif key == "-":                    density    = max(density - 1, -10)
                elif key in ("1", "2", "3", "4"):  char_set_id = int(key)

    finally:
        cap.release()
        if sys.platform != "win32":
            _restore_raw()
        restore_terminal()
        print("ASCII Camera closed. See you, hacker.")


if __name__ == "__main__":
    main()
