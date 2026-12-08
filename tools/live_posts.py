#!/usr/bin/env python3
"""Prints the slugs of every post that is live right now, one per line.

A post is live once its `date` (UTC) has passed and it is not `draft: true`,
the same rule build.py uses. The hourly GitHub Action saves this list in
`.live-posts`; when the list changes (a scheduled post has come due) the
Action commits the new list, and that commit makes Cloudflare Pages rebuild
the site. Uses only the Python standard library.
"""
import re, datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOW = dt.datetime.now(dt.timezone.utc)

for path in sorted((ROOT / 'content/posts').glob('*.html')):
    m = re.match(r'---\n(.*?)\n---\n', path.read_text(encoding='utf-8'), re.S)
    if not m:
        continue
    head = m.group(1)
    if re.search(r'^draft:\s*true\s*$', head, re.M | re.I):
        continue
    d = re.search(r'''^date:\s*['"]?([^'"\n]+)['"]?\s*$''', head, re.M)
    if not d:
        continue
    when = dt.datetime.fromisoformat(d.group(1).strip().replace('Z', '+00:00'))
    if when.tzinfo is None:
        when = when.replace(tzinfo=dt.timezone.utc)
    if when <= NOW:
        print(path.stem)
