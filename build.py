"""Build the Kirimax game directory, per-game privacy policies and shared terms."""
import argparse
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LEGACY = "car-evolution"
esc = html.escape


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def link(url, label):
    if not url.startswith(("https://", "mailto:", "/", "#")) or url.startswith("//"):
        raise ValueError(f"Bad link for {label}")
    return f'<a href="{esc(url)}">{esc(label)}</a>'


def url_for(slug):
    return f"/{slug}/privacy/"


def layout(studio, path, title, body):
    brand = esc(studio["brand"])
    canonical = studio["public_url"].rstrip("/") + path
    nav = []
    for url, label in [("/", "Игры"), ("/terms/", "Соглашение"), ("#contact", "Поддержка")]:
        current = ' aria-current="page"' if path == url else ""
        nav.append(f'<a href="{url}"{current}>{label}</a>')
    support = link("mailto:" + studio["support_email"], "Написать в " + studio["brand"])
    return f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta name="theme-color" content="#153832">
<title>{esc(title)} · {brand}</title>
<link rel="canonical" href="{esc(canonical)}">
<link rel="stylesheet" href="/documents.css">
</head>
<body id="top">
<header><div class="wrap bar">
<a class="brand" href="/" aria-label="{brand}, главная">
<svg viewBox="0 0 42 36" width="38" height="32" fill="none" aria-hidden="true">
<path d="M7 3h8v12L28 3h11L22 18l12 15H23l-8-11v11H7z" fill="#68f7be"/>
<path d="M0 25h4v8H0zM0 14h4v8H0z" fill="#fff"/></svg>{brand}</a>
<nav aria-label="Документы">{''.join(nav)}</nav>
</div></header>
<main class="wrap">
{body}
{contacts(studio, path not in ('/', '/terms/'))}
</main>
<footer class="wrap"><div>{support}</div><a href="#top">Наверх ↑</a></footer>
</body></html>
"""


def contacts(studio, policy):
    email = studio["support_email"]
    person = studio["developer_status"] + " " + studio["developer_name"]
    fields = [("Оператор" if policy else "Разработчик", person),
              ("ИНН", studio["developer_inn"]), ("ОГРНИП", studio["developer_ogrnip"]),
              ("Город", studio["developer_address"])]
    rows = "".join(f"<div><dt>{label}</dt><dd>{esc(value)}</dd></div>" for label, value in fields)
    rows += f'<div><dt>Почта</dt><dd>{link("mailto:" + email, email)}</dd></div>'
    return f'<section id="contact"><h2>Реквизиты и поддержка</h2><dl>{rows}</dl></section>'


def document(studio, doc, games=None):
    email = studio["support_email"]

    def prose(text):
        text = text.replace("{name}", studio["developer_name"])
        return link("mailto:" + email, email).join(esc(p) for p in text.split("{email}"))

    summary = "".join(f"<li>{prose(line)}</li>" for line in doc["summary"])
    toc, sections = [], []
    for n, s in enumerate(doc["sections"], 1):
        heading = s["title"]
        body = "".join(f"<p>{prose(p)}</p>" for p in s["text"].split("\n\n"))
        toc.append("<li>" + link(f"#s{n}", heading) + "</li>")
        sections.append(f'<section id="s{n}"><h2><span>{n:02}</span>{esc(heading)}</h2>{body}</section>')
    resources = []
    if games:
        for slug, game in games.items():
            label = f"{game['game']} для {game['platform']} · {game['title']}"
            resources.append(link(url_for(slug), label))
    resources.extend(link(item["url"], item["label"]) for item in doc["links"])
    toc.append('<li><a href="#contact">Реквизиты и поддержка</a></li>')
    return f"""<p class="date">Редакция от {esc(doc['date'])}</p>
<aside aria-labelledby="brief"><h2 id="brief">Коротко</h2><ul>{summary}</ul></aside>
<details><summary>Содержание</summary><ol>{''.join(toc)}</ol></details>
{chr(10).join(sections)}
<section id="links"><h2>{esc(doc['links_title'])}</h2><ul>{''.join('<li>' + a + '</li>' for a in resources)}</ul></section>"""


def game_card(studio, slug, game, has_icon):
    title = esc(game["game"])
    meta = esc(" · ".join(filter(None, (game["platform"], game.get("age_rating")))))
    icon = f'<img src="/icons/{slug}.png" width="92" height="92" alt="">' if has_icon else ""
    # The original game and bookmarks used /, /index.html and their section IDs.
    inline = ""
    if slug == LEGACY:
        inline = f"""<details class="inline-policy">
<summary>Прочитать на этой странице</summary>
<div class="inline-text">
<h2>{esc(game['title'])} · {title}</h2>
{document(studio, game)}
</div></details>"""
    return f"""<article class="game" aria-labelledby="game-{slug}">
<div class="game-row">
<div class="identity">{icon}<div><h2 id="game-{slug}">{title}</h2><p>{meta}</p></div></div>
<a class="policy-link" href="{url_for(slug)}" aria-label="{esc(game['title'])} · {title}">{esc(game['title'])}<span aria-hidden="true">→</span></a>
</div>
{inline}
</article>"""


def home(studio, games, source):
    cards = "\n".join(game_card(studio, slug, game, (source / "icons" / f"{slug}.png").is_file())
                      for slug, game in games.items())
    return f"""<div class="intro">
<div><h1>Документы игр</h1>
<p>Выберите игру, чтобы узнать, как мы обрабатываем ваши данные.</p></div>
<svg viewBox="0 0 170 112" fill="none" aria-hidden="true" width="170" height="112">
<path d="M17 16v14m-7-7h14M153 89v16m-8-8h16" stroke="#169970" stroke-width="5" stroke-linecap="round"/>
<path fill="#f3a544" d="m148 11 3 8 8 3-8 3-3 8-3-8-8-3 8-3zM28 66l3 5-3 5-4-5z"/>
<g transform="rotate(-12 87 55)">
<path d="M31 77 41 42Q45 26 61 26h46q16 0 21 16l10 35q4 21-14 21-7 0-13-9l-8-12H66L56 90q-6 8-13 8-17-1-12-21" fill="#153832"/>
<path d="M32 68 42 34Q47 18 62 18h45q16 0 21 16l10 34q5 19-12 20-7 0-13-9l-9-13H65L55 79q-6 9-13 9-15-1-10-20Z" fill="#71efba" stroke="#153832" stroke-width="4"/>
<path d="M62 33v20M52 43h20" stroke="#153832" stroke-width="8" stroke-linecap="round"/>
<circle cx="102" cy="48" r="6" fill="#153832"/><circle cx="115" cy="37" r="6" fill="#153832"/>
<path d="M74 25h24" stroke="white" stroke-width="4" stroke-linecap="round"/></g></svg>
</div>
<div class="games">{cards}</div>
<a class="agreement" href="/terms/">
<svg width="26" height="30" viewBox="0 0 26 30" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true">
<path d="M4 2h12l7 7v19H3V2Z M15 2v8h8M8 15h10m-10 6h7"/></svg>
<span>Пользовательское соглашение<small>Общие правила для игр {esc(studio['brand'])}</small></span><span aria-hidden="true">→</span></a>"""


def build(source, output, check):
    studio = read(source / "studio.json")
    for field in ("brand", "developer_name", "developer_status", "developer_inn", "developer_ogrnip",
                  "developer_address", "support_email", "public_url"):
        if not studio.get(field, "").strip():
            raise ValueError("Missing field " + field)
    terms = read(source / "terms.json")
    games = {}
    for path in sorted((source / "policies").glob("*.json")):
        slug = path.stem
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or slug in {"terms", "icons", "policies"}:
            raise ValueError(f"Invalid game slug: {slug}")
        game = read(path)
        if game.keys() & studio.keys():
            raise ValueError(f"Shared details belong in studio.json: {path}")
        for key in ("game", "platform", "title", "date", "sections", "summary"):
            if not game.get(key):
                raise ValueError(f"Missing {key} in {path}")
        if slug == LEGACY and not game.get("age_rating"):
            raise ValueError("Missing legacy age rating")
        games[slug] = game
    if LEGACY not in games:
        raise ValueError("The original Car Evolution links must remain available")
    pages = {output: layout(studio, "/", "Документы игр", home(studio, games, source))}
    for slug, doc in [(None, terms), *games.items()]:
        route = url_for(slug) if slug else "/terms/"
        scope = " · ".join(filter(None, (doc["game"], doc["platform"], doc.get("age_rating")))) if slug else "Все игры студии"
        title = doc["title"]
        body = f'<p class="scope">{esc(scope)}</p>\n<h1>{esc(title)}</h1>\n'
        body += document(studio, doc, None if slug else games)
        pages[output.parent / route.strip("/") / "index.html"] = layout(studio, route, title + " · " + scope, body)
    # Keep the pre-existing public JSON endpoint usable by older clients.
    legacy = {**studio, **games[LEGACY]}
    legacy["public_url"] = studio["public_url"].rstrip("/") + url_for(LEGACY)
    pages[output.parent / "policy.json"] = json.dumps(legacy, ensure_ascii=False, indent=2) + "\n"
    for path, text in pages.items():
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                raise ValueError(f"Rebuild {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        print("OK", path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT, help="Site source directory.")
    parser.add_argument("--output", type=Path, default=ROOT / "index.html")
    parser.add_argument("--require-contact", action="store_true", help="Contact validation is always on.")
    parser.add_argument("--check", action="store_true", help="Check generated files against the sources.")
    args = parser.parse_args()
    build(args.source if args.source.is_dir() else args.source.parent, args.output, args.check)
