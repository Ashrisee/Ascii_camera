# ASCII Camera

<img width="1491" height="737" alt="image" src="https://github.com/user-attachments/assets/de53e011-7285-496a-8aa2-0a0ee5d2e40c" />


> **Live webcam → neon green ASCII art. Straight from your terminal.**  
> Looks like you're hacking the Matrix. Because you kind of are.

```
$@B%8&WM#*oahkbdpqwmZO0QLCJUYXzcvunxrjft/\|()1{}[]?-_+~<>i!lI;:,"^`'.
```
---

## Features

| Feature | Description |
|---|---|
| **Neon Green by Default** | Classic phosphor-green terminal look out of the box |
| **True Color Mode** | Press `c` to switch to per-pixel ANSI 24-bit color |
| **Sharp, Clear Image** | Aspect-ratio-correct rendering + CLAHE + unsharp masking |
| **4 Character Sets** | Detailed · Simple · Blocks · Matrix |
| **Invert Mode** | Flip light/dark for a negative/X-ray look |
| **Adjustable Density** | `+` / `-` adds or removes detail |
| **Auto Terminal Fit** | Adapts to your terminal size every frame |
| **Smooth Rendering** | No-flicker cursor-home trick instead of full screen clear |
| **Live FPS + Render Size** | Status bar shows actual rendered character dimensions |

---

## What It Looks Like

- **Default (neon green)** — every character glows `rgb(0, 230, 80)` — the classic hacker terminal green
- **Color mode (`c`)** — each character is tinted with its original pixel color via ANSI true-color
- **Status bar** always stays bright green regardless of mode

---

## Requirements

- Python **3.10+**
- A connected webcam
- A terminal with **ANSI / true-color support** (Windows Terminal, iTerm2, any modern Linux terminal)

---

## Installation

```bash
# 1. Clone
git clone https://github.com/your-username/ascii-camera.git
cd ascii-camera

# 2. Virtual environment (recommended)
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt
```

---

## Running

```bash
python main.py
```

> **Tip:** Maximize your terminal before launching — larger window = more ASCII resolution = clearer image.

---

## Keyboard Controls

| Key | Action |
|-----|--------|
| `q` | Quit |
| `i` | Toggle **invert** mode (negative/X-ray look) |
| `c` | Toggle **neon green ↔ true color** mode |
| `+` | Increase density (more characters, finer detail) |
| `-` | Decrease density (fewer characters, softer look) |
| `1` | **Detailed** character set (best for clarity) |
| `2` | **Simple** character set |
| `3` | **Blocks** character set (`█▓▒░`) |
| `4` | **Matrix** character set (katakana + digits) |

---

## Project Structure

```
ascii-camera/
├── main.py           # All application logic
├── requirements.txt  # Python dependencies
└── README.md         # This file
```

---

## How It Works

1. **Capture** — OpenCV grabs a 1280×720 frame from the webcam each iteration.
2. **Mirror** — Flipped horizontally for a natural mirror feel.
3. **Aspect-ratio resize** — Frame is scaled to character dimensions that preserve the original video ratio, accounting for the fact that terminal characters are ~2× taller than wide (`CHAR_ASPECT = 0.5`). This prevents the classic "stretched face" problem.
4. **CLAHE** — Contrast Limited Adaptive Histogram Equalization boosts local contrast, pulling shadow and highlight detail that would otherwise map to the same character.
5. **Unsharp masking** — A Gaussian blur is subtracted (weighted) to sharpen edges, so character boundaries follow real contours cleanly.
6. **Gamma mapping** — Brightness → character index uses a mild gamma curve (γ=0.85) to expand midtones and use more of the character set.
7. **Color** — In neon mode, one ANSI green escape wraps the whole frame. In true-color mode, each character gets its own `\033[38;2;R;G;Bm` prefix.
8. **Render** — Everything is written to stdout in one pass; `\033[H` moves the cursor home without clearing, eliminating flicker.

---

## Platform Notes

| Platform | Key Input | Notes |
|----------|-----------|-------|
| **Windows** | `msvcrt` | Use **Windows Terminal** for full color |
| **macOS / Linux** | `termios` raw mode | Any modern terminal works |

---

## License

This project is licensed under the [MIT License](LICENSE).

You are free to use, modify, and distribute this software under its terms.
