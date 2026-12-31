"""When are two records the same paper? Used by the weekly check and by validate_data.py.

One paper is one record in publications.json. `also` in a record lists the other addresses of the
same paper (its preprint, for example), so a preprint is recognized even if the title changed later.
`not_same` lists addresses that a person looked at and that are a different paper.
"""
import html
import re
import unicodedata

# things that journals publish next to a paper
NOT_A_PAPER = re.compile(r'(author response|decision letter|reviewer report|reviews? for|review of:|reply on|correction( to\b|:)|erratum|corrigendum|supplementary)', re.I)

REPORT = re.compile(r'/(review|response|decision)\d*$')  # a referee report has its own DOI, it is not another address of the paper


def key(text):
    """Letters and digits only, so accents, case, tags and punctuation do not matter."""
    text = unicodedata.normalize('NFKD', re.sub(r'<[^>]+>', '', text or ''))
    return re.sub(r'[^a-z0-9]', '', text.lower())


def paper_id(address):
    """'10.1038/...' or 'arxiv:2605.22133' from a DOI, a link or an item of `also`. None if there is no such number."""
    a = str(address or '').lower().strip()
    m = re.search(r'(?:arxiv\.org/(?:abs|pdf)/|arxiv[.:])\s*(\d{4}\.\d{4,5})', a)
    if m:
        return 'arxiv:' + m[1]
    m = re.search(r'nature\.com/articles/(s\d{5}-[\w-]+)', a)
    if m:
        return '10.1038/' + m[1]
    m = re.search(r'10\.\d{4,9}/[^\s?#]+', a)
    if not m or REPORT.search(m[0]):
        return None
    doi = re.sub(r'/(full|abstract|pdf|epdf|meta)$', '', m[0].rstrip('.,;)/'))
    return re.sub(r'(?<=\d)/v\d+$|(?<=chemrxiv-\d{4}-\w{5})-v\d+$|(?<=\.\d{6})v\d+(\..*)?$', '', doi)  # versions of a preprint


def paper_ids(rec):
    return {i for i in map(paper_id, [rec.get('doi'), rec.get('url'), *rec.get('also', [])]) if i}


def own_id(rec):
    return paper_id(rec.get('doi')) or paper_id(rec.get('url'))


def words(rec):
    return set(re.findall(r'[a-z0-9]{3,}', re.sub(r'<[^>]+>', '', rec['title']).lower()))


def names(rec):
    text = re.sub(r'\+\s*equal contributions?.*$', '', rec.get('authors') or '', flags=re.I)
    return {key(n) for n in re.split(r',|\band\b', text) if key(n)}


def overlap(a, b):
    return len(a & b) / max(len(a), len(b), 1)


def same_paper(a, b):
    if any(own_id(y) in map(paper_id, x['not_same']) for x, y in ((a, b), (b, a)) if x.get('not_same')):
        return False
    if paper_ids(a) & paper_ids(b) or key(a['title']) == key(b['title']):
        return True
    return overlap(words(a), words(b)) >= .8 and overlap(names(a), names(b)) >= .7


COMPLETE = re.compile(r' \S+, \S+ \(\d{4}\)$')  # does a venue end with volume, page and year?


def citation(record):
    """('Nature Communications 15, 2688 (2024)', 2024) from a Crossref record. None while there is no volume yet."""
    page = record.get('page') or record.get('article-number')
    if not (record.get('container-title') and record.get('volume') and page):
        return None
    year = (record.get('published-print') or record['issued'])['date-parts'][0][0]
    return f"{html.unescape(record['container-title'][0])} {record['volume']}, {page.replace('-', '–')} ({year})", year
