"""Cross-check the cut, public metadata, offline viewer and reusable project starter."""

import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote
from xml.etree import ElementTree

from tools import build_showcase, project, shot_notes
from workflow import musein_budget

ROOT = project.ROOT


class CatalogTests(unittest.TestCase):
    def test_public_accounting(self):
        data = project.validate()
        self.assertEqual(
            [data[k] for k in ("shots", "frames", "takes", "used", "credits", "boards", "nodes")],
            [36, 576, 11, 10, 1528, 5, 53],
        )
        book = project.read("v2/镜头档案.json")
        self.assertEqual(sum(u["count"] for t in book["takes"].values() for u in t["used"]), 332)
        self.assertEqual(len(project.read("docs/media.json")), 235)
        self.assertEqual(project.get_shot(36)["seconds"][1], 24.0)

    def test_choices_have_cut_context(self):
        whale = project.get_shot(5, True)
        self.assertEqual(whale["view_url"], "https://odinzx.github.io/weizhou-island/#S05")
        self.assertEqual(whale["camera"]["frames"], list(range(19, 70, 2)))
        self.assertEqual([x["code"] for x in whale["candidates"]], ["W05A", "W05B"])
        self.assertEqual(whale["candidates"][1]["used"], [])
        steam = project.get_shot(15)
        self.assertEqual([x["shot"] for x in steam["candidates"][0]["used"]], [14, 15])
        self.assertEqual(steam["shot"]["method"], "视频蒸汽合成")

    def test_broken_cut_and_off_by_one_are_rejected(self):
        book = project.read("v2/镜头档案.json")
        edit = project.read("v2/edit.json")
        bad = copy.deepcopy(edit)
        bad[4]["start"] += 1
        with self.assertRaisesRegex(ValueError, "S05"):
            project.verify_shots(book, bad)
        bad = copy.deepcopy(edit)
        bad[4]["frames"][-1] += 1
        with self.assertRaisesRegex(ValueError, "S05"):
            project.verify_shots(book, bad)

    def test_generated_docs_match_source(self):
        self.assertEqual(
            (ROOT / "index.html").read_text(encoding="utf8"), build_showcase.compile_page()
        )
        self.assertEqual((ROOT / "docs/SHOTS.md").read_text(encoding="utf8"), shot_notes.render())

    def test_no_account_pages_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "public site"
            cmd = [sys.executable, str(ROOT / "tools/site.py"), str(out)]
            subprocess.run(cmd, capture_output=True, check=True, timeout=40)
            data = (out / "shots.js").read_text(encoding="utf8").strip()
            self.assertTrue(data.startswith("window.filmData="))
            book = json.loads(data.split("=", 1)[1].removesuffix(";"))
            self.assertEqual([len(book["shots"]), len(book["takes"])], [36, 11])
            self.assertFalse(book["master"])
            self.assertNotIn("task_id", data)
            self.assertNotIn("workspace/", data)
            self.assertNotIn("project", book)
            self.assertTrue((out / ".nojekyll").is_file())
            html = (out / "index.html").read_text(encoding="utf8")
            for asset in ("mark.svg", "touch-icon.png", "studio.svg", "studio-small.svg"):
                self.assertIn(asset, html)
                self.assertEqual(project.digest(out / asset), project.digest(ROOT / "site" / asset))
            self.assertIn('href="share.jpg"', html)
            self.assertEqual(
                project.digest(out / "share.jpg"), project.digest(ROOT / "showcase/share.jpg")
            )
            self.assertLess(
                (out / "thumbs.jpg").stat().st_size, (out / "shots.jpg").stat().st_size // 4
            )
            self.assertEqual(
                project.digest(out / "thumbs.jpg"), project.digest(ROOT / "site/thumbs.jpg")
            )
            self.assertEqual(
                project.digest(out / "film.mp4"), project.digest(ROOT / "showcase/film.mp4")
            )
            self.assertFalse((out / "film-1080.mp4").exists())
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)

    def test_studio_lockups(self):
        site = ROOT / "site"
        icon = ElementTree.parse(site / "mark.svg").getroot()
        seal = [ElementTree.tostring(el).strip() for el in list(icon)[1:]]
        for name in ("studio.svg", "studio-small.svg", "studio-ink.svg"):
            with self.subTest(name=name):
                logo = ElementTree.parse(site / name).getroot()
                self.assertEqual(logo.get("aria-label"), "KARMA AI STUDIO")
                self.assertEqual(
                    [ElementTree.tostring(el).strip() for el in logo.find("*[@id='seal']")], seal
                )
                self.assertEqual(len(logo.find("*[@id='wordmark']")), 2)
                self.assertIsNone(logo.find(".//{*}text"))
        self.assertIn('src="studio.svg"', (site / "share.html").read_text(encoding="utf8"))
        for doc in ("README.md", "README.en.md"):
            body = (ROOT / doc).read_text(encoding="utf8")
            self.assertIn('srcset="site/studio.svg"', body)
            self.assertIn('src="site/studio-ink.svg"', body)

    def test_public_records_only(self):
        receipt_files = sorted((ROOT / "v2/source").glob("*.receipt.json"))
        self.assertEqual(len(receipt_files), 11)
        for path in receipt_files:
            receipt = project.read(path)
            self.assertEqual(set(receipt), {"take", "status", "model_id", "usage", "sha256"})
            self.assertEqual(set(receipt["usage"]), {"points_consumed"})
        self.assertNotIn("project", project.read("v2/镜头档案.json"))

    def test_relative_document_links(self):
        for f in [
            *ROOT.glob("*.md"),
            *(
                ROOT / sub / fn
                for sub, fn in [
                    ("workflow", "README.md"),
                    ("workflow", "开片单.md"),
                    ("film", "README.md"),
                    ("v2", "README.md"),
                    ("v2", "制作复盘.md"),
                    ("site", "README.md"),
                    ("docs/boards", "README.md"),
                ]
            ),
            *(ROOT / "docs").glob("*.md"),
        ]:
            body = re.sub(r"```.*?```", "", f.read_text(encoding="utf8"), flags=re.S)
            for link in re.findall(r"\]\(([^)\s]+)\)", body):
                if link.startswith(("https://", "http://")):
                    continue
                target, _, anchor = unquote(link).partition("#")
                file = (f.parent / target).resolve() if target else f
                self.assertTrue(file.exists() and file.is_relative_to(ROOT), f"{f.name} -> {link}")
                if anchor and file.name == "SHOTS.md":
                    self.assertIn(f'id="{anchor}"', file.read_text(encoding="utf-8"))

    def test_init_uses_only_the_toolkit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "我的下一支片"
            project.init_project(path)
            self.assertTrue((path / "workflow/开片单.md").is_file())
            plan = json.loads((path / "plan.json").read_text(encoding="utf8"))
            self.assertEqual(len(plan["shots"]), 3)
            self.assertNotIn("guide", plan)
            self.assertEqual(list((path / "media").iterdir()), [])
            self.assertFalse(any(path.rglob("*.receipt.json")))
            with self.assertRaises(FileExistsError):
                project.init_project(path)

    def test_offline_budget(self):
        value, prices, counts, _, pending = musein_budget.ledger(
            ROOT / "v2/source", ROOT, allow_missing_inputs=True
        )
        self.assertEqual(pending, [])
        self.assertEqual(prices, {"kling-v4.5-preview": 952, "minimax-h3": 576})
        self.assertEqual(sum(counts.values()), 11)
        self.assertEqual(value, 1528)

    def test_budget_rejects_duplicates_and_invalid_totals(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            for name in ("one", "two"):
                shutil.copyfile(ROOT / "v2/source/W01A.receipt.json", p / (name + ".receipt.json"))
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                musein_budget.ledger(p, p)
        for bad in ("-1", "NaN", "Infinity"):
            with self.assertRaises(ValueError):
                musein_budget.credits(bad)

    @unittest.skipUnless(
        shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg and ffprobe"
    )
    def test_four_real_cuts_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("showcase/film.mp4", "examples/surf.wav", "examples/island.json"):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, root / name)
            cmd = [
                sys.executable,
                str(ROOT / "workflow/rough_cut.py"),
                "examples/island.json",
                "cut",
            ]

            def run():
                return subprocess.run(
                    cmd,
                    cwd=root,
                    capture_output=True,
                    text=True,
                    timeout=90,
                    env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
                )

            result = run()
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads((root / "cut/index.json").read_text(encoding="utf-8"))
            self.assertEqual([s["start"] for s in data["shots"]], [0, 20, 38, 56])
            self.assertEqual((data["frames"], data["fps"]), (72, 24))
            self.assertTrue((root / "cut/看片.html").is_file())
            before = project.digest(root / "cut/cut.mp4")
            self.assertNotEqual(run().returncode, 0)
            self.assertEqual(before, project.digest(root / "cut/cut.mp4"))


if __name__ == "__main__":
    unittest.main()
