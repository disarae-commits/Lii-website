#!/usr/bin/env python3
"""Build ladyinitaly.com from content/ into dist/.

    python3 build.py            build what is live right now
    python3 build.py --all      also build posts scheduled for the future (preview)

A post is live once its `date` (UTC) has passed and it is not marked `draft: true`.
Rebuilding on a schedule (see .github/workflows/publish.yml) is what makes
scheduled posts appear on their date with nothing for anyone to click.
"""
import re, sys, json, shutil, html, math, datetime as dt
from pathlib import Path
from email.utils import format_datetime
import yaml
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'dist'
SITE = 'https://www.ladyinitaly.com'
NOW = dt.datetime.now(dt.timezone.utc)
SHOW_ALL = '--all' in sys.argv
PER_PAGE = 10
AUTHOR = {'name': 'Disa McAlister', 'avatar': '/media/uploads/2026/01/image.webp'}
e = lambda s: html.escape(str(s or ''), quote=True)


# ---------------------------------------------------------------- content
def read(path):
    raw = path.read_text(encoding='utf-8')
    m = re.match(r'---\n(.*?)\n---\n(.*)', raw, re.S)
    meta, body = (yaml.safe_load(m.group(1)), m.group(2)) if m else ({}, raw)
    meta['slug'] = path.stem
    meta['body'] = body
    return meta


def when(s):
    return dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))


CATS = yaml.safe_load((ROOT / 'content/categories.yml').read_text(encoding='utf-8'))
HOME = yaml.safe_load((ROOT / 'content/home.yml').read_text(encoding='utf-8'))
SETTINGS = yaml.safe_load((ROOT / 'content/site.yml').read_text(encoding='utf-8')) or {}
KOFI = (SETTINGS.get('kofi_url') or '').strip()
ALL_POSTS = [read(p) for p in sorted((ROOT / 'content/posts').glob('*.html'))]
for p in ALL_POSTS:
    p['dt'] = when(p['date'])
    p['url'] = f"/article/{p['slug']}/"
    p['live'] = not p.get('draft') and (p['dt'] <= NOW or SHOW_ALL)
POSTS = sorted([p for p in ALL_POSTS if p['live']], key=lambda p: p['dt'], reverse=True)
SCHEDULED = sorted([p for p in ALL_POSTS if not p['live']], key=lambda p: p['dt'])
PAGES = [read(p) for p in sorted((ROOT / 'content/pages').glob('*.html'))]
for c, v in CATS.items():
    v['slug'] = c
    v['url'] = f'/category/{c}/'
    v['posts'] = [p for p in POSTS if c in p.get('categories', [])]


# ---------------------------------------------------------------- shared chrome
NAV_L = [('home', 'Home', '/'), ('tips', 'Travel Tips', None, [('Working While Traveling', '/category/working-while-traveling/'), ('Travel hacks', '/category/travel-hacks/')])]
NAV_R = [('goodies', 'Goodies On The Go', '/travel-goodies/'), ('blog', 'Blog', '/blog/'),
         ('more', 'More', None, [('Italian Style Guide', '/italian-style-guide/')] + ([('Buy me a coffee', KOFI)] if KOFI else []))]


EXT = ' target="_blank" rel="noopener"'


def nav_list(items, cls, cur):
    out = [f'<ul class="nav {cls}">']
    for it in items:
        key, label, href = it[:3]
        c = ' class="cur"' if key == cur else ''
        if len(it) == 4:
            subs = ''.join(f'<li><a href="{h}"{EXT if h.startswith("http") else ""}>{e(t)}</a></li>' for t, h in it[3])
            out.append(f'<li class="has-sub{" cur" if key == cur else ""}"><a href="#" aria-haspopup="true">{label}</a><ul class="sub">{subs}</ul></li>')
        else:
            out.append(f'<li{c}><a href="{href}">{label}</a></li>')
    out.append('</ul>')
    return ''.join(out)


def bar(cur, logo):
    w, h = (199, 164) if 'white' in logo else (200, 193)
    return (nav_list(NAV_L, 'l', cur) +
            f'<a class="logo" href="/"><img src="{logo}" width="{w}" height="{h}" alt="Lady in Italy home"></a>' +
            nav_list(NAV_R, 'r', cur) +
            '<button class="menu-btn" type="button" data-open>Menu <span class="burger" aria-hidden="true"></span></button>')


def drawer():
    items = []
    for it in NAV_L + NAV_R:
        if len(it) == 4:
            subs = ''.join(f'<li><a href="{h}"{EXT if h.startswith("http") else ""}>{e(t)}</a></li>' for t, h in it[3])
            items.append(f'<li><a href="#">{it[1]}</a><ul>{subs}</ul></li>')
        else:
            items.append(f'<li><a href="{it[2]}">{it[1]}</a></li>')
    return ('<div class="shade" id="shade"></div><nav class="drawer" id="drawer" aria-label="Menu">'
            '<button class="x" type="button" data-close>Close ✕</button><ul>' + ''.join(items) + '</ul></nav>')


def footer():
    return '''<footer>
  <div class="wrap fcols">
    <div><a href="/"><img class="flogo" src="/media/img/logo-footer.webp" width="500" height="500" loading="lazy" alt="Lady in Italy logo"></a></div>
    <div><h4>Destinations</h4><ul><li><a href="/category/rome/">Rome</a></li><li><a href="/category/florence/">Florence</a></li><li><a href="/category/marche-region/">Marche Region</a></li></ul></div>
    <div><h4>Features</h4><ul><li><a href="/category/working-while-traveling/">Working While Traveling</a></li><li><a href="/category/travel-hacks/">Travel hacks</a></li>{support}</ul></div>
  </div>
</footer>'''.format(support=f'<li><a href="{KOFI}"{EXT}>Buy me a coffee</a></li>' if KOFI else '')


def page(*, path, title, desc, body, cur='', header='over', canonical=None, og_image=None, og_alt='',
         og_type='website', schema=None, extra_head='', body_class='', noindex=False):
    canonical = canonical or SITE + path
    og = og_image or '/media/hero/poster.webp'
    head_schema = ''.join(f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in (schema or []))
    robots = 'noindex, follow' if noindex else 'index, follow, max-snippet:-1, max-video-preview:-1, max-image-preview:large'
    hdr_cls = 'hdr solid' if header == 'solid' else 'hdr'
    logo_top = '/media/img/logo-black.webp' if header == 'solid' else '/media/img/logo-white.webp'
    doc = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{canonical}">
<meta property="og:locale" content="en_US"><meta property="og:site_name" content="Lady in Italy">
<meta property="og:type" content="{og_type}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canonical}"><meta property="og:image" content="{SITE}{og}"><meta property="og:image:alt" content="{e(og_alt)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/media/img/favicon-32.png" sizes="32x32"><link rel="apple-touch-icon" href="/media/img/favicon-32.png">
<!-- Google Analytics + Tag Manager, same IDs the WordPress site used (Site Kit) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=GT-55JLBPP3"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag("js",new Date());gtag("config","GT-55JLBPP3");
(function(w,d,s,l,i){{w[l]=w[l]||[];w[l].push({{'gtm.start':new Date().getTime(),event:'gtm.js'}});var f=d.getElementsByTagName(s)[0],j=d.createElement(s);j.async=true;j.src='https://www.googletagmanager.com/gtm.js?id='+i;f.parentNode.insertBefore(j,f);}})(window,document,'script','dataLayer','GTM-N3DLGMXH');</script>
<link rel="alternate" type="application/rss+xml" title="Lady in Italy" href="/feed.xml">
<link rel="stylesheet" href="/fonts/fonts.css">
<link rel="stylesheet" href="/assets/site.css">
{extra_head}{head_schema}
</head>
<body class="{body_class}">
<noscript><iframe src="https://www.googletagmanager.com/ns.html?id=GTM-N3DLGMXH" height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>
<header class="{hdr_cls}" id="top"><div class="bar">{bar(cur, logo_top)}</div></header>
<div class="sticky" id="sticky" inert><div class="bar">{bar(cur, '/media/img/logo-black.webp')}</div></div>
{body}
{footer()}
{drawer()}
<script src="/assets/site.js" defer></script>
</body>
</html>
'''
    dest = OUT / path.lstrip('/') / 'index.html' if path.endswith('/') else OUT / path.lstrip('/')
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(doc, encoding='utf-8')
    return dest


ORG = {'@type': 'Organization', '@id': SITE + '/#org', 'name': 'Lady in Italy', 'url': SITE + '/',
       'logo': SITE + '/media/img/logo-black.webp'}
PERSON = {'@type': 'Person', '@id': SITE + '/#disa', 'name': 'Disa McAlister', 'url': SITE + '/'}


def crumbs_schema(items):
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList',
            'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': SITE + u} for i, (n, u) in enumerate(items)]}


# ---------------------------------------------------------------- post helpers
def slugify(t):
    t = re.sub(r'[^\w\s-]', '', t.lower()).strip()
    return re.sub(r'[\s_-]+', '-', t)[:70]


def prep_article(body):
    """Give every h2/h3 an id, build the table of contents and pull FAQs for schema."""
    soup = BeautifulSoup(body, 'html.parser')
    seen, toc = set(), []
    for h in soup.find_all(['h2', 'h3']):
        text = h.get_text(' ', strip=True)
        if not text:
            continue
        hid = h.get('id') or slugify(text) or 'section'
        base, n = hid, 2
        while hid in seen:
            hid = f'{base}-{n}'; n += 1
        seen.add(hid)
        h['id'] = hid
        toc.append((h.name, text, hid))
    faqs = []
    # Gutenberg-style FAQ: an h2 "Frequently Asked Questions" followed by h3 + answers
    for h2 in soup.find_all('h2'):
        if 'frequently asked' in h2.get_text().lower() or h2.get_text(strip=True).lower() in ('faq', 'faqs'):
            q, a = None, []
            for sib in h2.find_next_siblings():
                if sib.name == 'h2':
                    break
                if sib.name == 'h3':
                    if q and a: faqs.append((q, ' '.join(a)))
                    q, a = sib.get_text(' ', strip=True), []
                elif q and sib.name in ('p', 'ul', 'ol'):
                    a.append(sib.get_text(' ', strip=True))
            if q and a: faqs.append((q, ' '.join(a)))
    # Elementor accordions
    for item in soup.select('.e-n-accordion-item'):
        t = item.select_one('.e-n-accordion-item-title-text')
        body_el = item.select_one('[role=region]') or item.find('div', recursive=False)
        if t and body_el:
            faqs.append((t.get_text(' ', strip=True), body_el.get_text(' ', strip=True)))
    words = len(soup.get_text(' ').split())
    return str(soup), toc, faqs, words


def toc_html(toc):
    out, open_sub = ['<ol>'], False
    for i, (lvl, text, hid) in enumerate(toc):
        if lvl == 'h3' and not open_sub and i > 0:
            out[-1] = out[-1][:-5]  # reopen previous li
            out.append('<ol>'); open_sub = True
        elif lvl == 'h2' and open_sub:
            out.append('</ol></li>'); open_sub = False
        out.append(f'<li><a href="#{hid}">{e(text)}</a></li>')
    if open_sub:
        out.append('</ol></li>')
    out.append('</ol>')
    return ''.join(out)


def nice_date(d):
    return d.strftime('%b %-d, %Y')


def pills(p):
    return ''.join(f'<a class="pill" style="background:{CATS[c]["color"]}" href="{CATS[c]["url"]}">{e(CATS[c]["name"])}</a>'
                   for c in p.get('categories', []) if c in CATS)


def card(p, eager=False):
    img = p.get('card') or p.get('featured')
    lazy = '' if eager else ' loading="lazy"'
    return (f'<article class="card"><img src="{img}" alt="{e(p.get("featured_alt"))}"{lazy} decoding="async">'
            f'<div class="in"><div class="pills">{pills(p)}</div>'
            f'<h2><a href="{p["url"]}">{e(p["title"])}</a></h2>'
            f'<time datetime="{p["dt"].isoformat()}" data-rel>{nice_date(p["dt"])}</time></div></article>')


def pager(base, n, total):
    if total <= 1:
        return ''
    u = lambda k: base if k == 1 else f'{base}page/{k}/'
    out = ['<nav class="pager" aria-label="Pages">']
    if n > 1:
        out.append(f'<a class="prev" href="{u(n - 1)}" rel="prev">Previous</a>')
    for k in range(1, total + 1):
        out.append(f'<span aria-current="page">{k}</span>' if k == n else f'<a href="{u(k)}">{k}</a>')
    if n < total:
        out.append(f'<a class="next" href="{u(n + 1)}" rel="next">Next</a>')
    out.append('</nav>')
    return ''.join(out)


HOUSE = '<svg viewBox="0 0 576 512" aria-hidden="true"><path d="M575.8 255.5c0 18-15 32.1-32 32.1h-32l.7 160.2c0 2.7-.2 5.4-.5 8.1V472c0 22.1-17.9 40-40 40H456c-1.1 0-2.2 0-3.3-.1c-1.4.1-2.8.1-4.2.1H416 392c-22.1 0-40-17.9-40-40V448 384c0-17.7-14.3-32-32-32H256c-17.7 0-32 14.3-32 32v64 24c0 22.1-17.9 40-40 40H160 128.1c-1.5 0-3-.1-4.5-.2c-1.2.1-2.4.2-3.6.2H104c-22.1 0-40-17.9-40-40V360c0-.9 0-1.9.1-2.8V287.6H32c-18 0-32-14-32-32.1c0-9 3-17 10-24L266.4 8c7-7 15-8 22-8s15 2 21 7L564.8 231.5c8 7 12 15 11 24z"/></svg>'
CAL = '<svg viewBox="0 0 448 512" aria-hidden="true"><path d="M128 0c17.7 0 32 14.3 32 32V64H288V32c0-17.7 14.3-32 32-32s32 14.3 32 32V64h48c26.5 0 48 21.5 48 48v48H0V112C0 85.5 21.5 64 48 64H96V32c0-17.7 14.3-32 32-32zM0 192H448V464c0 26.5-21.5 48-48 48H48c-26.5 0-48-21.5-48-48V192zm64 80v32c0 8.8 7.2 16 16 16h32c8.8 0 16-7.2 16-16V272c0-8.8-7.2-16-16-16H80c-8.8 0-16 7.2-16 16zm128 0v32c0 8.8 7.2 16 16 16h32c8.8 0 16-7.2 16-16V272c0-8.8-7.2-16-16-16H208c-8.8 0-16 7.2-16 16zm144-16c-8.8 0-16 7.2-16 16v32c0 8.8 7.2 16 16 16h32c8.8 0 16-7.2 16-16V272c0-8.8-7.2-16-16-16H336zM64 400v32c0 8.8 7.2 16 16 16h32c8.8 0 16-7.2 16-16V400c0-8.8-7.2-16-16-16H80c-8.8 0-16 7.2-16 16zm144-16c-8.8 0-16 7.2-16 16v32c0 8.8 7.2 16 16 16h32c8.8 0 16-7.2 16-16V400c0-8.8-7.2-16-16-16H208zm112 16v32c0 8.8 7.2 16 16 16h32c8.8 0 16-7.2 16-16V400c0-8.8-7.2-16-16-16H336c-8.8 0-16 7.2-16 16z"/></svg>'
CLOCK = '<svg viewBox="0 0 512 512" aria-hidden="true"><path d="M464 256A208 208 0 1 1 48 256a208 208 0 1 1 416 0zM0 256a256 256 0 1 0 512 0A256 256 0 1 0 0 256zM232 120V256c0 8 4 15.5 10.7 20l96 64c11 7.4 25.9 4.4 33.3-6.7s4.4-25.9-6.7-33.3L280 243.2V120c0-13.3-10.7-24-24-24s-24 10.7-24 24z"/></svg>'


def legacy_fix(body):
    """Elementor drew some things with JavaScript; draw them in the HTML instead."""
    soup = BeautifulSoup(body, 'html.parser')
    for el in soup.select('[data-settings*="background_video_link"]'):
        s = json.loads(el['data-settings'])
        src = s['background_video_link'].replace('\\/', '/')
        if src.startswith('/wp-content/uploads/'):
            src = src.replace('/wp-content/uploads/', '/media/uploads/')
        poster = src.rsplit('.', 1)[0] + '.webp'
        box = soup.new_tag('div', attrs={'class': 'elementor-background-video-container', 'aria-hidden': 'true'})
        vid = soup.new_tag('video', attrs={'class': 'elementor-background-video-hosted', 'autoplay': '', 'muted': '', 'loop': '',
                                            'playsinline': '', 'preload': 'metadata', 'poster': poster, 'src': src})
        box.append(vid)
        (el.select_one(':scope > .e-con-inner') or el).insert(0, box)
    return str(soup)


def legacy_head(css):
    if not css:
        return ''
    links = ['/assets/legacy/uploads__elementor__css__post-931.css'] + css
    return '<link rel="stylesheet" href="/fonts/roboto.css">' + ''.join(f'<link rel="stylesheet" href="{h}">' for h in links)


# ---------------------------------------------------------------- builders
def build_article(p):
    body, toc, faqs, words = prep_article(p['body'])
    minutes = p.get('read_minutes') or max(1, math.ceil(words / 230))
    legacy = p.get('legacy_css')
    if legacy:
        body = legacy_fix(body)
    feat = p.get('featured')
    schema = [{
        '@context': 'https://schema.org', '@type': 'BlogPosting', 'headline': p['title'],
        'description': p.get('description'), 'image': SITE + feat if feat else None,
        'datePublished': p['dt'].isoformat(), 'dateModified': max(when(p.get('modified', p['date'])), p['dt']).isoformat(),
        'author': PERSON, 'publisher': ORG, 'mainEntityOfPage': SITE + p['url'],
        'articleSection': [CATS[c]['name'] for c in p.get('categories', []) if c in CATS], 'wordCount': words,
    }, crumbs_schema([('Home', '/'), ('Resources', '/blog/'), (p['title'], p['url'])])]
    if faqs:
        schema.append({'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
            {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in faqs]})
    hero = (f'<img class="hero-img" src="{feat}" alt="{e(p.get("featured_alt"))}" fetchpriority="high">' if feat else '')
    main = f'''<main class="art{' legacy' if legacy else ''}">
  <aside><details class="toc" open><summary>Table of Contents</summary>{toc_html(toc)}</details></aside>
  <article>
    {hero}
    <nav class="crumbs" aria-label="Breadcrumb"><a href="/" aria-label="Home">{HOUSE}</a><span class="sep"></span><a href="/blog/">Resources</a><span class="sep"></span><span>{e(p['title'])}</span></nav>
    <h1>{e(p['title'])}</h1>
    <div class="byline"><span class="who"><img src="{AUTHOR['avatar']}" alt="Picture of Disa McAlister" width="40" height="40">Disa McAlister</span>
      <span>{CAL}<time datetime="{p['dt'].isoformat()}" data-rel>{nice_date(p['dt'])}</time></span>
      <span>{CLOCK}{minutes} min read</span></div>
    <div class="elementor-widget-theme-post-content">
{body}
    </div>
  </article>
</main>'''
    page(path=p['url'], title=p.get('seo_title') or p['title'], desc=p.get('description'), body=main, cur='',
         header='solid', og_image=feat, og_alt=p.get('featured_alt'), og_type='article', schema=schema,
         extra_head=legacy_head(legacy) + f'<meta property="article:published_time" content="{p["dt"].isoformat()}">',
         body_class='elementor-kit-931' if legacy else '')


def build_page(pg):
    path = f"/{pg['slug']}/"
    legacy = pg.get('legacy_css')
    body = legacy_fix(pg['body']) if legacy else pg['body']
    if pg.get('layout') == 'elementor':
        main = f'<main class="elementor-page">{body}</main>'
        # Elementor landing pages draw their own hero, so the header sits on top of it
    else:
        has = bool(pg.get('cover'))
        img = f'<img src="{pg["cover"]}" alt="{e(pg.get("cover_alt"))}" fetchpriority="high">' if has else ''
        main = (f'<main><section class="cover{" has-media" if has else ""}">{img}<div class="txt"><h1>{e(pg["title"])}</h1></div></section>'
                f'<div class="page-body">{body}</div></main>')
    cur = {'travel-goodies': 'goodies', 'italian-style-guide': 'more'}.get(pg['slug'], '')
    schema = [{'@context': 'https://schema.org', '@type': 'WebPage', 'name': pg['title'], 'description': pg.get('description'),
               'url': SITE + path, 'publisher': ORG}]
    page(path=path, title=pg.get('seo_title') or pg['title'], desc=pg.get('description'), body=main, cur=cur,
         og_image=pg.get('cover') or None, og_alt=pg.get('cover_alt'), schema=schema, extra_head=legacy_head(legacy),
         body_class='elementor-kit-931' if legacy else '', noindex=pg.get('noindex', False))


def build_lists():
    total = max(1, math.ceil(len(POSTS) / PER_PAGE))
    for n in range(1, total + 1):
        chunk = POSTS[(n - 1) * PER_PAGE:n * PER_PAGE]
        path = '/blog/' if n == 1 else f'/blog/page/{n}/'
        main = (f'<main class="wrap"><h1 class="list-title">Blog</h1><div class="grid">'
                + ''.join(card(p, i < 2) for i, p in enumerate(chunk)) + '</div>' + pager('/blog/', n, total) + '</main>')
        page(path=path, title='Blog' + (f' (page {n})' if n > 1 else ''),
             desc='Explore Italy travel stories, local guides, and practical tips from a woman of a certain age traveling Italy safely and comfortably.',
             body=main, cur='blog', header='solid')
    for c in CATS.values():
        ps = c['posts']
        total = max(1, math.ceil(len(ps) / PER_PAGE))
        for n in range(1, total + 1):
            chunk = ps[(n - 1) * PER_PAGE:n * PER_PAGE]
            path = c['url'] if n == 1 else f"{c['url']}page/{n}/"
            has = bool(c.get('cover'))
            img = f'<img src="{c["cover"]}" alt="{e(c.get("cover_alt"))}" fetchpriority="high">' if has else ''
            count = f'{len(ps)} article' + ('' if len(ps) == 1 else 's')
            desc_p = f'<p>{e(c["description"])}</p>' if c.get('description') else ''
            main = (f'<main><section class="cover{" has-media" if has else ""}">{img}<div class="txt"><h1>{e(c["name"])}</h1>'
                    f'<span class="meta">{count}</span>{desc_p}</div></section>'
                    f'<div class="wrap"><div class="grid">' + ''.join(card(p) for p in chunk) + '</div>'
                    + pager(c['url'], n, total) + '</div></main>')
            page(path=path, title=c['name'] + (f' (page {n})' if n > 1 else ''),
                 desc=c.get('seo_description') or c.get('description') or f"{c['name']} articles from Lady in Italy.",
                 body=main, og_image=c.get('cover') or None, og_alt=c.get('cover_alt'), noindex=not ps)


def build_home():
    h = HOME
    nums = ''.join(f'<li><b data-to="{n["n"]}"{" data-suffix=%s" % chr(34) + n["suffix"] + chr(34) if n.get("suffix") else ""}>{n["n"]}{n.get("suffix", "")}</b><span>{e(n["label"])}</span></li>' for n in h['numbers'])
    cats = ''
    for fc in h['featured_categories']:
        c = CATS[fc['slug']]
        k = len(c['posts'])
        cats += (f'<a class="cat" href="{c["url"]}"><img src="{fc["image"]}" width="380" height="507" loading="lazy" alt="{e(fc["alt"])}">'
                 f'<div class="lab"><h3>{e(c["name"])}</h3><small>{k} article{"" if k == 1 else "s"}</small></div></a>')
    faq = ''.join(f'<details{" open" if i == 0 else ""}><summary><h3>{e(f["q"])}</h3></summary><div class="ans"><p>{e(f["a"])}</p></div></details>'
                  for i, f in enumerate(h['faq']))
    about = ''.join(f'<p>{e(t)}</p>' for t in h['about'])
    main = f'''<main>
  <section class="cover home-cover has-media" aria-labelledby="hero-title">
    <video autoplay muted loop playsinline preload="metadata" poster="/media/hero/poster.webp" aria-hidden="true">
      <source src="/media/hero/hero-720.mp4" type="video/mp4" media="(max-width: 800px)">
      <source src="/media/hero/hero-1080.webm" type="video/webm">
      <source src="/media/hero/hero-1080.mp4" type="video/mp4">
    </video>
    <div class="txt"><h1 id="hero-title">{e(h['hero_title'])}</h1><p>{e(h['hero_subtitle'])}</p></div>
  </section>
  <section class="wrap sec" aria-labelledby="about-title">
    <h2 class="sec-title" id="about-title">About Me</h2>
    <div class="about">
      <img src="{h['about_image']}" width="585" height="390" alt="{e(h['about_alt'])}">
      <div class="copy">{about}<a class="btn" href="{h['about_button']['href']}">{e(h['about_button']['text'])}</a></div>
    </div>
    <ul class="nums" aria-label="Trip numbers so far">{nums}</ul>
    <div class="cats">{cats}</div>
  </section>
  <section class="wrap sec" aria-labelledby="faq-title">
    <h2 class="sec-title" id="faq-title">FAQ</h2>
    <div class="faq" id="faq">{faq}</div>
  </section>
</main>'''
    schema = [{'@context': 'https://schema.org', '@type': 'WebSite', 'name': 'Lady in Italy', 'url': SITE + '/', 'publisher': ORG},
              {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
                  {'@type': 'Question', 'name': f['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': f['a']}} for f in h['faq']]}]
    page(path='/', title=h['title'], desc=h['description'], body=main, cur='home', schema=schema,
         extra_head='<link rel="preload" as="image" href="/media/hero/poster.webp">')


def build_404():
    latest = ''.join(card(p) for p in POSTS[:4])
    main = (f'<main class="wrap"><div class="nf"><h1>That page wandered off</h1><p>It may have moved when the site was rebuilt. '
            f'Try the <a style="color:var(--red)" href="/blog/">blog</a> or the newest articles below.</p></div><div class="grid">{latest}</div></main>')
    page(path='/404.html', title='Page not found', desc='This page could not be found.', body=main, header='solid', noindex=True)


def build_feeds():
    items = ''.join(f'''<item><title>{e(p["title"])}</title><link>{SITE}{p["url"]}</link><guid>{SITE}{p["url"]}</guid>
<pubDate>{format_datetime(p["dt"])}</pubDate><description>{e(p.get("description"))}</description></item>''' for p in POSTS[:20])
    (OUT / 'feed.xml').write_text(f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>Lady in Italy</title><link>{SITE}/</link>
<description>Safe and moderately comfortable travel in Italy, and midlife reinvention.</description><language>en-us</language>
<lastBuildDate>{format_datetime(NOW)}</lastBuildDate>{items}</channel></rss>''', encoding='utf-8')

    def smap(name, rows):
        body = ''.join(f'<url><loc>{SITE}{u}</loc><lastmod>{m}</lastmod></url>' for u, m in rows)
        (OUT / name).write_text(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>', encoding='utf-8')
    latest = POSTS[0]['dt'].date().isoformat() if POSTS else NOW.date().isoformat()
    smap('post-sitemap.xml', [('/blog/', latest)] + [(p['url'], max(when(p.get('modified', p['date'])), p['dt']).date().isoformat()) for p in POSTS])
    smap('page-sitemap.xml', [('/', latest)] + [(f"/{pg['slug']}/", when(pg.get('modified', '2026-01-01T00:00:00Z')).date().isoformat())
                                                 for pg in PAGES if not pg.get('noindex')])
    smap('category-sitemap.xml', [(c['url'], c['posts'][0]['dt'].date().isoformat()) for c in CATS.values() if c['posts']])
    idx = ''.join(f'<sitemap><loc>{SITE}/{n}</loc><lastmod>{latest}</lastmod></sitemap>' for n in ('post-sitemap.xml', 'page-sitemap.xml', 'category-sitemap.xml'))
    xml = f'<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{idx}</sitemapindex>'
    (OUT / 'sitemap_index.xml').write_text(xml, encoding='utf-8')
    (OUT / 'sitemap.xml').write_text(xml, encoding='utf-8')
    (OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap_index.xml\n', encoding='utf-8')


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for d in ('assets', 'fonts', 'media'):
        shutil.copytree(ROOT / d, OUT / d)
    for f in ('_redirects', '_headers'):
        if (ROOT / f).exists():
            shutil.copy(ROOT / f, OUT / f)
    build_home()
    for p in POSTS:
        build_article(p)
    for pg in PAGES:
        build_page(pg)
    build_lists()
    build_404()
    build_feeds()
    print(f'Built {len(POSTS)} live posts, {len(PAGES)} pages, {len(CATS)} categories into dist/')
    if SCHEDULED:
        print('Scheduled (not public yet):')
        for p in SCHEDULED:
            print(f"  {p['dt']:%Y-%m-%d %H:%M} UTC  {p['slug']}{'  (draft)' if p.get('draft') else ''}")


if __name__ == '__main__':
    main()
