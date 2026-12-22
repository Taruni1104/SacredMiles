import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "itinerary_helper",
    ROOT / "python" / "itinerary_helper.py",
)
helper = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(helper)


class ItineraryHelperTests(unittest.TestCase):
    def test_helper_reads_all_destination_catalogue_records(self):
        destinations = helper.load_destinations()
        self.assertEqual(len(destinations), 35)
        self.assertEqual(destinations[0]["id"], "kashi")

    def test_helper_filters_by_state(self):
        itinerary = helper.create_itinerary(48, "Uttar Pradesh")
        self.assertTrue(itinerary)
        destinations = helper.load_destinations()
        allowed_locations = {
            destination["name"]
            for destination in destinations
            if destination["state"] == "Uttar Pradesh"
        }
        self.assertTrue({item["location"] for item in itinerary}.issubset(allowed_locations))

    def test_helper_all_india_is_capped_by_requested_days(self):
        itinerary = helper.create_itinerary(3, "All India")
        self.assertEqual(len(itinerary), 3)
        self.assertEqual([item["day"] for item in itinerary], [1, 2, 3])


if __name__ == "__main__":
    unittest.main()
