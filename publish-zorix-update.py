#!/usr/bin/env python3
"""Publish Zorix updates to static HTML, JSON Feed, RSS and GitHub Pages."""
import html
import json
import re
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
SITE = "https://developer.zorix.it"
DATA = ROOT / "data" / "updates.json"
START = "<!-- ZORIX_UPDATES_START -->"
END = "<!-- ZORIX_UPDATES_END -->"


def safe(value):
    return html.escape(str(value), quote=True)


def run(*args):
    return subprocess.run(args, cwd=ROOT, check=True)


def write(name, text):
    path = ROOT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def date_of(item):
    return datetime.fromisoformat(item["publishedAt"])


def body_html(value):
    paragraphs = [chunk.strip() for chunk in re.split(r"\n\s*\n", value.strip()) if chunk.strip()]
    return "\n".join('<p class="body-paragraph">' + safe(chunk) + "</p>" for chunk in paragraphs)


def card(item):
    return (
        '<a class="update-card" href="' + safe(item["url"]) + '">'
        '<div class="meta"><time datetime="' + safe(item["publishedAt"]) + '">'
        + safe(date_of(item).strftime("%Y-%m-%d %H:%M")) + '</time><span>'
        + safe(item["category"]) + '</span></div><h2>' + safe(item["title"])
        + '</h2><p>' + safe(item["summary"]) + '</p><span class="read">Leggi l'aggiornamento ↗</span></a>'
    )


STYLE = """
:root{color-scheme:light;--text:#171717;--muted:#6d7280;--line:#e7e8eb;--surface:#f7f8fa}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;color:var(--text);background:#fff;font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}a:focus-visible{outline:2px solid #417bec;outline-offset:4px}
header{border-bottom:1px solid var(--line);background:#ffffffed}header .inside,main,footer .inside{max-width:1120px;padding-left:28px;padding-right:28px;margin:auto}
header .inside{min-height:74px;display:flex;align-items:center;justify-content:space-between;gap:24px}
.logo{display:flex;gap:9px;align-items:center;font-size:15px;font-weight:720;letter-spacing:-.03em}.logo img{width:26px;height:26px}
nav{display:flex;gap:22px;align-items:center;font-size:13px;color:#666}nav a:hover{color:#111}
main{padding-top:74px;padding-bottom:100px}.eyebrow{font-size:11px;letter-spacing:.15em;font-weight:750;color:#6b6b78;text-transform:uppercase}
h1{font-size:clamp(47px,7vw,87px);letter-spacing:-.075em;line-height:1.04;font-weight:560;margin:18px 0 23px}.lead{font-size:clamp(16px,2vw,20px);color:#626875;max-width:800px;line-height:1.7}
.links{display:flex;flex-wrap:wrap;gap:12px;margin:28px 0 52px}.links a{padding:9px 13px;border:1px solid var(--line);border-radius:8px;font-size:12px;font-weight:620}.links a:hover{border-color:#999}
.feed{border-top:1px solid var(--line)}.update-card{display:block;border-bottom:1px solid var(--line);padding:30px 8px;transition:background .15s}.update-card:hover{background:#f9fafb}
.meta{display:flex;flex-wrap:wrap;gap:14px;color:#717781;font-size:12px}.meta span{color:#255c9e;background:#f0f6ff;padding:3px 8px;border-radius:4px}
.update-card h2{font-size:clamp(23px,3vw,34px);line-height:1.22;letter-spacing:-.045em;font-weight:560;margin:14px 0 10px}.update-card p{color:#696e78;font-size:15px;line-height:1.7;margin:0 0 15px;max-width:850px;overflow-wrap:anywhere}.read{font-size:12px;font-weight:700}
.post{padding-top:58px}.back{font-size:13px;color:#666}.post .meta{margin-top:42px}.post h1{max-width:940px}.post-summary{font-size:20px;line-height:1.7;color:#565e69;max-width:850px}
.post-body{border-top:1px solid var(--line);margin-top:38px;padding-top:38px;max-width:850px}.body-paragraph{white-space:pre-line;overflow-wrap:anywhere;font-size:18px;line-height:1.95;margin:0 0 24px}.source{margin-top:38px;font-size:14px}.source a{color:#205eb1;text-decoration:underline;text-underline-offset:3px}
footer{border-top:1px solid var(--line);font-size:12px;color:#747984}footer .inside{padding-top:27px;padding-bottom:28px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:15px}
@media(max-width:600px){header .inside,main,footer .inside{padding-left:18px;padding-right:18px}header .inside{min-height:64px}nav{gap:12px;font-size:11px}nav a:first-child{display:none}main{padding-top:44px;padding-bottom:70px}.body-paragraph{font-size:16px}.post{padding-top:30px}}
"""


def document(title, description, canonical, body, extra_head=""):
    return (
        '<!doctype html>\n<html lang="it"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        '<meta name="theme-color" content="#ffffff"><title>' + safe(title)
        + '</title><meta name="description" content="' + safe(description) + '">'
        '<link rel="canonical" href="' + safe(canonical) + '">'
        '<link rel="alternate" type="application/feed+json" title="Zorix JSON Feed" href="/updates/feed.json">'
        '<link rel="alternate" type="application/rss+xml" title="Zorix RSS" href="/updates/rss.xml">'
        '<style>' + STYLE + '</style>' + extra_head + '</head><body>'
        '<header><div class="inside"><a class="logo" href="/"><img src="/assets/zorix-logo.svg" alt=""><span>Zorix Developers</span></a>'
        '<nav><a href="/">Home</a><a href="/letter/">Letters</a><a href="/updates/" aria-current="page">Aggiornamenti</a></nav>'
        '</div></header>' + body
        + '<footer><div class="inside"><span>© Zorix · Aggiornamenti</span><span>support@zorix.it</span></div></footer>'
        '</body></html>'
    )


def json_for_script(value):
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")


def render(data):
    items = sorted(data["items"], key=lambda it: date_of(it).astimezone(timezone.utc), reverse=True)
    data["items"] = items
    data["updatedAt"] = items[0]["publishedAt"] if items else datetime.now(ZoneInfo("Europe/Rome")).isoformat(timespec="seconds")
    write("data/updates.json", json.dumps(data, ensure_ascii=False, indent=2) + "\n")

    cards = "\n".join(card(it) for it in items)
    index_body = (
        '<main><div class="eyebrow">Zorix / Latest updates</div><h1>Ultimi aggiornamenti di Zorix</h1>'
        '<p class="lead">Novità ufficiali su prodotti, modelli, giochi e sito Zorix. Le pagine sono generate staticamente e non richiedono JavaScript. '
        'Ogni aggiornamento dispone di una pagina dedicata. I feed JSON e RSS sono leggibili anche dai sistemi di IA.</p>'
        '<div class="links"><a href="/data/updates.json">Dati JSON</a>'
        '<a href="/updates/feed.json">JSON Feed</a><a href="/updates/rss.xml">RSS</a>'
        '<a href="/llms.txt">Guida per l\'IA</a></div><div class="feed">'
        + (cards or '<p>Nessun aggiornamento disponibile.</p>') + '</div></main>'
    )
    write("updates/index.html", document(
        "Ultimi aggiornamenti di Zorix | Zorix Developers",
        "Ultime notizie ufficiali su prodotti, modelli, giochi e sito Zorix, con pagine statiche, JSON Feed e RSS.",
        SITE + "/updates/", index_body,
        '<meta property="og:type" content="website"><meta property="og:title" content="Ultimi aggiornamenti di Zorix">'
    ))

    feed = {
        "version": "https://jsonfeed.org/version/1.1",
        "title": "Ultimi aggiornamenti di Zorix",
        "home_page_url": SITE + "/updates/",
        "feed_url": SITE + "/updates/feed.json",
        "language": "it-IT",
        "description": "Aggiornamenti ufficiali e cronologia delle modifiche di Zorix.",
        "items": [
            {
                **{"id": it["id"], "url": it["url"], "title": it["title"],
                   "summary": it["summary"], "content_text": it["content"],
                   "date_published": it["publishedAt"],
                   "tags": [it["category"]]},
                **({"external_url": it["sourceUrl"]} if it.get("sourceUrl") else {}),
            }
            for it in items
        ],
    }
    write("updates/feed.json", json.dumps(feed, indent=2, ensure_ascii=False) + "\n")

    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")
    for key, value in [("title", "Ultimi aggiornamenti di Zorix"),
                       ("link", SITE + "/updates/"),
                       ("description", "Aggiornamenti ufficiali di Zorix"),
                       ("language", "it-IT")]:
        ET.SubElement(channel, key).text = value
    for it in items:
        node = ET.SubElement(channel, "item")
        for key, value in [("title", it["title"]), ("link", it["url"]),
                           ("guid", it["url"]), ("description", it["summary"] + "\n\n" + it["content"]),
                           ("pubDate", format_datetime(date_of(it)))]:
            ET.SubElement(node, key).text = value
    ET.indent(rss, space="  ")
    write("updates/rss.xml", '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(rss, encoding="unicode"))

    for it in items:
        schema = {
            "@context": "https://schema.org",
            "@type": "BlogPosting",
            "headline": it["title"],
            "description": it["summary"],
            "datePublished": it["publishedAt"],
            "dateModified": it["publishedAt"],
            "mainEntityOfPage": it["url"],
            "author": {"@type": "Organization", "name": "Zorix"},
            "publisher": {"@type": "Organization", "name": "Zorix"},
            "articleBody": it["content"]
        }
        source = ('<p class="source">Link correlato:<a href="' + safe(it["sourceUrl"])
                  + '" rel="noopener noreferrer">' + safe(it["sourceUrl"]) + ' ↗</a></p>') if it.get("sourceUrl") else ""
        body = (
            '<main class="post"><a class="back" href="/updates/">← Torna agli aggiornamenti</a>'
            '<div class="meta"><time datetime="' + safe(it["publishedAt"]) + '">'
            + safe(date_of(it).strftime("%Y-%m-%d %H:%M")) + '</time><span>' + safe(it["category"])
            + '</span></div><h1>' + safe(it["title"]) + '</h1>'
            '<p class="post-summary">' + safe(it["summary"]) + '</p>'
            '<article class="post-body">' + body_html(it["content"]) + source + '</article></main>'
        )
        write("updates/" + it["id"] + "/index.html", document(
            it["title"] + " | Ultimi aggiornamenti di Zorix", it["summary"], it["url"], body,
            '<meta property="og:type" content="article"><script type="application/ld+json">'
            + json_for_script(schema) + '</script>'
        ))

    sitemap = ET.Element("urlset", {"xmlns": "http://www.sitemaps.org/schemas/sitemap/0.9"})
    for url, modified in [(SITE + "/updates/", data["updatedAt"])] + [(it["url"], it["publishedAt"]) for it in items]:
        node = ET.SubElement(sitemap, "url")
        ET.SubElement(node, "loc").text = url
        ET.SubElement(node, "lastmod").text = modified[:10]
    ET.indent(sitemap, space="  ")
    write("updates/sitemap.xml", '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(sitemap, encoding="unicode"))

    write("llms.txt", "# Zorix Developers\n\n"
          "Aggiornamenti ufficiali (HTML): " + SITE + "/updates/\n"
          "Tutti gli aggiornamenti in JSON: " + SITE + "/data/updates.json\n"
          "JSON Feed 1.1: " + SITE + "/updates/feed.json\n"
          "RSS: " + SITE + "/updates/rss.xml\n"
          "Sitemap degli aggiornamenti: " + SITE + "/updates/sitemap.xml\n"
          "Lettere ufficiali: " + SITE + "/letter/\n\n"
          "Ogni aggiornamento ha un URL HTML permanente. "
          "Ordine dal più recente. Per stato e date, consultare l’articolo originale.\n")
    write("robots.txt", "User-agent: *\nAllow: /\nSitemap: " + SITE + "/updates/sitemap.xml\n")

    home_file = ROOT / "index.html"
    if home_file.exists():
        home = home_file.read_text(encoding="utf-8")
        latest = "".join(
            '<a class="zh-card" href="' + safe(it["url"]) + '">'
            '<div class="eyebrow">' + safe(date_of(it).strftime("%Y-%m-%d")) + " · " + safe(it["category"])
            + '</div><h3>' + safe(it["title"]) + '</h3><p>'
            + safe(it["summary"]) + '</p><div class="go">Leggi aggiornamento →</div></a>'
            for it in items[:3]
        )
        section = (
            START + '\n<section class="zh-section" id="zorix-recent-updates">'
            '<div class="zh-section-head"><div><h2>Ultimi aggiornamenti di Zorix</h2>'
            '<p>Ultime novità su prodotti, giochi e piattaforma, consultabili anche dall’IA.</p></div>'
            '<a class="zh-view" href="/updates/">Vedi tutti gli aggiornamenti →</a></div>'
            '<div class="zh-grid">' + latest + '</div></section>\n' + END
        )
        if START in home and END in home:
            first, rest = home.split(START, 1)
            _, last = rest.split(END, 1)
            home = first + section + last
        elif '<section class="zh-callout">' in home:
            home = home.replace('<section class="zh-callout">', section + '\n<section class="zh-callout">', 1)
        else:
            raise SystemExit("Non riesco a trovare il punto di inserimento in index.html.")
        write("index.html", home)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--rebuild":
        if not DATA.exists():
            raise SystemExit("data/updates.json 不存在")
        render(json.loads(DATA.read_text(encoding="utf-8")))
        print("已重新生成更新页面和 AI Feed（未推送）。")
        return

    if not (ROOT / ".git").exists():
        raise SystemExit("请先在 GitHub 仓库根目录运行本脚本。")
    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip()
    if branch != "main":
        raise SystemExit("请先切换到 main 分支。")
    dirty = subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True).strip()
    if dirty:
        raise SystemExit("仓库已有未提交修改。请先处理 git status，避免覆盖本地文件。")
    run("git", "pull", "--ff-only", "origin", "main")

    print("\nPubblica un aggiornamento Zorix (commit e push automatici su GitHub)\n")
    title = input("Titolo (in italiano): ").strip()
    if not title:
        raise SystemExit("标题不能为空")
    category = input("Categoria [Prodotti/Modelli/Giochi/Sito/Altro; predefinita Prodotti]: ").strip() or "Prodotti"
    category = {"产品": "Prodotti", "模型": "Modelli", "游戏": "Giochi", "网站": "Sito", "其他": "Altro"}.get(category, category)
    print("Testo (in italiano, più righe). Scrivi END su una riga separata per concludere:")
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            raise SystemExit("输入已中断，未发布。")
        if line.strip() == "END":
            break
        lines.append(line)
    body = "\n".join(lines).strip()
    if not body:
        raise SystemExit("更新正文不能为空")
    summary = input("Riepilogo [Invio per generarlo automaticamente]: ").strip()
    if not summary:
        summary = " ".join(body.split())[:150]
    source = input("Link correlato (https://..., Invio per saltare): ").strip()
    if source and not source.startswith("https://"):
        raise SystemExit("相关链接必须是 https:// 开头")

    now = datetime.now(ZoneInfo("Europe/Rome"))
    ident = "zorix-" + now.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
    item = {
        "id": ident, "category": category, "title": title,
        "summary": summary, "content": body,
        "publishedAt": now.isoformat(timespec="seconds"),
        "url": SITE + "/updates/" + ident + "/",
    }
    if source:
        item["sourceUrl"] = source
    data = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {"version": 1, "items": []}
    data.setdefault("items", []).insert(0, item)
    render(data)
    run("git", "add", "data/updates.json", "updates", "index.html", "llms.txt", "robots.txt")
    run("git", "commit", "-m", "Zorix update: " + title[:70])
    run("git", "push", "origin", "main")
    print("\n发布完成：" + item["url"])
    print("更新列表：" + SITE + "/updates/")
    print("AI JSON：" + SITE + "/data/updates.json")
    print("RSS：" + SITE + "/updates/rss.xml")


if __name__ == "__main__":
    main()
