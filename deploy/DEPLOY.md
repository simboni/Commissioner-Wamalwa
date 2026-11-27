# Launching the new site on our own server (no Netlify)

The site is plain files in `dist/`. Hosting it takes **one new folder and one new site entry** on
the server. No existing app, container or site is changed.

## 0. Look first (read-only, changes nothing)

```sh
ssh root@169.58.127.122
ss -ltnp | grep -E ':(80|443) '      # which program owns the web ports
docker ps --format '{{.Names}}  {{.Ports}}'
ls /etc/nginx/sites-enabled 2>/dev/null; ls /etc/caddy 2>/dev/null
```

- `nginx` owns ports 80/443 → follow **A**.
- `caddy` owns them → follow **B**.
- A Docker container owns them → stop here and send the output; the site entry then goes into that
  container's config, and we do it together so nothing else is affected.

## 1. Get the code and build (same for A and B)

```sh
git clone https://github.com/simboni/Commissioner-Wamalwa.git /srv/wamalwa
cd /srv/wamalwa && git checkout claude/statesman-revamp
sh deploy/build.sh
```

`build.sh` runs the generator inside a temporary `python:3.11-slim` container and removes it when
done. Nothing is installed on the server.

## 2A. nginx

```sh
cp /srv/wamalwa/deploy/nginx-site.conf /etc/nginx/sites-available/commissionerwamalwa
ln -s /etc/nginx/sites-available/commissionerwamalwa /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx          # reload only if the test says "ok"
certbot --nginx -d commissionerwamalwa.co.ke -d www.commissionerwamalwa.co.ke   # HTTPS
# Add the old domain once its DNS points here too:
# certbot --nginx -d commrdrdenniswamalwa.co.ke -d www.commrdrdenniswamalwa.co.ke
```

## 2B. Caddy

Append `deploy/Caddyfile.snippet` to the end of `/etc/caddy/Caddyfile`, then:

```sh
caddy validate --config /etc/caddy/Caddyfile && systemctl reload caddy
```

## 3. DNS (at Truehost)

For **commissionerwamalwa.co.ke**:

| Type | Name | Value |
|---|---|---|
| A | `@` | `169.58.127.122` |
| A | `www` | `169.58.127.122` |

## 4. Old domain (commrdrdenniswamalwa.co.ke)

Its nameservers currently point to Netlify, which has no records, so it shows nothing. Move its
nameservers back to Truehost and add the same two A records (`@` and `www` → `169.58.127.122`). The
server then forwards every old address to the new domain, e.g.
`commrdrdenniswamalwa.co.ke/blog/x.html` → `commissionerwamalwa.co.ke/work/x/`. Keep it renewed for a
year or two so links already shared on WhatsApp and in the press keep working.

## Updating the site later

Add a file under `content/work/` (see `docs/REVAMP-PLAN.md`), push, then on the server:

```sh
sh /srv/wamalwa/deploy/build.sh
```

## Domain

The site is built for `https://commissionerwamalwa.co.ke` (`content/site.json → site_url`).
