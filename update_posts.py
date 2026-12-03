#!/usr/bin/env python3
"""Write the newest posts of the blog feed into README.md, between the two markers."""

import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED = "https://bablick.de/feed/"
LINK_PREFIX = "https://bablick.de/"
MAX_POSTS = 5
SKIP_CATEGORIES = {"Kitchen"}
START, END = "<!-- BLOG-POSTS:START -->", "<!-- BLOG-POSTS:END -->"


def posts(feed_xml):
    """Return the newest posts of the feed as Markdown list lines."""
    lines = []
    for item in ET.fromstring(feed_xml).iter("item"):
        if SKIP_CATEGORIES & {c.text for c in item.findall("category")}:
            continue
        title = " ".join((item.findtext("title") or "").split())
        link = (item.findtext("link") or "").strip()
        if not title or not link.startswith(LINK_PREFIX):
            continue
        title = re.sub(r"([\\\[\]<>*_`])", r"\\\1", title)
        date = parsedate_to_datetime(item.findtext("pubDate")).date().isoformat()
        lines.append(f"- {date} — [{title}]({link})")
    return lines[:MAX_POSTS]


def main():
    """Update README.md. Leave it alone and fail when the feed gives no posts."""
    request = urllib.request.Request(FEED, headers={"User-Agent": "profile-readme-updater"})
    with urllib.request.urlopen(request, timeout=30) as response:
        lines = posts(response.read())
    if not lines:
        sys.exit("no posts in the feed, README.md left unchanged")
    with open("README.md", encoding="utf-8") as f:
        readme = f.read()
    if START not in readme or END not in readme:
        sys.exit("markers not found in README.md")
    head, rest = readme.split(START, 1)
    tail = rest.split(END, 1)[1]
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(head + START + "\n" + "\n".join(lines) + "\n" + END + tail)


if __name__ == "__main__":
    main()
