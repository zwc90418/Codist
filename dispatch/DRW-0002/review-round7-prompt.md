# 评审任务（第 7 轮）：T06「doctor 与可移植性」R3 修后验收（只读）

你在评审 `F:\codist` 仓库（Windows）。**只读**：不得修改任何文件、不得执行写盘命令、不得联网、不得 `git commit`。
**不要读真实凭据文件**（`F:\_df_agent_home\dsh` 下的内容不在评审范围；只看仓库内夹具）。

## 背景

- 合同：`drawings/DRW-0002.md` rev14（`953991a6…`，账本 seq 60），钉 PRD-0001 rev11。
- 你上一轮（第 6 轮）判 **不能收**：3 条实现 p1 + 1 条口径 p1（盘符正则把 `http://`/`https://` 当盘符，是我的口径写错）+ 4 条 p2。原文见 `dispatch/DRW-0002/review-round6-codex.md`。
- 我的裁决 `dispatch/DRW-0002/T06/ruling-r3.md`（F1–F8）已发，worker 已修：代码提交 **`b948490`（tag 信息：T06-R3）**，收据追加 **§R3**（`dispatch/DRW-0002/T06/receipt.md`，提交 `be7e188`、`efbf664`）。
- 本轮范围：`git diff 39eb451..HEAD`（= `b948490`、`be7e188`、`efbf664`）；`39eb451` 是我入册 G-36 的督导提交，仅改 `dispatch/**`。
- 环境：`PYTHONPATH=src`，`python` = `E:\python\python.exe`。全量应 **691 tests OK / 0 skip**。

## 你的任务：只验「F1–F8 是否真修好 + 有没有新伤」

逐条自己跑反例，**不要只读收据**：

1. **F1** 凭据文件有 canonical 记录键、但**没有 `kind`**（甚至值畸形）：`credential_state` 必须 `set`，`doctor` 退 0。另验：空文件、只有别的记录 → `unset`。
2. **F2** `--paths-from` 指向坏 UTF-8 / 读不了的文件：必须**退 3**并静态点名文件，**不得**输出"清理 0 处"退 0；且异常原文与文件内容不得回显。
3. **F3** 行内明文凭据：`GET /?token=…`、`x = "password=…"`、`url?api_key=…`、行首 `password=…` 四种都要报；`password=set`、`secret: unset`、`password=`、`token: <占位>` 都**不报**；`Authorization: Bearer …` 与私钥块仍报。**任何输出不得回显值**（自己造带标记的假值验）。
4. **F4** 盘符左边界：`http://127.0.0.1:55087`、`https://github.com/…` **不应**报 `E_PORT_PATH`；`F:\…`、`C:/…` 仍必须报。并核：因为这轮改了正则，**被误报逼改的文档是否已按原事实恢复**（`docs/DSH-BRIDGE.md` 的 `POST http://…`、YAML `secret:` 占位；`docs/HANDOFF_TWO_MACHINES.md` 的 HTTPS clone；`docs/HANDOFF.md` 的解释器事实；`docs/HANDOFF-SUPERVISOR.md` 的 `http://`）——恢复后的内容与 **`git show 90e8b58:docs/…`** 的原意是否一致，有没有塞进新事实。
5. **F5** `doctor` 凭据细节要能区分 absent / unreadable / unparsable / record key absent，公共状态仍只有 `set`/`unset`、unset 退 2、**不打印路径与值**。判：值得区分吗？有没有哪一支根本不可达或分类错位。
6. **F6** `--paths-from` 的表项逃逸：`..`、绝对路径、跨盘、以及 **junction/symlink** 指到 root 外，都必须退 3；合法相对路径仍要能读。
7. **F7/F8** 文档只参数化机器位置、不改事实；反例是否都进了测试（不许只写在收据里）。
8. **豁免表重算**：`docs/PORTABILITY-EXEMPTIONS.json` 由 12 条降为 9 条，被删的 3 条（`drawing_codes.py`、`dsh_bridge.py`、`portability.py`）是否确实不再命中（即删得对，不是为了变绿而放宽检测）；保留的 9 条是否逐条仍命中（`--all` 应报"清理 0 处，冻结 37 处"）。判：路径级豁免会不会把真凭据藏起来。
9. **新伤**：R3 是否碰了本轮授权之外的文件（授权清单见 ruling §2；督导自审实测 2 条声明缺口：`docs/PORTABILITY-EXEMPTIONS.json` 续改与 `dispatch/**/receipt.md` 续改，均为裁决授权，不判越界）；`AGENTS.md` 是否未动；全量、`doctor`、`portability --all`、两图 `drawing check`、`plan --check`、`ledger verify --full` 是否仍全 0；`doctor.py`/`portability.py` 行数是否仍 ≤400。
10. **残余风险**：收据 §R3.6 的 7 条是否成立、有没有漏掉的（尤其 F3 的 false-negative 面、F1 的文本兜底误判面、F2 对二进制文件的态度）。

## 输出

- 分级 **p1 / p2 / p3**；每条给 `文件:行` + 一句问题 + 能跑的最小反例 + 建议改法。
- 明确区分**实现缺陷**（本轮该修）与**合同/口径问题**（要改 `drawings/**`、码表或督导钉的口径）。
- 最后一行：`能收` 或 `不能收` + p1 清单。
