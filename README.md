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
| Research and story pages | `src/data/pages.json` | block content migrated from the old site |
| Lab name, address, nav, join-us lead sentence | `src/data/site.json` | |

Edit on GitHub (or locally), open a pull request, merge: the site rebuilds automatically.

## Automation (GitHub Actions)

- `ci.yml` builds every push and pull request and uploads `dist/` as an artifact.
- `weekly-publications.yml` queries OpenAlex every Monday (09:00 KST), adds new lab papers to `src/data/publications.json` and commits straight to `main`.
- `weekly-press.yml` queries Google News RSS every Monday (10:00 KST), adds new coverage to `src/data/press.json` and commits straight to `main`.
- `pages.yml` deploys to GitHub Pages: manual while the site is private, and called by the two weekly workflows after they commit (bot pushes do not trigger `push` workflows). When Pages is enabled, or the repository variable `SITE_LIVE` is `true`, each bot commit is deployed in the same run.

There is no review gate (decided 2026-10-28): wrong matches are fixed after the fact. The run summary and the commit message list what was added; to undo, edit the JSON file or `git revert` the bot commit. Rules applied automatically: only papers with a lab co-author (professor-only papers are left in the summary), official publisher records count as published and preprint servers as preprints; press items must pass the outlet and keyword rules in `scripts/automation/press-rules.json`.

## Local development

```sh
npm install
npm run dev      # http://localhost:4321
npm run build    # output in dist/
```

## Private preview build

`PREVIEW_BASE=/some-slug npm run build` builds the site under a sub-path for the private preview server. Preview builds also render a small "design options" panel (accent colour, heading typeface) in the bottom-right corner; production builds (no `PREVIEW_BASE`) omit it.
