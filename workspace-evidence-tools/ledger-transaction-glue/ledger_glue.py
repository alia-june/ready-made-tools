"""Research adapter for an exclusively owned SQLite obligation ledger."""
import sqlite3
import obligations as ledger


def require_connection(db):
    if (type(db) is not sqlite3.Connection
            or getattr(db, 'autocommit', 'UNAVAILABLE') is not sqlite3.LEGACY_TRANSACTION_CONTROL
            or db.isolation_level is None or db.in_transaction):
        raise ledger.Refused('CONNECTION_NOT_ADMITTED')


def _write(db, operation, *args):
    require_connection(db)
    db.execute('BEGIN IMMEDIATE')
    try:
        # The unchanged primitive commits or rolls back its context manager.
        return operation(db, *args)
    except BaseException:
        if db.in_transaction:
            db.rollback()
        raise


def initialize(db):
    return _write(db, ledger.initialize)


def begin(db, tx):
    return _write(db, ledger.begin, tx)


def advance(db, tx, expected_revision, target):
    return _write(db, ledger.advance, tx, expected_revision, target)


def pending(db):
    require_connection(db)
    return ledger.pending(db)
