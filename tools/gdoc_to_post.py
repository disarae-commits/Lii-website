#!/usr/bin/env python3
"""Turns a Lady in Italy article Google Doc (Docs API JSON) into a post file.

    python3 tools/gdoc_to_post.py doc.json 2026-12-01            # writes content/posts/<slug>.html
    python3 tools/gdoc_to_post.py doc.json 2026-12-01 --images   # only prints the image list as JSON

The doc layout it expects (the "Article - LII - ..." docs):
  Meta title / Meta description / Focus keyword / Slug / Category / URL lines,
  then the H1, the intro, a one-cell table holding Key Takeaways and the cite line,
  the article, an "Image Prompts and Alt Text" section (Label. Prompt: ... Alt text: ...),
  and References.
Rules applied: no em or en dashes, cite year = publish year, FAQ questions stay H3,
the first image is the featured image, the rest go into the matching sections, and
every image carries its alt text. Image files are named from the alt text and are
expected at media/uploads/<year>/<month>/ (see tools/fetch_images.py).
"""
import json, re, html, sys, math, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATS = {'europe': 'europe', 'rome': 'rome', 'food': 'food', 'florence': 'florence', 'suncare': 'suncare',
        'travel hacks': 'travel-hacks', 'working while traveling': 'working-while-traveling',
        'midlife & reinvention': 'midlife-reinvention', 'midlife and reinvention': 'midlife-reinvention',
        'tuscany': 'tuscany-regione'}
STOP = set('a an the of in on at to for and or with by from is are it its as that this your you her she i my our their into over under near beside italy italian italians women woman things ways best how what when where'.split())

def load(path):
    d = json.load(open(path, encoding='utf-8')); d = d.get('content', d)
    return d['tabs'][0]['documentTab']['body']['content']
def ptext(p): return ''.join(e.get('textRun', {}).get('content', '') for e in p.get('elements', []))
def clean(s):
    s = s.replace('—', ', ').replace('–', ' to ').replace(' ', ' ')
    return re.sub(r'\s+,', ',', s)
def slugify(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')
def inline(p):
    out = []
    for e in p.get('elements', []):
        tr = e.get('textRun')
        if not tr: continue
        t = tr.get('content', '').replace('\x0b', '\n').rstrip('\n')
        if not t: continue
        st = tr.get('textStyle', {})
        h = html.escape(clean(t), quote=False).replace('\n', '<br>')
        url = (st.get('link') or {}).get('url')
        if st.get('bold'): h = f'<strong>{h}</strong>'
        if st.get('italic'): h = f'<em>{h}</em>'
        if url:
            url = re.sub(r'^https?://(www\.)?ladyinitaly\.com', '', url) or '/'
            if url.startswith('/'): ext = ''
            elif re.search(r'amazon\.|amzn\.to', url): ext = ' target="_blank" rel="nofollow sponsored noopener"'
            else: ext = ' target="_blank" rel="noopener"'
            h = f'<a href="{html.escape(url)}"{ext}>{h}</a>'
        out.append(h)
    s = ''.join(out)
    return re.sub(r'</strong><strong>|</em><em>', '', s).strip()

def parse(path):
    meta, blocks, images, notes, section = {}, [], [], [], 'meta'
    for el in load(path):
        if 'table' in el:
            rows = [[[x['paragraph'] for x in c['content'] if 'paragraph' in x] for c in r['tableCells']] for r in el['table']['tableRows']]
            if len(rows) == 1 and len(rows[0]) == 1 and any('Key Takeaways' in ptext(p) for p in rows[0][0]):
                kt = {'bullets': [], 'cite': ''}
                for p in rows[0][0]:
                    t = ptext(p).strip()
                    if not t or t == 'Key Takeaways': continue
                    if t.lower().startswith('how to cite'): kt['cite'] = clean(t)
                    else: kt['bullets'].append(inline(p))
                blocks.append(('kt', kt))
            else:
                blocks.append(('table', [['<br>'.join(x for x in (inline(p) for p in cell) if x) for cell in row] for row in rows]))
            continue
        if 'paragraph' not in el: continue
        p = el['paragraph']; st = p.get('paragraphStyle', {}).get('namedStyleType', ''); t = ptext(p).strip()
        if not t: continue
        if st == 'HEADING_1': meta['h1'] = clean(t); section = 'body'; continue
        if section == 'meta':
            m = re.match(r'(Meta title|Meta description|Focus keyword|Primary keyword|Supporting keywords?|Slug|Category|URL|Suggested URL)\s*:\s*(.*)', t, re.S)
            if m: meta[m.group(1).lower()] = clean(m.group(2).strip())
            else: notes.append(t)
            continue
        if st == 'HEADING_2' and re.match(r'image prompts', t, re.I): section = 'images'; continue
        if st == 'HEADING_2' and re.match(r'(references|sources)\b', t, re.I): section = 'refs'; blocks.append(('h2', 'References')); continue
        if section == 'images':
            if st.startswith('HEADING'): section = 'body'
            else:
                m = re.match(r'(.*?)\.?\s*Prompt:\s*(.*?)\s*Alt text:\s*(.*)', t.replace('\x0b', ' '), re.S)
                if m: images.append({'label': m.group(1).strip(), 'prompt': clean(m.group(2).strip()), 'alt': clean(m.group(3).strip()).rstrip('.')})
                continue
        if re.match(r'internal links used', t, re.I): notes.append(t); continue
        if st in ('HEADING_2', 'HEADING_3', 'HEADING_4'): blocks.append(('h' + st[-1], clean(t)))
        elif p.get('bullet'): blocks.append(('li', inline(p)))
        else: blocks.append(('p', inline(p)))
    return meta, blocks, images, notes

def image_names(meta, images, date):
    y, m = date[:4], date[5:7]; used = set(); slug = meta['slug']
    for i, im in enumerate(images):
        base = slugify(im['alt'])[:70].strip('-') or f'{slug}-{i}'
        if not base.startswith(slug.split('-')[0]): base = (slug + '-' + base)[:80].strip('-')
        n = base; k = 2
        while n in used: n = f'{base}-{k}'; k += 1
        used.add(n)
        im['file'] = f'/media/uploads/{y}/{m}/{n}.webp'; im['width'] = 1600 if i == 0 else 1024
    return images

def toks(s): return {w for w in re.findall(r'[a-z]+', s.lower()) if w not in STOP and len(w) > 2}

def place(blocks, imgs):
    """Returns {block index: [image,...]} : each inline image goes after the first paragraph of its best section."""
    heads = []
    for i, b in enumerate(blocks):
        if b[0] in ('h2', 'h3'):
            if re.search(r'frequently asked|^faq|references', b[1], re.I): break
            heads.append(i)
    secs = []
    for n, i in enumerate(heads):
        end = heads[n + 1] if n + 1 < len(heads) else len(blocks)
        text = blocks[i][1] + ' ' + ' '.join(re.sub('<[^>]+>', ' ', b[1]) for b in blocks[i + 1:end] if b[0] in ('p', 'li'))
        after = next((j for j in range(i + 1, end) if blocks[j][0] == 'p'), None)
        if after is not None: secs.append({'i': i, 'after': after, 'head': toks(blocks[i][1]), 'text': toks(text), 'used': False})
    out = {}
    pending = []
    for im in imgs:
        t = toks(im['label']) | toks(im['alt'])
        best, score = None, 0
        for s in secs:
            if s['used']: continue
            sc = 3 * len(toks(im['label']) & s['head']) + 2 * len(t & s['head']) + len(t & s['text'])
            if sc > score: best, score = s, sc
        if best and score >= 2: best['used'] = True; out.setdefault(best['after'], []).append(im)
        else: pending.append(im)
    free = [s for s in secs if not s['used']]
    for k, im in enumerate(pending):
        if not free: break
        s = free[min(len(free) - 1, round((k + 1) * len(free) / (len(pending) + 1)))]
        s['used'] = True; free = [x for x in free if not x['used']]
        out.setdefault(s['after'], []).append(im)
    return out

def figure(im):
    h = 576 if im['width'] == 1024 else round(im['width'] * 9 / 16)
    return f'<figure class="wp-block-image size-large"><img alt="{html.escape(im["alt"])}" decoding="async" height="{h}" loading="lazy" src="{im["file"]}" width="{im["width"]}"/></figure>'

def render(meta, blocks, images, date):
    year = date[:4]
    spots = place(blocks, images[1:])
    out, i, words = [], 0, 0
    while i < len(blocks):
        b = blocks[i]; kind = b[0]
        if kind == 'kt':
            cite = re.sub(r'(McAlister, D\.) \d{4}\.', rf'\1 {year}.', b[1]['cite'])
            cite = re.sub(r'^How to cite this article:\s*', '', cite)
            out.append('<div class="key-takeaways" style="border:2px solid #b5651d;background:#fdf6ec;border-radius:8px;padding:20px 24px;margin:24px 0;">\n<h2>Key Takeaways</h2>\n<ul>\n'
                       + '\n'.join(f'<li>{x}</li>' for x in b[1]['bullets']) + f'\n</ul>\n<p><em>How to cite this article:</em> {html.escape(cite, quote=False)}</p>\n</div>')
        elif kind == 'table':
            rows = b[1]
            out.append('<table>\n' + '\n'.join('<tr>' + ''.join(f'<{"th" if r == 0 else "td"}>{c}</{"th" if r == 0 else "td"}>' for c in row) + '</tr>' for r, row in enumerate(rows)) + '\n</table>')
        elif kind == 'li':
            j = i; items = []
            while j < len(blocks) and blocks[j][0] == 'li': items.append(blocks[j][1]); j += 1
            out.append('<ul>\n' + '\n'.join(f'<li>{x}</li>' for x in items) + '\n</ul>'); words += sum(len(x.split()) for x in items)
            i = j; continue
        elif kind in ('h2', 'h3', 'h4'):
            out.append(f'<{kind}>{html.escape(b[1], quote=False)}</{kind}>')
        else:
            out.append(f'<p>{b[1]}</p>'); words += len(re.sub('<[^>]+>', '', b[1]).split())
        for im in spots.get(i, []): out.append(figure(im))
        i += 1
    cat = CATS.get(meta.get('category', '').lower().strip())
    title = meta.get('h1') or meta['meta title']
    def q(s): return "'" + s.replace("'", "''") + "'"
    fm = ['---', f'title: {q(title)}', f'seo_title: {q(meta.get("meta title") or title)}', f'description: {q(meta.get("meta description", ""))}',
          f"date: '{date}T08:00:00Z'", f"modified: '{date}T08:00:00Z'", 'categories:', f'- {cat}',
          f'featured: {images[0]["file"]}', f'featured_alt: {q(images[0]["alt"])}', f'read_minutes: {max(1, math.ceil(words / 230))}', '---']
    problems = []
    if not cat: problems.append('unknown category: ' + meta.get('category', ''))
    if len(meta.get('meta title') or title) > 60: problems.append('SEO title over 60 characters')
    placed = sum(len(v) for v in spots.values())
    if placed != len(images) - 1: problems.append(f'only {placed} of {len(images) - 1} inline images placed')
    text = '\n'.join(fm) + '\n' + '\n'.join(out) + '\n'
    if re.search('[—–]', text): problems.append('dash left in text')
    return text, problems

if __name__ == '__main__':
    path, date = sys.argv[1], sys.argv[2]
    meta, blocks, images, notes = parse(path)
    images = image_names(meta, images, date)
    if '--images' in sys.argv:
        print(json.dumps({'slug': meta['slug'], 'images': images}, indent=1)); sys.exit()
    text, problems = render(meta, blocks, images, date)
    dest = ROOT / 'content/posts' / (meta['slug'] + '.html')
    dest.write_text(text, encoding='utf-8')
    print('wrote', dest.relative_to(ROOT), '| problems:', problems or 'none')
    for n in notes: print('  note in doc:', n[:300])
