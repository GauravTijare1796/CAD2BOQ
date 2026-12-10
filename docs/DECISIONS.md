# Deliberate scope decisions

## Step 9: local SQLite release (2026-12-11)

The release uses local SQLite. Docker, PostgreSQL and Alembic are excluded
deliberately, replacing the original Step 9 deployment/migration scope.
SQLAlchemy keeps a later PostgreSQL move possible, but PostgreSQL compatibility
is untested. No PostgreSQL parity or container readiness is claimed.
The existing tested SQLite schema upgrade path remains in use.

Step 9 is delivered as four separately reviewed slices: stored-version PDF,
Windows setup, live isolated end-to-end script, and final documentation/benchmark.
Git writes remain user-managed.

Selected-version Excel and PDF both require completed review and a non-stale BOQ.
They project the requested immutable snapshot; neither export regenerates it.
An older selected version remains exportable once the current review/BOQ gate is
satisfied. Reads of historical snapshots remain available for inspection.
