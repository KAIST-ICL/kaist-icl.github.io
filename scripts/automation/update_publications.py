#!/usr/bin/env python3
"""Weekly check of the lab's papers (used by weekly-publications.yml).

Asks OpenAlex (journals, preprints) and arXiv (preprints, "Accepted to ..." notes) for the papers of
the professor since last year and brings publications.json up to date:
  new paper with a lab co-author        -> added (professor-only papers are only listed in the summary)
  preprint that is now published        -> the same record becomes the published paper (a workshop paper too)
  preprint and published paper in list  -> the preprint record goes, its address moves to `also`
  journal paper without volume and page  -> filled in from Crossref as soon as they are there
If the titles differ, the two abstracts are compared first. When they are not nearly the same text, or
cannot be read, nothing is merged: the pair goes to --doubt and the workflow opens an issue about it.
If a source does not answer, nothing is changed and the job fails, so that GitHub sends a mail.
Standard library only.

Usage: python3 -I scripts/automation/update_publications.py [--summary out.md] [--openalex saved.json --arxiv saved.xml]
"""
import argparse
import datetime
import json
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from papers import COMPLETE, NOT_A_PAPER, citation, key, overlap, own_id, paper_id, paper_ids, same_paper  # noqa: E402

OPENALEX_AUTHOR = 'A5059653088'
NAMES = ['Woo Youn Kim', 'Wooyoun Kim']  # spellings on arXiv
PREPRINT_SERVERS = re.compile(r'arxiv|biorxiv|medrxiv|chemrxiv|research ?square|ssrn|preprints\.org|osf|techrxiv|authorea', re.I)
CONFERENCE = re.compile(r'\b(NeurIPS|ICML|ICLR|AAAI|KDD)\b\D{0,12}(20\d\d)')
NOT_ACCEPTED = re.compile(r'workshop|submitted|submission|under review|in review|withdrawn|reject', re.I)


def get(url, params):
    request = urllib.request.Request(url + '?' + urllib.parse.urlencode(params), headers={'User-Agent': 'kaist-icl-website-bot'})
    for wait in (5, 20, 60, None):
        try:
            with urllib.request.urlopen(request, timeout=60) as answer:
                return answer.read()
        except OSError as error:
            if isinstance(error, urllib.error.HTTPError) and error.code == 404:
                return None
            print(f'{url}: {error}', file=sys.stderr)
            if wait is None:
                sys.exit(f'{url} does not answer. Nothing was changed.')
            time.sleep(wait)


def from_openalex(data):
    if data['meta']['count'] > len(data['results']):
        sys.exit('OpenAlex has more papers than one page. Nothing was changed.')
    for w in data['results']:
        source = (w.get('primary_location') or {}).get('source') or {}
        venue = (source.get('display_name') or '').replace(' (Cold Spring Harbor Laboratory)', '')
        preprint = w.get('type') == 'preprint' or source.get('type') == 'repository' or bool(PREPRINT_SERVERS.search(venue))
        if w.get('type') in ('peer-review', 'erratum', 'paratext') or not w.get('title') or not (preprint or venue):
            continue
        doi = paper_id(w.get('doi'))
        url = w.get('doi') or (w.get('primary_location') or {}).get('landing_page_url')
        yield {'id': 'openalex-' + w['id'].rsplit('/', 1)[-1], 'status': 'preprint' if preprint else 'published', 'title': w['title'],
               'authors': ', '.join(' '.join(reversed(a['raw_author_name'].split(', '))) for a in w['authorships']), 'venue': venue, 'year': w['publication_year'],
               'url': url, 'doi': doi if doi and doi.startswith('10.') else None,
               'also': [i for l in w.get('locations') or [] if (i := paper_id(l.get('landing_page_url')))]}


def from_arxiv(xml, since):
    A = '{http://www.w3.org/2005/Atom}'
    X = '{http://arxiv.org/schemas/atom}'
    feed = ET.fromstring(xml)
    for e in feed.findall(A + 'entry'):
        text = lambda tag: ' '.join((e.findtext(tag) or '').split())
        year = int(text(A + 'published')[:4])
        if year < since:
            continue
        number = paper_id(text(A + 'id'))
        note = text(X + 'comment') + ' ' + text(X + 'journal_ref')
        accepted = None if NOT_ACCEPTED.search(note) else CONFERENCE.search(note)
        yield {'id': number.replace(':', '-'), 'status': 'published' if accepted else 'preprint', 'title': text(A + 'title'),
               'authors': ', '.join(' '.join(n.text.split()) for n in e.iter(A + 'name')),
               'venue': f'{accepted[1]} {accepted[2]}' if accepted else number.replace('arxiv', 'arXiv'), 'year': int(accepted[2]) if accepted else year,
               'url': 'https://arxiv.org/abs/' + number[6:], 'doi': None, 'also': [i for i in [paper_id(text(X + 'doi'))] if i]}


def abstract(addresses):
    """The abstract as arXiv, Europe PMC or Crossref have it, '' if none of them does."""
    for i in sorted(addresses):
        if i.startswith('arxiv:'):
            feed = ET.fromstring(get('https://export.arxiv.org/api/query', {'id_list': i[6:]}))
            text = feed.findtext('.//{http://www.w3.org/2005/Atom}summary')
        else:
            hits = json.loads(get('https://www.ebi.ac.uk/europepmc/webservices/rest/search', {'query': f'DOI:"{i}"', 'format': 'json', 'resultType': 'core'}))['resultList']['result']
            text = next((h['abstractText'] for h in hits if h.get('abstractText')), None)
            if not text:
                record = get('https://api.crossref.org/works/' + urllib.parse.quote(i), {})
                text = record and json.loads(record)['message'].get('abstract')
        if text:
            return re.sub(r'<[^>]+>', ' ', text)
    return ''


def same_text(paper, new):
    """Is the abstract nearly the same? Of the new record only its own address is read, not those that OpenAlex linked to it.
    In 39 abstracts of the lab, two versions of one paper share 85% of their words or more, two different papers 37% or less."""
    a, b = (set(re.findall('[a-z]{4,}', abstract(i).lower())) for i in (paper_ids(paper), {own_id(new)} - {None}))
    return min(len(a), len(b)) >= 30 and overlap(a, b) >= .7


def remember(paper, ids):
    known = paper_ids({'doi': paper.get('doi'), 'url': paper.get('url')}) | {paper_id(i) for i in paper.get('not_same', [])}
    also = sorted((set(paper.get('also', [])) | ids) - known)
    if also:
        paper['also'] = also
    else:
        paper.pop('also', None)


def rank(paper):
    return 0 if paper['status'] == 'preprint' else 1 if 'workshop' in paper['venue'].lower() else 2


def update(papers, found, lab, today, same_text=same_text):
    """Changes `papers` and returns what was done, and the pairs a person has to look at."""
    done = {'added': [], 'published': [], 'merged': [], 'address': [], 'left out': [], 'doubt': []}
    also = {p['id']: p.get('also') for p in papers}
    number = lambda status: max((p['number'] for p in papers if p['status'] == status), default=0) + 1
    for new in found:
        if NOT_A_PAPER.match(new['title']):
            continue
        same, unsure = [], []
        for p in papers:
            if same_paper(p, new):
                # same title, or an address that is already in the record: no doubt. Otherwise read both abstracts.
                sure = key(p['title']) == key(new['title']) or own_id(new) in paper_ids(p) or same_text(p, new)
                (same if sure else unsure).append(p)
        done['doubt'] += [(p, new) for p in unsure]
        if unsure and not same:
            continue
        paper = max(same, key=rank, default=None)
        if paper is None:
            if not lab & {key(n) for n in new['authors'].split(',')}:
                done['left out'].append(new)
                continue
            paper = {**{k: new[k] for k in ('id', 'status', 'title', 'authors', 'venue', 'year', 'url', 'doi')}, 'number': number(new['status']), 'extra': '', 'wp_date': today}
            papers.insert(0, paper)
            done['added'].append(paper)
        elif rank(new) > rank(paper):
            before = paper_ids(paper)
            count = number('published') if paper['status'] == 'preprint' else paper['number']
            paper.update({k: new[k] for k in ('status', 'title', 'authors', 'venue', 'year', 'url', 'doi')}, number=count)
            remember(paper, before)
            papers.remove(paper)
            papers.insert(0, paper)
            done['published'].append(paper)
        # an address that belongs to another paper of the list stays there, a source may have mixed them up
        remember(paper, paper_ids(new) - {i for p in papers if all(p is not s for s in [paper, *same]) for i in paper_ids(p)})
        for p in same:
            if p is not paper and p['status'] == 'preprint':
                remember(paper, paper_ids(p) | {p['id']})  # research pages may use the id
                papers.remove(p)
                done['merged'].append(p)
    counted = {p['id'] for k in ('added', 'published', 'merged') for p in done[k]}
    done['address'] = [p for p in papers if p['id'] in also and p.get('also') != also[p['id']] and not counted & {p['id'], *p.get('also', [])}]
    return done


def crossref(doi):
    answer = get('https://api.crossref.org/works/' + urllib.parse.quote(doi), {})
    return json.loads(answer)['message'] if answer else {}


def complete(papers, record=crossref):
    """A paper is online before it has a volume and a page. Fills them in later, so no 'Advance Article' stays in the list."""
    changed = []
    for p in papers:
        if p['status'] == 'published' and p.get('doi') and not COMPLETE.search(p['venue']):
            found = citation(record(p['doi']))
            if found:
                p['venue'], p['year'] = found
                changed.append(p)
    return changed


def main():
    ap = argparse.ArgumentParser()
    for name in ('--summary', '--doubt', '--openalex', '--arxiv'):
        ap.add_argument(name)
    args = ap.parse_args()
    today = datetime.date.today()
    since = today.year - 1
    alex = pathlib.Path(args.openalex).read_bytes() if args.openalex else get('https://api.openalex.org/works', {
        'filter': f'author.id:{OPENALEX_AUTHOR},from_publication_date:{since}-01-01', 'per-page': 200,
        'select': 'id,doi,title,publication_year,type,primary_location,locations,authorships'})
    arxiv = pathlib.Path(args.arxiv).read_bytes() if args.arxiv else get('https://export.arxiv.org/api/query', {
        'search_query': ' OR '.join(f'au:"{n}"' for n in NAMES), 'max_results': 100, 'sortBy': 'submittedDate', 'sortOrder': 'descending'})
    alex, arxiv = list(from_openalex(json.loads(alex))), list(from_arxiv(arxiv, since))
    if not alex or not arxiv:
        sys.exit('One of the sources returned no paper at all. Nothing was changed.')
    found = alex + arxiv

    data = ROOT / 'src/data'
    before = (data / 'publications.json').read_text(encoding='utf-8')
    papers = json.loads(before)
    people = json.loads((data / 'people.json').read_text(encoding='utf-8'))
    lab = {key(p['name']) for p in people} - {key(n) for n in NAMES}
    done = update(papers, found, lab, today.isoformat())
    done['completed'] = complete(papers)
    changed = sum(len(done[k]) for k in ('added', 'published', 'merged', 'address', 'completed'))
    if papers != json.loads(before):  # not `changed`: whatever is different has to be saved
        (data / 'publications.json').write_text(json.dumps(papers, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    head = {'added': 'New', 'published': 'Preprints that are now published', 'merged': 'Preprint records removed, the paper is in the list', 'address': 'Another address of a paper in the list noted', 'completed': 'Volume and page filled in',
            'left out': 'Not added: no lab co-author except the professor'}
    lines = [f'{len(found)} records from OpenAlex and arXiv since {since}.']
    doubt = [f"- `{p['id']}` in the list: {p['title']} {p['url']}\n  found: {n['title']} ({n['venue']}, {n['year']}) {n['url']}, address `{own_id(n)}`" for p, n in done.pop('doubt')]
    if doubt and args.doubt:
        pathlib.Path(args.doubt).write_text('The weekly check found papers that may be the same, but could not confirm it from the abstracts. Nothing was changed for them.\n\n' + '\n'.join(doubt) + '\n\n'
            'Please read both. In `src/data/publications.json`: if it is the same paper, put the address in the list `also` of that record; if not, put it in the list `not_same`.\n', encoding='utf-8')
    if doubt:
        lines += ['', 'May be the same paper, please check:', *doubt]
    for k, group in done.items():
        if group:
            lines += ['', f'{head[k]}:', *(f"- {p['title']} ({p['venue']}, {p['year']}) {p['url']}" for p in group)]
    if args.summary:
        pathlib.Path(args.summary).write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print('\n'.join(lines))
    print(f'changed: {changed}')


if __name__ == '__main__':
    main()
