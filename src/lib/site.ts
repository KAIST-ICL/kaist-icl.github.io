import site from '../data/site.json';
import publications from '../data/publications.json';
import books from '../data/books.json';
import patents from '../data/patents.json';
import people from '../data/people.json';
import news from '../data/news.json';
import press from '../data/press.json';

export { site, publications, books, patents, people, news, press };

/** Address of a news post: old Korean addresses get a plain one instead. */
export function newsSlug(post: { slug: string; id: number | string }): string {
  const s = decodeURIComponent(post.slug);
  return /^[a-z0-9-]+$/i.test(s) ? s : `post-${post.id}`;
}
