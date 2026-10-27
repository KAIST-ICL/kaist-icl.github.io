# Intelligent Chemistry Lab website

Static site for the Intelligent Chemistry Lab (Department of Chemistry, KAIST), built with [Astro](https://astro.build) and Tailwind CSS. Every page is generated from the JSON files in `src/data/`; there is no CMS and no server.

## Editing content

| What | File | Notes |
| --- | --- | --- |
| Papers, preprints | `src/data/publications.json` | `status` is `published` or `preprint`; `number` is the lab's running count |
| Books & chapters, patents | `src/data/books.json`, `src/data/patents.json` | |
| Members | `src/data/people.json` | professor first; `group` is `current` or `alumni`; photos in `public/images/people/` |
| News & memories | `src/data/news.json` | `blocks` of text/image; photos in `public/images/news/` |
| Press coverage | `src/data/press.json` | one entry per article |
| Research/story/join pages | `src/data/pages.json` | block content migrated from the old site |
| Lab name, address, nav | `src/data/site.json` | |

Edit on GitHub (or locally), open a pull request, merge: the site rebuilds automatically.

## Automation (GitHub Actions)

- `ci.yml` builds every push and pull request and uploads `dist/` as an artifact.
- `weekly-publications.yml` queries OpenAlex every Monday and opens a pull request with new candidate papers.
- `weekly-press.yml` queries Google News RSS every Monday and opens a pull request with new press candidates.
- `pages.yml` deploys to GitHub Pages (manual until the site goes public).

Policy for merging candidates: only lab co-authored papers; official publisher records count as published, preprint servers as preprints.

## Local development

```sh
npm install
npm run dev      # http://localhost:4321
npm run build    # output in dist/
```

## Private preview build

`PREVIEW_BASE=/some-slug npm run build` builds the site under a sub-path for the private preview server. Preview builds also render a small "design options" panel (accent colour, heading typeface) in the bottom-right corner; production builds (no `PREVIEW_BASE`) omit it.
