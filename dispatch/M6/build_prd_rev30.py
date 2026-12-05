"""生成 PRD rev30：M5C 三条 + M6 评审十五条 + 五条既有需求改写。

只做机械改动：读机器块、改需求/验收、写回 md；摘要与签名交给 ``prd confirm --resign``。
"""

from __future__ import annotations

import json
import pathlib
import re

PRD = pathlib.Path(r"F:\codist\prd\PRD-0001.md")

AMEND = {
    "REQ-15": (
        "findings 分 P0–P3，口径原文写进评审提示词：P0/P1 阻塞继续派工；P2 不阻塞派工、记收口债，"
        "收口时必须清零；P3 改了更好但不改也对。不确定时按跨门槛取高：P0/P1 取 P0，P1/P2 取 P1，"
        "P2/P3 取 P2。"
    ),
    "REQ-18": (
        "P3 记录但不阻塞任何门，归档可检索，可用 polish.requested 派工处理。P2 是收口债务清单："
        "不阻塞继续派工，收口必须清零，只能被修或被 operator.override 显式豁免，没有自动降级成 P3 的路径。"
    ),
    "REQ-19": (
        "reviewer 通道是全局配置：1–5 组（通道 × 供应商 × 模型）按优先级串行探针，第一个成功即用；"
        "全失败按 15 分钟 / 1 小时 / 3 小时退避，退避只产生 retry_after，调度归督导；"
        "全失败落 review.failed、不放行；报告记录实际组与提示词哈希；代码评审复用同一份配置与探针。"
    ),
    "REQ-57": (
        "任何制品进入收口时，P1 与 P2 未关闭即不得收口；P3 要挂账必须转成有 owner 与到期条件的欠账记录。"
        "评审结论只有两种结局：关闭，或立一条可复核的欠账记录。"
    ),
    "REQ-108": (
        "评审记录必须可核：注册门接受含 conclusion（pass / pass-with-notes / fail）、"
        "reviewer（身份与独立性）、at（带时区）、scope（REQ/AC 范围摘要）四项的记录；"
        "pass-with-notes 可注册，其 P2 findings 转收口债；缺项或 fail 只能登记为债务。"
        "记录按 codist/review@2 带 type / mode / stage 与 P0–P3。"
    ),
}

NEW_ACS = {
    "AC-27": (
        "通道探针与回退：c1 配置 0 组或 6 组被拒；c2 探针失败仍发起评审被拒；"
        "c3 全失败落 review.failed 且不放行；c4 报告记录了实际使用的组。",
        {"kind": "cases", "cases": [
            {"id": "c1", "cmd": "{python} -m unittest tests.test_review_channel.Channel.test_c1_group_bounds", "expect_exit": 0},
            {"id": "c2", "cmd": "{python} -m unittest tests.test_review_channel.Channel.test_c2_probe_failed_no_request", "expect_exit": 0},
            {"id": "c3", "cmd": "{python} -m unittest tests.test_review_channel.Channel.test_c3_all_failed_not_released", "expect_exit": 0},
            {"id": "c4", "cmd": "{python} -m unittest tests.test_review_channel.Channel.test_c4_actual_group_recorded", "expect_exit": 0},
        ]},
    ),
    "AC-28": (
        "退避与复用：c1 全失败后写 15 分钟 / 1 小时 / 3 小时的 retry_after；c2 未到点重复发起被拒；"
        "c3 代码评审复用同一份配置与探针；c4 探针成功前不发起评审。",
        {"kind": "cases", "cases": [
            {"id": "c1", "cmd": "{python} -m unittest tests.test_review_channel.Backoff.test_c1_retry_after_schedule", "expect_exit": 0},
            {"id": "c2", "cmd": "{python} -m unittest tests.test_review_channel.Backoff.test_c2_retry_before_due_rejected", "expect_exit": 0},
            {"id": "c3", "cmd": "{python} -m unittest tests.test_review_channel.Reuse.test_c3_code_review_reuses_config", "expect_exit": 0},
            {"id": "c4", "cmd": "{python} -m unittest tests.test_review_channel.Channel.test_c4_probe_before_request", "expect_exit": 0},
        ]},
    ),
    "AC-132": (
        "评审记录必须可核：c1 四项齐全且结论为 pass 的记录可用于放行；c2 只写结论的 stub 被注册门拒绝；"
        "c3 结论为 fail 的记录不得作为放行依据；c4 缺少时区的评审时点被拒；c5 pass-with-notes 带 P2 债可注册。",
        {"kind": "cases", "cases": [
            {"id": "c1", "cmd": "{python} -m unittest tests.test_audit_fixes.ReviewRecord.test_c1_complete_record_accepted", "expect_exit": 0},
            {"id": "c2", "cmd": "{python} -m unittest tests.test_audit_fixes.ReviewRecord.test_c2_stub_record_rejected", "expect_exit": 0},
            {"id": "c3", "cmd": "{python} -m unittest tests.test_audit_fixes.ReviewRecord.test_c3_fail_conclusion_not_releasing", "expect_exit": 0},
            {"id": "c4", "cmd": "{python} -m unittest tests.test_audit_fixes.ReviewRecord.test_c4_naive_timestamp_rejected", "expect_exit": 0},
            {"id": "c5", "cmd": "{python} -m unittest tests.test_audit_fixes.ReviewRecord.test_c5_pass_with_notes_registrable", "expect_exit": 0},
        ]},
    ),
}

NEW_REQS = [
    ("REQ-124", "codist/2026-11-11-m5c-drawing-contract#02", "AC-149",
     "图纸的技术选型只比对显式声明：图纸层或任务层的 tech 集合必须是已注册 ARCH technology[].decision "
     "或 build_buy[].chosen 的子集。判据不得从 do / expect / criterion 等自然语言文本抽词；"
     "未声明 tech 的图纸不判此条。拒绝码沿用 E_TECH_SUBSET。",
     "技术选型只认显式声明：c1 散文里出现 current/index 等词、tech 为空时放行；c2 声明未登记的第三方库被拒；"
     "c3 声明 ARCH 已登记的库被放行；c4 同一能力两种实现并存被拒。",
     "TechSubset"),
    ("REQ-125", "codist/2026-11-11-m5c-drawing-contract#03", "AC-150",
     "E_CREATED_COVERAGE 的方法级判据（按 AST 证明测试方法存在）只对已存在的测试文件生效。"
     "由本图 declarations.created 覆盖、尚未创建的测试文件只判路径归属与创建者不晚于引用者；"
     "方法级证据留给实现阶段的门。文件级两向判据不变。",
     "本图创建的测试文件免方法级 AST：c1 已存在文件里的方法存在时放行；c2 文件由本图 created 覆盖但未创建时放行；"
     "c3 文件既不存在也无 created 覆盖时被拒；c4 由更晚任务创建时被拒。",
     "CreatedCoverage"),
    ("REQ-126", "codist/2026-11-11-m5c-drawing-contract#04", "AC-151",
     "codist/drawing@7 是首次注册的强制版本：新图首次注册必须 @7，@6 及以下一律拒绝；"
     "已注册的 @6 图仍可读、可审计、可收口，不回溯判红。配套迁移测试夹具与 skill 教学，并附 RUN6 收据。",
     "图纸 @7 生效点提升：c1 新图 @6 首次注册被拒；c2 新图 @7 首次注册放行；"
     "c3 已注册 @6 图的 check 不因本条变红；c4 @7 图缺少 do/intent/expect 被拒。",
     "SchemaPromotion"),
    ("REQ-127", "codist/2026-11-11-m6-review#02", "AC-152",
     "提供唯一的评审入口 codist.review（run / check / status / request / tick / argue / waive），"
     "type 闭集为 prd|arch|milestones|drawing，custom 只留字段位且运行时明确不支持。"
     "评审只读：不得改制品或账本；命令面与 skill 一致，doctor 无漂移。",
     "评审工具与类型闭集：c1 type=custom 报不支持并非零退出；c2 四个合法 type 都能进入检查；"
     "c3 评审过程写入制品被拒；c4 skill 里的子命令都真实存在。",
     "ReviewEntry"),
    ("REQ-128", "codist/2026-11-11-m6-review#03", "AC-153",
     "评审报告必须带 type、mode（baseline / delta）、stage 三轴；mode 与 stage 由机器从注册事实与账本算出，"
     "与报告声明不符即拒。没有上一版时不得声明 delta。",
     "三轴由机器判定：c1 声明 delta 但机器算出没有上一版被拒；c2 声明 stage 与账本不符被拒；"
     "c3 机器算出的三轴与报告一致时放行；c4 缺少 mode 或 stage 字段被拒。",
     "ReviewAxes"),
    ("REQ-129", "codist/2026-11-11-m6-review#04", "AC-154",
     "报告必须绑定输入的哈希（制品字节、上游 pin、rubric 版本、材料清单）并声明 coverage"
     "（覆盖的锚点 / REQ / AC / task）；制品改动后结论 stale、不得放行；coverage 缺 scope 里任一项即拒。",
     "输入绑定与覆盖声明：c1 报告缺 input 哈希被拒；c2 评审后改制品，下次放行判 stale 并拒；"
     "c3 coverage 缺 scope 里的一条 AC 被拒；c4 完整覆盖时放行。",
     "ReviewInput"),
    ("REQ-130", "codist/2026-11-11-m6-review#05", "AC-155",
     "报告契约为 codist/review@2：单份 ≤64 KB、findings ≤40 条、brief ≤600 字；排序稳定、"
     "同一输入逐字节可复现；@1 只读，不得作为放行依据。",
     "报告契约：c1 超过 64 KB 或 40 条 findings 被拒；c2 缺 brief 被拒；"
     "c3 同一输入两次生成逐字节相同；c4 @1 记录不得作为注册或派工依据。",
     "ReviewReport"),
    ("REQ-131", "codist/2026-11-11-m6-review#06", "AC-156",
     "findings 分 P0–P3：P0/P1 阻塞继续派工；P2 不阻塞派工、转收口债，收口时必须清零；P3 不阻塞任何门。"
     "注册门接受评审记录或占位，pass-with-notes 可注册；P2 债必须有 owner 与到期，不得自动降级。",
     "分级与三道门：c1 有 P1 未清时派工被拒；c2 有 P2 未清时派工放行、收口被拒；"
     "c3 pass-with-notes 带 P2 债可注册；c4 缺项或 fail 只能登记为债。",
     "ReviewGates"),
    ("REQ-132", "codist/2026-11-11-m6-review#07", "AC-157",
     "PRD 首版或大重构必须做 baseline 全量评审，覆盖六问：锚点误读、未澄清写入、隐含遗漏、"
     "该合该拆或重复、前后矛盾、不可验证；每问有固定码，证据必须指到锚点或 REQ。",
     "PRD baseline 六问：c1 六问缺一问被拒；c2 finding 无锚点或 REQ 证据被拒；"
     "c3 声称遗漏但机器候选集里没有时降级或拒；c4 六问齐全且证据可解析时放行。",
     "PrdBaseline"),
    ("REQ-133", "codist/2026-11-11-m6-review#08", "AC-158",
     "PRD 升版评审 delta：只审 diff（锚点→REQ 的增删改）与影响面；机器先算档位"
     "（仅架构 / 里程碑已确认 / 已出图未开工 / 已开工 / 已完工）再给合法出口；"
     "删除或废除 REQ 必须回答图纸、已实现代码、ARCH 组件三处下游处置。",
     "PRD delta 与档位出口：c1 delta 报告缺 diff 段被拒；c2 删除 REQ 未给三处下游处置被拒；"
     "c3 档位与账本不符被拒；c4 出口与档位不匹配被拒。",
     "PrdDelta"),
    ("REQ-134", "codist/2026-11-11-m6-review#09", "AC-159",
     "ARCH 评审分 macro / micro 双线独立判，coverage 必须两条都有；机器先给遗漏候选"
     "（REQ 无组件、组件无层、技术项缺决定、入口无生产者）；架构根本性不成立走 fail + fundamental，"
     "禁止降成 P2 债。",
     "ARCH 双线评审：c1 coverage 缺 macro 或 micro 被拒；c2 双线结论不一致却给单一结论被拒；"
     "c3 候选集缺口未逐条判级被拒；c4 fundamental 被降成 P2 被拒。",
     "ArchReview"),
    ("REQ-135", "codist/2026-11-11-m6-review#10", "AC-160",
     "里程碑评审：baseline 判四类反模式（不该一起实现、顺序反、无递进逻辑、导致返工）；"
     "delta 给结构化 drawing_advice[] 与最小改动建议；to_state 必须能被 closure check 证明；"
     "插入或重排要给理由、重写 after、下游重确认。",
     "里程碑评审：c1 to_state 无法被收口证明被拒；c2 delta 缺 drawing_advice 被拒；"
     "c3 插入未重写 after 或未下游重确认被拒；c4 反模式命中却无对应码被拒。",
     "MilestoneReview"),
    ("REQ-136", "codist/2026-11-11-m6-review#11", "AC-161",
     "图纸评审判四问：遵循 milestone 与 ARCH、任务能解决需求且接线可验证、逐 AC 可验证性"
     "（weak / unverifiable 必须给替代验证）、任务划分合理；无实现沙箱只判声明完整性与可解析性，"
     "不得要求 AST 或运行证据；存量 @6 记债不回溯判红。",
     "图纸评审：c1 AC 未被 ac_verdicts 覆盖被拒；c2 weak 无替代验证被拒；"
     "c3 在无实现沙箱要求运行证据或方法 AST 被拒；c4 违背 ARCH 组件或分层被拒。",
     "DrawingReview"),
    ("REQ-137", "codist/2026-11-11-m6-review#12", "AC-162",
     "worker 可不接受 finding 并发起 argue：写一条可核事件、附理由与证据引用，finding 状态转 argued；"
     "有 argue 必须转交督导会话。M6 只写事件与唤醒提示词、超期转债，不唤醒、不裁决。",
     "argue 占位：c1 argue 缺理由或证据引用被拒；c2 argue 后 finding 仍被计为已清被拒；"
     "c3 超期未裁决自动转 P2 债；c4 M6 尝试唤醒会话或裁决被拒。",
     "ReviewArgue"),
    ("REQ-138", "codist/2026-11-11-m6-review#14", "AC-163",
     "历史评审记录（@1 与 prd-review@1）只读可查、不得作为放行依据；存量占位与评审债必须有 owner 与到期；"
     "PRD 评审的 atomicity 拆分建议必须先裁决，再进 M6 收口。",
     "历史与债务：c1 用 @1 记录注册被拒；c2 存量债缺 owner 或到期被拒；"
     "c3 拆分建议未裁决就进 M6 收口被拒；c4 历史记录仍可读且不冒充许可。",
     "ReviewHistory"),
]

CASE_CMD = "{{python}} -m unittest tests.test_{module}.{cls}.test_c{n}"


def main() -> None:
    text = PRD.read_text(encoding="utf-8")
    match = re.search(r"```codist-prd\n(.*?)\n```", text, re.S)
    if match is None:
        raise SystemExit("no prd block")
    block = json.loads(match.group(1))
    reqs = {item["req_id"]: item for item in block["requirements"]}
    acs = {item["ac_id"]: item for item in block["acceptance"]}

    for req_id, statement in AMEND.items():
        assert req_id in reqs, req_id
        assert len(statement) <= 300, (req_id, len(statement))
        reqs[req_id]["statement"] = statement

    for ac_id, (criterion, verify) in NEW_ACS.items():
        acs[ac_id]["criterion"] = criterion
        acs[ac_id]["verify"] = verify

    next_ac = 149
    for req_id, anchor, ac_id, statement, criterion, cls in NEW_REQS:
        assert req_id not in reqs, req_id
        assert ac_id not in acs, ac_id
        assert len(statement) <= 300, (req_id, len(statement))
        module = "m5c_rules" if req_id < "REQ-127" else "m6_review"
        cases = [
            {"id": f"c{n}", "cmd": CASE_CMD.format(module=module, cls=cls, n=n), "expect_exit": 0}
            for n in range(1, 5)
        ]
        block["requirements"].append({
            "req_id": req_id,
            "statement": statement,
            "origin": "user",
            "source_refs": [anchor],
            "acceptance": [ac_id],
        })
        block["acceptance"].append({
            "ac_id": ac_id,
            "criterion": criterion,
            "verify": {"kind": "cases", "cases": cases},
        })
        next_ac += 1

    block["revision"] = 30
    rendered = json.dumps(block, ensure_ascii=False, indent=2)
    text = text[: match.start(1)] + rendered + text[match.end(1):]
    PRD.write_text(text, encoding="utf-8", newline="\n")
    print("reqs", len(block["requirements"]), "acs", len(block["acceptance"]), "rev", block["revision"])


if __name__ == "__main__":
    main()
