verdict: fail  
P0=0 P1=12 P2=4 P3=0

## P0（0）

## P1（12）

1. **F01｜P1｜C-12：缺失账本仍可判为 `MANAGED`，链尾不一致也可能触发回退。** `current.jsonl` 缺失时，只要宿主标记匹配，分类器就返回 `MANAGED`。读取到账本时，`verified_events()` 校验事件链，但不比对 `HEAD` 与实际链尾。若账本只剩合法前缀且宿主标记也缺失，分类器可返回 `UNMANAGED`，冷桥随即调用 `orig_run`。C-12 的缺账本用例使用全新目录，未覆盖已有宿主标记的情况。修法是从同一份已核对链尾的账本快照分类，缺失或不一致统一返回 `CONFLICT`，并分别断言这两条路径的 runner 调用数为零。[supervisor_bundle_state.py:277](F:/codist/src/codist/supervisor_bundle_state.py:277) · [supervisor_bundle.py:347](F:/codist/src/codist/supervisor_bundle.py:347) · [ledger_store.py:129](F:/codist/src/codist/ledger_store.py:129) · [test_supervisor_bundle_state.py:181](F:/codist/tests/test_supervisor_bundle_state.py:181)

2. **F02｜P1｜C-16：独立入口能为未启动派工发起评审。** `handle_request` 从请求文件校验直接进入生产、claim 和回调，完全跳过活动派工校验。C-16 崩溃夹具只追加 `dispatch.requested`，随后明确断言回调发生一次。生产桥的校验也允许账本中完全没有该派工，且未核对当前 attempt 和派工时的图纸 pin。修法是两个入口在首次调用前共用同一授权判据，要求匹配的 requested、started、当前 attempt 和 pin，并排除已结束或已收回的派工。崩溃正例须先真实启动，未启动和已结束另测零调用。[supervisor_bundle.py:308](F:/codist/src/codist/supervisor_bundle.py:308) · [supervisor_bundle_state.py:328](F:/codist/src/codist/supervisor_bundle_state.py:328) · [test_supervisor_bundle_state.py:573](F:/codist/tests/test_supervisor_bundle_state.py:573)

3. **F03｜P1｜C-14：签名权限没有隔离到宿主。** POSIX 分支只设置属主权限，运行子进程时不切换身份，`lock_key_for_child` 在该平台也没有文件保护句柄。同一 UID 的子进程仍有属主权限。Windows 固定记录句柄失败或超过上限时会静默继续。环境清洗只接到了门禁，实际 worker 环境仍从 `os.environ` 复制。C-14 的权限探针把全部文件操作放在 `os.name == 'nt'` 分支里，POSIX 直接输出 `ISOLATED_OK`。修法是让宿主凭证由子进程无权访问的 OS 身份或宿主服务持有，必需保护建立失败即拒绝启动，并在真实 worker 和门禁启动路径验证权限与环境。[supervisor_bundle_state.py:157](F:/codist/src/codist/supervisor_bundle_state.py:157) · [supervisor_bundle_state.py:229](F:/codist/src/codist/supervisor_bundle_state.py:229) · [worker.py:388](F:/codist/src/codist/worker.py:388) · [channel_adapter.py:49](F:/codist/src/codist/channel_adapter.py:49) · [test_supervisor_bundle_state.py:289](F:/codist/tests/test_supervisor_bundle_state.py:289)

4. **F04｜P1｜C-14/C-16：冷启动没有独立的防回滚依据。** 已知密钥指纹和已首绑请求只保存在进程字典中。首绑后、清单发布前若中断，再将状态恢复到首绑前，新进程找不到清单、回执或 claim 来辨认旧请求。还有一个直接影响调用次数的分支：若 `rd-*` 丢失但 `rdc-*` 仍在，`claim_round_invocation` 会先新建 `rd-*` 并返回领取成功，根本不读已有完成记录。现有整目录删除测试保留了旧清单。修法是持久固定密钥身份和单调进度，启动时核对首绑、调用和完成记录的一致性；任何倒退或孤立完成记录均返回 `E_REVIEW_RECORD_STALE`。[supervisor_bundle_state.py:212](F:/codist/src/codist/supervisor_bundle_state.py:212) · [supervisor_bundle_state.py:308](F:/codist/src/codist/supervisor_bundle_state.py:308) · [supervisor_bundle_state.py:356](F:/codist/src/codist/supervisor_bundle_state.py:356) · [test_supervisor_bundle_state.py:314](F:/codist/tests/test_supervisor_bundle_state.py:314)

5. **F05｜P1｜C-14/C-15：`AdmittedRequest` 的类型不能证明已经准入。** 它是公开可构造的 `NamedTuple`。`produce` 只检查若干字段和摘要格式，不验证对象由宿主签发，也不验证 `path`、所属仓库或轮次上限。测试直接构造该对象；公开构造器接受的 `facts_provider` 也能把调用方常量写成宿主事实。另有 `_make_state` 可接受属于另一仓库的显式 `state`，未核对 `state.root`。修法是让生产入口只消费宿主从已验证原始字节签发的凭证，绑定仓库、请求身份和轮次，校验状态所属仓库，并将测试用事实提供者移出生产调用接口。[supervisor_bundle.py:24](F:/codist/src/codist/supervisor_bundle.py:24) · [supervisor_bundle.py:29](F:/codist/src/codist/supervisor_bundle.py:29) · [supervisor_bundle.py:284](F:/codist/src/codist/supervisor_bundle.py:284) · [test_supervisor_bundle.py:618](F:/codist/tests/test_supervisor_bundle.py:618)

6. **F06｜P1｜C-17：门禁仍能改变其输入副本。** POSIX 的 `chmod` 保留了同一属主恢复写权限的能力；Windows 设置了目录拒绝项，但没有把更改 ACL 的权限与门禁身份隔离。当前测试只尝试直接写、建文件和删除，未验证门禁无法改变保护本身。这样得到的门禁事实可能属于执行期间的另一版内容。修法是用门禁身份无法解除的只读视图运行子进程，只向独立输出目录授予写权，并以实际子进程身份验证保护不可修改。[supervisor_bundle_state.py:99](F:/codist/src/codist/supervisor_bundle_state.py:99) · [supervisor_bundle.py:236](F:/codist/src/codist/supervisor_bundle.py:236) · [test_supervisor_bundle_state.py:626](F:/codist/tests/test_supervisor_bundle_state.py:626)

7. **F07｜P1｜C-15/C-17：材料键摘要与门禁实际读到的配置可能不同。** `_material_key` 从 live root 读取图纸 pin、配置和账本。随后 `_materialize_snapshot` 再读一遍 `.codist/agents.json` 和账本交给门禁，门禁结束后又从 live root 复算。配置在复制期间改变、之后恢复时，两次材料键可以相同，门禁却读取了不同字节。修法是从门禁和 `build_bundle` 共用的冻结副本生成材料键，在该副本上验证账本并提取相关事件；单独比较 live root 只用于判断发布是否仍然有效。[supervisor_bundle.py:204](F:/codist/src/codist/supervisor_bundle.py:204) · [supervisor_bundle.py:282](F:/codist/src/codist/supervisor_bundle.py:282) · [supervisor_bundle.py:294](F:/codist/src/codist/supervisor_bundle.py:294)

8. **F08｜P1｜C-17：最后一次全树扫描与清单提交之间仍可出现新路径。** 第 262 行扫描结束后，第 263 行才替换清单。此间出现的未声明文件最早由第 266 行发现，此时新清单已对外可见，异常路径也不恢复旧清单。更早的失败还可能留下新 `task.diff` 配旧清单。C-17 在写完 diff 后、最后扫描前注入变化，恰好避开了提交窗口。修法是先暂存完整的 diff/清单对，在排除工作区写入或能原子校验版本的提交边界内切换可见版本；补测最后扫描之后发生变化时，原有两份文件均逐字节不变。[supervisor_bundle.py:260](F:/codist/src/codist/supervisor_bundle.py:260) · [supervisor_bundle.py:266](F:/codist/src/codist/supervisor_bundle.py:266) · [test_supervisor_bundle_state.py:650](F:/codist/tests/test_supervisor_bundle_state.py:650)

9. **F09｜P1｜C-17：预期清单摘要没有传到实际消费者。** 桥先校验清单，再写持久 claim，最后用原有参数调用 `orig_run`。实际 `review.run` 按路径重新打开清单，没有收到宿主校验过的摘要。此间若发生替换，一份内部自洽的新清单可以到达通道；报告回读只能在调用后发现不一致。修法是将宿主绑定的路径、摘要和长度交给实际首次读取材料的消费者核对，或交付不可替换的只读版本。将替换注入点移到 claim 成功后，断言通道调用数为零。[supervisor_bundle.py:367](F:/codist/src/codist/supervisor_bundle.py:367) · [supervisor_bundle.py:372](F:/codist/src/codist/supervisor_bundle.py:372) · [review.py:810](F:/codist/src/codist/review.py:810) · [test_supervisor_bundle_state.py:691](F:/codist/tests/test_supervisor_bundle_state.py:691)

10. **F10｜P1｜C-16：竞争失败的请求可以先覆盖胜者清单。** 两个入口都先检查 `rd-*` 是否存在，再生产并发布，最后才排他领取调用权。同轮两个不同请求并发时，两者均可能通过首次检查；后领取者虽被拒绝，却可能已用自己的清单覆盖胜者版本。修法是先排他绑定轮次与原始请求摘要，再允许胜者发布和领取调用权，分别记录“已绑定”和“已发起调用”。并发反例须同时核对一次调用及胜者清单字节。[supervisor_bundle.py:303](F:/codist/src/codist/supervisor_bundle.py:303) · [supervisor_bundle.py:309](F:/codist/src/codist/supervisor_bundle.py:309) · [supervisor_bundle.py:357](F:/codist/src/codist/supervisor_bundle.py:357) · [supervisor_bundle.py:368](F:/codist/src/codist/supervisor_bundle.py:368)

11. **F11｜P1｜C-15/C-16：保留正常回执的冷重启进不到恢复分支。** C-16 确实启动了新 Python 进程，但先删除了 `review-result-1.json` 和 `.bridge-state.json`。正常重启保留回执时，`HostReview` 会提前标记已处理，轮询跳过或显式投递按重复拒绝，都早于新增的 `_wrapped_run`。独立入口也在看到完成记录后直接报重复，不能区分同材料重放与材料已还原的旧请求。修法是让受管请求在工作区回执短路之前查询宿主记录；新进程测试保留回执，移除待重建的 diff/清单，再核对两份文件的原始字节、报告绑定和零新增调用。[supervisor_bundle.py:303](F:/codist/src/codist/supervisor_bundle.py:303) · [supervisor_bundle.py:333](F:/codist/src/codist/supervisor_bundle.py:333) · [review_channel.py:1093](F:/codist/src/codist/review_channel.py:1093) · [review_channel.py:1326](F:/codist/src/codist/review_channel.py:1326) · [test_supervisor_bundle_state.py:507](F:/codist/tests/test_supervisor_bundle_state.py:507)

12. **F12｜P1｜C-16：独立入口能在零次评审后持久标记 `completed`。** `invoke_review=None` 时不调用消费者，随后仍无条件写 `rdc-*`。回调正常返回失败值也走同一分支，完成记录的报告路径和摘要均为空，而生产桥复用结果时要求匹配报告路径。修法是让纯建包走 `produce`，有评审的入口必须取得并验证实际报告绑定才写完成记录；结果未知时只保留调用 claim。补一条由独立入口完成、再由冷生产桥复用的跨入口正例。[supervisor_bundle.py:311](F:/codist/src/codist/supervisor_bundle.py:311) · [supervisor_bundle.py:364](F:/codist/src/codist/supervisor_bundle.py:364) · [supervisor_bundle_state.py:363](F:/codist/src/codist/supervisor_bundle_state.py:363)

## P2（4）

1. **F13｜P2｜受管注册可留下不可重试的半成品。** `md`、`mr`、`m`、`bl` 分别排他写入，中途冲突或中断会留下前面的记录；基线写入返回 `False` 也会报告注册成功。修法是增加完整注册的提交点，对同一身份的重试核对并补全一致记录，对冲突内容拒绝启动。[supervisor_bundle_state.py:294](F:/codist/src/codist/supervisor_bundle_state.py:294) · [supervisor_bundle.py:386](F:/codist/src/codist/supervisor_bundle.py:386)

2. **F14｜P2｜门禁输出截断发生在整文件读入之后。** `pout.read_bytes()[:4096]` 和 `perr.read_bytes()[:2048]` 会先将完整输出载入宿主内存。修法是按上限读取文件，并给门禁输出目录设置运行期间的字节预算，超限时终止门禁并记录失败。[supervisor_bundle.py:235](F:/codist/src/codist/supervisor_bundle.py:235)

3. **F15｜P2｜物化副本丢失 POSIX 可执行位。** `_put` 用 `write_bytes` 新建文件，没有应用 `FileEntry.fs_mode`，之后只移除写位。工作区原本可执行的脚本在门禁副本中会失去执行权限，材料键却仍记录原模式。修法是在冻结前恢复捕获的执行位，增加门禁实际调用仓库可执行文件的断言。[supervisor_bundle.py:197](F:/codist/src/codist/supervisor_bundle.py:197) · [supervisor_bundle_state.py:103](F:/codist/src/codist/supervisor_bundle_state.py:103)

4. **F16｜P2｜本轮第五个文件未进入注册写集。** 派工说明允许适配 `tests/test_supervisor_bundle.py`，工作树也确有修改，但 rev2 T04 的 `declarations.writes` 只有四个文件。生产者按注册声明计算 `declared`，会把这份测试列入 `undeclared`。修法是由有权角色补登记该测试文件，或把兼容处理收回现有注册写集。[DRW-0059.md:856](F:/codist/drawings/DRW-0059.md:856) · [prompt-repair.md:37](F:/codist/dispatch/DRW-0059/T04/prompt-repair.md:37) · [supervisor_bundle.py:152](F:/codist/src/codist/supervisor_bundle.py:152)

## P3（0）

静态核对确认三个生产文件分别为 **364、396、400 行**，`supervisor_wake.py` 相对基线净增 **0**。相对本轮起点，生产与测试源码的工作树差异限于所列五个文件，未发现新增账本事件类型或队列 schema 变更。旧 `review_checks.py` WIP 和 `DirectDispatch` 夹具未计入 findings。按要求未运行测试、未写盘。