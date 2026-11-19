## P1-1 生产 CLI 在验封前已经导入 `clock`

`python -m codist.arch check` 的启动链是 `arch → arch_register → ledger_store → clock`。检查器随后才读取 `clock.py` 并验封。在当前工作区启动 CLI 时，只要 `clock.py` 缺失或含语法错误，入口就会在导入阶段抛异常，无法按合同返回 `E_ARCH_CLOCK_STRUCTURE` JSON。同名包也会在遮蔽检查前被载入。这个问题只需普通文件变更即可触发。现有反例测试直接调用 `arch_clock.check()`，跳过了这段启动链。[arch.py](F:/codist/src/codist/arch.py:16) · [arch_register.py](F:/codist/src/codist/arch_register.py:28) · [ledger_store.py](F:/codist/src/codist/ledger_store.py:14) · [测试入口](F:/codist/tests/test_arch_clock_shape.py:129)

**最小改法**：让 `check` 的启动路径延迟导入依赖 `clock` 的模块，先完成静态验封。加一条冷启动子进程测试，让 CLI 从含有损坏 `clock.py` 的同一源码树启动，断言退出码为 `2`、JSON 含指定结构码和路径。

## P2-1 错误码已登记，修复指引仍给出 r5 合同

`E_ARCH_CLOCK_STRUCTURE` 的登记位置和 owner 正确，但权威码表的 `fix` 仍写着“可带 docstring”。仅增加 docstring 就会触发 r7 封印拒绝，照表修复后仍然红。文档正文已经说明新合同，表格仍保留相反指引。[码表](F:/codist/src/codist/drawing_codes.py:711) · [文档表格](F:/codist/docs/DRAWING-CODES.md:79)

**最小改法**：原行替换 `fix`，说明恢复核准字节、精确文件名并移除遮蔽项，有意改动须同步更新封印并评审。同步文档表格即可，无需增加模块行数。

## P3-1 普通无扩展名文件 `clock` 被误判为遮蔽目录

遮蔽检查按完整名称 `casefold()` 后比较，因此 `clock_notes.md`、`clockx.py` 和 `clock.pdb` 均不会触发，`clock.py` 与 `Clock.py` 并存会触发。误判发生在裸名 `clock`：代码没有区分普通文件和目录，两者都会被拒，但合同此处指定的是 `clock/` 目录。[别名集合](F:/codist/src/codist/arch_clock.py:22) · [筛选条件](F:/codist/src/codist/arch_clock.py:75) · [派工合同](F:/codist/dispatch/C8-A/prompt-r7.md:12)

**最小改法**：仅对裸名 `clock` 区分条目类型，保留对目录和链接的拒绝，补普通文件 `clock` 可共存的正例。

**其余核验**

- **原始字节**：实际文件 SHA-256 与 `CLOCK_SEAL` 一致。代码对 `read_bytes()` 的结果直接取哈希，再对同一份字节做 `ast.parse`。`return 0`、默认参数读钟、删导入、追加同名函数、改 docstring、LF 换 CRLF 均有拒绝用例。BOM 和行尾空白同样改变哈希，编辑器引起的拒绝属于合同。原样文件只解析一次，随后退出读钟扫描。[验封实现](F:/codist/src/codist/arch_clock.py:78) · [测试](F:/codist/tests/test_arch_clock_shape.py:261)
- **单边漂移**：只改文件有直接拒绝测试。只改常量会走同一不匹配分支，也会使仓库哈希相等断言失败。目前没有单独替换常量、再断言生产 CLI 返回结构码的测试，可并入 P1 的入口用例。[漂移断言](F:/codist/tests/test_arch_clock_shape.py:262)
- **文件系统及边界**：静态检查覆盖同名包、大小写扩展名、相邻 `clock.pyc`，以及 `clock.py` 和直接包目录的 symlink/junction。链接检查只到直接父目录。代码 docstring 已写明同步更新、评审和运行期边界。`__pycache__` 的字节码选择、`sitecustomize` 和预置 `sys.modules['codist.clock']` 属于运行期导入范围。[代码合同](F:/codist/src/codist/arch_clock.py:1) · [路径检查](F:/codist/src/codist/arch_clock.py:70) ([docs.python.org](https://docs.python.org/3.12/reference/import.html))
- **回归证据**：逐行比较前后快照，完整 ARCH JSON 和退出码一致，均为 **6 条阻断、5 条告警、退出 `2`**，其中含 4 条已知临时红。8 条限期项在 rev20 放行、rev21 全部到期。`utc_now_ms` 保留 UTC 毫秒截断语义。`arch_clock.py` 实际 **121 行**，恰好达标。测试数取自仓库根 `run/` 的定向收据，280 项中 2 项跳过，本次为只读核验。[改前快照](F:/codist/run/01-seal-before.out:31) · [改后快照](F:/codist/run/02-seal-after.out:32) · [毫秒边界测试](F:/codist/tests/test_arch_clock_shape.py:103) · [测试收据](F:/codist/run/03-tests.out:359)

REVIEW: blocked