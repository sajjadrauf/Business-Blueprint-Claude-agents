import copy
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_drawio as bd  # noqa: E402

SAMPLE = json.loads((ROOT / "examples/pi-practice/journey.json").read_text(encoding="utf-8"))


class BuildDrawioTest(unittest.TestCase):
    def setUp(self):
        self.data = copy.deepcopy(SAMPLE)

    def test_sample_is_valid(self):
        self.assertEqual(bd.validate(self.data), [])

    def test_missing_trigger_is_reported(self):
        self.data["stages"][0]["triggers"] = []
        self.assertTrue(any("trigger" in e for e in bd.validate(self.data)))

    def test_unknown_agent_is_reported(self):
        self.data["stages"][1]["actions"][1]["agent"] = "ghost"
        self.assertTrue(any("ghost" in e for e in bd.validate(self.data)))

    def test_agent_without_a_repeating_task_is_rejected(self):
        for t in self.data["repeating_tasks"]:
            if t["agent"] == "aftercare":
                t["agent"] = "front-desk"
        self.assertTrue(any("not needed" in e for e in bd.validate(self.data)))

    def test_autopilot_page_counts_agents(self):
        text = str(bd.autopilot_page(self.data).boxes)
        self.assertIn("AI agents needed: 7", text)

    def test_blueprint_problems_are_reported(self):
        bp = self.data["blueprint"]
        bp["fixes"] = bp["fixes"][:2]
        bp["best_path"] = "Otherworx"
        bp["tools"][0]["monthly_cost"] = "about 100"
        self.assertEqual(len(bd.validate(self.data)), 3)

    def test_blueprint_can_be_added_later(self):
        del self.data["blueprint"]
        self.assertEqual(bd.validate(self.data), [])
        self.assertEqual(len(bd.pages(self.data)), 6)

    def test_marketing_plan_problems_are_reported(self):
        plan = self.data["marketing_plan"]
        plan["months"][0]["tasks"][0]["door"] = "Billboards"
        plan["sources"] = []
        errors = bd.validate(self.data)
        self.assertTrue(any("Billboards" in e for e in errors))
        self.assertTrue(any("[1]" in e for e in errors))

    def test_every_door_must_be_scheduled(self):
        for m in self.data["marketing_plan"]["months"]:
            m["tasks"] = [t for t in m["tasks"] if t["door"] != "Specialists"]
        self.assertTrue(any("Specialists" in e for e in bd.validate(self.data)))

    def test_malformed_items_do_not_crash(self):
        self.data["stages"] = ["not an object"]
        self.assertTrue(bd.validate(self.data))

    def test_unknown_time_is_never_guessed(self):
        self.assertIsNone(bd.hours_per_week({"times_per_week": 5, "minutes_each": None}))
        self.assertEqual(bd.hours_per_week({"times_per_week": 10, "minutes_each": 30}), 5)

    def test_diagram_has_seven_pages_and_every_arrow_connects(self):
        root = ET.fromstring(bd.to_drawio(bd.pages(self.data)))
        diagrams = root.findall("diagram")
        self.assertEqual(len(diagrams), 7)
        for d in diagrams:
            cells = d.findall(".//mxCell")
            ids = [c.get("id") for c in cells]
            self.assertEqual(len(ids), len(set(ids)))
            for c in cells:
                if c.get("edge"):
                    self.assertIn(c.get("source"), ids)
                    self.assertIn(c.get("target"), ids)

    def test_special_characters_survive(self):
        self.data["client"] = 'Smith & Sons <"HVAC">'
        ET.fromstring(bd.to_drawio(bd.pages(self.data)))
        ET.fromstring(bd.to_svg(bd.pages(self.data)))

    def test_command_writes_files_and_rejects_bad_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "journey.json"
            path.write_text(json.dumps(self.data), encoding="utf-8")
            self.assertEqual(bd.main([str(path)]), 0)
            self.assertTrue((Path(tmp) / "customer-journey.drawio").exists())
            path.write_text("{}", encoding="utf-8")
            self.assertEqual(bd.main([str(path)]), 1)


if __name__ == "__main__":
    unittest.main()
