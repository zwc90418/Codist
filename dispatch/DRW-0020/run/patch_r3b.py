"""One-off: r3 structural fixes — move `once` lifecycle to T03; split AC-173/c4 acceptance."""
from pathlib import Path

p = Path("dispatch/DRW-0020/run/build_drawing.py")
t = p.read_text(encoding="utf-8")

subs = [
    # --- P1-1a: T02/D-04 no longer writes started/ended; only parse_spec + initiator.
    (
        '"跨图改动③（§5.2 第 3 行）：`parse_spec` 接受 worker_type / artifact_kind / stage 三轴并原样写进 "\n'
        '            "dispatch.requested；`once` 在**跑 runner 之前**调用三轴门并写 dispatch.started、runner 结束后写 "\n'
        '            "dispatch.ended 并接单轮预算（超时落 outcome=timeout）；发起者不是督导即拒并写 capability.denied。"\n'
        '            "模块属主仍是 DRW-0016/T12，本图只加这几处接线、不改既有 payload 语义",\n'
        '            ["REQ-141", "REQ-146"], "T02",',
        '"跨图改动③a（§5.2 第 3 行）：`parse_spec` 接受 worker_type / artifact_kind / stage 三轴并原样写进 "\n'
        '            "dispatch.requested；发起者不是督导即拒并写 capability.denied。`once` 的三事件生命周期与预算"\n'
        '            "接线**不在这里**（它要等 T03 的事件闭集与形状就位，见 §5.2 第 4 行与 T03/D-07）。"\n'
        '            "模块属主仍是 DRW-0016/T12，本图只加这两处、不改既有 payload 语义",\n'
        '            ["REQ-141"], "T02",',
    ),
    # --- P1-1b: T02/C-02 expect drops the once-writes-started claim.
    (
        '"一次两制品被拒、worker 没有自判阶段的落点；三轴进 `dispatch.parse_spec` 与 `once` 的派发记录；"\n'
        '            "operator 直接发起被拒并留 capability.denied",',
        '"一次两制品被拒、worker 没有自判阶段的落点；三轴进 `dispatch.parse_spec` 的派发记录；"\n'
        '            "operator 直接发起被拒并留 capability.denied（`once` 的三事件接线归 T03，见 §5.2）",',
    ),
    (
        '"另加：`dispatch.parse_spec` 读入的三轴原样进 `dispatch.requested`，operator 直接发起被拒并写 "\n'
        '            "capability.denied（REQ-141 末句，不是 AC-166 的 case）"',
        '"另加：`dispatch.parse_spec` 读入的三轴原样进 `dispatch.requested`，operator 直接发起被拒并写 "\n'
        '            "capability.denied（REQ-141 末句，不是 AC-166 的 case）；`once` 写 started/ended 与预算由 T03 验收"',
    ),
    # --- P1-1c: T02 X-01 same split.
    (
        '"三轴原样进 dispatch.requested；operator 直接发起被拒并写 capability.denied；"',
        '"三轴原样进 dispatch.requested；operator 直接发起被拒并写 capability.denied；"\n'
        '            "（started/ended 与预算接线不在本任务，见 T03 的 Events）"',
    ),
    # --- P1-1d: T02 done_when.fail wording.
    (
        '"只在 worker_runtime 内部判三轴、不接 `dispatch.parse_spec`/`once`：单元绿了，"\n'
        '            "但真实派发记录里仍然没有三轴，不算完成",',
        '"只在 worker_runtime 内部判三轴、不接 `dispatch.parse_spec`：单元绿了，"\n'
        '            "但真实派发记录里仍然没有三轴，不算完成",',
    ),
    # --- P1-1e: T03 gets the `once` deliverable.
    (
        '        deliverable(\n'
        '            "D-06", "receipt", "dispatch/DRW-0020/T03/receipt.md",',
        '        deliverable(\n'
        '            "D-07", "artifact", "src/codist/dispatch.py",\n'
        '            "跨图改动③b（§5.2 第 4 行）：`once` 在**跑 runner 之前**写 dispatch.started、runner 结束后写 "\n'
        '            "dispatch.ended 并接单轮预算（超时落 outcome=timeout、该轮耗尽）；缺 started 的 ended 在入口被拒。"\n'
        '            "这一步排在 T03 的事件闭集与形状之后，因为两者都要先把 started/deferred 变成可写类型；"\n'
        '            "模块属主仍是 DRW-0016/T12，本图只加这几处接线、不改既有 payload 语义",\n'
        '            ["REQ-146"], "T03",\n'
        '            "T03 的跨图交付物：文件属主是 DRW-0016/T12（handover 已指名 dispatch），本图按 §5.2 施工并留前后 sha256",\n'
        '        ),\n'
        '        deliverable(\n'
        '            "D-06", "receipt", "dispatch/DRW-0020/T03/receipt.md",',
    ),
    # --- P1-2: AC-173/c4 split (interface vs full acceptance).
    (
        '"空/坏收据被拒（提交门的接口面，见 §5.3）、时间只取事件 at",',
        '"空/坏收据被拒（**接口面**，见 §5.3：完整“不得提交”由 DRW-0021 的 submit 门验收）、时间只取事件 at",',
    ),
    (
        '"c4 `check_receipt` 对空收据与坏收据都返回拒绝（提交入口是否调用它归 DRW-0021 的 Submit 类）、"',
        '"c4 本图只证接口面：`check_receipt` 对空收据与坏收据都返回拒绝；"\n'
        '            "“没有收据不得提交”的完整验收归 DRW-0021 的 Submit 类（§5.3），本图不宣称该 case 已整条通过、"',
    ),
    (
        '"无收据 → 不得提交；收据时间字段 = 事件封套 at",',
        '"空/坏收据 → `check_receipt` 拒绝（接口面；“不得提交”的完整验收归 DRW-0021 的 Submit）；"\n'
        '            "收据时间字段 = 事件封套 at",',
    ),
    (
        '"允许没有收据就提交（只在报告里写“收据见 gates.log”）：c4 绿也只是提示，不算完成",',
        '"把 c4 的接口测试当成整条 case 通过（提交入口根本没调用 `check_receipt` 也绿）："\n'
        '            "那是接口具备、验收未完成，不算完成",',
    ),
    # --- P1-1f: §5.2 rows 3/4 split.
    (
        '| 3 | 三轴进出派发入口：`parse_spec` 接受三轴、`once` 在 runner 前写 started / 之后写 ended 并接单轮预算、发起者判定 | `src/codist/dispatch.py` | DRW-0016/T12 | **T02** | `{python} -m unittest tests.test_worker_contract.Stage` + `.Events` |\n'
        '| 4 | doctor 的 worker 漂移检查接线 | `src/codist/doctor.py` | DRW-0019/T03 | **T01** | `{python} -m unittest tests.test_worker_contract.Types` |',
        '| 3 | 三轴进出派发入口：`parse_spec` 接受三轴、发起者判定 | `src/codist/dispatch.py` | DRW-0016/T12 | **T02** | `{python} -m unittest tests.test_worker_contract.Stage` |\n'
        '| 4 | `once` 的三事件接线：runner 前写 started、之后写 ended、接单轮预算（超时 timeout） | `src/codist/dispatch.py` | DRW-0016/T12 | **T03** | `{python} -m unittest tests.test_worker_contract.Events` |\n'
        '| 5 | doctor 的 worker 漂移检查接线 | `src/codist/doctor.py` | DRW-0019/T03 | **T01** | `{python} -m unittest tests.test_worker_contract.Types` |',
    ),
    (
        '排期：1 与 4 在 T01（最先）；3 在 T02；2 在 T03——这样 `Types` 要的三轴记录字段、`Stage` 要的\n'
        '`once` 路径、`Events` 要的事件闭集，分别在**消费它们之前**就位。',
        '排期：1 与 5 在 T01（最先）；2 与 4 在 T03（事件闭集先于 `once` 接线，同一任务内顺序由步骤固定）；\n'
        '3 在 T02。这样 `Types` 要的三轴记录字段、`Stage` 要的 `parse_spec` 形状、`Events` 要的事件闭集与\n'
        '`once` 路径，分别在**消费它们之前**就位，也不存在“T02 要用 T03 才交付的东西”。',
    ),
    # --- P1-1g: T03/D-05 cross ref text.
    (
        '"跨图改动②的 payload 形状（与 T01 的 D-05 同一文件、分段交付）',
        '"跨图改动②的 payload 形状（与 T01 的 D-05、T03 的 D-07 同一批交付，分段）',
    ),
]

for old, new in subs:
    if old not in t:
        print("MISS:", old[:70].replace("\n", "\\n"))
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("done")
