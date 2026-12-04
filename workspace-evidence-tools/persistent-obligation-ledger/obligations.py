"""Synthetic cleanup-obligation ledger. No process or recovery authority."""
import re
import sqlite3

TRANSITIONS = {
    'INTENT': {'SPAWN_UNCERTAIN', 'NO_CHILD_OBSERVED', 'CHILD_OBSERVED'},
    'SPAWN_UNCERTAIN': {'CHILD_OBSERVED', 'NO_CHILD_OBSERVED'},
    'CHILD_OBSERVED': {'CLEANUP_UNCERTAIN', 'REAP_OBSERVED'},
    'CLEANUP_UNCERTAIN': {'REAP_OBSERVED'},
    'NO_CHILD_OBSERVED': {'RESOURCES_RELEASED'},
    'REAP_OBSERVED': {'RESOURCES_RELEASED'},
    'RESOURCES_RELEASED': set(),
}


class Refused(ValueError):
    pass


def ident(value):
    if type(value) is not str or re.fullmatch('[0-9a-f]{32}', value) is None:
        raise Refused('INVALID_TRANSACTION')


def initialize(db):
    """Trusted caller supplies a new, owned scratch SQLite connection."""
    with db:
        db.execute('CREATE TABLE obligations (tx TEXT PRIMARY KEY, state TEXT NOT NULL, revision INTEGER NOT NULL)')
        db.execute('CREATE TABLE history (tx TEXT NOT NULL, revision INTEGER NOT NULL, state TEXT NOT NULL, PRIMARY KEY(tx,revision))')


def begin(db, tx):
    ident(tx)
    with db:
        db.execute('INSERT INTO obligations VALUES (?, ?, 0)', (tx, 'INTENT'))
        db.execute('INSERT INTO history VALUES (?, 0, ?)', (tx, 'INTENT'))


def advance(db, tx, expected_revision, target):
    ident(tx)
    if type(expected_revision) is not int or not 0 <= expected_revision < 2**63-1:
        raise Refused('INVALID_REVISION')
    if type(target) is not str or target not in TRANSITIONS:
        raise Refused('INVALID_STATE')
    with db:
        row = db.execute('SELECT state,revision FROM obligations WHERE tx=?', (tx,)).fetchone()
        if row is None or row[1] != expected_revision:
            raise Refused('STALE_OR_UNKNOWN')
        state, revision = row
        if state not in TRANSITIONS or target not in TRANSITIONS[state]:
            raise Refused('TRANSITION_DENIED')
        changed = db.execute('UPDATE obligations SET state=?,revision=? WHERE tx=? AND revision=? AND state=?',
                             (target, revision+1, tx, revision, state)).rowcount
        if changed != 1:
            raise Refused('CONCURRENT_CHANGE')
        db.execute('INSERT INTO history VALUES (?, ?, ?)', (tx, revision+1, target))
    return revision+1


def pending(db):
    """Return observations requiring review, never process identifiers or actions."""
    return tuple(db.execute('SELECT tx,state,revision FROM obligations WHERE state != ? ORDER BY tx', ('RESOURCES_RELEASED',)))
