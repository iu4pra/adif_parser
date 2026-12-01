#!/usr/bin/python3
"""Grid layout maths for the QSL n-up example.

Created and modified by Claude AI.
Disclaimer: illustrative example, not part of the project and not reviewed by a human.

Coordinate system used everywhere in this file (and in the PDF format):
  * the unit is the PDF point (1/72 inch);
  * the origin (0, 0) is the LOWER-LEFT corner of the page;
  * x grows to the right, y grows upwards.

This software under the MIT License
"""

# Unit conversion constants
MM_TO_POINTS = (
    72 / 25.4
)  # PDF points per millimetre (multiply mm by this to get points)
CM_TO_POINTS = (
    10 * MM_TO_POINTS
)  # PDF points per centimetre (multiply cm by this to get points)

# Common page sizes, as (width, height) tuples in points
A4_LANDSCAPE = (297 * MM_TO_POINTS, 210 * MM_TO_POINTS)
A4_PORTRAIT = (210 * MM_TO_POINTS, 297 * MM_TO_POINTS)


def grid_cells(
    page_w,
    page_h,
    card_w,
    card_h,
    cols,
    rows,
    *,
    gap=0.0,
    margin=0.0,
    width=0.0,
    height=0.0,
    right_align=False,
):
    """Compute where each card goes on a sheet.

    Arguments:
        page_w, page_h: size of the output sheet, in points.
        card_w, card_h: size of one source card (its MediaBox), in points.
            All cards are assumed to have the same size.
        cols, rows: number of cards per row / number of rows on the sheet.
        All the arguments below are keyword-only.
        gap: empty space between two adjacent cells, in points. Applied both
            horizontally and vertically. 0 means cells touch each other.
        margin: minimum empty border between the grid and the page edges, in
            points. Used to decide whether the grid fits and as the anchor
            for the left/right alignment.
        width, height: forced size of a single cell, in CENTIMETRES (note the
            different unit from the other arguments). If both are > 0 the
            cell size is forced to these values; if at least one is 0 they
            are ignored and the cell size follows the card size.
        right_align: if False the grid touches the left margin, if True it
            touches the right margin. Vertical placement is always centred.

    Forced size mode (width > 0 and height > 0):
        Each cell is width x height cm and each card is scaled uniformly to
        fit inside its cell (the caller centres it, see dx/dy in
        qsl_grid_pypdf.py). The gap is NOT scaled. If the resulting grid does
        not fit inside the margins a ValueError is raised.

    Automatic mode (width == 0 or height == 0):
        The cell size equals the card size. If the whole grid (gaps included)
        is too big for the page, everything (cards and gap) is scaled down by
        the same factor; it is never scaled up.

    Returns (scale, cell_size, cells):
        scale: uniform factor to apply to every card (1.0 = original size).
        cell_size: (cell_w, cell_h), size of one cell in points.
        cells: list of (x, y) lower-left corners of the cells, in reading
            order (left to right, then top to bottom).
    """
    if width > 0 and height > 0:
        # --- Forced size mode ---
        # Cell size in points (width/height are given in cm).
        cell_w, cell_h = width * CM_TO_POINTS, height * CM_TO_POINTS
        # Uniform scale that makes the card fit in the cell on both axes,
        # keeping the card aspect ratio (the smaller factor wins).
        scale = min(cell_w / card_w, cell_h / card_h)
        # Gap between cells in points; in this mode it is used as given.
        g = gap
        # Total size of the grid: all the cells plus the (n - 1) gaps between them.
        grid_w = cols * cell_w + (cols - 1) * g
        grid_h = rows * cell_h + (rows - 1) * g
        # The forced grid must fit in the area left free by the margins.
        if grid_w > page_w - 2 * margin or grid_h > page_h - 2 * margin:
            raise ValueError(
                f"A {cols}x{rows} grid of {width}x{height} cm cells does not fit the page"
            )
    else:
        # --- Automatic mode ---
        # Size of the grid at the original card size, gaps included.
        grid_w = cols * card_w + (cols - 1) * gap
        grid_h = rows * card_h + (rows - 1) * gap
        # Scale needed to fit in the area inside the margins; the cap at 1.0
        # prevents enlarging the cards when there is spare room.
        scale = min(1.0, (page_w - 2 * margin) / grid_w, (page_h - 2 * margin) / grid_h)
        # Cell size and gap after scaling (cell = scaled card).
        cell_w, cell_h, g = card_w * scale, card_h * scale, gap * scale
        # Grid size after scaling.
        grid_w, grid_h = grid_w * scale, grid_h * scale

    # x of the left edge of the first column: either flush with the left
    # margin or, if right-aligned, such that the grid's right edge is flush
    # with the right margin (page_w - margin).
    x0 = page_w - margin - grid_w if right_align else margin
    # y of the top edge of the first row: the grid is centred vertically, so
    # the free space above it is (page_h - grid_h) / 2.
    top = page_h - (page_h - grid_h) / 2

    # r = row index, 0 is the top row; c = column index, 0 is the leftmost column.
    # x: start + c cells and c gaps to the right.
    # y: PDF y grows upwards, so go down from `top` by (r + 1) cells
    #    (to reach the BOTTOM edge of this row) plus r gaps.
    cells = [
        (x0 + c * (cell_w + g), top - (r + 1) * cell_h - r * g)
        for r in range(rows)
        for c in range(cols)
    ]
    return scale, (cell_w, cell_h), cells
