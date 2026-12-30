# Intelligent Chemistry Lab website

Static site for the Intelligent Chemistry Lab (Department of Chemistry, KAIST), built with [Astro](https://astro.build) and plain CSS. Every page is generated from the JSON files in `src/data/`; there is no CMS and no server.

## Editing content

| What | File | Notes |
| --- | --- | --- |
| Papers, preprints | `src/data/publications.json` | `status` is `published` or `preprint`; `number` is the lab's running count; `venue` is "Journal volume, pages (year)" or "NeurIPS 2026"; `extra` (optional) is a short note such as "front cover"; `code` (optional) is the address of the code. One paper is one record: when a preprint comes out, change its record and put the DOI or the arXiv address of the preprint in `also` (optional list). `not_same` (optional list) holds addresses that look like this paper but are another one. The build stops if a paper is in the list twice |
| Books & chapters, patents | `src/data/books.json`, `src/data/patents.json` | |
| Members | `src/data/people.json` | `group` is `current` or `alumni`; photos in `public/images/people/`, portrait format, about 720 x 850 px, under 300 KB |
| News | `src/data/news.json` | `text` is a list of paragraphs; `when`, `where`, `list`, `link` and `photos` (more pictures under the text) are optional; photos in `public/images/news/` |
| Press coverage | `src/data/press.json` | one entry per article; articles with the same `story_key` stand together. Headings of the stories are in the list `S` in `src/lib/content.ts`; a new key appears under "More coverage" until it gets one |
| Research texts | `src/lib/content.ts` | the list `research` |
| Address, phone, links | `src/data/site.json` | |

Edit on GitHub (or locally), open a pull request, merge: the site rebuilds automatically.

## Automation (GitHub Actions)

- `ci.yml` builds every push and pull request and uploads `dist/` as an artifact.
- `weekly-publications.yml` asks OpenAlex and arXiv every Monday (09:00 KST), adds new lab papers to `src/data/publications.json`, turns preprints that came out into published papers, fills in volume and page when the journal has them, and commits straight to `main`. If the title of a paper changed, the job compares the two abstracts; when they do not match, it changes nothing and opens an issue. A conference paper is recognized by the arXiv comment, so write "NeurIPS 2026" there after acceptance; without it, edit the record by hand.
- `weekly-press.yml` queries Google News RSS every Monday (10:00 KST), adds new coverage to `src/data/press.json` and commits straight to `main`.
- `pages.yml` deploys to GitHub Pages after every push to `main` and after the weekly jobs, once the repository variable `SITE_LIVE` is `true`. It can also be started by hand.

There is no review gate (decided 2026-10-28): wrong matches are fixed after the fact. The run summary and the commit message list what was added; to undo, edit the JSON file or `git revert` the bot commit. Rules applied automatically: only papers with a lab co-author (professor-only papers are left in the summary), official publisher records count as published and preprint servers as preprints; press items must pass the outlet and keyword rules in `scripts/automation/press-rules.json`.

## Address

The site is at https://kaist-icl.github.io. To move it to wooyoun.kaist.ac.kr: set the custom domain in Settings > Pages, point the KAIST DNS record (CNAME) to `kaist-icl.github.io`, and change `site` in `astro.config.mjs`.

## Local development

```sh
npm install
npm run dev      # http://localhost:4321
npm run build    # output in dist/
```

## Drawings and photos

- `public/scenes/dots.html` is the moving drawing on the first page. Edit this file directly.
- `src/scripts/band.js` holds the drawings on top of the other pages, one function per page (`art`).
- `tools/prep.py` makes the cropped portraits and photos in `public/a/`; the face positions are in `tools/faces.txt`. A new photo also works without it.
