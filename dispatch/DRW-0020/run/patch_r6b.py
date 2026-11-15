"""One-off: add W-15 for the new authority symbol; fix the last two "四处"."""
from pathlib import Path

p = Path("dispatch/DRW-0020/run/build_drawing.py")
t = p.read_text(encoding="utf-8")

subs = [
    (
        '"title": "集成收口：八个业务类逐条复跑、四处跨图改动核对与 M7 worker 教学增量（交叉）",',
        '"title": "集成收口：八个业务类逐条复跑、五处跨图改动核对与 M7 worker 教学增量（交叉）",',
    ),
    (
        '"集成任务必须最后：它要复跑全部七个入口的 e2e 与八个契约类，并把 §5.2 四处跨图改动的"',
        '"集成任务必须最后：它要复跑全部七个入口的 e2e 与八个契约类，并把 §5.2 五处跨图改动的"',
    ),
    # W-15: the new authority must be a wiring `to` (E_ORPHAN_AUTHORITY).
    (
        '''    (
        "W-12", "EP-06", "worker_runtime#worker_events",''',
        '''    (
        "W-15", "EP-05", "worker_receipt#require_receipt_for_submit",
        "{python} -m unittest tests.test_worker_contract.Receipt.test_c4",
        "提交请求不带收据（或收据与 requested 不符）：`require_receipt_for_submit` 返回拒绝，"
        "拒绝码 E_FIELD_MISSING（缺必填的收据）；合法收据放行由同一条 case 的另一半断言，"
        "提交入口是否调用它由 DRW-0021 的 Submit 验收（§5.3）",
        "E_FIELD_MISSING",
    ),
    (
        "W-12", "EP-06", "worker_runtime#worker_events",''',
    ),
]

for old, new in subs:
    if old not in t:
        print("MISS:", old[:60].replace("\n", "\\n"))
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("done")
