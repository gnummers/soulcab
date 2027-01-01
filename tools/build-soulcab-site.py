#!/usr/bin/env python3
"""Builds the Soulcab website (https://soulcab.online/) into a folder of static files.

  python tools/build-soulcab-site.py [--out _soulcab] [--check]

soulcab-site/ holds what is Soulcab's own: the name, the logo, the page frame and the home, download, credits, privacy
and guides pages. The guides themselves, the FAQ and the changelog are read from site/ (Wuber's website, left as it is)
and get a note saying they were written for Wuber. Left out on purpose:
  * Wuber's logo and artwork, and pictures that show them: they are not under the GPL (see NOTICE);
  * the pages that need the author's own service (bug form, Helper, name removal) or are about the author's other work.
Uses tools/build-site.py for the rendering and the link check. Standard library only; no network.
"""
import importlib.util
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWN = os.path.join(ROOT, "soulcab-site")
spec = importlib.util.spec_from_file_location("build_site", os.path.join(ROOT, "tools", "build-site.py"))
bs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bs)

UPSTREAM = "https://wuber.io/"
KEEP = re.compile(r"^(guides/.+|faq/)$")          # pages taken from Wuber's website
ASSETS = ["site.css", "site.js", "js-boot.js", "fonts"]   # and the files they need
NEW_YEAR = ["new-year.css", "new-year.js", "img/soulcab-hat.webp", "img/soulcab-og-new-year.png"]   # only with "new_year" in site.json
NOTE = ('<div class="callout"><p>This %s was written for Wuber %s, the addon Soulcab is based on. '
        '%s</p></div>')
LATER = "Names and commands may change in Soulcab."
NOW = ("Most of it applies to Soulcab too, but Soulcab also shows fares under 1g, and it has no founders, VIG status or "
       "starter list. Its commands are <code>/soulcab</code> and <code>/ride</code>.")
COMMAND = re.compile(r"(?<![\w.}/-])/wuber(?![\w/-]|\.\w)")   # the chat command, not a web address
# nothing from Wuber's logo or artwork, and nothing that talks to the author's service, may reach the built site
BANNED = re.compile(r"helper\.wuber\.io|assets/img/(?!soulcab)|youtube-nocookie\.com/embed/[A-Za-z0-9_-]{11}")


def adapt(meta, cfg):
    """One of Wuber's own pages, without its pictures and with its links to the author's services pointing at wuber.io."""
    body = re.sub(r"<figure.*?</figure>", "", meta["body"], flags=re.S)
    body = re.sub(r"<img[^>]*>", "", body)
    body = re.sub(r'\{\{root\}\}((?:helper|bug|privacy)/)', UPSTREAM + r"\1", body)
    if cfg["released"] and meta["path"] != "changelog/":   # before that, readers are sent to Wuber, where only /wuber works
        body = COMMAND.sub("/soulcab", body).replace(">get Wuber on CurseForge<", ">get Soulcab on CurseForge<")
        for key in ("title", "description", "h1"):
            if key in meta:
                meta[key] = COMMAND.sub("/soulcab", meta[key])
    note = NOTE % ("changelog" if meta["path"] == "changelog/" else "page", cfg["version"], NOW if cfg["released"] else LATER)
    body, n = re.subn(r"(</header>\s*<div class=\"wrap[^\"]*\">)", lambda m: m.group(1) + "\n" + note, body, count=1)
    if not n:
        sys.exit("build-soulcab-site: no place for the note in " + meta["path"])
    meta["body"] = body
    for key in ("video", "og_image", "og_image_width", "og_image_height", "og_image_alt"):
        meta.pop(key, None)
    meta["from_wuber"] = True
    return meta


def finish(page, meta, cfg):
    page = page.replace('"publisher":{"@type":"Organization","name":"Wuber"', '"publisher":{"@type":"Organization","name":"Soulcab"')
    page = page.replace('"name":"The Wuber maintainers","url":"%s"' % cfg["base_url"], '"name":"The Wuber maintainers","url":"%s"' % UPSTREAM)
    page = page.replace("assets/img/logo-512.webp", "assets/img/soulcab-180.png")
    if meta.get("from_wuber") and meta["path"] != "changelog/":   # search engines should credit the original page
        page = page.replace('<link rel="canonical" href="%s' % cfg["base_url"], '<link rel="canonical" href="%s' % UPSTREAM)
    return page


def main(argv):
    out = os.path.abspath(argv[argv.index("--out") + 1]) if "--out" in argv else os.path.join(ROOT, "_soulcab")
    cfg = json.loads(bs.read(os.path.join(OWN, "site.json")))
    base = cfg["base_url"]
    if cfg.get("new_year"):
        cfg["og_image"] = "assets/img/soulcab-og-new-year.png"
    cfg["version"], cfg["downloads_count"] = cfg["wuber_version"], "0"   # the pages name the Wuber version they describe

    pages = [adapt(m, cfg) for m in bs.load_pages() if KEEP.match(m["path"]) and not m.get("redirect")]
    pages.append(adapt(bs.changelog_page(cfg), cfg))
    wuber_assets = os.path.join(bs.SITE, "assets")
    bs.SITE = OWN
    needs = {"remove-my-name/": "driver_list", "helper/": "helper_version"}   # pages that wait for a value in site.json
    own = [m for m in bs.load_pages() if cfg.get(needs.get(m["path"], "base_url"))]
    if cfg["helper_version"]:
        release = "https://github.com/gnummers/soulcab-helper/releases/%s/v" + cfg["helper_version"]
        cfg["helper_release"] = release % "tag"
        cfg["helper_zip"] = release % "download" + "/SoulcabHelper-%s.zip" % cfg["helper_version"]
        for m in own:
            if m["path"] == "helper/":
                m["body"] = re.sub(r"\{\{(helper_\w+)\}\}", lambda k: str(cfg.get(k.group(1), "")), m["body"])
    pages += own

    if os.path.isdir(out):
        shutil.rmtree(out)
    shutil.copytree(os.path.join(OWN, "assets"), os.path.join(out, "assets"))
    if not cfg.get("new_year"):
        for name in NEW_YEAR:
            os.remove(os.path.join(out, "assets", name))
    for name in ASSETS:
        src, dst = os.path.join(wuber_assets, name), os.path.join(out, "assets", name)
        (shutil.copytree if os.path.isdir(src) else shutil.copyfile)(src, dst)

    tpl = bs.only_if(bs.read(os.path.join(OWN, "templates", "base.html")), cfg)
    tpl = tpl.replace("{{driver_list_csp}}", " " + cfg["driver_list"] if cfg["driver_list"] else "")
    if cfg["driver_list"]:   # the removal form, and the file the Helper app reads to find the list
        js = bs.read(os.path.join(wuber_assets, "helper", "takeoff.js"))
        bs.write(os.path.join(out, "assets", "takeoff.js"), js.replace("https://helper.wuber.io", cfg["driver_list"]))
        bs.write(os.path.join(out, "assets", "helper", "settings.json"), json.dumps(
            {"v": 1, "service": cfg["driver_list"], "lists": cfg["driver_list"] + "/v1/list/"}, separators=(",", ":")) + "\n")
    urls = []
    for meta in pages:
        meta.setdefault("og_image_alt", "Soulcab: a purple soul shard in a taxi-check ring beside a lit cab sign")
        if meta["path"] == "404.html":
            bs.write(os.path.join(out, "404.html"), finish(bs.render(meta, cfg, tpl, root="/"), meta, cfg))
            continue
        bs.write(os.path.join(out, meta["path"], "index.html"), finish(bs.render(meta, cfg, tpl), meta, cfg))
        if not meta.get("from_wuber"):
            urls.append(base + meta["path"])
    bs.write(os.path.join(out, "sitemap.xml"), '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s\n</urlset>\n'
             % "\n".join("  <url><loc>%s</loc></url>" % u for u in sorted(urls)))
    bs.write(os.path.join(out, "robots.txt"), "User-agent: *\nAllow: /\n\nSitemap: %ssitemap.xml\n" % base)
    print("build-soulcab-site: %d pages -> %s" % (len(pages), out))

    if "--check" in argv:
        problems, n = bs.check(out, cfg)
        for folder, _, files in os.walk(out):
            for f in files:
                if f.endswith((".html", ".js", ".css")):
                    for hit in sorted(set(BANNED.findall(bs.read(os.path.join(folder, f))))):
                        problems.append("%s: %s must not be on the Soulcab site" % (os.path.relpath(os.path.join(folder, f), out), hit))
        for p in problems:
            print("  " + p)
        print("build-soulcab-site check: %d pages, %d problems" % (n, len(problems)))
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
