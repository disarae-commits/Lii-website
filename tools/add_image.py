"""Convert images for an article to WebP and put them where the site expects them.

    python3 tools/add_image.py path/to/photo.jpg [more.jpg ...]

Each file lands in media/uploads/YYYY/MM/<name>.webp (this month), max 1600px wide,
and the script prints the path to use in the article's <img src="...">.
"""
import sys, datetime as dt
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent.parent
now = dt.date.today()
dest = root / 'media' / 'uploads' / f'{now:%Y}' / f'{now:%m}'
dest.mkdir(parents=True, exist_ok=True)
for f in sys.argv[1:]:
    im = Image.open(f)
    im = im.convert('RGBA' if im.mode in ('P', 'LA', 'RGBA') else 'RGB')
    if im.width > 1600:
        im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
    out = dest / (Path(f).stem.lower().replace(' ', '-') + '.webp')
    im.save(out, 'WEBP', quality=80, method=5)
    print('/' + str(out.relative_to(root)))
