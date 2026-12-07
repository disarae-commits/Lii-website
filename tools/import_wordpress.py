"""One-time import of ladyinitaly.com from WordPress into plain content files.

Reads the REST API dumps and live HTML captured in ~/wp, writes:
  content/posts/<slug>.html   front matter + article body
  content/pages/<slug>.html   front matter + page body
  content/categories.yml      category names, descriptions, cover images
  media/uploads/...           every image, converted to WebP
  assets/legacy/...           Elementor CSS for the few pages built in Elementor
"""
import json, re, os, sys, html, subprocess, hashlib, concurrent.futures as cf
from pathlib import Path
from urllib.parse import urlparse
from bs4 import BeautifulSoup
from PIL import Image
import yaml

WP = Path.home() / 'wp'
SITE = Path(__file__).resolve().parent.parent
ORIGIN = 'https://www.ladyinitaly.com'
UP = ORIGIN + '/wp-content/uploads/'
RAW = WP / 'raw-media'
RAW.mkdir(exist_ok=True)

posts = json.load(open(WP / 'posts.json'))
pages = json.load(open(WP / 'pages.json'))
cats = {c['id']: c for c in json.load(open(WP / 'categories.json'))}
meta = json.load(open(WP / 'meta.json'))

SKIP_PAGES = {'home', 'blog', 'styleguide', 'authors', 'faq'}  # home/blog are generated; styleguide/authors are theme demo leftovers
media_jobs = {}  # remote url -> local web path


def local_media(url):
    """Map a wp-content/uploads URL to /media/uploads/....webp and queue the download."""
    url = html.unescape(url.split('?')[0])
    if url.startswith('/wp-content/uploads/'):
        url = ORIGIN + url
    if not url.startswith(UP):
        return url
    rel = url[len(UP):]
    stem, ext = os.path.splitext(rel)
    out = '/media/uploads/' + (rel if ext.lower() in ('.svg', '.gif') else stem + '.webp')
    media_jobs[url] = out
    return out


def fix_links(soup):
    for a in soup.find_all('a', href=True):
        h = a['href']
        if h.startswith(ORIGIN):
            a['href'] = h[len(ORIGIN):] or '/'
        if a.get('target') == '_blank' and 'noopener' not in (a.get('rel') or []):
            a['rel'] = (a.get('rel') or []) + ['noopener']


def clean_body(raw, first_eager=False):
    soup = BeautifulSoup(raw, 'lxml')
    body = soup.body or soup
    for img in body.find_all('img'):
        src = img.get('data-src') or img.get('src')
        if src:
            img['src'] = local_media(src)
        for a in ('srcset', 'sizes', 'data-src', 'data-srcset', 'fetchpriority'):
            img.attrs.pop(a, None)
        img['loading'] = 'lazy'
        img['decoding'] = 'async'
        if not img.get('alt'):
            img['alt'] = ''
    for el in body.select('[style*="background-image"]'):
        el['style'] = re.sub(r'url\((["\']?)([^)"\']+)\1\)', lambda m: f'url({local_media(m.group(2))})', el['style'])
    for el in body.select('.elementor-invisible'):
        el['class'] = [c for c in el['class'] if c != 'elementor-invisible']
    for el in body.select('source[src]'):
        el['src'] = local_media(el['src'])
    fix_links(body)
    out = ''.join(str(c) for c in body.contents)
    return out.strip()


def front(d):
    return '---\n' + yaml.safe_dump(d, sort_keys=False, allow_unicode=True, width=1000) + '---\n'


def page_meta(key):
    return meta.get(key, {})


def elementor_css(key):
    keep = []
    for h in page_meta(key).get('css', []):
        h = h.split('?')[0]
        if re.search(r'post-(931|1571)\.css|google-fonts', h):
            continue  # global kit + old single-post template: replaced by the new templates
        keep.append('/assets/legacy/' + h.replace(ORIGIN + '/wp-content/', '').replace('/', '__'))
    return keep


# ---------- posts ----------
(SITE / 'content/posts').mkdir(parents=True, exist_ok=True)
missing_alt = []
for p in posts:
    key = 'article__' + p['slug']
    m = page_meta(key)
    title = html.unescape(p['title']['rendered'])
    body = clean_body(p['content']['rendered'])
    is_el = 'class="elementor' in p['content']['rendered']
    d = {
        'title': title,
        'seo_title': (m.get('title') or title).replace(' - Lady in Italy', ''),
        'description': m.get('desc') or '',
        'date': p['date_gmt'] + 'Z',
        'modified': p['modified_gmt'] + 'Z',
        'categories': [cats[c]['slug'] for c in p['categories']],
        'featured': local_media(m['feat']) if m.get('feat') else '',
        'featured_alt': m.get('feat_alt') or '',
        'read_minutes': int(m['rt']) if m.get('rt') else None,
    }
    if is_el:
        d['legacy_css'] = elementor_css(key)
    if not d['featured_alt']:
        missing_alt.append((p['slug'], 'featured'))
    for a in BeautifulSoup(body, 'lxml').find_all('img'):
        if not a.get('alt'):
            missing_alt.append((p['slug'], a.get('src')))
    (SITE / 'content/posts' / f"{p['slug']}.html").write_text(front(d) + body + '\n', encoding='utf-8')

# ---------- pages ----------
(SITE / 'content/pages').mkdir(parents=True, exist_ok=True)
for p in pages:
    if p['slug'] in SKIP_PAGES:
        continue
    key = p['slug']
    m = page_meta(key)
    title = html.unescape(p['title']['rendered'])
    is_el = p['template'] == 'elementor_header_footer' or 'class="elementor' in p['content']['rendered']
    d = {
        'title': title,
        'seo_title': (m.get('title') or title).replace(' - Lady in Italy', '').replace(' | Lady in Italy', ''),
        'description': m.get('desc') or '',
        'layout': 'elementor' if p['template'] == 'elementor_header_footer' else 'page',
        'cover': local_media(m['feat']) if m.get('feat') else '',
        'cover_alt': m.get('feat_alt') or '',
        'modified': p['modified_gmt'] + 'Z',
    }
    if is_el:
        d['legacy_css'] = elementor_css(key)
    if m.get('robots') and 'noindex' in m['robots']:
        d['noindex'] = True
    (SITE / 'content/pages' / f"{p['slug']}.html").write_text(front(d) + clean_body(p['content']['rendered']) + '\n', encoding='utf-8')

# ---------- categories ----------
catout = {}
for c in cats.values():
    if c['count'] == 0:
        continue
    t = (WP / 'live' / f"category__{c['slug']}.html").read_text(encoding='utf-8')
    i = t.find('class="trawell-cover')
    seg = t[i:i + 1500]
    img = re.findall(r'src="([^"]+)"', seg)
    alt = re.findall(r'alt="([^"]*)"', seg)
    m = page_meta('category__' + c['slug'])
    catout[c['slug']] = {
        'name': html.unescape(c['name']),
        'description': html.unescape(c['description']),
        'seo_description': m.get('desc') or '',
        'color': '#7cb342' if c['slug'] == 'europe' else '#9e2b25',
        'cover': local_media(img[0]) if img else '',
        'cover_alt': html.unescape(alt[0]) if (img and alt) else '',
    }
(SITE / 'content/categories.yml').write_text(yaml.safe_dump(catout, sort_keys=False, allow_unicode=True, width=1000), encoding='utf-8')

# author avatar
local_media(ORIGIN + '/wp-content/uploads/2026/01/image.jpg')

# ---------- legacy Elementor CSS (rewrite asset urls) ----------
leg = SITE / 'assets/legacy'
leg.mkdir(parents=True, exist_ok=True)
for f in (WP / 'css').iterdir():
    name = f.name
    if re.search(r'post-(931|1571)\.css|google-fonts', name):
        continue
    css = f.read_text(encoding='utf-8')
    base = ORIGIN + '/wp-content/' + name.replace('__', '/').rsplit('/', 1)[0] + '/'

    def rew(mm):
        u = mm.group(2)
        if u.startswith('data:') or u.startswith('#'):
            return mm.group(0)
        if not u.startswith('http'):
            u = re.sub(r'/[^/]+/\.\./', '/', base + u)
            while '/../' in u:
                u = re.sub(r'/[^/]+/\.\./', '/', u, count=1)
        if UP in u:
            return f'url({local_media(u)})'
        # fonts/icons shipped with plugins
        u = u.split('?')[0].split('#')[0]
        rel = u.replace(ORIGIN + '/wp-content/', '')
        dest = leg / 'files' / rel
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(['curl', '-sS', '-m', '40', '-o', str(dest), u])
        return f'url(/assets/legacy/files/{rel})'
    css = re.sub(r'url\((["\']?)([^)"\']+)\1\)', rew, css)
    (leg / name).write_text(css, encoding='utf-8')


# ---------- media download + convert ----------
def fetch(item):
    url, out = item
    dest = SITE / out.lstrip('/')
    if dest.exists():
        return out, 'cached'
    raw = RAW / hashlib.md5(url.encode()).hexdigest()
    if not raw.exists():
        r = subprocess.run(['curl', '-sS', '-f', '-m', '60', '-o', str(raw), url])
        if r.returncode:
            return out, 'FAILED ' + url
    dest.parent.mkdir(parents=True, exist_ok=True)
    if out.endswith('.webp'):
        im = Image.open(raw)
        if im.mode in ('P', 'LA'):
            im = im.convert('RGBA')
        elif im.mode not in ('RGB', 'RGBA'):
            im = im.convert('RGB')
        if im.width > 1600:
            im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
        im.save(dest, 'WEBP', quality=80, method=5)
    else:
        dest.write_bytes(raw.read_bytes())
    return out, 'ok'


with cf.ThreadPoolExecutor(8) as ex:
    res = list(ex.map(fetch, media_jobs.items()))
fails = [r for r in res if r[1].startswith('FAILED')]
print(f'posts {len(posts)}  pages {len([p for p in pages if p["slug"] not in SKIP_PAGES])}  categories {len(catout)}  media {len(res)}  failed {len(fails)}')
for f in fails:
    print(' ', f)
json.dump(missing_alt, open(WP / 'missing_alt.json', 'w'), indent=1)
print('images missing alt:', len(missing_alt))
