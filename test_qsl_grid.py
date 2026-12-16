#!/usr/bin/python3
# This software under the MIT License
# Tests for the QSL sheet PDF generator

import tempfile
import unittest
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from qsl_grid.grid_layout import A4_LANDSCAPE, CM_TO_POINTS, grid_cells
from qsl_grid.qsl_grid_pypdf import build_sheet_pdf


class TestGridCells(unittest.TestCase):
    def test_forced_cell_size_scales_cards_and_places_cells(self):
        page_w, page_h = 700, 500
        card_w, card_h = 100, 50
        cols, rows = 2, 2
        gap, margin = 10, 20
        width, height = 10, 5

        scale, cell_size, cells = grid_cells(
            page_w,
            page_h,
            card_w,
            card_h,
            cols,
            rows,
            gap=gap,
            margin=margin,
            width=width,
            height=height,
        )

        cell_w, cell_h = width * CM_TO_POINTS, height * CM_TO_POINTS
        grid_h = rows * cell_h + (rows - 1) * gap
        self.assertAlmostEqual(scale, min(cell_w / card_w, cell_h / card_h))
        self.assertAlmostEqual(cell_size[0], cell_w)
        self.assertAlmostEqual(cell_size[1], cell_h)
        self.assertEqual(len(cells), cols * rows)
        self.assertAlmostEqual(cells[0][0], margin)
        self.assertAlmostEqual(cells[0][1], (page_h + grid_h) / 2 - cell_h)
        self.assertAlmostEqual(cells[1][0], margin + cell_w + gap)
        self.assertAlmostEqual(cells[2][1], cells[0][1] - cell_h - gap)

    def test_forced_grid_raises_when_it_does_not_fit(self):
        for page_w, page_h in ((300, 500), (700, 200)):
            with (
                self.subTest(page_size=(page_w, page_h)),
                self.assertRaisesRegex(ValueError, "does not fit the page"),
            ):
                grid_cells(
                    page_w,
                    page_h,
                    100,
                    50,
                    2,
                    2,
                    margin=20,
                    width=10,
                    height=5,
                )


class TestBuildSheetPdf(unittest.TestCase):
    def test_builds_multiple_sheets_for_incomplete_last_grid(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            card_path = temp_path / "card.pdf"
            output_path = temp_path / "sheets.pdf"

            card_writer = PdfWriter()
            card_writer.add_blank_page(width=100, height=60)
            card_writer.write(card_path)

            build_sheet_pdf(
                [card_path] * 5,
                output_path,
                cols=2,
                rows=2,
                add_grid=True,
            )

            sheets = PdfReader(output_path)
            self.assertEqual(len(sheets.pages), 2)
            self.assertAlmostEqual(
                float(sheets.pages[0].mediabox.width), A4_LANDSCAPE[0], places=5
            )
            self.assertAlmostEqual(
                float(sheets.pages[0].mediabox.height), A4_LANDSCAPE[1], places=5
            )
