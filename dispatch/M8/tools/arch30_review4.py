"""生成 ARCH30 第四轮评审提示词：r1 原始题面 + r3 五项处置。"""

from pathlib import Path

OUT = Path("dispatch/M8/ARCH30")

DISPOSITION = """

## 上一轮（r3）的 2 项 P1 + 2 项 P2 + 1 项 P3 与本次处置

1. `REPAIR_IMPACT_PREREQ`：采纳。文档现在写明顺序是**先补 `PRD37×ARCH30` 的 impact@2 记录**
   （并说明 ARCH30 注册不会自动生成它、缺它时 rev3 的普通 repair 会报 `E_IMPACT_HOLD` + `E_ALIGNMENT_REQUIRED`），
   再 rev2=align、rev3=repair。
2. `CLOSE_SCOPE_LOSS`：采纳。收口条件改成两条：① 清掉这 5 条新例外；② **把整份基线按实测重新冻结**，
   包括 rev28/rev29 遗留的无 `due` 余量（文档点名 `arch_impact.py` 1768→1565、`next.py` 658→514），
   只清新例外不算兑现承诺。
3. `PIN_NEXT_CONDITIONAL`：采纳措辞。文档改为：豁免只对"本版注册前的那一次注册"成立；
   两图下一次升版时 pin 与切片判定恢复生效，新版本若仍钉 rev29 就会被判 stale（机器判据，不是建议）。
4. `CAP_RESERVE_GAP`：采纳。上限改成"实测 + 逐项量化净增"，且依据表的合计**等于**净增：
   `drawing.py` 1473→1533（+60）、`review.py` 2052→2102（+50）、`review_model.py` 617→647（+30）、
   `review_schema.py` 976→1016（+40）、`review_channel.py` 1373→1415（+42），每一项都拆到子条目。
5. `REV_TITLE_STALE`：采纳。机器块 `title` 改为
   "M8 施工链：评审三透镜与报告真值、派工前置、作战卡与 Worker 运行时（rev30）"。

## 请复核

1. `arch check` 退出 0；工作基线与 rev30 快照逐字节相同；5 条例外与 `grant.recorded#393` 的差额一一对应。
2. 依据表每一行的分项相加是否等于"净增"列。
3. 若仍判 fail，只报**会误导后续施工或收口**的项并给可执行修法；P2/P3 照旧列全。
"""


def main() -> int:
    base = (OUT / "review-prompt-r1.md").read_text(encoding="utf-8")
    (OUT / "review-prompt-r4.md").write_text(base + DISPOSITION, encoding="utf-8", newline="\n")
    print("written", (OUT / "review-prompt-r4.md").as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
