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


class Evaluation(unittest.TestCase):
    def setUp(self):
        self.now = 100
        self.db = Store(clock=lambda: self.now)

    def cmd(self, line):
        return execute(self.db, line)

    def test_strings_patterns_and_case(self):
        self.assertEqual(self.cmd('set food:1 "김치 볶음밥"'), 'OK')
        self.cmd('SET food:2 ""')
        self.cmd('SET Food:3 x')
        self.assertEqual(self.cmd('GET food:1'), "'김치 볶음밥'")
        self.assertEqual(self.cmd('GET food:2'), "''")
        self.assertEqual(self.cmd('GET food:3'), '(nil)')
        self.assertEqual(self.cmd('KEYS food:?'), ['food:1', 'food:2'])
        self.assertEqual(self.cmd('KEYS missing*'), [])
        self.assertEqual(self.cmd('DBSIZE'), 3)
        self.assertEqual(self.cmd('DEL food:2'), 1)
        self.assertEqual(self.cmd('EXISTS food:2'), 0)
        self.assertEqual(self.cmd('DBSIZE'), 2)

    def test_error_text_and_invalid_seconds(self):
        self.cmd('SET x 1')
        self.cmd('EXPIRE x 9')
        for line, error in [
            ('WHAT', "unknown command 'WHAT'"),
            ('GET', "wrong number of arguments for 'get' command"),
            ('SET a b c', "wrong number of arguments for 'set' command"),
            ('GET "x', 'invalid quoting'),
            ('INFO other', 'syntax error'),
        ]:
            with self.subTest(line=line):
                self.assertEqual(self.cmd(line), '(error) ERR ' + error)
        for value in ('1_0', '３', '1.5', 'abc', '""', '" 2"', '+2', '01',
                      str(2**63), str(-2**63 - 1)):
            with self.subTest(value=value):
                self.assertEqual(self.cmd('EXPIRE x ' + value),
                                 '(error) ERR value is not an integer or out of range')
                self.assertEqual(self.cmd('TTL x'), 9)

    def test_expire_boundaries(self):
        self.assertEqual(self.cmd('EXPIRE missing 3'), 0)
        for seconds in ('0', '-1', str(-2**63)):
            self.cmd('SET x v')
            self.assertEqual(self.cmd('TTL x'), -1)
            self.assertEqual(self.cmd('EXPIRE x ' + seconds), 1)
            self.assertEqual(self.cmd('TTL x'), -2)
        self.assertEqual(self.cmd('INFO memory'), 'used_memory:0\nmaxmemory:0\nevicted_keys:0')

    def test_expired_before_eviction(self):
        self.db = Store(4, clock=lambda: self.now)
        self.cmd('SET a 1')
        self.cmd('SET b 2')
        self.cmd('EXPIRE b 1')
        self.now += 0.75
        self.assertEqual(self.cmd('TTL b'), 1)
        self.now += 0.25
        self.cmd('SET c 3')
        self.assertEqual(self.cmd('KEYS *'), ['a', 'c'])
        self.assertEqual(self.cmd('INFO memory'), 'used_memory:4\nmaxmemory:4\nevicted_keys:0')

    def test_stale_timers_after_delete_and_overwrite(self):
        self.cmd('SET keep yes')
        for key in 'ab':
            self.cmd(f'SET {key} old')
            self.cmd(f'EXPIRE {key} 1')
        self.cmd('DEL a')
        self.cmd('SET a new')
        self.cmd('SET b new')
        self.cmd('EXPIRE b 3')
        self.now += 1
        self.assertEqual(self.cmd('GET a'), "'new'")
        self.assertEqual(self.cmd('TTL b'), 2)
        self.now += 2
        self.assertEqual(self.cmd('DBSIZE'), 2)
        self.assertEqual(self.cmd('EXISTS b'), 0)

    def test_timer_compaction_preserves_other_deadlines(self):
        for key in 'ab':
            self.cmd(f'SET {key} 1')
        self.cmd('EXPIRE b 2')
        a = self.db.index.find('a')
        for seconds in range(1, 10001):
            self.db.expire(a, seconds)
        self.assertLessEqual(len(self.db.timers), 2 * self.db.index.count + 64)
        self.now += 2
        self.assertEqual(self.cmd('TTL b'), -2)
        self.assertEqual(self.cmd('TTL a'), 9998)
        self.cmd('DEL a')
        self.assertEqual(self.db.timers, [])

    def test_lru_only_successful_reads_and_writes_move_keys(self):
        self.cmd('SET a 1')
        self.cmd('SET b 2')
        for cmd in ('GET z', 'EXISTS a', 'EXPIRE a 3', 'TTL a', 'KEYS *', 'INFO memory'):
            self.cmd(cmd)
            self.assertEqual(self.cmd('ORDER'), 'a → b')
        self.cmd('SET a 3')
        self.assertEqual(self.cmd('ORDER'), 'b → a')
        self.assertEqual(self.cmd('TTL a'), -1)

    def test_multiple_evictions_and_oom_atomicity(self):
        self.db = Store(6, clock=lambda: self.now)
        for k in 'abc':
            self.cmd(f'SET {k} 1')
        self.cmd('EXPIRE b 7')
        self.assertEqual(self.cmd('SET b 한글'),
                         "(error) OOM command not allowed when used memory > 'maxmemory'.")
        self.assertEqual(self.cmd('TTL b'), 7)
        self.assertEqual(self.cmd('ORDER'), 'a → b → c')
        self.assertEqual(self.cmd('SET d 한'), 'OK')
        self.assertEqual(self.cmd('ORDER'), 'c → d')
        self.assertEqual(self.cmd('INFO memory'), 'used_memory:6\nmaxmemory:6\nevicted_keys:2')
        self.now += 7
        self.assertEqual(self.cmd('DBSIZE'), 2)
        self.cmd('DEL d')
        self.assertEqual(self.cmd('INFO memory'), 'used_memory:2\nmaxmemory:6\nevicted_keys:2')

    def test_collision_and_exact_resize_threshold(self):
        index = self.db.index
        self.assertIs(index.bucket('A'), index.bucket('I'))
        for k in 'AIBCDE':
            self.db.put(k, k.lower())
        self.assertEqual(len(index.buckets), 8)
        original = index.find('I')
        self.cmd('SET F f')
        self.assertEqual(len(index.buckets), 16)
        self.assertIsNot(index.bucket('A'), index.bucket('I'))
        self.assertIs(index.find('I'), original)
        self.assertEqual(list(self.db.order()), list('AIBCDEF'))
        self.assertEqual(self.cmd('GET A'), "'a'")
        self.assertEqual(self.cmd('GET I'), "'i'")

    def test_links_after_move_delete_and_reinsert(self):
        for line in ('SET a 1', 'SET b 2', 'SET c 3', 'GET b', 'DEL c', 'SET a 2',
                     'DEL b', 'DEL a', 'SET z 4'):
            self.cmd(line)
            node = self.db.root
            for _ in range(self.db.index.count):
                self.assertIs(node.next.prev, node)
                node = node.next
                self.assertIs(self.db.index.find(node.key), node)
            self.assertIs(node.next, self.db.root)
            self.assertIs(self.db.root.prev, node)

    def test_max_seconds_and_empty_key(self):
        self.now = 0.25
        self.cmd('SET "" v')
        self.assertEqual(self.cmd('ORDER'), '""')
        self.assertEqual(self.cmd('EXPIRE "" ' + str(2**63 - 1)), 1)
        self.assertEqual(self.cmd('TTL ""'), 2**63 - 1)
        self.now += 1
        self.assertEqual(self.cmd('TTL ""'), 2**63 - 2)
