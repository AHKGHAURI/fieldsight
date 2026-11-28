# Team workflow

## Branches

| Branch | Purpose | Who pushes |
|---|---|---|
| `main` | Stable, demo-ready code only. This is what judges see. | Merged from `develop` via pull request only |
| `develop` | Integration branch: features come together and are tested here. | Merged from `feature/*` via pull request |
| `feature/<short-name>` | One piece of work (e.g. the old `feature/satellite-engine`, `feature/water-balance`, `feature/advisor-voice`, `feature/frontend-map`) | Whoever does that work |

Every feature branch from the hackathon has been merged into `main` and deleted on 28 Nov 2026; the commits and
pull requests keep the full history. A merge or push to `main` redeploys the live demo on Vercel.

New piece of work? Branch off `develop`: `git switch develop && git pull && git switch -c feature/<short-name>`.
Bug fix on something already in `main`: `fix/<short-name>` from `develop`.

## Daily routine
```bash
git switch feature/<your-branch>
git pull origin develop          # pick up teammates' merged work
# ...work, test...
git add <files>
git commit -m "Short description of what changed"
git push
```
Then open a **pull request into `develop`** on GitHub and ask one teammate to review.

## Rules
1. **Never push directly to `main`.** (A team agreement; every push to `main` goes live on the demo site.)
2. Commit small and often: the commit history is our originality evidence for the judges.
3. Never commit `.env`, API keys, `venv/`, `node_modules/` or cache files (`.gitignore` covers these).
4. Run the tests before opening a pull request.
5. Add any new library, API or dataset to the Credits table in `README.md` in the same pull request.
