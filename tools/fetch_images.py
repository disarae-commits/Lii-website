#!/usr/bin/env python3
"""Downloads the images listed in tools/image-queue.json into media/uploads/.

Each entry: {"url": "...", "dest": "media/uploads/2026/12/name.webp", "width": 1024}
Run by .github/workflows/fetch-images.yml whenever the queue file changes.
Images are resized to the given width and saved as WebP. Files that already
exist are left alone. Only the Higgsfield image host is allowed.
"""
import io, json, sys, urllib.request
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = ('https://d8j0ntlcm91z4.cloudfront.net/',)
queue = json.loads((ROOT / 'tools/image-queue.json').read_text(encoding='utf-8'))
made = failed = 0
for item in queue:
    dest = ROOT / item['dest']
    if dest.exists():
        continue
    url = item['url']
    if not url.startswith(ALLOWED) or '..' in item['dest'] or not item['dest'].startswith('media/uploads/'):
        print('SKIPPED (not allowed):', item['dest']); failed += 1; continue
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (ladyinitaly image fetch)'})
        data = urllib.request.urlopen(req, timeout=60).read()
        im = Image.open(io.BytesIO(data)).convert('RGB')
        w = int(item.get('width', 1024))
        if im.width > w:
            im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        dest.parent.mkdir(parents=True, exist_ok=True)
        im.save(dest, 'WEBP', quality=82, method=6)
        print('saved', item['dest'], im.size); made += 1
    except Exception as e:
        print('FAILED', item['dest'], e); failed += 1
print(f'{made} saved, {failed} failed')
sys.exit(1 if failed and not made else 0)
