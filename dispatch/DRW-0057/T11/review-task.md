请独立复审 DRW-0057 rev7 / T11（AC-211 路线 B）。只读，不运行测试、不改文件。先读本目录 prompt.md、T10 investigation.md §二–四及 T09/T10 astra-r1.md；范围严格限合同八个代码/测试文件。逐条核 D-61…D-68，尤其快照取证→加锁后的输入与已验证账本头、授权时刻、裸追加来源、候选/当前正本、跨图同名任务与义务、旧两键事件解释与当前幂等分离。若 fail，每项写 P0/P1/P2、具体可复核反例和文件:行号；若无阻断，写 verdict: pass。不要把命令未运行写成已通过。

## 施工自证（供复审；不是验收回执）

- **D-61** `src/codist/waiver_receipt_model.py:17`、`src/codist/waiver_receipt_model.py:32`、`src/codist/waiver_receipt_model.py:126`：声明的相对路径与字节进入纯摘要；v2 收据记录任务门、setup/case 顺序、退出码、文件断言、原 finding、评审绑定及继任依据。收据 2、3、4 区分排序、越界读入、未执行及内容漂移。
- **D-62** `src/codist/evidence_waiver.py:158` 保留决定与八项硬清单；规格、比较、构建迁出，397→285（−112）。收据 1 将坏收据重新绑定到真实第二授权，锁定完整性命中而不是授权摘要先拒。
- **D-63** `src/codist/closure.py:1009`、`src/codist/closure.py:1068`、`src/codist/closure.py:1388`：固定字节再取证；锁外跑命令，锁内比已验证头、当前字节及此刻授权。幂等没有锁外成功分支；收据 3、5 分别打到 JSON 漂移/撤权和旧摘要冒充幂等。
- **D-64** `src/codist/drawing.py:312`、`src/codist/drawing.py:1147`、`src/codist/drawing.py:1196`：注册绑定实际候选文件，关图消费当前正本，明确核 PRD pin 与原 finding。收据 2、3 的反例经真实签发、注册和关图入口。
- **D-65** `src/codist/ledger_store.py:68`：一次性宿主见证绑定根目录、已验证前序头和输入，账本边界自行复核对象、授权及收据摘要；无 service 反向依赖。收据 1 的错封套发生在宿主签发正路径、真实追加入口之前。
- **D-66** `src/codist/closure_debt.py:243`、`src/codist/closure_debt.py:382`：债日和授权瞬间分离；销债不信凭证自述，事件只看到核验瞬间。收据 4 有到期瞬间、下午撤权、缺正本三条区分。
- **D-67** `src/codist/closure_model.py:919`、`src/codist/closure_model.py:923`：报告与当前决定同源；历史匹配单独标为 `legacy`。收据 5 用固定旧摘要证明两键不变、变更后重关以及随后幂等。
- **D-68** `tests/test_m10_waiver.py:327` 保留六个 PRD 方法并增加跨图继任及 case 顺序两个用例；见下列五组收据。

## 五组收据

1. **签发与完整性** — `tests/test_m10_waiver.py:480`、`tests/test_m10_waiver.py:1221`。将 `integrity_ok` 改为 false，以该坏摘要签第二授权，明确命中完整性硬检查。裸追加、空主体、错封套、加 `expires_at`、跑完后新增声明目录文件均拒，且拒绝前后账本字节一致；四个越权角色使拒绝审计 0→4，`evidence.waived` 仍为 0；通过宿主入口签发 0→1，不含到期字段。
2. **同一组门** — `tests/test_m10_waiver.py:691`。任务命令始终绿；在 JSON 切换 case 或第一条 setup 为红。两次命令执行位分别为 `[true,true,true,true]`、`[true,true,false,false]`；顺序文件只接受 z→a→case，重复执行也会失败。失败签发时豁免 0→0，恢复 0→1；探测未声明外部读取时，宿主收据明确标记隔离违规；case 再红和 PRD 正本丢失均被真实关图入口拒绝，关图 0→0。
3. **输入漂移** — `tests/test_m10_waiver.py:817`、`tests/test_m10_waiver.py:1088`。候选正本保留，单把测试断言换成 `pass`，命令仍退出 0，签发/注册命中旧收据摘要漂移，目标事件净增 0；恢复后注册正控通过。拿锁前撤权，关图 0→0（另有一条撤销）；另一夹具仅把门读取的 JSON 从 true 改 false，已收口情况下不得报幂等，关图 3→3，旧字节不变。未声明且与门无关的根 JSON 不影响同一授权的合法签发。
4. **继任、正本与时间** — `tests/test_m10_waiver.py:480`、`tests/test_m10_waiver.py:656`。A/T02 已受理而 B/T02 未受理、B/T02 已受理但缺 `expected` 各为 0→0；真实 B/T02 承接义务并受理后 0→1。2026-12-01（UTC+08:00）11:59 可用、12:00 起失效、13:00 撤销不回溯上午；再移除图纸正本，原 proof 无法销债。销债检查无业务追加，账本原字节不变。
5. **报告与历史** — `tests/test_m10_waiver.py:1088`。固定旧摘要 `a2b0b931706538e84834044fcef6b452780701bf7bb4703f7e55cfbca1aea7b7` 仅标旧口径，首个当前决定使关图事件 1→2；只改有效 R1 owner/due，明细和摘要变化，再次 2→3；同决定再提交 3→3。旧事件保留两键和原字节；verified 仍为 2，豁免单独列 1。

## 命令与证据

本机 `py` 启动器未登记解释器；`{python}` 实际统一使用已安装的 CPython 3.12.9，显式 `PYTHONPATH=src` 和 `-X utf8`。

- C-40 `{python} -m unittest tests.test_m10_waiver -v`：exit 0，8 项。
- C-41 `{python} -m unittest tests.test_m10_waiver.Waiver`：exit 0，8 项。
- C-42 `{python} -m unittest tests.test_event_payload_shapes tests.test_ledger_core_closure tests.test_arch_schema_versions tests.test_m10_debt tests.test_m10_repair tests.test_m10_rituals`：exit 0，79 项。
- `{python} -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list`：exit 0，pass。
- `{python} -X utf8 -m codist.arch check arch/ARCH-0001.md`：exit 0，只有 planned 已落盘、预算未校准警告。
- `{python} -X utf8 -m codist.arch headroom`：exit 0；前七行是源码，测试文件由任务合同另行测量。
- 补充收口时钟/幂等/回放/评审门/里程碑/自指回归：64 项通过；在独立副本跑完 `tests.test_t12fix_self_closure`，10 项通过。原工作区直跑该模块的一项整仓复制受既有临时目录 ACL 阻挡，在独立副本复验。

| 文件 | 实测 / 合同 | 合同余量 | ARCH 有效余量 |
|---|---:|---:|---:|
| `waiver_receipt_model.py` | 170 / 180 | 10 | 230（400 普通限额） |
| `evidence_waiver.py` | 285 / 327 | 42 | 115（400 普通限额） |
| `closure.py` | 1500 / 1554 | 54 | 0 |
| `drawing.py` | 1680 / 1710 | 30 | 0 |
| `ledger_store.py` | 415 / 415 | 0 | 130 |
| `closure_debt.py` | 430 / 430 | 0 | 0 |
| `closure_model.py` | 930 / 935 | 5 | 0 |
| `test_m10_waiver.py` | 1323 / 1323 | 0 | 不适用 |

未做：没有改真实账本、PRD、ARCH、图纸、`reviews/`、`docs/`、其它测试或既有事件口径；没有把 planned 改为 existing。复审入口以 `gpt-6.2-astra / high` 执行，进程连续网络重连，180 秒、60 秒和最终候选 60 秒均超时，外层均 exit 2、未产出 verdict。见 `astra-r1.attempt1.log:40` 与 `astra-final.attempt1.log:20`。独立复审未落盘前不写 `report.md`，也不标 `STATUS: ready`。
下一步：恢复独立评审通道后，用 `{python} -X utf8 scripts/review.py --prompt-file dispatch/DRW-0057/T11/review-task.md --out dispatch/DRW-0057/T11/astra-final.md --model gpt-6.2-astra --effort high` 复审最终候选。
