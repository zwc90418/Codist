# DRW-0019 rev4 只读自评审（第 4 轮）

第 3 轮结论（`codex-r3.md`）：**fail，P0 0 / P1 0 / P2 1**。唯一 P2 是：W-08 把
SKILL_DRIFT 的拒绝证明移交给 C-11 后，C-11 只跑 `tests.test_skills_inventory.SkillInventory`，
其 `action/do/expect` 与 X-07 只覆盖 AC-47 机器半，漂移断言没有落点；D-05 的
`SkillDriftProbe` 没有被任何步骤执行。

本轮只读复审这一条是否修掉，并快速回归六条判据。仍然：不改文件、不跑测试套件、
不跑 `drawing check`/`amend`。

对象：`drawings/DRW-0019.md`（rev4 候选，`--stage list` pass、`audit` 0 findings）。
前几轮原文：`codex-r1.md` / `codex-r2.md` / `codex-r3.md`。
rev3 备份：`dispatch/DRW-0019/rev4/tmp/DRW-0019.rev3.md`。缺口提议：`propose.md`。

## 本轮的修法

1. **C-11 改成模块级目标**：`{python} -m unittest tests.test_skills_inventory`（同时跑
   `SkillInventory` 与 `SkillDrift` 两个类），`do/expect` 写明“SkillDrift 的拒绝断言覆盖
   AC-48 的 SKILL_DRIFT 阻塞面”。
2. **D-05（`tests/test_skills_inventory.py`）的 shape 写死两个类**：`SkillInventory` +
   `SkillDrift`，后者断言 skill 引用的模块/子命令/flag 不在工具支持集合时报
   SKILL_DRIFT 并阻塞。
3. **新增 X-14（machine）绑定 C-11**：断言 AC-48 的 SKILL_DRIFT 拒绝面由 `SkillDrift`
   覆盖；X-07（AC-47 机器半）仍绑 C-11。
4. **C-10 的 red 探针同步改成 `tests.doctor.skills_check.Probe.test_c1_skill_drift`**，
   `expect` 点名 SKILL_DRIFT 阻塞。

## 请判

1. 漂移拒绝现在是否有真实步骤、真实断言、真实 expected 绑定？C-11 的模块级目标是否
   真的会跑 `SkillDrift`（`check_cases_static`/创建覆盖语义是否允许）？
2. 是否还有 r3 P2 的残留（例如 C-10/C-11 的 expect 与 X-14 不一致）？
3. 快速回归：入口产品面 / 负例码 / covers / manual-file 隔离 / 不可变项 / 步骤与残留。
4. 如果这轮 0/0/0，请明确写 `VERDICT: pass`。

## 输出格式

同前几轮（`VERDICT` + P0/P1/P2/P3 计数 + 分节 + 已核对项），位置到文件 + § 或 JSON
path；没有发现写 0。
