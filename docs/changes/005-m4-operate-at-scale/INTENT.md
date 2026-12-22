# Intent: change 005 — M4, operate at scale

> **Status: proposed** — outline only, not part of [`SPEC.md`](../../SPEC.md) yet. No `PLAN.md` until changes 003 and 004 are accepted.
>
> Written 2026-12-22 (`PROMPT_LOG.md` #037) from the previous `SPEC.md` §11. The founding intent is [`000-founding/INTENT.md`](../000-founding/INTENT.md).

## Intent

Make private instances something a user can live with over time, and DevBox itself something a small team can operate.

## Problem

Once instances run in users' clouds (change 004), users need upgrades, backups and visibility into what their instances are doing; DevBox needs the same for itself.

## Proposed outcome

- More cloud adapters, built in order of user demand (Q33).
- Upgrades between releases with a pre-upgrade backup and rollback (FR-84 "upgrade").
- Scheduled backups to the user's own storage.
- Per-instance logs and metrics.
- OpenTelemetry, Prometheus and Grafana for DevBox itself (`TECH_STACK.md`).

## Affected users and systems

Users with private instances; the owner operating DevBox. New: further cloud adapters, backup jobs, an observability stack.

## Constraints

As in `SPEC.md` §1.7. Backups go to storage the user owns; DevBox does not host private instance data.

## Spec changes

When accepted, this change would add requirements from `FR-95` onward.

## Open questions

All of it: scope, order and requirements are to be written when changes 003 and 004 are accepted.
