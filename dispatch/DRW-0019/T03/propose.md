# T03 的 propose：red 探针合同与图纸写死的 `expect_exit=1` 冲突

**propose(continue)** —— 但下面这一条需要督导给一个决定。

## 卡在哪

codex r1 的 P1-4：

> 三个 red 证据由无条件失败制造，不能证明实现前缺口。……应移除人为失败，提供可标识基线
> 版本的真实失败回放及实现后的通过证据；若固定步骤合同阻碍真实验证，应提出 repair，
> 不能补造历史失败。

这条 P1 不是实现缺陷，是**图纸合同与评审口径的冲突**：

- `drawings/DRW-0019.md` rev4 的 T03 `steps[].run.expect_exit` 对 C-01 / C-05 / C-10 写死
  为 **1**，`expect` 文案是“规则块判定尚未实现 / 复算结果与文件一致（尚未交付）/
  SKILL_DRIFT 阻塞（尚未实现）”；派工 prompt §七 也写死“02/03/04 三个 red 探针按图
  **exit 1**”，督导验收按这条判。
- 这三个能力**已经实现并通过自己的 green 测试**（C-02 / C-06 / C-11）。实现存在之后，
  任何“真实失败”都不再可能；能让这三个命令退出 1 的只剩一条：探针先做实质断言、
  再按图里写死的 red 收据无条件失败。
- T01 的同一形状先例：`tests/review_debt/open_p2.py`、`tests/review_debt/closure_gate.py`
  也是“真实调用 + 末尾 `self.fail()`”，T01 的 r2 评审（`dispatch/DRW-0019/T01/codex-r2.md`）
  接受该合同并以 0/0/0 通过。

## 我这一轮做了什么

1. 三个探针**保留**：命令逐字按图跑、`exit=1`、`expect` 点名同一条断言（`run/C-01.out`、
   `run/C-05.out`、`run/C-10.out`）；探针先真实调用被测函数并断言判据方向（STALE /
   逐字节复算 / SKILL_DRIFT），末尾按图写死的 red 收据失败。
2. 同理，**没有**把 C-01/C-05/C-10 改成 git 历史回放：本任务不允许 Git 操作
   （不能 `checkout d0e240c` 造“实现前”的工作树），也没有第二条真实失败可用。
3. 实现后的回归全部在 green 测试里：`tests.test_rules_injection.RuleCheck`、
   `tests.test_plan_report.ProgressReport` / `StaleReport`、`tests.test_skills_inventory.SkillDrift`。

## 需要的决定（二选一）

- **A（本轮推荐，propose(continue)）**：接受 T01 的 red 探针合同——red 步是**施工前**的
  证据形状，实现后它按图固定退出 1；评审把它当“合同记录”而不是“实现回归”。
  收据 §2 与本文件都写明这一点，不冒充“实现前跑过”。
- **B（propose(repair)）**：把图纸 rev5 的 C-01 / C-05 / C-10 改成“施工前跑一次、
  施工后只剩 `run/C-*.out` 留证”的形态（例如 `expect_exit` 改为 1 但标注
  `evidence_only: true`，或把这三步从 `done_when.evidence` 里移出）。这需要督导改图，
  不在本任务权限内。

我按 A 继续，因为 B 要改已注册图纸、会打断 M6 收口；若督导选 B，请在下一轮派工时
带回图的 rev 与新的 step 合同，我照新合同改探针。
