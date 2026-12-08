# DRW-0065 第二十轮 Carbon 评审通道

PRD rev54 的全量合法化 baseline 和 DRW-0065 首钉均迁移到 agy `gemini-4-carbon-high`。共享宿主分别保留 1800 秒与 900 秒外层预算，Windows Job 在恢复挂起进程前接管进程树。`.codist/agents.json` 中 `review.code` 和 `review.prd` 使用 agy/google/carbon/high，施工仍用 sol，官方干跑仍用 agy neon。

## 原始证据与门禁

- `.tmp/run_agy_review_evidence.py` 绑定提示词正文的 SHA-256，实际提示词首行和终态 JSON Schema 使用同一个 `request_hash`。回放校验完整 argv、退出码、CLI 日志中的 UTF-8 `promptLength`、Carbon 身份、仓库 cwd、plan、terminal sandbox、always-proceed、唯一 init/result、conversation ID 与 SUCCESS。宿主核对终态 response 和答卷的规范化原字节。
- 仅接受批准 helper 的原生 `run_command`。ACTIVE/DONE 以 step 匹配，失败调用可重试，成功证据复核单段与每批 8192 原始字节上限、UTF-8、区间、总长、SHA-256 和终端可见文本，要求完整覆盖。宿主将原始 stream、CLI 及 stderr 日志、执行记录、工具事件、可取得的答卷及可装配的报告保存在 attempt。模型运行期间比较实际仓、隔离工作区及官方排除的评审目录和 ledger 快照。
- PRD binding @3 从密封原件重放，绑定一次性 override、58 份实读材料、原始 attempt 和 7 份实现及校验文件。保留 214 REQ、240 AC 定义区间、模板理由拒绝、PRD 六问真实引用、零发现和官方报告校验。
- 首钉 binding @3 在注册时按 12 份密封本地源码及校验文件重放原件，重建答卷与正式报告。保留 drawing-four、AC-238 判级、214 REQ/240 AC 覆盖、作者互异、Windows 报告密封和官方 `codist.review check`。三份干跑补充输入以材料清单序号压缩重复路径，保留每个字段和原件摘要，离线验证完整提示词可放入 Windows argv。
- 十二份原始作者日志依序进入评审绑定与注册密封，绑定包含日志长度、SHA-256 和会话。第十二份 `drw0065-carbon-review-r20.log` 的真实 workspace-write 会话为 `01a24e28-c643-7831-9a12-b7151a22dd20`。

## 候选与复核

| 项目 | 结果 |
|---|---|
| 候选全文 | 67,694 字节，SHA-256 `d7b194366ba73dd0c5bfd9892204a5f7998998f2689a1eadffe81ea5a368ceea` |
| 机器块 | `drawing_hash` 为 `354ae91f6aae438453c67cb57043775501826bbd153dc9a2244cb08e73425781`，与正文一致。去掉第十二条作者日志路径后复得 r19 机器哈希 |
| 保护与材料 | 117 条唯一 forbidden 覆盖 12 个互异作者会话。77 个批准材料路径唯一，缺件为正式 PRD 合法化报告与 binding |
| 批准 bootstrap | SHA-256 `e574551f16fc280b76cf405144583ec9cf06f78925bca04db9fb9db2ab3b870c` |
| 规则与账本 | `codist.rules check` 通过，只读账本已验证至 seq 2023，DRW-0065 未注册 |

```powershell
$env:PYTHONPATH = "$PWD\.tmp;$env:PYTHONPATH"
python -B -X utf8 -m unittest -v test_drw0065_registration_review test_drw0065_bootstrap_snapshot test_drw0065_review_session test_prd_rev54_legalization test_agy_review_evidence
python -B -X utf8 -m codist.rules check
```

五套离线测试共 120 项，119 通过，Windows symlink 用例因 WinError 1314 跳过。206 份 `.tmp` 顶层 Python 文件 AST 通过。完整测试输出为 `.tmp/drw0065-carbon-r20-tests.out`，SHA-256 `56923ac65f8aef4f40a9997d473e453fb96533d096269e6f64eca74c6ac7873e`。测试替身覆盖非 helper 拒绝、失败重试、终答替换、零写入、进程树清理、原件重放、源码替换、F-02 和正式报告的锁外读取与锁内绑定。

## 督导接续

真实 override、baseline、上游证据与干跑提示词构建、官方干跑、首钉、注册、激活和 Git 写入均未执行。此次只读取了督导已有 Carbon 探针的格式。当前 worker 令牌的实际仓零写入扫描在既有 `tmp_jng3m4h` 遇到 WinError 5，离线夹具中两处临时目录也无法由本令牌删除。正式运行须由督导宿主先通过实际仓快照，随后按候选既有顺序执行 override、baseline、证据构建、neon 干跑、Carbon 首钉与注册。
