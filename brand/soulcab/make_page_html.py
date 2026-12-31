"""Turns the description in docs/curseforge-page.md into release/curseforge-page.html (plain tags the CurseForge editor keeps)."""
import html, os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def inline(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\[([^\]]+)\]\((https://[^)\s]+)\)", r'<a href="\2">\1</a>', s)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)


with open(os.path.join(ROOT, "docs/curseforge-page.md"), encoding="utf-8") as f:
    text = re.search(r"<!-- DESCRIPTION-START -->\n(.*?)<!-- DESCRIPTION-END -->", f.read(), re.S).group(1)
out = []
for block in re.split(r"\n\s*\n", text.strip()):
    lines = block.split("\n")
    if block == "---":
        out.append("<hr>")
    elif block.startswith("## "):
        out.append("<h2>%s</h2>" % inline(block[3:]))
    elif lines[0].startswith("- "):
        out.append("<ul>\n%s\n</ul>" % "\n".join("<li>%s</li>" % inline(x[2:]) for x in lines))
    elif re.match(r"\d+\. ", lines[0]):
        out.extend("<p>%s</p>" % inline(x) for x in lines)
    else:
        out.append("<p>%s</p>" % inline(" ".join(lines)))
with open(os.path.join(ROOT, "release/curseforge-page.html"), "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(out) + "\n")
