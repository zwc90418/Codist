"""rev21 的正文（prose）更新：变更说明、§2.1 表的三行归层与表头口径、§3 归层说明。"""

from __future__ import annotations

from pathlib import Path

P = Path(r"F:\codist\arch\ARCH-0001.md")
text = P.read_text(encoding="utf-8")

NOTE = """## rev21 变更说明（C8：层图与归层修正，钉 PRD rev34）

> 本版**不新增需求、不删模块与 ADR**，只把「机器块写的」改成「已签规则说的」，并把读外部状态的
> 模块放回它实际的层。依据操作员 2026-11-19 裁定：「真债真修，32+4 改错，46 条规模债豁免……
> 增长仍拒是对的，但现有超规模的不要再视为违反规则要求即可。」

- **层图**：`service.depends_on` 补 `io`。§3 一直写着允许 `service → domain / io`，机器块从 rev3 起
  只记了 `["domain"]`，于是 32 条正常依赖被判越层（`arch/layers-allowlist.json` 里一半的例外是这条
  错误的产物）。本版修数据，不修代码。
- **归层**：`checklist`、`drawing_relations`、`drawing_task`、`review_model`、`sources_model`、
  `drawing_arch_pin` 由 `domain`/`io` 改归 `service`——它们的职责是「读外部状态再判定」，`domain`
  的合同是纯函数。`plan_model` **不改层**：它的纯函数被 `drawing_graph`/`plan_render` 依赖，
  读盘入口已由 C8-B 拆到 `plan_inputs`（io）。
- **新增模块**（全部 `io`，`existing`）：`clock`（全仓唯一读墙钟点，带字节封印）、`drawing_inputs`
  （图纸装载）、`drawing_readers`（图纸字节与测试目标读取）、`plan_inputs`（进度派生的读盘入口）。
- **例外清零**：`arch/layers-allowlist.json` 由 49 条清空（32 条是本版修掉的模型错误，17 条已在
  C8-B 里搬代码归还）；`arch/clock-allowlist.json` 由 12 条清空（4 条时间戳写入收敛进 `clock.py`，
  8 条判定读钟已改为入口注入）；`arch/ratchet.json` 的 46 条存量不再有到期日（增长仍拒、新文件超线
  仍拒）。
- **仍欠**：`§2.1` 的编号表是 rev18 的快照（67 行）；机器块 `modules` 才是完整权威（本版 103 个
  `existing` 模块全部登记）。表按 rev21 更新了四行归层，其余差额留给下一版补表。
- **未动的历史记录**：`§3` 的 V1–V12、`§9` 的债表、`G-*` 的 gap 文本都是当时的事实记录，本版不改写；
  其中 V1/V4/V5/V7/V10 对应的位置已在 C8-A/B/C 里处理，见上。

"""

OLD_HEADING = "### 2.1 现状 67 模块 → 组件 / 层"
NEW_HEADING = "### 2.1 现状 103 模块 → 组件 / 层（编号表停在 rev18 的 67 行，差额见 rev21 变更说明）"

ROWS = {
    "| 21 | `drawing_relations` | spec-drawing | domain | import registry/ledger_store（V1） |":
        "| 21 | `drawing_relations` | spec-drawing | service | 读注册表/账本（rev21 归 service，V1 消） |",
    "| 24 | `drawing_task` | spec-drawing | domain | — |":
        "| 24 | `drawing_task` | spec-drawing | service | 读 RUN-DEBT（rev21 归 service） |",
    "| 32 | `sources_model` | spec-sources | domain | 用 pathlib（V6） |":
        "| 32 | `sources_model` | spec-sources | service | 读 reqdiscuss/coverage（rev21 归 service） |",
    "| 46 | `checklist` | gates | domain | 读文件 + `date.today()`（V5/V6） |":
        "| 46 | `checklist` | gates | service | 读文件（V5/V6）；读钟已收敛到 `clock.py`（rev21） |",
}

OLD_S3 = """**到期语义**：每条 allowlist 必须还一笔删一条；到期未还时该图/ARCH 注册要说明，不得静默续期。
V5 的 M2 到期已经过去，rev3 如实记为逾期，不再把 due 改成 M3 洗掉。"""
NEW_S3 = OLD_S3 + """

> **rev21 起**：`service → io` 已按 §3 的允许表写进机器块（`service.depends_on = ["domain", "io"]`），
> 上表 V1/V2/V4/V6/V7/V10/V11 里涉及 `checklist`/`drawing_relations`/`drawing_task`/`review_model`/
> `sources_model`/`drawing_arch_pin` 的条目随归层失效；V5 的读钟已在 C8-C 改为入口注入。
> `arch/layers-allowlist.json` 已清空，任何新的越层导入都会直接报 `E_ARCH_LAYER_IMPORT`。"""


def main() -> None:
    text = P.read_text(encoding="utf-8")
    assert NOTE not in text
    anchor = "## rev20 变更说明"
    index = text.index(anchor)
    text = text[:index] + NOTE + text[index:]

    text = text.replace(OLD_HEADING, NEW_HEADING, 1)
    for old, new in ROWS.items():
        assert old in text, old
        text = text.replace(old, new, 1)
    assert OLD_S3 in text
    text = text.replace(OLD_S3, NEW_S3, 1)
    P.write_text(text, encoding="utf-8")
    print("prose updated; bytes:", len(text.encode("utf-8")))


if __name__ == "__main__":
    main()
