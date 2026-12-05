# 只读评审：PRE-M6 T03 三件修补（r1）

你是只读评审者。**不许运行测试套件**（会挂死），不许修改任何文件，不许 commit。
仓库：`F:\codist`，HEAD `bd9ebf8`，本轮改动未提交。

## 任务与验收标准

先读 `dispatch/PRE-M6/2026-11-12/T03-fixes/prompt.md`（本轮的完整任务书）。
再用 `git diff` 与逐文件阅读核对下面三件事：

- **A1**：`tests/test_review_record.py` 的 rev17 夹具。原实现用文件名 ignore 列表排除
  DRW-0014..0017；新增的 DRW-0018（pin PRD rev30）让
  `test_real_root_with_real_record_has_zero_findings` 在 `drawing.scope_refs` 判红。
  现改为按图自己的 `prd.rev` 过滤（只保留 rev <= 17）。
- **A2**：`src/codist/checklist.py` 的编号位宽。`REF_TOKEN` 原为
  `(?:REQ|AC|DEC)-\d{2}`，与 `prd_schema.AC_ID_PATTERN = r"AC-\d{2,3}"` 不一致。
  现复用 `prd_schema` 的模式串，并同步 `AC_ID_PATTERN`（manual 记录）。
  新增测试在 `tests/test_contract_checklist.py`。
- **A3**：`skills/codist-flow/SKILL.md:143` 对 `full` 的描述改成“不执行证据命令”。

## 只回答这四个问题

① **A1 的过滤判据会不会把该测的图漏掉？** 结合该测试真正要证明的命题
  （“真实记录 + 它绑定的 rev17 PRD 跑全链 0 finding / 8/8”）判断：按 pin
  `prd.rev > 17` 排除，是否误排除了 rev17 世界里应当被覆盖的图？解析失败或缺 pin
  的图会被怎么处理？过滤函数在 `shutil.copytree` 的 ignore 回调里读文件是否有隐患？

② **A2 是否只改了位宽、有没有放宽解析？** 核对 `REF_TOKEN`、`AC_ID_PATTERN` 的
  实际 pattern；`REF_TOKEN.fullmatch` 之后“必须解析到真实 REQ/AC/DEC”的判据有没有被
  动过；`AC-1`、`AC-1234`、`AC-abc` 是否仍被拒；`AC-800` 这类三位但不在 scope 的
  引用是否仍判悬空；是否有别处仍在用旧的两位口径。

③ **A3 是否与实际行为一致？** 对照 `src/codist/drawing.py` 的
  `check_file` / `validate_machine`（`stage == "full"` 分支）与收口代码，确认
  “full 校验结构、签名、六项检查器与注册门，但不执行证据命令；证据执行与逐 case
  留痕属于收口”这句话没有新的不实之处。

④ **新增 case 是否真能失败？** 判断新增的两个正例（三位 checklist 引用、manual
  AC-101）在把修复回退后是否会红；新增反例是否能挡住“把位宽放到任意长”的退化。
  你只需读代码判断，**不要运行测试**。

## 输出格式

先给结论：`PASS` 或 `FAIL`。然后按严重度列 findings，每条写：

- `P0/P1/P2/P3` | `文件:行` | 一句话问题 | 为什么 | 建议改法

没有 findings 的级别写“无”。P0/P1/P2 必须给出可执行改法。最后写一段
“未能证明的事项”（例如你没有运行测试，所以运行时行为只能从代码推断）。
