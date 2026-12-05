STATUS: blocked

步骤 1、2 已落地。文档评审 38 项通过，分层检查和空白检查通过，七文件预算达标。M6 和五组回归在合同环境中仍分别有 4 和 18 个失败结果，名单与施工前实跑一致。全绿门未满足，`astra-r44.md` 尚未运行，P0/P1/P2 无可报告计数。

## 阻塞与交接

- 66 项出现 3 个失败和 1 个错误。三个失败发生在发布或替换证据的路径。日志明确记录了 `os.link` 与 `os.replace` 的 `WinError 5`。另有 `ReviewInput.test_c4` 报 `arch ARCH-0001 rev70 没有注册记录`。ARCH 正文为 rev70，当前仓库 `arch/REGISTRY.json` 与 Git HEAD 的最高记录均为 rev69。 [施工前](../../../run/r44/08-baseline-m6.out) · [施工后](../../../run/r44/03-m6.out)
- 93 项出现 15 个失败和 3 个错误。以完整 `FAIL:`、`ERROR:` 行逐条比较，施工前后相同。日志包含同卷硬链接、目录链接及发布失败。 [施工前](../../../run/r44/09-baseline-regression.out) · [施工后](../../../run/r44/04-regressions.out)
- `propose(fix-only)`。请督导核对 rev70 注册产物是否已同步到此工作区，并按 R43 §0 在支持链接和原子替换的真实 shell 复跑 66 和 93 项。两组通过后按 §7 用下方提示词运行 Astra，清零 P0/P1 后再写 `report-r44.md`。 [自评审提示词](review-task-r44.md)

## 步骤 1 · 红绿矩阵

矩阵复制生产者实际生成的 baseline 图纸包。每次改动按生产摘要、长度与逻辑键重绑。签发次数、规范 `.raw` 读请求数、所有 `.raw` 读请求数、finding 路径、派发数和缺件状态均分别记录。下列所有拒绝对照最终均为零签发、零原文读、零派发，前驱也未误记为快照缺件。原样包与序列化报告对照均各签发、各读一次。独立入口没有派发，前驱正例确认了继承后一次派发。

| 副本的唯一矛盾 | 独立入口 finding | 前驱入口 finding |
|---|---|---|
| 省略或置坏宿主 SHA | `/input/doc_receipt/exec` | `/input/prior/trusted_host` |
| 换错宿主 SHA | `/input/doc_receipt/exec` | `/input/prior/exec` |
| 宿主实际作者与成功评审通道相同 | `/input/doc_receipt/independence` | 同左 |
| 地址改为相同字节的非规范键 | `/input/doc_receipt/snapshot` | `/input/prior/artifact` |
| 收据顶层 `type` 不符 | `/input/doc_receipt/artifact` | `/input/prior/artifact` |
| 报告、收据、exec 三方声明为空 | `/input/doc_receipt/exec/upstream_materials` | 同左 |
| 显式材料映射与会话证据冲突 | `/input/materials` | 前驱入口无此参数 |

另有“同作者并缺规范快照”的优先级对照。旧前驱签发一次、尝试读取一次、误判缺件并派发一次。新前驱直接报 `/input/doc_receipt/independence`，三个计数均为零。未改生产代码时的四个目标方法有 15 项子用例失败。 [先红](../../../run/r44/01-red.out) · [逐项实测](../../../run/r44/10-matrix-and-fixtures.out) · [测试](../../../tests/test_doc_review_run.py#L6376)

## 步骤 2 · 签发、读取与重放

```python
seal_prior_bytes(
    *, report, receipt: CheckedJSON, execution: CheckedJSON, host: HostBinding,
    materials: MaterialEvidence, expected_pins=None, expected_materials=None,
) -> SealedBytes | Rejected
```

- `CheckedJSON` 是按对象角色取得的实际字节和逻辑地址。`HostBinding` 来自宿主摘要、实际作者、独立候选身份和原文，或已指定的前驱版及历史模式。`MaterialEvidence` 来自候选机器块、同版归档／注册证据、里程碑确认事件及操作内的已验上游快照。任何显式预期与这些证据共同参与比对。 [签发器](../../../src/codist/doc_receipt_binding.py#L212) · [取证](../../../src/codist/review_checks.py#L1377)
- 签发器以不可变凭据固定规范原文键、摘要、长度、报告、收据、exec、pins、材料映射和逐片答卷元数据。缺宿主或材料依据、身份或摘要冲突、JSON 不可读都会给出具体 finding，执行重放对外状态是 `E_REVIEW_RECORD_STALE`。前驱只把签发后实际读到的 `FileNotFoundError` 或 `KeyError` 记为缺件，读权限故障或字节错误会阻断。 [读取](../../../src/codist/review_checks.py#L932) · [前驱](../../../src/codist/review_checks.py#L1584)
- 无上游 PRD 从解析成功的候选机器块确证空 pins。ARCH 必须有本版 PRD pin 与整件，因此缺 PRD pin 拒绝，合法 baseline ARCH 可用。纯摘录以 `require_execution=False` 重建覆盖，校验显式 pins 与材料，签发和原文读取均为零。 [独立入口](../../../src/codist/review_checks.py#L1446) · [摘录对照](../../../tests/test_doc_review_run.py#L6484)
- 历史前驱以指定版本的注册、归档或唯一确认事件取得所需 pins。读出原文后再核机器块、注册版本或里程碑确认投影。重放直接消费该次签发和读取的结果。正常多代继承、换证据包、历史 facts 缺失、归档冲突和错字节继续由既有用例覆盖。 [历史取证](../../../src/codist/review_checks.py#L1398) · [历史对照](../../../tests/test_doc_review_run.py#L3266)

### 同批退役

- `doc_snapshot.seal_prior_bytes`（旧 L42）与 `review_checks._prior_seal`（旧 L940）的裸三元组接口已经删除。生产和消费都用 `snapshot_key` 推导规范键。 [新命名函数](../../../src/codist/doc_receipt_binding.py#L32)
- 删除 `doc_delta.same_exec_artifact`（旧 L63）、`preflight_exec_materials`（旧 L78）、`review_checks._check_exec_binding`（旧 L1377）、`_check_exec_upstream_bytes`（旧 L1454）及两个入口旧签发分支。JSON 取数适配只返回原始值或拒因，纯签发器统一核算。 [公用接线](../../../src/codist/review_checks.py#L1335)
- 删除前驱旧 L1670 的字典 reader 回灌。前驱与独立消费共用读后半段，原始答卷、题面、引文、rubric 和 coverage 仍经过重放。兼容的 CRLF 分片范围算法迁入已有纯分片模块，生成侧只改共用命名。 [读后重放](../../../src/codist/review_checks.py#L1488) · [分片算法](../../../src/codist/doc_delta.py#L358)

### P1-1 与负例夹具

`test_nonindependent_reviewer_rejected` 的同作者反例与独立作者正例原先均只传 `author_channel`。现均另传从生成时保留的 exec 字节求得的 `trusted_exec_sha256`，拒绝／通过断言保持原义。矩阵覆盖同一真实包在省略、置坏、换错摘要时的零签发与零读。C01/C04 的正例同样传真实生产字节的宿主摘要。 [AC-235/c1](../../../tests/test_doc_review_run.py#L6834)

重绑的 C01、C04 夹具按对应对象角色保留可查路径，并绑定真实宿主摘要。焦点实跑中，材料错版仍精确命中 `upstream_materials`，空历史 facts 命中 `facts_file`，缺答卷 rubric 命中 `/rubric`，ARCH 补造行证据命中 `/coverage/lines`，答卷额外键与篡改题面命中 `answers/1`，非法覆盖形状命中 `/coverage/req_refs`。 [实际 finding 路径](../../../run/r44/10-matrix-and-fixtures.out)

### 结构断言四处原文对照

1. 扫描范围原文 `for module in ("doc_snapshot", "doc_materials", "review_checks", "doc_review")`。新版 `for path in sorted(_SRC_CODIST.rglob("*.py")):`。新模块和其余生产 Python 都在扫描内。
2. 计数原文 `self.assertEqual(construction_sites, ["doc_snapshot.seal_prior_bytes"], ...)`。新版仍用 `self.assertEqual(construction_sites, [("doc_receipt_binding.py", "seal_prior_bytes")], ...)` 的单元素列表精确匹配。模块级构造也进入计数。
3. 归属原文 `f"{module}.{func.name}"`，期望 `"doc_snapshot.seal_prior_bytes"`。新版逐 AST 节点寻找包围该调用的函数，记录 `(path.relative_to(_SRC_CODIST).as_posix(), getattr(owner, "name", None))`，期望 `("doc_receipt_binding.py", "seal_prior_bytes")`。
4. 旧版没有禁止旧工厂的结构断言。新版在 `doc_snapshot` AST 上检查名字、属性、别名及函数／类声明，要求 `{"SealedBytes", "seal_prior_bytes", "_prior_seal"}` 对应的引用或声明列表为 `[]`。构造、旧工厂和经显式转发的引用都纳入检查。 [断言原文](../../../tests/test_doc_review_run.py#L6225)

## 门禁与预算

所有 Python 命令均使用合同环境的 `E:\python\python.exe -X utf8`，配置 `PYTHONPATH=src`、`TEMP=TMP=F:\codist\.tmp`。

| 命令 | 退出码与末行 | 原始输出 |
|---|---|---|
| `-m unittest tests.test_doc_review_run` | 0，`Ran 38 tests in 13.441s` / `OK` | [02](../../../run/r44/02-doc.out) |
| `-m unittest tests.test_m6_review` | 1，`Ran 66 tests` / `FAILED (failures=3, errors=1)` | [03](../../../run/r44/03-m6.out) |
| `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 1，`Ran 93 tests` / `FAILED (failures=15, errors=3)` | [04](../../../run/r44/04-regressions.out) |
| `-m codist.arch check arch/ARCH-0001.md --root .` | 0，`W_ARCH_PLANNED_MATERIALIZED`、`W_ARCH_BUDGET_UNCALIBRATED` | [05](../../../run/r44/05-arch.out) |
| `git diff --check -- src/codist tests` | 0，空输出 | [06](../../../run/r44/06-diff-check.out) |

Python `splitlines()` 与 PowerShell `Get-Content` 复量一致。依合同顺序为 292、1803（净减 5）、369、370、399、391、400 行。 [复量](../../../run/r44/07-budgets.out)

```text
01-red.out                 9c8fc1a91e78bc3c43b36912d06dd4c7dff7d29bf210f49417eb11fdae55a9ff
02-doc.out                 f53844f47cb3bee0fdde1eec98c789e7bcf65d6b4df944991526451db0d80814
03-m6.out                  5992fc364cf685162677873c94afc3f7b427b31b4476a4f7c2efc7919ceeaf95
04-regressions.out         402ddfb0c71f4be1e7ddcc3c626ef4dbbf48f7eff3c7756412e63d67d025f4d3
05-arch.out                9f574ab3194329f7ff50f24dd45fb9f420c0aa9498899c9fdc9aaf564c9e12b4
06-diff-check.out          e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855
07-budgets.out             8697c9e389c41383ee13e9090dc4ac22665b5bed22c89adb200b2dfe6add0eaf
08-baseline-m6.out         aa019085357dc0b4efa3a6b7f87fa52d722dc69835cabad07e0d26017ad43ea2
09-baseline-regression.out addda4175ef2ba7a3d91c2d86180d8c2c9248aab02073fb4633032cc34a1fc54
10-matrix-and-fixtures.out a03149d1a65221af419de6d5fdf4b5a325559b8a70d6d2e2fd9dc28550e31e90
```

第 3 步未执行。未改账本、图纸、ARCH、`reviews/`、`src/codist/dispatch.py`、`src/codist/submit.py` 或 `tests/test_m10_cross_dispatch.py`，未暂存或提交。
