import base64
import copy
import json
import re
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_drawio as bd  # noqa: E402
import build_pdf as pdf  # noqa: E402

SAMPLE = json.loads((ROOT / "examples/pi-practice/journey.json").read_text(encoding="utf-8"))


class BuildPdfTest(unittest.TestCase):
    def run_with(self, data, *extra):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "journey.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            code = pdf.main([str(path), *extra])
            made = Path(tmp) / "blueprint.pdf"
            return code, made.read_bytes() if made.exists() else b""

    def test_link_holds_the_whole_diagram(self):
        xml = bd.to_drawio(bd.pages(SAMPLE))
        packed = base64.b64decode(unquote(pdf.diagram_link(xml, "x").split("#R")[1]))
        self.assertEqual(unquote(zlib.decompress(packed, -15).decode()), xml)

    def test_pdf_is_made(self):
        code, made = self.run_with(SAMPLE)
        self.assertEqual(code, 0)
        self.assertTrue(made.startswith(b"%PDF"))
        self.assertIn(b"viewer.diagrams.net", made)

    def test_every_example_builds_and_stays_separate(self):
        examples = sorted((ROOT / "examples").glob("*/journey.json"))
        self.assertGreaterEqual(len(examples), 3)
        doors = []
        for path in examples:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(bd.validate(data), [], path)
            self.assertEqual(self.run_with(data)[0], 0, path)
            doors.append(tuple(d["name"] for d in data["marketing_plan"]["doors"]))
        self.assertEqual(len(doors), len(set(doors)))

    def test_files_named_in_the_instructions_exist(self):
        found = 0
        for path in [ROOT / "CLAUDE.md", *(ROOT / ".claude").rglob("*.md"), *(ROOT / "templates").glob("*.md")]:
            for name in re.findall(r"`((?:templates|examples|scripts)/[\w./-]+)`", path.read_text(encoding="utf-8")):
                self.assertTrue((ROOT / name).exists(), f"{path.name} names {name}")
                found += 1
        self.assertGreater(found, 10)

    def test_brand_and_community_link(self):
        made = self.run_with(SAMPLE)[1]
        self.assertIn(b"member.highlevelworx.com", made)
        xml = bd.to_drawio(bd.pages(SAMPLE))
        self.assertIn('link="https://member.highlevelworx.com/"', xml)
        self.assertEqual(xml.count('id="logo"'), 2)

    def test_own_link_is_used_and_must_be_https(self):
        self.assertIn(b"example.com/map", self.run_with(SAMPLE, "--diagram-link", "https://example.com/map")[1])
        self.assertEqual(self.run_with(SAMPLE, "--diagram-link", "javascript:x")[0], 1)

    def test_no_pdf_without_a_blueprint_or_marketing_plan(self):
        for part in ("blueprint", "marketing_plan"):
            data = copy.deepcopy(SAMPLE)
            del data[part]
            self.assertEqual(self.run_with(data), (1, b""))

    def test_markup_and_no_agents(self):
        data = copy.deepcopy(SAMPLE)
        data["client"] = "Smith & Sons <HVAC> " + "Long Name " * 15
        data["ai_agents"], data["repeating_tasks"] = [], []
        data["blueprint"]["first_agent"] = None
        for s in data["stages"]:
            for a in s["actions"]:
                a["by"] = "human"
        self.assertEqual(self.run_with(data)[0], 0)


if __name__ == "__main__":
    unittest.main()
