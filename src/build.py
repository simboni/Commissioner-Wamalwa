"""
Build the statesman site into dist/.

    python3 src/build.py            # full build
    python3 src/build.py --fast     # skip image re-encoding when outputs exist (default behaviour anyway)

Content:  content/site.json (profile), content/posts.json (imported archive),
          content/work/*.md (new work entries, front matter + markdown).
Output:   dist/ — plain static files; serve with any web server.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
import sys
from collections import Counter, OrderedDict
from datetime import date, datetime, timezone
from email.utils import format_datetime
from pathlib import Path

import markdown
from jinja2 import Environment, FileSystemLoader, select_autoescape
from PIL import Image, ImageOps

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kenya import ABBR, CENTROIDS, grid  # noqa: E402
from datetime import timedelta

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
DIST = ROOT / "dist"
CONTENT = ROOT / "content"
MEDIA_OUT = DIST / "media"
WIDTHS = (480, 960, 1600)

KIND_ORDER = ["Field visit", "Convening", "Statement", "Article", "Media"]
KIND_ICON = {"Field visit": "pin", "Convening": "people", "Statement": "quote", "Article": "pen", "Media": "mic"}

# Verified external coverage (sources checked during research).
COVERAGE = [
    {"outlet": "The Star", "date": "2022-11-03",
     "title": "Kenya is making strides in recognising intersex persons — Wamalwa",
     "url": "https://www.the-star.co.ke/news/2022-11-03-kenya-is-making-strides-in-recognising-intersex-persons-wamalwa"},
    {"outlet": "The Star", "date": "2025-07-19",
     "title": "KNCHR calls for increased awareness on human rights in North Eastern",
     "url": "https://www.the-star.co.ke/counties/north-eastern/2025-07-19-knchr-calls-for-increased-awareness-on-human-tights-in-north-eastern"},
    {"outlet": "KNCHR", "date": "",
     "title": "Commissioners of the Kenya National Commission on Human Rights",
     "url": "https://www.knchr.org/About-Us/Commissioners"},
]


# --------------------------------------------------------------------------- helpers
def human_date(iso: str) -> str:
    if not iso:
        return ""
    d = date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%b %Y')}"


def strip_tags(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).strip()


def parse_front_matter(text: str):
    """Tiny YAML-ish front matter: key: value, and [a, b] lists. No dependency."""
    if not text.startswith("---"):
        return {}, text
    _, fm, body = text.split("---", 2)
    meta = {}
    for line in fm.strip().splitlines():
        line = re.sub(r"\s+#.*$", "", line)
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        v = v.strip()
        if v.startswith("[") and v.endswith("]"):
            meta[k.strip()] = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
        else:
            meta[k.strip()] = v.strip("'\"")
    return meta, body.strip()


def load_posts():
    posts = json.loads((CONTENT / "posts.json").read_text(encoding="utf-8"))
    for f in sorted((CONTENT / "work").glob("*.md")):
        meta, body = parse_front_matter(f.read_text(encoding="utf-8"))
        slug = meta.get("slug") or re.sub(r"^\d{4}-\d{2}-\d{2}-", "", f.stem)
        text = strip_tags(markdown.markdown(body))
        entry = {
            "slug": slug, "source": f"content/work/{f.name}", "title": meta.get("title", slug),
            "category": meta.get("category", ""), "kind": meta.get("kind", "Field visit"),
            "date": meta.get("date", ""), "cover": meta.get("cover", ""),
            "excerpt": meta.get("excerpt") or (text[:240].rsplit(" ", 1)[0] + ("…" if len(text) > 240 else "")),
            "body": markdown.markdown(body, extensions=["extra"]), "audio": meta.get("audio", ""),
            "counties": meta.get("counties", []), "countries": meta.get("countries", []),
            "themes": meta.get("themes", []), "words": len(text.split()),
        }
        posts = [p for p in posts if p["slug"] != slug] + [entry]
    posts.sort(key=lambda p: p["date"] or "0000", reverse=True)
    return posts


# --------------------------------------------------------------------------- images
_img_cache: dict[str, dict] = {}


def picture(path: str, sizes: str = "100vw", max_w: int = 1600) -> dict:
    """Responsive WebP set for a local image (originals untouched). Returns
    {src, srcset, sizes, w, h, original}. Never upscales."""
    key = f"{path}|{max_w}"
    if key in _img_cache:
        return {**_img_cache[key], "sizes": sizes}
    src = ROOT / path
    if not path or not src.exists():
        return {"src": "", "srcset": "", "sizes": sizes, "w": 0, "h": 0, "original": ""}
    if src.suffix.lower() == ".svg":  # vector placeholders: serve as-is
        info = {"src": "/" + path, "srcset": "", "w": 1200, "h": 750, "original": "/" + path}
        _img_cache[key] = info
        return {**info, "sizes": sizes}
    stem = re.sub(r"[^a-z0-9]+", "-", Path(path).stem.lower()).strip("-")[:60]
    h8 = hashlib.md5(path.encode()).hexdigest()[:6]
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im)
        W, H = im.size
        outs = []
        for w in WIDTHS:
            if w > max_w:
                continue
            tw = min(w, W)
            if outs and tw == outs[-1][0]:
                continue
            name = f"{stem}-{h8}-{tw}.webp"
            dst = MEDIA_OUT / name
            if not dst.exists():
                im2 = im.convert("RGB") if im.mode not in ("RGB", "L") else im
                im2 = im2.resize((tw, round(H * tw / W)), Image.LANCZOS) if tw < W else im2
                dst.parent.mkdir(parents=True, exist_ok=True)
                im2.save(dst, "WEBP", quality=78, method=5)
            outs.append((tw, f"/media/{name}"))
            if tw == W:
                break
    info = {"src": outs[-1][1] if outs else "", "srcset": ", ".join(f"{u} {w}w" for w, u in outs),
            "w": W, "h": H, "original": "/" + path}
    _img_cache[key] = info
    return {**info, "sizes": sizes}


def og_image(path: str) -> str:
    """1200px JPEG for link previews (WhatsApp/Facebook don't all read WebP)."""
    src = ROOT / path
    if not path or not src.exists() or src.suffix.lower() == ".svg":
        return ""
    stem = re.sub(r"[^a-z0-9]+", "-", Path(path).stem.lower()).strip("-")[:60]
    name = f"og-{stem}-{hashlib.md5(path.encode()).hexdigest()[:6]}.jpg"
    dst = MEDIA_OUT / name
    if not dst.exists():
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            if im.width > 1200:
                im = im.resize((1200, round(im.height * 1200 / im.width)), Image.LANCZOS)
            dst.parent.mkdir(parents=True, exist_ok=True)
            im.save(dst, "JPEG", quality=82, optimize=True, progressive=True)
    return f"/media/{name}"


def image_width(path: str) -> int:
    if path.lower().endswith(".svg"):
        return 0
    try:
        with Image.open(ROOT / path) as im:
            return im.width
    except Exception:
        return 0


# --------------------------------------------------------------------------- body rewriting
def rewrite_body(body: str, slugs: set[str], base: str = "") -> str:
    """Point old relative links at the new structure; lazy-load images."""
    def fix_url(u: str) -> str:
        u = re.sub(r"^https?://(?:www\.)?commrdrdenniswamalwa\.co\.ke/?", "/", u.strip())  # old domain -> internal
        if u.startswith("/") and re.match(r"^/(?:blog|news)/", u):
            u = ".." + u
        m = re.match(r"^(?:\.\./)*(?:blog|news)/([^/#?]+)\.html(#.*)?$", u)
        if m and m.group(1) in slugs:
            return f"/work/{m.group(1)}/" + (m.group(2) or "")
        if re.match(r"^(?:\.\./)+assets/", u):
            return "/" + re.sub(r"^(?:\.\./)+", "", u)
        if u.startswith("assets/"):
            return "/" + u
        return u

    body = re.sub(r'(src|href)="([^"]+)"', lambda m: f'{m.group(1)}="{fix_url(m.group(2))}"', body)
    if base:  # old domain mentioned in text -> the new address
        body = re.sub(r"https?://(?:www\.)?commrdrdenniswamalwa\.co\.ke/?", base + "/", body)
    body = re.sub(r"<img(?![^>]*loading=)", '<img loading="lazy" decoding="async"', body)
    # Links that never worked online (files on someone's laptop) become plain text.
    body = re.sub(r'<a [^>]*href="/Users/[^"]*"[^>]*>(.*?)</a>', r"\1", body, flags=re.S)
    return body


# --------------------------------------------------------------------------- build
def main() -> None:
    t0 = datetime.now()
    site = json.loads((CONTENT / "site.json").read_text(encoding="utf-8"))
    base = site["site_url"].rstrip("/")
    posts = load_posts()
    slugs = {p["slug"] for p in posts}

    if DIST.exists():
        for child in DIST.iterdir():  # keep media/ cache, rebuild the rest
            if child.name != "media":
                shutil.rmtree(child) if child.is_dir() else child.unlink()
    DIST.mkdir(exist_ok=True)

    # Derived fields
    for p in posts:
        p["url"] = f"/work/{p['slug']}/"
        p["year"] = p["date"][:4] if p["date"] else ""
        p["date_human"] = human_date(p["date"])
        p["place"] = (p["counties"][0] if p["counties"] else (p["countries"][0] if p["countries"] else "Kenya"))
        p["place_extra"] = max(0, len(p["counties"]) + len(p["countries"]) - 1)
        p["read_min"] = max(1, round(p["words"] / 220))
        p["kind_icon"] = KIND_ICON.get(p["kind"], "pen")
        p["cover_w"] = image_width(p["cover"]) if p["cover"] else 0
        p["body_html"] = rewrite_body(p["body"], slugs, base)
        p["intl"] = bool(p["countries"])
        p["photo"] = bool(p["cover"]) and not p["cover"].lower().endswith(".svg") and (ROOT / p["cover"]).exists()

    # The record: permanent entry numbers (oldest = 001), coordinates, map positions.
    outline = json.loads((SRC / "kenya_outline.json").read_text())
    lon0, lat0 = outline["origin"]
    sc = outline["scale"]

    def xy(county):
        lon, lat = CENTROIDS[county]
        return round((lon - lon0) * sc, 1), round((lat0 - lat) * sc, 1)

    def coords(county):
        lon, lat = CENTROIDS[county]
        return f"{abs(lat):.2f}°{'N' if lat >= 0 else 'S'} {lon:.2f}°E"

    total = len(posts)
    for i, p in enumerate(posts):
        p["no"] = f"{total - i:03d}"
        c0 = p["counties"][0] if p["counties"] and p["counties"][0] in CENTROIDS else None
        p["coords"] = coords(c0) if c0 else ("International" if p["countries"] else "Kenya — national")
        p["xy"] = xy(c0) if c0 else None

    counties = Counter(c for p in posts for c in p["counties"])
    countries = Counter(c for p in posts for c in p["countries"])
    themes = Counter(t for p in posts for t in p["themes"])
    kinds = Counter(p["kind"] for p in posts)
    years = Counter(p["year"] for p in posts if p["year"])
    first_year = min(years) if years else ""
    stats = OrderedDict(
        engagements=len(posts), counties=len(counties), countries=len(countries),
        years_service=20, first_year=first_year,
    )

    tiles = []
    max_c = max(counties.values()) if counties else 1
    for name, (col, row) in grid().items():
        n = counties.get(name, 0)
        level = 0 if n == 0 else (1 if n == 1 else (2 if n <= 3 else 3))
        tiles.append({"name": name, "abbr": ABBR[name], "col": col + 1, "row": row + 1, "n": n, "level": level,
                      "slug": name})
    # Route: every Kenyan engagement in date order, as one continuous line.
    route_pts = [p["xy"] for p in reversed(posts) if p["xy"]]
    route_d = "M" + "L".join(f"{x} {y}" for x, y in route_pts) if route_pts else ""
    dots = sorted(({"name": c, "n": n, "x": xy(c)[0], "y": xy(c)[1], "abbr": ABBR[c],
                    "last": next(p["date_human"] for p in posts if c in p["counties"])}
                   for c, n in counties.items() if c in CENTROIDS), key=lambda d: -d["n"])
    kmap = {"path": outline["path"], "viewBox": outline["viewBox"], "route": route_d, "dots": dots,
            "legs": max(0, len(route_pts) - 1)}

    # Days on the record: one square per day, filled when there is an entry.
    by_day = {}
    for p in posts:
        if p["date"]:
            by_day.setdefault(p["date"], []).append(p)
    cal = []
    for y in sorted({p["year"] for p in posts if p["year"]}, reverse=True):
        d0 = date(int(y), 1, 1)
        start = d0 - timedelta(days=d0.weekday())
        weeks, d = [], start
        while d.year <= int(y) and not (d.year == int(y) and d > date(int(y), 12, 31)):
            week = []
            for _ in range(7):
                iso = d.isoformat()
                week.append({"d": iso, "in": d.year == int(y), "posts": by_day.get(iso, []),
                             "future": d > date.today()})
                d += timedelta(days=1)
            weeks.append(week)
            if d.year > int(y):
                break
        cal.append({"year": y, "weeks": weeks, "days": sum(1 for k in by_day if k.startswith(y))})
    field_days = len(by_day)

    # Dockets: each focus area as a strip of ticks across the timeline (one tick = one entry).
    dated = [p for p in posts if p["date"]]
    t0d, t1d = date.fromisoformat(dated[-1]["date"]), date.fromisoformat(dated[0]["date"])
    span = max(1, (t1d - t0d).days)
    blurb = {f["theme"]: f["text"] for f in site["focus"]}
    dockets = []
    for i, (theme, n) in enumerate(Counter(t for p in posts for t in p["themes"]).most_common(), 1):
        items = [p for p in dated if theme in p["themes"]]
        dockets.append({"no": f"{i:02d}", "theme": theme, "n": n, "text": blurb.get(theme, ""), "latest": items[0],
                        "ticks": [{"pct": round((date.fromisoformat(p["date"]) - t0d).days / span * 100, 2),
                                   "url": p["url"], "title": p["title"], "no": p["no"]} for p in items]})
    axis = [{"y": y, "pct": round((date(int(y), 1, 1) - t0d).days / span * 100, 2)}
            for y in range(t0d.year + 1, t1d.year + 1)]

    map_cols = max(t["col"] for t in tiles)
    map_rows = max(t["row"] for t in tiles)

    env = Environment(loader=FileSystemLoader(str(SRC / "templates")),
                      autoescape=select_autoescape(["html", "xml"]), trim_blocks=True, lstrip_blocks=True)
    env.globals.update(picture=picture, site=site, stats=stats, base=base, year_now=date.today().year,
                       kinds=KIND_ORDER, kind_icon=KIND_ICON)
    env.filters["human_date"] = human_date

    # Static assets with a content hash for caching
    static_out = DIST / "static"
    shutil.copytree(SRC / "static", static_out)
    ver = hashlib.md5(b"".join(p.read_bytes() for p in sorted((SRC / "static").rglob("*")) if p.is_file())).hexdigest()[:8]
    env.globals["v"] = ver
    # Original images/audio (story bodies, downloads)
    shutil.copytree(ROOT / "assets", DIST / "assets", ignore=shutil.ignore_patterns("css", "js"))

    def write(rel: str, html_text: str) -> None:
        out = DIST / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html_text, encoding="utf-8")

    common: dict = {}

    def render(tpl: str, rel: str, **ctx) -> None:
        url = "/" + rel.replace("index.html", "")
        ctx.setdefault("canonical", base + url)
        ctx.setdefault("og_image", base + (og_image(site["portrait"]) or ""))
        for k, v in common.items():
            ctx.setdefault(k, v)
        write(rel, env.get_template(tpl).render(page_url=url, **ctx))

    # Lead stories for the homepage: most recent, preferring big photos for the lead slot.
    latest = posts[:12]
    lead = next((p for p in latest[:5] if p["cover_w"] >= 1000), latest[0])
    photo_posts = [p for p in posts if p["photo"]]
    side = [p for p in photo_posts if p is not lead][:2]
    more = [p for p in photo_posts if p is not lead and p not in side][:6]
    focus = []
    for f in site["focus"]:
        items = [p for p in posts if f["theme"] in p["themes"]]
        focus.append({**f, "count": len(items), "latest": items[0] if items else None})
    media_posts = [p for p in posts if p["kind"] == "Media" or p["audio"]]
    audio_post = next((p for p in posts if p["audio"]), None)

    common.update(dockets=dockets, axis=axis, t0=t0d.isoformat(), kmap=kmap, cal=cal, field_days=field_days, counties=counties, countries=countries, tiles=tiles, map_cols=map_cols, map_rows=map_rows,
                  themes=themes, kinds_count=kinds, years=sorted(years.items()), max_year=max(years.values()) if years else 1, latest=posts[0])

    posts_recent = [p for p in posts if p is not lead][:8]
    render("home.html", "index.html", posts=posts, posts_recent=posts_recent, lead=lead, side=side, more=more, focus=focus, audio_post=audio_post,
           title=f"{site['name']} — {site['title']}", description=site["promise"],
           og_image=base + (og_image(lead["cover"]) or og_image(site["portrait"])))

    # Work hub + search index
    index = [{"s": p["slug"], "t": p["title"], "d": p["date"], "y": p["year"], "k": p["kind"],
              "c": p["counties"], "x": p["countries"], "h": p["themes"], "e": p["excerpt"]} for p in posts]
    render("work.html", "work/index.html", posts=posts, index_json=json.dumps(index, ensure_ascii=False),
           title=f"The Work — {site['name']}",
           description=f"{len(posts)} documented engagements across {len(counties)} counties and {len(countries)} countries.",
           )

    for i, p in enumerate(posts):
        related = [q for q in posts if q is not p and (set(q["themes"]) & set(p["themes"]))][:3]
        newer = posts[i - 1] if i > 0 else None
        older = posts[i + 1] if i + 1 < len(posts) else None
        render("story.html", f"work/{p['slug']}/index.html", p=p, related=related, newer=newer, older=older,
               title=f"{p['title']} — {site['name']}", description=p["excerpt"],
               og_image=base + (og_image(p["cover"]) or og_image(site["portrait"])), og_type="article")

    render("impact.html", "impact/index.html", title=f"Impact & Reach — {site['name']}",
           description=f"Where the work happens: {len(counties)} counties in Kenya and {len(countries)} countries.",
           focus=focus, posts=posts)
    render("profile.html", "profile/index.html", title=f"Profile — {site['full_name']}",
           description=site["bio_short"])
    render("media.html", "media/index.html", media_posts=media_posts, audio_post=audio_post, coverage=COVERAGE,
           title=f"Media — {site['name']}", description="Interviews, coverage and audio.")

    # Gallery: every distinct photo used across the archive, each linked to its story.
    seen, gallery = set(), []
    for p in posts:
        imgs = ([p["cover"]] if p["cover"] else []) + re.findall(r'src="/(assets/img/[^"]+)"', p["body_html"])
        for im in imgs:
            if im in seen or im.lower().endswith(".svg") or not (ROOT / im).exists():
                continue
            seen.add(im)
            gallery.append({"img": im, "post": p})
    render("gallery.html", "gallery/index.html", gallery=gallery, title=f"Gallery — {site['name']}",
           description=f"{len(gallery)} photographs from the field.")
    press_photos = [site["portrait"]] + [p["cover"] for p in posts if p["cover_w"] >= 1200][:7]
    render("press.html", "press/index.html", press_photos=press_photos, title=f"Press kit — {site['name']}",
           description="Biography, official photographs and media contact.")
    render("engage.html", "engage/index.html", title=f"Invite & engage — {site['name']}",
           description="Invite the Commissioner to speak, partner on an initiative, or get in touch.")
    render("404.html", "404.html", title="Page not found", description="", canonical=base + "/404.html")

    # Redirects from the old site (static stubs work on any host) + server map
    old = {"index.html": "/", "about.html": "/profile/", "work.html": "/work/", "blog.html": "/work/",
           "news.html": "/media/", "gallery.html": "/gallery/"}
    for f in (ROOT / "blog").glob("*.html"):
        old[f"blog/{f.name}"] = f"/work/{f.stem}/" if f.stem in slugs else "/work/"
    for f in (ROOT / "news").glob("*.html"):
        target = "/media/"
        stem_norm = re.sub(r"[^a-z]", "", f.stem)
        for s in slugs:
            if stem_norm[:12] and stem_norm[:12] in re.sub(r"[^a-z]", "", s):
                target = f"/work/{s}/"
                break
        old[f"news/{f.name}"] = target
    stub = env.get_template("redirect.html")
    lines = []
    for src_path, target in old.items():
        if src_path != "index.html":
            write(src_path, stub.render(target=target, base=base))
        lines.append(f"rewrite ^/{re.escape(src_path)}$ {target} permanent;")
    (DIST / "redirects.nginx.conf").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # SEO files
    urls = ["/", "/work/", "/impact/", "/profile/", "/media/", "/gallery/", "/press/", "/engage/"] + [p["url"] for p in posts]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        p = next((q for q in posts if q["url"] == u), None)
        lastmod = f"<lastmod>{p['date']}</lastmod>" if p and p["date"] else ""
        sm.append(f"<url><loc>{base}{u}</loc>{lastmod}</url>")
    sm.append("</urlset>")
    (DIST / "sitemap.xml").write_text("\n".join(sm), encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    items = []
    for p in posts[:30]:
        d = datetime.fromisoformat(p["date"]).replace(tzinfo=timezone.utc) if p["date"] else datetime.now(timezone.utc)
        items.append(f"<item><title>{html.escape(p['title'])}</title><link>{base}{p['url']}</link>"
                     f"<guid>{base}{p['url']}</guid><pubDate>{format_datetime(d)}</pubDate>"
                     f"<description>{html.escape(p['excerpt'])}</description></item>")
    (DIST / "feed.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{html.escape(site["name"])} — The Work</title>'
        f"<link>{base}/work/</link><description>{html.escape(site['promise'])}</description>{''.join(items)}</channel></rss>",
        encoding="utf-8")

    pages = sum(1 for _ in DIST.rglob("*.html"))
    print(f"built {pages} pages, {len(list(MEDIA_OUT.glob('*')))} images in {(datetime.now() - t0).total_seconds():.1f}s -> {DIST}")


if __name__ == "__main__":
    main()
