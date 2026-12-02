#!/usr/bin/python3

# This software under the MIT License
# Unit test for the qsl_generator module

import shutil
import tempfile
import unittest
from pathlib import Path
from queue import Queue
from unittest.mock import MagicMock, patch

import pytest

import adif
import qsl_generator as qslgen
from qso import QSO


class TestQSLFilterFormatDate(unittest.TestCase):
    """Test cases for qsl_filter_format_date function"""

    def test_valid_date_default_format(self):
        """Test formatting a valid date with default format"""
        result = qslgen.qsl_filter_format_date("20231225")
        self.assertEqual(result, "25/12/2023")

    def test_valid_date_custom_format(self):
        """Test formatting a valid date with custom format"""
        result = qslgen.qsl_filter_format_date("20231225", fmt="%Y-%m-%d")
        self.assertEqual(result, "2023-12-25")

    def test_valid_date_alternative_format(self):
        """Test formatting a valid date with alternative format"""
        result = qslgen.qsl_filter_format_date("20000101", fmt="%d-%m-%Y")
        self.assertEqual(result, "01-01-2000")

    def test_invalid_date_format(self):
        """Test with invalid date format - should return original value"""
        result = qslgen.qsl_filter_format_date("2023-12-25")
        self.assertEqual(result, "2023-12-25")

    def test_invalid_date_value(self):
        """Test with invalid date value - should return original value"""
        result = qslgen.qsl_filter_format_date("20231332")  # Month 13, day 32
        self.assertEqual(result, "20231332")

    def test_empty_string(self):
        """Test with empty string - should return original value"""
        result = qslgen.qsl_filter_format_date("")
        self.assertEqual(result, "")

    def test_none_value(self):
        """Test with None value - should return original value"""
        result = qslgen.qsl_filter_format_date(None)
        self.assertEqual(result, None)

    def test_partial_date_string(self):
        """Test with partial date string - should return original value"""
        result = qslgen.qsl_filter_format_date("20231")
        self.assertEqual(result, "20231")

    def test_leap_year_date(self):
        """Test formatting a leap year date"""
        result = qslgen.qsl_filter_format_date("20000229")
        self.assertEqual(result, "29/02/2000")

    def test_non_leap_year_date(self):
        """Test with invalid leap year date - should return original value"""
        result = qslgen.qsl_filter_format_date("20010229")  # 2001 is not a leap year
        self.assertEqual(result, "20010229")


class TestQSLFilterFormatTime(unittest.TestCase):
    """Test cases for qsl_filter_format_time function"""

    def test_valid_time_default_format(self):
        """Test formatting a valid time with default parameters"""
        result = qslgen.qsl_filter_format_time("1430")
        self.assertEqual(result, "14:30")

    def test_valid_time_with_seconds(self):
        """Test formatting a valid time with seconds"""
        result = qslgen.qsl_filter_format_time("143045", include_seconds=True)
        self.assertEqual(result, "14:30:45")

    def test_valid_time_custom_separator(self):
        """Test formatting a valid time with custom separator"""
        result = qslgen.qsl_filter_format_time("1430", separator="-")
        self.assertEqual(result, "14-30")

    def test_valid_time_with_seconds_custom_separator(self):
        """Test formatting a valid time with seconds and custom separator"""
        result = qslgen.qsl_filter_format_time(
            "143045", include_seconds=True, separator=" "
        )
        self.assertEqual(result, "14 30 45")

    def test_time_with_leading_zero(self):
        """Test formatting time with leading zeros"""
        result = qslgen.qsl_filter_format_time("0930")
        self.assertEqual(result, "09:30")

    def test_midnight_time(self):
        """Test formatting midnight time"""
        result = qslgen.qsl_filter_format_time("0000")
        self.assertEqual(result, "00:00")

    def test_end_of_day_time(self):
        """Test formatting end of day time"""
        result = qslgen.qsl_filter_format_time("2359")
        self.assertEqual(result, "23:59")

    def test_empty_string(self):
        """Test with empty string - should return original value"""
        result = qslgen.qsl_filter_format_time("")
        self.assertEqual(result, "")

    def test_none_value(self):
        """Test with None value - should return original value"""
        result = qslgen.qsl_filter_format_time(None)
        self.assertEqual(result, None)

    def test_too_short_string(self):
        """Test with string shorter than 4 characters - should return original value"""
        result = qslgen.qsl_filter_format_time("123")
        self.assertEqual(result, "123")

    def test_three_chars(self):
        """Test with exactly 3 characters - should return original value"""
        result = qslgen.qsl_filter_format_time("143")
        self.assertEqual(result, "143")

    def test_four_chars_exact(self):
        """Test with exactly 4 characters"""
        result = qslgen.qsl_filter_format_time("1430")
        self.assertEqual(result, "14:30")

    def test_six_chars_without_seconds_flag(self):
        """Test with 6 characters but include_seconds=False"""
        result = qslgen.qsl_filter_format_time("143045", include_seconds=False)
        self.assertEqual(result, "14:30")

    def test_six_chars_with_seconds(self):
        """Test with 6 characters and include_seconds=True"""
        result = qslgen.qsl_filter_format_time("143045", include_seconds=True)
        self.assertEqual(result, "14:30:45")

    def test_five_chars_with_seconds_flag(self):
        """Test with 5 characters and include_seconds=True - seconds not included"""
        result = qslgen.qsl_filter_format_time("14304", include_seconds=True)
        self.assertEqual(result, "14:30")

    def test_empty_separator(self):
        """Test with empty separator"""
        result = qslgen.qsl_filter_format_time("1430", separator="")
        self.assertEqual(result, "1430")

    def test_double_char_separator(self):
        """Test with double character separator"""
        result = qslgen.qsl_filter_format_time("1430", separator="::")
        self.assertEqual(result, "14::30")


class TestUnlinkIfExists(unittest.TestCase):
    """Test cases for unlink_if_exists function"""

    def setUp(self):
        """Create temporary directory for tests"""
        self.test_dir = tempfile.mkdtemp()

    def tearDown(self):
        """Clean up temporary directory"""
        if Path(self.test_dir).exists():
            shutil.rmtree(self.test_dir)

    def test_delete_existing_file(self):
        """Test deleting an existing file"""
        # Create a test file
        test_file = str(Path(self.test_dir) / "test_file.txt")
        with Path(test_file).open("w") as f:
            f.write("test content")

        # Verify file exists
        self.assertTrue(Path(test_file).exists())

        # Delete the file
        qslgen.unlink_if_exists(test_file)

        # Verify file is deleted
        self.assertFalse(Path(test_file).exists())

    def test_delete_non_existing_file(self):
        """Test deleting a non-existing file - should not raise exception"""
        non_existing_file = str(Path(self.test_dir) / "non_existing.txt")

        # Should not raise an exception
        try:
            qslgen.unlink_if_exists(non_existing_file)
        except FileNotFoundError:
            self.fail("unlink_if_exists raised FileNotFoundError unexpectedly!")

    def test_delete_file_with_special_characters(self):
        """Test deleting a file with special characters in name"""
        test_file = str(Path(self.test_dir) / "test file (special).txt")
        with Path(test_file).open("w") as f:
            f.write("test content")

        self.assertTrue(Path(test_file).exists())
        qslgen.unlink_if_exists(test_file)
        self.assertFalse(Path(test_file).exists())

    def test_delete_file_with_long_path(self):
        """Test deleting a file with a long path"""
        # Create nested directories
        nested_dir = Path(self.test_dir) / "level1" / "level2" / "level3"
        nested_dir.mkdir(parents=True, exist_ok=True)

        test_file = nested_dir / "deep_file.txt"
        with test_file.open("w") as f:
            f.write("test content")

        self.assertTrue(test_file.exists())
        qslgen.unlink_if_exists(test_file)
        self.assertFalse(test_file.exists())

    def test_unlink_empty_string_path(self):
        """Test unlink_if_exists with empty string path"""
        with self.assertRaises(FileNotFoundError):
            qslgen.unlink_if_exists("")


class TestRmtreeIfExists(unittest.TestCase):
    """Test cases for rmtree_if_exists function"""

    def setUp(self):
        """Create temporary directory for tests"""
        self.test_dir = tempfile.mkdtemp()

    def tearDown(self):
        """Clean up temporary directory"""
        if Path(self.test_dir).exists():
            shutil.rmtree(self.test_dir)

    def test_delete_existing_directory(self):
        """Test deleting an existing directory"""
        # Create a test directory
        test_dir_path = Path(self.test_dir) / "test_dir"
        test_dir_path.mkdir()

        # Verify directory exists
        self.assertTrue(test_dir_path.exists())

        # Delete the directory
        qslgen.rmtree_if_exists(test_dir_path)

        # Verify directory is deleted
        self.assertFalse(test_dir_path.exists())

    def test_delete_directory_with_files(self):
        """Test deleting a directory containing files"""
        # Create a test directory with files
        test_dir_path = Path(self.test_dir) / "test_dir_with_files"
        test_dir_path.mkdir()

        # Add files to the directory
        for i in range(3):
            test_file = test_dir_path / f"file_{i}.txt"
            with test_file.open("w") as f:
                f.write(f"content {i}")

        # Verify directory and files exist
        self.assertTrue(test_dir_path.exists())
        self.assertEqual(len(list(test_dir_path.iterdir())), 3)

        # Delete the directory
        qslgen.rmtree_if_exists(test_dir_path)

        # Verify directory and files are deleted
        self.assertFalse(test_dir_path.exists())

    def test_delete_nested_directories(self):
        """Test deleting nested directories with files"""
        # Create nested directories
        test_dir_path = Path(self.test_dir) / "parent"
        (test_dir_path / "child1" / "grandchild").mkdir(parents=True, exist_ok=True)
        (test_dir_path / "child2").mkdir(parents=True, exist_ok=True)

        # Add files at different levels
        with (test_dir_path / "root_file.txt").open("w") as f:
            f.write("root")
        with (test_dir_path / "child1" / "child_file.txt").open("w") as f:
            f.write("child")
        with (test_dir_path / "child1" / "grandchild" / "deep_file.txt").open("w") as f:
            f.write("deep")

        # Verify directory structure exists
        self.assertTrue(test_dir_path.exists())

        # Delete the directory
        qslgen.rmtree_if_exists(test_dir_path)

        # Verify directory and all contents are deleted
        self.assertFalse(test_dir_path.exists())

    def test_delete_non_existing_directory(self):
        """Test deleting a non-existing directory - should not raise exception"""
        non_existing_dir = Path(self.test_dir) / "non_existing_dir"

        # Should not raise an exception
        try:
            qslgen.rmtree_if_exists(non_existing_dir)
        except FileNotFoundError:
            self.fail("rmtree_if_exists raised FileNotFoundError unexpectedly!")

    def test_delete_directory_with_special_characters(self):
        """Test deleting a directory with special characters in name"""
        test_dir_path = Path(self.test_dir) / "dir (special) [test]"
        test_dir_path.mkdir()

        with (test_dir_path / "file.txt").open("w") as f:
            f.write("test")

        self.assertTrue(test_dir_path.exists())
        qslgen.rmtree_if_exists(test_dir_path)
        self.assertFalse(test_dir_path.exists())

    def test_delete_empty_directory(self):
        """Test deleting an empty directory"""
        test_dir_path = Path(self.test_dir) / "empty_dir"
        test_dir_path.mkdir()

        self.assertTrue(test_dir_path.exists())
        qslgen.rmtree_if_exists(test_dir_path)
        self.assertFalse(test_dir_path.exists())

    def test_rmtree_empty_string_path(self):
        """Test rmtree_if_exists with empty string path"""
        with self.assertRaises(FileNotFoundError):
            qslgen.rmtree_if_exists("")


class TestGenerateQslImagePdf(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.mkdtemp()

        self.qso = QSO(
            {
                "STATION_CALLSIGN": "K1ABC",
                "CALL": "IW9YZA",
                "QSO_DATE": "20251005",
                "TIME_ON": "123000",
                "BAND": "20m",
                "MODE": "FT8",
            }
        )

    def tearDown(self):
        shutil.rmtree(self.tempdir, ignore_errors=True)

    @patch("qsl_generator.logger.error")
    def test_no_output_selected(self, mock_error):

        qslgen.generate_qsl_image_pdf(
            [self.qso],
            _image=False,
            _pdf=False,
        )

        mock_error.assert_called_once_with("No output specified!")

    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    def test_dry_run_image(self, mock_renderer):

        qslgen.generate_qsl_image_pdf(
            [self.qso],
            _image=True,
            _pdf=False,
            _dry_run=True,
        )

        mock_renderer.assert_called()

    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    def test_generate_image(self, mock_renderer):

        renderer_instance = MagicMock()
        mock_renderer.return_value.__enter__.return_value = renderer_instance

        qslgen.generate_qsl_image_pdf(
            [self.qso],
            _image=True,
            _pdf=False,
            _out_folder=self.tempdir,
        )

        renderer_instance.render.assert_called()

    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    def test_generate_image_output_names_are_numbered(self, mock_renderer):
        """Each image gets its own zero-padded, 1-based index in the file name."""
        renderer_instance = MagicMock()
        mock_renderer.return_value.__enter__.return_value = renderer_instance

        qso_other = QSO({**self.qso._d, "CALL": "IK4XYZ"})

        qslgen.generate_qsl_image_pdf(
            [self.qso, qso_other],
            _image=True,
            _pdf=False,
            _out_filename="cards.pdf",
            _out_folder=self.tempdir,
            _format="png",
        )

        out_names = [
            Path(c.args[1]).name for c in renderer_instance.render.call_args_list
        ]
        self.assertEqual(out_names, ["cards_0001.png", "cards_0002.png"])

    @patch("qsl_generator.build_sheet_pdf")
    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    @patch("qsl_generator.pypdf.PdfWriter")
    def test_generate_pdf_grid(self, mock_writer, mock_renderer, mock_build_sheet_pdf):

        renderer_instance = MagicMock()
        mock_renderer.return_value.__enter__.return_value = renderer_instance

        writer_instance = MagicMock()
        mock_writer.return_value = writer_instance

        qslgen.generate_qsl_image_pdf(
            [self.qso],
            _image=False,
            _pdf=True,
            _grid=True,
            _out_folder=self.tempdir,
        )

        renderer_instance.render.assert_called()
        mock_build_sheet_pdf.assert_called_once()
        self.assertEqual(
            mock_build_sheet_pdf.call_args.args[1],
            str(Path(self.tempdir) / "qsl_grid.pdf"),
        )

    @patch("qsl_generator.build_sheet_pdf")
    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    @patch("qsl_generator.pypdf.PdfWriter")
    def test_generate_pdf_without_grid(
        self, mock_writer, mock_renderer, mock_build_sheet_pdf
    ):
        renderer_instance = MagicMock()
        mock_renderer.return_value.__enter__.return_value = renderer_instance

        qslgen.generate_qsl_image_pdf(
            [self.qso],
            _image=False,
            _pdf=True,
            _grid=False,
            _out_folder=self.tempdir,
        )

        renderer_instance.render.assert_called()
        mock_build_sheet_pdf.assert_not_called()
        self.assertFalse((Path(self.tempdir) / "qsl_grid.pdf").exists())

    @patch("qsl_generator.build_sheet_pdf")
    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    @patch("qsl_generator.pypdf.PdfWriter")
    @patch("qsl_generator.tempfile.mkdtemp")
    def test_pdf_temporary_files_with_grid_stay_in_output_dir(
        self,
        mock_mkdtemp,
        mock_writer,
        mock_renderer,
        mock_build_sheet_pdf,
    ):
        project_dir = Path(self.tempdir)
        temp_dir = project_dir / f"{qslgen.TEMP_FOLDER_PREFIX}test"

        def create_temp_dir(prefix):
            self.assertEqual(prefix, qslgen.TEMP_FOLDER_PREFIX)
            temp_dir.mkdir()
            return str(temp_dir)

        mock_mkdtemp.side_effect = create_temp_dir

        renderer_instance = MagicMock()
        mock_renderer.return_value.__enter__.return_value = renderer_instance
        rendered_paths = []
        temp_files_during_render = []

        def render_page(template_path, output_path, *_args):
            template_path = Path(template_path)
            output_path = Path(output_path)
            self.assertTrue(template_path.is_file())
            self.assertEqual(template_path.parent, temp_dir)
            self.assertEqual(template_path.name, qslgen.TEMPLATE_TEMP_FILENAME)
            output_path.write_bytes(b"page pdf")
            rendered_paths.append(output_path)
            temp_files_during_render.append({path.name for path in temp_dir.iterdir()})

        renderer_instance.render.side_effect = render_page

        writer_instance = MagicMock()
        mock_writer.return_value = writer_instance
        temp_files_at_merge = []
        final_pdf = project_dir / "cards.pdf"

        def write_final_pdf(output_path):
            temp_files_at_merge.extend(path.name for path in temp_dir.iterdir())
            Path(output_path).write_bytes(b"final pdf")

        writer_instance.write.side_effect = write_final_pdf
        qso_other = QSO({**self.qso._d, "CALL": "IK4XYZ"})

        qslgen.generate_qsl_image_pdf(
            [self.qso, qso_other],
            _pdf=True,
            _grid=True,
            _out_filename=str(final_pdf),
            _out_folder=str(project_dir),
        )

        expected_temp_files = {
            qslgen.TEMPLATE_TEMP_FILENAME,
            qslgen.PDF_TEMP_NAME_PATTERN % 0,
            qslgen.PDF_TEMP_NAME_PATTERN % 1,
        }
        mock_mkdtemp.assert_called_once_with(prefix=qslgen.TEMP_FOLDER_PREFIX)
        self.assertEqual(
            [path.name for path in rendered_paths],
            [
                qslgen.PDF_TEMP_NAME_PATTERN % 0,
                qslgen.PDF_TEMP_NAME_PATTERN % 1,
            ],
        )
        self.assertEqual(
            temp_files_during_render,
            [
                {qslgen.TEMPLATE_TEMP_FILENAME, qslgen.PDF_TEMP_NAME_PATTERN % 0},
                expected_temp_files,
            ],
        )
        self.assertEqual(set(temp_files_at_merge), expected_temp_files)
        mock_build_sheet_pdf.assert_called_once_with(
            rendered_paths,
            str(project_dir / "qsl_grid.pdf"),
            gap_mm=0.0,
            margin_mm=5.0,
            add_grid=True,
            right_align=False,
            width=0.0,
            height=0.0,
        )
        self.assertEqual(
            [call.args[0] for call in writer_instance.append.call_args_list],
            [str(path) for path in rendered_paths],
        )
        self.assertTrue(final_pdf.is_file())
        self.assertEqual(final_pdf.read_bytes(), b"final pdf")
        self.assertFalse(temp_dir.exists())

    @patch("qsl_generator.build_sheet_pdf")
    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    @patch("qsl_generator.pypdf.PdfWriter")
    @patch("qsl_generator.tempfile.mkdtemp")
    def test_pdf_temporary_files_without_grid_stay_in_output_dir(
        self,
        mock_mkdtemp,
        mock_writer,
        mock_renderer,
        mock_build_sheet_pdf,
    ):
        project_dir = Path(self.tempdir)
        temp_dir = project_dir / f"{qslgen.TEMP_FOLDER_PREFIX}test"

        def create_temp_dir(prefix):
            self.assertEqual(prefix, qslgen.TEMP_FOLDER_PREFIX)
            temp_dir.mkdir()
            return str(temp_dir)

        mock_mkdtemp.side_effect = create_temp_dir

        renderer_instance = MagicMock()
        mock_renderer.return_value.__enter__.return_value = renderer_instance
        rendered_paths = []
        temp_files_during_render = []

        def render_page(template_path, output_path, *_args):
            template_path = Path(template_path)
            output_path = Path(output_path)
            self.assertTrue(template_path.is_file())
            self.assertEqual(template_path.parent, temp_dir)
            self.assertEqual(template_path.name, qslgen.TEMPLATE_TEMP_FILENAME)
            output_path.write_bytes(b"page pdf")
            rendered_paths.append(output_path)
            temp_files_during_render.append({path.name for path in temp_dir.iterdir()})

        renderer_instance.render.side_effect = render_page

        writer_instance = MagicMock()
        mock_writer.return_value = writer_instance
        temp_files_at_merge = []
        final_pdf = project_dir / "cards.pdf"

        def write_final_pdf(output_path):
            temp_files_at_merge.extend(path.name for path in temp_dir.iterdir())
            Path(output_path).write_bytes(b"final pdf")

        writer_instance.write.side_effect = write_final_pdf
        qso_other = QSO({**self.qso._d, "CALL": "IK4XYZ"})

        qslgen.generate_qsl_image_pdf(
            [self.qso, qso_other],
            _pdf=True,
            _grid=False,
            _out_filename=str(final_pdf),
            _out_folder=str(project_dir),
        )

        expected_temp_files = {
            qslgen.TEMPLATE_TEMP_FILENAME,
            qslgen.PDF_TEMP_NAME_PATTERN % 0,
            qslgen.PDF_TEMP_NAME_PATTERN % 1,
        }
        mock_mkdtemp.assert_called_once_with(prefix=qslgen.TEMP_FOLDER_PREFIX)
        self.assertEqual(
            [path.name for path in rendered_paths],
            [
                qslgen.PDF_TEMP_NAME_PATTERN % 0,
                qslgen.PDF_TEMP_NAME_PATTERN % 1,
            ],
        )
        self.assertEqual(
            temp_files_during_render,
            [
                {qslgen.TEMPLATE_TEMP_FILENAME, qslgen.PDF_TEMP_NAME_PATTERN % 0},
                expected_temp_files,
            ],
        )
        self.assertEqual(set(temp_files_at_merge), expected_temp_files)
        mock_build_sheet_pdf.assert_not_called()
        self.assertEqual(
            [call.args[0] for call in writer_instance.append.call_args_list],
            [str(path) for path in rendered_paths],
        )
        self.assertTrue(final_pdf.is_file())
        self.assertEqual(final_pdf.read_bytes(), b"final pdf")
        self.assertFalse(temp_dir.exists())
        self.assertFalse((project_dir / "qsl_grid.pdf").exists())

    @patch("qsl_generator.build_sheet_pdf")
    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    def test_generate_image_and_pdf(
        self,
        mock_renderer,
        mock_build_sheet_pdf,
    ):
        renderer_instance = MagicMock()
        mock_renderer.return_value.__enter__.return_value = renderer_instance

        qslgen.generate_qsl_image_pdf(
            [self.qso],
            _image=True,
            _pdf=True,
            _grid=True,
            _out_folder=self.tempdir,
        )

        self.assertGreaterEqual(
            renderer_instance.render.call_count,
            2,
        )
        mock_build_sheet_pdf.assert_called_once()

    @patch("qsl_generator.build_sheet_pdf")
    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    def test_generate_image_and_pdf_without_grid(
        self,
        mock_renderer,
        mock_build_sheet_pdf,
    ):
        renderer_instance = MagicMock()
        mock_renderer.return_value.__enter__.return_value = renderer_instance

        qslgen.generate_qsl_image_pdf(
            [self.qso],
            _image=True,
            _pdf=True,
            _grid=False,
            _out_folder=self.tempdir,
        )

        self.assertGreaterEqual(renderer_instance.render.call_count, 2)
        mock_build_sheet_pdf.assert_not_called()
        self.assertFalse((Path(self.tempdir) / "qsl_grid.pdf").exists())

    @patch("qsl_generator.build_sheet_pdf")
    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    def test_progress_queue_reports_render_and_pdf_stages(
        self,
        mock_renderer,
        mock_build_sheet_pdf,
    ):
        renderer_instance = MagicMock()
        mock_renderer.return_value.__enter__.return_value = renderer_instance
        progress_queue = Queue()

        qslgen.generate_qsl_image_pdf(
            [self.qso],
            _image=True,
            _pdf=True,
            _grid=True,
            _out_filename=str(Path(self.tempdir) / "cards.pdf"),
            _out_folder=self.tempdir,
            progress_queue=progress_queue,
        )

        updates = []
        while not progress_queue.empty():
            updates.append(progress_queue.get_nowait())

        self.assertEqual(
            [(update.stage, update.completed, update.total) for update in updates],
            [
                ("rendering", 0, 1),
                ("rendering", 1, 1),
                ("assembling_pdf", 0, 1),
                ("assembling_pdf", 1, 1),
                ("done", 1, 1),
            ],
        )
        mock_build_sheet_pdf.assert_called_once()

    @patch("qsl_generator.build_sheet_pdf")
    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    def test_progress_queue_reports_render_and_pdf_stages_without_grid(
        self,
        mock_renderer,
        mock_build_sheet_pdf,
    ):
        renderer_instance = MagicMock()
        mock_renderer.return_value.__enter__.return_value = renderer_instance
        progress_queue = Queue()

        qslgen.generate_qsl_image_pdf(
            [self.qso],
            _image=True,
            _pdf=True,
            _grid=False,
            _out_filename=str(Path(self.tempdir) / "cards.pdf"),
            _out_folder=self.tempdir,
            progress_queue=progress_queue,
        )

        updates = []
        while not progress_queue.empty():
            updates.append(progress_queue.get_nowait())

        self.assertEqual(
            [(update.stage, update.completed, update.total) for update in updates],
            [
                ("rendering", 0, 1),
                ("rendering", 1, 1),
                ("assembling_pdf", 0, 1),
                ("assembling_pdf", 1, 1),
                ("done", 1, 1),
            ],
        )
        mock_build_sheet_pdf.assert_not_called()
        self.assertFalse((Path(self.tempdir) / "qsl_grid.pdf").exists())

    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    def test_empty_qso_list(self, mock_renderer):

        qslgen.generate_qsl_image_pdf(
            [],
            _image=True,
            _out_folder=self.tempdir,
        )

        mock_renderer.assert_not_called()

    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    def test_multiple_qso_rendered(self, mock_renderer):

        qso2 = QSO(
            {
                "STATION_CALLSIGN": "K1ABC",
                "CALL": "IK4XYZ",
                "QSO_DATE": "20251005",
                "TIME_ON": "123000",
                "BAND": "40m",
                "MODE": "CW",
            }
        )

        renderer_instance = MagicMock()
        mock_renderer.return_value.__enter__.return_value = renderer_instance

        qslgen.generate_qsl_image_pdf(
            [self.qso, qso2],
            _image=True,
            _out_folder=self.tempdir,
        )

        self.assertEqual(
            renderer_instance.render.call_count,
            2,
        )

    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    @patch("qsl_generator.Environment")
    def test_qso_keys_are_lowercased(
        self,
        mock_env,
        mock_renderer,
    ):

        template = MagicMock()
        mock_env.return_value.get_template.return_value = template

        qslgen.generate_qsl_image_pdf(
            [self.qso],
            _image=True,
            _dry_run=True,
        )

        _, kwargs = template.render.call_args

        self.assertIn("call", kwargs["qso"])
        self.assertNotIn("CALL", kwargs["qso"])

    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    @patch("qsl_generator.Environment")
    def test_qsos_keys_are_lowercased(
        self,
        mock_env,
        mock_renderer,
    ):

        template = MagicMock()
        mock_env.return_value.get_template.return_value = template

        qslgen.generate_qsl_image_pdf(
            [self.qso] * 2,
            _image=True,
            _dry_run=True,
        )

        _, kwargs = template.render.call_args

        self.assertIn("call", kwargs["qsos"][0])
        self.assertNotIn("CALL", kwargs["qsos"][0])

    @patch("qsl_generator.build_sheet_pdf")
    @patch("qsl_generator.Path.is_file")
    @patch("qsl_generator.pypdf.PdfWriter")
    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    def test_pdf_merge_called(
        self,
        mock_renderer,
        mock_writer,
        mock_isfile,
        mock_build_sheet_pdf,
    ):

        mock_isfile.return_value = True

        writer_instance = MagicMock()
        mock_writer.return_value = writer_instance

        renderer_instance = MagicMock()
        mock_renderer.return_value.__enter__.return_value = renderer_instance

        qslgen.generate_qsl_image_pdf(
            [self.qso],
            _pdf=True,
            _grid=True,
            _out_folder=self.tempdir,
        )

        writer_instance.append.assert_called()
        writer_instance.write.assert_called()
        mock_build_sheet_pdf.assert_called_once()

    @patch("qsl_generator.build_sheet_pdf")
    @patch("qsl_generator.Path.is_file")
    @patch("qsl_generator.pypdf.PdfWriter")
    @patch("qsl_generator.playwright_wrapper.QSLRenderer")
    def test_pdf_merge_not_called(
        self,
        mock_renderer,
        mock_writer,
        mock_isfile,
        mock_build_sheet_pdf,
    ):

        mock_isfile.return_value = True

        writer_instance = MagicMock()
        mock_writer.return_value = writer_instance

        renderer_instance = MagicMock()
        mock_renderer.return_value.__enter__.return_value = renderer_instance

        qslgen.generate_qsl_image_pdf(
            [self.qso],
            _pdf=True,
            _grid=False,
            _out_folder=self.tempdir,
        )

        writer_instance.append.assert_called()
        writer_instance.write.assert_called()
        mock_build_sheet_pdf.assert_not_called()

@pytest.mark.parametrize(
    "filename",
    [
        "samples/lowercase_callsigns.adi",
        "samples/mixed_case_callsigns.adi",
    ],
)
def test_grouping_preserves_qsos_with_mixed_case_callsigns(filename):
    qsos = adif.qso_list_from_file(filename)
    groups = list(qslgen.qso_list_generator(qsos, 10))

    assert len(groups) == 2
    assert sum(map(len, groups)) == len([qso for qso in qsos if qso.is_valid()])
    assert {
        group[0]._d["CALL"]: [qso._d["QSO_DATE"] for qso in group] for group in groups
    } == {
        "DL1ABC": ["20260912", "20260913"],
        "K1XYZ": ["20260912"],
    }


def test_grouping_keeps_portable_callsign_separate():
    qso_data = {
        "STATION_CALLSIGN": "IU4PRA",
        "QSO_DATE": "20260912",
        "TIME_ON": "101500",
        "BAND": "20M",
        "MODE": "SSB",
    }
    qsos = [
        QSO({**qso_data, "CALL": "DL1ABC"}),
        QSO({**qso_data, "CALL": "DL1ABC/P"}),
    ]

    groups = list(qslgen.qso_list_generator(qsos, 10))

    assert {group[0]._d["CALL"] for group in groups} == {"DL1ABC", "DL1ABC/P"}


def test_grouping_splits_batches_by_station_and_recipient():
    def make_qso(station, recipient):
        return QSO(
            {
                "STATION_CALLSIGN": station,
                "CALL": recipient,
                "QSO_DATE": "20260912",
                "TIME_ON": "101500",
                "BAND": "20M",
                "MODE": "SSB",
            }
        )

    qsos = [
        make_qso("IU4PRA", "DL1ABC"),
        make_qso("IU4PRA", "DL1ABC"),
        make_qso("IU4PRA", "DL1ABC"),
        make_qso("IU4PRA", "K1XYZ"),
        make_qso("W1AW", "DL1ABC"),
    ]

    groups = list(qslgen.qso_list_generator(qsos, 2, check_valid=False))

    assert groups == [[qsos[0], qsos[1]], [qsos[2]], [qsos[3]], [qsos[4]]]


def test_grouping_ignores_non_qso_entries():
    qso = QSO(
        {
            "STATION_CALLSIGN": "IU4PRA",
            "CALL": "DL1ABC",
            "QSO_DATE": "20260912",
            "TIME_ON": "101500",
            "BAND": "20M",
            "MODE": "SSB",
        }
    )

    assert list(qslgen.qso_list_generator([None, {}, qso], 10)) == [[qso]]


def test_grouping_validates_each_qso_once():
    qsos = [
        QSO(
            {
                "STATION_CALLSIGN": "IU4PRA",
                "CALL": "DL1ABC",
                "QSO_DATE": "20260912",
                "TIME_ON": "101500",
                "BAND": "20M",
                "MODE": "SSB",
            }
        )
        for _ in range(3)
    ]

    with patch.object(
        QSO, "is_valid", autospec=True, side_effect=[True, False, True]
    ) as is_valid:
        groups = list(qslgen.qso_list_generator(qsos, 10))

    assert groups == [[qsos[0], qsos[2]]]
    assert is_valid.call_count == len(qsos)


def test_grouping_skips_validation_when_check_valid_is_false():
    invalid_qso = QSO({"STATION_CALLSIGN": "IU4PRA"})

    with patch.object(QSO, "is_valid", autospec=True) as is_valid:
        groups = list(qslgen.qso_list_generator([invalid_qso], 10, check_valid=False))

    assert groups == [[invalid_qso]]
    is_valid.assert_not_called()


def test_grouping_warns_for_multiple_sending_stations(caplog):
    qsos = [
        QSO(
            {
                "STATION_CALLSIGN": station,
                "CALL": "DL1ABC",
                "QSO_DATE": "20260912",
                "TIME_ON": "101500",
                "BAND": "20M",
                "MODE": "SSB",
            }
        )
        for station in ("IU4PRA", "W1AW")
    ]

    groups = list(qslgen.qso_list_generator(qsos, 10))

    assert groups == [[qso] for qso in qsos]
    assert "Found 2 unique sending stations" in caplog.text


def test_grouping_ignores_invalid_qso_missing_callsign_fields():
    valid_qso = QSO(
        {
            "STATION_CALLSIGN": "IU4PRA",
            "CALL": "DL1ABC",
            "QSO_DATE": "20260912",
            "TIME_ON": "101500",
            "BAND": "20M",
            "MODE": "SSB",
        }
    )
    invalid_qso = QSO({"STATION_CALLSIGN": "IU4PRA"})

    groups = list(qslgen.qso_list_generator([valid_qso, invalid_qso], 10))

    assert groups == [[valid_qso]]


class TestSplitEvery(unittest.TestCase):
    def test_with_every_multiple(self):
        _split = [line for line in qslgen.split_every([i for i in range(15)], 5)]
        self.assertEqual(
            _split, [[0, 1, 2, 3, 4], [5, 6, 7, 8, 9], [10, 11, 12, 13, 14]]
        )

    def test_with_every_non_multiple(self):
        _split = [line for line in qslgen.split_every([i for i in range(13)], 5)]
        self.assertEqual(_split, [[0, 1, 2, 3, 4], [5, 6, 7, 8, 9], [10, 11, 12]])

    def test_with_every_smaller(self):
        _split = [line for line in qslgen.split_every([i for i in range(3)], 5)]
        self.assertEqual(_split, [[0, 1, 2]])

    def test_with_every_one(self):
        _split = [line for line in qslgen.split_every([i for i in range(3)], 1)]
        self.assertEqual(_split, [[0], [1], [2]])


if __name__ == "__main__":
    unittest.main()
