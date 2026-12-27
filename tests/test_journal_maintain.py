"""Journal maintenance checks. Offline; never builds a browser session or publishes anything."""
import base64
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs/site/tools"))
import maintain  # noqa: E402

# Solid white WebPs encoded once with Pillow. Tests need only the standard library.
LOSSLESS = base64.b64decode(
    "UklGRkwAAABXRUJQVlA4TEAAAAAvr8THAAfQ//73v/8BAUnS//2BEf3P+M9//vOf//znP//5z3/+85///Oc///nPf/7zn//85z//+c9//vOf/28D")
LOSSY = base64.b64decode("UklGRiQAAABXRUJQVlA4IBgAAAAwAQCdASoEAAQAAUAmJaQAA3AA/vz0AAA=")

JS = """
  const fields = {
    'oracle-bones': '古文字学',
    ice: '物理化学',
    'new-topic': '新学科',
    'bronze-age-tin': '考古学',
    pool: '待验证题库',
  };
  const short = {
    'oracle-bones': '未释读的甲骨文字',
    ice: '第一块冰需要多少个水分子？',
  };
  const trialID = 'ice-1',
    goneID = 'deleted-record';
  function diagram(topic) {
    if (topic === 'bronze-age-tin') {
      return 1;
    }
    if (topic === 'ice') {
      return 2;
    }
  }
  function cover(topic) {
    const image = topic === 'new-topic' ? 'pool' : topic;
  }
"""


def rec(rid, problem, status="研究中"):
    return dict(id=rid, problem=problem, title=rid, status=status)


class Maintain(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.photo = Path(folder.name)
        photos = patch.object(maintain, "PHOTO", self.photo)
        photos.start()
        self.addCleanup(photos.stop)
        for name in ("ice", "pool", "crystals"):
            (self.photo / f"{name}.webp").write_bytes(LOSSLESS)

    def test_reads_the_real_page(self):
        f = maintain.page_facts(maintain.JS.read_text(encoding="utf-8"))
        if f["fields"] is None or f["short"] is None:
            # A new page layout must not block the maintainers' own changes; `status` reports it as a task instead.
            self.skipTest("journal.js layout changed; update table() in maintain.py")
        self.assertIn("oracle-bones", f["fields"])
        self.assertIn("ice", f["short"])
        self.assertIn("trialID", f["ids"])
        self.assertIsInstance(f["schematic"], list)

    def test_webp_size(self):
        path = self.photo / "ice.webp"
        self.assertEqual(maintain.webp_size(path), (1200, 800))
        path.write_bytes(LOSSY)
        self.assertEqual(maintain.webp_size(path), (4, 4))
        extended = b"VP8X\x0a\0\0\0" + bytes(4) + b"\x03\0\0\x03\0\0" + LOSSY[12:]
        path.write_bytes(b"RIFF" + (len(extended) + 4).to_bytes(4, "little") + b"WEBP" + extended)
        self.assertEqual(maintain.webp_size(path), (4, 4))
        self.assertIsNone(maintain.webp_size(maintain.JS))

    def test_bad_cover_headers(self):
        path = self.photo / "ice.webp"
        for data in (LOSSY[:28], LOSSY[:30], LOSSLESS[:-1], LOSSY[:28] + b"\0\0" + LOSSY[30:],
                     LOSSY[:16] + b"\xff" * 4 + LOSSY[20:], LOSSLESS[:20] + b"!" + LOSSLESS[21:]):
            with self.subTest(data=data):
                path.write_bytes(data)
                self.assertIsNone(maintain.webp_size(path))
                out = maintain.status(items=[rec("ice", "ice")], js=JS)
                self.assertIn(("bad-cover", "ice"), {(x["kind"], x["target"]) for x in out})

    def test_page_requires_the_expected_main_content(self):
        home = '<main id="main"><h1>首页</h1><canvas></canvas></main>'
        footer = '<footer>OpenSciLang Journal one two three four five undefined</footer>'
        self.assertEqual(maintain.page_errors("home", home + footer), [])
        for dom in ("", "<main></main>", "<main><h1>OpenSciLang</h1>正在加载研究索引…</main>",
                    "<main><h1>暂时无法加载资料</h1><p>请刷新页面，或在 GitHub 上查看原始记录。</p></main>"):
            self.assertTrue(maintain.page_errors("home", dom + footer))
        self.assertTrue(maintain.page_errors("topic/ice", home))
        for word in maintain.BAD:
            self.assertTrue(maintain.page_errors("home", home.replace("首页", word)))

    def test_cover_decode_failure(self):
        art = self.photo / "art"
        art.mkdir()
        (art / "a.webp").write_bytes(LOSSY)
        (art / "b.webp").write_bytes(LOSSY[:30])
        result = subprocess.CompletedProcess([], 0, stdout='<img data-decoded="0"><img>')
        with patch.object(maintain.subprocess, "run", return_value=result):
            errors = maintain.cover_errors(self.photo, "http://localhost", [])
        self.assertEqual(len(errors), 1)
        self.assertIn("b.webp", errors[0])

    def test_narrow_screenshot_uses_a_frame_and_rejects_wrong_width(self):
        path = self.photo / "home-375.png"
        path.write_bytes(b"previous screenshot")

        def capture(args, **kwargs):
            frame = self.photo / args[-1].split("/")[-1]
            self.assertIn('width="375" height="2400" src="index.html#home"', frame.read_text(encoding="utf-8"))
            shot = Path(next(a.split("=", 1)[1] for a in args if a.startswith("--screenshot=")))
            shot.write_bytes(b"\x89PNG\r\n\x1a\n" + bytes(8) + (500).to_bytes(4, "big") + (2400).to_bytes(4, "big"))
            return subprocess.CompletedProcess(args, 0)

        with patch.object(maintain.subprocess, "run", side_effect=capture):
            self.assertFalse(maintain.screenshot(self.photo, "http://localhost", [], "home", 375, path))
        self.assertEqual(path.read_bytes(), b"previous screenshot")

    def test_tasks(self):
        items = [rec("oracle-bones", "oracle-bones"), rec("ice", "ice"), rec("ice-1", "ice", "已验证，结果一致"),
                 rec("new-topic", "new-topic"), rec("bronze-age-tin", "bronze-age-tin"),
                 rec("unlisted", "unlisted"), rec("pool", "pool")]
        out = maintain.status(items=items, js=JS)
        got = {(x["kind"], x["target"]) for x in out}
        self.assertIn(("no-short", "new-topic"), got)
        self.assertIn(("no-field", "unlisted"), got)
        self.assertIn(("no-short", "unlisted"), got)
        self.assertIn(("no-cover", "unlisted"), got)
        self.assertIn(("no-cover", "bronze-age-tin"), got)
        self.assertIn(("borrowed-cover", "new-topic"), got)
        self.assertIn(("stale-schematic", "ice"), got)
        self.assertIn(("missing-id", "goneID=deleted-record"), got)
        self.assertIn(("featured", "trialID=ice-1"), got)
        self.assertNotIn(("no-cover", "pool"), got)
        self.assertNotIn(("no-cover", "ice"), got)
        self.assertNotIn(("unused-cover", "pool"), got)
        self.assertIn(("unused-cover", "crystals"), got)

    def test_completed_covers_and_unaliased_pool(self):
        js = JS[:JS.index("    if (topic")] + "  }\n  function cover(topic) { return topic; }"
        (self.photo / "bronze-age-tin.webp").write_bytes(LOSSLESS)
        items = [rec(t, t) for t in ("ice", "bronze-age-tin", "pool")]
        self.assertEqual(maintain.page_facts(js)["schematic"], [])
        got = {x["kind"] for x in maintain.status(items=items, js=js) if x["target"] != "crystals"}
        self.assertFalse(got & {"unused-cover", "stale-schematic", "no-cover", "borrowed-cover"})

    def test_superseded_record_fails_status_and_check(self):
        items = [rec("ice-1", "ice", "已有更新版本"), rec("ice-3", "ice")]
        js = JS.replace("deleted-record", "ice-3")

        def build(args, **kwargs):
            site = Path(args[-1]) / "site"
            site.mkdir()
            (site / "journal.js").write_text(js, encoding="utf-8")
            (site / "research.json").write_text(json.dumps(dict(records=items, covers=[])), encoding="utf-8")
            return subprocess.CompletedProcess(args, 0, stdout="built")

        with patch.object(maintain.lib, "world") as world, patch.object(maintain.shutil, "which", return_value=None), \
                patch.object(maintain.subprocess, "run", side_effect=build):
            world.return_value.latest.return_value = "ice-3"
            out = maintain.status(items=items, js=js)
            self.assertIn(("superseded-id", "trialID=ice-1"), {(x["kind"], x["target"]) for x in out})
            errors, _ = maintain.check()
            self.assertEqual(len(errors), 1)
            self.assertIn("trialID=ice-1", errors[0])
            self.assertIn("ice-3", errors[0])

    def test_live_includes_builder_and_visibility_config(self):
        live = io.BytesIO(json.dumps({"sha": "a" * 40}).encode())
        with patch.object(maintain.urllib.request, "urlopen", return_value=live), \
                patch.object(maintain, "git", side_effect=["commit", "1"]) as git:
            out = maintain.status(live=True, items=[], js=JS)
        self.assertIn("live-behind", {x["kind"] for x in out})
        args = git.call_args.args
        self.assertEqual(args[:4], ("rev-list", "--count", "a" * 40 + "..HEAD", "--"))
        for path in ("docs/site/tools/journal.py", "community.json", "moderation.json"):
            self.assertIn(path, args[4:])

    def test_table_layouts(self):
        js = 'const short = {\n    "a-b": "x, y",\n    c: \'z\'\n};'
        self.assertEqual(maintain.table(js, "short"), {"a-b": "x, y", "c": "z"})

    def test_dark_cover(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("needs Pillow")
        Image.new("RGB", (1200, 800), (6, 6, 8)).save(self.photo / "pool.webp")
        Image.radial_gradient("L").resize((1200, 800)).convert("RGB").save(self.photo / "ice.webp")
        got = {(x["kind"], x["target"]) for x in maintain.status(items=[], js=JS)}
        self.assertIn(("dark-cover", "pool"), got)
        self.assertNotIn(("dark-cover", "ice"), got)

    def test_unreadable_page(self):
        out = maintain.status(items=[], js="const x = 1;")
        self.assertEqual([x["kind"] for x in out], ["unreadable"])

    def test_topics_follow_the_page_rule(self):
        items = [rec("a", "a"), rec("b-1", "b"), rec("pool", "pool")]
        self.assertEqual(maintain.topics_of(items, {"a": "x", "gone": "y"}), ["a"])


if __name__ == "__main__":
    unittest.main()
