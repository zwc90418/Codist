# C6-fix：修 C6 落地后暴露的 3 处测试迁移（只改测试）

C6（`7fb6036`）已提交。全量套件暴露两类真实问题（其余 3 条是解释器缺 setuptools 的环境问题，不属本轮）。

## 授权与范围

只改：`tests/test_arch_layer_imports.py`、`tests/test_arch_clock_shape.py`、`dispatch/C6-fix/**`。
不改 `src/`、`arch/`、`prd/`、`ledger/`、`reviews/`、`docs/`。不注册/签字/rebuild/全量套件/codex。

## 修一：portability 把夹具字符串误判成盘符路径

`codist.portability check --all` 退 2：

```
E_PORT_PATH tests/test_arch_layer_imports.py:270 drive or absolute path
E_PORT_PATH tests/test_arch_layer_imports.py:283 drive or absolute path
```

原因是这两行的源码字符串里出现 `class C:\n...` —— `C:` 紧跟 `\`，被门禁当成 `C:\` 盘符路径。
真实行为没问题，**改测试写法**：用 `"\n".join([...])` 拼出同样的源码文本（例如
`"\n".join(["class C:", "    from .__tools import value", ""])`），保证仓库里不再出现 `字母:\` 这个字符序列。
改完语义必须等价（同样的源码文本、同样的断言）。

## 修二：`tests/test_arch_clock_shape.py` 三处期望要加上新的层门 finding

`arch_register.check_block` 现在同时跑 C6 的 `arch_layers.check_imports`。这三个用例的夹具源文件根
（缺失 / 空 / 含星号导入的 `__init__.py`）现在会额外产出 `E_ARCH_LAYER_IMPORT_INPUT`，导致断言从
`['E_ARCH_MODULE_UNREADABLE']` 变成多一条、或从 `[]` 变成一条：

- `test_import_statements_do_not_define_scope_or_require_targets`
- `test_missing_and_empty_source_root_fail_closed`
- `test_unparseable_source_fails_closed`

**改法**：这三个用例测的是时钟门，把 `E_ARCH_LAYER_IMPORT*` 这类 finding 和已有的 `E_ARCH_CLOCK_READ`
一样排除在断言之外（`assert_clock_check` 里已有过滤先例），**不要**放宽对时钟结论的断言。

## 验证

- `python -m codist.portability check --all` 退 0；
- `python -m unittest tests.test_arch_layer_imports tests.test_arch_clock_shape tests.test_portability tests.test_contract_e2e` 全 OK；
- 用 **`C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe`**（有 setuptools 的那个）跑全量：
  `python -m unittest discover -s tests -t .`，应为 0 failure（skip ≤1）。**必须真跑全量**，
  把尾部 `Ran N tests` / `OK` 贴进回执。不要用 DSH 自带 python（缺 setuptools，install 类用例会误报）。
- `git diff HEAD -- src arch prd ledger reviews docs` 必须为空。

## 收据

`dispatch/C6-fix/report.md`：`STATUS`、两处改动、portability 退出码、全量 `Ran/OK` 行、跳过数。
