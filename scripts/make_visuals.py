#!/usr/bin/env python3
"""Render the logo files, the README demo GIF and the social/og image.

Needs ``rsvg-convert`` (librsvg) and ``magick`` (ImageMagick) on PATH; nothing from PyPI.
The terminal text below is real ``pii-airlock`` 0.7.0 output, pasted in, not invented.
Run the CLI from this repo (an older pipx install prints ``<PERSON_1>``-style tokens).

The logo master is ``design/logo.png`` (1024 px square, transparent). The browser extension
keeps a copy of it, with ``design/logo-orange.png`` for its warning icon.

    python3 scripts/make_visuals.py            # writes the logo files, demo.gif and og.png
"""

from __future__ import annotations

import base64
import subprocess
import tempfile
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "public"
LOGO = ROOT / "design" / "logo.png"

BG, FG, DIM = "#0f172a", "#e2e8f0", "#64748b"
BLUE, GREEN, AMBER, PINK = "#60a5fa", "#4ade80", "#fbbf24", "#f472b6"
MONO = "Menlo, 'DejaVu Sans Mono', monospace"
SANS = "'Helvetica Neue', Helvetica, Arial, sans-serif"

Seg = tuple[str, str]  # (text, colour)
Line = list[Seg]


def run(*cmd: str) -> None:
    subprocess.run(cmd, check=True)


def data_uri(path: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


# --------------------------------------------------------------------------- logo files

def resize(size: int, path: Path) -> None:
    run("magick", str(LOGO), "-filter", "Lanczos", "-resize", f"{size}x{size}", "-strip",
        "-define", "png:compression-level=9", str(path))


def make_logos() -> None:
    resize(640, OUT / "logo.png")  # nav and home hero
    resize(48, OUT / "logo-small.png")  # favicon and nav bar (24 px, 2x screens)
    # iOS fills transparency with black: put the shield on white, with a margin.
    run("magick", "-size", "180x180", "xc:white", "(", str(LOGO), "-filter", "Lanczos",
        "-resize", "148x148", ")", "-gravity", "center", "-composite", "-strip",
        str(OUT / "apple-touch-icon.png"))
    # Every published README loads docs/public/logo.svg from main: keep that URL alive,
    # as a wrapper around the PNG.
    with tempfile.TemporaryDirectory() as tmp:
        small = Path(tmp) / "logo-192.png"
        resize(192, small)
        (OUT / "logo.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="192" height="192" '
            'viewBox="0 0 192 192">\n<title>pii-airlock</title>\n'
            f'<image width="192" height="192" href="{data_uri(small)}"/>\n</svg>\n',
            encoding="utf-8",
        )
    print("logo.png, logo-small.png, apple-touch-icon.png, logo.svg")


# --------------------------------------------------------------------------- terminal GIF

W, H, FS, LH, PAD_X, PAD_Y = 920, 400, 15, 24, 28, 78


def prompt(cmd: str) -> Line:
    return [("$ ", GREEN), (cmd, FG)]


# (line, typed?) - typed lines animate char by char, the others appear at once.
SCRIPT: list[tuple[Line, bool, int]] = [  # (line, typed, pause_ms_after)
    ([("# 1. a prompt with real personal data", DIM)], False, 500),
    (prompt("cat prompt.txt"), True, 250),
    ([("Draft a reply to ", FG), ("Sarah Miller", PINK), (" (", FG),
      ("sarah.miller@acme.com", PINK), (") about invoice 4471.", FG)], False, 900),
    ([], False, 0),
    ([("# 2. scrub it locally: the AI never sees the real values", DIM)], False, 500),
    (prompt("pii-airlock scrub prompt.txt -o safe.txt --map prompt.pii-map.json"), True, 350),
    ([("Wrote safe.txt", DIM)], False, 0),
    ([("Mapping (2 entries) saved to prompt.pii-map.json", DIM)], False, 500),
    (prompt("cat safe.txt"), True, 250),
    ([("Draft a reply to ", FG), ("<PERSON_311093>", BLUE), (" (", FG),
      ("<EMAIL_ADDRESS_706274>", BLUE), (") about invoice 4471.", FG)], False, 1500),
    ([], False, 0),
    ([("# 3. the answer comes back with tokens; restore the originals", DIM)], False, 500),
    (prompt("pii-airlock restore reply.txt --map prompt.pii-map.json"), True, 350),
    ([("Hi ", FG), ("Sarah Miller", GREEN), (", I will send invoice 4471 to ", FG),
      ("sarah.miller@acme.com", GREEN), (" today.", FG)], False, 2600),
]


def terminal_svg(lines: list[Line], cursor: tuple[int, int] | None) -> str:
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" rx="4" fill="{BG}"/>',
        f'<rect y="0" width="{W}" height="44" rx="4" fill="#1e293b"/>',
        f'<rect y="30" width="{W}" height="14" fill="#1e293b"/>',
        '<circle cx="26" cy="22" r="6.5" fill="#f87171"/>',
        '<circle cx="48" cy="22" r="6.5" fill="#fbbf24"/>',
        '<circle cx="70" cy="22" r="6.5" fill="#4ade80"/>',
        f'<text x="{W // 2}" y="27" text-anchor="middle" font-family="{SANS}" font-size="13" '
        f'fill="{DIM}">pii-airlock</text>',
    ]
    for i, line in enumerate(lines):
        y = PAD_Y + i * LH
        spans = "".join(f'<tspan fill="{c}">{escape(t)}</tspan>' for t, c in line)
        out.append(
            f'<text x="{PAD_X}" y="{y}" font-family="{MONO}" font-size="{FS}" '
            f'xml:space="preserve">{spans}</text>'
        )
    if cursor:
        row, col = cursor
        cx = PAD_X + col * FS * 0.602
        out.append(
            f'<rect x="{cx:.1f}" y="{PAD_Y + row * LH - FS + 2}" width="{FS * 0.6:.1f}" '
            f'height="{FS + 2}" fill="{FG}" opacity="0.85"/>'
        )
    out.append("</svg>")
    return "\n".join(out)


def clip(line: Line, n: int) -> Line:
    """First n characters of a coloured line."""
    res: Line = []
    for text, colour in line:
        if n <= 0:
            break
        res.append((text[:n], colour))
        n -= len(text)
    return res


def build_frames() -> list[tuple[str, int]]:
    frames: list[tuple[str, int]] = []
    shown: list[Line] = []
    for line, typed, pause in SCRIPT:
        row = len(shown)
        if typed:
            total = sum(len(t) for t, _ in line)
            step = 3
            for n in range(2, total + step, step):
                n = min(n, total)
                frames.append((terminal_svg(shown + [clip(line, n)], (row, n)), 55))
            shown.append(line)
            frames.append((terminal_svg(shown, (row + 1, 0)), 120))
        else:
            shown.append(line)
            frames.append((terminal_svg(shown, (len(shown), 0)), max(pause, 40)))
            continue
        if pause:
            frames[-1] = (frames[-1][0], pause)
    return frames


def make_gif(path: Path) -> None:
    frames = build_frames()
    with tempfile.TemporaryDirectory() as tmp:
        args: list[str] = []
        for i, (svg, ms) in enumerate(frames):
            svg_path, png = Path(tmp) / f"f{i:03}.svg", Path(tmp) / f"f{i:03}.png"
            svg_path.write_text(svg, encoding="utf-8")
            run("rsvg-convert", "-o", str(png), str(svg_path))
            args += ["-delay", str(max(ms // 10, 2)), str(png)]
        run("magick", *args, "-loop", "0", "-layers", "OptimizePlus", "-colors", "48", str(path))
    print(f"{path.name}: {len(frames)} frames, {path.stat().st_size // 1024} KiB")


# --------------------------------------------------------------------------- social image

def og_svg() -> str:
    def text(x: int, y: int, size: int, fill: str, body: str, extra: str = "") -> str:
        return (f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="{size}" '
                f'fill="{fill}"{extra}>{body}</text>')

    def span(fill: str, body: str) -> str:
        return f'<tspan fill="{fill}">{body}</tspan>'

    mapping = "".join([
        span("#f472b6", "Sarah Miller"), span("#94a3b8", " ("),
        span("#f472b6", "sarah@acme.com"), span("#94a3b8", ")  &#8594;  "),
        span("#60a5fa", "&lt;PERSON_311093&gt;"), span("#94a3b8", " ("),
        span("#60a5fa", "&lt;EMAIL_ADDRESS_706274&gt;"), span("#94a3b8", ")"),
    ])
    return "\n".join([
        '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="640" '
        'viewBox="0 0 1280 640">',
        f'<rect width="1280" height="640" fill="{BG}"/>',
        f'<image x="96" y="48" width="128" height="128" href="{data_uri(OUT / "logo.png")}"/>',
        text(96, 318, 104, "#fff", "pii-airlock", ' font-weight="700"'),
        text(96, 388, 38, "#cbd5e1", "Keep real personal data out of your AI prompts."),
        text(96, 436, 30, "#5eead4", "Local. Reversible. No cloud."),
        '<rect x="96" y="484" width="1088" height="84" rx="4" fill="#1e293b"/>',
        f'<text x="124" y="535" font-family="{MONO}" font-size="22" '
        f'xml:space="preserve">{mapping}</text>',
        text(1184, 112, 26, "#5eead4", "Claude Code &#183; Codex &#183; Cursor &#183; Copilot",
             ' text-anchor="end"'),
        "</svg>",
    ])


def make_og(path: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        svg = Path(tmp) / "og.svg"
        svg.write_text(og_svg(), encoding="utf-8")
        run("rsvg-convert", "-o", str(path), str(svg))
        run("magick", str(path), "-strip", "-colors", "256", str(path))
    print(f"{path.name}: {path.stat().st_size // 1024} KiB")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    make_logos()
    make_gif(OUT / "demo.gif")
    make_og(OUT / "og.png")
