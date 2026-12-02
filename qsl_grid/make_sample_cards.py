#!/usr/bin/python3
"""Create sample 14x9 cm card PDFs and JPGs to test the grid example.

Created and modified by Claude AI.
Disclaimer: illustrative example, not part of the project and not reviewed by a human.
It only mimics the per-card PDFs that the project's Playwright renderer produces.
Needs reportlab and pypdfium2, which are NOT dependencies of the project.

Usage: python make_sample_cards.py <output_dir> [count]

This software under the MIT License
"""

import argparse
from pathlib import Path

import pypdfium2
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas


def make_cards(out_dir, count=10):
    """Write `count` sample cards as qsl_0000.pdf, qsl_0001.pdf, ... plus a JPG each.

    Arguments:
        out_dir: folder where the files are written (created if missing).
        count: number of cards to generate.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    # Card size in points: 14 x 9 cm, the project's default QSL size.
    w, h = 14 * cm, 9 * cm
    for i in range(count):
        pdf = out / f"qsl_{i:04d}.pdf"
        c = canvas.Canvas(str(pdf), pagesize=(w, h))
        # Border inset by 2 points from the page edge, to check clipping.
        c.rect(2, 2, w - 4, h - 4)
        c.setFont("Helvetica-Bold", 26)
        c.drawCentredString(w / 2, 5.5 * cm, f"N0CALL -> DL{i + 1}ABC")
        c.setFont("Helvetica", 12)
        c.drawCentredString(w / 2, 3.5 * cm, f"Sample card #{i + 1}")
        c.save()

        # Raster copy rendered at 300 DPI (scale is relative to 72 points per
        # inch). The pypdf example does not use it; it is kept only for
        # image based tests.
        doc = pypdfium2.PdfDocument(str(pdf))
        image = doc[0].render(scale=300 / 72).to_pil().convert("RGB")
        image.save(out / f"qsl_{i:04d}.jpg", quality=92)
        doc.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create sample QSL card PDFs")
    parser.add_argument("output_dir", help="folder where the cards are written")
    parser.add_argument(
        "count", type=int, nargs="?", default=10, help="number of cards"
    )
    args = parser.parse_args()
    make_cards(args.output_dir, args.count)
