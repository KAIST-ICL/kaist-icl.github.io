import { existsSync, readFileSync } from 'node:fs';
// width and height of a WebP file, in any of its three forms
export const size = (src: string): { width?: number; height?: number } => {
  const b = readFileSync(`public${src}`), t = b.toString('latin1', 12, 16);
  if (t === 'VP8X') return { width: b.readUIntLE(24, 3) + 1, height: b.readUIntLE(27, 3) + 1 };
  if (t === 'VP8L') { const n = b.readUInt32LE(21); return { width: (n & 16383) + 1, height: ((n >> 14) & 16383) + 1 }; }
  if (t !== 'VP8 ') return {}; // another format: the browser finds the size itself
  return { width: b.readUInt16LE(26) & 16383, height: b.readUInt16LE(28) & 16383 };
};
import { people, press, publications, news, newsSlug } from './site';

export const nav = [['/research/', 'Research'], ['/publications/', 'Papers'], ['/people/', 'People'], ['/news/', 'News'], ['/press/', 'Press'], ['/join/', 'Join']];

// ---- papers
const clean = (t: string) => t.replace(/<\/?(i|b|em|sub|sup|scp)>/gi, '').replace(/\s+/g, ' ').replace(/\.$/, '').trim();
export const pubs = publications
  .filter((p) => p.venue !== 'Submitted' && p.doi !== '10.26434/chemrxiv-2025-bh42x' && !/^(author response|decision letter|review for|reply on|correction|erratum|supplementary)/i.test(p.title))
  .map((p) => ({ ...p, title: clean(p.title), authors: p.authors.replace(/[\s,.]*\+\s*equal contributions?\.?\s*$/i, ''), short: venue(p.venue), preprint: p.status === 'preprint' }));
export function venue(v: string) {
  return v
    .replace(/,?\s+(e?\d[\d\w]*\(.*|\d+, .*|e\d+.*|\d{3,}.*)$/, '')
    .replace(', PMLR', '')
    .replace('Journal of Chemical Information and Modeling', 'J. Chem. Inf. Model.')
    .replace(' (ICML 2026) Poster', '')
    .replace(/\s*20\d\d( Poster)?$|\s*\(20\d\d\)$/, '')
    .replace(/ \(Cold Spring Harbor Laboratory\)/, '')
    .replace(/^arXiv:.*/, 'arXiv')
    .replace(/^bioRxiv.*/, 'bioRxiv')
    .replace(/^Chem\. Sci\..*/, 'Chemical Science')
    .replace(/^J\. Chem\. Theory Comput\..*/, 'J. Chem. Theory Comput.')
    .replace(/^J\. Phys\. Chem\. A.*/, 'J. Phys. Chem. A')
    .replace(/^J\. Chem\. Inf\. Model\..*/, 'J. Chem. Inf. Model.')
    .replace(/^Chem\. Eur\. J\..*/, 'Chemistry, A European Journal')
    .replace(/^Computer Physics Communications.*/, 'Computer Physics Communications')
    .replace(/^ChemSystemsChem.*/, 'ChemSystemsChem')
    .replace(/^Thirty-seventh Conference on Neural Information.*/, 'NeurIPS')
    .replace(/^Advanced Science.*/, 'Advanced Science')
    .replace(/^Digital Discovery.*/, 'Digital Discovery')
    .replace(/^Nature Communications.*/, 'Nature Communications')
    .replace(/^J\. Chem\. Phys\..*/, 'J. Chem. Phys.')
    .trim();
}
// by id: the number changes when a preprint is published. A missing paper is left out, not an error. Newest year first.
const P = (...ids: string[]) => ids.flatMap((id) => pubs.find((p) => p.id === id) ?? []).sort((a, b) => b.year - a.year);
// a hand-made crop from tools/prep.py if there is one, otherwise the photo itself
const pic = (crop: string, photo = '') => (existsSync(`public${crop}`) ? crop : photo);

// ---- research
export const research = [
  {
    slug: 'drug', art: 'protein', name: 'Drugs',
    line: 'We predict what binds to a protein, and design molecules that do.',
    parts: [
      { h: 'Does it bind?', t: 'PIGNet looks at a drug candidate inside its protein and adds up the energy between each pair of atoms, with equations taken from physics. PharmacoNet screened 187 million compounds in 21 hours on a single CPU.', p: P('wp-4208', 'wp-4096', 'wp-4243') },
      { h: 'What should we make?', t: 'Instead of searching a list, these models build new molecules. Some build them inside the protein pocket. FragFM works with whole fragments instead of single atoms.', p: P('wp-4281', 'wp-4265', 'wp-4227') },
      { h: 'Is it synthesizable?', t: 'Many molecules designed by a model are hard to make in the lab. BBAR assembles molecules from chemical building blocks, and RxnFlow also follows known reactions. DFRscore predicts how many steps a molecule needs, so the hard ones can be dropped early.', p: P('wp-4158', 'wp-4187', 'wp-4246', 'wp-4258', 'openalex-W7220937369') },
      { h: 'What do biomolecular complexes look like?', t: 'K-Fold, released in August 2026, predicts the structure of proteins bound to drugs and nucleic acids. AtlasFold predicts a single protein from its sequence. We also study what such models learn.', p: P('kfold-preprint', 'openalex-W7211936314', 'wp-4291') },
      { h: 'How does the cell respond?', t: 'A drug binds a protein, but the whole cell reacts. We have started to predict how gene activity shifts after a drug or a genetic change. In the long run, we want to find drugs that slow aging.', p: P('wp-4355', 'wp-4356') },
    ],
  },
  {
    slug: 'reaction', art: 'reaction', name: 'Reactions',
    line: 'We predict how molecules react, and how to make the ones we want.',
    parts: [
      { h: 'Finding the path', t: 'Give ACE-Reaction the starting molecules and the products, and it looks for the steps in between. It combines simple chemical rules with quantum calculations, so nobody has to draw each step by hand.', p: P('wp-3816', 'wp-3833', 'wp-3843') },
      { h: 'Catching the transition state', t: 'Most reactions pass over an energy barrier. TSDiff predicts the structure at the top from a 2D drawing of the molecules. A second method prepares the starting structures for a conventional search.', p: P('wp-4211', 'wp-4251') },
      { h: 'Getting the geometry right', t: 'Quantum chemistry needs accurate structures, and these are slow to compute. R-DM starts from a rough structure and corrects it.', p: P('wp-4271') },
      { h: 'Can it be made?', t: 'DFRscore estimates how many steps it takes to make a molecule. BBAR assembles new molecules from chemical building blocks, so that they are easier to make.', p: P('wp-4187', 'wp-4158') },
    ],
  },
  {
    slug: 'materials', art: 'oled', name: 'Materials',
    line: 'We use computers to design OLED emitters and catalysts.',
    parts: [
      { h: 'Why blue OLEDs fade', t: 'Blue pixels wear out sooner than red and green ones. We study what electrons do to the molecules inside, and design emitters that should last longer.', p: P('wp-4205', 'wp-4273') },
      { h: 'Designing with little data', t: 'For most materials there are only a few measurements to learn from. One of our models still designed green OLED emitters, and experiments confirmed them.', p: P('wp-4277', 'wp-4236') },
      { h: 'Metals and catalysts', t: 'MetalloGen builds 3D structures of metal complexes automatically. We also use machine learning to choose metallocene catalysts for making plastics.', p: P('wp-4274', 'wp-4253') },
      { h: 'Our own quantum chemistry code', t: 'ACE-Molecule is an open-source package that we wrote for electronic structure calculations. We keep making it faster on graphics processors.', p: P('wp-3844', 'wp-4240', 'wp-4163') },
    ],
  },
];

// ---- news, translated from the Korean posts
export const posts = news
  .map((n) => { const file = (n.cover || '').split('/').pop()?.replace('.webp', '') ?? ''; const big = file && !file.startsWith('untitled'); return { ...n, t: n.title, y: n.year ?? +n.date.slice(0, 4), when: n.when ?? month(n.date), id: n.id, slug: newsSlug(n), card: big ? pic(`/a/c-${file.slice(-8)}.webp`, n.cover!) : '', wide: big ? pic(`/a/w-${file.slice(-8)}.webp`, n.cover!) : '', small: file && !big ? n.cover! : '' }; })
  .sort((a, b) => b.y - a.y);
export const when = (p: { when: string }) => p.when.replace(/ \d+(–\d+)?,/, '');

// ---- press, grouped by story
const S: [string[], string, string][] = [
  [['2026-08-kfold-release'], 'K-Fold is released', 'One model for proteins, drugs and nucleic acids'],
  [['2026-02-riemannian-denoising-model', '2026-02-신약-비용-시간', '2026-02-리만-확산-리만'], 'R-DM predicts stable molecular structures', 'The Riemannian denoising model'],
  [['2026-01-blue-oled-molecular-design'], 'Designing blue OLEDs', 'With KISTI'],
  [['2025-11-kfold-project-launch'], 'The K-Fold project begins', ''],
  [['2025-08-bind-drug-design'], 'BInD designs molecules to fit a protein', ''],
  [['2025-05-kaist-korean-llm-platform'], 'A Korean AI platform for medicine', ''],
  [['2024-04-interaction-guided-drug-design'], 'Drug design guided by protein interactions', ''],
  [['2022-05-pignet-protein-ligand'], 'PIGNet predicts how well a drug binds', ''],
  [['2022-03-aidd-center-director'], 'Prof. Kim becomes head of the AI drug discovery center', ''],
  [['2021-05-리튬-유기-하이브리드'], 'A lithium-organic hybrid battery', 'With Prof. Hye Ryung Byon’s lab'],
];
export function month(iso: string) { return new Date(iso + 'T00:00:00').toLocaleDateString('en-US', { year: 'numeric', month: 'long' }); }
const known = S.flatMap(([k]) => k);
const more = [...new Set(press.map((p) => p.story_key).filter((k) => !known.includes(k)))];
export const stories = [...S, [more, 'More coverage', ''] as (typeof S)[number]].filter(([k]) => press.some((p) => k.includes(p.story_key))).map(([k, title, sub]) => { const items = press.filter((p) => k.includes(p.story_key)).sort((a, b) => Number(b.lang === 'en') - Number(a.lang === 'en')); return { title, sub, items, last: items.map((i) => i.date).sort().pop()! }; })
  .sort((a, b) => b.last.localeCompare(a.last)).map((s) => ({ ...s, when: month(s.last) }));

// ---- people
const role = (r: string) => r.replace('Postdoctoral researcher, Innocore AI', 'Postdoc, Innocore AI').replace('Postdoctoral researcher', 'Postdoc').replace(', Chemistry', '').replace(', AX', ', AX');
const fix: Record<string, string> = { 'Automated reaction-pathway exploration representations, AI-driven molecular generation': 'Automated reaction-pathway exploration, AI-driven molecular generation' };
const first = (p: { role: string }) => +p.role.startsWith('Professor,');
export const lab = [...people].sort((a, b) => first(b) - first(a)).map((p, i) => ({
  name: p.name, ko: p.name_ko, alum: p.group === 'alumni', role: i === 0 ? 'Professor of Chemistry, KAIST' : role(p.role), topic: (fix[p.topic] ?? p.topic ?? '').replace(/\.$/, ''),
  pic: p.name === 'Seung Hwan Hong' || !p.photo ? '' : pic(`/a/q-${p.photo.split('/').pop()!.split('.')[0].slice(-8)}.webp`, p.photo), link: (p.links?.[0] as string) ?? '', timeline: p.timeline as { period: string; role: string }[],
}));
