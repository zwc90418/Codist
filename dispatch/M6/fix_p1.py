"""按独立评审 RV-01…RV-10（P1）修 PRD rev30 的需求与验收文本。"""

from __future__ import annotations

import json
import pathlib
import re

PRD = pathlib.Path(r"F:\codist\prd\PRD-0001.md")

STATEMENTS = {
    "REQ-125": (
        "本条修正 REQ-120 的方法级判据，冲突时以本条为准：方法级 AST 只对已存在的测试文件生效；"
        "由本图 created 覆盖、尚未创建的文件只判路径归属与创建者不晚于引用者，方法级证据留给实现阶段。"
    ),
    "REQ-126": (
        "对任一未注册的 (drawing_id, revision)，首次注册必须是 codist/drawing@7，@6 及以下一律拒；"
        "已注册的旧版本只读、可审计、可收口，不重判；已注册的 (id, revision) 不得以 @6 重新注册。"
        "配套迁移测试夹具与 skill 教学，并附 RUN6 收据。"
    ),
    "REQ-18": (
        "P3 记录但不阻塞任何门，归档可检索，可用 polish.requested 派工处理；P3 要挂账必须转成有 owner "
        "与到期条件的欠账记录，否则收口拒绝（与 REQ-57 同一归宿）。P2 是收口债务清单：不阻塞继续派工，"
        "收口必须清零，只能被修或被 operator.override 显式豁免，没有自动降级成 P3 的路径。"
    ),
    "REQ-19": (
        "reviewer 通道是全局配置：1–5 组（通道 × 供应商 × 模型）按优先级串行探针，第一个成功即用；"
        "单次评审预算 ≤6 次或 15 分钟，worker ≤3 次或 90 分钟；全失败按 15 分钟 / 1 小时 / 3 小时退避，"
        "退避只产生 retry_after；全失败落 review.failed、不放行；报告记录实际组与提示词哈希。"
        "争议裁决归 M7，M8 复用同一配置与探针。"
    ),
    "REQ-132": (
        "PRD 无上一版可比时走 baseline 全量评审，覆盖六问：锚点误读、未澄清写入、隐含遗漏、"
        "该合该拆或重复、前后矛盾、不可验证；每问有固定码，证据必须指到锚点或 REQ。"
        "有上一版时按 REQ-128 走 delta，不得以「大重构」绕开机器对 mode 的判定。"
    ),
}

AC_TEXT = {
    "AC-149": (
        "技术选型只认显式声明：c1 散文里出现 current/index 等词、tech 为空时放行；"
        "c2 声明未登记的第三方库被拒；c3 声明 ARCH 已登记的库被放行；"
        "c4 同一能力在 ARCH 未登记时出现双实现被拒，已登记时放行并留决定记录。"
    ),
    "AC-151": (
        "图纸 @7 生效点提升：c1 新图 @6 首次注册被拒；c2 新图 @7 首次注册放行；"
        "c3 已注册 @6 图的 check 不因本条变红；c4 @7 图缺少 do/intent/expect 被拒；"
        "c5 已注册的 (id, revision) 以 @6 重新注册被拒。"
    ),
    "AC-162": (
        "argue 占位：c1 argue 缺理由或证据引用被拒；c2 argue 后 finding 仍被计为已清被拒；"
        "c3 P0/P1 的 argue 超期只转 P2 债并保留原 severity、owner 与到期，不得计为已清；"
        "c4 M6 尝试唤醒会话或裁决被拒。"
    ),
    "AC-158": (
        "PRD delta 与档位出口：c1 delta 报告缺 diff 段被拒；c2 删除 REQ 未给三处下游处置被拒；"
        "c3 档位与账本不符被拒；c4 出口与档位不匹配被拒；c5 合法 delta（有上一版、档位与出口匹配）通过。"
    ),
    "AC-159": (
        "ARCH 双线评审：c1 coverage 缺 macro 或 micro 被拒；c2 双线结论不一致却给单一结论被拒；"
        "c3 候选集缺口未逐条判级被拒；c4 fundamental 被降成 P2 被拒；"
        "c5 双线齐全且候选集逐条判级时通过。"
    ),
    "AC-160": (
        "里程碑评审：c1 to_state 无法被收口证明被拒；c2 delta 缺 drawing_advice 被拒；"
        "c3 插入未重写 after 或未下游重确认被拒；c4 反模式命中却无对应码被拒；"
        "c5 to_state 可被收口证明且 delta 带 drawing_advice 时通过。"
    ),
    "AC-161": (
        "图纸评审：c1 AC 未被 ac_verdicts 覆盖被拒；c2 weak 无替代验证被拒；"
        "c3 在无实现沙箱要求运行证据或方法 AST 被拒；c4 违背 ARCH 组件或分层被拒；"
        "c5 声明完整、AC 全覆盖且替代验证齐全时通过。"
    ),
    "AC-132": (
        "评审记录必须可核：c1 @2 报告四项齐全、未 stale、结论 pass 或 pass-with-notes 时放行；"
        "c2 只写结论的 stub 被注册门拒绝；c3 结论为 fail 的记录不得作为放行依据；"
        "c4 缺少时区的评审时点被拒；c5 缺 type/mode/stage 三轴的 @1 报告不得放行。"
    ),
}

NEW_CASES = {
    "AC-151": 5,
    "AC-158": 5,
    "AC-159": 5,
    "AC-160": 5,
    "AC-161": 5,
    "AC-162": 4,
}


def main() -> None:
    text = PRD.read_text(encoding="utf-8")
    match = re.search(r"```codist-prd\n(.*?)\n```", text, re.S)
    block = json.loads(match.group(1))
    reqs = {item["req_id"]: item for item in block["requirements"]}
    acs = {item["ac_id"]: item for item in block["acceptance"]}

    for req_id, statement in STATEMENTS.items():
        assert len(statement) <= 300, (req_id, len(statement))
        reqs[req_id]["statement"] = statement

    for ac_id, criterion in AC_TEXT.items():
        acs[ac_id]["criterion"] = criterion

    # 补齐 c5（以及 AC-151 的 c5），沿用同一测试类的命名
    for ac_id, count in NEW_CASES.items():
        verify = acs[ac_id]["verify"]
        cases = verify.get("cases") or []
        if not cases:
            continue
        base = cases[0]["cmd"].rsplit(".test_c", 1)[0]
        existing = {case["id"] for case in cases}
        for number in range(1, count + 1):
            case_id = f"c{number}"
            if case_id in existing:
                continue
            cases.append({"id": case_id, "cmd": f"{base}.test_{case_id}", "expect_exit": 0})
        cases.sort(key=lambda case: int(case["id"][1:]))

    rendered = json.dumps(block, ensure_ascii=False, indent=2)
    text = text[: match.start(1)] + rendered + text[match.end(1):]
    PRD.write_text(text, encoding="utf-8", newline="\n")
    print("patched", len(STATEMENTS), "statements,", len(AC_TEXT), "criteria")


if __name__ == "__main__":
    main()
