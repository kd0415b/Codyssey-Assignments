"""키로 찾는 해시맵과 사용 순서를 기억하는 이중 연결 리스트."""
import heapq
import time

NS_PER_SECOND = 1_000_000_000


class Node:
    def __init__(self, key, data):
        self.key = key
        self.data = data
        self.prev = self.next = None
        self.deadline = None

    def size(self):
        return len(self.key.encode()) + len(self.data.encode())


class HashMap:
    def __init__(self):
        self.buckets = [[] for _ in range(8)]
        self.count = 0

    def bucket(self, key):
        number = 0
        for byte in key.encode():
            number = (number * 31 + byte) % len(self.buckets)
        return self.buckets[number]

    def find(self, key):
        for node in self.bucket(key):
            if node.key == key:
                return node
        return None

    def insert(self, node):
        self.bucket(node.key).append(node)
        self.count += 1
        if self.count > len(self.buckets) * 0.75:
            old = self.buckets
            self.buckets = [[] for _ in range(len(old) * 2)]
            for chain in old:
                for item in chain:
                    self.bucket(item.key).append(item)

    def remove(self, node):
        self.bucket(node.key).remove(node)
        self.count -= 1


class Store:
    def __init__(self, limit=0, clock=None):
        if limit < 0:
            raise ValueError('maxmemory는 0 이상이어야 합니다.')
        self.index = HashMap()
        self.root = Node('', '')  # 양 끝을 연결하는 기준점
        self.root.next = self.root.prev = self.root
        self.used = self.evicted = 0
        self.limit = limit
        # 테스트용 시계는 초 단위다. 긴 TTL도 정밀도를 잃지 않게 정수로 계산한다.
        self.now_ns = time.monotonic_ns if clock is None else lambda: round(clock() * NS_PER_SECOND)
        self.timers = []

    def unlink(self, node):
        node.prev.next = node.next
        node.next.prev = node.prev

    def touch(self, node):
        if node.prev is not None:
            self.unlink(node)
        node.prev, node.next = self.root.prev, self.root
        node.prev.next = self.root.prev = node

    def remove(self, node):
        self.index.remove(node)
        self.unlink(node)
        self.used -= node.size()
        self._compact_timers()

    def _compact_timers(self):
        """갱신·삭제로 무효가 된 예약이 쌓일 때만 현재 키로 힙을 다시 만든다."""
        if not self.index.count:
            self.timers.clear()
        elif len(self.timers) > 2 * self.index.count + 64:
            self.timers = [(n.deadline, n.key) for n in self._nodes()
                           if n.deadline is not None]
            heapq.heapify(self.timers)

    def purge(self):
        now = self.now_ns()
        while self.timers and self.timers[0][0] <= now:
            deadline, key = heapq.heappop(self.timers)
            node = self.index.find(key)
            if node and node.deadline == deadline:
                self.remove(node)
        return now

    def get(self, key):
        self.purge()
        node = self.index.find(key)
        if node is None:
            return None
        self.touch(node)
        return node.data

    def put(self, key, data):
        self.purge()
        node = Node(key, data)
        if self.limit and node.size() > self.limit:
            return "(error) OOM command not allowed when used memory > 'maxmemory'."
        old = self.index.find(key)
        if old:
            self.remove(old)
        self.index.insert(node)
        self.touch(node)
        self.used += node.size()
        while self.limit and self.used > self.limit:
            self.remove(self.root.next)
            self.evicted += 1
        return 'OK'

    def expire(self, node, seconds):
        if node is None:
            return 0
        if seconds <= 0:
            self.remove(node)
        else:
            node.deadline = self.now_ns() + seconds * NS_PER_SECOND
            heapq.heappush(self.timers, (node.deadline, node.key))
            self._compact_timers()
        return 1

    @staticmethod
    def ttl(node, now):
        if node is None:
            return -2
        if node.deadline is None:
            return -1
        remaining = node.deadline - now
        return (remaining + NS_PER_SECOND - 1) // NS_PER_SECOND

    def _nodes(self):
        node = self.root.next
        while node is not self.root:
            yield node
            node = node.next

    def order(self):
        for node in self._nodes():
            yield node.key
