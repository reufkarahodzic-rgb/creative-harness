# 0002: Influee is download-only

- **Status:** accepted
- **Date:** 2026-11-25 · **By:** the user, who calls it their most important rule

## Ruling
Through the Influee connector Claude finds and downloads videos. Every verdict on a creator, application or video (approve, decline, accept, reject) stays with the user in Influee, whatever the task (CLAUDE.md, Law 3). `hooks/influee-guard.py` blocks those calls; `tests/test_influee_guard.py` checks it.

## Why
Verdicts reach creators and cost money and relationships; they are the user's alone.

## Reopen if
Only the user reopens it.
