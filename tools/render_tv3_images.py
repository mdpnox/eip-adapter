"""
TV3 - Dung anh PNG minh hoa tu log that cua cac lan chay.

    python tools/render_tv3_images.py

Sinh cac anh trong docs/images/ tu log that:
    - demo_end_to_end.png      : log chay end-to-end 14 ca
    - demo_invalid_channel.png : cac thong diep loi vao Invalid Message Channel
    - pytest_results.png       : ket qua chay test

Anh duoc dung truc tiep tu noi dung log (khong ve tay), nen hinh anh
phai doi khop voi thu muc nguoi doc duoc.
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / "docs" / "images"

FONT = Path(r"C:\Windows\Fonts\consola.ttf")
FONT_BOLD = Path(r"C:\Windows\Fonts\consolab.ttf")

BG = (24, 24, 28)
CHROME = (44, 44, 52)
FG = (222, 226, 232)
DIM = (140, 146, 158)
GREEN = (126, 211, 133)
RED = (255, 122, 122)
YELLOW = (233, 196, 106)
CYAN = (125, 205, 226)
TITLEBAR = (38, 38, 45)

PAD = 18
LINE_H = 21
TITLE_H = 34
CHROME_H = 20


def load_font(size: int, bold: bool = False):
    path = FONT_BOLD if bold else FONT
    try:
        return ImageFont.truetype(str(path), size)
    except OSError:
        return ImageFont.load_default()


def colorize(line: str):
    """Mau theo loai dong trong log terminal."""
    if line.startswith("[Finance] nhận:"):
        return CYAN
    if "[OK]" in line or "TONG KET" in line or "Gui thanh cong" in line:
        return GREEN
    if "[LOI]" in line or "failed" in line or "error" in line.lower():
        return RED
    if line.startswith("===") or line.startswith("---"):
        return YELLOW
    if line.startswith("  ") and "-> Finance" in line:
        return GREEN
    if line.startswith("  [LOI]"):
        return RED
    return FG


def render(lines, out_path: Path, title: str, max_lines: int = 46) -> None:
    font = load_font(15)
    font_small = load_font(13)
    font_title = load_font(14, bold=True)

    visible = lines[:max_lines]
    body_h = max(1, len(visible)) * LINE_H
    width = 1080
    img = Image.new("RGB", (width, TITLE_H + CHROME_H + body_h + PAD * 2), BG)
    d = ImageDraw.Draw(img)

    # Thanh tieu de + nut cua so (giong terminal)
    d.rectangle([0, 0, width, TITLE_H], fill=TITLEBAR)
    d.text((14, 8), title, font=font_title, fill=FG)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        x = width - 24 - i * 22
        d.ellipse([x, 11, x + 12, 23], fill=c)

    # Duong danh (prompt)
    d.rectangle([0, TITLE_H, width, TITLE_H + CHROME_H], fill=CHROME)
    d.text((14, TITLE_H + 3), r"C:\Users\ADMIN\Desktop\Nhập môn tích hợp hệ thống>", font=font_small, fill=DIM)

    y = TITLE_H + CHROME_H + PAD
    for line in visible:
        d.text((PAD, y), line, font=font, fill=colorize(line))
        y += LINE_H

    img.save(out_path)
    print(f"  {out_path.relative_to(ROOT)}  ({img.width}x{img.height})")


def main() -> None:
    IMAGES.mkdir(parents=True, exist_ok=True)

    log = (ROOT / "docs" / "demo_log.txt").read_text(encoding="utf-8").rstrip().splitlines()

    # 1. Log chay end-to-end: phan dau (cac ca thanh cong) + phan tong ket
    head = log[:26]
    tail = log[-12:]
    render(head + ["", "   ... (cac thong diep loi - xem anh sau) ...", ""] + tail,
           IMAGES / "demo_end_to_end.png",
           "TV3 - Demo end-to-end: 14 ca mau qua toan bo pipeline")

    # 2. Cac thong diep loi vao Invalid Message Channel
    errors = [ln for ln in log if "[LOI]" in ln]
    render(errors, IMAGES / "demo_invalid_channel.png",
           "TV3 - Invalid Message Channel: 10 thong diep loi", max_lines=40)

    # 3. Ket qua chay pytest (dung verbose de hien thi duyet file)
    import subprocess

    proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest"],
                          cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    pytest_lines = (proc.stdout or "").rstrip().splitlines()
    render(pytest_lines, IMAGES / "pytest_results.png",
           "TV3 - Ket qua kiem thu: pytest", max_lines=30)


if __name__ == "__main__":
    main()
