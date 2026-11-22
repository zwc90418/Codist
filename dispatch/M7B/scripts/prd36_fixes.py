import json
from pathlib import Path

from codist.canonical import prd_digest, prd_hash
from codist.prd_parse import parse_document
from codist.prd_registration import _replace_machine_block

p = Path("prd/PRD-0001.md")
text = p.read_text(encoding="utf-8")
block, findings = parse_document(text)
assert block is not None and not findings, findings

reqs = {r["req_id"]: r for r in block["requirements"]}
acs = {a["ac_id"]: a for a in block["acceptance"]}

reqs["REQ-153"]["statement"] = (
    reqs["REQ-153"]["statement"]
    + " cone.inputs 的每一项必须能在账本找到对应 (kind,id,rev,hash) 的注册事件；"
    "无事件即 degraded_unknown 或拒绝，不得用重算后的自洽 sha256 冒充已注册输入。"
)
reqs["REQ-154"]["statement"] = (
    reqs["REQ-154"]["statement"]
    + " 切片只比较已导出的消费面：ARCH 取 components[].req_refs 并集及关联 AC，"
    "图纸取 scope，PRD 取全集，里程碑取 plan_digest；只改不导出字段"
    "（例如 ARCH layers 改了但 req_refs 不变，或图纸未导出正文）不判 stale。"
)
reqs["REQ-155"]["statement"] = (
    reqs["REQ-155"]["statement"]
    + " hold 只冻结与待对齐集合相交的常规 build/fix 与派工；补录或升版 impact@2、"
    "align amend、对齐任务派工与收口不受 hold 阻塞，但仍分别受 ARCH 注册、签名、"
    "P0/P1 债务与 retires 判定约束。declarations.retires 的四种谓词固定为："
    "absent_symbol{path,symbol}、absent_literal{path,literal}（literal 长度不少于 3）、"
    "absent_file{path}、additive_only（仅新增）；字段缺失即拒。注册时仅对 align 任务"
    "认领的目标 AC 豁免 E_AC_UNREACHABLE，同图其他 AC 不豁免；收口时目标 AC 必须实跑通过。"
)
reqs["REQ-66"]["statement"] = (
    reqs["REQ-66"]["statement"]
    + " out_of_scope 条目变化时 changed_refs 只点名该条目本身，不得把全量 REQ 标失效。"
)

acs["AC-179"]["criterion"] = (
    "冲击锥钉死输入（由 T3 交付后生效）：c1 T0 首对 @1 升 @2 后 impact_cone check 通过且新建 @1 被拒；"
    "c2 cone.inputs 乱序重排后 sha256 稳定；c3 记录后改源码或注册无关新图 check 仍 0；"
    "c4 删除被旧图认领的 REQ 按旧并新认领不判 degraded_unknown，两侧均空才判 degraded_unknown；"
    "c5 篡改 sha256、把 inputs 换成未注册版本并重算自洽 sha256、漏答二阶或证据路径缺失均精确拒绝退 2。"
)
acs["AC-180"]["criterion"] = (
    acs["AC-180"]["criterion"].replace(
        "c3 未知 kind、残缺快照或空订阅集 fail-closed 判不等价，已注册 ARCH 切片等价给 warning 而未注册仍须钉最新；",
        "c3 未知 kind、残缺快照或普通空订阅集 fail-closed 判不等价；仅 pin_only 的纯重钉按严格相等判等价；"
        "只改不导出字段（如 ARCH layers 但 req_refs 不变）不判 stale；已注册 ARCH 切片等价给 warning 而未注册仍须钉最新；",
    )
)
acs["AC-181"]["criterion"] = (
    "对齐流与跃迁证明（由 T4–T5 交付后生效）：c1 缺记录或 degraded_unknown 冻结常规 build/fix，"
    "complete 精准放行非冲突目标且收敛动作（补录 impact@2、align amend、对齐派工/收口）放行，"
    "但 ARCH 未注册、签名缺失、P0/P1 债务等独立门仍可拒；"
    "c2 记录后新 drawing_id 可认领被改 REQ 但依赖待对齐图被拒，既有图新版本改锥内条款须走 amend --reason align；"
    "c3 kind:align 要求 declarations.retires 非空且每项只取 absent_symbol{path,symbol}、"
    "absent_literal{path,literal}（literal 长度不少于 3）、absent_file{path}、additive_only 之一，"
    "伪造 additive_only 被拒；注册时仅豁免 align 认领的目标 AC 可达（同图其他 AC 不豁免），"
    "收口时目标 AC 实跑通过且所列项全部成立；c4 align 从注册到删旧符号收口全闭环；"
    "c5 AST 全码扫描三分类完整且 8 场景族零 override 触发并解除；c6 六处 AC 收紧在隔离根闭环通过。"
)
acs["AC-85"]["criterion"] = (
    "分别改 source_refs、glossary、acceptance 链接各一次，changed_refs 都必须非空并点名该 REQ；"
    "只改 out_of_scope 条目时 changed_refs 只点名该条目本身，不得把全量 REQ 标失效；"
    "只改正文措辞而判据不变时不标失效；scope 命中的图被标失效，未命中的图不动。"
)
acs["AC-151"]["criterion"] = (
    "图纸 @7 生效点提升：c1 新图 @6 首次注册被拒；c2 新图 @7 首次注册放行；c3 已注册 @6 图的 check 不因本条变红；"
    "c4 新增任务或未按 legacy_schema 继承的历史任务缺 do/intent/expect 被拒；"
    "显式 legacy_schema 且与父快照逐字节一致的历史任务按父版放行；c5 已注册的 (id, revision) 以 @6 重新注册被拒。"
)

block["revision"] = 36
block["confirmation"] = {
    "by": "agent",
    "at": "2026-11-22T09:50:00+08:00",
    "authorization": "operator@2026-11-22T09:00+08:00:M7B-T0-A",
    "digest": prd_digest(block["requirements"], block["acceptance"]),
}
new_text = _replace_machine_block(text, block)
# 版本记录：在 rev35 行后追加 rev36 行，保留历史。
needle = "> 版本记录：**rev35**"
idx = new_text.index(needle)
line_end = new_text.index("\n", idx)
rev36 = (
    "\n> 版本记录：**rev36**（2026-11-22）按 astra r1 的 5 条 P1/3 条 P2 修订："
    "补 impact@2 注册事件核对、切片不导出字段边界、align 注册豁免与 retires 四谓词、"
    "hold 收敛动作独立门、AC-85 out_of_scope 不污染全量 REQ、pin_only 与 legacy_schema 历史任务边界。"
    "总 REQ/AC 数不变。"
)
new_text = new_text[: line_end] + rev36 + new_text[line_end:]
p.write_text(new_text, encoding="utf-8", newline="\n")

new_block, _ = parse_document(p.read_text(encoding="utf-8"))
print("hash", prd_hash(new_block), "digest", prd_digest(new_block["requirements"], new_block["acceptance"]))
