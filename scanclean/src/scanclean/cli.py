from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

import cv2
import img2pdf
import numpy as np
import pypdfium2 as pdfium
from PIL import Image


def render_pages(pdf_path: Path, dpi: int):
    pdf = pdfium.PdfDocument(str(pdf_path))
    for page in pdf:
        yield page.render(scale=dpi / 72).to_numpy()  # BGR


def flatten(img: np.ndarray, white: int, black: int) -> np.ndarray:
    """Estimate the paper/lighting, divide it out, stretch contrast."""
    h, w = img.shape[:2]
    small = cv2.resize(img, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    bg = cv2.morphologyEx(small, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    bg = cv2.medianBlur(bg, 21)
    bg = cv2.resize(bg, (w, h), interpolation=cv2.INTER_LINEAR)
    norm = cv2.divide(img, bg, scale=255).astype(np.float32)
    norm = (norm - black) / max(white - black, 1) * 255
    return np.clip(norm, 0, 255).astype(np.uint8)


def to_png_bytes(img_bgr: np.ndarray, colors: int) -> bytes:
    pil = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
    pil = pil.quantize(colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    buf = io.BytesIO()
    pil.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def process(pdf_path: Path, out_dir: Path, args) -> None:
    pages = [
        to_png_bytes(flatten(p, args.white, args.black), args.colors)
        for p in render_pages(pdf_path, args.dpi)
    ]
    name = pdf_path.stem
    if args.png:
        d = out_dir / name
        d.mkdir(parents=True, exist_ok=True)
        for i, data in enumerate(pages, 1):
            (d / f"{i:02d}.png").write_bytes(data)
        new = sum(len(x) for x in pages)
    else:
        out = out_dir / f"{name}.pdf"
        layout = img2pdf.get_fixed_dpi_layout_fun((args.dpi, args.dpi))
        out.write_bytes(img2pdf.convert(pages, layout_fun=layout))
        new = out.stat().st_size
    old = pdf_path.stat().st_size
    print(f"{pdf_path.name}: {old/1e6:.1f}MB -> {new/1e6:.2f}MB ({len(pages)} pages, {old/max(new,1):.0f}x)")


def main() -> None:
    ap = argparse.ArgumentParser(prog="scanclean", description=__doc__)
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("-d", "--dpi", type=int, default=150)
    ap.add_argument("-c", "--colors", type=int, default=8, help="palette size (default 8)")
    ap.add_argument("-w", "--white", type=int, default=215, help="lower = more aggressive whitening")
    ap.add_argument("-b", "--black", type=int, default=50, help="raise to darken ink")
    ap.add_argument("-o", "--out", type=Path, default=Path("small"))
    ap.add_argument("--png", action="store_true", help="per-page PNGs instead of a PDF")
    args = ap.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    for f in args.files:
        if not f.exists():
            print(f"skip {f}: not found", file=sys.stderr)
            continue
        process(f, args.out, args)


if __name__ == "__main__":
    main()
