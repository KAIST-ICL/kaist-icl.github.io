import site from '../data/site.json';
import publications from '../data/publications.json';
import books from '../data/books.json';
import patents from '../data/patents.json';
import people from '../data/people.json';
import news from '../data/news.json';
import pages from '../data/pages.json';
import press from '../data/press.json';

export { site, publications, books, patents, people, news, pages, press };

export type Block =
  | { type: 'heading'; text: string; is_title?: boolean }
  | { type: 'text'; html: string; is_title?: boolean }
  | { type: 'image'; src: string; alt: string }
  | { type: 'gallery'; images: { src: string; alt: string }[] };

const base = import.meta.env.BASE_URL.replace(/\/$/, '');

/** Prefix a root-relative path with the configured base (needed for the sub-path preview). */
export function url(path: string): string {
  if (/^https?:/.test(path)) return path;
  return `${base}${path.startsWith('/') ? path : `/${path}`}` || '/';
}

export function stripHtml(html: string): string {
  return html.replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
}

export function excerpt(html: string, max = 200): string {
  const text = stripHtml(html);
  if (text.length <= max) return text;
  return `${text.slice(0, max).replace(/\s+\S*$/, '')}…`;
}

/** Short text blocks without sentence punctuation read as sub-headings in the migrated pages. */
export function looksLikeHeading(html: string): boolean {
  const text = stripHtml(html);
  return text.length > 0 && text.length <= 70 && !/[.!?。]\s*$/.test(text) && !/<a /.test(html);
}

export function formatDate(iso: string): string {
  const d = new Date(`${iso}T00:00:00`);
  return d.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' });
}

export function pageBySlug(slug: string) {
  return pages.find((p) => p.slug === slug);
}

export const topics = [
  { slug: 'reaction', page: 'intelligent-reaction-discovery', short: 'Reactions' },
  { slug: 'drug', page: 'intelligent-drug-discovery', short: 'Molecules' },
  { slug: 'materials', page: 'intelligent-materials-discovery', short: 'Materials' },
].map((t) => {
  const page = pageBySlug(t.page);
  const blocks = (page?.blocks ?? []) as Block[];
  const hero = blocks.find((b) => b.type === 'image') as Extract<Block, { type: 'image' }> | undefined;
  // Card summary: the first real paragraph (skip the title, sub-headings, short slogans and quotations).
  const texts = blocks.filter((b): b is Extract<Block, { type: 'text' }> => b.type === 'text' && !b.is_title);
  const isQuote = (html: string) => /^["“‘']/.test(stripHtml(html));
  const firstText =
    texts.find((b) => stripHtml(b.html).length >= 140 && !isQuote(b.html)) ?? texts.find((b) => !looksLikeHeading(b.html));
  return { ...t, title: page?.title ?? t.short, hero: hero?.src, summary: firstText ? excerpt(firstText.html, 220) : '', blocks };
});

export const published = publications.filter((p) => p.status === 'published');
export const preprints = publications.filter((p) => p.status === 'preprint');
export const years = [...new Set(published.map((p) => p.year))].sort((a, b) => (b ?? 0) - (a ?? 0));
export const professor = people[0];
export const current = people.filter((p) => p.group === 'current').slice(1);
export const alumni = people.filter((p) => p.group === 'alumni');

/** Route slug for a news post: WordPress stores percent-encoded Korean slugs; use an ASCII fallback. */
export function newsSlug(post: { slug: string; id: number | string }): string {
  const s = decodeURIComponent(post.slug);
  return /^[a-z0-9-]+$/i.test(s) ? s : `post-${post.id}`;
}
