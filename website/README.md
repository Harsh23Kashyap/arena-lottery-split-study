# website

The study's site: a first screen with the primary result, an explorer of saved resampled worlds that compares the two split rules, the readings and the methods. Vite and TypeScript; every number on the page comes from `public/data.json`, which `build/project_data.py` writes from validated results only.

- `npm ci`, then `npm run build` (projects the data, draws the figures, writes `dist/`).
- `npm run check`: compares every field of `dist/data.json` with `claims.json` and `results/`.
- `npm run preview`: serves `dist/` on 127.0.0.1.
- `python3 tools/check_export.py <world-record.json>`: checks a world record downloaded from the explorer against the shipped data.
- Environment variables: `SITE_URL` (canonical and og:image base) and `SITE_BASE` (path the host serves the site under, default `./`).

Design notes: `UI-SPEC.md`, `TASTE_REVIEW.md`, `UNSLOP_REVIEW.md`. The kit files under `public/assets/` are copied unchanged from tasteskill 2.5.1 (MIT); see `../THIRD_PARTY_NOTICES.md`.
