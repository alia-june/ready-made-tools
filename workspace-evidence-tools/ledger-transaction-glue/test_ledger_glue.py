import sqlite3
import unittest
from contextlib import closing
import ledger_glue as g
from obligations import Refused

TX = 'a'*32


class Tests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)

    def test_normal_transitions(self):
        g.initialize(self.db); g.begin(self.db, TX)
        for i, state in enumerate(('CHILD_OBSERVED', 'CLEANUP_UNCERTAIN', 'REAP_OBSERVED', 'RESOURCES_RELEASED')):
            self.assertEqual(g.advance(self.db, TX, i, state), i+1)
            self.assertFalse(self.db.in_transaction)
        self.assertEqual(g.pending(self.db), ())
        self.assertEqual(self.db.execute('SELECT count(*) FROM history').fetchone(), (5,))

    def test_connection_modes(self):
        for kwargs in ({'autocommit': True}, {'autocommit': False}, {'isolation_level': None}):
            with closing(sqlite3.connect(':memory:', **kwargs)) as db:
                with self.assertRaisesRegex(Refused, 'CONNECTION_NOT_ADMITTED'): g.initialize(db)
                self.assertEqual(db.execute('SELECT name FROM sqlite_schema').fetchall(), [])

    def test_active_transaction_not_touched(self):
        self.db.execute('CREATE TABLE unrelated (value INTEGER)')
        self.db.execute('INSERT INTO unrelated VALUES (1)')
        with self.assertRaises(Refused): g.initialize(self.db)
        self.assertTrue(self.db.in_transaction)
        self.assertEqual(self.db.execute('SELECT * FROM unrelated').fetchall(), [(1,)])
        self.db.rollback()
        self.assertEqual(self.db.execute('SELECT * FROM unrelated').fetchall(), [])

    def test_initialize_failure_atomic(self):
        self.db.execute('CREATE TABLE history (fixture INTEGER)')
        with self.assertRaises(sqlite3.OperationalError): g.initialize(self.db)
        self.assertFalse(self.db.in_transaction)
        self.assertEqual(self.db.execute('SELECT name FROM sqlite_schema').fetchall(), [('history',)])

    def test_mutation_failure_and_stale(self):
        g.initialize(self.db); g.begin(self.db, TX)
        self.db.execute("CREATE TRIGGER fail BEFORE INSERT ON history WHEN NEW.revision=1 BEGIN SELECT RAISE(ABORT,'fixture'); END")
        with self.assertRaises(sqlite3.IntegrityError): g.advance(self.db, TX, 0, 'CHILD_OBSERVED')
        self.assertEqual(g.pending(self.db), ((TX,'INTENT',0),))
        self.assertFalse(self.db.in_transaction)
        self.db.execute('DROP TRIGGER fail')
        g.advance(self.db, TX, 0, 'SPAWN_UNCERTAIN')
        with self.assertRaises(Refused): g.advance(self.db, TX, 0, 'CHILD_OBSERVED')
        self.assertEqual(g.pending(self.db), ((TX,'SPAWN_UNCERTAIN',1),))


if __name__ == '__main__': unittest.main()
