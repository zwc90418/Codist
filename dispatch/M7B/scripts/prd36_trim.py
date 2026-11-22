import json
from pathlib import Path

from codist.canonical import prd_digest
from codist.prd_parse import parse_document
from codist.prd_registration import _replace_machine_block

p = Path("prd/PRD-0001.md")
text = p.read_text(encoding="utf-8")
block, findings = parse_document(text)
assert block is not None and not findings, findings
reqs = {r["req_id"]: r for r in block["requirements"]}

reqs["REQ-153"]["statement"] = (
    "凡 (prd_rev, arch_rev) 新对修改或删除 REQ/AC，必须落盘 codist/impact@2 作为四点位强门；"
    "impact@1 只读。记录必含 cone{inputs[],sha256,status,first_order,second_order}，"
    "inputs[] 钉死上下对 PRD/ARCH 与已注册图纸最新版并按 (kind,id,rev,hash) 排序算哈希，"
    "每项须有对应注册事件；后续改源码或注册无关图不得改哈希。新增不进锥；改删取旧并新认领；"
    "二阶反向闭包，three_defenses 逐项覆盖带证据，否则退 2。"
)
reqs["REQ-154"]["statement"] = (
    "PRD、ARCH 与图纸的上游 pin 等价判定必须经唯一入口 slice_digest.verify_upstream_pin。"
    "订阅集写死：图纸取 scope，ARCH 取 components[].req_refs 并集及关联 AC，PRD 取全集，"
    "里程碑按账本 (revision,plan_digest) 严格相等；只比已导出消费面，不导出字段变化不判 stale。"
    "out_of_scope 与未引用术语不污染全量 REQ；双端快照齐备且切片等价才免重钉，不可证即不等价；"
    "已注册 ARCH 等价给 warning，未注册仍钉最新。"
)
reqs["REQ-155"]["statement"] = (
    "四点位收敛至 impact_points 并 fail-closed：缺记录或 status 非 complete 冻结常规 build/fix；"
    "complete 只冻结与待对齐集合相交目标。hold 不阻塞补录 impact@2、align amend 与对齐收口，"
    "但仍受独立门约束。新 drawing_id 可认领被改 REQ，依赖待对齐图被拒；老图新版本改锥内条款"
    "须 amend --reason align。TASK_KINDS 加 align，retires 非空且只取四种可解析谓词（详见 AC-181）；"
    "注册豁免 align 目标 AC 可达。"
)
reqs["REQ-66"]["statement"] = (
    "PRD 升版必须给出影响面，覆盖 statement、criterion、verify、acceptance 链接、source_refs、"
    "glossary、out_of_scope 七类变化；changed_refs 为空但上述任一类真的变了，即视为影响面漏报。"
    "受影响图按 scope 与变更 REQ/AC 求交标失效并进复验；不在 scope 内的图不受影响。"
    "（rev35）out_of_scope 与未被订阅 REQ 引用的 glossary 词条变化只影响自身条目，"
    "不得污染全量 REQ，切片判定见 REQ-154。"
)

for key in ("REQ-153", "REQ-154", "REQ-155", "REQ-66"):
    assert len(reqs[key]["statement"]) <= 300, (key, len(reqs[key]["statement"]))

block["confirmation"] = {
    "by": "agent",
    "at": "2026-11-22T09:55:00+08:00",
    "authorization": "operator@2026-11-22T09:00+08:00:M7B-T0-A",
    "digest": prd_digest(block["requirements"], block["acceptance"]),
}
p.write_text(_replace_machine_block(text, block), encoding="utf-8", newline="\n")
print("ok")
