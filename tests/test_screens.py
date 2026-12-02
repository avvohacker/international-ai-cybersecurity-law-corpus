"""Tests for the machine-readable register of corpus screens."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import corpuslib  # noqa: E402


class ScreenRegisterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.register = json.loads(
            (ROOT / "catalog" / "screens.json").read_text(encoding="utf-8")
        )
        cls.schema = json.loads(
            (ROOT / "schema" / "screens.schema.json").read_text(encoding="utf-8")
        )
        cls.series = cls.register["series"]
        cls.targeted = cls.register["targeted_checks"]
        cls.instruments = {
            path.stem: json.loads(path.read_text(encoding="utf-8"))
            for path in (ROOT / "catalog" / "instruments").glob("*.json")
        }

    def test_register_matches_schema(self) -> None:
        validator = Draft202012Validator(self.schema, format_checker=FormatChecker())
        errors = sorted(
            validator.iter_errors(self.register),
            key=lambda err: list(err.absolute_path),
        )
        self.assertEqual(errors, [], [err.message for err in errors])

    def test_ids_unique_and_sorted(self) -> None:
        series_ids = [record["id"] for record in self.series]
        targeted_ids = [record["id"] for record in self.targeted]
        self.assertEqual(series_ids, sorted(series_ids))
        self.assertEqual(targeted_ids, sorted(targeted_ids))
        all_ids = series_ids + targeted_ids
        self.assertEqual(len(all_ids), len(set(all_ids)))

    def test_negative_and_positive_results_match_hits(self) -> None:
        for record in self.series:
            if record["result"] == "negative":
                self.assertEqual(record["hits"], [], record["id"])
            if record["result"] == "positive":
                self.assertTrue(
                    any(hit["outcome"] == "included" for hit in record["hits"]),
                    record["id"],
                )

    def test_incomplete_coverage_states_limits(self) -> None:
        for record in self.series + self.targeted:
            if record["coverage"] in {"partial", "title_only", "blocked"}:
                self.assertTrue(record["limitations"], record["id"])

    def test_blocked_screen_is_inconclusive(self) -> None:
        for record in self.series:
            if record["coverage"] == "blocked":
                self.assertEqual(record["result"], "inconclusive", record["id"])
                self.assertEqual(record["population"]["screened"], 0, record["id"])

    def test_population_screened_within_declared(self) -> None:
        for record in self.series + self.targeted:
            population = record["population"]
            if population["declared"] is not None:
                self.assertLessEqual(
                    population["screened"], population["declared"], record["id"]
                )

    def test_windows_are_ordered(self) -> None:
        for record in self.series:
            window = record.get("window")
            if window:
                self.assertLessEqual(window["from"], window["to"], record["id"])

    def test_sources_are_http(self) -> None:
        for record in self.series + self.targeted:
            for source in record["sources"]:
                self.assertTrue(
                    source["url"].startswith(("https://", "http://")),
                    f"{record['id']}: {source['url']}",
                )

    def test_all_documented_series_are_registered(self) -> None:
        self.assertEqual(
            {record["id"] for record in self.series},
            {
                "br-concordia-2026",
                "ca-treaty-series-2026",
                "cl-ley-chile-tratados-2026",
                "co-biblioteca-virtual-tratados-2026",
                "kr-treaty-database-2026",
                "mx-sre-treaty-registry-2026",
                "pe-archivo-nacional-tratados-2026",
                "sg-treaty-series-2026",
                "us-tias-2026",
                "us-treaties-in-force-2026",
                "uy-approval-laws-2024-2026",
                "uy-approval-laws-gap-2024",
                "uy-treaty-registry-2026-12-01",
            },
        )

    def test_positive_series_record_their_hits(self) -> None:
        for screen_id in ("br-concordia-2026", "kr-treaty-database-2026", "us-tias-2026"):
            record = next(item for item in self.series if item["id"] == screen_id)
            self.assertEqual(record["result"], "positive", screen_id)
            self.assertTrue(record["hits"], screen_id)
            self.assertTrue(
                any(hit["outcome"] == "included" for hit in record["hits"]),
                screen_id,
            )

    def test_brazil_records_waico_from_the_title_export(self) -> None:
        record = next(item for item in self.series if item["id"] == "br-concordia-2026")
        waico = [hit for hit in record["hits"] if hit["id"] == "13364"]
        self.assertEqual(len(waico), 1)
        self.assertIn("title export", waico[0]["note"])
        self.assertEqual(record["population"]["declared"], 12612)

    def test_singapore_blocked_series_keeps_alternative_hits(self) -> None:
        record = next(item for item in self.series if item["id"] == "sg-treaty-series-2026")
        self.assertEqual(record["coverage"], "blocked")
        self.assertEqual(record["result"], "inconclusive")
        self.assertEqual(record["population"]["screened"], 0)
        self.assertEqual({hit["id"] for hit in record["hits"]}, {"EUSDTA", "ESDEA"})

    def test_us_treaties_in_force_is_title_level_negative(self) -> None:
        record = next(
            item for item in self.series if item["id"] == "us-treaties-in-force-2026"
        )
        self.assertEqual(record["result"], "negative")
        self.assertEqual(record["coverage"], "title_only")
        self.assertEqual(record["population"]["screened"], 551)
        self.assertEqual(record["population"]["unit"], "pages")

    def test_uruguay_gap_record_is_complete_negative(self) -> None:
        record = next(
            item for item in self.series if item["id"] == "uy-approval-laws-gap-2024"
        )
        self.assertEqual(record["result"], "negative")
        self.assertEqual(record["coverage"], "complete")
        self.assertEqual(record["window"], {"from": "2024-01-01", "to": "2024-03-11"})
        self.assertEqual(record["population"]["screened"], 0)
        self.assertIn("20.247", record["notes"])

    def test_uruguay_approval_record_covers_the_omitted_laws(self) -> None:
        record = next(
            item for item in self.series if item["id"] == "uy-approval-laws-2024-2026"
        )
        self.assertEqual(record["population"]["screened"], 302)
        self.assertEqual(
            {item["id"] for item in record["missing"]}, {"20.447", "20.458"}
        )
        self.assertEqual(record["window"], {"from": "2024-01-01", "to": "2026-11-18"})

    def test_targeted_checks_are_registered(self) -> None:
        self.assertEqual(
            {record["id"] for record in self.targeted},
            {
                "check-aukfta-2023",
                "check-canada-uk-tca-2021",
                "check-gb-jp-cepa-2021",
                "check-georgia-uzbekistan-ict-2026",
            },
        )
        outcomes = {record["id"]: record["outcome"] for record in self.targeted}
        self.assertEqual(outcomes["check-canada-uk-tca-2021"], "excluded")
        self.assertEqual(sum(1 for value in outcomes.values() if value == "included"), 3)

    def test_targeted_included_checks_resolve_to_catalogued_instruments(self) -> None:
        for check in self.targeted:
            if check["outcome"] != "included":
                continue
            instrument_id = check["instrument"]["id"]
            self.assertIn(instrument_id, self.instruments, check["id"])
            self.assertIn("ai", self.instruments[instrument_id]["domains"], check["id"])
            self.assertTrue(check["limitations"], check["id"])

    def test_targeted_excluded_check_has_no_instrument(self) -> None:
        record = next(
            item for item in self.targeted if item["id"] == "check-canada-uk-tca-2021"
        )
        self.assertEqual(record["outcome"], "excluded")
        self.assertIsNone(record["instrument"]["id"])
        self.assertEqual(record["instrument"]["candidate_id"], "canada-uk-tca-2021")
        self.assertEqual(record["coverage"], "partial")
        self.assertTrue(record["limitations"])

    def test_targeted_provisions_match_the_research_log(self) -> None:
        provisions = {
            record["id"]: record.get("provision") for record in self.targeted
        }
        self.assertEqual(provisions["check-aukfta-2023"], "Article 20.4")
        self.assertEqual(provisions["check-gb-jp-cepa-2021"], "Article 8.83(2)(i)")
        self.assertEqual(
            provisions["check-georgia-uzbekistan-ict-2026"],
            "Preamble and Article 2",
        )
        self.assertIsNone(provisions["check-canada-uk-tca-2021"])

    def test_repository_validation_has_no_screen_errors(self) -> None:
        report = corpuslib.validate()
        screen_errors = [
            issue.as_dict() for issue in report.errors if issue.code.startswith("screens_")
        ]
        self.assertEqual(screen_errors, [])


if __name__ == "__main__":
    unittest.main()
