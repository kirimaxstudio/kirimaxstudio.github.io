"""Generate the privacy policy and the studio agreement. Python 3, no dependencies."""
import argparse
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
esc = html.escape


def link(url, label):
    if not url.startswith(("https://", "mailto:", "/", "#")):
        raise ValueError(f"Bad link for {label}")
    return f'<a href="{esc(url, quote=True)}">{esc(label)}</a>'


def render(doc, owner, terms):
    title = doc["title"]
    email = owner["support_email"]
    brand = owner["brand"]
    scope = "Все игры студии" if terms else owner["game"] + " · Android · " + owner["age_rating"]
    support = link("mailto:" + email, "Написать в Kirimax")
    nav = []
    for path, label in [("/", "Конфиденциальность"), ("/terms/", "Соглашение")]:
        current = ' aria-current="page"' if terms == (path == "/terms/") else ""
        nav.append(f'<a href="{path}"{current}>{label}</a>')

    def prose(text):
        text = text.replace("{name}", owner["developer_name"])
        return link("mailto:" + email, email).join(esc(p) for p in text.split("{email}"))

    summary = "".join(f"<li>{prose(line)}</li>" for line in doc["summary"])
    toc, sections = [], []
    for n, s in enumerate(doc["sections"], 1):
        heading = s["title"]
        body = "".join(f"<p>{prose(p)}</p>" for p in s["text"].split("\n\n"))
        toc.append("<li>" + link(f"#s{n}", heading) + "</li>")
        sections.append(f'<section id="s{n}"><h2><span>{n:02}</span>{esc(heading)}</h2>{body}</section>')
    resources = "".join("<li>" + link(l["url"], l["label"]) + "</li>" for l in doc["links"])
    toc.append('<li><a href="#contact">Реквизиты и поддержка</a></li>')
    contacts = [("Разработчик" if terms else "Оператор", owner["developer_status"] + " " + owner["developer_name"]),
                ("ИНН", owner["developer_inn"]), ("ОГРНИП", owner["developer_ogrnip"]),
                ("Город", owner["developer_address"]), ("Почта", email)]
    rows = "".join(f"<div><dt>{label}</dt><dd>{prose('{email}') if value == email else esc(value)}</dd></div>"
                   for label, value in contacts)
    canonical = owner["public_url"].rstrip("/") + ("/terms/" if terms else "/")
    return f"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta name="theme-color" content="#153832">
<title>{esc(title)} · {esc(scope)} · {esc(brand)}</title>
<link rel="canonical" href="{esc(canonical)}">
<link rel="stylesheet" href="/documents.css">
</head>
<body id="top">
<header><div class="wrap bar">
<a class="brand" href="/" aria-label="Kirimax, главная">
<svg viewBox="0 0 42 36" width="38" height="32" fill="none" aria-hidden="true">
<path d="M7 3h8v12L28 3h11L22 18l12 15H23l-8-11v11H7z" fill="#68f7be"/>
<path d="M0 25h4v8H0zM0 14h4v8H0z" fill="#fff"/></svg>{esc(brand)}</a>
<nav aria-label="Документы">{''.join(nav)}</nav>
</div></header>
<main class="wrap">
<p class="scope">{esc(scope)}</p>
<h1>{esc(title)}</h1>
<p class="date">Редакция от {esc(doc['date'])}</p>
<aside aria-labelledby="brief"><h2 id="brief">Коротко</h2><ul>{summary}</ul></aside>
<details><summary>Содержание</summary><ol>{''.join(toc)}</ol></details>
{chr(10).join(sections)}
<section id="links"><h2>{esc(doc['links_title'])}</h2><ul>{resources}</ul></section>
<section id="contact"><h2>Реквизиты и поддержка</h2><dl>{rows}</dl></section>
</main>
<footer class="wrap"><div>{support}</div><a href="#top">Наверх ↑</a></footer>
</body></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "policy.json")
    parser.add_argument("--output", type=Path, default=ROOT / "index.html")
    parser.add_argument("--require-contact", action="store_true", help="Kept for older build commands. Validation is always on.")
    parser.add_argument("--check", action="store_true", help="Check that published HTML matches its sources.")
    args = parser.parse_args()
    policy = json.loads(args.source.read_text(encoding="utf-8"))
    terms = json.loads(args.source.with_name("terms.json").read_text(encoding="utf-8"))
    for field in ("brand", "developer_name", "developer_inn", "developer_ogrnip",
                  "developer_address", "support_email", "public_url"):
        if not policy.get(field, "").strip():
            parser.error("Missing field " + field)
    for path, text in [(args.output, render(policy, policy, False)),
                       (args.output.parent / "terms" / "index.html", render(terms, policy, True))]:
        if args.check:
            if path.read_text(encoding="utf-8") != text:
                parser.error(f"Rebuild {path}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        print("OK", path)


if __name__ == "__main__":
    main()
