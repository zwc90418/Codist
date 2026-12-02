STATUS: done

# DRW-0054 rev1｜第三轮修订回执

候选正文和 JSON 镜像已原地同步；仍为 rev1，账本中无注册事件。范围仍为 T01/REQ-190/AC-216 与 T02/REQ-192/AC-218，两份 pin 和八个原用例命令逐字核对一致。

- **P1-1｜T01 / C-01、C-12、W-07**：在 close / 非 dispatch 分流前，按已验证活动 pin、active_contract 和 current_task 识别显式目标并传同一匹配行。原在飞、终态、熔断、lease、judge 和收敛守卫仍生效。C-01 对 next=done 和进入下一里程碑分别判精确目标跨重复 tick 只启动一次、无匹配不派后继普通任务。T01 精确写集增加既有 supervisor_judge.py 放纯选择器；supervisor_wake.py 只换分流和传参，不增 ARCH 模块、不改队列/预算/账本。
- **P1-2｜T02 / C-06、W-08**：在共用 _prepare 中，doctor.preflight 成功后、选组/探针前调用 _protected 枚举门；早于常驻 requested/started，保留原执行前后指纹。用同一不可枚举路径贯穿 CLI 与常驻，要求内层 BLOCK_WORKER_DENYLIST 和路径，分别断言零探针、零子进程、零新增派工事件；顶层 run/ 有容错对照。
- **P1-3｜W-01～W-08**：W-01～W-04 保留原正反例和原码，W-03 端点明确是 CLI 的 _prepare。W-06/EP-04 绑定 T01/C-01 的正反命令，真实包装器调用注入的 worker.prepare，匹配但版本漂移由原 judge 拒绝。W-05 绑定 T02/C-01 的非 fake 适配器加假 runner 正例，C-07 在实际 spool 父路径边界断言 E_FIELD_OUT_OF_RANGE；扫描另走 C-06/W-08 并绑定原码，不拿预检码代替。
- **P2｜T02 / C-01、D-01、D-02**：选兼容布局 (a)。持久路径相对 request.log_dir 固定为 channel-<轮次标识>/stdout.log、stderr.log，实时 drain 和最终补读同一路径；仓内该子目录只放日志，瞬态 spool 在仓外。T02 精确写集仍仅 worker.py、channel_adapter.py 和新接缝测试，tests/test_m10_preflight.py 保持只读。

drawing_hash: `e325587ffdaf230d1faea67658044bd95fcd7ff4bf7b911d32be4a609ebcb81d`

## 门禁与剩余风险

- 指定的 list 文本与 JSON 命令均尝试；本机 py 启动器均退出 112（未找到解释器）。使用现有 Python 3.12.9 和 PYTHONPATH=src 执行相同模块/参数，两项均退出 2：2 个 block、0 个 warning。正文解析块等于 JSON 镜像，工具与独立 SHA-256 复算哈希一致。
- **W-08 / E_WIRING_NEGATIVE_CODE_UNKNOWN**：现行图纸负例闭集不收 worker 实际抛出的 BLOCK_WORKER_DENYLIST。候选保留原码，没有换成预检码或外层 wake 码。注册前需单独授权解决负例闭集与真实 worker 拒绝码的接缝；本轮未改工具码表。
- **E_PLACEHOLDER_SHAPE**：仓内已有 rev1 占位引用旧哈希。占位由操作员按新哈希处理，未改动。未启动新评审，未注册、未 amend、未升版本。
- 新增行为用例是施工契约，尚未实现或运行；实施时需采离线红绿收据，并复量 supervisor_wake / supervisor_preview 硬顶。清单生产者与暂停恢复仍不在本图范围。

## 第四轮更正｜DRW-0054 rev1（未注册）

- **P1｜T02 / W-05**：runner 返回后、清理 spool 前，复用适配器既有 1 MiB（1,048,576 字节）上限，只从仓外本轮普通文件读取，最多读上限加 1 字节，不追读、不等写者。custom-cli 经 `ExecResult.output_bytes` 交原字节给 `read_channel_outputs`；真实评审入口不改。超限返回 `output_file_too_large`，拒绝而非截断，不回退 stdout，避免把残缺答案当成功；仍清理并保留日志。Codex 原终态、请求绑定和收据校验移到清理之前完成，继续交付已验证答案及收据哈希。
- **W-05 / T02-C-01**：答案只写 `{output_file}`，stdout 无答案，也没有 `lens-answer.json` 兜底；先断言适配器已删除 spool，再由真实 `review_channel.review_once` 返回原答案。另断言 1 MiB 可交付，多 1 字节即拒绝；原父路径反例及其拒绝码不变。
- **写集**：T02 仅增加 `tests/test_channel_adapter.py`（迁移原第 157、350 行旧路径断言，新增 C-08 跑该模块离线回归，不受 400 行约束）；`tests/test_m10_preflight.py` 与 `src/codist/review_channel.py` 只读。T01/T02 范围、八个原 case 名及原命令、两份 pin 和行数额度不变。
- **P3｜候选绑定更正**：评审基线 `9a775775b19fc011c02bd70d4a977eaed7fbd7d8efc7604ed2f4c5998c5fd3b4` 已只有 W-01 至 W-07；本轮新哈希同样只有七条边。不可枚举扫描仍由 T02/C-06 直接验证 `BLOCK_WORKER_DENYLIST`、路径和三条零计数，不恢复 W-08。上方 `e325587f…` 的旧记录及门禁结果仅属旧候选，不计入评审基线或本轮。

drawing_hash: `7c2e2a19bb23460f5fb523ae225da51c90502e43c6c84564069c0f776abb01bc`

- **本轮结构门**：指定的文本、JSON 两条命令均执行，`py` 启动器两次退出 112（找不到已登记的解释器）。用现有 Python 3.12.9（`PYTHONPATH=src`）原样复跑模块与参数，两项均退出 2：唯一阻塞是 `E_PLACEHOLDER_SHAPE`（占位仍钉评审基线哈希），0 warning。机器块与镜像逐字一致，工具与独立 SHA-256 复算一致。
- **剩余风险**：占位由操作员按新哈希重写后复跑结构门；本轮未改 `reviews/`、未注册、未 amend。W-05 与 C-08 是施工判据，尚未实现或运行，施工须提交离线红绿收据并复量既有行数硬顶。
