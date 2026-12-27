import unittest
from main import Store, execute


class Checks(unittest.TestCase):
    def test_lru(self):
        db = Store(4)
        for cmd in ['SET A 1', 'SET B 2', 'GET A', 'SET C 3']:
            execute(db, cmd)
        self.assertEqual(list(db.order()), ['A', 'C'])
        self.assertEqual(execute(db, 'GET B'), '(nil)')
        self.assertEqual(execute(db, 'INFO memory'), 'used_memory:4\nmaxmemory:4\nevicted_keys:1')

    def test_ttl(self):
        now = 0
        db = Store(clock=lambda: now)
        db.put('a', '1')
        execute(db, 'EXPIRE a 1')
        execute(db, 'EXPIRE a 3')
        now = 1
        self.assertEqual(execute(db, 'TTL a'), 2)
        now = 3
        self.assertIsNone(db.get('a'))
        self.assertEqual((db.used, db.evicted), (0, 0))
        self.assertEqual(execute(db, 'TTL a'), -2)

    def test_resize_and_collision(self):
        db = Store()
        for i in range(1000):
            db.put(str(i), str(i*i))
        for i in range(1000):
            self.assertEqual(db.get(str(i)), str(i*i))
        self.assertEqual(len(db.index.buckets), 2048)
        self.assertEqual(len(list(db.order())), 1000)

    def test_overwrite(self):
        db = Store(4)
        db.put('a', '한')
        execute(db, 'EXPIRE a 5')
        self.assertIn('OOM', db.put('a', '한글'))
        self.assertEqual(db.get('a'), '한')
        db.put('a', 'x')
        self.assertEqual(execute(db, 'TTL a'), -1)
        self.assertEqual(db.used, 2)

    def test_commands(self):
        db = Store()
        for cmd, expected in [('SET a 1','OK'), ('EXISTS a',1), ('KEYS *',['a']),
                              ('DEL a',1), ('DEL a',0), ('DBSIZE',0)]:
            self.assertEqual(execute(db,cmd), expected)
        for cmd in ['GET', 'BAD', 'EXPIRE a x']:
            self.assertIn('(error) ERR', execute(db,cmd))
