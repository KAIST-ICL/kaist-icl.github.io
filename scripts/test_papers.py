#!/usr/bin/env python3
"""Cases that went wrong once, or must not be merged. Usage: python3 -I scripts/test_papers.py"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / 'automation')]
from papers import NOT_A_PAPER, paper_id, same_paper  # noqa: E402
import update_publications  # noqa: E402
from update_publications import complete, from_arxiv, from_openalex, same_text, update  # noqa: E402

LAB = {'jaechanglim', 'seokhyunmoon'}


def rec(status, title, authors='Seokhyun Moon, Jaechang Lim, Woo Youn Kim', url=None, **more):
    return {'id': title, 'number': 1, 'status': status, 'title': title, 'authors': authors, 'venue': 'x', 'year': 2026, 'url': url, 'doi': None, **more}


def run(papers, *found, text=True):
    done = update(papers, list(found), LAB, '2026-12-30', same_text=lambda a, b: text)
    return papers, {k: len(v) for k, v in done.items() if v}


# one number for every spelling of an address
for a, b in [('https://doi.org/10.1038/S41467-026-69662-Z', '10.1038/s41467-026-69662-z'), ('https://www.nature.com/articles/s41467-026-69662-z', '10.1038/s41467-026-69662-z'),
             ('https://pubs.acs.org/doi/full/10.1021/acs.jctc.4c01692', '10.1021/acs.jctc.4c01692'), ('http://arxiv.org/abs/2609.38840v3', 'arxiv:2609.38840'),
             ('https://doi.org/10.48550/arxiv.2609.38840', 'arxiv:2609.38840'), ('arxiv:2609.38840', 'arxiv:2609.38840'), ('10.26434/chemrxiv-2025-cqswq-v2', '10.26434/chemrxiv-2025-cqswq'),
             ('10.21203/rs.3.rs-6203854/v1', '10.21203/rs.3.rs-6203854'), ('https://www.biorxiv.org/content/10.64898/2026.09.04.749352v2.full', '10.64898/2026.09.04.749352'), ('https://openreview.net/forum?id=x', None)]:
    assert paper_id(a) == b, (a, paper_id(a))

# the title changed completely between ChemRxiv and Nature Communications: OpenAlex lists both addresses
old = rec('preprint', 'Synthesis of 3-dehydroxy-5-epi-collinoketone and its cognitive benefits', url='https://doi.org/10.26434/chemrxiv-2025-cqswq')
new = rec('published', 'Synthesis of 3-desoxycollinoketone B and its ability to reduce misfolded proteins', url='https://doi.org/10.1038/s41467-026-69662-z', also=['10.26434/chemrxiv-2025-cqswq'])
papers, done = run([dict(old)], new)
assert done == {'published': 1} and len(papers) == 1 and papers[0]['id'] == old['id'] and papers[0]['title'] == new['title'], papers
assert run(papers, dict(old)) == (papers, {}), 'the preprint came back'
papers, done = run([rec('published', new['title'], url=new['url']), dict(old)], new)
assert done == {'merged': 1} and old['id'] in papers[0]['also'], 'a research page may still use the id of the preprint'

# the abstracts do not match or cannot be read: nothing changes, a person decides, and is not asked again
papers, done = run([dict(old)], new, text=False)
assert done == {'doubt': 1} and papers == [old], papers
papers, done = run([{**old, 'also': ['10.1038/s41467-026-69662-z']}], new, text=False)
assert done == {'published': 1} and len(papers) == 1
papers, done = run([{**old, 'not_same': ['10.1038/s41467-026-69662-z']}], new, text=False)
assert done == {'added': 1} and len(papers) == 2 and not same_paper(*papers)

# both in the list, no answer yet: the address of the preprint is not copied, so the list stays valid
papers, done = run([rec('published', new['title'], url=new['url']), dict(old)], new, text=False)
assert done == {'doubt': 1} and not same_paper(*papers), papers
# answered with not_same in both records: neither comes back
papers, done = run([rec('published', new['title'], url=new['url'], not_same=['10.26434/chemrxiv-2025-cqswq']), {**old, 'not_same': ['10.1038/s41467-026-69662-z']}], new, old, text=False)
assert done == {} and len(papers) == 2 and not same_paper(*papers), (papers, done)

# of a new record only its own abstract counts, not the one of the preprint that OpenAlex linked
update_publications.abstract = lambda ids: ' '.join(chr(97 + i % 26) * (4 + i // 26) for i in range(60)) if '10.26434/chemrxiv-2025-cqswq' in ids else ''
assert same_text(old, old) and not same_text(old, new)

# one word of the title changed
assert same_paper(rec('preprint', 'Atom-level Protein Representation Learning Improves Protein Structure Prediction'), rec('published', 'Atom-aware Protein Representation Learning Improves Protein Structure Prediction'))
assert run([rec('published', 'Atom-level Protein Representation Learning Improves Protein Structure Prediction')], rec('published', 'Atom-aware Protein Representation Learning Improves Protein Structure Prediction'))[1] == {}
# a workshop paper that comes out in a journal: the same record, the same number
papers, done = run([{**rec('published', 'T'), 'venue': 'GenBio Workshop, ICML 2026', 'number': 7}], rec('published', 'T', url='https://doi.org/10.1038/s41467-026-00001-1'))
assert done == {'published': 1} and [(p['number'], p['venue']) for p in papers] == [(7, 'x')]
# two different papers of the same people
assert not same_paper(rec('published', 'PharmacoNet: Accelerating Large-Scale Virtual Screening by Deep Pharmacophore Modeling'), rec('published', 'PharmacoNet: deep learning-guided pharmacophore modeling for ultra-large-scale virtual screening'))
assert not same_paper(rec('preprint', 'AtlasFold: Protein structure prediction with metagenomic-scale language models'), rec('published', 'Toward generalizable structure-based deep learning models for protein-ligand interaction prediction'))

# not papers, and papers without a lab co-author
assert NOT_A_PAPER.match('Author response for "Harnessing Generative AI"') and not NOT_A_PAPER.match('Response to Comment on "Reversible disorder-order transitions"')
assert not NOT_A_PAPER.match('Correction schemes for DFT') and not NOT_A_PAPER.match('Review of machine learning for drug discovery')
assert run([], rec('published', 'Correction to: PIGNet')) == ([], {})
assert run([], rec('published', 'Something else', 'A Person, Woo Youn Kim')) == ([], {'left out': 1})
assert run([], rec('preprint', 'Something new'))[1] == {'added': 1}


# names as printed on the paper, not from the OpenAlex profile
work = {'id': 'https://openalex.org/W1', 'type': 'article', 'title': 'T', 'doi': 'https://doi.org/10.1038/s41467-026-00001-1', 'publication_year': 2026,
        'primary_location': {'source': {'display_name': 'Nature', 'type': 'journal'}}, 'authorships': [{'raw_author_name': 'Lim, Jaechang', 'author': {'display_name': 'J. L.'}}, {'raw_author_name': 'Woo Youn Kim', 'author': {'display_name': 'K'}}]}
assert next(from_openalex({'meta': {'count': 1}, 'results': [work]}))['authors'] == 'Jaechang Lim, Woo Youn Kim'


# "NeurIPS 2026" in the arXiv comment means published, a workshop or a submission does not
def arxiv(comment):
    return next(from_arxiv(f'''<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom"><entry><id>http://arxiv.org/abs/2609.38840v3</id>
      <title>T</title><published>2026-09-30T00:00:00Z</published><author><name>Jaechang Lim</name></author><arxiv:comment>{comment}</arxiv:comment></entry></feed>''', 2025))


assert (arxiv('NeurIPS 2026')['status'], arxiv('NeurIPS 2026')['venue']) == ('published', 'NeurIPS 2026')
assert arxiv('Accepted to ICLR 2026, 32 pages')['venue'] == 'ICLR 2026'
for comment in ('17 pages', 'NeurIPS 2026 Workshop GenAI4Health', 'Submitted to ICLR 2027', 'Under review at ICML 2027'):
    assert arxiv(comment)['status'] == 'preprint', comment

# another address of a known paper counts as a change, otherwise it is never saved
papers, done = run([rec('published', 'T', url='https://doi.org/10.1038/a1')], rec('preprint', 'T', url='https://doi.org/10.26434/chemrxiv-2026-abcde'))
assert done == {'address': 1} and papers[0]['also'] == ['10.26434/chemrxiv-2026-abcde']
papers, done = run(papers, rec('preprint', 'T', url='https://doi.org/10.26434/chemrxiv-2026-abcde'))
assert done == {}
# an address that another paper of the list has is not copied
papers, done = run([rec('published', 'T', url='https://doi.org/10.1038/a1'), rec('published', 'Other title', url='https://doi.org/10.1038/b1', also=['arxiv:2601.00001'])],
                   rec('preprint', 'T', url='https://doi.org/10.26434/chemrxiv-2026-abcde', also=['arxiv:2601.00001']), text=False)
assert papers[0]['also'] == ['10.26434/chemrxiv-2026-abcde'] and papers[1]['also'] == ['arxiv:2601.00001'] and not same_paper(*papers)
# a preprint that already knew the address of the journal does not keep it in `also` as its own
papers, done = run([rec('preprint', 'T', also=['10.1038/a1'])], rec('published', 'T', url='https://doi.org/10.1038/a1'))
assert done == {'published': 1} and 'also' not in papers[0]
# the author response of a paper is not an address of the paper
assert paper_id('10.1039/d5dd00463b/v2/response1') is None and paper_id('https://doi.org/10.1039/d5dd00463b') == '10.1039/d5dd00463b'

# a paper that was online first gets its volume and page later, and only then
early = rec('published', 'T', doi='10.1039/d2cp01810a', url='https://doi.org/10.1039/d2cp01810a')
early['venue'] = 'Physical Chemistry Chemical Physics'
record = {'container-title': ['Physical Chemistry Chemical Physics'], 'issued': {'date-parts': [[2026, 12]]}}
assert complete([early], lambda doi: record) == [] and early['venue'] == 'Physical Chemistry Chemical Physics'
record.update({'volume': '24', 'page': '20094-20103', 'published-print': {'date-parts': [[2027]]}})
assert complete([early], lambda doi: record) == [early] and (early['venue'], early['year']) == ('Physical Chemistry Chemical Physics 24, 20094–20103 (2027)', 2027)
assert complete([early], lambda doi: 1 / 0) == []  # nothing left to ask

print('papers OK')
