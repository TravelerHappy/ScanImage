"""จำกัดจำนวนครั้งต่อผู้ใช้ กันไม่ให้คนเดียวใช้โควตาฟรีของทั้งเดือนจนเว็บถูกพัก

จำ IP แบบเข้ารหัสทางเดียวด้วยค่าสุ่มที่เปลี่ยนทุกครั้งที่เปิดเว็บ อยู่ในหน่วยความจำเท่านั้น และลบเมื่อหมดเวลา"""
import hashlib
import secrets
import time
from collections import deque


class Visits:
    def __init__(self, most, seconds):
        self.most, self.seconds = most, seconds
        self.salt, self.seen = secrets.token_bytes(16), {}

    def allow(self, address):
        """นับการใช้ครั้งนี้ คืน False ถ้าใช้ครบ most ครั้งใน seconds วินาทีที่ผ่านมาแล้ว"""
        now = time.monotonic()
        for key in [k for k, times in self.seen.items() if times[-1] < now - self.seconds]:
            del self.seen[key]
        times = self.seen.setdefault(hashlib.sha256(self.salt + address.encode()).digest(), deque())
        while times and times[0] < now - self.seconds:
            times.popleft()
        if len(times) >= self.most:
            return False
        times.append(now)
        return True
