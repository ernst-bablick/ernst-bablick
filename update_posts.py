#!/usr/bin/env python3
"""Write the newest posts of the feeds into README.md, each between its two markers."""

import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

# marker name, site (the feed is below it, links must start with it), number of posts
FEEDS = [
    ("BLOG-POSTS", "https://bablick.de/", 5),
    ("HPC-GRIDWARE", "https://hpc-gridware.com/", 3),
]
SKIP_CATEGORIES = {"Kitchen"}
IMAGE_WIDTH = 96


def fetch(url):
    """Return the body of <url>."""
    request = urllib.request.Request(url, headers={"User-Agent": "profile-readme-updater"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def image(link, site):
    """Return the preview image (og:image) of an article as an HTML tag, "" if there is none."""
    try:
        page = fetch(link).decode("utf-8", "replace")
    except OSError:
        return ""
    match = re.search(r'<meta property="og:image" content="([^"<>|\s]+)"', page)
    if not match or not match.group(1).startswith(site):
        return ""
    return f'<a href="{link}"><img src="{match.group(1)}" width="{IMAGE_WIDTH}" alt=""></a>'


def posts(feed_xml, site, count):
    """Return the newest posts of the feed as rows of a Markdown table."""
    lines = []
    for item in ET.fromstring(feed_xml).iter("item"):
        if SKIP_CATEGORIES & {c.text for c in item.findall("category")}:
            continue
        title = " ".join((item.findtext("title") or "").split())
        link = (item.findtext("link") or "").strip()
        if not title or not link.startswith(site):
            continue
        title = re.sub(r"([\\\[\]<>*_`|])", r"\\\1", title)
        date = parsedate_to_datetime(item.findtext("pubDate")).date().isoformat()
        date = date.replace("-", "&#8209;")  # non-breaking hyphen: the date stays on one line
        lines.append(f"| {image(link, site)} | {date} | [{title}]({link}) |")
        if len(lines) == count:
            break
    return lines


def main():
    """Update README.md. Leave it alone and fail when a feed gives no posts."""
    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    for name, site, count in FEEDS:
        start, end = f"<!-- {name}:START -->", f"<!-- {name}:END -->"
        if start not in readme or end not in readme:
            sys.exit(f"{name}: markers not found in README.md")
        lines = posts(fetch(site + "feed/"), site, count)
        if not lines:
            sys.exit(f"{name}: no posts in the feed, README.md left unchanged")
        head, rest = readme.split(start, 1)
        tail = rest.split(end, 1)[1]
        readme = head + start + "\n" + "\n".join(["", "| | Date | Title |", "|:--|:--|:--|", *lines, ""]) + "\n" + end + tail
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme)


if __name__ == "__main__":
    main()
