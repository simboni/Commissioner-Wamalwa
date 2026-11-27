# Statesman website revamp — plan & workflow

Client: Commissioner Dr. Dennis Wamalwa, PhD (KNCHR).
Brief: a new, professional statesman portfolio on a new domain that **leads with work** — the moment
someone lands, they see action — and doubles as a showcase to pitch similar sites to other leaders.

---

## 1. What the research says

Sources reviewed: political / public-office website guides and award lists (Founderjar "Best Politician
Websites", Vandelay Design, Cornershop Creative, Blaksheep Creative, New Media Campaigns), Roll Call's
commentary on officials' websites, statesperson platforms (The Elders, Kofi Annan Foundation), Kenyan
county project dashboards (Kitui's projects dashboard, Elgeyo Marakwet stock-take), and coverage of
the Commissioner's own work (KNCHR, The Star).

What the best sites do, and what we take from each:

| Finding | What we build |
|---|---|
| The strongest official sites show **actions, past accomplishments and current work** — not slogans. Roll Call: "the promotional aspect must be replaced by clear information." | The homepage opens on the record: live counts and the latest field work, before any biography. |
| People trust leaders they feel they **know** (personal story, real photos). | Real field photography throughout; a career timeline from street children (2000) to Commissioner. |
| Kenyan counties now publish **project dashboards** (Kitui: 12,423 projects mapped) — voters expect evidence. | An **Impact map** of Kenya's 47 counties showing where the work happened, plus international reach. |
| Journalists need a **press kit**: headshots, short/long bio, approved descriptions, contact. | A Press page with copy-ready bios and downloadable photos. |
| Regular **news/updates** keep a site alive between big moments. | Every engagement is a dated, filterable Work entry; adding one takes minutes. |
| Accessibility and mobile are non-negotiable (most Kenyan traffic is mobile, often on data bundles). | Mobile-first, fast (no frameworks, self-hosted fonts, compressed images), WCAG-minded. |
| Statesperson sites (The Elders, Kofi Annan Foundation) use **restraint**: serif headlines, generous space, a single accent colour, photography doing the talking. | A calm "institutional" design system — deep ink, KNCHR gold accent, Fraunces + Inter. |

**Neutrality note.** Dr. Wamalwa sits on an independent constitutional commission. His site must stay
non-partisan: no donations, no party colours, no campaign language. The same template has a
"campaign mode" add-on for politicians (manifesto, volunteer sign-up, donations via M-Pesa) — sold
separately and **not** switched on here.

---

## 2. If this were a US$2,000 statesman website — what it includes

**Foundation**
1. Custom design system (not a theme): typography, colour, spacing, components.
2. Work-first homepage: record counters, latest engagements, impact map, themes, voice, call to action.
3. Work hub: every engagement as an entry — date, place, type (field visit, convening, statement,
   media), themes; filter by year / theme / type / county; instant search.
4. Individual work pages: cover photo, place & date, story, share to WhatsApp / X / LinkedIn / copy link,
   related work, previous / next.
5. Impact page: Kenya county map, international engagements, activity by year, focus-area breakdown.
6. Profile: biography, current roles, career timeline, education, research areas, the record in numbers.
7. Media: press coverage, interviews and audio.
8. Gallery: field photography with lightbox, each photo linked back to its story.
9. Press kit: short & long bio with copy buttons, official photos to download, media contact.
10. Engage: invite to speak / partner / request a meeting — straight to WhatsApp, phone or email.

**Quality**
11. Mobile-first, loads fast on 3G (target < 1.5 s on 4G, small pages, responsive WebP images).
12. Accessibility: semantic HTML, keyboard navigation, focus states, alt text, contrast AA, skip link,
    reduced-motion support.
13. SEO: unique titles and descriptions, Open Graph / WhatsApp previews for every page, JSON-LD
    (Person + Article), sitemap.xml, robots.txt, RSS feed, canonical URLs.
14. Old links keep working: every old `/blog/…html` address redirects to its new page.
15. Print-friendly pages (statements and profiles get printed for meetings).
16. Security headers and HTTPS on the new domain.

**Operations**
17. Static site generator: content lives in plain files; one command rebuilds the whole site.
18. Adding new work = one short text file (title, date, place, photo, story). No WordPress, no plugins,
    nothing to hack or patch.
19. Hosted on our own server (no Netlify), behind HTTPS, with daily backups via Git.
20. Analytics without cookies (privacy-friendly), optional.

**Later / add-ons (priced separately)**
- Kiswahili version of key pages.
- Newsletter sign-up, event calendar, speaking-request tracking.
- Campaign mode for politicians: manifesto, volunteer & M-Pesa donation flows, rally calendar,
  ward-level project tracker.
- Video library (YouTube), podcast feed.

---

## 3. Site map

```
/                      Home — the work, first
/work/                 Work hub (filters + search)
/work/<story>/         One engagement
/impact/               Map, reach, activity by year, focus areas
/profile/              Biography, roles, career, education, record
/media/                Coverage, interviews, audio
/gallery/              Photography
/press/                Press kit
/engage/               Invite / partner / contact
/feed.xml /sitemap.xml /robots.txt /404.html
/blog/<old>.html …     Redirects to the new pages
```

---

## 4. Design direction — "The Public Record"

The first draft used the common template look (navy and gold, serif headline with one italic word,
rounded cards, stat boxes). It was rejected as generic. The design now comes from the client's own
line, *On the ground. On the record.* — the site **is** a public record:

- **Numbered entries.** Every engagement is Entry No. 001–104, never renumbered. The homepage opens on
  the front-page entry (photo with a red "On the record" stamp, date, place, GPS position, type) and
  the Register beside it.
- **The Route.** A real outline of Kenya with a red line tracing each journey from one engagement to the
  next, in date order; circles sized by entries per county.
- **Days on the record.** A calendar per year — one square per day, red on days spent on the work.
- **The dockets.** Each focus area as a timeline strip; one mark per entry, so you see *when* the
  Commissioner worked on intersex rights, reparations, detention…
- **Contact sheet.** Field photographs as black film frames with entry numbers; greyscale until touched.
- **The next entry could be yours.** The invite section shows the next record number (No. 105) in
  outline — the request form is numbered the same way.
- **Look.** Newsprint paper with grain, black ink, one stamp red. Big Shoulders Display (civic signage
  type, condensed caps) for headlines, Source Serif for reading, IBM Plex Mono for record fields.
  Square corners, ruled lines, a newspaper masthead and colophon. No gradients, no shadows, no pills.
- **Motion.** The route draws itself, docket marks rise into place, numbers count up — all switched off
  for visitors who prefer reduced motion.

## 5. Workflow

1. **Research** (done) — patterns above.
2. **Content extraction** (done) — `src/extract.py` reads the 104 existing stories (2023–2026) into
   `content/posts.json`, tagging each with type, places (24 counties, 12 countries) and themes.
   `content/site.json` holds the profile, roles, career, education and contacts.
3. **Build** — `src/build.py` renders `dist/` from the content with Jinja templates, generates
   responsive images, the search index, sitemap, feed and redirects.
4. **QA** — desktop & phone screenshots, broken-link check, page weight, accessibility checks.
5. **Launch** — register the new domain, point it to the server, serve `dist/` over HTTPS,
   keep the old domain redirecting to the new one until it expires.
6. **Pitch kit** — screenshots + this document become the sample to show other leaders.

### Adding new work (after launch)

Create `content/work/2026-12-05-short-title.md`:

```
---
title: Monitoring visit to Kakamega GK Prison
date: 2026-12-05
kind: Field visit            # Field visit | Convening | Statement | Media | Article
counties: [Kakamega]
countries: []
themes: [Detention & policing, Mental health]
cover: assets/img/kakamega-prison.jpg
---
What happened, who was there, what changed.
```

Then run `python3 src/build.py` (or let the server do it on `git pull`).

---

## 6. Status — built and checked

| Item | State |
|---|---|
| Work-first homepage, work hub, 104 story pages, impact, profile, media, gallery, press kit, engage, 404 | Built |
| Filters + search (type, focus, county, country, year, text) — shareable URLs like `/work/?county=Garissa` | Built, tested |
| Kenya 47-county map, international reach, activity by year, focus-area breakdown | Built |
| Responsive WebP images (480/960/1600), 1200px JPEG share previews per story | Built |
| SEO: titles, descriptions, Open Graph, JSON-LD Person + NewsArticle, sitemap, robots, RSS | Built |
| Old `/blog/*.html`, `/news/*.html`, `about.html`… redirect to new pages (static stubs + nginx map) | Built |
| Accessibility: skip link, focus states, keyboard lightbox, reduced-motion, print styles | Built |
| Security headers (CSP etc.) in `deploy/` — verified the site runs under the policy with no violations | Ready |
| 58 older stories had no photo — they get a designed typographic cover (place, date, type) instead of a grey placeholder | Built |
| QA: 113 pages link-checked (0 broken), desktop + phone screenshots, no JS errors, no horizontal scroll on phone | Passed |

Build: `pip install -r requirements.txt && python3 src/build.py` → `dist/` (≈1 s incremental).
Launch: see `deploy/DEPLOY.md`. Pitch screenshots: `docs/pitch/` (Public Record design).

Page weight: homepage HTML 63 KB, CSS 34 KB, JS 10 KB, fonts 137 KB; first load on a phone ≈ 0.8 MB
including the lead photograph (before gzip on the server).

## 7. Open items for the client

- **New domain** — suggested: `drdenniswamalwa.co.ke` (or `.com`). Set in `content/site.json → site_url`.
- **Contact email** — the old site's contact form was a demo and never sent messages anywhere.
  We need a real email address (and confirm the WhatsApp number) for `site.json → contact`.
- **Social links** — X / Facebook / LinkedIn / YouTube handles.
- **Missing files** — the Meru speech PDF and two files linked from the "Media interviews" story.
- **Official portrait** — a high-resolution headshot (the best current one is 854×941 px).
