"""Enqueue: slow, 10 fast, slow, 10 fast. Watch how long fast tasks wait."""
import time

from tasks import fast, slow

n = 0
for _ in range(2):
    slow.delay(time.time())
    for _ in range(10):
        n += 1
        fast.delay(n, time.time())
print("enqueued 2 slow + 20 fast")
