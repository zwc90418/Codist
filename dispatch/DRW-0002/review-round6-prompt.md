# 评审任务（第 6 轮）：T06「doctor 与可移植性」整体审查（只读）

你在评审 `F:\codist` 仓库（Windows）。**只读**：不得修改任何文件、不得执行写盘命令、不得联网、不得 `git commit`。
**不要读真实凭据文件**（`F:\_df_agent_home\dsh` 下的内容不在评审范围；只看仓库内夹具）。

## 背景

- 合同：`drawings/DRW-0002.md` rev14（`953991a6…`，账本 seq 60），钉 PRD-0001 rev11。
- 已交付：T01–T05（全部复核通过）；**本轮 T06「doctor 环境判定与可移植性」**（REQ-05、AC-08/09）。
- 收据：`dispatch/DRW-0002/T06/receipt.md`；任务书 `dispatch/DRW-0002/T06/prompt.md`（§5 的判定口径是督导钉的）。
- 基线 `3ef8d72`；本轮范围 `git diff 3ef8d72..HEAD`（`3d9290e`、`d1a6223`、`6e81343`）。
- 环境：`PYTHONPATH=src`，`python` = `E:\python\python.exe`。全量 `python -m unittest discover -s tests -t .`（现应 680 OK / 0 skip）。
- 前一轮（T05）结论见 `dispatch/DRW-0002/review-round5-codex.md`（能收），别重复历史问题。

## 你的任务

1. **凭据红线（最高优先）**：`src/codist/doctor.py`、`dsh_bridge.credential_state`、测试与夹具，任何路径都不能把值打出来（stdout/stderr/`--json`/异常消息/日志）。请自己构造带**标记字符串**的假凭据文件跑一遍，确认输出里不含该串；也检查夹具里是否有"看起来像真凭据"的内容。
2. **portability 的检测面**：
   - 盘符/绝对路径/主机名/明文凭据四类，各有正例与**反例**（不该命中的别命中）；
   - 特别注意：盘符规则 `[A-Za-z]:[\\/]` 会不会把 **URL scheme（`http://`、`https://`）** 也当盘符？如果会，`docs/DSH-BRIDGE.md` 里把 `POST http://127.0.0.1:55087/api/session/list` 改成 `POST /api/session/list` 这种"为绕开误报而改文档"是否可接受？请判级别并给最小修法。
   - 退出码：命中 2、输入/豁免表错误 3、参数错 3；`--all` 是否真的排除 `dispatch/**` 与 `reqdiscuss/**`；`--paths-from` 与 `--root` 的组合是否越界读文件。
3. **豁免表**：`docs/PORTABILITY-EXEMPTIONS.json` 12 条（2 个目录条目）。逐条判：是不是"代码/夹具里的必要字面量"，有没有把文档类的真问题吃进来；`due=2026-11-06` 之后过期是否会被拒；缺 `reason`/`due`、重复路径、绝对路径是否都拒。另判：把 `src/codist/dsh_bridge.py` 整个文件豁免，是否比"收紧正则"更差。
4. **文档清理**：`AGENTS.md` 是否只动了第 10 行；8 份 `docs/**` 的改动是否只是"去掉机器路径"而没有改变原意/事实（尤其 `docs/HANDOFF-REV18.md`、`docs/HANDOFF-REV21.md`、`docs/HANDOFF.md` 这类历史记录）；有没有把可复核的事实改成模糊措辞而丢失信息。
5. **doctor**：四项固定键序、缺项 `E_DOCTOR_MISSING` 退 2、参数错退 3、离线、不写盘；`--credentials PATH` 与三态判定是否只看记录键；失败/降级信息是否够定位但不泄漏。
6. **dsh_bridge 移交面**：`git diff 3ef8d72..HEAD -- src/codist/dsh_bridge.py` 是否**只新增** `credential_state`；既有签名/返回结构/投递路径没动；`tests/test_dsh_bridge*.py` 仍绿。
7. **规模与回归**：`doctor.py` 141 行、`portability.py` 239 行（`ceilings.file_lines: 400`）；全量 680；两图 `drawing check`、`scan --root .`、`plan --check`、`ledger verify --full`、`doctor`、`portability --all` 各应 0（`portability --all` 输出应为"清理 0 处，冻结 36 处"）。`.tmp-secret.txt` 已在 2026-10-23 由 operator 侧删除（`dispatch/M1-CLOSE/secret-removal.md`），本轮不许重新引入。

## 输出

- 分级 **p1 / p2 / p3**；每条给 `文件:行` + 一句问题 + 能跑的命令或最小反例 + 建议改法。
- 明确区分**实现缺陷**（本轮该修）与**合同/口径问题**（要改 `drawings/**`、码表或督导钉的口径）。
- 最后一行：`能收` 或 `不能收` + p1 清单。
