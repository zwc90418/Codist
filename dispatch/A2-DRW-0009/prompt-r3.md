# A2-1r3：按复评 r1 修两条（其中一条要动生产代码，已授权）

复评 r1（`dispatch/A2-DRW-0009/review-r1.md`）结论 **fail**，2 条。签字稿的语义、pin、两条负例、AC-86 四句中的
②③④ 它都核过并认可；它挡的是这两条。

## A2-R1-01（P1）：生成器没产交付物草稿 —— 授权改生产代码

REQ-67 与设计（`docs/M2-EXECUTABILITY-DESIGN.md:96`、PRD rev13 delta）都写「输出图纸骨架（任务/依赖/**交付物**/traces 草稿）」，
但 `scaffold_model.propose` 只产 `task_id/title/req_refs/ac_refs/depends_on`；注册正例里的交付物来自夹具
（`tests/change_support.py:265`），不能反证生成器产出过交付物。

**本轮授权你改 `src/codist/scaffold_model.py`**，规则按这条来（机械、可核，不许发明）：

- 每个派生任务的**交付物草稿**由它认领的 AC 推导：从 PRD 的 `acceptance[].verify.cmd` 里取
  `python -m unittest <module>` 的模块路径 → `tests/<module>.py`（`.` 换成 `/`，如
  `tests.test_scaffold_gate` → `tests/test_scaffold_gate.py`）；
- 只接受 `verify.kind == "command"` 且命令里能解析出上述形态的 AC；解析不出就**不产**该项，并在该任务上写
  `"deliverable_gaps": ["AC-xx 的 verify 命令无法推导交付物路径"]`（新键，加性）；
- 产出的形状：`{"id": "D-01", "kind": "artifact", "name": "<路径>", "req_refs": [<task 的 req_refs>], "ac_refs": ["AC-xx"]}`，
  同任务内按 `name` 排序去重，`id` 从 `D-01` 递增；
- **不许改**既有键的语义与命名；新键只在有内容时出现（无内容不写空数组以外的字段，空数组可以写）。
- 同步：`tests/test_scaffold_gate.py` 里对 C-02 的断言改为**直接断言原始 stdout** 的 `deliverables`（含
  `tests/test_scaffold_gate.py` 这一项，因为 AC-86 的 verify 就是该模块）；注册正例里把**生成出来的** deliverables
  传进候选，而不是用夹具的交付物（夹具只允许补生成器产不出的字段，并在注释里写明补了哪些、为什么）。

不许让既有测试变红；`python -m unittest tests.test_scaffold_gate` 必须仍 0。

## A2-R1-02（P2）：签字稿与实跑相反

文首（`:5`）说「实际注册仍待验证」，C-01 的 `expect` 说「此步不验证实际注册」，X-01 只要求图检查为空；
但 C-01 实际已经验证了临时根的真实注册（`run/dryrun/C-01.out:7` 的 `drawing.validated`）。

改成如实：文首与 C-01 的 `expect`、X-01 的 `assert` 都要写清
「临时根必须新增一条与候选匹配的 `drawing.validated`；缺依赖时正式入口报 `E_ENTRY_UNREACHABLE` 且不落事件/产物；
仓库里的 DRW-0009 未执行 full 注册」。不许再写「不验证实际注册」。

## 收尾

1. 把当前签字稿归档到 `dispatch/A2-DRW-0009/superseded-r1/DRW-0009.rev3-signed.md`，
   工作稿**去掉 `confirmation`**（我重签）；重算并报告新的 `drawing_hash`（`confirmation` 不参与规范化，
   但正文/机器块会变，所以会变）。
2. 重跑：`run/dryrun/*.out`、`run/negatives/*.out`、两份 `summary.json`、`run/01-check-list.out`、
   `run/02-target-tests.out`、`run/facts.json`（用你现有的 `capture_evidence.py`），并更新
   `dispatch/DRW-0009/dry-run.md` 的 rev3 段（绑新 `drawing_hash` 前缀；rev1/rev2 字节不许动）。
3. 目标：`drawing check --stage list drawings/DRW-0009.md` 只剩 `E_PLACEHOLDER_MISSING`。
4. 更新 `receipt.md`（加 A2-R1-01/02 两行）与 `report.md`（`STATUS: done`，列退出码、新 `drawing_hash`、
   新 md sha256 与字节数）。**不要签字、不要注册仓库、不要 Git、不要跑全量、不要起评审。**

硬规矩不变：不改验收语义（scope / 任务数 / `must_not` / `done_when.fail`）、不删既有断言、不把未验写成已验。
