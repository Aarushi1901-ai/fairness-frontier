"""Run the key commands and save their real terminal output as images
(the report format asks for output screenshots in Results).

    python scripts/screenshots.py
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
CMDS = {
    "shot_tests": ("python -m pytest -v tests", [sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider", "tests"]),
    "shot_theory": ("python scripts/verify_theory_sympy.py", [sys.executable, "scripts/verify_theory_sympy.py"]),
    "shot_compas": ("python scripts/reproduce_compas.py", [sys.executable, "scripts/reproduce_compas.py"]),
}


def render(prompt, text, path, width=110, max_lines=34):
    lines = [f"$ {prompt}"] + [l.rstrip()[:width] for l in text.splitlines() if l.strip()
                                and "Warning" not in l and "warn(" not in l][-max_lines:]
    f = ImageFont.truetype(FONT, 15)
    lh = 20
    W = int(f.getlength("M") * width) + 40
    H = lh * len(lines) + 70
    img = Image.new("RGB", (W, H), (30, 30, 30))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 30], fill=(60, 60, 60))
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([14 + i * 22, 9, 26 + i * 22, 21], fill=c)
    d.text((W // 2 - 120, 7), "Terminal — fairness-frontier", font=ImageFont.truetype(FONT, 13), fill=(200, 200, 200))
    y = 42
    for l in lines:
        col = (120, 220, 120) if l.startswith("$") else (230, 230, 230)
        if "PASS" in l or "passed" in l or "ok=True" in l:
            col = (140, 230, 140)
        if "FAIL" in l or "Error" in l:
            col = (255, 120, 120)
        d.text((20, y), l, font=f, fill=col)
        y += lh
    img.save(path)


def main():
    for name, (prompt, cmd) in CMDS.items():
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        render(prompt, r.stdout + r.stderr, ROOT / "figures" / f"{name}.png")
        print(name, "exit", r.returncode)


if __name__ == "__main__":
    main()
