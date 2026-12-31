# The Soulcab website

https://soulcab.muthur.us.in/, built from this folder plus the guides in `site/` (Wuber's website, left unchanged).

    python tools/build-soulcab-site.py --check     # builds into _soulcab/ and checks links and left-out artwork

`tools/build-soulcab-site.py` says what is taken from Wuber's site and what is left out, and why.
The logo files in `assets/img` are cut from the art drawn by `brand/soulcab/make_soulcab_art.py` (branch `claude/soulcab-release`).

## When Soulcab is released

Set `released` to `true` in `site.json`: the guides and FAQ then say `/soulcab` instead of `/wuber` (`/ride` works in
both; the changelog keeps its history). The download, home and guides pages and `templates/install.html` are written by
hand and need their "not out yet" text, their `/wuber` mentions and the CurseForge link changed at the same time.

The Helper page is left out for now. When Soulcab has its own Helper releases and the page comes back, drop its
`gh attestation verify` step (GitHub only records that for builds on its own runners) and keep the SHA-256 step.

## Deploying

The site is static files on the EC2 box that also serves muthur.us.in. SSH access is described in
`ao-web/deploy/VPS-DEPLOY.md` in gnummers/AliensOnline.

1. Build from a commit that is pushed, with line endings unchanged (`git -c core.autocrlf=false clone ...` on Windows).
2. Copy the files to `/var/www/soulcab/releases/<short sha>/`, readable by everyone.
3. Point the link at it: `sudo ln -sfn /var/www/soulcab/releases/<short sha> /var/www/soulcab/current`.
   No nginx reload is needed. To go back, point the link at the previous release.

First run only: install `deploy/bootstrap.nginx.conf` as the site, request one certificate for both names with
`certbot certonly --webroot -w /var/www/html`, then replace it with `deploy/soulcab.muthur.us.in.nginx.conf`.
Run `sudo nginx -t` before every reload; other sites share this nginx.
