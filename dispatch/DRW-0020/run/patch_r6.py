"""One-off: r5 P2/P3 fixes — unify W-11 test name, add require_receipt_for_submit everywhere,
renumber the duplicate 5.3, replace leftover "四处" with "五处"."""
from pathlib import Path

p = Path("dispatch/DRW-0020/run/build_drawing.py")
t = p.read_text(encoding="utf-8")
subs = [
    # P2-2: W-11 command name must match the deliverable list.
    (
        '"{python} -m unittest tests.test_worker_contract.Receipt.test_config_digest_shape"',
        '"{python} -m unittest tests.test_worker_contract.Receipt.test_config_digest_not_string_rejected"',
    ),
    # P2-1a: interface table names the new authority.
    (
        '| `worker_receipt#check_receipt(receipt, requested)` | 返回“缺哪些键 / 与 config_digest 不一致”的拒绝清单；'
        '**没有收据 = 拒绝**（空值也走同一条判定） | DRW-0021 的 `submit` | 提交入口对空收据/坏收据都必须拒绝，'
        '命令在 DRW-0021 的 Submit 类 |',
        '| `worker_receipt#require_receipt_for_submit(submission, requested)` | 返回“提交请求有没有合法收据”的判定：'
        '无收据或收据与 requested 不符 → 拒绝，合法收据 → 放行（`check_receipt` 是它的前置形状校验） | '
        'DRW-0021 的 `submit` | 提交入口必须调用它；对无收据/坏收据都必须拒绝，命令在 DRW-0021 的 Submit 类 |',
    ),
    # P2-1b: T04/D-01 lists the new authority.
    (
        '"check_receipt：字段闭集（schema/worker_type/artifact/stage/review/gates/propose/config/budget/at/by）、"\n'
        '            "缺字段逐键列出、config_digest 与 dispatch.requested 一致性、review 三态（完整/not_applicable/pending）；"',
        '"check_receipt：字段闭集（schema/worker_type/artifact/stage/review/gates/propose/config/budget/at/by）、"\n'
        '            "缺字段逐键列出、config_digest 与 dispatch.requested 一致性、review 三态（完整/not_applicable/pending）；"\n'
        '            "require_receipt_for_submit：提交请求的收据判定（无收据/不符 → 拒、合法 → 放行），由 DRW-0021 的 submit 调用；"',
    ),
    # P2-1c: authority_of adds the symbol.
    (
        '"authority_of": [\n            "worker_receipt#check_receipt",\n            "worker_receipt#serialize",\n        ],',
        '"authority_of": [\n            "worker_receipt#check_receipt",\n            "worker_receipt#serialize",\n            "worker_receipt#require_receipt_for_submit",\n        ],',
    ),
    # P3: renumber the second 5.3 (module symbol split) to 5.4.
    ("### 5.3 三个模块的多任务符号分片", "### 5.4 三个模块的多任务符号分片"),
    # P3: leftover "四处" -> 五处 (title / order_reason / fail / must_not / table).
    ("八个契约类逐条复跑、四处跨图改动核对", "八个业务类逐条复跑、五处跨图改动核对"),
    ("并把 §5.2 四处跨图改动的验收结果收进一张清单", "并把 §5.2 五处跨图改动的验收结果收进一张清单"),
    ("把 §5.2 的四处跨图改动留给“以后”", "把 §5.2 的五处跨图改动留给“以后”"),
    ("不得把 §5.2 的四处跨图改动写成“已随本图完成”", "不得把 §5.2 的五处跨图改动写成“已随本图完成”"),
    ("### 5.2 四处跨图改动：本图施工、本图验收、不留“到时候再定”",
     "### 5.2 五处跨图改动：本图施工、本图验收、不留“到时候再定”"),
    ("这四处改动的文件**已有属主**", "这五处改动的文件**已有属主**"),
    ("四处都**不**改既有 payload 的语义", "五处都**不**改既有 payload 的语义"),
    ("这四处不是“等别人交付”", "这五处不是“等别人交付”"),
]
for old, new in subs:
    if old not in t:
        print("MISS:", old[:60].replace("\n", "\\n"))
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("done")
