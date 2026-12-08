# 0006: GitHub free plan; protection lives on the Mac

- **Status:** accepted
- **Date:** 2026-11-27 · **By:** the user, on Claude's proposal

## Ruling
The repo stays private on GitHub's free plan. Branch protection on a private repo needs GitHub Pro, so the protection lives on each Mac: `hooks/harness-guard.py` blocks force-push, `reset --hard`, `clean -f`, deleting branches and throwing away uncommitted work in the repo; a permission rule denies `git push --force` everywhere; `hooks/sync.py` only fast-forwards.

## Why
GitHub's docs (checked 2026-11-27): protected branches and rulesets cover private repos only on Pro, Team or Enterprise.

## Reopen if
Someone else gets write access to the repo, or a force-push ever gets through.
