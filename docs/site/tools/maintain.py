"""Maintenance checks for the OpenSciLang Journal. Read only: it never edits, commits or publishes.

  maintain.py status [--live] [--json]   list maintenance tasks for the Journal
  maintain.py check [--browser] [--shots DIR]   build both editions and check them before review

See docs/site/MAINTAIN.md for the procedures that follow from each task.
"""

import argparse
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "docs/site"
JS = SITE / "journal/journal.js"
PHOTO = SITE / "art/photo"
LIVE = "https://ai-native-research.github.io/OpenSciLang/research.json"
MAX_KB = 300
MIN_WIDTH = 1200
# Paths read by journal.py. A change to any of them makes the published edition stale.
INPUTS = ["problems", "docs/site/journal", "docs/site/art/photo", "docs/start.zh.md", "tools/lib.py", "LICENSE", "NOTICE"]
WIDTHS = (375, 768, 1280)
BAD = ("undefined", "NaN", "[object Object]")

sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(SITE / "tools"))
import lib  # noqa: E402
from lib import tr  # noqa: E402


def table(js, name):
    """Read a flat object literal such as `const fields = {...};` from journal.js."""
    m = re.search(r"const %s = \{(.*?)\n  \};" % name, js, re.S)
    if not m:
        return None
    return dict(re.findall(r"^\s*'?([\w-]+)'?:\s*'([^']*)',?$", m[1], re.M))


def page_facts(js):
    """Everything in journal.js that a maintainer edits by hand."""
    diagram = js[js.find("function diagram"):js.find("function cover")]
    return dict(
        fields=table(js, "fields"),
        short=table(js, "short"),
        ids=dict(re.findall(r"\b(\w+ID) = '([^']+)'", js)),
        aliases=dict(re.findall(r"topic === '([\w-]+)' \? '([\w-]+)'", js)),
        schematic=re.findall(r"if \(topic === '([\w-]+)'\)", diagram),
    )


def webp_size(path):
    """Width and height of a WebP file, read from its header without Pillow."""
    b = path.read_bytes()[:30]
    if b[:4] != b"RIFF" or b[8:12] != b"WEBP":
        return None
    kind = b[12:16]
    if kind == b"VP8 ":
        return int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF
    if kind == b"VP8L":
        v = int.from_bytes(b[21:25], "little")
        return (v & 0x3FFF) + 1, ((v >> 14) & 0x3FFF) + 1
    if kind == b"VP8X":
        return int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1
    return None


def topics_of(items, fields):
    """Same rule as journal.js: listed or used topics whose root record is visible, except the pool."""
    ids = {r["id"] for r in items}
    seen = list(fields or {}) + [r["problem"] for r in items]
    return [t for t in dict.fromkeys(seen) if t in ids and t != "pool"]


def records(root):
    import journal  # noqa: E402  (imported late: it reads the repository on use, not on import)
    return list(journal.records(root))


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def task(out, group, kind, target, text, fix):
    out.append(dict(group=group, kind=kind, target=target, text=text, fix=fix))


def status(live=False, items=None, js=None):
    js = JS.read_text(encoding="utf-8") if js is None else js
    items = records(ROOT) if items is None else items
    f = page_facts(js)
    out = []
    if f["fields"] is None or f["short"] is None:
        task(out, "B", "unreadable", "journal.js", tr("读不出 fields 或 short 表", "Cannot read the fields or short table"),
             tr("journal.js 的结构变了，先更新 maintain.py 的 table()", "journal.js changed; update table() in maintain.py first"))
        return out
    by = {r["id"]: r for r in items}
    covers = {p.stem: p for p in PHOTO.glob("*.webp")}
    topics = topics_of(items, f["fields"])
    # B. Topics: labels, short questions and covers.
    for t in topics:
        if t not in f["fields"]:
            task(out, "B", "no-field", t, tr("缺学科标签", "No subject label"),
                 tr("在 journal.js 的 fields 里加一项", "Add an entry to fields in journal.js"))
        if t not in f["short"]:
            task(out, "B", "no-short", t, tr("缺短问题，卡片显示的是完整标题：", "No short question; the card shows the full title: ") + by[t]["title"],
                 tr("在 short 里加一句不超过 20 字的问题", "Add a question of up to 20 characters to short"))
        image = f["aliases"].get(t, t)
        if image not in covers:
            what = tr("示意图", "a schematic") if t in f["schematic"] else tr("通用示意图", "the generic schematic")
            task(out, "B", "no-cover", t, tr("没有封面，目前显示", "No cover; the page shows ") + what,
                 tr("按流程 B 出图，放到 art/photo/", "Make a cover with procedure B and add it to art/photo/") + f"{t}.webp")
        elif image != t:
            task(out, "B", "borrowed-cover", t, tr("借用了 ", "Borrows the cover of ") + image + tr(" 的封面", ""),
                 tr("出一张专属封面，再删掉 cover() 里的映射", "Make its own cover, then remove the mapping in cover()"))
    for t in f["schematic"]:
        if t in covers:
            task(out, "B", "stale-schematic", t, tr("已有封面，diagram() 里的示意图不会再显示", "Has a cover, so its schematic in diagram() is no longer shown"),
                 tr("删掉该分支，并更新关于页“…封面是示意图”的说明", "Remove the branch and update the about-page note on schematic covers"))
    used = set(topics) | set(f["aliases"].values())
    for name, path in sorted(covers.items()):
        if name not in used:
            task(out, "F", "unused-cover", name, tr("封面没有对应的课题", "Cover has no matching topic"),
                 tr("确认课题是否已归档，再决定删除", "Check whether the topic was archived before deleting"))
        size = webp_size(path)
        kb = path.stat().st_size / 1024
        if size is None:
            task(out, "B", "bad-cover", name, tr("不是有效的 WebP", "Not a valid WebP file"), tr("重新导出", "Export it again"))
        else:
            w, h = size
            if kb > MAX_KB or w < MIN_WIDTH or abs(w / h - 1.5) > 0.02:
                task(out, "B", "cover-spec", name, f"{w}×{h}, {kb:.0f} KB",
                     tr(f"导出为 1200×800、不超过 {MAX_KB} KB 的 WebP", f"Export as a 1200×800 WebP of at most {MAX_KB} KB"))
    # C. Records named in the page code.
    for key, rid in sorted(f["ids"].items()):
        if rid not in by:
            task(out, "C", "missing-id", f"{key}={rid}", tr("页面引用的记录已不存在或被隐藏", "A record named by the page is missing or hidden"),
                 tr("换成仍然公开的记录，并检查相关文案", "Point it to a visible record and check the related copy"))
        else:
            task(out, "C", "featured", f"{key}={rid}", by[rid]["status"], tr("状态变化时检查首页和实验页的文案", "Check the home and lab copy when the status changes"))
    # A. Published edition.
    if live:
        try:
            with urllib.request.urlopen(LIVE, timeout=20) as r:
                sha = json.load(r)["sha"]
        except Exception as e:  # noqa: BLE001  (report any network failure as a task)
            task(out, "A", "live-unknown", LIVE, tr("读取线上版本失败：", "Could not read the published edition: ") + str(e), "")
        else:
            behind = git("rev-list", "--count", f"{sha}..HEAD", "--", *INPUTS) if git("cat-file", "-t", sha) else ""
            if behind == "":
                task(out, "A", "live-unknown", sha[:10], tr("本地没有线上版本对应的提交，先 git fetch", "The published commit is not in this clone; run git fetch"), "")
            elif behind != "0":
                task(out, "A", "live-behind", sha[:10], tr(f"线上版本之后有 {behind} 个提交改了 Journal 的输入", f"{behind} commits since the published edition change its inputs"),
                     tr("请维护者运行 journal.yml 发布", "Ask a maintainer to run journal.yml"))
    return out


def print_status(out):
    if not out:
        print(tr("没有待办。", "Nothing to do."))
    for g in "ABCF":
        rows = [x for x in out if x["group"] == g]
        if rows:
            print(f"\n[{g}]")
        for x in rows:
            print(f"  {x['target']}: {x['text']}" + (f"\n      → {x['fix']}" if x["fix"] else ""))


def chrome():
    for name in ("chrome", "google-chrome", "chromium", "chromium-browser", "msedge"):
        if shutil.which(name):
            return shutil.which(name)
    for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        if os.path.exists(p):
            return p
    return None


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve(folder):
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), lambda *a: Quiet(*a, directory=str(folder)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def browser_check(site, topics, shots):
    exe = chrome()
    if not exe:
        return [tr("没有找到 Chrome 或 Edge，跳过浏览器检查", "Chrome or Edge not found; browser check skipped")], []
    httpd = serve(site)
    base = f"http://127.0.0.1:{httpd.server_address[1]}/index.html"
    errors, notes = [], []
    with tempfile.TemporaryDirectory() as profile:
        flags = [exe, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={profile}", "--virtual-time-budget=8000"]
        for route in ["home", "topics", "library", "lab", "about"] + [f"topic/{t}" for t in topics]:
            dom = subprocess.run(flags + ["--dump-dom", f"{base}#{route}"], capture_output=True, text=True, encoding="utf-8", timeout=90).stdout
            main = re.sub(r"<script.*?</script>|<[^>]+>", " ", dom.split("<main", 1)[-1], flags=re.S)
            if len(main.split()) < 5:
                errors.append(f"#{route}: " + tr("页面主体为空", "the main area is empty"))
            for word in BAD:
                if re.search(r"(?<![\w-])" + re.escape(word) + r"(?![\w-])", main):
                    errors.append(f"#{route}: " + tr("出现 ", "contains ") + word)
        if shots:
            shots.mkdir(parents=True, exist_ok=True)
            for w in WIDTHS:
                for route in ("home", "topics"):
                    path = (shots / f"{route}-{w}.png").resolve()
                    subprocess.run(flags + [f"--window-size={w},2400", f"--screenshot={path}", f"{base}#{route}"], capture_output=True, timeout=90)
                    notes.append(str(path))
    httpd.shutdown()
    return errors, notes


def check(browser=False, shots=None):
    errors, notes = [], []
    if shutil.which("node"):
        r = subprocess.run(["node", "--check", str(JS)], capture_output=True, text=True)
        if r.returncode:
            errors.append("journal.js: " + r.stderr.strip())
    with tempfile.TemporaryDirectory() as folder:
        r = subprocess.run([sys.executable, str(SITE / "tools/journal.py"), "--output", folder], cwd=ROOT,
                           capture_output=True, text=True, encoding="utf-8")
        if r.returncode:
            return [tr("构建失败：", "Build failed: ") + r.stderr.strip()[-2000:]], notes
        notes.append(r.stdout.strip())
        site = Path(folder) / "site"
        data = json.loads((site / "research.json").read_text(encoding="utf-8"))
        js = (site / "journal.js").read_text(encoding="utf-8")
        f = page_facts(js)
        topics = topics_of(data["records"], f["fields"])
        ids = {r["id"] for r in data["records"]}
        for key, rid in f["ids"].items():
            if rid not in ids:
                errors.append(f"{key}={rid}: " + tr("页面引用的记录不在构建结果里", "a record named by the page is not in the build"))
        for t in topics:
            if (f["aliases"].get(t, t) not in data["covers"]) and t not in f["schematic"]:
                notes.append(f"{t}: " + tr("没有封面，显示通用示意图", "no cover; the generic schematic is shown"))
        for name in data["covers"]:
            size = webp_size(site / "art" / f"{name}.webp")
            if size is None:
                errors.append(f"art/{name}.webp: " + tr("不是有效的 WebP", "not a valid WebP file"))
            elif (site / "art" / f"{name}.webp").stat().st_size > MAX_KB * 1024:
                errors.append(f"art/{name}.webp: " + tr(f"超过 {MAX_KB} KB", f"larger than {MAX_KB} KB"))
        notes.append(tr(f"首屏数据 research.json {len(json.dumps(data, ensure_ascii=False).encode()) // 1024} KB，",
                        f"research.json {len(json.dumps(data, ensure_ascii=False).encode()) // 1024} KB, ")
                     + tr(f"{len(topics)} 个课题，{len(data['covers'])} 张封面", f"{len(topics)} topics, {len(data['covers'])} covers"))
        if browser:
            e, n = browser_check(site, topics, shots)
            errors += e
            notes += n
    return errors, notes


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--lang", choices=["zh", "en"], default="zh")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("status")
    s.add_argument("--live", action="store_true", help="compare with the published edition (network)")
    s.add_argument("--json", action="store_true")
    c = sub.add_parser("check")
    c.add_argument("--browser", action="store_true", help="open the built pages in headless Chrome or Edge")
    c.add_argument("--shots", type=Path, help="save screenshots at 375, 768 and 1280 px here")
    a = p.parse_args()
    lib.use(a.lang)
    if a.cmd == "status":
        out = status(a.live)
        print(json.dumps(out, ensure_ascii=False, indent=1)) if a.json else print_status(out)
        return 0
    errors, notes = check(a.browser or bool(a.shots), a.shots)
    for n in notes:
        print(n)
    for e in errors:
        print("ERROR", e)
    print(tr(f"{len(errors)} 个错误", f"{len(errors)} errors"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
