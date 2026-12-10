"""SQLite protects stored versions even from Core/bulk UPDATE statements."""
IMMUTABLE_VERSION_SQL = """
CREATE TRIGGER IF NOT EXISTS boq_versions_no_update
BEFORE UPDATE ON boq_versions
BEGIN
    SELECT RAISE(ABORT, 'BOQVersion snapshots are immutable');
END
"""
