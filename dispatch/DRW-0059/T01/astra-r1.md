verdict: fail  
P0=0 P1=8 P2=6 P3=0

**P0：0**

**P1：8**
- **F01｜P1｜`src/codist/supervisor_bundle.py:198`**：删除只进入 `deleted`，不进入 `changed`；而 `src/codist/code_bundle.py:110` 只用 `changed - declared` 生成 `undeclared`。因此未声明删除不会触发逐路径评审，纯删除甚至能产出 `changed=[]` 的清单。**修法：**在现有清单契约不能绑定已删除文件时，先拒绝含删除的变更；补纯删除、修改夹带未声明删除两例，不要用 `code_facts.deleted` 替代覆盖。
- **F02｜P1｜`src/codist/supervisor_bundle.py:59`**：整个 `dispatch/<task>/` 被排除，不只是请求、回执、清单和 diff。该目录内的普通源码或脚本发生变化时，只要别处也有改动，宿主就能发布一份表面有效但漏项的清单。**修法：**按宿主协议精确排除产物，其余普通文件参与比对；补任务目录内未声明源码的用例。
- **F03｜P1｜`src/codist/supervisor_bundle.py:304`**：提取 diff 后，`build_bundle` 又从活目录读取 diff 和源码；回读仅比较清单自身的哈希、长度，没有比较 `verified.diff_hash` 与本次生成的 `diff_bytes`，也没有核对源码是否仍是提取时的字节。中途材料变化后，旧 diff 与新源码可以一起通过校验。**修法：**保留本次提取的材料绑定，逐项与回读结果比较；任一漂移即报 `E_REVIEW_RECORD_STALE`，不启动评审。
- **F04｜P1｜`src/codist/supervisor_bundle.py:371`**：生产钩子丢弃 `produce()` 返回的宿主绑定，随后直接调用原评审。`src/codist/review.py:810` 按路径重新验证清单，未要求它等于宿主刚发布的那一份。因此生产者和消费者可以分别验证成功，却验证了不同清单。**修法：**让评审消费宿主固定的只读快照，或传递预期绑定，并在确认报告前核对 `report.input.artifact` 与该绑定完全相同。
- **F05｜P1｜`src/codist/supervisor_bundle.py:218`**：临时文件确实经过 `fsync` 和 `os.replace`，但操作按路径完成；替换前仅复查末级目录及目标是否为链接，没有固定祖先目录身份。先前的 `lstat` 不能保证写入时仍在同一非链接目录。**修法：**对整个发布过程持有目录句柄或租约，使用相对句柄创建、替换并回读；可参照 `src/codist/review_channel.py:1149`。
- **F06｜P1｜`src/codist/supervisor_bundle.py:371`**：生产路径把本次处理的 `started` 写入清单，而 `src/codist/review_channel.py:1305` 每次处理都重新调用 `self._now()`。此外，即使固定 `at`，默认架构检查仍会在 `src/codist/arch_register.py:217` 读取本地当天日期。相同请求和材料不能保证跨时重建字节一致。**修法：**首次准入时按请求摘要固定时间和事实输入；重建复用该绑定，重复投递仍拒绝再次调评审。
- **F07｜P1｜`src/codist/supervisor_bundle.py:285`**：宿主把 worker 自填的 `gate-results.json` 转成 `code_facts.tests.exit`。`src/codist/worker_prompt.py:391` 明确要求 worker 写此文件；`src/codist/worker_receipt.py:66` 校验命令、退出码类型和输出文件，但不证明该退出码由宿主执行得到。这让 worker 自报结果成为评审硬门禁的通过依据。**修法：**只消费绑定本轮和材料的宿主执行收据；缺收据时在受控执行器中验证或拒绝，不把 worker 自报转换成宿主事实。
- **F08｜P1｜`src/codist/supervisor_bundle.py:150`**：注册图纸验真失败后异常被吞掉，下一行改读未经注册校验的当前 Markdown。`changed` 虽未直接取自声明，但未认证声明可扩大 `declared`，令真实越界改动从 `undeclared` 消失。**修法：**生产派工必须使用已验证的活动图纸 pin；缺 pin、哈希不符或任务不存在均拒绝。离线夹具应显式注入声明，不走生产回退。

**P2：6**
- **F09｜P2｜`src/codist/supervisor_bundle.py:350`**：旧夹具分支仅比较 `changed` 路径集合，就可采用已有清单的 diff、声明和门禁事实。它需要 `fake` 通道及宿主注入 runner，**未发现普通真实 worker 仅靠请求字段即可开启它**；但它仍可造成假绿。另在 `src/codist/supervisor_bundle.py:391`，同键实例会覆盖注册项，移除后钩子缺项又直接进入原评审。**修法：**移除生产模块中的夹具豁免；按派工实例绑定生产者，重复注册或受管派工缺绑定时拒绝。
- **F10｜P2｜`src/codist/supervisor_wake.py:393`**：基线捕获在 `dispatch.started` 已落账后、`pool.submit` 实际调用前同步执行。遇到超限文件、链接或 Git 读取失败时，没有 worker future，却已留下 started 事件和在飞元数据。**修法：**将可失败的基线及声明预检前移至派工落账前，并锁内复核账本头；补预检失败时零新增派工事件的断言。
- **F11｜P2｜`src/codist/supervisor_bundle.py:282`**：前面检查的是 `root` 下的架构文件，实际传给 `check_report` 的却是相对路径；`src/codist/arch_register.py:252` 直接 `Path(path).read_bytes()`。当进程工作目录不同于目标仓时，会读错架构或把合法派工判失败。**修法：**传入已计算的绝对路径 `arch_file`，补工作目录与目标仓不同的用例。
- **F12｜P2｜`src/codist/supervisor_bundle.py:190`**：Git 模式对派工时干净的文件用提交 blob 充当工作树原始字节。存在换行转换或检出过滤器时，两者不同，生成的 diff 会夹带轮前差异；纯模式位变更也会被第 197 行的字节相等判断跳过。**修法：**前后使用同一工作树表示，绑定影响语义的模式位；不支持的变更明确拒绝，不静默略过。
- **F13｜P2｜`src/codist/supervisor_bundle.py:196`**：数量限制是在所有 diff 已累积后才检查，且只计算未删除文件；FS 基线也只有文件个数和单文件上限，没有总字节预算。超额输入可能先耗尽督导内存，再也到不了拒绝分支。**修法：**在扫描、读取、追加 diff 前执行累计预算，删除计入变更数，Git 输出也做有界读取。
- **F14｜P2｜`tests/test_supervisor_bundle.py:243`**：真实派工正例替换了默认事实生产者；非法请求和重复投递测的是 `handle_request`，不是生产钩子；重放测试在 `tests/test_supervisor_bundle.py:289` 手工固定时间和事实。因此这些测试不能证明生产路径的默认门禁、重放确定性及拒绝后零建包。**修法：**保留现有单元测试，并通过真实 `start_dispatch → HostReview` 接缝覆盖非法请求、重复投递、默认事实和跨时重建，直接断言落盘字节及评审调用次数。

**P3：0**

**核查通过的部分**
- 真实 `HostReview` 在调用生产钩子前检查身份、正整数轮次、文件名、类型、配置上限和已处理轮次（`src/codist/review_channel.py:1214`、`src/codist/review_channel.py:1334`）。普通新增、修改路径按序从基线差异提取；零差异硬拒，未见用 `writes` 填充 `changed` 的回退。
- 测试并非全靠 mock：确实调用真实 `build_bundle`、`verify_bundle`、`review.main`、`submit.accept_code` 和 `start_dispatch`。已列入清单的源码或 diff 改动、缺清单和裸文件拒绝均有具体断言（`tests/test_supervisor_bundle.py:421`、`tests/test_supervisor_bundle.py:455`）。
- `supervisor_bundle.py` 为 **396 行**，`supervisor_wake.py` 为 **400 行**，后者 diff 只有 import 和薄挂接两处。静态依赖中未见新增禁层边或导入环。工作树另有并行 `review*`、`closure*` 改动，不能仅凭脏状态归因于 T01。全程只读，未运行测试套件、未写盘。