STATUS: done

## 结论

五条 P1 均有离线证据：已派运行不再依赖清单或普通路由收口；探针前复核 pin、任务与 guidance；显式匹配行从纯选择器原样传到包装器、真实 worker 与 judge；三类拒绝各走原分流；逆序与重复清单均被拒绝，且只检查当轮新增的结构化原码和路径。C-01–C-12 与四组指定套件均退出 0；九个定点内存变异均打红对应断言。

## P1 逐条处置

| P1 | 改了什么（文件:行） | 证明它的用例 | 删掉哪一行会让它变红 |
|---|---|---|---|
| P1-1 | `src/codist/supervisor_wake.py:128` 在清单查找前轮询、收口；`src/codist/supervisor_wake.py:276` 用派工时的注册 pin 取任务；`src/codist/supervisor_judge.py:308` 从账本定位未受理的派工 | `tests/test_m10_dispatch_wiring.py:168`：stage 为 done；派出后删清单，完成后分别置空或删除，仍按顺序完成、请求评审、受理。仅一次启动和 requested；不新增激活或授权，受理后 tick 返回 None | 短路 `src/codist/supervisor_wake.py:132` 的在飞轮询，或删除 `src/codist/supervisor_wake.py:146` 的已派收口分支；各 2 个断言失败 |
| P1-2 | `src/codist/supervisor_preview.py:389` 提供前置复核；`src/codist/worker.py:301` 在选组探针前调用。CLI 不传回调，探针顺序不变 | `tests/test_m10_dispatch_wiring.py:197`：在首次校验之后、选组之前改 guidance；复核拒绝、零探针、零启动、零派工事件 | 删除 `src/codist/worker.py:301` 的回调，后置校验仍拒绝，但探针计数变为 1 |
| P1-3 | `tests/test_m10_dispatch_wiring.py:62` 记录选择器原对象，断言普通路由不会在进入包装器之前取目标；保留 worker、judge 和收敛守卫原断言 | `test_resident_redispatch_forwards_target`：done / 后继图两种场景，逐段核对匹配行的对象身份，重复 tick 仅启动一次 | 在 `src/codist/supervisor_wake.py:153` 强制取普通目标，或在 `src/codist/supervisor_wake.py:170` 复制匹配行再转发；各 2 个断言失败 |
| P1-4 | `tests/test_m10_dispatch_wiring.py:106` 断言缺行仍静默、错行仍路线不一致唤醒、匹配但版漂移仍记录 E_FIELD_OUT_OF_RANGE；每种重复 tick 并核对启动、探针及派工增量 | `test_resident_redispatch_denial_does_not_launch` | 将 `src/codist/supervisor_wake.py:155` 的路线不一致唤醒换成 None；错行场景断言失败 |
| P1-5 | `src/codist/supervisor_wake.py:122` 记录结构化 path；`tests/test_m10_dispatch_wiring.py:46` 从本 tick 的偏移量解析 JSONL。以精确字段断言替代整文件子串断言，不削弱拒绝理由与零副作用检查 | `tests/test_m10_dispatch_wiring.py:139` 新增不同键逆序；所有坏输入均断言 data.code、data.path、零探针/启动/派工 | 将 `src/codist/supervisor_judge.py:287` 的 <= 改为 ==，逆序用例失败；在 `src/codist/supervisor_wake.py:122` 分别篡改 code 或 path、保留 reason，各 7 个断言失败 |

## 交付与行数

| 文件 | 实测/硬顶 |
|---|---:|
| `src/codist/supervisor_wake.py` | 400 / 400（净增 0） |
| `src/codist/supervisor_preview.py` | 400 / 400（净增 0） |
| `src/codist/worker.py` | 458 / 477 |
| `src/codist/supervisor_judge.py` | 581 / 706 |
| `tests/test_m10_dispatch_wiring.py` | 216 / r2 未列硬顶 |

## 证据退出码

`py -0p` 输出 `No installed Pythons found!`。实际使用 `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`（Python 3.12.9），加 `-X utf8`，逐条用该解释器替换 `{python}`。

```text
C-01 => 0
C-02 => 0
C-03 => 0
C-04 => 0
C-05 => 0
C-06 => 0
C-07 => 0
C-08 => 0
C-09 => 0
C-10 => 0
C-11 => 0
C-12 => 0
```

```text
Ran 5 tests
OK
tests.test_m10_dispatch_wiring => 0
Ran 13 tests
OK
tests.test_m10_redispatch => 0
Ran 28 tests
OK
tests.test_m10_preflight => 0
Ran 19 tests
OK
tests.test_supervisor_converge tests.test_supervisor_judge => 0
```

## 剩余风险

验证范围是离线接缝；未启动真实通道或常驻督导。测试中的生命周期事件仅写入临时夹具；未写项目账本、图纸、评审或 Git，也未补 T02 测试。
