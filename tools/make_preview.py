"""Copy dist/ to preview/ with every link made relative, so the site can be
browsed by double-clicking preview/index.html or from any web address."""
import re, shutil, os
from pathlib import Path
root = Path(__file__).resolve().parent.parent
src, out = root / 'dist', root / 'preview'
if out.exists():
    shutil.rmtree(out)
shutil.copytree(src, out)

def rel(prefix, url):
    path, frag = (url.split('#', 1) + [''])[:2]
    frag = '#' + frag if frag else ''
    if path == '/':
        path = '/index.html'
    elif path.endswith('/'):
        path += 'index.html'
    target = out / path.lstrip('/')
    if not target.exists() and not Path(str(target) + '.xml').exists():
        return prefix + path.lstrip('/') + frag  # leave as-is (redirect targets)
    return prefix + path.lstrip('/') + frag

for f in out.rglob('*.html'):
    depth = len(f.relative_to(out).parts) - 1
    prefix = '../' * depth or './'
    s = f.read_text(encoding='utf-8')
    s = re.sub(r'(href|src|poster)="(/(?!/)[^"]*)"', lambda m: f'{m.group(1)}="{rel(prefix, m.group(2))}"', s)
    s = re.sub(r'url\((["\']?)(/(?!/)[^)"\']*)\1\)', lambda m: f'url({prefix}{m.group(2).lstrip("/")})', s)
    s = s.replace('"#faq"', '"#faq"')
    f.write_text(s, encoding='utf-8')
for f in out.rglob('*.css'):
    depth = len(f.relative_to(out).parts) - 1
    prefix = '../' * depth
    s = f.read_text(encoding='utf-8')
    s = re.sub(r'url\((["\']?)(/(?!/)[^)"\']*)\1\)', lambda m: f'url({prefix}{m.group(2).lstrip("/")})', s)
    f.write_text(s, encoding='utf-8')
print('preview ready:', out / 'index.html')
