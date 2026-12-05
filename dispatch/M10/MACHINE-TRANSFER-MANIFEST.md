# 换机搬迁清单（r4 调查，2026-12-02）

> 口径：**不再走 GitHub 私有仓推送**，改用硬盘整体搬运；目标机还原到"同一条目录链、盘符可变"。本文把仓库里一切机器路径写成 `<X>:` 占位（本机实测为 `F:`），还原时整段替换。
> **2026-12-05 补充**：上面的“不再走 GitHub 私有仓推送”仅是当时的整机传输决策；操作员随后新增的逐任务 GitHub 同步规则已取代它作为日常施工同步口径。每个任务正式 `accepted` 后仍须按 `docs/roles/SUPERVISOR.md` §5.1 提交、push、开 PR、合并；本清单的字节保真要求继续用于整机搬迁。
> 本文只调查与列清单，**未移动/未删除任何文件**。结论先行：真正会出事的是三处耦合（DSH 会话 ↔ `workspace.json` ↔ 盘符、`ledger/HEAD.json` 不入库、`.gitattributes` 的逐字节证据），不是体积。

## 0. 传输方式硬约束（先看这段）

1. **必须字节保真**，不许任何会做换行规范化的通道（`git clone` 重签出、文本模式 FTP、编辑器批量另存）。原因：`.gitattributes` 明确把 `dispatch/**/*.out`、`dispatch/**/gates.log`、`dispatch/**/*.out.txt`、`arch/ARCH-0001*.md` 标成 `-text`，这些文件的 sha256 已写进账本与收据；一旦 CRLF→LF，`arch check` 报 `E_ARCH_SNAPSHOT_HASH`，历史收据全部对不上。
2. 推荐：`robocopy <X>:\codist <Y>:\codist /E /COPY:DAT /DCOPY:DAT /R:1 /W:1 /XJ /NFL /NDL`（`/XJ` 跳过联接点，`/COPY:DAT` 带时间戳，不做任何内容改写）。
3. **搬运期间两台机都不能跑 `codist.supervisor`/worker**：`ledger/.lock` 是单机锁，进程还活着时复制出来的账本可能少最后一条。
4. 搬完在目标机先 `git status --short` 与 `py -X utf8 -m codist.ledger verify --full`，再谈其它。

## 1. 必须搬（P0）

| 源（盘符处写 `<X>:`） | 体积 | 为什么必须 |
|---|---|---|
| `<X>:\codist` 整目录（含 `.git`） | 2,138 MB / 53,411 文件 | 仓库 + 全部历史。`.git` 单独 75.5 MB，含 3,851 对象文件；不搬 `.git` 等于没有账本以外的历史 |
| `<X>:\codist\ledger\HEAD.json` | 169 B | **`.gitignore` 第 7 行把它忽略了**，仓里没有。缺它账本读不出 head（现在 `last_seq=1648`、`last_hash=62ad8e36…`） |
| `<X>:\_df_agent_home\dsh\sessions\--F-codist--` | 360.7 MB / 204 个会话正文 | 你明确要的 DSH 会话记录（本仓全部会话，每个目录一份 `session.v4.jsonl.zstd`） |
| `<X>:\_df_agent_home\dsh\storages\workspace.json` | 10 KB | **会话索引**：`tables.workspaces[].path`（`<仓库根>`）+ `sessionIds`（144 条）。只搬 sessions 不搬它，界面上会话会全部消失 |
| `<X>:\_df_agent_home\codex\auth.json`、`config.toml`、`installation_id` | < 10 KB | 评审通道（`codex exec -m gpt-6.2-astra`）的身份与默认参数；缺了评审跑不起来 |
| `<X>:\_df_agent_home\agy\_credentials.*` 一类的小文件（整个目录也行） | 237 MB | worker 通道 `agy` 的登录态，整个目录一起搬最省事 |

## 2. 建议搬（P1）

| 源 | 体积 | 说明 |
|---|---|---|
| `<X>:\codist\run\` | 1,384 MB / 33,869 文件 | 全部施工证据与我的复跑脚本（`run/m11/*.py`：签名、验收、取数、追账脚本共 40+ 个）。**`run/` 被 `.gitignore` 忽略**，不搬就再也复现不了我这轮跑的 C-id；其中 `RUN13` 649 MB、`m11` 505 MB、`supervisor` 103 MB、`workers` 70 MB 属纯日志，可只搬 `run/m11` + `run/investigations` + `run/gates.log`（约 520 MB） |
| `<X>:\_df_agent_home\dsh\attachments` | 26 MB | 聊天里贴过的图片/附件；会话引用它们 |
| `<X>:\_df_agent_home\dsh\.credentials.yaml` | 5 KB | 登录凭据。**单独手工搬，不要跟仓库混在一起，不要进任何日志/提交** |
| `<X>:\_df_agent_home\dsh\llm-deepseek`、`our-free-model`、`openai-gateway`、`channel-pack`、`task-board`、`skin-center`、`.agent-presets` | 总计 < 1 MB | 渠道与预设配置，很小，整搬省事 |
| `<X>:\_df_agent_home\codex\thread_history_1.sqlite`、`logs_2.sqlite`、`state_5.sqlite` | 3,281 MB 整目录 | 评审线程历史（594 MB + 12 MB + 36 MB）。不是必需，但"当初评审说了什么"只有这里有 |

## 3. 不要搬（临时/垃圾，逐条都有出处）

| 源 | 体积/数量 | 为什么 |
|---|---|---|
| `<X>:\tmp03v6ptxe` … 共 **18 个** `tmp????????` 目录 | 全空，12-02 06:35 建 | 某轮 worker 的临时根残留，空目录 |
| `<X>:\codist-stage-20261127-*` 共 **13 个** | 除 `-0008`(0.3 MB) 外全空 | 11-27 那次"staging 演练"的残留，正文早已在仓库历史里 |
| `<X>:\` 根下 16 个散文件：`t07-c01.json`、`t07-c02.json`、`t07-c03.log`、`t07-c04.log`、`t07-c04-probe.log`、`discover*.out`(6)、`req.out`、`check-out.json`、`df_leg18_store_backup_20261017.json` | 16 个文件 | 十月/十一月的一次性探测输出，从没进过仓库，也不再被引用 |
| `<X>:\codist\__pycache__`、任意 `*/__pycache__`、`*.pyc` | — | 解释器缓存，目标机会重建 |
| `<X>:\codist\ledger\.lock` | 1 B | 单机锁文件；搬过去会让新机以为账本被占用 |
| `<X>:\codist\.codist\agents.json.bak-20261127-0326` | 908 B | 11-27 改 `agents.json` 时留的备份，正式文件在 |
| `<X>:\codist\drawings\DRW-0056.rev1.json` + `<X>:\codist\drawings\archive\DRW-0056.rev1.md` | 23.8 KB + 39.9 KB | 陈旧候选（钉 ARCH rev67，账本无对应 amend 事件），不是正本。搬过去只会变成"假票"，先确认来源再决定删；见 `HANDOFF-SUPERVISOR-r4.md` §2 |
| `<X>:\codist\run\t05-tmp-*\`、`run\tmp\tmp*\`、`run\workers\...\gate-temp\tmp*\` | 3 个目录当前**拒绝访问** | 权限残缺的临时根，robocopy 会报错；加 `/XD` 排除或先提权清理 |
| `<X>:\codist\dispatch\**\tmp\` | — | `.gitignore` 第 13 行忽略的临时目录，worker 中途残留 |
| `<用户临时目录>` 下 `cdskill_*`、`df_review_*`、`rw0*` 共 **38 个** | — | 早前 DSH 测试会话的工作目录残留（`sessions/` 里还躺着 25 个指向它们的空会话，`--C-Users-cui-AppData-Local-Temp-*--`） |

## 4. 旧实验目录（在 `<X>:\` 根，不在仓库里）— 建议打包归档，不随迁

| 目录 | 体积 | 内容判断 |
|---|---|---|
| `codist-head` | 82.4 MB / 8,744 文件 | 11-26 的"HEAD 对账"实验副本 |
| `codist_t4base` | 62.8 MB / 6,554 文件 | T4 基线实验副本 |
| `codist-review-evidence` | 22.5 MB / 86 文件 | 11-04 评审证据导出 |
| `codist_run12` | 16.4 MB / 525 文件 | RUN12B 冷启动沙箱（M9 交接文档里有引用） |
| `codist-r4-rehearsal` | 9.2 MB / 660 文件 | 11-03 排练副本 |
| `codist-review` | 5.7 MB / 71 文件 | 11-02 评审通道实验 |
| `codist-quarantine` | 0 个文件 | 空壳 |
| `<X>:\tmp` | 4.6 MB / 47 文件 | 通用临时，非 codist 专有 |

处置建议：这 8 个压成一个 `codist-experiments-2026.zip` 留在旧盘/移动盘即可，**不进新工作区**；唯一有引用价值的是 `codist_run12`（`docs/HANDOFF_TWO_MACHINES.md` 与 `dispatch/RUN12B/run.json` 提到），其余纯副本。

## 5. 目标机必须重做的机器级设置（不在任何目录里）

1. **盘符建议保持 `<X>:`（本机盘符已脱敏）**。原因：`storages\workspace.json` 里 workspace 的 `path` 与 `sessions\--F-codist--` 这个**桶名**都由绝对路径派生。盘符一变，`sessions` 里的正文还在，但界面按新路径找不到对应桶——DSH 会用新路径另建一个空桶，你看到的是"会话全没了"。改 `workspace.json` 的 `path` 再重命名桶目录**未经验证**，别指望。
2. `DSH_HOME` 是**用户级环境变量**（本机 `<用户目录>\_df_agent_home\dsh`），不在仓库里；目标机要重新设成同形路径。
3. `PYTHONPATH=<X>:\codist\src`（本仓所有命令都按这个前缀跑）；Python ≥3.12，入口优先 `py -X utf8 -m codist.<模块>`。
4. `git config user.name/user.email`；`.git` 里的 remote 仍指向私有仓（不推也不影响本地提交），若要彻底脱钩需单独决定。
5. worker 通道 `agy`、评审通道 `codex` 的安装位置在仓库外（`%LOCALAPPDATA%\agy`、`<X>:\_df_agent_home\codex`），见 §1/§2。

## 6. 到目标机后的验收（顺序固定）

```text
git status --short                       # 只剩已知 WIP（见 HANDOFF-SUPERVISOR-r4.md §现场）
py -X utf8 -m codist.ledger verify --full   # exit 0；last_seq=1648 / last_hash=62ad8e36…
py -X utf8 -m codist.arch check arch/ARCH-0001.md --root .   # 预期 1 红 + 2 告警，原因见交接书
py -X utf8 -m unittest tests.test_ledger_store tests.test_closure_replay_basis
```

## 7. 已知风险（我做过的判断，别当成已验证）

- **DSH 会话能否在新机上"点开就续"没有实测**。我只核到：会话正文在 `sessions\--F-codist--\<id>\session.v4.jsonl.zstd`，索引在 `storages\workspace.json`，桶名由路径派生。保盘符是最省事的确定性做法。
- `run/` 与 `dispatch/**/tmp/` 的忽略规则意味着**只用 git 搬会丢证据**；本清单用整目录复制规避，代价是 2.1 GB 里有 1.4 GB 是日志。
- 仓库里 `<仓库根>` 字面量只出现在 `dispatch/`（1046 个文件）与 `run/`（153 个），**`src`/`tests`/`arch`/`prd`/`ledger`/`drawings`/`scripts` 一处都没有** —— 说明代码与门禁是可移植的，换盘符不影响跑测试；受影响的是历史证据日志（它们本来就是"当时的真实输出"，不必改写）。
- 若目标机用不同的用户目录（`<其它用户目录>`），`sessions` 里那 25 个指向 `%TEMP%` 的空会话会失效，无影响。
