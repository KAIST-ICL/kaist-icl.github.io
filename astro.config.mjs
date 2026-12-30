// @ts-check
import { defineConfig } from 'astro/config';
export default defineConfig({
  site: 'https://kaist-icl.github.io', // change to https://wooyoun.kaist.ac.kr on the day that address points here
  // addresses of the old WordPress site; /paper/, /members/ and the rest are caught in 404.astro
  redirects: {
    '/people/alumni': '/people/#alumni', '/our-family-past': '/people/#alumni', '/our-family-future': '/people/', '/future': '/research/',
    '/our-research-topics': '/research/', '/intelligent-reaction-discovery': '/research/reaction/', '/intelligent-drug-discovery': '/research/drug/', '/intelligent-materials-discovery': '/research/materials/',
    '/our-research-paper': '/publications/', '/our-research-books': '/publications/',
    '/news-event': '/news/', '/category/news-event': '/news/', '/category/memories': '/news/', '/category/member/current': '/people/', '/category/member/alumni': '/people/#alumni', '/memory': '/news/', '/our-family-memory': '/news/',
    '/news/sungwoo-kang-successfully-completed-his-ph-d-defense-6': '/news/sungwoo-kang-successfully-completed-his-ph-d-defense-5/', '/news/유연하고-가벼운-하이브리드-전지-개발': '/news/post-wp-4013/',
  },
});
