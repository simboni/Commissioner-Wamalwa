"""
One-time import: read the current site's posts (blog/*.html, news/*.html)
into content/posts.json so the new site is generated from structured data.
Re-runnable; it never edits the old files.
"""
import json, re, html
from datetime import datetime
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent

COUNTIES = ["Mombasa","Kwale","Kilifi","Tana River","Lamu","Taita Taveta","Garissa","Wajir","Mandera","Marsabit",
 "Isiolo","Meru","Tharaka Nithi","Embu","Kitui","Machakos","Makueni","Nyandarua","Nyeri","Kirinyaga","Murang'a",
 "Kiambu","Turkana","West Pokot","Samburu","Trans Nzoia","Uasin Gishu","Elgeyo Marakwet","Nandi","Baringo",
 "Laikipia","Nakuru","Narok","Kajiado","Kericho","Bomet","Kakamega","Vihiga","Bungoma","Busia","Siaya","Kisumu",
 "Homa Bay","Migori","Kisii","Nyamira","Nairobi"]
# Towns / landmarks that place a story in a county.
TOWNS = {"Eldoret":"Uasin Gishu","Kitale":"Trans Nzoia","Thika":"Kiambu","Ruiru":"Kiambu","Limuru":"Kiambu",
 "Naivasha":"Nakuru","Malindi":"Kilifi","Watamu":"Kilifi","Kakuma":"Turkana","Lodwar":"Turkana","Dadaab":"Garissa",
 "Webuye":"Bungoma","Kimilili":"Bungoma","Mumias":"Kakamega","Maralal":"Samburu","Nanyuki":"Laikipia",
 "Kapenguria":"West Pokot","Iten":"Elgeyo Marakwet","Kabarnet":"Baringo","Voi":"Taita Taveta","Wote":"Makueni",
 "Kerugoya":"Kirinyaga","Ol Kalou":"Nyandarua","Chuka":"Tharaka Nithi","Kapsabet":"Nandi","Ukunda":"Kwale",
 "Diani":"Kwale","Shimo La Tewa":"Mombasa","Kamiti":"Kiambu","Langata":"Nairobi","Lang'ata":"Nairobi",
 "Kibera":"Nairobi","Mathare":"Nairobi","Industrial Area":"Nairobi","Machakos":"Machakos","Homa-Bay":"Homa Bay",
 "Muranga":"Murang'a","Tharaka-Nithi":"Tharaka Nithi","Taita-Taveta":"Taita Taveta","Elgeyo-Marakwet":"Elgeyo Marakwet"}
COUNTRIES = {"Ethiopia":"Ethiopia","Ethiopian":"Ethiopia","Addis Ababa":"Ethiopia","India":"India","New Delhi":"India","South Africa":"South Africa",
 "Pretoria":"South Africa","Johannesburg":"South Africa","Geneva":"Switzerland","Uganda":"Uganda","Kampala":"Uganda",
 "Tanzania":"Tanzania","Arusha":"Tanzania","Rwanda":"Rwanda","Kigali":"Rwanda","Nigeria":"Nigeria","Ghana":"Ghana",
 "Accra":"Ghana","Banjul":"The Gambia","Gambia":"The Gambia","Senegal":"Senegal","Dakar":"Senegal","Morocco":"Morocco",
 "United Kingdom":"United Kingdom","Manchester":"United Kingdom","New York":"United States","Zambia":"Zambia",
 "Lusaka":"Zambia","Zimbabwe":"Zimbabwe","Botswana":"Botswana","Namibia":"Namibia","Malawi":"Malawi","Egypt":"Egypt",
 "Cairo":"Egypt","Burundi":"Burundi","Somalia":"Somalia","South Sudan":"South Sudan","Mozambique":"Mozambique"}
THEMES = {
 "Intersex rights": r"\bintersex\b",
 "Mental health": r"mental health|psychosocial|counsel+ing|trauma|suicide|well-?being",
 "Justice & reparations": r"reparation|redress|victim|accountab|transitional justice|truth",
 "Detention & policing": r"\bprison|correctional|detention|police|custody|torture|remand",
 "Disability & albinism": r"disabilit|albinism",
 "Children & youth": r"\bchild|\byouth|\bstudent|school|learner",
 "Older persons": r"older person|elderly|ageing|aging",
 "Gender & GBV": r"gender|gbv|sexual violence|women|femicide",
 "Refugees & displacement": r"refugee|displace|asylum|camp\b",
 "Faith & community": r"church|bishop|\bfaith|mosque|religious|pastoral|clergy|diocese",
 "Training & capacity": r"training|workshop|capacity|sensiti[sz]|curriculum|seminar",
 "International & diplomacy": r"international|global|africa(n)? (union|commission)|united nations|\bUN\b|NANHRI|GANHRI|conference|study visit",
}
KIND_RULES = [
 ("Media", r"in the news|interview|radio|television|\btv\b|citizen|feature|media"),
 ("Statement", r"statement|press release|commemorat|awareness day|day of|op-?ed|why .* matters|defining moment"),
 ("Field visit", r"visit|monitor|mission|tour|inspection|outreach|field"),
 ("Convening", r"conference|forum|summit|meeting|workshop|training|seminar|launch|dialogue|consultation"),
]

def smart_title(t: str) -> str:
    t = html.unescape(t).strip()
    letters = [c for c in t if c.isalpha()]
    if letters and sum(c.isupper() for c in letters) / len(letters) > 0.7:
        small = {"a","an","and","as","at","but","by","for","in","of","on","or","the","to","with","via","from","into"}
        keep = {"KNCHR","IPSK","NANHRI","GANHRI","HIV","AIDS","UN","AU","NGO","NGOs","GBV","LGBTQ","AIMC","ITEC","NHRI","NHRIs",
                "DRC","ICT","PhD","CEO","SOGIESC","EECC","KCPA","USA","UK","IGAD","EAC","II","III","IV","COVID-19"}
        out = []
        for i, w in enumerate(t.split()):
            core = re.sub(r"[^\w'-]", "", w)
            if core.upper() in {k.upper() for k in keep}:
                k = next(k for k in keep if k.upper() == core.upper())
                out.append(w.replace(core, k) if core else w)
            elif i > 0 and core.lower() in small:
                out.append(w.lower())
            else:
                out.append(w[:1].upper() + w[1:].lower())
        t = " ".join(out)
    return t

def text_of(soup_el) -> str:
    return re.sub(r"\s+", " ", soup_el.get_text(" ")).strip()

def places(text: str):
    found_c, found_x = [], []
    for c in COUNTIES:
        if re.search(r"\b" + re.escape(c) + r"\b", text) and c not in found_c:
            found_c.append(c)
    for town, c in TOWNS.items():
        if re.search(r"\b" + re.escape(town) + r"\b", text) and c not in found_c:
            found_c.append(c)
    for k, country in COUNTRIES.items():
        if re.search(r"\b" + re.escape(k) + r"\b", text) and country not in found_x:
            found_x.append(country)
    return found_c, found_x

def main():
    posts = []
    for folder in ("blog", "news"):
        for f in sorted((ROOT / folder).glob("*.html")):
            soup = BeautifulSoup(f.read_text(encoding="utf-8", errors="ignore"), "html.parser")
            art = soup.find("article")
            if not art:
                continue
            h1 = art.find("h1")
            meta = art.find(class_="meta")
            cat = (meta.find(class_="cat-badge").get_text(strip=True) if meta and meta.find(class_="cat-badge") else "")
            date_txt = ""
            if meta:
                spans = [s.get_text(strip=True) for s in meta.find_all("span") if "cat-badge" not in (s.get("class") or [])]
                date_txt = spans[0] if spans else ""
            try:
                date = datetime.strptime(date_txt, "%d %b %Y").date().isoformat()
            except ValueError:
                date = ""
            cover = art.select_one(".article-cover img")
            prose = art.select_one(".prose")
            audio = art.find("audio")
            body_html = prose.decode_contents() if prose else ""
            body_text = text_of(prose) if prose else ""
            title = smart_title(h1.get_text(" ", strip=True) if h1 else f.stem)
            full = f"{title} {body_text}"
            counties, countries = places(full)
            themes = [t for t, rx in THEMES.items() if re.search(rx, full, re.I)]
            kind = "Article"
            for k, rx in KIND_RULES:
                if re.search(rx, f"{title} {cat}", re.I):
                    kind = k
                    break
            if folder == "news" or cat.lower().startswith("in the news"):
                kind = "Media"
            excerpt = re.sub(r"^By Commissioner Dr\.? Dennis Wamalwa( Dennis)?\s*(Kenya National Commission on Human Rights)?\s*", "", body_text)
            excerpt = excerpt[:240].rsplit(" ", 1)[0] + ("…" if len(excerpt) > 240 else "")
            img = cover.get("src") if cover else ""
            img = re.sub(r"^(\.\./)+", "", img)
            posts.append({
                "slug": f.stem, "source": f"{folder}/{f.name}", "title": title, "category": cat, "kind": kind,
                "date": date, "cover": img, "excerpt": excerpt, "body": body_html.strip(),
                "audio": re.sub(r"^(\.\./)+", "", audio.find("source")["src"]) if audio and audio.find("source") else "",
                "counties": counties, "countries": countries, "themes": themes,
                "words": len(body_text.split()),
            })
    # news/ holds copies of blog posts (same title): keep the blog version.
    norm = lambda t: re.sub(r"[^a-z0-9]", "", t.lower())
    blog_titles = {norm(p["title"]) for p in posts if p["source"].startswith("blog/")}
    posts = [p for p in posts if p["source"].startswith("blog/")
             or not any(b.startswith(norm(p["title"])[:40]) for b in blog_titles)]
    posts.sort(key=lambda p: p["date"] or "0000", reverse=True)
    (ROOT / "content" / "posts.json").write_text(json.dumps(posts, ensure_ascii=False, indent=1), encoding="utf-8")
    print("posts:", len(posts))

if __name__ == "__main__":
    main()
