# The Soulcab website

https://soulcab.online/, built from this folder plus the guides in `site/` (Wuber's website, left unchanged).

    python tools/build-soulcab-site.py --check     # builds into _soulcab/ and checks links and left-out artwork

`tools/build-soulcab-site.py` says what is taken from Wuber's site and what is left out, and why.
The logo files in `assets/img` are cut from the art drawn by `brand/soulcab/make_soulcab_art.py` (branch `claude/soulcab-release`).

## Addresses

| Address | What it does |
| --- | --- |
| `soulcab.online` | The site. The domain is registered at Cloudflare, which also runs its DNS |
| `www.soulcab.online` | Permanent redirect (301) to `soulcab.online` |
| `soulcab.muthur.us.in` | The site's first address. Permanent redirect (301) to the same page on `soulcab.online` |
| `wuber.muthur.us.in` | Temporary redirect (302) to `soulcab.online`, until Wuber's author has answered about the name |

Always deploy to `soulcab.online`. It is the only name that serves pages; the others only forward to it. All four names
are A records for the same server, so if that server's address ever changes, change them all.

In Cloudflare, `@` and `www` are A records set to **DNS only** (grey cloud): the web server has its own Let's Encrypt
certificate, renewed over plain HTTP. Other names in the zone belong to other parts of Soulcab, such as the shared
driver list. Use `https://soulcab.online/` in new text and links.

## When Soulcab is released

Set `released` to `true` in `site.json`: the guides and FAQ then say `/soulcab` instead of `/wuber` (`/ride` works in
both; the changelog keeps its history). The download, home and guides pages and `templates/install.html` are written by
hand and need their "not out yet" text, their `/wuber` mentions and the CurseForge link changed at the same time.

## The New Year look

`new_year` in `site.json` adds the greeting, the party hats and the fireworks (`assets/new-year.css` and `.js`) and the New Year
link preview. The page drops the look by itself on 1 February 2027, by the visitor's clock. The link preview does not: set
`new_year` to `false` and deploy to change it back; that also leaves the New Year files out. The pictures are drawn by
`brand/soulcab/make_soulcab_art.py --new-year 2027`.

## When the Helper is released

`/helper/` is written but left out while `helper_version` in `site.json` is empty. The app's update notice opens that
address. Once the GitHub release in gnummers/soulcab-helper is public:

1. Set `helper_version` (such as `1.2.0`). The download links expect the tag `v<version>` with `SoulcabHelper-<version>.zip`
   and its `.sha256`.
2. Save the window picture as `assets/img/soulcab-helper.webp`, at most 960 px wide, then set `helper_picture` to `true` and
   `helper_picture_width` and `helper_picture_height` to its size.
3. Build, deploy, and try the download links before the list service announces the version (`HELPER_LATEST`).

Compare the page with `app/DOWNLOAD.md` in that repository whenever what the app sends changes. It leaves out
`gh attestation verify`, which only works for builds made on GitHub.

## The shared driver list

`driver_list` in `site.json` is the address of the list service (code: `service/` in gnummers/soulcab-helper). With it set,
the site has the page for taking a name off the list, its footer link and `/assets/helper/settings.json`, which the
Helper app will read. Keep that path. Empty it to leave all three out.

## Deploying

The site is static files on the EC2 box that also serves muthur.us.in. SSH access is described in
`ao-web/deploy/VPS-DEPLOY.md` in gnummers/AliensOnline.

1. Build from a commit that is pushed, with line endings unchanged (`git -c core.autocrlf=false clone ...` on Windows).
2. Copy the files to `/var/www/soulcab/releases/<short sha>/`, readable by everyone.
3. Point the link at it: `sudo ln -sfn /var/www/soulcab/releases/<short sha> /var/www/soulcab/current`.
   No nginx reload is needed. To go back, point the link at the previous release.

`deploy/soulcab.online.nginx.conf` serves the site and `deploy/soulcab.muthur.us.in.nginx.conf` holds the redirects from
the old addresses; each has its own certificate. First run on a new server only: install `deploy/bootstrap.nginx.conf`,
request the certificate with `certbot certonly --webroot -w /var/www/html`, then put the real file in its place.
Run `sudo nginx -t` before every reload; other sites share this nginx.
