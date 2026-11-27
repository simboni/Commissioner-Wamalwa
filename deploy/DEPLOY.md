# Deploying on the Contabo server (alongside the other apps)

How this server works: `edge-caddy` (project `/srv/edge`) owns ports 80/443 and loads one file per
site from `/srv/edge/sites/*.caddy`. Each app runs in its own container on the `edge` network.

This site adds exactly three things, and changes nothing that exists:

| New | What it is |
|---|---|
| `/srv/wamalwa` | This repo; the built site is in `/srv/wamalwa/dist` |
| container `wamalwa-web` | `caddy:2-alpine` serving `dist/` on the `edge` network, no published ports |
| `/srv/edge/sites/wamalwa.caddy` | The site entry for the edge proxy (main edge Caddyfile untouched) |

Never needed: restarting `edge-caddy`, `docker compose` in `/srv/edge`, or rebooting.

## 1. Checks (read-only)

```sh
ls /srv/edge/sites
grep -rl "commissionerwamalwa" /srv/edge/ || echo "domain not used yet: good"
docker ps --format '{{.Names}}' | grep -x wamalwa-web || echo "name free: good"
```

## 2. Code and build

```sh
git clone https://github.com/simboni/Commissioner-Wamalwa.git /srv/wamalwa
cd /srv/wamalwa && git checkout claude/statesman-revamp
sh deploy/build.sh
```

## 3. Check the site's own config in a throwaway container, then start it

```sh
docker run --rm -v /srv/wamalwa/deploy/site.Caddyfile:/etc/caddy/Caddyfile:ro caddy:2-alpine \
  caddy validate --config /etc/caddy/Caddyfile
docker compose -f /srv/wamalwa/deploy/compose.yml up -d
docker exec edge-caddy wget -qO- http://wamalwa-web/ | head -c 120; echo
```

The last line should print the start of the homepage HTML. That proves the edge can reach the site.

## 4. Add the site to the edge: validate, then reload (no restart)

```sh
cp /srv/wamalwa/deploy/edge-site.caddy /srv/edge/sites/wamalwa.caddy
if docker exec edge-caddy caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile; then
  docker exec edge-caddy caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile && echo "LIVE"
else
  rm /srv/edge/sites/wamalwa.caddy; echo "Config rejected; file removed, nothing changed"
fi
```

If validation fails, the file is taken back out straight away, so a later edge restart can never trip
over it.

## 5. DNS (Truehost) for commissionerwamalwa.co.ke

| Type | Name | Value |
|---|---|---|
| A | `@` | `169.58.127.122` |
| A | `www` | `169.58.127.122` |

Caddy obtains the HTTPS certificate by itself once DNS points here (usually within an hour).

## Updating the site

```sh
sh /srv/wamalwa/deploy/build.sh
```

That pulls new content and rebuilds `dist/`; the running container serves the new files at once.
No restart is needed.

## Undo everything

```sh
rm /srv/edge/sites/wamalwa.caddy
docker exec edge-caddy caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
docker compose -f /srv/wamalwa/deploy/compose.yml down
```

## Old domain (later)

Move `commrdrdenniswamalwa.co.ke` nameservers from Netlify back to Truehost, add the same two A records,
uncomment its block in `/srv/edge/sites/wamalwa.caddy`, then run the step 4 validate/reload again.
