P0: 2  
P1: 3  
P2: 1  
P3: 0

## 九问裁定

1. **P1-1 git 不再 spawn：部分修复。** Git 检查已改为文件读取；普通工作树和 linked worktree 都从各自的 Git 目录查 merge、rebase、cherry-pick 标记。无 Git 且仅有 `fake` worker 时返回「不适用」。`tests/test_m10_preflight.py:159` 的确只让 `MERGE_HEAD` 一项失败，并断言通道、`Popen`、`subprocess.run` 均未调用，账本前后相等。但工作树识别仍会把残缺的 `.git` 判绿。
2. **P1-2 父进程不变：已修复。** 正式派工复制环境，仅在副本中覆盖 `TEMP/TMP/TMPDIR`，一路传到 Windows `Popen` 或 Linux owner `Popen`。`tests/test_m10_preflight.py:190` 在通道**尚未返回时**检查父环境，并读取真实子进程的三个值。旧调用不传 `env` 时，runner 和 `Popen` 仍省略该参数、沿用继承。
3. **P1-3 探针同源：部分修复。** 已覆盖「父 `TMP` 在仓内」：探针和正式执行分别得到独立仓外目录。但 `_live` 判断继承值安全时，会丢弃刚构造的 `env`；此时只有探针日志目录是每轮独立的，子进程环境不是。未满足 rev5 D-04 的「含探针路径」。
4. **P1-4 审批形状：已修复。** `src/codist/doctor.py:68` 直接调用 `arch_ratchet._valid_approval`。缺字段、空字符串、布尔值、非整数及 `lines <= LINE_LIMIT` 均拒绝并给 fix；完整审批取 `max(row.lines, approval.lines)`，等于上限可放行。不是第二套审批判据。
5. **P1-5 review-model：已修复。** `src/codist/doctor.py:129` 创建默认关闭 live probe 的适配器，复用 `_availability`：`fake` 不查 PATH，`custom-cli` 查展开后的 `argv[0]`，`codex/agy` 查实际程序，`dsh` 查桥接条件。`tests/test_m10_preflight.py:287` 还断言 `_live` 未调用。
6. **P1-6 drawing-pin：部分修复，并引入收口回归。** 无注册图返回「不适用」；仅有一份注册且从未激活时，无论正文是否匹配都拒绝并给 fix。但**旧 pin 可掩盖新注册版本**；反过来，只有已关闭历史图时又会误拒。
7. **P1-7 temp 无副作用：已修复。** `src/codist/channel_adapter.py:28` 先解析候选路径，只有仓外路径才能进入写探针。`tests/test_m10_preflight.py:257` 将三个变量均指向仓内，同时断言 `gettempdir()` 和 `NamedTemporaryFile()` **零调用**；这次证据覆盖了上轮遗漏的试写。
8. **P2-8/P2-9 与回归：已修复。** `src/codist/worker.py:217` 在读取清单前检查固定路径各级链接、reparse point 和解析后的根内关系；有 Windows junction／POSIX symlink 拒绝用例。`tests/test_worker_entry.py` 相对 HEAD 无差异，run3 原套件为 27/27。`process_tree` 的 diff 只增加可选 `env` 透传，缺省 `Popen` 调用参数不变；Windows Job Object 和 Linux owner 的启动、回收逻辑未改。
9. **新风险：有。** 显式环境来自父环境副本，不传 `env` 也不会丢失继承变量；没有证据表明子进程比旧实现多获得了凭据。但新字段没有运行时校验，而且完整环境现在会进入 `ExecRequest` 的默认文本表示。

## Findings

- [P0] `src/codist/doctor.py:105` — **Git 工作树可假绿。** 非 Git 目录只要有 `.git/HEAD` 普通文件就被认作工作树，不检查 HEAD 内容或仓库结构。`tests/test_m10_preflight.py:76` 的绿灯夹具本身就只创建了这个文件。建议保留零 spawn，验证 HEAD 和公共 Git 目录的必要结构；分别用有效仓库和只有 HEAD 的残缺目录锁定正反例。
- [P0] `src/codist/doctor.py:145` — **旧 pin 可使新注册版本假绿。** 同一图 rev1 已激活，rev2 已注册但未激活，正本仍为 rev1 时，`active_registration()` 返回的是 rev1 的注册记录；这里拿 rev1 正本对 rev1 注册做校验，便报告匹配，完全没检查 rev2。这正是 amend 已注册、正本未搬、激活未补的状态。建议先核对本次待验注册的 `id/revision` 与活动 pin，再对该注册验正文。
- [P1] `src/codist/channel_adapter.py:234` — **探针的显式环境有条件才生效。** `isolate=False` 时传 `env=None`，spawn 重新继承当时的父环境；即使父环境一直安全，也不是 D-04 要求的每轮目录。若检查后、spawn 前父环境变化，仓内 `TMP` 仍可被继承。建议探针始终传已构造的 `env`，补一条父 TEMP 原本就在仓外的 spawn 边界断言；普通旧调用仍可省略 `env`。
- [P1] `src/codist/doctor.py:139` — **正常收口后会误拒。** 全部图纸已关闭时没有活动 pin，但 `src/codist/next.py:95` 在没有开放候选时会返回历史 `fallback`。预检因此要求重新激活一张已关闭的图，而不是报告无待验图。建议区分「有未关闭候选但缺 pin」与「只有历史注册」，补关闭后进入下一阶段的用例。
- [P1] `src/codist/channel_adapter.py:243` — **新增 `env` 绕过请求形状校验。** 原有字段仍严格检查，但传入非映射或含非字符串值的 `env`，`fake` 直接成功；真实通道则可能写完 spool 才以启动故障返回，而不是输入拒绝。建议在 fake 分支和任何 I/O 之前校验并固定 `env` 快照，非法请求统一返回 `rejected/E_FIELD_OUT_OF_RANGE`。
- [P2] `src/codist/channel_adapter.py:58` — **完整父环境进入默认 `repr`。** `round_temp_env` 复制全部变量，dataclass 默认会把 `env` 的键值写进请求表示。未发现本次已落盘泄密，但打印请求或断言失败即可暴露敏感值。建议将该字段设为 `repr=False`，并用哨兵值验证诊断文本不含环境内容；不要为脱敏而删掉子进程正常需要继承的变量。

已只读核对 bundle 的六个 SHA-256 与字节数，全部匹配。15/15、27/27、11/11 与 run3 收据一致，本轮未重跑套件、未改文件、未写 Git。已披露的 rev52 行限红项未重复计入 findings。

## 结论

fail