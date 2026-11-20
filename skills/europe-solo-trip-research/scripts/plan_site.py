"""Turn the whole planning answer (markdown) into one web page, ready to publish as a private Artifact.

Usage:
    python plan_site.py plan.md places.json out.html [route_map.png]

- plan.md     the answer exactly as given in chat (the skill's template; only the markdown subset it uses:
              ## / ### headings, tables, - lists, > quotes, **bold**, [text](url), ![alt](img)).
- places.json same file as places_map.py / places_page.py; "name" becomes the page title, "subtitle" the line under it.
- The "## 📍 地點地圖" section is replaced by the interactive map (Natural Earth + OSM, see places_page.py).
- The route map PNG (the ![…](….png) in 結論) is embedded as a data: URI, so the page is a single file.
- Links that are not http(s) (local files) keep their text but lose the link.
"""
import base64, json, re, sys
# Windows consoles (cp950 etc.) cannot print every place name; never crash on a print
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(errors="backslashreplace")
    except Exception: pass
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from places_page import build_html  # noqa: E402

EMOJI = re.compile("^[\U0001F000-\U0001FAFF☀-➿⬀-⯿️‍\\s]+")
LIST = re.compile(r"^\s*([-*]|\d+\.)\s")


def inline(t, base):
    t = escape(t, quote=False)

    def img(m):
        src = m.group(2)
        if not src.startswith("http"):
            f = base / src
            if not f.exists():
                return ""
            src = "data:image/png;base64," + base64.b64encode(f.read_bytes()).decode()
        return f'<figure class="route"><img src="{src}" alt="{m.group(1)}"></figure>'

    t = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", img, t)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', t)
    t = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r"\1", t)  # local links -> plain text
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return t


def md_to_html(md, base):
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
            continue
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head = rows[0]
            body = [r for r in rows[1:] if not all(re.fullmatch(r":?-{2,}:?", c) for c in r)]
            out.append('<div class="tbl"><table><thead><tr>' + "".join(f"<th>{inline(c, base)}</th>" for c in head)
                       + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c, base)}</td>" for c in r) + "</tr>" for r in body)
                       + "</tbody></table></div>")
            continue
        m = re.match(r"^(#{2,4})\s+(.*)", ln)
        if m:
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{inline(EMOJI.sub('', m.group(2)).strip(), base)}</h{lvl}>")
            i += 1
            continue
        if LIST.match(ln):
            items = []
            while i < len(lines) and LIST.match(lines[i]):
                items.append(LIST.sub("", lines[i]).strip())
                i += 1
            out.append("<ul>" + "".join(f"<li>{inline(x, base)}</li>" for x in items) + "</ul>")
            continue
        if ln.startswith(">"):
            q = []
            while i < len(lines) and lines[i].startswith(">"):
                q.append(lines[i].lstrip("> ").rstrip())
                i += 1
            out.append("<blockquote>" + "<br>".join(inline(x, base) for x in q) + "</blockquote>")
            continue
        if re.fullmatch(r"\s*(-{3,}|\*{3,})\s*", ln):
            out.append("<hr>")
            i += 1
            continue
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(r"^(\||#{2,4}\s|>)", lines[i]) and not LIST.match(lines[i]):
            para.append(lines[i].strip())
            i += 1
        out.append("<p>" + "<br>".join(inline(x, base) for x in para) + "</p>")
    return "\n".join(out)


EXTRA_CSS = """
.doc { display: grid; gap: 18px; min-width: 0 }
nav.toc { position: sticky; top: env(safe-area-inset-top, 0px); z-index: 5; background: var(--bg); padding-block: 8px;
  display: flex; gap: 6px; overflow-x: auto; border-bottom: 1px solid var(--line) }
body::before { content: ""; position: fixed; inset: 0 0 auto; height: env(safe-area-inset-top, 0px); z-index: 10; background: var(--bg) }
nav.toc a { white-space: nowrap; text-decoration: none; font-size: .9rem; padding: 4px 12px; border: 1px solid var(--line);
  border-radius: 999px; color: var(--fg); background: var(--panel) }
nav.toc a:hover { border-color: var(--accent); color: var(--accent) }
section.s { display: grid; gap: 10px; scroll-margin-top: 64px; min-width: 0 }
section.s > h2 { font-family: var(--display); font-size: 1.35rem; margin: 18px 0 0; padding-bottom: 6px; border-bottom: 2px solid var(--fg) }
.doc h3 { font-size: 1.02rem; margin: 6px 0 0; color: var(--accent) }
.doc p, .doc li { max-width: 72ch; margin: 0 }
.doc ul { margin: 0; padding-left: 1.2em; display: grid; gap: 4px }
.tbl { overflow-x: auto; border: 1px solid var(--line); border-radius: 8px; background: var(--panel) }
.tbl table { border-collapse: collapse; width: 100%; font-size: .93rem; font-variant-numeric: tabular-nums }
.tbl th, .tbl td { text-align: left; padding: 8px 12px; border-bottom: 1px solid var(--line); vertical-align: top }
.tbl th { font-size: .8rem; letter-spacing: .06em; color: var(--muted); background: var(--accent-soft); white-space: nowrap }
.tbl tr:last-child td { border-bottom: 0 }
blockquote { margin: 0; padding: 10px 14px; border-left: 3px solid var(--accent); background: var(--accent-soft); border-radius: 0 8px 8px 0; font-size: .93rem }
figure.route { margin: 0 }
figure.route img { width: 100%; max-width: 920px; display: block; border-radius: 10px; border: 1px solid var(--line); background: #fff }
code { font-size: .88em; background: var(--accent-soft); padding: 1px 5px; border-radius: 4px }
.mapintro { color: var(--muted); margin: 0 }
"""


def main(md_path, places_path, out_path, route_png=None):
    md_path = Path(md_path)
    md = md_path.read_text(encoding="utf-8")
    tpl = build_html(json.load(open(places_path, encoding="utf-8")))
    head, rest = tpl.split("/*EXTRA_CSS*/", 1)
    tail_css, rest = rest.split("</style>", 1)
    header = rest.split("<!--HEADER-->", 1)[1].split("<!--/HEADER-->", 1)[0]
    map_block = rest.split("<!--MAP-->", 1)[1].split("<!--/MAP-->", 1)[0]
    script = rest[rest.index("<script>"):]

    base = Path(route_png).parent if route_png else md_path.parent
    if route_png:  # point the answer's route-map image at the given PNG
        md = re.sub(r"!\[([^\]]*)\]\([^)]*\.png\)", lambda m: f"![{m.group(1)}]({Path(route_png).name})", md)
    parts = re.split(r"(?m)^(?=## )", md)
    lead, secs = parts[0], parts[1:]
    nav, body = [], []
    for k, s in enumerate(secs, 1):
        title = EMOJI.sub("", s.splitlines()[0][3:]).strip()
        nav.append(f'<a href="#s{k}">{escape(re.sub(r"（.*?）", "", title).strip())}</a>')
        if "地點地圖" in title:
            inner = (f"<h2>{escape(title)}</h2><p class=\"mapintro\">點城市按鈕縮放；點地點看卡片，"
                     f"可開 Google 地圖或官網。</p>{map_block}")
        else:
            inner = md_to_html(s, base)
        body.append(f'<section class="s" id="s{k}">{inner}</section>')
    html = (head + EXTRA_CSS + tail_css + "</style>\n<div class=\"wrap\">" + header
            + (f'<div class="doc">{md_to_html(lead, base)}</div>' if lead.strip() else "")
            + f'<nav class="toc" aria-label="段落">{"".join(nav)}</nav>'
            + f'<div class="doc">{"".join(body)}</div></div>\n' + script)
    Path(out_path).write_text(html, encoding="utf-8")
    print(out_path, f"{len(html) // 1024} KB", len(secs), "sections")


if __name__ == "__main__":
    main(*sys.argv[1:])
