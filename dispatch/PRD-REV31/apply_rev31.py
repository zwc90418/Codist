"""PRD rev31 的三处机械改动（只改机器块 + 顶部版本记录）。

- AC-132：c5 改为「缺 type/mode/stage 任一轴的 @1 报告被拒」，新增 c6 保留 rev25 的
  「合法 @2、pass-with-notes 必须可注册」正向 case；criterion 分开写两类要求。
- REQ-127：写清只读主体（评审者只读、督导写账本、worker 只 propose）。
- REQ-130：把确定性限定为「同一输入快照下报告本身的校验与序列化」。
- revision -> 31；confirmation 保留 rev30 旧签名，等 ``prd confirm --resign``。
"""

from __future__ import annotations

import json
import pathlib
import re

PRD = pathlib.Path(r"F:\codist\prd\PRD-0001.md")

VERSION_NOTE = (
    "> 版本记录：**rev31** 只做三处对齐：AC-132 的 c5 改为「缺 type/mode/stage 任一轴的 `@1` "
    "报告被拒」（`test_c5_incomplete_axes_rejected`），并新增 c6 把 rev25 的「合法 `@2`、"
    "`pass-with-notes` 必须可注册」保留成独立正向 case（`test_c6_pass_with_notes_registrable`）；"
    "REQ-127 写清评审者只读、督导写账本、worker 只 propose 的主体边界；REQ-130 把「逐字节可复现」"
    "限定为同一输入快照下报告本身的校验与序列化，不承诺跨快照。其余需求与验收同 rev30 逐字相同。"
)

NEW_REQ_127 = (
    "提供唯一评审入口 codist.review（run / check / status / request / tick / argue / waive），"
    "type 闭集为 prd|arch|milestones|drawing，custom 只留字段位且运行时明确不支持。"
    "评审者只读：不得改制品或账本，只写报告文件；worker 不直接写账本，"
    "只能 propose 或经 argue 入口申请；request / tick / argue / waive 等事件由督导经 "
    "codist.review 按同一张能力表（REQ-03）落账。命令面与 skill 一致，doctor 无漂移。"
)

NEW_REQ_130 = (
    "报告契约为 codist/review@2：单份 ≤64 KB、findings ≤40 条、brief ≤600 字；排序稳定。"
    "确定性只约束报告本身：给定同一份输入快照（制品字节 + 上游 pin + rubric + 材料哈希）与同一份"
    "报告内容，校验与序列化结果逐字节可复现；不承诺重新评审或跨快照的字节相同。"
    "@1 只读，不得作为放行依据。"
)

NEW_AC_132 = (
    "评审记录必须可核：c1 @2 报告四项齐全、未 stale、结论 pass 或 pass-with-notes 时放行；"
    "c2 只写结论的 stub 被注册门拒绝；c3 结论为 fail 的记录不得作为放行依据；"
    "c4 缺少时区的评审时点被拒；c5 缺 type/mode/stage 任一轴的 @1 报告不得放行"
    "（测试断言拒绝码，测试自身退出 0）；c6 合法 @2 报告（三轴、input 绑定与 coverage 齐全且"
    "未 stale）结论为 pass-with-notes 时必须可注册，其 P2 findings 转收口债。"
)


def main() -> None:
    text = PRD.read_text(encoding="utf-8")
    match = re.search(r"```codist-prd\n(.*?)\n```", text, re.S)
    if match is None:
        raise SystemExit("no prd block")
    block = json.loads(match.group(1))

    assert block["revision"] == 30, block["revision"]
    reqs = {item["req_id"]: item for item in block["requirements"]}
    acs = {item["ac_id"]: item for item in block["acceptance"]}

    assert len(NEW_REQ_127) <= 300, len(NEW_REQ_127)
    assert len(NEW_REQ_130) <= 300, len(NEW_REQ_130)
    reqs["REQ-127"]["statement"] = NEW_REQ_127
    reqs["REQ-130"]["statement"] = NEW_REQ_130

    ac = acs["AC-132"]
    assert [case["id"] for case in ac["verify"]["cases"]] == ["c1", "c2", "c3", "c4", "c5"]
    assert ac["verify"]["cases"][4]["cmd"].endswith(
        "tests.test_audit_fixes.ReviewRecord.test_c5_pass_with_notes_registrable"
    ), ac["verify"]["cases"][4]
    ac["criterion"] = NEW_AC_132
    ac["verify"]["cases"][4] = {
        "id": "c5",
        "cmd": "{python} -m unittest tests.test_audit_fixes.ReviewRecord.test_c5_incomplete_axes_rejected",
        "expect_exit": 0,
    }
    ac["verify"]["cases"].append({
        "id": "c6",
        "cmd": "{python} -m unittest tests.test_audit_fixes.ReviewRecord.test_c6_pass_with_notes_registrable",
        "expect_exit": 0,
    })

    block["revision"] = 31

    rendered = json.dumps(block, ensure_ascii=False, indent=2)
    text = text[: match.start(1)] + rendered + text[match.end(1):]

    # 先替换机器块再插版本记录：match 的偏移是原始文本的，插入会让它整体后移。
    anchor = "> 版本记录：**rev25**"
    assert text.count(anchor) == 1, text.count(anchor)
    text = text.replace(anchor, VERSION_NOTE + "\n>\n" + anchor, 1)
    PRD.write_text(text, encoding="utf-8", newline="\n")
    print("revision", block["revision"], "REQ-127 len", len(NEW_REQ_127),
          "REQ-130 len", len(NEW_REQ_130),
          "AC-132 cases", [case["id"] for case in ac["verify"]["cases"]])


if __name__ == "__main__":
    main()
