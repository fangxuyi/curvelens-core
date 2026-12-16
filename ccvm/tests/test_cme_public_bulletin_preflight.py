from datetime import date, datetime
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "agent"))
from cme_public_bulletin_preflight import check_window, identify_header, trade_date_guard, pdf_header


HEADER = ("2026 DAILY INFORMATION BULLETIN\n"
          "PG56 BULLETIN # 225@    CORN, OAT AND ROUGH RICE OPTIONS    Fri, Nov 20, 2026 PG56\n")


class BulletinPreflightTests(unittest.TestCase):
    def test_new_window(self):
        for at, result in (
            ("2027-01-04T04:58:00-05:00", "WAIT_FOR_PUBLICATION"),
            ("2027-01-04T08:14:59-05:00", "WAIT_FOR_PUBLICATION"),
            ("2027-01-04T08:15:00-05:00", None),
        ):
            with self.subTest(at=at):
                out = check_window(date(2026, 12, 31), date(2027, 1, 4), datetime.fromisoformat(at))
                self.assertEqual(out and out["result"], result)

    def test_holiday_is_not_stale(self):
        out = check_window(date(2027, 1, 1), date(2027, 1, 4),
                           datetime.fromisoformat("2027-01-04T09:00:00-05:00"))
        self.assertEqual(out["result"], "NO_SETTLEMENT")

    def test_legacy_window_uses_legacy_timing(self):
        self.assertIsNone(check_window(date(2026, 11, 20), date(2026, 11, 23),
                                       datetime.fromisoformat("2026-11-23T05:00:00-05:00")))

    def test_refuses_holiday_publication_slot(self):
        with self.assertRaises(ValueError):
            check_window(date(2026, 12, 31), date(2027, 1, 1),
                         datetime.fromisoformat("2027-01-01T09:00:00-05:00"))

    def test_header_and_exact_date(self):
        actual = identify_header(HEADER, "56").isoformat()
        self.assertEqual(actual, "2026-11-20")
        self.assertIsNone(trade_date_guard(actual, "2026-11-20"))
        self.assertEqual(trade_date_guard(actual, "2026-11-23")["result"], "AWAITING_TRADE_DATE")
        self.assertEqual(trade_date_guard(actual, "2026-11-19")["result"], "UNEXPECTED_TRADE_DATE")

    def test_wrong_or_unclear_identity_is_blocked(self):
        for header, section in (
            (HEADER, "04"),
            (HEADER.replace("Fri, Nov 20, 2026", "Fri, Nov 20, 2026 Thu, Nov 19, 2026"), "56"),
            (HEADER.replace("DAILY INFORMATION BULLETIN", "web error"), "56"),
            (HEADER.replace("Fri, Nov 20, 2026", ""), "56"),
        ):
            with self.subTest(section=section, header=header), self.assertRaises(ValueError):
                identify_header(header, section)

    def test_html_disguised_as_pdf_is_blocked(self):
        with TemporaryDirectory() as folder:
            file = Path(folder) / "input.pdf"
            file.write_text("<html>Service unavailable</html>", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "not a PDF"):
                pdf_header(file)


if __name__ == "__main__":
    unittest.main()
