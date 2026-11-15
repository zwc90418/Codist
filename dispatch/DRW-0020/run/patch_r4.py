"""One-off: r4 fixes — c4 real decision test, T06 contracts wording, §5.2 five-row refs."""
from pathlib import Path

p = Path("dispatch/DRW-0020/run/build_drawing.py")
t = p.read_text(encoding="utf-8")

subs = [
    # 1) AC-173/c4: keep the real case on this side as the *decision* function,
    #    not as a schema check on an empty value.
    (
        '"跑 Receipt 的 c1…c5：缺字段拒并列键、与 requested 配置摘要不一致拒、同输入两次序列化逐字节相同、"\n'
        '            "空/坏收据被拒（**接口面**，见 §5.3：完整“不得提交”由 DRW-0021 的 submit 门验收）、时间只取事件 at",',
        '"跑 Receipt 的 c1…c5：缺字段拒并列键、与 requested 配置摘要不一致拒、同输入两次序列化逐字节相同、"\n'
        '            "**没有收据的提交请求被 `require_receipt_for_submit` 拒**、时间只取事件 at",',
    ),
    (
        '"c4 本图只证接口面：`check_receipt` 对空收据与坏收据都返回拒绝；"\n'
        '            "“没有收据不得提交”的完整验收归 DRW-0021 的 Submit 类（§5.3），本图不宣称该 case 已整条通过、"',
        '"c4 提交请求不带收据（或收据与 requested 不符）时 `worker_receipt#require_receipt_for_submit` 返回拒绝，"\n'
        '            "带合法收据时放行；`Receipt.test_c4` 就是这条判定本身（不是“空值被 schema 拒”的替身）"',
    ),
    (
        '"空/坏收据 → `check_receipt` 拒绝（接口面；“不得提交”的完整验收归 DRW-0021 的 Submit）；"\n'
        '            "收据时间字段 = 事件封套 at",',
        '"无收据/坏收据 → `require_receipt_for_submit` 拒绝、合法收据放行；"\n'
        '            "收据时间字段 = 事件封套 at",',
    ),
    (
        '"把 c4 的接口测试当成整条 case 通过（提交入口根本没调用 `check_receipt` 也绿）："\n'
        '            "那是接口具备、验收未完成，不算完成",',
        '"把 c4 写成“空字典被 schema 校验拒”就算通过：判定看起来绿了，但提交请求带一份错收据仍能过，"\n'
        '            "那只是形状检查，不算完成",',
    ),
    # D-02 (receipt) shape + the interface-boundary note.
    (
        '"Receipt 类（c1…c5）：五态各一条断言，断言对象是拒绝码、缺键清单、两次序列化的字节相等、"\n'
        '            "时间字段与事件 at 相等",',
        '"Receipt 类（c1…c5）：五态各一条断言，断言对象是拒绝码、缺键清单、两次序列化的字节相等、"\n'
        '            "`require_receipt_for_submit` 的判放行/拒绝、时间字段与事件 at 相等；"\n'
        '            "另带 test_receipt_unknown_key_rejected / test_config_digest_not_string_rejected 两条形状负例",',
    ),
    # must_not: keep the prohibition, name the decision authority and the consumer.
    (
        '"不得允许“没有收据也能提交”，也不得把收据与 report.md 混成同一份散文",',
        '"不得让“没有收据也能提交”成立：判定在 `require_receipt_for_submit`，提交入口（DRW-0021 的 submit）"\n'
        '        "必须调它，绕过它即违例；也不得把收据与 report.md 混成同一份散文",',
    ),
    # 2) T06 declarations.contracts: allow the Docs class + its assertions.
    (
        '"name": "九类契约的集成入口",\n'
        '                "version": "@1",\n'
        '                "breaking": "否：本任务只复跑，不新增断言、不改任何一类的字段",',
        '"name": "九类契约的集成入口",\n'
        '                "version": "@1",\n'
        '                "breaking": "否：本任务在契约文件里新增 Docs 类与它的断言（不改 T01–T05 的既有断言），"\n'
        '                "并按类名复跑八个业务类",',
    ),
    # 3) §5.2 five-row cross references.
    (
        '"跨图改动④（§5.2 第 4 行）：把 worker_config#skill_drift 的三者比对接进 doctor 的检查清单，"',
        '"跨图改动⑤（§5.2 第 5 行）：把 worker_config#skill_drift 的三者比对接进 doctor 的检查清单，"',
    ),
    (
        '"另加：四类 worker 可发事件集合逐类列出且 doctor（复用 §5.2 第 4 行的接线）比对无遗漏、"',
        '"另加：四类 worker 可发事件集合逐类列出且 doctor（复用 §5.2 第 5 行的接线）比对无遗漏、"',
    ),
    (
        '"c4 四类 worker 可发事件集合逐类列出且 doctor（复用 §5.2 第 4 行的接线）比对无遗漏、"',
        '"c4 四类 worker 可发事件集合逐类列出且 doctor（复用 §5.2 第 5 行的接线）比对无遗漏、"',
    ),
    (
        '"dispatch/DRW-0020/T06/cross-drawing.md 存在且四条跨图改动各有属主与验收命令",',
        '"dispatch/DRW-0020/T06/cross-drawing.md 存在且 §5.2 的**五项**跨图改动各有属主、施工任务与验收命令",',
    ),
    (
        '"跑 Docs：docs/WORKER.md 存在、七节标题齐全且每节都有可复跑命令；"',
        '"跑 Docs：docs/WORKER.md 存在、七节标题齐全且每节都有可复跑命令；"\n'
        '            "cross-drawing.md 的五行覆盖 §5.2 全部五项跨图改动；"',
    ),
    (
        '"每节含一条 `{python}` 命令；cross-drawing.md 的 4 行分别指到 T01/T02/T03 的交付物与验收命令",',
        '"每节含一条 `{python}` 命令；cross-drawing.md 的 5 行分别指到 T01/T02/T03 的交付物与验收命令，"\n'
        '            "第 5 行的 doctor 接线不能漏",',
    ),
    (
        '"assert": "docs/WORKER.md 存在、七节标题齐全、每节含一条可复跑命令；"\n'
        '            "cross-drawing.md 的四行跨图改动各有属主、落点与验收命令",',
        '"assert": "docs/WORKER.md 存在、七节标题齐全、每节含一条可复跑命令；"\n'
        '            "cross-drawing.md 的五行为 §5.2 五项跨图改动各写属主、落点与验收命令",',
    ),
    (
        '"§5.2 四处跨图改动的**验收结果**清单：每行写落点文件、原属主、本图施工任务、"',
        '"§5.2 五项跨图改动的**验收结果**清单：每行写落点文件、原属主、本图施工任务、"',
    ),
    # 4) P3: disambiguate the second "§5.3" references (the interfaces section is 5.3).
    (
        '"`require_receipt_for_submit` 的判放行/拒绝、时间字段与事件 at 相等；"',
        '"`require_receipt_for_submit` 的判放行/拒绝、时间字段与事件 at 相等；"',
    ),
]

for old, new in subs:
    if old not in t:
        print("MISS:", old[:70].replace("\n", "\\n"))
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("done")
