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
        ('poems', l['poems_nav'], href(lang, 'poems')),
        ('media', l['media'], href(lang) + '#listen'),
        ('bio', l['about_nav'], href(lang, 'bio')),
    ]
    if lang == 'tt':
        sections.append(('translations', l['translations'], href(lang, 'translations')))
    menu = ''.join(nav_link(url, label, key == page) for key, label, url in sections)
    social = list(SITE['social'])
    if SITE['email']:
        social.insert(0, {'url': 'mailto:' + SITE['email'], 'label': SITE['email']})
    contact_links = ''.join(nav_link(link['url'], link['label']) for link in social)
    contact_links += nav_link('/ayaz/', l['game'])
    description = l['bio'] if page == 'bio' else f"{l['name']}. {l['role']}. {l['poems']}."
    site_title = f"{l['name']} — {l['poems_nav']}" if page == 'home' else f"{title} — {l['name']}"
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#f3f0e9">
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
    {nav_link(href(lang), l['name'], page == 'home', class_='wordmark')}
    <nav class="sections" aria-label="{escape(l['navigation'])}">{menu}</nav>
    <nav class="languages" aria-label="{escape(l['languages'])}">{language_links}</nav>
  </div>
</header>
<main id="main" class="frame" tabindex="-1">
{main}
</main>
<footer class="frame footer">
  <p>{escape(l['contacts'])}</p>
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


def portrait_image(lang, css_class, *, priority=False):
    portrait = SITE['portrait']
    if not portrait:
        return ''
    fetch_priority = ' fetchpriority="high"' if priority else ''
    return f'''<img class="{css_class}" src="{escape(asset(portrait['file']))}" alt="{escape(LABELS[lang]['name'])}"
  width="{int(portrait['width'])}" height="{int(portrait['height'])}" decoding="async"{fetch_priority}>'''


def edition_links(lang):
    l = LABELS[lang]
    types = {'tt': 'originals', 'ru': 'russian', 'en': 'english'}
    entries = []
    for target, name in LANGUAGES.items():
        entries.append(f'''<a href="{href(target, 'poems')}" hreflang="{target}">
  <span class="edition-copy"><span lang="{target}">{name}</span><small>{escape(l[types[target]])}</small></span>
  <span class="direction" aria-hidden="true">→</span>
</a>''')
    return f'<nav class="editions" aria-label="{escape(l["editions"])}">{"".join(entries)}</nav>'


def selected_poems(lang):
    l = LABELS[lang]
    work = WORKS[l['excerpt']]
    version = versions(work, lang)[0]
    opening = version['text'].split('\n\n', 1)[0]
    target = href(lang, 'poems') + '#' + work['id']
    picks = [ident for ident in CONTENT['order'][lang] if ident != work['id']][:3]
    links = ''.join(f'<li>{nav_link(href(lang, "poems") + "#" + ident, toc_title(versions(WORKS[ident], lang)[0]))}</li>'
                    for ident in picks)
    return f'''<section class="selected" aria-labelledby="selected-heading">
  <div class="selected-index">
    <h2 id="selected-heading">{escape(l['selected'])}</h2>
    <ul class="selected-list">{links}</ul>
    {nav_link(href(lang, 'poems'), l['all_poems'], class_='text-link')}
  </div>
  <figure class="selected-quote">
    <figcaption>{escape_verse(version['title'])}</figcaption>
    <blockquote>{escape_verse(opening)}</blockquote>
    {nav_link(target, l['full_poem'], class_='text-link')}
  </figure>
</section>'''


def media_link(url, kind, title, action, artwork, credit=''):
    return f'''<li><a class="media-link" href="{escape(url)}">
  <span class="media-art" aria-hidden="true">{artwork}</span>
  <span class="media-copy"><small>{escape(kind)}</small><span class="media-title" lang="tt">{escape(title)}</span>
  <span class="media-action">{escape(action)}{f' · {escape(credit)}' if credit else ''}</span></span>
  <span class="direction" aria-hidden="true">→</span>
</a></li>'''


def media_section(lang):
    l = LABELS[lang]
    entries = []
    for work in CONTENT['works']:
        if not work.get('audio') or not versions(work, 'tt'):
            continue
        target = lang if versions(work, lang) else 'tt'
        title = toc_title(versions(work, 'tt')[0])
        entries.append(media_link(href(target, 'poems') + '#' + work['id'], l['recording'],
                                  title, l['open_recording'], '<span class="media-symbol">“</span>'))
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
    return f'''<section class="media-section" id="listen" aria-labelledby="listen-heading">
  <h2 id="listen-heading">{escape(l['media'])}</h2>
  <ul class="media-list">{"".join(entries)}</ul>
</section>'''


def home(lang):
    l = LABELS[lang]
    first_name, family_name = l['name'].split(' ', 1)
    return f'''<section class="cover">
  <div class="cover-copy">
    <p class="cover-role">{escape(l['role'])}</p>
    <h1>{escape(first_name)}<br>{escape(family_name)}</h1>
    <p class="cover-intro">{escape(l['intro'])}</p>
    <div class="cover-actions">
      {nav_link(href(lang, 'poems'), l['read'], class_='button button-read')}
      {nav_link('#listen', l['listen_nav'], class_='button button-listen')}
    </div>
  </div>
  {portrait_image(lang, 'cover-image', priority=True)}
</section>
{edition_links(lang)}
{selected_poems(lang)}
{media_section(lang)}
'''


def bio(lang):
    l = LABELS[lang]
    return f'''<section class="bio">
  <div class="bio-copy">
    <h1>{escape(l['about'])}</h1>
    <p>{escape(l['bio'])}</p>
    {nav_link(href(lang, 'poems'), l['read'], class_='text-link')}
  </div>
  {portrait_image(lang, 'portrait')}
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
        write_page(lang, 'bio', LABELS[lang]['about'], bio(lang))
        write_page(lang, 'poems', LABELS[lang]['poems'], listing(lang))
    write_page('tt', 'translations', LABELS['tt']['translations'], into_tatar())
    sitemap = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for route in sorted(ROUTES):
        ET.SubElement(ET.SubElement(sitemap, 'url'), 'loc').text = route
    ET.indent(sitemap)
    ET.ElementTree(sitemap).write(PUBLIC / 'sitemap.xml', encoding='utf-8', xml_declaration=True)


if __name__ == '__main__':
    build()
