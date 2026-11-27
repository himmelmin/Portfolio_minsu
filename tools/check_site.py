"""Check local links and basic document structure for the static portfolio."""

from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
PAGES = sorted(ROOT.glob('*.html'))


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.duplicates = set()
        self.refs = []
        self.images_without_alt = []

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if 'id' in data:
            (self.duplicates if data['id'] in self.ids else self.ids).add(data['id'])
        for attr in ('href', 'src', 'poster'):
            if data.get(attr):
                self.refs.append(data[attr])
        if tag == 'img' and 'alt' not in data:
            self.images_without_alt.append(data.get('src', '(unknown)'))


parsed = {}
issues = []
for page in PAGES:
    parser = PageParser()
    parser.feed(page.read_text(encoding='utf-8'))
    parsed[page.resolve()] = parser
    for item in parser.duplicates:
        issues.append(f'{page.name}: duplicate id #{item}')
    for item in parser.images_without_alt:
        issues.append(f'{page.name}: image missing alt: {item}')

for page, parser in parsed.items():
    for ref in parser.refs:
        url = urlsplit(ref)
        if url.scheme or url.netloc or ref.startswith(('mailto:', 'tel:')):
            continue
        target = (page.parent / unquote(url.path)).resolve() if url.path else page
        if target.is_dir():
            target /= 'index.html'
        if not target.exists():
            issues.append(f'{page.name}: missing {ref}')
        elif url.fragment and target in parsed and unquote(url.fragment) not in parsed[target].ids:
            issues.append(f'{page.name}: missing anchor {ref}')

if issues:
    raise SystemExit('\n'.join(issues))
print(f'Checked {len(PAGES)} HTML pages: local files, anchors, IDs, image alt text OK')
