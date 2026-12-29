#!/usr/bin/env python3
"""Stage two offline placeholders for a *complete* flight-04 edition.

Run from anywhere with Python 3. Nothing under film/ is changed. All output,
including the repository-relative placeholder digest map, goes exclusively into
.git/transfer/preview04. This utility never publishes or restores a release.
"""
from pathlib import Path
from html import escape
from base64 import b64encode, b64decode
import csv
import hashlib
import json
import os
import re
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "film/delivery/04_远跃与太空"
OUT = ROOT / ".git/transfer/preview04"
HOME = "00_初次飞行_04.html"
NOTES = "04_全程轨迹复核.md"
FRAMES = "FirstFlight_04_Frames.csv"
TRACK = "FirstFlight_04_Trajectory.html"
NEXT = "../05_翻身掠地/00_初次飞行_05.html"
HANDS = "../06_手部重制/01_手部动作.html"
LAUNCHER = "../../../从GitHub恢复历史版.command"
RELEASE = "https://github.com/Air-Sage/FirstSky360/releases/tag/flight-04"
COMMAND = "python3 tools/releases.py restore flight-04"
FIGURES = [
    ("三跳同帧", "第三跳 · 03 和 04 同帧对比"),
    ("三跳测量范围", "三次起跳 · 画面测量范围"),
    ("穿山与滑停", "穿过冰峰与滑停"),
    ("撑地起身", "撑地起身"),
    ("蓄力与起飞", "蓄力与起飞"),
    ("穿云", "冲出云层"),
    ("穿过凝结环", "穿过凝结环"),
    ("贴水", "贴海加速"),
    ("峡谷", "沿峡谷转弯"),
    ("太空同帧", "地平线 · 03 和 04 同帧对比"),
    ("太空前进方向", "地球弧线与前进方向"),
]
IMAGE_MAP = {f"轨迹图/{name}.jpg": i for i, (name, _) in enumerate(FIGURES, 1)}
MD_LINK = re.compile(r"(!?)\[([^\]\n]+)\]\(([^)\n]+)\)")


def require(test, message):
    if not test:
        raise RuntimeError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prepared_source():
    require(not SOURCE.is_symlink() and SOURCE.resolve() == SOURCE, "Use the original 04 directory")
    files = [f for f in SOURCE.rglob("*") if f.is_file()]
    require(all(not f.is_symlink() and f.resolve() == f for f in files), "Unexpected symlink in 04")
    names = {f.relative_to(SOURCE).as_posix() for f in files}
    expected = {HOME, NOTES, TRACK, FRAMES} | set(IMAGE_MAP)
    require(expected <= names and len(files) == 29, "A complete 29-file 04 edition is required")
    # Check only the inputs used to make this page. The release tool verifies
    # the full media separately. It may still be indexing while we preview.
    catalog = ROOT / "archive/flight-04.json"
    if catalog.is_file():
        index = json.loads(catalog.read_text(encoding="utf-8"))
        require(index.get("release") == "flight-04", "Unexpected archive catalog")
        records = {entry["path"]: entry for entry in index["files"]}
        for name in expected - {TRACK}:
            f = SOURCE / name
            key = f.relative_to(ROOT).as_posix()
            if key in records:
                require(digest(f.read_bytes()) == records[key]["sha256"], "Changed input: " + name)
    player = (SOURCE / HOME).read_text(encoding="utf-8")
    poster = re.search(r'\bposter="(data:image/jpeg;base64,([A-Za-z0-9+/=]+))"', player)
    require(poster and b64decode(poster[2], validate=True).startswith(b"\xff\xd8"), "04 poster missing")
    with (SOURCE / FRAMES).open(encoding="utf-8-sig", newline="") as handle:
        rows = csv.reader(handle)
        next(rows)
        require([int(r[0]) for r in rows] == list(range(4881)), "Unexpected frame sequence")
    original = (SOURCE / NOTES).read_text(encoding="utf-8")
    require(not original.startswith("# 初次飞行 04 · 历史归档") and
            {s for s in IMAGE_MAP if s in original} == set(IMAGE_MAP), "Missing original notes")
    return names, poster[1], original


def remap(original, names):
    def replace(m):
        _, label, uri = m.groups()
        if uri.startswith("https://") or uri in {TRACK, FRAMES}:
            return m[0]
        require(uri in names, "Unknown link in the 04 notes: " + uri)
        target = ("image=" + str(IMAGE_MAP[uri])) if uri in IMAGE_MAP else "restore"
        return "[" + label + "](" + HOME + "#" + target + ")"
    body = MD_LINK.sub(replace, original)
    title, _, text = body.partition("\n")
    intro = (
        "> **04 版已归档。** [返回 04 首页](" + HOME + ")　[查看 11 张轨迹图](" + HOME +
        "#image=1)　[GitHub 私有归档](" + RELEASE + ")\n>\n"
        "> 白模轨迹台和逐帧表可直接打开。下文中的成片、观影页和复制工具链接指向"
        "[恢复说明](" + HOME + "#restore)。恢复原版后，即可按文中说明播放和操作。\n"
    )
    return title + "\n\n" + intro + text, text.strip()


def inline(raw):
    """Render the narrow Markdown subset used by the original production notes."""
    def bold(s):
        return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escape(s))
    result = []
    pos = 0
    for m in MD_LINK.finditer(raw):
        result.append(bold(raw[pos:m.start()]))
        _, title, url = m.groups()
        title = escape(title)
        if url.startswith(HOME + "#"):
            url = url[len(HOME):]
            if url == "#restore":
                # Playback help describes the restored player. Don't suggest
                # that archived media can be played from the offline page.
                result.append('<a href="#restore" title="恢复 04 原版">' + title + "</a>")
            else:
                result.append('<a href="' + escape(url) + '">' + title + "</a>")
        else:
            require(url.startswith("https://") or url in {TRACK, FRAMES}, "Unsafe notes link")
            result.append('<a target="_blank" rel="noopener noreferrer" href="' +
                          escape(url) + '">' + title + "</a>")
        pos = m.end()
    result.append(bold(raw[pos:]))
    return "".join(result)


def article(text):
    out = []
    table = False
    for line in text.splitlines() + [""]:
        line = line.strip()
        if not line.startswith("|") and table:
            table = False
            out.append("</tbody></table></div>")
        if not line:
            continue
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(re.fullmatch(r"[-: ]+", c) for c in cells):
                continue
            tag = "td" if table else "th"
            row = "".join(f"<{tag}>{inline(c)}</{tag}>" for c in cells)
            if not table:
                out.append('<div class="table"><table><thead><tr>' + row + "</tr></thead><tbody>")
                table = True
            else:
                out.append("<tr>" + row + "</tr>")
        elif line.startswith("### "):
            out.append("<h4>" + inline(line[4:]) + "</h4>")
        elif line.startswith("## "):
            out.append("<h3>" + inline(line[3:]) + "</h3>")
        elif line.startswith("- "):
            out.append('<p class="bullet">' + inline(line[2:]) + "</p>")
        elif line.startswith("[") and MD_LINK.fullmatch(line):
            out.append('<p class="figure-link">' + inline(line) + " ↗</p>")
        else:
            out.append("<p>" + inline(line) + "</p>")
    return "\n".join(out)


def thumbnails():
    for n, (filename, caption) in enumerate(FIGURES, 1):
        data = (SOURCE / "轨迹图" / (filename + ".jpg")).read_bytes()
        require(data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9"), "Bad JPEG: " + filename)
        uri = "data:image/jpeg;base64," + b64encode(data).decode("ascii")
        yield (f'<button data-num="{n}" title="{escape(caption)}" aria-label="第 {n} 张，{escape(caption)}">'
               f'<img alt="{escape(caption)}" src="{uri}" loading="lazy" decoding="async"></button>')


def write(name, data):
    path = OUT / name
    require(not path.is_symlink(), "Unexpected preview symlink")
    fd, temp = tempfile.mkstemp(dir=OUT)
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(data)
        os.chmod(temp, 0o644)
        os.replace(temp, path)
    finally:
        Path(temp).unlink(missing_ok=True)


def main():
    require((ROOT / ".git").is_dir() and OUT.resolve() == OUT, "Invalid preview location")
    names, poster, original = prepared_source()
    md, body = remap(original, names)
    values = dict(POSTER=poster, NOTES=NOTES, FRAMES=FRAMES, TRACK=TRACK, NEXT=NEXT,
                  HANDS=HANDS, LAUNCHER=LAUNCHER, RELEASE=RELEASE, COMMAND=COMMAND,
                  FIGURES="\n".join(thumbnails()), ARTICLE=article(body))
    page = re.sub(r"@@([A-Z]+)@@", lambda m: values[m[1]], TEMPLATE)
    require("@@" not in page, "Missing template value")
    OUT.mkdir(exist_ok=True, parents=True)
    hashes = {}
    for name, data in ((HOME, page), (NOTES, md)):
        blob = data.encode("utf-8")
        write(name, blob)
        hashes[(SOURCE / name).relative_to(ROOT).as_posix()] = digest(blob)
        print(name, len(blob), "bytes")
    write("placeholder-hashes.json", (json.dumps(hashes, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print("Staged in", OUT.relative_to(ROOT))


TEMPLATE = r'''<!doctype html>
<html lang="zh-Hans">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="color-scheme" content="dark">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>初次飞行 04 · 远跃与太空 · 历史归档</title>
<style>
:root{--ink:#edf5f8;--dim:#b0c1cc;--mute:#91a7b6;--edge:#293b46;--mint:#9cecdf;--type:ui-monospace,"SFMono-Regular",Menlo,monospace;
  color:var(--ink);background:#090f16;font-family:system-ui,-apple-system,"PingFang SC","Microsoft YaHei",sans-serif}
*{box-sizing:border-box}
body,h1,h2,h3,h4,p{margin:0}
body{min-height:100vh;background:radial-gradient(ellipse 75% 42% at 30% 0,#12222d99,transparent)}
body:has(dialog[open]){overflow:hidden}
a,button{color:inherit;text-decoration:none;font:inherit;cursor:pointer;-webkit-tap-highlight-color:transparent}
button{padding:0;background:none;border:none}
button:focus-visible,a:focus-visible{outline:2px solid #ffd58a;outline-offset:4px}
a,button{transition:background-color .14s,color .14s,border-color .14s}
svg{display:block;width:19px;height:19px;flex:none;stroke:currentColor;fill:none;stroke-width:1.72;stroke-linecap:round;stroke-linejoin:round}
.symbols{position:absolute;width:0;height:0}
.page{max-width:1640px;margin:auto;padding:0 clamp(16px,4.5vw,80px) 40px}
header,.brand,nav,nav a,.status,.facts,.actions,.actions a,.row,.line,.line a,.inbox,.inbox button,.top,.top a,.viewInfo,.viewer-nav,.thumbs{display:flex;align-items:center}
header{justify-content:space-between;padding:clamp(18px,2.8vh,31px) 0;gap:18px}
.brand{gap:13px;font-size:clamp(21px,1.9vw,30px);font-weight:660;letter-spacing:.1em;white-space:nowrap}
.brand svg{fill:#ed5047;stroke:none;width:1.7em;height:1.49em}
.brand span{font:650 15px var(--type);letter-spacing:.05em;color:#88e6d6;background:#123235;border-radius:5px;padding:3px 8px}
nav{gap:clamp(19px,2.45vw,44px)}
nav a{font-size:15px;gap:7px;font-weight:520;color:#c1d1dc;white-space:nowrap}
nav a svg,.line a svg,.top a svg{height:16px;width:16px}
nav a b{font:550 14px var(--type);color:#91acad}
nav a:hover,nav a:hover b,.line a:hover,.top a:hover,.row:hover,.finder a:hover{color:var(--mint)}
.hero{position:relative;isolation:isolate;overflow:hidden;display:flex;align-items:flex-end;min-height:clamp(334px,min(37vw,52svh),590px);padding:clamp(34px,4.2vw,73px);background:#0d1b25;border-radius:16px}
.hero>img,.hero:before,.hero:after{position:absolute;inset:0}
.hero>img{left:auto;width:85%;height:100%;object-fit:cover;object-position:70% 58%;z-index:-3;mask-image:linear-gradient(90deg,transparent,#000 23%);-webkit-mask-image:linear-gradient(90deg,transparent,#000 23%)}
.hero:before,.hero:after{content:"";pointer-events:none}
.hero:before{background:linear-gradient(90deg,#0c1923 2%,#0b1823d9 23%,#0b18233b 54%,transparent 72%),linear-gradient(0deg,#05121c8a 0%,transparent 57%);z-index:-2}
.hero:after{border-radius:inherit;box-shadow:inset 0 0 0 1px #b9d8e022}
.status{gap:8px;letter-spacing:.12em;font-size:14px;font-weight:550;color:var(--mint)}
.status svg{width:18px;height:18px}
h1{font-size:clamp(44px,4.75vw,78px);font-weight:610;letter-spacing:.055em;line-height:1.28;margin:13px 0 16px}
.facts{gap:15px;font-size:15px;line-height:1.55;color:#d4e1e8;font-variant-numeric:tabular-nums}
.facts i{display:block;width:1px;height:14px;background:#d2e1f15c}
.actions{gap:14px;margin-top:clamp(25px,3.4vh,42px)}
.actions a{gap:10px;padding:0 20px;height:49px;border-radius:9px;font-size:15px;font-weight:575;white-space:nowrap}
.primary{background:#a4ecdf;color:#0b2628}
.primary:hover{background:#c0fff2}
.gallery{background:#09131db5;border:1px solid #9ab3c067;color:#e3edf3;backdrop-filter:blur(10px)}
.gallery small{color:#b0c3cb;font:500 13px var(--type)}
.gallery:hover{background:#213846;border-color:#829eac}
.lower{display:grid;grid-template-columns:minmax(295px,.75fr) minmax(435px,1.25fr);gap:clamp(30px,4vw,72px);margin-top:clamp(28px,4.5vh,49px)}
h2{font-size:clamp(19px,1.45vw,24px);font-weight:590;letter-spacing:.04em;line-height:1.5}
.resources h2{margin-bottom:9px}
.row{width:100%;min-height:74px;gap:14px;border-bottom:1px solid var(--edge);font-size:16px;font-weight:515;text-align:left}
.row:last-of-type{border:0}
.doc{width:39px;height:39px;border-radius:10px;background:#13252d;color:#96d2cc;display:grid;place-items:center}
.doc svg{height:21px;width:21px}
.row span.meta{color:var(--mute);font-size:13px;margin-left:auto;font-weight:430}
.row>svg{width:18px;height:18px;color:#aec4d1}
.row:hover>svg{color:inherit}
.restore{border-left:1px solid var(--edge);padding-left:clamp(30px,4vw,72px);scroll-margin-top:20px}
.restore:target h2{color:var(--mint)}
.line,.top{justify-content:space-between;gap:12px}
.line a,.top a{gap:6px;color:#bcd5de;font-size:14px;white-space:nowrap}
.restore>p{font-size:14px;color:var(--dim);line-height:1.75;margin-top:12px;text-wrap:balance}
.inbox{margin-top:14px;justify-content:space-between;gap:12px;border:1px solid #2c414e;background:#0f1c26;border-radius:9px;padding:6px 7px 6px 16px}
code{font:500 14px/1.6 var(--type);overflow-wrap:anywhere;color:#d7eee9;user-select:all}
.inbox button{gap:7px;padding:8px 12px;color:#a9e4da;border-radius:6px;white-space:nowrap;font-size:13px;flex:none}
.inbox button:hover{background:#1b353d}
.inbox button svg{width:16px;height:16px}
.finder a{display:inline-block;white-space:nowrap;color:#d7e7ee;text-decoration:underline;text-decoration-color:#4a6874;text-underline-offset:4px}
dialog{padding:0;border:1px solid #344754;background:#0c151e;color:var(--ink);border-radius:15px;max-height:93dvh;max-width:95vw;overflow:hidden;box-shadow:0 25px 100px #0008}
dialog::backdrop{background:#04090edb;backdrop-filter:blur(7px)}
.top{display:flex;align-items:center;padding:15px 22px;border-bottom:1px solid var(--edge)}
.top h2{font-size:18px;letter-spacing:.02em}
.top a{margin-left:auto}
.round{border:1px solid #3d515e;background:#101f2a;color:#d5e3e9;width:36px;height:36px;display:grid;place-items:center;border-radius:50%;flex:none}
.round:hover{border-color:#89c8c3;color:var(--mint)}
.viewer{width:min(1460px,95vw);height:min(95dvh,1030px)}
.viewer[open]{display:grid;grid-template-rows:auto minmax(0,1fr) auto}
.viewer .top{border:none}
.viewInfo{gap:15px;flex-wrap:wrap}
#counter{color:var(--mint);font:500 14px var(--type);white-space:nowrap}
.viewer-nav{gap:12px}
.photo{width:100%;height:100%;object-fit:contain;display:block;background:#050b10}
.thumbs{gap:9px;overflow-x:auto;justify-content:safe center;padding:15px 18px;overscroll-behavior-x:contain;scrollbar-width:thin;scrollbar-color:#42606b #0c151e}
.thumbs button{width:clamp(72px,7.4vw,106px);flex-shrink:0;aspect-ratio:16/9;border-radius:5px;overflow:hidden;opacity:.53;position:relative}
.thumbs button:hover,.thumbs button[aria-current=true]{opacity:1}
.thumbs button[aria-current=true]:after{content:"";position:absolute;inset:0;box-shadow:inset 0 0 0 2px var(--mint);border-radius:5px}
.thumbs img{width:100%;height:100%;object-fit:cover;display:block}
.reader{width:min(926px,95vw)}
.reader article{max-height:calc(90dvh - 80px);overflow:auto;overscroll-behavior:contain;padding:15px clamp(20px,3vw,42px) 30px;line-height:1.9;font-size:15px;color:#c9d9e4}
article h3,article h4{color:#f1f7fb;font-size:21px;margin:28px 0 8px}
article h4{font-size:17px}
article p{margin:14px 0}
article .hint{color:var(--dim);font-size:14px;border-left:2px solid #498c86;padding-left:14px}
article .bullet{padding-left:1.25em;position:relative}
article .bullet:before{position:absolute;content:'·';left:2px;color:var(--mint);font-weight:700}
article a{color:var(--mint);text-decoration:underline;text-underline-offset:4px;text-decoration-color:#448178}
article a:hover{color:#e0fffb}
.table{overflow-x:auto}
table{border-collapse:collapse;font-size:14px;line-height:1.6;width:100%;min-width:615px}
td,th{padding:10px 14px;text-align:left;border:1px solid #2a3b47}
th{background:#182833;color:#e0ebf5;font-weight:560}
td:first-child{white-space:nowrap}
@media(max-width:1000px){
  .lower{grid-template-columns:minmax(245px,.69fr) minmax(398px,1.31fr);gap:26px}
  .restore{padding-left:26px}
  .inbox{padding-left:12px;gap:4px}
  code{font-size:12px}
  .inbox button{padding:9px}
  .row{font-size:15px;gap:9px}
  .doc{width:33px;height:33px}
  .hero{padding:34px}
  .hero>img{width:100%;mask-image:none;-webkit-mask-image:none}
}
@media(max-width:800px){
  .page{padding-bottom:30px}
  .lower{display:flex;flex-direction:column;gap:22px}
  .restore{padding:21px 0 0;border-left:0;border-top:1px solid var(--edge)}
  .resources h2{margin:0}
  .row{min-height:60px}
  .brand{font-size:20px;gap:10px}
  .brand span{font-size:13px;padding:3px 6px}
  nav{gap:16px}
  nav a{font-size:13px;gap:4px}
  nav a b{font-size:12px}
  .facts{font-size:14px;gap:10px}
  .actions a{height:45px;padding:0 16px;font-size:14px}
}
@media(max-width:595px){
  .page{padding-inline:15px}
  header{gap:11px;flex-wrap:wrap;padding:16px 0}
  .brand{font-size:19px;gap:8px}
  nav{width:100%;justify-content:space-between}
  nav a{font-size:13px;gap:6px}
  nav a svg{height:13px;width:13px}
  .hero{min-height:clamp(348px,93vw,450px);padding:23px;border-radius:13px}
  .hero>img{height:71%;object-position:72% 55%}
  .hero:before{background:linear-gradient(0deg,#0b1823 0%,#0b1823f7 30%,#0b18238c 53%,transparent 78%)}
  h1{font-size:39px;margin:8px 0}
  .facts{font-size:12px;gap:8px}
  .status{font-size:12px;letter-spacing:.06em}
  .actions{gap:10px;margin-top:20px}
  .actions a{height:43px;padding:0 13px;gap:7px;font-size:13px}
  .actions a svg{width:17px;height:17px}
  .gallery small{font-size:11px}
  h2{font-size:18px}
  .line a,.top a{font-size:13px}
  .lower{margin-top:21px;gap:16px}
  .restore{padding-top:17px}
  .restore>p{font-size:13px;margin-top:10px;text-wrap:pretty}
  .inbox{align-items:center}
  .inbox button span{display:none}
  code{font-size:clamp(10.5px,2.8vw,12px)}
  dialog{border-radius:11px}
  .viewer{height:min(72dvh,109vw);min-height:min(304px,92dvh)}
  .top{padding:11px 12px;gap:7px}
  .top h2{font-size:15px}
  .viewInfo{gap:3px;flex-direction:column;align-items:flex-start}
  #counter{font-size:12px}
  .viewer-nav{gap:6px}
  .round{width:30px;height:30px}
  .thumbs{padding:11px 12px;gap:7px}
  .reader article{padding:10px 17px;font-size:14px}
  .reader .top a{font-size:12px;gap:3px}
}
@media(max-width:380px){
  .hero{padding:16px}
  code{font-size:12px}
  h1{font-size:34px}
  .actions{gap:8px}
  .actions a{padding:0 10px;gap:5px;font-size:12px}
  .facts{font-size:11px;gap:6px}
  .gallery small{display:none}
  .line a{font-size:12px;gap:3px}
  h2{font-size:17px}
  .top h2{font-size:13px}
}
@media(max-height:520px) and (orientation:landscape){.thumbs{display:none}.top{padding-block:7px}.viewer .top h2{font-size:15px}.round{width:30px;height:30px}}
@media(prefers-reduced-motion:reduce){a,button{transition:none}}
</style>
</head>
<body>
<svg class="symbols" aria-hidden="true">
 <defs>
  <symbol id="out" viewBox="0 0 24 24"><path d="M5 19 19 5M6.5 5H19v12.5"/></symbol>
  <symbol id="archive" viewBox="0 0 24 24"><path d="M3 4h18v4H3zM5 8v12h14V8m-9 4h4"/></symbol>
  <symbol id="cube" viewBox="0 0 24 24"><path d="m12 2 9 5v10l-9 5-9-5V7Zm0 10 9-5m-9 5L3 7m9 5v10"/></symbol>
  <symbol id="pictures" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m4 17 5.2-6 4.4 4.7 2.9-3 4 4"/><circle cx="15.9" cy="9.2" r="1.1"/></symbol>
  <symbol id="copyIcon" viewBox="0 0 24 24"><rect x="8" y="8" width="13" height="13" rx="2"/><path d="M5 16a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2"/></symbol>
  <symbol id="check" viewBox="0 0 24 24"><path d="m4 12 5 5L20 6"/></symbol>
  <symbol id="document" viewBox="0 0 24 24"><path d="M5 3h10l4 4v14H5zM9 9h3M9 13h6M9 17h4"/></symbol>
  <symbol id="grid" viewBox="0 0 24 24"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M3 14.5h18M10 9v11"/></symbol>
  <symbol id="down" viewBox="0 0 24 24"><path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/></symbol>
  <symbol id="next" viewBox="0 0 24 24"><path d="m9 5 7 7-7 7"/></symbol>
  <symbol id="prev" viewBox="0 0 24 24"><path d="m15 5-7 7 7 7"/></symbol>
  <symbol id="close" viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></symbol>
 </defs>
</svg>
<div class="page" id="archive04">
 <header>
  <div class="brand"><svg viewBox="0 0 48 42" aria-hidden="true"><path d="M0 40L25 6 48 0 29 28 17 33 34 12 9 36Z"/><path opacity=".58" d="M13 39L29 25 20 37Z"/></svg>初次飞行<span>04</span></div>
  <nav aria-label="其他版本">
   <a id="edition05" href="@@NEXT@@"><b>05</b> 翻身掠地<svg aria-hidden="true"><use href="#out"/></svg></a>
   <a id="edition06" href="@@HANDS@@"><b>06</b> 手部重制<svg aria-hidden="true"><use href="#out"/></svg></a>
  </nav>
 </header>
 <main>
  <section class="hero" aria-labelledby="title">
   <img src="@@POSTER@@" alt="04 版冰谷远跃的第一人称画面" width="1920" height="1080">
   <div>
    <div class="status"><svg aria-hidden="true"><use href="#archive"/></svg>历史归档</div>
    <h1 id="title">远跃与太空</h1>
    <div class="facts"><span>03:23.578</span><i></i><span>8K 360°</span><i></i><span>英语原声 · 中文字幕</span></div>
    <div class="actions">
     <a href="@@TRACK@@" class="primary" id="track"><svg aria-hidden="true"><use href="#cube"/></svg>打开白模轨迹台</a>
     <a href="#image=1" class="gallery" id="openGallery" aria-haspopup="dialog"><svg aria-hidden="true"><use href="#pictures"/></svg>轨迹图集<small>11</small></a>
    </div>
   </div>
  </section>
  <div class="lower">
   <section class="resources">
    <h2>本地资料</h2>
    <button id="openReport" class="row" aria-haspopup="dialog">
     <span class="doc"><svg aria-hidden="true"><use href="#document"/></svg></span>全程轨迹复核<span class="meta">图文记录</span><svg aria-hidden="true"><use href="#next"/></svg>
    </button>
    <a class="row" href="@@FRAMES@@" id="frames" download>
     <span class="doc"><svg aria-hidden="true"><use href="#grid"/></svg></span>逐帧轨迹表<span class="meta">4,881 帧 · CSV</span><svg aria-hidden="true"><use href="#down"/></svg>
    </a>
   </section>
   <section id="restore" class="restore">
    <div class="line">
     <h2>恢复 04 完整版</h2>
     <a href="@@RELEASE@@" id="release" rel="noopener noreferrer" target="_blank">GitHub 私有归档<svg aria-hidden="true"><use href="#out"/></svg></a>
    </div>
    <p>8K 成片、三屏联播和 PICO 复制工具已归档。用有权限的账号登录 GitHub CLI，在项目根目录运行此命令。</p>
    <div class="inbox">
     <code id="command">@@COMMAND@@</code>
     <button type="button" id="copy" aria-label="复制恢复命令" title="复制恢复命令"><svg aria-hidden="true"><use href="#copyIcon"/></svg><span aria-live="polite">复制</span></button>
    </div>
    <p class="finder">也可在项目根目录双击 <a id="launcher" href="@@LAUNCHER@@" rel="noopener" target="_blank">从GitHub恢复历史版.command</a>。</p>
   </section>
  </div>
 </main>
</div>
<dialog class="reader" id="report" aria-labelledby="reportTitle">
 <div class="top">
  <h2 id="reportTitle">04 · 全程轨迹复核</h2>
  <a href="@@NOTES@@" rel="noopener" target="_blank" id="markdown">Markdown<svg aria-hidden="true"><use href="#out"/></svg></a>
  <button class="round" id="closeReport" aria-label="关闭复核记录"><svg aria-hidden="true"><use href="#close"/></svg></button>
 </div>
 <article tabindex="0">
  <p class="hint">白模和轨迹图可离线查看。视频、观影页和复制工具的链接会带你前往<a href="#restore">恢复说明</a>。下文的播放操作适用于恢复后的 04 版。</p>
@@ARTICLE@@
 </article>
</dialog>
<dialog class="viewer" id="viewer" aria-labelledby="caption">
 <div class="top">
  <div class="viewInfo" aria-live="polite"><span id="counter"></span><h2 id="caption"></h2></div>
  <div class="viewer-nav">
   <button class="round" id="previous" title="上一张（←）" aria-label="上一张"><svg aria-hidden="true"><use href="#prev"/></svg></button>
   <button class="round" id="forward" title="下一张（→）" aria-label="下一张"><svg aria-hidden="true"><use href="#next"/></svg></button>
   <button class="round" id="exit" title="关闭（Esc）" aria-label="关闭图集"><svg aria-hidden="true"><use href="#close"/></svg></button>
  </div>
 </div>
 <img class="photo" id="photo" alt="">
 <div class="thumbs" role="group" aria-label="选择轨迹图">
@@FIGURES@@
 </div>
</dialog>
<script>
(() => {
'use strict';
const $=id=>document.getElementById(id);
const viewer=$('viewer'),report=$('report'),buttons=Array.from(document.querySelectorAll('.thumbs button'));
let current=1,previousHash='',restoreFocus=null;
const number=n=>String(n).padStart(2,'0');
function setHash(hash){
  const url=location.href.split('#')[0]+hash;
  try{history.replaceState(null,'',url)}catch{location.replace(hash||'#archive04')}
}
function display(n){
  if(n<1||n>buttons.length)return;
  current=n;
  const b=buttons[n-1],img=b.querySelector('img');
  $('photo').alt=img.alt;$('photo').src=img.src;
  $('caption').textContent=img.alt;
  $('counter').textContent=number(n)+' / '+number(buttons.length);
  buttons.forEach(item=>item.setAttribute('aria-current',String(item===b)));
  if(!viewer.open){restoreFocus=document.activeElement;viewer.showModal();$('exit').focus({preventScroll:true})}
  const strip=b.parentNode;
  strip.scrollLeft+=b.getBoundingClientRect().left-strip.getBoundingClientRect().left+(b.offsetWidth-strip.clientWidth)/2;
}
function turn(n){
  const index=((n-1+buttons.length)%buttons.length)+1;
  setHash('#image='+index);display(index);
}
function closeGallery(update=true){
  if(viewer.open)viewer.close();
  if(update)setHash(previousHash);
  if(restoreFocus && restoreFocus.isConnected)restoreFocus.focus({preventScroll:true});
  restoreFocus=null;
}
function route(){
  const q=new URLSearchParams(location.hash.slice(1)),f=q.get('frame');
  if(f!==null && /^\d{1,4}$/.test(f) && Number(f)<=4880){
    const target=new URL($('edition05').href);
    const pass=new URLSearchParams({frame:String(Number(f))}),view=q.get('view');
    if(['smooth','pov','quad'].includes(view))pass.set('view',view);
    target.hash=pass.toString();
    location.replace(target.href);return;
  }
  const image=q.get('image');
  if(image!==null && /^\d{1,2}$/.test(image) && +image>=1 && +image<=buttons.length){
    display(Number(image));return;
  }
  if(viewer.open)closeGallery(false);
  if(location.hash==='#restore'){
    if(report.open)report.close();
    $('restore').scrollIntoView({block:'nearest'});
  }
  previousHash=location.hash;
}
$('previous').onclick=()=>turn(current-1);
$('forward').onclick=()=>turn(current+1);
$('exit').onclick=()=>closeGallery();
viewer.addEventListener('cancel',e=>{e.preventDefault();closeGallery()});
buttons.forEach(b=>b.onclick=()=>turn(Number(b.dataset.num)));
$('openReport').onclick=()=>{report.showModal();report.querySelector('article').focus({preventScroll:true})};
$('closeReport').onclick=()=>report.close();
document.querySelectorAll('#report a[href="#restore"]').forEach(a=>a.onclick=()=>{
  if(report.open)report.close();
  if(location.hash==='#restore')$('restore').scrollIntoView({block:'nearest'});
});
for(const panel of [report,viewer])panel.addEventListener('click',e=>{
  if(e.target!==panel)return;
  const r=panel.getBoundingClientRect();
  if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom){
    if(panel===viewer)closeGallery();else report.close();
  }
});
window.addEventListener('keydown',e=>{
  if(!viewer.open||e.ctrlKey||e.altKey||e.metaKey)return;
  if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();turn(current+(e.key==='ArrowLeft'?-1:1))}
});
let touch=null;
$('photo').addEventListener('touchstart',e=>{
  touch=e.touches.length===1?[e.touches[0].clientX,e.touches[0].clientY]:null;
},{passive:true});
$('photo').addEventListener('touchend',e=>{
  if(!touch||e.changedTouches.length!==1)return;
  const dx=e.changedTouches[0].clientX-touch[0],dy=e.changedTouches[0].clientY-touch[1];
  if(Math.abs(dx)>55 && Math.abs(dx)>Math.abs(dy)*1.85)turn(current-(dx>0?1:-1));
  touch=null;
},{passive:true});
const copy=$('copy'),cmd=$('command');
let timer;
copy.onclick=async()=>{
  let done=false;
  try{await navigator.clipboard.writeText(cmd.textContent);done=true}
  catch{
    const range=document.createRange(),sel=window.getSelection();
    range.selectNodeContents(cmd);sel.removeAllRanges();sel.addRange(range);
    try{done=!!document.execCommand('copy')}catch{}
    if(done)sel.removeAllRanges();
  }
  const status=done?'已复制':'请手动复制';
  copy.setAttribute('aria-label',status);copy.title=status;
  copy.querySelector('span').textContent=status;
  if(done)copy.querySelector('use').setAttribute('href','#check');
  clearTimeout(timer);
  timer=setTimeout(()=>{
    copy.title='复制恢复命令';copy.setAttribute('aria-label',copy.title);
    copy.querySelector('use').setAttribute('href','#copyIcon');copy.querySelector('span').textContent='复制';
  },2100);
};
window.addEventListener('hashchange',route);route();
})();
</script>
</body>
</html>
'''

if __name__ == "__main__":
    main()
