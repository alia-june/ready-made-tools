import sqlite3
import tempfile
import unittest
from pathlib import Path
from obligations import initialize, begin, advance, pending, Refused, TRANSITIONS

TX = 'a'*32


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)/'ledger.sqlite'
        self.db = sqlite3.connect(self.path)
        self.addCleanup(self.db.close)
        initialize(self.db)
        begin(self.db, TX)

    def test_complete(self):
        for i, target in enumerate(('CHILD_OBSERVED','REAP_OBSERVED','RESOURCES_RELEASED')):
            self.assertEqual(advance(self.db, TX, i, target), i+1)
        self.assertEqual(pending(self.db), ())
        self.assertEqual(self.db.execute('SELECT count(*) FROM history').fetchone(), (4,))

    def test_uncertain_reopen(self):
        advance(self.db, TX, 0, 'SPAWN_UNCERTAIN')
        self.db.close()
        with sqlite3.connect(self.path) as reopened:
            self.assertEqual(pending(reopened), ((TX,'SPAWN_UNCERTAIN',1),))
            with self.assertRaises(Refused): advance(reopened, TX, 1, 'RESOURCES_RELEASED')
            advance(reopened, TX, 1, 'CHILD_OBSERVED')
            advance(reopened, TX, 2, 'CLEANUP_UNCERTAIN')
            self.assertEqual(pending(reopened), ((TX,'CLEANUP_UNCERTAIN',3),))

    def test_duplicate_and_stale(self):
        with self.assertRaises(sqlite3.IntegrityError): begin(self.db, TX)
        advance(self.db, TX, 0, 'CHILD_OBSERVED')
        with self.assertRaises(Refused): advance(self.db, TX, 0, 'REAP_OBSERVED')
        self.assertEqual(pending(self.db), ((TX,'CHILD_OBSERVED',1),))

    def test_history_failure_rolls_back(self):
        self.db.execute("CREATE TRIGGER refuse_history BEFORE INSERT ON history WHEN NEW.revision=1 BEGIN SELECT RAISE(ABORT,'synthetic failure'); END")
        with self.assertRaises(sqlite3.IntegrityError): advance(self.db, TX, 0, 'CHILD_OBSERVED')
        self.assertEqual(pending(self.db), ((TX,'INTENT',0),))
        self.assertEqual(self.db.execute('SELECT count(*) FROM history').fetchone(), (1,))

    def test_transition_matrix(self):
        allowed = {('INTENT','SPAWN_UNCERTAIN'),('INTENT','NO_CHILD_OBSERVED'),('INTENT','CHILD_OBSERVED'),('SPAWN_UNCERTAIN','CHILD_OBSERVED'),('SPAWN_UNCERTAIN','NO_CHILD_OBSERVED'),('CHILD_OBSERVED','CLEANUP_UNCERTAIN'),('CHILD_OBSERVED','REAP_OBSERVED'),('CLEANUP_UNCERTAIN','REAP_OBSERVED'),('NO_CHILD_OBSERVED','RESOURCES_RELEASED'),('REAP_OBSERVED','RESOURCES_RELEASED')}
        for state in TRANSITIONS:
            for target in TRANSITIONS:
                with self.subTest(state=state,target=target):
                    self.db.execute('UPDATE obligations SET state=?, revision=0 WHERE tx=?',(state,TX))
                    self.db.execute('DELETE FROM history WHERE revision>0')
                    self.db.commit()
                    if (state,target) in allowed:
                        self.assertEqual(advance(self.db, TX, 0, target), 1)
                    else:
                        with self.assertRaises(Refused): advance(self.db, TX, 0, target)
                        self.assertEqual(self.db.execute('SELECT state,revision FROM obligations WHERE tx=?',(TX,)).fetchone(),(state,0))

    def test_types_and_unknown(self):
        for rev in (True,-1,2**63,'0'):
            with self.assertRaises(Refused): advance(self.db, TX, rev, 'CHILD_OBSERVED')
        with self.assertRaises(Refused): advance(self.db, 'b'*32, 0, 'CHILD_OBSERVED')
        with self.assertRaises(Refused): begin(self.db, 'bad')

    def test_fabricated_claim_limit(self):
        # No external witness: caller can assert no child and release without proof.
        advance(self.db, TX, 0, 'NO_CHILD_OBSERVED')
        advance(self.db, TX, 1, 'RESOURCES_RELEASED')
        self.assertEqual(pending(self.db), ())

if __name__ == '__main__': unittest.main()
