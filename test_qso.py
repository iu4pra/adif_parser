#!/usr/bin/python3

# This software under the MIT License
# Unit test for QSO class

import datetime
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, mock_open, patch

from requests.exceptions import RequestException

import adif
from qso import QSO, RandomCallGenerator


class QSOTest(unittest.TestCase):
    def test_blank_qso_not_valid(self):
        """A blank QSO must not be valid"""
        self.assertFalse(QSO({}).is_valid())

    def test_valid_qso(self):
        # A perfectly valid QSO dictionary
        data = {
            "STATION_CALLSIGN": "K1ABC",
            "CALL": "W1AW",
            "QSO_DATE": "20230101",
            "TIME_ON": "120000",
            "BAND": "20m",
            "MODE": "CW",
        }
        q = QSO(data)
        self.assertTrue(q.is_valid())

    def test_to_string(self):
        data = {
            "CALL": "W1AW",
            "QSO_DATE": "20230101",
            "TIME_ON": "120000",
            "BAND": "20m",
            "MODE": "CW",
        }
        q = QSO(data)
        self.assertEqual(
            q.__str__(),
            "CALL = W1AW\nQSO_DATE = 20230101\nTIME_ON = 120000\nBAND = 20m\nMODE = CW\n",
        )

    def test_qso_essential_fields(self):
        """A QSO must contain all essential fields"""
        _adif_string = adif.parse_adif_string(
            "<STATION_CALLSIGN:5>W1ABC <QSO_DATE:8>20251005 <TIME_ON:6>123000 <CALL:6>IW9YZA <BAND:3>12m <MODE:3>FT8 <RST_SENT:2>-- <RST_RCVD:2>-- <EOR>"
        )
        _qso_list = adif.adif_to_qso_list(_adif_string)
        self.assertEqual(len(_qso_list), 1)
        self.assertTrue(_qso_list[0].is_valid())

    def test_null_field_1(self):
        # Missing TIME_ON
        data = {"CALL": "W1AW", "QSO_DATE": "", "TIME_ON": "120000", "MODE": "CW"}
        q = QSO(data)
        self.assertFalse(q.is_valid())

    def test_null_field_2(self):
        # Missing TIME_ON
        data = {"CALL": "W1AW", "QSO_DATE": "20230101", "TIME_ON": None, "MODE": "CW"}
        q = QSO(data)
        self.assertFalse(q.is_valid())

    def test_missing_essential_field_single_1(self):
        # Missing TIME_ON
        data = {
            "STATION_CALLSIGN": "W1ABC",
            "CALL": "W1AW",
            "QSO_DATE": "20230101",
            "BAND": "20m",
            "MODE": "CW",
        }
        q = QSO(data)
        self.assertFalse(q.is_valid())

    def test_missing_essential_field_single_2(self):
        # Missing STATION_CALLSIGN
        data = {
            "CALL": "W1AW",
            "QSO_DATE": "20230101",
            "TIME_ON": "120000",
            "BAND": "20m",
            "MODE": "CW",
        }
        q = QSO(data)
        self.assertFalse(q.is_valid())

    def test_missing_essential_field_list(self):
        # Missing TIME_ON
        data = {
            "CALL": "W1AW",
            "QSO_DATE": "20230101",
            "TIME_ON": "120000",
            "MODE": "CW",
        }
        q = QSO(data)
        self.assertFalse(q.is_valid())

    def test_freq_instead_of_band(self):
        # The logic allows EITHER Band OR Freq. Test Freq only.
        data = {
            "STATION_CALLSIGN": "W1ABC",
            "CALL": "W1AW",
            "QSO_DATE": "20230101",
            "TIME_ON": "120000",
            "FREQ": "14.000",
            "MODE": "SSB",
        }
        q = QSO(data)
        self.assertTrue(q.is_valid())

    def test_missing_band_and_freq(self):
        data = {
            "STATION_CALLSIGN": "W1ABC",
            "CALL": "W1AW",
            "QSO_DATE": "20230101",
            "TIME_ON": "120000",
            "MODE": "CW",
        }
        self.assertFalse(QSO(data).is_valid())

    def test_normalization(self):
        # Test that lowercase input keys are converted to uppercase
        data = {"call": "K1ABC"}  # lowercase key
        q = QSO(data)

        # Internal dictionary should have 'CALL'
        self.assertIn("CALL", q._d)
        self.assertEqual(q._d["CALL"], "K1ABC")

    def test_call_value_is_normalized_to_uppercase(self):
        q = QSO({"CALL": "dl1abc"})

        self.assertEqual(q._d["CALL"], "DL1ABC")

    def test_station_callsign_value_is_normalized_to_uppercase(self):
        q = QSO({"STATION_CALLSIGN": "iu4pra"})

        self.assertEqual(q._d["STATION_CALLSIGN"], "IU4PRA")

    def test_non_dictionary_data_is_rejected(self):
        with self.assertRaises(AssertionError):
            QSO([])


class QSOValidationTest(unittest.TestCase):
    def make_qso(self, **overrides):
        data = {
            "STATION_CALLSIGN": "K1ABC",
            "CALL": "W1AW",
            "QSO_DATE": "20230101",
            "TIME_ON": "120000",
            "BAND": "20m",
            "MODE": "CW",
        }
        data.update(overrides)
        return QSO(data)

    def test_lowercase_uppercase_field_is_invalid(self):
        qso = self.make_qso()
        qso._d["CALL"] = "w1aw"
        self.assertFalse(qso.is_valid())

    def test_invalid_station_callsign_regex(self):
        qso = self.make_qso()
        qso._d["STATION_CALLSIGN"] = "W 1AW"
        self.assertFalse(qso.is_valid())

    def test_invalid_call_regex(self):
        qso = self.make_qso()
        qso._d["CALL"] = "W 1AW"
        self.assertFalse(qso.is_valid())

    def test_invalid_qso_date_is_rejected(self):
        self.assertFalse(self.make_qso(QSO_DATE="20230230").is_valid())

    def test_invalid_qso_date_off_is_rejected(self):
        self.assertFalse(
            self.make_qso(QSO_DATE_OFF="20230230", TIME_OFF="130000").is_valid()
        )

    def test_invalid_time_on_is_rejected(self):
        self.assertFalse(self.make_qso(TIME_ON="246000").is_valid())

    def test_invalid_time_off_is_rejected(self):
        self.assertFalse(
            self.make_qso(QSO_DATE_OFF="20230101", TIME_OFF="246000").is_valid()
        )

    def test_qso_ending_before_start_is_rejected(self):
        self.assertFalse(
            self.make_qso(QSO_DATE_OFF="20221231", TIME_OFF="230000").is_valid()
        )

    @patch.object(QSO, "timestamp", side_effect=ValueError("invalid timestamp"))
    def test_timestamp_error_during_validation_is_rejected(self, mock_timestamp):
        qso = self.make_qso(QSO_DATE_OFF="20230101", TIME_OFF="130000")

        self.assertFalse(qso.is_valid())
        mock_timestamp.assert_called_once_with("20230101", "120000")


class QSODateTimeValidationTest(unittest.TestCase):
    def test_is_valid_date_accepts_valid_date(self):
        self.assertTrue(QSO.is_valid_date("20240229"))

    def test_is_valid_date_rejects_invalid_date(self):
        self.assertFalse(QSO.is_valid_date("20230229"))
        self.assertFalse(QSO.is_valid_date("2024-02-29"))

    def test_is_valid_time_accepts_hhmm_and_hhmmss(self):
        self.assertTrue(QSO.is_valid_time("1234"))
        self.assertTrue(QSO.is_valid_time("123456"))

    def test_is_valid_time_rejects_invalid_time(self):
        self.assertFalse(QSO.is_valid_time("246000"))
        self.assertFalse(QSO.is_valid_time("12:34"))


class QSOTimestampTest(unittest.TestCase):
    def test_timestamp(self):
        timestamp = QSO.timestamp("20230101", "123456")

        self.assertEqual(
            timestamp,
            datetime.datetime(2023, 1, 1, 12, 34, 56, tzinfo=datetime.timezone.utc),
        )

    def test_timestamp_truncates_extra_characters(self):
        timestamp = QSO.timestamp("2023010199", "123456789")

        self.assertEqual(
            timestamp,
            datetime.datetime(2023, 1, 1, 12, 34, 56, tzinfo=datetime.timezone.utc),
        )

    def test_timestamp_pads_short_time(self):
        timestamp = QSO.timestamp("20230101", "1234")

        self.assertEqual(
            timestamp,
            datetime.datetime(2023, 1, 1, 12, 34, 0, tzinfo=datetime.timezone.utc),
        )

    def test_timestamp_on(self):
        q = QSO(
            {
                "STATION_CALLSIGN": "K1ABC",
                "CALL": "W1AW",
                "QSO_DATE": "20230101",
                "TIME_ON": "123456",
                "BAND": "20m",
                "MODE": "CW",
            }
        )

        self.assertEqual(
            q.timestamp_on(),
            datetime.datetime(2023, 1, 1, 12, 34, 56, tzinfo=datetime.timezone.utc),
        )

    def test_timestamp_on_invalid_qso(self):
        with self.assertRaises(ValueError):
            QSO({}).timestamp_on()

    def test_timestamp_off(self):
        q = QSO(
            {
                "STATION_CALLSIGN": "K1ABC",
                "CALL": "W1AW",
                "QSO_DATE": "20230101",
                "TIME_ON": "123456",
                "QSO_DATE_OFF": "20230102",
                "TIME_OFF": "010203",
                "BAND": "20m",
                "MODE": "CW",
            }
        )

        self.assertEqual(
            q.timestamp_off(),
            datetime.datetime(2023, 1, 2, 1, 2, 3, tzinfo=datetime.timezone.utc),
        )

    def test_timestamp_off_invalid_qso(self):
        with self.assertRaises(ValueError):
            QSO({}).timestamp_off()


class RandomQSOTest(unittest.TestCase):
    def test_random_valid_qso_is_valid(self):
        self.assertTrue(QSO.random(valid=True).is_valid())

    def test_random_invalid_qso_is_invalid(self):
        self.assertFalse(QSO.random(valid=False).is_valid())


class RandomCallGeneratorTest(unittest.TestCase):
    def setUp(self):
        RandomCallGenerator.reset_scp()

    def tearDown(self):
        RandomCallGenerator.reset_scp()

    @patch.object(RandomCallGenerator, "scp_fail", False)
    @patch("qso.Path.is_file", return_value=False)
    @patch("qso.requests.get")
    def test_download_failure_uses_random_generator(self, mock_get, mock_isfile):
        mock_get.return_value.status_code = 404  # Fake a failed connection

        with self.assertLogs(level="ERROR") as logs:
            callgen = RandomCallGenerator()

        self.assertIn("Failed to download SuperCheckPartial file", logs.output[0])
        self.assertIs(callgen.generate_call, RandomCallGenerator.generate_call_random)

    @patch.object(RandomCallGenerator, "scp_fail", False)
    @patch("qso.Path.is_file", return_value=False)
    @patch("qso.requests.get", side_effect=RequestException("offline"))
    def test_download_request_exception_uses_random_generator(
        self, mock_get, mock_isfile
    ):
        with self.assertLogs(level="WARNING") as logs:
            callgen = RandomCallGenerator()

        self.assertTrue(
            any("HTTP Error while downloading" in message for message in logs.output)
        )
        self.assertIs(callgen.generate_call, RandomCallGenerator.generate_call_random)

    @patch.object(RandomCallGenerator, "scp_fail", False)
    @patch("qso.Path.is_file", return_value=False)
    @patch("qso.requests.get", side_effect=OSError("network failure"))
    def test_download_unexpected_exception_uses_random_generator(
        self, mock_get, mock_isfile
    ):
        with self.assertLogs(level="ERROR") as logs:
            callgen = RandomCallGenerator()

        self.assertIn("Error while loading", logs.output[0])
        self.assertIs(callgen.generate_call, RandomCallGenerator.generate_call_random)

    def test_exit_logs_context_exception(self):
        callgen = RandomCallGenerator()
        error = ValueError("context failed")

        with self.assertLogs(level="ERROR") as logs:
            callgen.__exit__(ValueError, error, None)

        self.assertIn("Error: <class 'ValueError'>: context failed", logs.output[0])

    def test_callsign_is_generated_1(self):
        with patch.object(RandomCallGenerator, "load_scp", return_value=False):
            callgen = RandomCallGenerator()
        assert callgen.generate_call() is not None

    def test_callsign_is_generated_2(self):
        with patch.object(RandomCallGenerator, "load_scp", return_value=False):
            callgen = RandomCallGenerator()
        assert callgen.generate_call().strip() != ""

    @patch("qso.randint")
    def test_callsign_is_generated_local_1(self, mock_randint):
        mock_randint.return_value = 1
        callgen = RandomCallGenerator()
        assert callgen.generate_call_random() is not None

    @patch("qso.randint")
    def test_callsign_is_generated_local_2(self, mock_randint):
        mock_randint.return_value = 51
        callgen = RandomCallGenerator()
        assert callgen.generate_call_random() is not None

    @patch("qso.randint")
    def test_callsign_is_generated_local_3(self, mock_randint):
        mock_randint.return_value = 1
        callgen = RandomCallGenerator()
        assert callgen.generate_call_random().strip() != ""

    @patch("qso.randint")
    def test_callsign_is_generated_local_4(self, mock_randint):
        mock_randint.return_value = 51
        callgen = RandomCallGenerator()
        assert callgen.generate_call_random().strip() != ""

    @patch("qso.RandomCallGenerator.generate_call_random", wraps=None)
    @patch("qso.RandomCallGenerator.generate_call_scp", wraps=None)
    @patch("qso.RandomCallGenerator.load_scp", wraps=None)
    @patch("qso.Path.is_file")
    def test_scp_file_found_1(
        self, mock_isfile, mock_load_scp, mock_gencall_scp, mock_gencall_random
    ):
        mock_isfile.return_value = True
        callgen = RandomCallGenerator()
        callgen.generate_call()
        mock_load_scp.assert_called()
        mock_gencall_random.assert_not_called()
        mock_gencall_scp.assert_called()

    @patch("qso.RandomCallGenerator.generate_call_random", wraps=None)
    @patch("qso.RandomCallGenerator.generate_call_scp", wraps=None)
    @patch("qso.RandomCallGenerator.load_scp", wraps=None)
    @patch("qso.Path.is_file")
    def test_scp_file_not_found_1(
        self, mock_isfile, mock_loadscp, mock_gencall_scp, mock_gencall_random
    ):
        mock_isfile.return_value = False
        mock_loadscp.return_value = False
        callgen = RandomCallGenerator()
        callgen.generate_call()
        mock_gencall_scp.assert_not_called()
        mock_gencall_random.assert_called()

    @patch("qso.RandomCallGenerator.load_generator", wraps=None)
    @patch("qso.Path.is_file")
    def test_with_scope(self, mock_isfile, mock_load_generator):
        mock_isfile.return_value = False
        callgen = RandomCallGenerator()
        with callgen:
            mock_load_generator.assert_called()

    @patch.object(RandomCallGenerator, "load_scp", return_value=False)
    def test_with_scope_keeps_existing_generator(self, mock_load_scp):
        callgen = RandomCallGenerator()

        with (
            patch.object(RandomCallGenerator, "load_generator") as mock_load_generator,
            callgen as active_callgen,
        ):
            self.assertIs(active_callgen, callgen)

        mock_load_generator.assert_not_called()
        mock_load_scp.assert_called_once_with()

    @patch.object(RandomCallGenerator, "generate_call_random", return_value="K1ABC")
    @patch.object(RandomCallGenerator, "load_scp", return_value=False)
    def test_generate_call_scp_falls_back_to_random(
        self, mock_load_scp, mock_generate_call_random
    ):
        with self.assertLogs(level="WARNING") as logs:
            result = RandomCallGenerator.generate_call_scp()

        self.assertEqual(result, "K1ABC")
        mock_load_scp.assert_called_once_with()
        mock_generate_call_random.assert_called_once_with()
        self.assertIn("Falling back to random callsign generator", logs.output[0])

    @patch("qso.choice", return_value="W1AW")
    @patch.object(RandomCallGenerator, "load_scp", return_value=True)
    def test_generate_call_scp_chooses_from_loaded_calls(
        self, mock_load_scp, mock_choice
    ):
        RandomCallGenerator.scp_calls = ["K1ABC", "W1AW"]

        self.assertEqual(RandomCallGenerator.generate_call_scp(), "W1AW")

        mock_load_scp.assert_called_once_with()
        mock_choice.assert_called_once_with(["K1ABC", "W1AW"])

    @patch("qso.choices", return_value=["A", "B"])
    @patch("qso.choice", return_value="K")
    @patch("qso.randint", side_effect=[1, 4, 2])
    def test_random_callsign_uses_short_prefix_format(
        self, mock_randint, mock_choice, mock_choices
    ):
        self.assertEqual(RandomCallGenerator.generate_call_random(), "K4AB")

        self.assertEqual(mock_randint.call_count, 3)
        mock_choice.assert_called_once_with("KNW")
        mock_choices.assert_called_once_with("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=2)

    @patch("qso.choices", return_value=["A", "B", "C"])
    @patch("qso.choice", return_value="U")
    @patch("qso.randint", side_effect=[51, 5])
    def test_random_callsign_uses_i_prefix_format(
        self, mock_randint, mock_choice, mock_choices
    ):
        self.assertEqual(RandomCallGenerator.generate_call_random(), "IU5ABC")

        self.assertEqual(mock_randint.call_count, 2)
        mock_choice.assert_called_once_with("KUWZ")
        mock_choices.assert_called_once_with("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=3)


class RandomCallGeneratorSCPTest(unittest.TestCase):
    def setUp(self):
        RandomCallGenerator.reset_scp()

    def tearDown(self):
        RandomCallGenerator.reset_scp()

    @patch("qso.requests.get")
    def test_download_scp_success_writes_file(self, mock_get):
        content = b"!!Order,1,1\n#\nK1ABC\n"
        mock_get.return_value.status_code = 200
        mock_get.return_value.content = content
        mock_get.return_value.headers = {"Content-Length": str(len(content))}

        original_cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                self.assertTrue(RandomCallGenerator.download_scp())
                with Path("MASTER.SCP").open("rb") as downloaded_file:
                    self.assertEqual(downloaded_file.read(), content)
            finally:
                os.chdir(original_cwd)

        mock_get.assert_called_once_with(
            "https://www.supercheckpartial.com/downloads/MASTER.SCP",
            allow_redirects=True,
            timeout=5,
        )
        self.assertFalse(RandomCallGenerator.scp_fail)

    @patch("qso.requests.get")
    def test_download_scp_incomplete_response_preserves_existing_file(self, mock_get):
        content = b"!!Order,1,1\n#\nK1ABC\n"
        mock_get.return_value.status_code = 200
        mock_get.return_value.content = content
        mock_get.return_value.headers = {"Content-Length": str(len(content) + 10)}

        original_cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                with Path("MASTER.SCP").open("wb") as existing_file:
                    existing_file.write(b"previous SCP data")

                with self.assertLogs(level="ERROR") as logs:
                    self.assertFalse(RandomCallGenerator.download_scp())

                with Path("MASTER.SCP").open("rb") as existing_file:
                    self.assertEqual(existing_file.read(), b"previous SCP data")
                self.assertEqual(
                    [path.name for path in Path(directory).iterdir()], ["MASTER.SCP"]
                )
            finally:
                os.chdir(original_cwd)

        self.assertIn("Incomplete SuperCheckPartial download", logs.output[0])
        self.assertTrue(RandomCallGenerator.scp_fail)

    @patch("qso.requests.get")
    def test_download_scp_invalid_size_preserves_existing_file(self, mock_get):
        content = b"!!Order,1,1\n#\nK1ABC\n"
        mock_get.return_value.status_code = 200
        mock_get.return_value.content = content
        mock_get.return_value.headers = {"Content-Length": "test"}

        original_cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                with Path("MASTER.SCP").open("wb") as existing_file:
                    existing_file.write(b"previous SCP data")

                with self.assertLogs(level="ERROR") as logs:
                    self.assertFalse(RandomCallGenerator.download_scp())

                with Path("MASTER.SCP").open("rb") as existing_file:
                    self.assertEqual(existing_file.read(), b"previous SCP data")
                self.assertEqual(
                    [path.name for path in Path(directory).iterdir()], ["MASTER.SCP"]
                )
            finally:
                os.chdir(original_cwd)

        self.assertIn(
            "Invalid Content-Length for SuperCheckPartial file", logs.output[0]
        )
        self.assertTrue(RandomCallGenerator.scp_fail)

    @patch("qso.requests.get")
    def test_download_scp_invalid_format_preserves_existing_file(self, mock_get):
        mock_get.return_value.status_code = 200
        mock_get.return_value.content = b"<html>not an SCP file</html>"
        mock_get.return_value.headers = {}

        original_cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                with Path("MASTER.SCP").open("wb") as existing_file:
                    existing_file.write(b"previous SCP data")

                with self.assertLogs(level="ERROR") as logs:
                    self.assertFalse(RandomCallGenerator.download_scp())

                with Path("MASTER.SCP").open("rb") as existing_file:
                    self.assertEqual(existing_file.read(), b"previous SCP data")
                self.assertEqual(
                    [path.name for path in Path(directory).iterdir()], ["MASTER.SCP"]
                )
            finally:
                os.chdir(original_cwd)

        self.assertIn("invalid file format", logs.output[0])
        self.assertTrue(RandomCallGenerator.scp_fail)

    @patch("qso.requests.get")
    def test_download_scp_http_failure(self, mock_get):
        mock_get.return_value.status_code = 404

        with patch("qso.Path.open", mock_open()) as file_mock:
            self.assertFalse(RandomCallGenerator.download_scp())

        file_mock.assert_not_called()
        self.assertTrue(RandomCallGenerator.scp_fail)

    @patch("qso.requests.get", side_effect=RequestException("offline"))
    def test_download_scp_request_exception(self, mock_get):
        with self.assertLogs(level="WARNING") as logs:
            self.assertFalse(RandomCallGenerator.download_scp())

        mock_get.assert_called_once()
        self.assertIn("HTTP Error while downloading", logs.output[0])
        self.assertTrue(RandomCallGenerator.scp_fail)

    @patch("qso.requests.get")
    def test_download_scp_invalid_utf8_preserves_existing_file(self, mock_get):
        mock_get.return_value.status_code = 200
        mock_get.return_value.content = b"\xff\xfeinvalid"
        mock_get.return_value.headers = {}

        original_cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                Path("MASTER.SCP").write_bytes(b"previous SCP data")

                with self.assertLogs(level="ERROR") as logs:
                    self.assertFalse(RandomCallGenerator.download_scp())

                self.assertEqual(Path("MASTER.SCP").read_bytes(), b"previous SCP data")
                self.assertEqual(
                    [path.name for path in Path(directory).iterdir()], ["MASTER.SCP"]
                )
            finally:
                os.chdir(original_cwd)

        self.assertIn("not valid UTF-8", logs.output[0])
        self.assertTrue(RandomCallGenerator.scp_fail)

    @patch("qso.Path.replace", side_effect=OSError("disk full"))
    @patch("qso.requests.get")
    def test_download_scp_write_oserror_cleans_up_temp_file(
        self, mock_get, mock_replace
    ):
        content = b"!!Order,1,1\n#\nK1ABC\n"
        mock_get.return_value.status_code = 200
        mock_get.return_value.content = content
        mock_get.return_value.headers = {"Content-Length": str(len(content))}

        original_cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                Path("MASTER.SCP").write_bytes(b"previous SCP data")

                with self.assertLogs(level="ERROR") as logs:
                    self.assertFalse(RandomCallGenerator.download_scp())

                self.assertEqual(Path("MASTER.SCP").read_bytes(), b"previous SCP data")
                self.assertEqual(
                    [path.name for path in Path(directory).iterdir()], ["MASTER.SCP"]
                )
            finally:
                os.chdir(original_cwd)

        self.assertIn("Error while saving SuperCheckPartial file", logs.output[0])
        self.assertTrue(RandomCallGenerator.scp_fail)

    def test_load_scp_reads_and_filters_local_file(self):
        file_mock = mock_open(read_data="# comment\n! ignored\nK1ABC\n W1AW \n")

        with (
            patch("qso.Path.is_file", return_value=True),
            patch("qso.Path.stat", return_value=Mock(st_size=24)),
            patch("qso.Path.open", file_mock),
        ):
            self.assertTrue(RandomCallGenerator.load_scp())

        self.assertEqual(RandomCallGenerator.scp_calls, ["K1ABC", "W1AW"])
        self.assertFalse(RandomCallGenerator.scp_fail)

    def test_parse_scp_filters_comments_blank_and_invalid_callsigns(self):
        lines = [
            "!!Order,1,1\n",
            "# comment\n",
            "! ignored\n",
            "\n",
            "   \n",
            "K1ABC\n",
            " W1AW \n",
            "EA/AA1\n",
            "bad-call\n",
            "AB\n",
            "k1abc\n",
        ]

        self.assertEqual(
            RandomCallGenerator._parse_scp(lines),
            ["K1ABC", "W1AW", "EA/AA1"],
        )

    def test_load_scp_uses_cached_calls_without_checking_file(self):
        RandomCallGenerator.scp_calls = ["K1ABC"]

        with (
            patch("qso.Path.is_file") as is_file,
            patch.object(RandomCallGenerator, "download_scp") as download,
        ):
            self.assertTrue(RandomCallGenerator.load_scp())

        is_file.assert_not_called()
        download.assert_not_called()

    def test_load_scp_downloads_missing_file(self):
        file_mock = mock_open(read_data="K1ABC\nW1AW\n")

        with (
            patch("qso.Path.is_file", side_effect=[False, True]),
            patch.object(
                RandomCallGenerator, "download_scp", return_value=True
            ) as download,
            patch("qso.Path.stat", return_value=Mock(st_size=24)),
            patch("qso.Path.open", file_mock),
        ):
            self.assertTrue(RandomCallGenerator.load_scp())

        download.assert_called_once_with()
        self.assertEqual(RandomCallGenerator.scp_calls, ["K1ABC", "W1AW"])

    def test_load_scp_empty_file_fails(self):
        with (
            patch("qso.Path.is_file", return_value=True),
            patch("qso.Path.open", mock_open(read_data="")),
        ):
            self.assertFalse(RandomCallGenerator.load_scp())

        self.assertTrue(RandomCallGenerator.scp_fail)

    def test_load_scp_fails_when_file_has_no_valid_callsigns(self):
        with (
            patch("qso.Path.is_file", return_value=True),
            patch("qso.Path.stat", return_value=Mock(st_size=29)),
            patch(
                "qso.Path.open",
                mock_open(read_data="# comment\nbad-call\nAB\nk1abc\n"),
            ),
            patch.object(RandomCallGenerator, "download_scp") as download,
        ):
            self.assertFalse(RandomCallGenerator.load_scp())

        download.assert_not_called()
        self.assertEqual(RandomCallGenerator.scp_calls, [])
        self.assertTrue(RandomCallGenerator.scp_fail)

    def test_load_scp_does_not_retry_after_failure(self):
        RandomCallGenerator.scp_fail = True

        with patch.object(RandomCallGenerator, "download_scp") as download:
            self.assertFalse(RandomCallGenerator.load_scp())

        download.assert_not_called()


if __name__ == "__main__":
    unittest.main()
