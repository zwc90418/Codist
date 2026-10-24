# 评审任务（第 8 轮）：T06「doctor 与可移植性」R4 修后验收（只读）

你在评审 `F:\codist` 仓库（Windows）。**只读**：不得修改任何文件、不得执行写盘命令、不得联网、不得 `git commit`。
**不要读真实凭据文件**（`F:\_df_agent_home\dsh` 下的内容不在评审范围；只看仓库内夹具）。

## 背景

- 合同：`drawings/DRW-0002.md` rev14（`953991a6…`，账本 seq 60），钉 PRD-0001 rev11。
- 你第 7 轮判 **不能收**：3 条实现 p1（F1 canonical 键双向错、F3 括号/逗号漏报、F3 占位值前缀）+ 3 条 p2（F5 分类错位、F2 路径表不点名、F4/F7 文档假话）+ 1 条 p3（计数）。原文见 `dispatch/DRW-0002/review-round7-codex.md`。
- 我的裁决 `dispatch/DRW-0002/T06/ruling-r4.md`（F1–F7）已发，worker 已修：代码 **`e3584d3`**（T06-R4），收据追加 **§R4**。
- 本轮范围：`git diff 96dd974..HEAD`。`96dd974` 是我入册第 7 轮审查与 G-37 的督导提交，只碰 `dispatch/**`。
- 环境：`PYTHONPATH=src`，`python` = `E:\python\python.exe`。全量应 **697 tests OK / 0 skip**。

## 你的任务：只验 R4 是否真修 + 有没有新伤

1. **F1 canonical 键按层级判**：`records:` 下多一层 `wrong/key:` 再出现记录键 → `unset`；带引号的 `"client-connection/browser-session":` + 值畸形 → `set`；空文件/别的记录 → `unset`。另试：缩进混合 tab、键名含尾随空格、`records` 出现两次。
2. **F2 键名边界**：`(token=…)`、`{x: 1, secret: …}` 要报；`xpassword=…` 不报。
3. **F3 完整值判定**：`password=set-R7_MARK`、`url?api_key=unset.R7_MARK` 要报；`password="set"`、`url?token=&x=1`、`def f(a, secret: bytes)` 不报；顺手找漏：`secret:  R7`（两个空格）、`password =R7`、`token=R7;` 结尾分号、`api_key='R7'`、行尾 `\r`。
4. **F4 doctor 四因**：absent / unreadable / unparsable / record key absent 各自可达且对得上（`not valid yaml` → unparsable；注释里出现键名 + `records:` → record key absent）；公共状态仍 `set/unset`、unset 退 2、不打印路径与值。
5. **F5 路径表**：读失败/坏编码都点名用户给的 `<paths-from>`。
6. **F6 文档说真话**：`docs/HANDOFF-SUPERVISOR.md:131` 应恢复成"`drawing check` 的命令不许出现 `http://`"这一**原句**（该限制仍成立：`drawing_checks._portable` 没有左边界）。若文档又出现"已修/不再误判"之类不实陈述 → p1。另核其余 8 份文档没有为过扫描而改事实。
7. **F7 计数**：收据 §R4 的冻结分类计数（现应为 `E_PORT_SECRET 23 / E_PORT_PATH 16 / E_PORT_HOSTNAME 3`，总 42、文件数按实测）与豁免表条数是否与实测一致；`--all` 输出是否 `清理 0 处，冻结 42 处`。
8. **豁免表的诚实性**：R4 把 `tests/test_contract_checklist.py` 加进豁免表（理由：`subTest(token=…)` 关键字实参被 F3 判成凭据）。判：这是"必要字面量"还是"用豁免吃掉规则误报"？该文件里有没有真凭据风险？若是误报，最小修法是什么（不许放宽检测面）。
9. **新伤**：R4 是否碰了授权外文件（授权清单见 ruling §2；实测自审 1 条 `docs/PORTABILITY-EXEMPTIONS.json` 续改，属裁决授权、机器块无 `writes` 的声明缺口）；`AGENTS.md` 是否未动；全量、`doctor`、`portability --all`、两图 `drawing check`、`plan --check`、`ledger verify --full` 是否全 0；`doctor.py` / `portability.py` 行数是否仍 ≤400；`dsh_bridge.py` 是否仍只动 `credential_state` 面。
10. **残余风险**：R4 收据列的边界是否成立、有没有漏的（尤其 F3 的 false-negative 面、F1 的缩进/引号边界）。

## 输出

- 分级 **p1 / p2 / p3**；每条给 `文件:行` + 一句问题 + 能跑的最小反例 + 建议改法。
- 明确区分**实现缺陷**（本轮该修）与**合同/口径问题**（要改 `drawings/**`、码表或督导钉的口径）。
- 最后一行：`能收` 或 `不能收` + p1 清单。
