"""One-off: apply r3 review fixes to the drawing builder."""
from pathlib import Path

p = Path("dispatch/DRW-0020/run/build_drawing.py")
t = p.read_text(encoding="utf-8")

subs = [
    # P2-5: W-11 negative_case — state the shape input explicitly.
    (
        '"config_digest 与 dispatch.requested 的两处事实互斥，走已登记的 E_TYPE_MISMATCH；"\n'
        '        "同一不对输入两次都拒、序列化逐字节稳定由 Receipt.test_c2/c3 断言（AC-173/c2、c3）",',
        '"形状负例：`config_digest` **不是字符串** → E_TYPE_MISMATCH；"\n'
        '        "AC-173/c2 的**业务**负例是“两边都是合法字符串但互不相等”，由 Receipt.test_c2 独立断言；"\n'
        '        "序列化逐字节稳定由 Receipt.test_c3 断言（AC-173/c3）",',
    ),
    # P2-4: T01/D-02 method names must match negative.cmd.
    (
        '"Types 类：c1…c4 四条 case 断言（业务码逐条点名），另加三条**形状错误**负例"\n'
        '            "（test_unknown_type_shape_rejected / test_kind_mismatch_shape_rejected / "\n'
        '            "test_skill_drift_reported）供 wiring 绑定已登记拒绝码；c4 经 `codist.doctor` 的检查表验证接线，"',
        '"Types 类：c1…c4 四条 case 断言（业务码逐条点名），另加三条**形状错误**负例"\n'
        '            "（test_worker_type_not_string_rejected / test_artifact_kind_not_string_rejected / "\n'
        '            "test_skill_drift_reported，与 W-01/W-02/W-03 的 negative.cmd 逐字一致）"\n'
        '            "供 wiring 绑定已登记拒绝码；c4 经 `codist.doctor` 的检查表验证接线，"',
    ),
    # P1-3: T06 must_not must allow the Docs class in the contract file.
    (
        '"不得改写已注册制品、图纸或评审报告；本任务只读它们、只写自己的收据与教学文档",',
        '"不得改写已注册制品、图纸或评审报告；本任务只读它们，写权限于契约测试文件里**新增的 Docs 类**、"\n'
        '        "自己的收据与教学文档，且不得改前五个任务已声明的断言",',
    ),
    # P2-6: §6 item 1 must not promise an automatic re-tighten.
    (
        "1. **码表债（§4.4）**：6 个 M7 阻塞码未登记进码表，本图负例绑定已登记的拒绝码。登记后 rev2 收紧。",
        "1. **码表债（§4.4）**：6 个 M7 业务码/阻塞码未登记进码表，本图负例绑定已登记的拒绝码。"
        "要让阻塞码成为负例绑定值，必须先改 `code_registry` 的登记口径（经审批的 schema 变更，"
        "归专门的码表任务/M8）；本图**不承诺**任何“登记后自动收紧”，rev2 怎么写由那次变更决定。",
    ),
]

for old, new in subs:
    if old not in t:
        print("MISS:", old[:70])
    t = t.replace(old, new)
p.write_text(t, encoding="utf-8")
print("done")
