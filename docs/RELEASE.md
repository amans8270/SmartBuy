# Releases

GitHub Releases are created automatically when a version tag is pushed.

## Prerequisites

1. Bump versions in lockstep (or intentionally):
   - `pyproject.toml` → `[project].version`
   - `frontend/package.json` → `"version"` (optional consistency)
2. Commit the version bump on `master`.
3. Tag must match backend version: `vX.Y.Z` ↔ `pyproject.toml` version `X.Y.Z`.

## Cut a release

```powershell
# 1. Ensure clean tree and up-to-date master
git checkout master
git pull origin master

# 2. Edit versions (example: 0.1.0 → 0.2.0) in:
#    - pyproject.toml
#    - frontend/package.json  (recommended)

git add pyproject.toml frontend/package.json
git commit -m "chore(release): v0.2.0"
git push origin master

# 3. Tag and push (triggers .github/workflows/release.yml)
git tag -a v0.2.0 -m "v0.2.0"
git push origin v0.2.0
```

## What the workflow does

- Runs on tags matching `v*.*.*`
- Fails if tag version ≠ `pyproject.toml` version
- Opens a GitHub Release with generated notes + commit list
- Marks prerelease if the tag contains a hyphen (e.g. `v1.0.0-rc.1`)

## Manual release (UI)

GitHub → **Releases** → **Draft a new release** → choose/create tag `vX.Y.Z`.

Prefer the tag-push flow so version checks stay enforced.
