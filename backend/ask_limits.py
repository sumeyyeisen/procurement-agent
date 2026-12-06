"""Basit bellek içi istek sınırlayıcı: kötüye kullanımı ve API maliyetini sınırlar."""
import os
import time
from collections import defaultdict, deque


class LimitExceeded(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class AskLimiter:
    def __init__(self, per_minute=5, per_day=50, clock=time.time):
        self.per_minute = per_minute
        self.per_day = per_day
        self.clock = clock
        self.recent = defaultdict(deque)  # istemci -> son dakikadaki istek zamanları
        self.day = None
        self.day_count = 0

    def check(self, client: str) -> None:
        now = self.clock()
        today = int(now // 86400)
        if today != self.day:
            self.day, self.day_count = today, 0
        if self.day_count >= self.per_day:
            raise LimitExceeded("Günlük soru sınırına ulaşıldı. Yarın tekrar deneyin.")
        window = self.recent[client]
        while window and now - window[0] >= 60:
            window.popleft()
        if len(window) >= self.per_minute:
            raise LimitExceeded("Çok sık soru soruyorsunuz. Biraz bekleyin.")
        window.append(now)
        self.day_count += 1


limiter = AskLimiter(
    per_minute=int(os.getenv("ASK_PER_MINUTE", "5")),
    per_day=int(os.getenv("ASK_PER_DAY", "50")),
)
