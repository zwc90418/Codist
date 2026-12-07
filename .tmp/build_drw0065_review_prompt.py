"""Build the structured full-material first-pin review prompt for DRW-0065."""

from __future__ import annotations

import json

import register_drw0065 as reg
from run_agy_review_evidence import LINE_VIEW_INSTRUCTIONS, PART_INSTRUCTIONS

ROOT = reg.ROOT
OUT = ROOT / reg.REVIEW_PROMPT


def build_prompt(dry_facts: dict, prd: dict) -> bytes:
    manifest = dry_facts["materials"]
    keys = reg.review_keys(prd)
    prompt = f"""你是 agy gemini-4-carbon-high 独立只读 drawing reviewer，运行于 plan 和 terminal sandbox。对 drawings/DRW-0065.md 未签字候选做首钉全量评审。禁止写仓、运行测试、注册、激活、派工。按每轮键集输出评审部分，宿主合并至 {reg.REVIEW_ANSWER} 并装配正式报告。

只读核对 {reg.DRY_RUN_BINDING}、正式 dry-run.md 及干跑答卷，确认绑定当前候选和材料清单。
{reg.REVIEW_DRY_RUN_BINDING_FIELD}{dry_facts["sha256"]}

同一个 Carbon 会话已通过 stream-json stdin 收到分块材料，每条消息的 UTF-8 内容上限为 160,000 字节。前序材料块只用于确认接收。现在通读全部 {len(manifest)} 份批准材料和标明的原字节干跑补充输入。全程禁止工具调用。
{PART_INSTRUCTIONS}
{LINE_VIEW_INSTRUCTIONS}
将 `{reg.LEGALIZATION_BINDING_PATH}` 作为批准材料通读并列入 materials_read。逐项核对绑定中的 override seq/hash 与授权范围、九件原始 attempt 文件及 SHA-256、runtime 实现及 SHA-256、stdin 摘要和逐消息 SHA-256、终态 result 摘要、五个评审部分的键集、消息和 structured_output 摘要、宿主合并答卷摘要、最终 request_hash、零工具调用、批准材料覆盖及 supplemental_coverage 中的两份行号视图。核对 pass 结论和 `{reg.LEGALIZATION_REPORT_PATH}` 的 findings=[] 一致。批准的 Carbon 宿主与运行时源码须与绑定的实现摘要一致。宿主通过密封原件重放，重新生成行号视图并逐字节核验。三份干跑补充输入也排除在 materials_read 之外。
核对注册 PRD rev54 全部 {len(keys["requirements"])} REQ、{len(keys["acceptance"])} AC 与 T01，逐条判断候选是否与该项冲突。深审 V3 首钉门、REQ-212/AC-238 c1-c5、红绿配对、收据、禁写集、自移交、bootstrap 锁和重试、扫描身份、同步和关图停点。
V3 执行基线 §3 所记的首钉预算属于历史进度。现行预算与协议见候选 §2。
逐项填本轮键集中分配的 requirements 与 acceptance。每项为 {{"verdict":"clear|conflict","reason":"该项与候选的具体关系","evidence":["批准路径:起行-止行"]}}。冲突须在第 5 部分的 findings 给出处。每个编号恰好出现一次。
仅第 5 部分答图纸四问、给出 AC-238 施工验收判级，并填写 findings、conclusion、brief、rubric。图纸四问分别核对里程碑与 ARCH、接线能否解决需求、AC 验证是否可靠、任务顺序与单任务预算。每题使用 verdict=clear 或 finding，并给出可解析的 Req/AC/任务/锚点证据与具体出处。有问题在 findings 中给相应官方码 (E_RUBRIC_DRAWING_ARCH、E_RUBRIC_DRAWING_SOLVES、E_RUBRIC_DRAWING_AC、E_RUBRIC_DRAWING_TASKS)。第二问的 wiring 写接线验证，第四问给任务顺序及预算依据。AC 判级可为 strong、weak 或 unverifiable。后两种须提供明确 alternative。按无实现沙箱的 N4 口径只查声明与可解析性。

按已配置 JSON Schema 输出该部分的 structured_output。brief 为不超过 600 字的结论与关键证据。以下仅示例第 5 部分 rubric 的形状，证据文本与判断必须基于材料。
{{
    "questions": {{
      "drawing-four#1": {{"verdict":"clear","evidence":["REQ-212"]}},
      "drawing-four#2": {{"verdict":"clear","evidence":["AC-238"],"wiring":"真实接线验证"}},
      "drawing-four#3": {{"verdict":"clear","evidence":["AC-238"]}},
      "drawing-four#4": {{"verdict":"clear","evidence":["REQ-212"],"tasks":["T01"],"budget":"单任务预算依据"}}
    }},
    "ac_verdicts": {{"AC-238":{{"verdict":"strong","evidence":["AC-238"]}}}}
}}
materials_read 只列实读的相对路径，每份恰一次。数字汇总不能代替逐项判断。宿主从已验键派生覆盖，并装配哈希。只有所有项均为 clear 且无 finding 才可 pass，否则 conclusion=fail，并按官方 review_schema 的 finding 形状输出。禁止 P2 豁免。

""" + reg.prompt_manifest(manifest)
    raw = prompt.encode("utf-8")
    reg.check_review_prompt(raw, dry_facts)
    return raw


def main() -> int:
    candidate = (ROOT / reg.CANDIDATE_PATH).read_bytes()
    block, findings = reg.drawing.parse_document_bytes(candidate)
    if findings or block is None:
        raise reg.RegistrationError("E_CANDIDATE_PARSE", "invalid candidate machine block")
    dry_facts = reg.require_dry_run_binding(ROOT, candidate, block)
    raw = build_prompt(dry_facts, reg.load_registered_prd(block))
    reg.atomic_write(OUT, raw)
    print(json.dumps({"path": reg.REVIEW_PROMPT, "bytes_len": len(raw), "sha256": reg.sha(raw),
                      "materials": len(dry_facts["materials"])}, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
