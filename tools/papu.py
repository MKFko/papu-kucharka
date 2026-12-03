"""Papu kuchařka – update pipeline. Run from anywhere; paths are relative to the repo root.

  python tools/papu.py known                       → JSON list of reel IDs already in recepty.json
  python tools/papu.py apply UPDATE CAPTIONS [--remove ID ...]
                                                   → add new recipes (first = newest), drop removed, rebuild
  python tools/papu.py build                       → rebuild index.html and .artifact/papu-kucharka.html

UPDATE   = JSON array of {id, title, title_orig, category, tags, ingredients, steps, recipe, note, time_min, servings}
CAPTIONS = JSON array of {url, author, caption}, or a Claude tool-result dump wrapping such an array as a string.
recepty.json (repo root) is the source of truth. Never edit index.html by hand.
"""
import json, os, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
rid = lambda url: url.rstrip("/").split("/")[-1]
CATS = {"Hlavní jídlo", "Polévka", "Salát", "Snídaně", "Sladké", "Pečivo", "Snack / předkrm", "Omáčka / dip", "Nápoj", "Meal prep", "Ostatní"}
MONTHS = ["ledna", "února", "března", "dubna", "května", "června", "července", "srpna", "září", "října", "listopadu", "prosince"]

HEAD = """<!doctype html>
<html lang="cs">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex, nofollow">
<meta name="theme-color" content="#c2410c">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Papu">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<link rel="manifest" href="manifest.webmanifest">
<link rel="icon" href="favicon.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png?v=2">
<style>:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style>
"""
SW_REG = """<script>if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});</script>"""


def load_data():
    return json.load(open(P("recepty.json"), encoding="utf-8"))


def build(data):
    t = datetime.date.today()
    body = open(P("tools", "app_template.html"), encoding="utf-8").read()
    body = body.replace("/*DATA*/[]", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    body = body.replace("/*UPDATED*/", f"{t.day}. {MONTHS[t.month - 1]} {t.year}")
    os.makedirs(P(".artifact"), exist_ok=True)
    open(P(".artifact", "papu-kucharka.html"), "w", encoding="utf-8").write(body)   # claude.ai artifact version
    idx = body.index("</style>") + len("</style>")
    html = HEAD + body[:idx] + "\n</head>\n<body>\n" + body[idx:] + "\n" + SW_REG + "\n</body>\n</html>\n"
    open(P("index.html"), "w", encoding="utf-8").write(html)
    print(f"built index.html and .artifact/papu-kucharka.html with {len(data)} recipes")


def load_caps(path):
    d = json.load(open(path, encoding="utf-8"))
    if isinstance(d, list) and d and isinstance(d[0], dict) and "type" in d[0] and "text" in d[0]:
        v, _ = json.JSONDecoder().raw_decode(d[0]["text"].strip())
        if isinstance(v, str):
            v, _ = json.JSONDecoder().raw_decode(v.strip())
        d = v
    return {rid(x["url"]): x for x in d}


def apply(upd_path, caps_path, removed):
    data = load_data()
    caps = load_caps(caps_path)
    known = {rid(r["url"]) for r in data}
    before = len(data)
    data = [r for r in data if rid(r["url"]) not in set(removed)]
    next_i = max([r["i"] for r in data] + [before - 1]) + 1
    new = []
    for e in json.load(open(upd_path, encoding="utf-8")):
        if e["id"] in known or e["id"] not in caps:
            continue
        c = caps[e["id"]]
        cat = e.get("category") if e.get("category") in CATS else "Ostatní"
        rec = e.get("recipe") if e.get("recipe") in ("full", "ingredients", "partial", "none") else "none"
        new.append({"i": next_i, "url": c["url"], "author": c["author"], "caption": c["caption"],
                    "title": e["title"], "title_orig": e.get("title_orig", ""), "category": cat,
                    "tags": [t.strip().lower() for t in e.get("tags", []) if t.strip()],
                    "ingredients": [x for x in e.get("ingredients", []) if x.strip()],
                    "steps": [x for x in e.get("steps", []) if x.strip()],
                    "recipe": rec, "note": e.get("note", "") or "",
                    "time_min": e.get("time_min") if isinstance(e.get("time_min"), int) else None,
                    "servings": e.get("servings") if isinstance(e.get("servings"), int) else None,
                    "unsure": False})
        next_i += 1
    data = new + data
    json.dump(data, open(P("recepty.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    build(data)
    print(f"removed {before - (len(data) - len(new))}, added {len(new)}, total {len(data)}")
    for r in new:
        print("NEW:", r["title"], "|", r["author"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if a[:1] == ["known"]:
        print(json.dumps([rid(r["url"]) for r in load_data()], separators=(",", ":")))
    elif a[:1] == ["build"]:
        build(load_data())
    elif a[:1] == ["apply"] and len(a) >= 3:
        rem = a[a.index("--remove") + 1:] if "--remove" in a else []
        apply(a[1], a[2], rem)
    else:
        print(__doc__)
        sys.exit(1)
