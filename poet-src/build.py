from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

SOURCE = Path(__file__).resolve().parent
PUBLIC = SOURCE.parent / 'docs' / 'poet'
LANGUAGES = {'tt': 'Татарча', 'ru': 'Русский', 'en': 'English'}


def load(name):
    return json.loads((SOURCE / name).read_text(encoding='utf-8-sig'))


SITE = load('site.json')
LABELS = load('labels.json')
CONTENT = load('works.json')
WORKS = {work['id']: work for work in CONTENT['works']}
ROUTES = []


def href(lang, page='home'):
    parts = ['poet']
    if lang != 'tt':
        parts.append(lang)
    if page != 'home':
        parts.append(page)
    return '/' + '/'.join(parts) + '/'


def asset(name):
    return '/poet/assets/' + name


def revisioned_asset(name):
    revision = sha256((PUBLIC / 'assets' / name).read_bytes()).hexdigest()[:10]
    return f'{asset(name)}?v={revision}'


def escape_verse(value):
    # Preserve source whitespace when generated HTML is formatted or checked.
    return re.sub(r'[ \t]+$', lambda match: ''.join(f'&#{ord(char)};' for char in match[0]),
                  escape(value), flags=re.MULTILINE)


def nav_link(url, label, active=False, **attributes):
    attrs = ' aria-current="page"' if active else ''
    attrs += ''.join(f' {key.rstrip("_").replace("_", "-")}="{escape(value)}"' for key, value in attributes.items())
    return f'<a href="{escape(url)}"{attrs}>{escape(label)}</a>'


def contact_link(contact):
    label = contact['label']
    if not contact.get('icon'):
        return nav_link(contact['url'], label)
    return f'''<a class="social-link" href="{escape(contact['url'])}" aria-label="{escape(label)}" title="{escape(label)}">
    <img src="{escape(asset(contact['icon']))}" alt="" width="20" height="20">
  </a>'''


def versions(work, lang):
    return [version for version in work['versions'] if version['lang'] == lang]


def version_id(work, version):
    other_versions = versions(work, version['lang'])
    return work['id'] if other_versions[0] == version else f"{work['id']}-{version['kind']}"


def toc_title(version):
    title = version['title']
    if re.fullmatch(r'[ *]+', title):
        return next(line.strip() for line in version['text'].splitlines() if line.strip())
    return title


def layout(lang, page, title, main):
    l = LABELS[lang]
    path = href(lang, page)
    canonical = SITE['origin'] + path
    alternates = [target for target in LANGUAGES if page != 'translations' or target == 'tt']
    links = ''.join(
        f'<link rel="alternate" hreflang="{target}" href="{SITE["origin"]}{href(target, page)}">\n'
        for target in alternates
    )
    links += f'<link rel="alternate" hreflang="x-default" href="{SITE["origin"]}{href("tt", page)}">'
    language_links = ''.join(
        nav_link(href(target, page if target in alternates else 'home'), target.upper(), target == lang,
                 hreflang=target, lang=target, aria_label=name, data_language=target)
        for target, name in LANGUAGES.items()
    )
    sections = [
        ('bio', 'Bio', href(lang, 'bio')),
        ('poems', l['poems'], href(lang, 'poems')),
    ]
    if lang == 'tt':
        sections.append(('translations', l['translations'], href(lang, 'translations')))
    menu = ''.join(nav_link(url, label, key == page) for key, label, url in sections)
    social = list(SITE['social'])
    if SITE['email']:
        social.insert(0, {'url': 'mailto:' + SITE['email'], 'label': SITE['email']})
    contact_links = ''.join(contact_link(link) for link in social)
    contact_links += nav_link('/ayaz/', l['game'])
    description = l['bio'] if page == 'bio' else f"{l['name']}. {l['role']}. {l['poems']}."
    site_title = f"{l['name']} — {l['role']}" if page == 'home' else f"{title} — {l['name']}"
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#fff">
<title>{escape(site_title)}</title>
<meta name="description" content="{escape(description)}">
<meta property="og:type" content="website">
<meta property="og:title" content="{escape(site_title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{canonical}">
<link rel="canonical" href="{canonical}">
{links}
<link rel="icon" href="{asset('icon.png')}" type="image/png">
<link rel="stylesheet" href="{revisioned_asset('style.css')}">
<script defer src="{revisioned_asset('site.js')}"></script>
</head>
<body class="page-{page}">
<a class="skip" href="#main">{escape(l['skip'])}</a>
<header class="masthead">
  <div class="frame masthead-inner">
    <a class="wordmark" href="{href(lang)}"{' aria-current="page"' if page == 'home' else ''}>
      <span>{escape(l['name'])}</span>
      <small>{escape(l['role'])}</small>
    </a>
    <nav class="sections" aria-label="{escape(l['navigation'])}">{menu}</nav>
    <nav class="languages" aria-label="{escape(l['languages'])}">{language_links}</nav>
  </div>
</header>
<main id="main" class="frame" tabindex="-1">
{main}
</main>
<footer class="frame footer" aria-label="{escape(l['contacts'])}">
  <div>{contact_links}</div>
</footer>
</body>
</html>
"""


def write_page(lang, page, title, main):
    path = href(lang, page)
    file = PUBLIC.parent / path.strip('/') / 'index.html'
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(layout(lang, page, title, main), encoding='utf-8')
    ROUTES.append(SITE['origin'] + path)


def media_link(url, kind, title, action, artwork, credit=''):
    return f'''<li><a class="media-link" href="{escape(url)}">
  <span class="media-art" aria-hidden="true">{artwork}</span>
  <span class="media-copy"><small>{escape(kind)}</small><span class="media-title" lang="tt">{escape(title)}</span>
  <span class="media-action">{escape(action)}{f' · {escape(credit)}' if credit else ''}</span></span>
  <span class="direction" aria-hidden="true">→</span>
</a></li>'''


def featured(lang):
    l = LABELS[lang]
    entries = []
    for key, entry in SITE['featured'].items():
        if not entry or not entry.get('url'):
            continue
        action = l['listen'] if key == 'song' else l['watch']
        poster = entry.get('poster')
        artwork = (f'<img src="{escape(poster)}" alt="" width="480" height="360" loading="lazy" decoding="async">'
                   if poster else '<span class="media-symbol">♪</span>')
        entries.append(media_link(entry['url'], l[key], entry['title'], action, artwork, entry['credit']))
    if not entries:
        return ''
    return f'''<section class="media-section" aria-label="{escape(l['featured'])}">
  <ul class="media-list">{"".join(entries)}</ul>
</section>'''


def portrait_image(lang, *, primary=False):
    portrait = SITE['portrait']
    if not portrait:
        return ''
    priority = ' fetchpriority="high"' if primary else ''
    return f'''<img class="portrait" src="{escape(asset(portrait['file']))}" alt="{escape(LABELS[lang]['name'])}"
  width="{int(portrait['width'])}" height="{int(portrait['height'])}" decoding="async"{priority}>'''


def home(lang):
    l = LABELS[lang]
    heading = portrait_image(lang, primary=True) or escape(l['name'])
    return f'''<section class="cover">
  <h1 class="cover-title">{heading}</h1>
  {featured(lang)}
</section>
'''


def bio(lang):
    l = LABELS[lang]
    return f'''<section class="bio">
  <div class="bio-copy">
    <h1>Bio</h1>
    <p>{escape(l['bio'])}</p>
  </div>
{portrait_image(lang)}
</section>'''


def material_buttons(lang, work, current):
    l = LABELS[lang]
    actions = []
    for version in work['versions']:
        if version is current:
            continue
        language = version['lang']
        label = l[version['kind']]
        if language != lang:
            label += f' · {LANGUAGES[language]}'
        url = href(language, 'poems') + '#' + version_id(work, version)
        actions.append(nav_link(url, label, hreflang=language))
    audio = work.get('audio')
    if audio:
        actions.append(f'<button type="button" class="audio-toggle" aria-expanded="false" aria-controls="{work["id"]}-audio">{escape(l["audio"])}</button>')
    if not actions:
        return ''
    return f'<div class="materials">{"".join(actions)}</div>'


def poem(lang, work):
    l = LABELS[lang]
    first, *other = versions(work, lang)
    blocks = []
    for index, version in enumerate([first, *other]):
        extra = ''
        if other:
            extra += f'<p class="version-label">{escape(l[version["kind"]])}</p>'
        for key in ('date', 'credit'):
            if version.get(key):
                extra += f'<p class="attribution">{escape(version[key])}</p>'
        heading = 'h2' if index == 0 else 'h3'
        ident = '' if index == 0 else f' id="{version_id(work, version)}"'
        blocks.append(f"""<section class="version"{ident} lang="{lang}" aria-labelledby="{version_id(work, version)}-title">
  <{heading} id="{version_id(work, version)}-title" tabindex="-1">{escape(version['title'])}</{heading}>
  <div class="verse">{escape_verse(version['text'])}</div>
{extra}
{material_buttons(lang, work, version)}
</section>""")
    audio = work.get('audio')
    if audio:
        blocks.append(f"""<div class="audio-panel" id="{work['id']}-audio" hidden>
  <p>{escape(l['audio_caption'])}</p>
  <audio controls preload="none" aria-label="{escape(l['audio_caption'])}">
    <source src="{escape(asset(audio['file']))}" type="{escape(audio['type'])}">
  </audio>
  <a href="{escape(asset(audio['file']))}">{escape(l['audio'])}</a>
</div>""")
    other_languages = ' '.join(target for target in LANGUAGES if versions(work, target))
    return f"""<article class="poem" id="{work['id']}" data-work="{work['id']}" data-languages="{other_languages}">
{"".join(blocks)}
</article>"""


def listing(lang):
    l = LABELS[lang]
    works = [WORKS[ident] for ident in CONTENT['order'][lang]]
    items = ''.join(
        f'<li>{nav_link("#" + work["id"], toc_title(versions(work, lang)[0]))}</li>'
        for work in works
    )
    return f"""<div class="section-title"><h1>{escape(l['poems'])}</h1></div>
<div class="reading">
  <aside class="contents">
    <details open>
      <summary>{escape(l['contents'])}</summary>
      <nav aria-label="{escape(l['contents'])}"><ol>{items}</ol></nav>
    </details>
  </aside>
  <div class="poems">{"".join(poem(lang, work) for work in works)}</div>
</div>"""


def into_tatar():
    l = LABELS['tt']
    entries = CONTENT['into_tatar']
    texts = []
    for entry in entries:
        texts.append(f"""<article class="poem" id="{escape(entry['id'])}">
  <h2>{escape(entry['title'])}</h2>
  <p class="attribution">{escape(entry['author'])}</p>
  <div class="verse">{escape_verse(entry['text'])}</div>
</article>""")
    content = ''.join(texts) or f'<p class="empty-note">{escape(l["translation_note"])}</p>'
    return f'<div class="section-title"><h1>{l["translations"]}</h1></div><div class="translation-list">{content}</div>'


def build():
    if len(WORKS) != len(CONTENT['works']):
        raise ValueError('Duplicate work ID')
    for lang in LANGUAGES:
        order = CONTENT['order'][lang]
        available = {ident for ident, work in WORKS.items() if versions(work, lang)}
        if set(order) != available or len(order) != len(available):
            raise ValueError(f'Invalid poem order for {lang}')
        write_page(lang, 'home', LABELS[lang]['name'], home(lang))
        write_page(lang, 'bio', 'Bio', bio(lang))
        write_page(lang, 'poems', LABELS[lang]['poems'], listing(lang))
    write_page('tt', 'translations', LABELS['tt']['translations'], into_tatar())
    sitemap = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for route in sorted(ROUTES):
        ET.SubElement(ET.SubElement(sitemap, 'url'), 'loc').text = route
    ET.indent(sitemap)
    ET.ElementTree(sitemap).write(PUBLIC / 'sitemap.xml', encoding='utf-8', xml_declaration=True)


if __name__ == '__main__':
    build()
