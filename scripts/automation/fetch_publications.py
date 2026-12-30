#!/usr/bin/env python3
"""Weekly check for lab publications that are not yet on the website.

Queries the OpenAlex works of one author, drops everything that already matches
an entry in the migrated publication catalogue (by DOI or by normalized title)
and writes the remainder as candidates in JSON and Markdown.

Standard library only. Network use is limited to api.openalex.org.
"""
import argparse
import datetime
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

API = 'https://api.openalex.org/works'
USER_AGENT = 'kaist-icl-website-bot'
PER_PAGE = 200
MAX_REQUESTS = 20
PROFESSOR = 'Woo Youn Kim'
# Sources whose works are preprints even when OpenAlex types them otherwise.
PREPRINT_SOURCES = ('arxiv', 'biorxiv', 'medrxiv', 'chemrxiv', 'researchsquare',
                    'research square', 'ssrn', 'preprints.org', 'osf', 'hal',
                    'techrxiv', 'authorea')
PREPRINT_SOURCE_TYPES = ('preprint', 'repository')


# --- normalization -------------------------------------------------------

def normalize_doi(doi):
    """Lowercase the DOI and strip any resolver prefix."""
    if not doi:
        return None
    d = str(doi).strip()
    d = re.sub(r'^(?:https?://)?(?:dx\.)?doi\.org/', '', d, flags=re.I)
    d = re.sub(r'^doi:\s*', '', d, flags=re.I)
    return d.strip().lower() or None


def normalize_title(title):
    """Lowercase, drop accents, keep alphanumerics only."""
    if not title:
        return ''
    t = unicodedata.normalize('NFKD', str(title))
    t = ''.join(c for c in t if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+', '', t.lower())


def doi_from_url(url):
    """Pull a DOI out of a doi.org or publisher DOI link."""
    if not url:
        return None
    low = url.lower()
    host = re.sub(r'^https?://', '', low).split('/')[0]
    if host not in ('doi.org', 'dx.doi.org', 'www.doi.org'):
        if not ('/doi/' in low or '/articles/10.' in low
                or re.search(r'/10\.\d{4,9}/', low)):
            return None
    m = re.search(r'(10\.\d{4,9}/[^\s?#]+)', url, re.I)
    if not m:
        return None
    doi = m.group(1).split('#')[0].split('?')[0]
    doi = re.sub(r'/(?:full|abstract|pdf|meta|epdf|citedby)\s*$', '', doi, flags=re.I)
    return normalize_doi(doi.rstrip('.,;)'))


def name_keys(name):
    """Comparison keys for a personal name, ignoring middle initials.

    Returns a set with "<first> <last>" and the space-free full name, so that
    "Hyeong Woo Kim" and "Hyeongwoo Kim" are recognized as the same person.
    """
    if not name:
        return set()
    n = unicodedata.normalize('NFKD', str(name))
    n = ''.join(c for c in n if not unicodedata.combining(c))
    n = re.sub(r'[^A-Za-z\s-]', ' ', n).lower()
    parts = [p for p in n.split() if p]
    if not parts:
        return set()
    keys = {''.join(parts)}
    full = [p for p in parts if len(p.replace('-', '')) > 1]
    if len(full) >= 2:
        keys.add('%s %s' % (full[0], full[-1]))
    elif full:
        keys.add(full[0])
    return keys


# --- inputs --------------------------------------------------------------

def load_catalogue(path):
    """Existing DOIs and normalized titles from the migrated catalogue."""
    records = json.load(open(path, encoding='utf-8'))
    dois, titles = set(), set()
    for rec in records:
        titles.add((normalize_title(rec.get('title')), rec.get('status') == 'preprint'))
        for cand in (rec.get('doi'), doi_from_url(rec.get('url'))):
            d = normalize_doi(cand)
            if d:
                dois.add(d)
    return dois, titles


def load_lab_names(path, professor):
    """Name keys of every lab member except the professor."""
    people = json.load(open(path, encoding='utf-8'))
    prof = name_keys(professor)
    keys = {}
    for person in people:
        name = person.get('name')
        if not name:
            continue
        ks = name_keys(name) - prof
        if ks and not (name_keys(name) & prof):
            for k in ks:
                keys[k] = name
    return keys


# --- OpenAlex ------------------------------------------------------------

def fetch_works(author_id, since_year, verbose=True):
    """Cursor-paginate the author's works published since `since_year`."""
    works = []
    cursor = '*'
    requests_made = 0
    select = ('id,doi,title,display_name,publication_year,publication_date,type,'
              'type_crossref,primary_location,best_oa_location,authorships')
    while cursor and requests_made < MAX_REQUESTS:
        query = urllib.parse.urlencode({
            'filter': 'author.id:%s,from_publication_date:%d-01-01' % (author_id, since_year),
            'per-page': PER_PAGE,
            'cursor': cursor,
            'select': select,
        })
        req = urllib.request.Request(API + '?' + query,
                                     headers={'User-Agent': USER_AGENT,
                                              'Accept': 'application/json'})
        with urllib.request.urlopen(req, timeout=60) as resp:
            payload = json.load(resp)
        requests_made += 1
        batch = payload.get('results') or []
        works.extend(batch)
        cursor = (payload.get('meta') or {}).get('next_cursor')
        if verbose:
            print('fetched %d works (request %d, total %s)'
                  % (len(batch), requests_made,
                     (payload.get('meta') or {}).get('count')), file=sys.stderr)
        if not batch:
            break
    return works, requests_made


def source_of(work):
    loc = work.get('primary_location') or {}
    return loc.get('source') or {}


def is_preprint(work):
    if (work.get('type') or '').lower() == 'preprint':
        return True
    src = source_of(work)
    if (src.get('type') or '').lower() in PREPRINT_SOURCE_TYPES:
        return True
    name = (src.get('display_name') or '').lower()
    return any(s in name for s in PREPRINT_SOURCES)


def work_url(work):
    loc = work.get('primary_location') or {}
    if loc.get('landing_page_url'):
        return loc['landing_page_url']
    best = work.get('best_oa_location') or {}
    if best.get('landing_page_url'):
        return best['landing_page_url']
    if work.get('doi'):
        return work['doi']
    return work.get('id')


def describe(work, lab_keys):
    authors = []
    for a in work.get('authorships') or []:
        name = ((a.get('author') or {}).get('display_name') or '').strip()
        if name:
            authors.append(name)
    lab_hits = []
    for name in authors:
        for k in name_keys(name):
            if k in lab_keys:
                lab_hits.append(lab_keys[k])
                break
    title = work.get('title') or work.get('display_name') or ''
    return {
        'title': title,
        'venue': source_of(work).get('display_name'),
        'year': work.get('publication_year'),
        'doi': normalize_doi(work.get('doi')),
        'url': work_url(work),
        'type': work.get('type'),
        'is_preprint': is_preprint(work),
        'authors': authors,
        'has_lab_coauthor': bool(lab_hits),
        'lab_coauthors': sorted(set(lab_hits)),
        'openalex_id': work.get('id'),
    }


# --- output --------------------------------------------------------------

POLICY = ('Works whose only lab author is the professor (`has_lab_coauthor: false`) are '
          'excluded by policy from the actionable list and need a human reviewer before '
          'anything is added to the website.')


def write_markdown(path, candidates, meta):
    actionable = [c for c in candidates if c['has_lab_coauthor']]
    professor_only = [c for c in candidates if not c['has_lab_coauthor']]
    lines = ['# Publication candidates from OpenAlex', '',
             '- Generated: %s' % meta['generated'],
             '- Author: `%s`' % meta['author_id'],
             '- Published since: %d' % meta['since_year'],
             '- OpenAlex works examined: %d' % meta['works_examined'],
             '- Candidates not in the catalogue: %d (%d with a lab co-author, %d professor-only)'
             % (len(candidates), len(actionable), len(professor_only)),
             '', '## Policy', '', POLICY, '']
    for heading, group in (('Candidates with a lab co-author', actionable),
                           ('Professor-only candidates (excluded by policy, need a human reviewer)',
                            professor_only)):
        lines += ['## %s' % heading, '']
        if not group:
            lines += ['_None._', '']
            continue
        for c in group:
            lines.append('### %s' % (c['title'] or '(untitled)'))
            lines.append('')
            lines.append('- Venue: %s' % (c['venue'] or 'n/a'))
            lines.append('- Year: %s' % (c['year'] if c['year'] is not None else 'n/a'))
            lines.append('- DOI: %s' % (c['doi'] or 'n/a'))
            lines.append('- URL: %s' % (c['url'] or 'n/a'))
            lines.append('- Type: %s%s' % (c['type'] or 'n/a',
                                           ' (preprint)' if c['is_preprint'] else ''))
            lines.append('- Lab co-authors: %s'
                         % (', '.join(c['lab_coauthors']) if c['lab_coauthors'] else 'none'))
            lines.append('- Authors: %s' % (', '.join(c['authors']) or 'n/a'))
            lines.append('')
    open(path, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')


def main(argv=None):
    this_year = datetime.date.today().year
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--publications', required=True, help='migrated publications JSON')
    ap.add_argument('--people', required=True, help='lab member JSON')
    ap.add_argument('--out-json', required=True, help='candidate JSON to write')
    ap.add_argument('--out-md', required=True, help='candidate Markdown to write')
    ap.add_argument('--since-year', type=int, default=this_year - 1,
                    help='earliest publication year to consider (default: %d)' % (this_year - 1))
    ap.add_argument('--author-id', default='A5059653088', help='OpenAlex author id')
    args = ap.parse_args(argv)

    known_dois, known_titles = load_catalogue(args.publications)
    lab_keys = load_lab_names(args.people, PROFESSOR)

    try:
        works, requests_made = fetch_works(args.author_id, args.since_year)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
        print('OpenAlex query failed: %s' % exc, file=sys.stderr)
        print('candidates: 0')
        return 0

    candidates = []
    for work in works:
        doi = normalize_doi(work.get('doi'))
        title_key = normalize_title(work.get('title') or work.get('display_name'))
        if doi and doi in known_dois:
            continue
        if title_key and ((title_key, False) in known_titles
                          or (is_preprint(work) and (title_key, True) in known_titles)):
            continue
        candidates.append(describe(work, lab_keys))
    candidates.sort(key=lambda c: (-(c['year'] or 0), (c['title'] or '').lower()))

    meta = {
        'generated': datetime.datetime.now(datetime.timezone.utc)
                     .strftime('%Y-%m-%dT%H:%M:%SZ'),
        'author_id': args.author_id,
        'since_year': args.since_year,
        'works_examined': len(works),
        'api_requests': requests_made,
        'known_dois': len(known_dois),
        'known_titles': len(known_titles),
        'policy': POLICY,
    }
    json.dump({'meta': meta, 'candidates': candidates},
              open(args.out_json, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    write_markdown(args.out_md, candidates, meta)
    print('candidates: %d' % len(candidates))
    return 0


if __name__ == '__main__':
    sys.exit(main())
