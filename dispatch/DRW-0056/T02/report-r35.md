# DRW-0056/T02 R35 回归复原报告

**结论**　合同指定的 10 项全部通过。整套 M6 仍有 3 个改动前已复现的发布权限失败，0 错误。文档冻结点仍为 12 个失败、0 错误，名称及顺序逐行相同。

图纸为 DRW-0056 rev4，登记哈希前缀为 309720e6。

## 逐项修复

| 测试 | 根因 | 改法（文件与行号） | 证据 |
| --- | --- | --- | --- |
| ArchReview.test_c3、test_c5 | 公开入口在拆分后消失。恢复入口后，候选集夹具的实际快照与注册绑定不符 | 在 [review_checks.py:780](../../../src/codist/review_checks.py#L780) 恢复同签名委托。以候选用例本身的 PRD、ARCH 和图纸内容铺设注册事实，见 [test_m6_review.py:1907](../../../tests/test_m6_review.py#L1907) | 10 项定向命令通过 |
| PrdBaseline.test_c3 | PRD 封套覆盖了快照，登记仍指向另一份机器块 | 用同一个 PRD 内容哈希铺设封套、登记、计划 pin 与临时账本，见 [test_m6_review.py:1922](../../../tests/test_m6_review.py#L1922) | 10 项定向命令通过 |
| PrdDelta.test_c1、test_c2、test_c4、test_c5 | 计划 pin 与登记不符，图纸快照与临时账本哈希也不一致 | 复用 PRD 与 ARCH 内容哈希，统一图纸快照、注册表、事件上的内容哈希，并从快照实算事件 json_hash，见 [test_m6_review.py:727](../../../tests/test_m6_review.py#L727)、[test_m6_review.py:1824](../../../tests/test_m6_review.py#L1824)、[test_m6_review.py:1837](../../../tests/test_m6_review.py#L1837) | 10 项定向命令通过，test_c5 原有图纸影响面断言通过 |
| PrdDelta.test_c3 | 夹具修正后，坏注册表与缺 ARCH pin 两条已有断言暴露出诊断退化 | 在存储边界将图纸注册表读取错误转换为 StoreError，在独立 PRD delta 入口恢复缺 ARCH pin 的阻断，见 [review_store.py:370](../../../src/codist/review_store.py#L370)、[review_checks.py:737](../../../src/codist/review_checks.py#L737) | 定向复跑 Ran 1 test in 0.148s → OK，10 项定向命令通过 |
| MilestoneReview.test_c1 | 源码断言还指向委托层。坏 JSON 能读取字节，但解析失败被误报成缺字段 | 让断言定位到闭包调用。里程碑只读入口按解析结果还原「计划读不了」诊断，见 [test_m6_review.py:2736](../../../tests/test_m6_review.py#L2736)、[review_checks.py:805](../../../src/codist/review_checks.py#L805) | 定向复跑 Ran 1 test in 0.039s → OK，10 项定向命令通过 |
| ReviewAxes.test_c1 | ARCH 注册表路径为目录时，打开目录的系统异常掩盖了文件类型诊断 | 先 stat，再用 S_ISREG 检查。对目录或特殊文件抛出带「不是普通文件」的 StoreError，见 [review_store.py:385](../../../src/codist/review_store.py#L385) | 定向复跑 Ran 1 test in 0.105s → OK，10 项定向命令通过 |

## 收口证据

所有命令都在 F:\codist 执行，TEMP 与 TMP 均为 F:\codist\.tmp，PYTHONPATH 为 src。

~~~powershell
E:\python\python.exe -X utf8 -m unittest tests.test_m6_review.ArchReview.test_c3 tests.test_m6_review.ArchReview.test_c5 tests.test_m6_review.MilestoneReview.test_c1 tests.test_m6_review.PrdBaseline.test_c3 tests.test_m6_review.PrdDelta.test_c1 tests.test_m6_review.PrdDelta.test_c2 tests.test_m6_review.PrdDelta.test_c3 tests.test_m6_review.PrdDelta.test_c4 tests.test_m6_review.PrdDelta.test_c5 tests.test_m6_review.ReviewAxes.test_c1
~~~

~~~text
Ran 10 tests in 0.962s

OK
~~~

~~~powershell
E:\python\python.exe -X utf8 -m unittest tests.test_m6_review
~~~

~~~text
Ran 66 tests in 2.934s

FAILED (failures=3)
~~~

退出码 1。对比两次失败清单，改动前共 13 项，合同列出的 10 项全部移除，剩余 3 项名称与改动前超出基线的 3 项相同。失败链与复验步骤见 [blocked-r35.md](blocked-r35.md)。

~~~powershell
E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run
git diff --no-index --exit-code -- dispatch/DRW-0056/T02/baseline-r35-doc.txt .tmp/r35-doc-after-failures.txt
~~~

~~~text
Ran 38 tests in 5.006s

FAILED (failures=12)
test_exit=1 diff_exit=0 baseline=12 observed=12 errors=0
~~~

diff 无差异。另逐行比对完整 FAIL/ERROR 文本，12 行及顺序完全一致。

~~~powershell
E:\python\python.exe -X utf8 -m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm
~~~

~~~text
Ran 93 tests in 2.037s

FAILED (failures=15, errors=3)
~~~

退出码 1。失败及错误均出现在 review_channel 和 review_run_path。单独执行其余三个套件的结果如下。

~~~powershell
E:\python\python.exe -X utf8 -m unittest tests.test_milestones tests.test_review_model tests.test_milestones_confirm
~~~

~~~text
Ran 45 tests in 0.600s

OK
~~~

~~~powershell
git diff --check
~~~

~~~text
warning: in the working copy of 'src/codist/review_store.py', CRLF will be replaced by LF the next time Git touches it
warning: in the working copy of 'tests/test_doc_review_run.py', CRLF will be replaced by LF the next time Git touches it
~~~

首次全仓检查退出 0。两条 CRLF warning 在改动前已存在。写完报告后全仓复查退出 2，期间出现 AGENTS.md 的并行改动，实际输出为以下五处行尾空白。

~~~text
AGENTS.md:41: trailing whitespace.
AGENTS.md:42: trailing whitespace.
AGENTS.md:102: trailing whitespace.
AGENTS.md:108: trailing whitespace.
AGENTS.md:109: trailing whitespace.
~~~

~~~powershell
git diff --check -- src/codist/review_checks.py src/codist/review_store.py tests/test_m6_review.py
~~~

本轮代码和测试的路径检查退出 0。AGENTS.md 的并行改动保留。

## 测试变更与边界

- [test_m6_review.py:35](../../../tests/test_m6_review.py#L35) 导入 doc_facts，供源码断言定位。
- [test_m6_review.py:727](../../../tests/test_m6_review.py#L727) 让阶段夹具可从绑定生成临时事件。原有只测阶段折叠的调用继续使用默认数据。
- [test_m6_review.py:1824](../../../tests/test_m6_review.py#L1824) 新增本组用例的图纸铺设函数，让同一内容哈希写入快照和注册表，让事件 json_hash 对应实际字节。
- [test_m6_review.py:1848](../../../tests/test_m6_review.py#L1848) 让 delta 夹具使用实际注册哈希生成计划 pin，保留原有影响面输入及对结果的精确断言。
- [test_m6_review.py:1922](../../../tests/test_m6_review.py#L1922) 让 ARCH 和 PRD 候选夹具的快照、注册表、计划和临时账本绑定同一份机器事实，保留原有候选数据及逐条判级断言。
- [test_m6_review.py:2736](../../../tests/test_m6_review.py#L2736) 将 l0_closure 源码断言从 review_checks 改为 doc_facts。可证放行、不可证拒绝及结构化缺口断言照常执行。AST 对比前后各 727 个断言，仅这一处变更。

本轮未改仓库账本、图纸、ARCH 或 reviews，未 commit，未触及 0058/0059 文件。临时仓库中的夹具文件由测试生成。
