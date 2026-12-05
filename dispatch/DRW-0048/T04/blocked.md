STATUS: blocked

## 阻塞与下一步

DRW-0048 rev4（M10A）T04 的 C-03 / AC-218 c3 未通过；C-04 整包因此退出 1。`arch.line_limit=500` 已通过 doctor 的写集余量判定（450 行，余 50 行），但真实 worker 在生成 L1 时退出 3，尚未到选组或启动通道。

- `src/codist/worker.py:267` 调用 `ledger_view.build_tier(root, 1, now=stamp)`。
- `src/codist/ledger_view.py:358` 无条件调用 `agents_config.resolve(base, include_legacy=False)` 获取自评审轮数；`build_tier` 不接受已解析配置或 project replacement。
- `src/codist/agents_config.py:160` 拒绝项目层未知段 `arch`，实测 `E_FIELD_OUT_OF_RANGE: project: unrecognized configuration section`。完整调用栈在 `dispatch/DRW-0048/T04/run/10-config-seam.out`。
- **建议督导先交付 REQ-184 的 `agents_config.py` 正式配置注册**，再复派 T04。若仍保持 section 闭集，需要额外授权为 `ledger_view.py` 的 L1 配置读取增加注入接缝，并核对 `review_channel.py` 中直接重读配置的受管评审路径。未改这些文件，未替换或跳过 L1，也未把 C-03 改成只测 doctor。

## 已实现与已验证

- `src/codist/doctor.py:245` `interpreter`：Python ≥ 3.12 且可加载 Asia/Shanghai；失败 `E_FIELD_OUT_OF_RANGE`。
- `src/codist/doctor.py:246` `temp`：解析系统 TEMP，须为仓外目录且可实际写入；失败 `E_FIELD_OUT_OF_RANGE`。
- `src/codist/doctor.py:253` `git-worktree`：只读 rev-parse，要求 Git 工作树且无 merge/rebase；失败 `E_FIELD_OUT_OF_RANGE`。独立 CLI 总是给八项；派工已有非 Git 拒绝时不执行 Git 子进程。
- `src/codist/doctor.py:247` `review-model`：共享串行探针仅做 PATH 查找，至少一组评审通道有可执行文件；失败 `E_FIELD_OUT_OF_RANGE`。
- `src/codist/doctor.py:248` `wake-packet`：遗留唤醒包存在即拒绝并给归档命令；失败 `E_FIELD_OUT_OF_RANGE`。
- `src/codist/doctor.py:249` `drawing-pin`：可见活动图 pin 与正文 revision/hash 一致；失败 `E_FIELD_OUT_OF_RANGE`。
- `src/codist/doctor.py:250` `future-event`：账本事件不得晚于 now + 5 秒；详情报告超限 seq；失败 `E_FIELD_OUT_OF_RANGE`。
- `src/codist/doctor.py:251` `write-set-margin`：逐个计算写集文件行数与剩余行数；超限 `E_FIELD_OUT_OF_RANGE`。
- `src/codist/worker.py:262` 先预检后选组/探通道；C-02 确认没有子进程、通道调用或账本事件增加。`src/codist/worker.py:383` 在实际执行期间注入仓外每轮 TEMP/TMP/TMPDIR，随后恢复父环境。默认行限的独立回归通过，不能替代 C-03。
- `tests/test_m10_preflight.py:60` 追加四个规定用例；既有 ProtectedScan 两条未改，均通过。

## 生效行限来源

- 实仓是 `400/default`，当前活动 `DRW-0048/T04` 的 `doctor.py` 1283 行、`worker.py` 456 行超限；实仓也存在遗留唤醒包。未修改实仓配置、唤醒包或棘轮基线。
- C-03 夹具分别写入 `400/config` 与 `500/config`。450 行文件在 400 下被真实 worker 预检拒绝；500 下预检放行，但 L1 的配置闭集拒绝后续派工。

## 与 T03 的对接

- T03 的 D-04 未定义外层键；测试采用 JSON 数组，不发明包装字段。实仓清单尚无文件。
- `drawing_id`：与 `--dispatch-target` 的图号精确匹配。
- `task_id`：与任务号精确匹配；要求恰好一条命中，不能借清单取得 current 写权。
- `revision`：按 D-04 明示名称只读，校验和督导已激活的 current 图纸版本一致。写集摘要、阻塞码、码表版本、拒绝理由或建议动作不设新键、不作为授权，不改写清单。

## 证据

环境 `PYTHONPATH=src`。规定的 `py -X utf8` 在此宿主返回 112（`No installed Python found!`）；相应 `*-launcher.out` 保留原始输出。下表 `<Python312>` 为同机可直接执行的 Python 3.12.9；所有输出为原始 `2>&1`。

| Case | 命令 | 退出码 | 输出文件（相对本回执目录） |
|---|---|---|---|
| 开工图纸复核 | `<Python312> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md` | 2（四个尚未实现的测试方法） | `run/00-drawing.out` |
| C-01 | `<Python312> -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_preflight_reports_each_item -v` | 0 | `run/01-c01.out` |
| C-02 | `<Python312> -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_preflight_blocks_channel -v` | 0 | `run/02-c02.out` |
| C-03 | `<Python312> -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_dispatch_injects_external_temp_and_effective_line_limit -v` | 1 | `run/03-c03.out` |
| C-05 | `<Python312> -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_doctor_preflight_rejects_invalid_temp -v` | 0 | `run/04-c05.out` |
| C-04 | `<Python312> -X utf8 -m unittest tests.test_m10_preflight -v` | 1（5 过，1 失败） | `run/05-c04.out` |
| 实仓预检 | `<Python312> -X utf8 -m codist.doctor --preflight worker --json` | 2（唤醒包与行限） | `run/06-doctor.out` |
| 图纸复跑 | `<Python312> -X utf8 -m codist drawing check --stage list drawings/DRW-0048.md` | 0 | `run/07-drawing-recheck.out` |
| 写集 | `git status --porcelain -- src/codist/doctor.py src/codist/worker.py tests/test_m10_preflight.py` | 0 | `run/09-write-set.out` |
| 阻塞溯源 | `<Python312> -X utf8 -c <C-03 + sys.settrace 记录 build_tier 的 ConfigError>` | 1 | `run/10-config-seam.out` |
| 默认配置回归 | `<Python312> -X utf8 -c <Preflight 夹具 + worker run --dispatch-target DRW-0001/T01 + fake 通道启动 Python 子进程>` | 0 | `run/11-temp-default-regression.out` |

图纸机器块及账本只读复核：rev4 / seq 1321，PRD rev51 / seq 1304，ARCH rev52 / seq 1306，T01 完成/受理 seq 1329/1330。

## 写集与交接

`git status --porcelain` 的路径行（原始输出另有两条用户级 ignore 读权限警告）：

```text
 M src/codist/doctor.py
 M src/codist/worker.py
?? tests/test_m10_preflight.py
```

未写 Git、图纸、账本、PRD、ARCH、评审、其它派工目录、实仓 `.codist/agents.json` 或 `run/supervisor/`。未自评审，未创建 `draft.md` 或 `report.md`，未跑全量套件。等待督导决定配置接缝后另派。
