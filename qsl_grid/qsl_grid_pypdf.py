#!/usr/bin/python3
"""N-up QSL sheet with pypdf (already a dependency of the project).

Created and modified by Claude AI.
Disclaimer: illustrative example, not part of the project and not reviewed by a human.

Takes one single-page PDF per card and places them on a grid with an affine
transform (scale + translate). Output stays vector: no rasterisation.
Assumes all cards have the same size (as produced with --width/--height).

Usage: python qsl_grid_pypdf.py <cards_dir> <output.pdf> [--grid] [--right]
                                [--width CM --height CM]

This software under the MIT License
"""

import argparse
from pathlib import Path

from pypdf import PageObject, PdfReader, PdfWriter, Transformation
from pypdf.generic import DecodedStreamObject, NameObject

from .grid_layout import A4_LANDSCAPE, MM_TO_POINTS, grid_cells


def _dashed_grid_page(page_w, page_h, rects, line_width=0.5, dash=(4, 3)):
    """Build a transparent page carrying dashed rectangles, to merge on a sheet.

    Arguments:
        page_w, page_h: size of the page, in points. Must match the sheet it
            will be merged on.
        rects: iterable of (x, y, w, h) tuples, in points; (x, y) is the
            lower-left corner of the rectangle, w and h its size.
        line_width: stroke width of the dashed lines, in points.
        dash: (on, off) lengths of the dash pattern, in points.

    Returns a PageObject whose content stream only draws the rectangles.
    """
    # PDF content stream operators used below:
    #   q / Q      save / restore the graphics state (so the settings stay local)
    #   w          set line width
    #   [a b] 0 d  set dash pattern: a points drawn, b points skipped, phase 0
    #   0.4 G      set stroke colour to gray (0 = black, 1 = white)
    #   x y w h re append a rectangle to the path
    #   S          stroke the path
    ops = [f"q {line_width} w [{dash[0]} {dash[1]}] 0 d 0.4 G"]
    ops += [f"{x:.3f} {y:.3f} {w:.3f} {h:.3f} re S" for x, y, w, h in rects]
    ops.append("Q")
    # Raw (uncompressed) content stream holding the operators above.
    stream = DecodedStreamObject()
    stream.set_data("\n".join(ops).encode("ascii"))
    page = PageObject.create_blank_page(width=page_w, height=page_h)
    # Replace the empty content of the blank page with our drawing commands.
    page[NameObject("/Contents")] = stream
    return page


def build_sheet_pdf(
    card_paths,
    out_path,
    *,
    cols=2,
    rows=2,
    page_size=A4_LANDSCAPE,
    gap_mm=0.0,
    margin_mm=5.0,
    add_grid=False,
    right_align=False,
    width=0.0,
    height=0.0,
):
    """Place single-card PDFs on sheets, cols x rows cards per sheet.

    Arguments:
        card_paths: list of paths (or file-like objects) of single-page PDFs,
            one per card, in the order they must appear. Only the first page
            of each file is used.
        out_path: path of the output PDF to write.
        All the arguments below are keyword-only.
        cols, rows: number of cards per row and number of rows per sheet; a
            sheet holds cols * rows cards, an incomplete last sheet is
            allowed.
        page_size: (width, height) of the sheet in points.
        gap_mm: space between adjacent cards, in millimetres.
        margin_mm: minimum border around the grid, in millimetres.
        add_grid: if True, draw a dashed rectangle around each card cell
            (cutting guide). Only cells that contain a card are drawn.
        right_align: if True, align the grid to the right margin instead of
            the left one.
        width, height: forced cell size in centimetres. Used only if both are
            non-zero (cards are scaled to fit the cell); otherwise the cell
            follows the card size. See grid_cells() for details.
    """
    page_w, page_h = page_size  # sheet size, in points
    # One reader per card. The readers must stay referenced until write(),
    # because the pages merged below still read data from them lazily.
    readers = [PdfReader(p) for p in card_paths]
    cards = [r.pages[0] for r in readers]  # first page of each card PDF
    if not cards:
        raise SystemExit("No card PDFs found")

    # Size of a card in points, taken from the first one (all are assumed equal).
    card_w = float(cards[0].mediabox.width)
    card_h = float(cards[0].mediabox.height)
    # scale: uniform scale factor for the cards
    # cell_w, cell_h: size of one grid cell in points
    # cells: list of (x, y) lower-left corners of the cells on one sheet
    scale, (cell_w, cell_h), cells = grid_cells(
        page_w,
        page_h,
        card_w,
        card_h,
        cols,
        rows,
        gap=gap_mm * MM_TO_POINTS,  # mm -> points
        margin=margin_mm * MM_TO_POINTS,  # mm -> points
        width=width,  # cm, forced cell width (0 = automatic)
        height=height,  # cm, forced cell height (0 = automatic)
        right_align=right_align,
    )
    # Offset to centre the scaled card inside its cell. It is 0 when the cell
    # has the card's aspect ratio (always the case in automatic mode), and
    # positive on the axis with spare room in forced size mode.
    dx = (cell_w - card_w * scale) / 2  # horizontal offset, in points
    dy = (cell_h - card_h * scale) / 2  # vertical offset, in points

    writer = PdfWriter()
    # Take the cards in chunks of len(cells) (= cols * rows): one chunk per sheet.
    for start in range(0, len(cards), len(cells)):
        sheet = PageObject.create_blank_page(width=page_w, height=page_h)
        # Pair each card of this sheet with its cell. zip() stops at the
        # shorter list, so an incomplete last sheet leaves the extra cells empty.
        used = list(zip(cards[start : start + len(cells)], cells))
        for card, (x, y) in used:  # (x, y): lower-left corner of the cell
            # Affine transform applied to the card, in this order:
            #   1. scale about the origin (0, 0) by `scale`;
            #   2. translate to the cell, adding the centring offset (dx, dy).
            # The card's MediaBox may not start at (0, 0), so its lower-left
            # corner (left, bottom), already scaled, is subtracted to bring
            # it back to the origin before moving it into the cell.
            transform = (
                Transformation()
                .scale(scale)
                .translate(
                    x + dx - scale * float(card.mediabox.left),
                    y + dy - scale * float(card.mediabox.bottom),
                )
            )
            sheet.merge_transformed_page(card, transform)
        if add_grid:
            # One (x, y, w, h) rectangle per occupied cell: lower-left corner
            # plus the cell size. It is the cell, not the card, that is
            # outlined, so the lines stay put even if the card is centred
            # inside a bigger cell.
            rects = [(x, y, cell_w, cell_h) for _, (x, y) in used]
            # Drawn after the cards so the dashed lines stay on top of them.
            sheet.merge_page(_dashed_grid_page(page_w, page_h, rects))
        writer.add_page(sheet)

    writer.write(out_path)
    writer.close()


if __name__ == "__main__":
    # Command line interface; each option maps to a build_sheet_pdf() argument.
    parser = argparse.ArgumentParser(description="Place QSL card PDFs on a grid")
    parser.add_argument("cards_dir", help="folder containing qsl_*.pdf files")
    parser.add_argument("output", help="output PDF path")
    parser.add_argument("--grid", action="store_true", help="draw a dashed grid")
    parser.add_argument("--right", action="store_true", help="align cards to the right")
    parser.add_argument(
        "--width", type=float, default=0.0, help="forced card width in cm"
    )
    parser.add_argument(
        "--height", type=float, default=0.0, help="forced card height in cm"
    )
    args = parser.parse_args()

    # sorted() so that the card order follows the numeric suffix qsl_0000, qsl_0001...
    pdfs = sorted(Path(args.cards_dir).glob("qsl_*.pdf"))
    build_sheet_pdf(
        pdfs,
        args.output,
        add_grid=args.grid,
        right_align=args.right,
        width=args.width,
        height=args.height,
    )
