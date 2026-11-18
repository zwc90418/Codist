# C6 第四轮评审：绑定判定改成「证明不了就当有属性」

你是独立评审者。只读，**不许改任何文件、不许跑全量测试套件**（会挂死）；可以读代码、可以在临时目录里构造夹具跑**真实 CLI**（`python -m codist.arch check <临时 arch md> --root <临时根> --json`），也可以用 CPython 冷导入核对"运行时到底绑了什么"。

## 对象

- 实现：`src/codist/arch_layers.py`（`_possible_package_bindings` / `_import_targets` / `scan_imports` / `check_imports`）。
- 测试：`tests/test_arch_layer_imports.py`；文档：`docs/DRAWING-CODES.md`；基线：`arch/layers-allowlist.json`（49 条）。
- 本轮改动来源：`dispatch/C6/prompt-r4.md`、`dispatch/C6/report-r4.md`、`dispatch/C6/run/03-negatives.out:16-25`。
- 历史结论：`dispatch/C6/review-r1.md`（P1×2）、`review-r2.md`（P1×1）、`review-r3.md`（P1×1 + P2×2）。**逐条判定是否真的关闭。**

## 新判据（本轮的设计选择，请据此评审而不是按旧二分）

只有能证明 `<name>` 在 `<pkg>/__init__.py` 里**确定未绑定**（never bound + 无动态命名空间写入）时，
`from <pkg> import <name>` 才解析到子模块 `<pkg>.<name>`；其余情况按包处理——子模块不存在时判 `<pkg>` 边，
子模块存在时判 `E_ARCH_LAYER_IMPORT_INPUT`（不猜）。

## 必须逐条回答（每条写出你核了什么、怎么核的、引用 文件:行号）

1. **r3 的一 P1 两 P2 是否关闭**：`for`/`with as`/`match`/`:=`/嵌套 `global` 赋值/`globals()[...]`/外部星号导入 → 期望阻塞；
   `store: int`（纯注解）与 `store = 42; del store` → 期望落子模块越层边。给出真实 CLI 退出码与 `path`。
2. **"确定未绑定"的判定是否有漏洞**（漏报优先）：还有哪种写法能让 CPython 在包上产生名字、而实现仍判 absent？
   建议至少试：`if`/`try`/`while`/`else` 分支内赋值、`except ... as`、`async for`/`async with`、`yield` 表达式、
   推导式与生成器（不应泄漏）、`class` 体里的赋值（不属模块作用域）、装饰器里的副作用、
   `__all__`、`importlib`/`setattr` 变体、`dict.update(globals())`、模块级 `try: from x import y`。
3. **误报方向**：哪些**确定未绑定**的名字会被实现判成"不确定"，从而错误阻塞一条本应只有子模块边的导入？给最小反例。
4. **显式子模块导入不变**：`import codist.pkg.sub`、`import codist.pkg.sub as x`、`from codist.pkg.sub import y` 仍按子模块判。
5. **失败是否 fail-closed**：初始化器读不到/语法错/同名文件与目录并存/未归层端点，是否阻塞而不是静默放行。
6. **基线与不变项**：49 条逐条相等（含 from/to/owner/due 与顺序）；`arch/ARCH-0001.md` 与 `arch/ARCH-0001.rev20.md` 逐字节相同；
   `arch/ratchet.json` 与 `arch/layers-allowlist.json` 本轮未被改；`git diff HEAD -- tests` 为空（只许新增未跟踪测试）；
   `arch_layers.py` 行数 ≤ 400（超了会 `E_ARCH_RATCHET_NEW`）。
7. **文档投影**：`tests/test_drawing_codes_have_fix.py::DrawingCodesHaveFixTest::test_document_is_a_projection_of_the_constants` 是否转绿，
   `docs/DRAWING-CODES.md` 四行新码的分组/修复建议/责任人是否与常量一致。

## 结论格式

首行：`**P0：n；P1：n；P2：n。{能/不能}作为 AC-104.4 的机器门提交。**`
然后逐项复核表（项 / 结论 / 实测证据 / 残留），最后"最小修复面"（无 P1 就写"无"）。
P1 必须附可复现最小反例（文件内容 + 期望 vs 实得退出码）。空结论视为未评审，按 P1 记。

另外请明确回答一句：**这套判据的静态边界在哪里**（哪些写法它明确不覆盖，需要靠人工评审兜住），
以及这个边界是否已经在 `arch/ARCH-0001.md` 的 `G-ARCH-LAYER-SCAN` 或测试注释里写清。
