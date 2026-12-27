"""Journal maintenance checks. Offline; never builds a browser session or publishes anything."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs/site/tools"))
import maintain  # noqa: E402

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
    def test_reads_the_real_page(self):
        f = maintain.page_facts(maintain.JS.read_text(encoding="utf-8"))
        self.assertIn("oracle-bones", f["fields"])
        self.assertIn("ice", f["short"])
        self.assertIn("trialID", f["ids"])
        self.assertTrue(f["schematic"])

    def test_webp_size(self):
        self.assertEqual(maintain.webp_size(maintain.PHOTO / "ice.webp"), (1200, 800))
        self.assertIsNone(maintain.webp_size(maintain.JS))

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

    def test_unreadable_page(self):
        out = maintain.status(items=[], js="const x = 1;")
        self.assertEqual([x["kind"] for x in out], ["unreadable"])

    def test_topics_follow_the_page_rule(self):
        items = [rec("a", "a"), rec("b-1", "b"), rec("pool", "pool")]
        self.assertEqual(maintain.topics_of(items, {"a": "x", "gone": "y"}), ["a"])


if __name__ == "__main__":
    unittest.main()
