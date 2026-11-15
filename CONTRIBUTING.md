# Team workflow

## Branches

| Branch | Purpose | Who pushes |
|---|---|---|
| `main` | Stable, demo-ready code only. This is what judges see. | Merged from `develop` via pull request only |
| `develop` | Integration branch: features come together and are tested here. | Merged from `feature/*` via pull request |
| `feature/satellite-engine` | `satellite.py`, NDVI series, cloud masking, zones, caching | Satellite & data engineer |
| `feature/water-balance` | `weather.py`, `waterbalance.py`, crop table, `rules.py` | Agronomy & model owner |
| `feature/advisor-voice` | FastAPI endpoints, LLM advisory, Urdu templates, TTS | Backend & AI/voice |
| `feature/frontend-map` | React app, map drawing, charts, status card | Frontend developer |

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
1. **Never push directly to `main`.** (The repo is private on a free plan, so GitHub cannot enforce this; it is a team agreement.)
2. Commit small and often: the commit history is our originality evidence for the judges.
3. Never commit `.env`, API keys, `venv/`, `node_modules/` or cache files (`.gitignore` covers these).
4. Run the tests before opening a pull request.
5. Add any new library, API or dataset to the Credits table in `README.md` in the same pull request.
