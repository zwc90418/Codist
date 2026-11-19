"""全仓唯一可读墙钟的模块。需要墙钟时间只能调用本模块。

用于判定的时间须由调用方显式传入（R22）。
"""

import time
from datetime import datetime, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def now_ms() -> int:
    return int(time.time() * 1000)


def now_epoch() -> float:
    return time.time()
