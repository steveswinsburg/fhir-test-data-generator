import csv
import unittest
from types import SimpleNamespace

from lib.hc.builders.practitioner import HealthConnectPractitionerGenerator


class PractitionerCsvTests(unittest.TestCase):
    def setUp(self):
        args = SimpleNamespace(
            input_dir="input/hcpd-26.0.0", output_dir="output/hcpd-26.0.0/csv", seed=1
        )
        self.generator = HealthConnectPractitionerGenerator(args)
        with open("input/hcpd-26.0.0/Practitioner.data.csv", newline="") as source:
            self.row = next(csv.DictReader(source))

    def test_explicit_active_state_is_preserved(self):
        for value, expected in (("true", True), ("false", False)):
            with self.subTest(value=value):
                self.row["active"] = value
                result = self.generator.build_from_row(self.row)
                self.assertIs(result["active"], expected)

    def test_unspecified_active_state_remains_omitted(self):
        self.row.pop("active", None)
        self.assertNotIn("active", self.generator.build_from_row(self.row))
        self.row["active"] = ""
        self.assertNotIn("active", self.generator.build_from_row(self.row))

    def test_retired_or_deactivated_hpii_status_forces_inactive(self):
        for status_code in ("R", "D"):
            with self.subTest(status_code=status_code):
                self.row["identifier.hpii.status.code"] = status_code
                self.row.pop("active", None)
                self.assertIs(self.generator.build_from_row(self.row)["active"], False)

    def test_retired_or_deactivated_hpii_status_overrides_explicit_active_true(self):
        for status_code in ("R", "D"):
            with self.subTest(status_code=status_code):
                self.row["identifier.hpii.status.code"] = status_code
                self.row["active"] = "true"
                self.assertIs(self.generator.build_from_row(self.row)["active"], False)

    def test_bulk_retired_or_deactivated_status_forces_inactive(self):
        # Run enough iterations with a fixed seed to be confident both statuses are hit.
        for index in range(50):
            practitioner = self.generator.build_bulk(index)
            status_extension = next(
                ext
                for ext in practitioner["identifier"][0]["extension"]
                if ext["url"] == "http://digitalhealth.gov.au/fhir/hcpd/StructureDefinition/hi-services-identifier-status"
            )
            if status_extension["valueCoding"]["code"] in ("R", "D"):
                self.assertIs(practitioner["active"], False)


if __name__ == "__main__":
    unittest.main()
