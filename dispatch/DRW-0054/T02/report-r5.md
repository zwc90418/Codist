# DRW-0054 / T02 / revision 1 — r5 施工回执

**结论：r4 剩余 P2 已修，待督导独立评审。** 真实 probe 即使同时改成合法 dispatch 的 `kind` 和 `prefix`，仍会在 I/O 前以 `E_FIELD_OUT_OF_RANGE` 拒绝。适配器 475 行，八条原命令、四个回归套件和图纸检查均退出 0。

## 登记、查表、撤销

- 登记：`src/codist/channel_adapter.py:29` 定义活动表；`src/codist/channel_adapter.py:59` 在 `yield` 前，以 `id(scope)` 保存原对象强引用及创建时的 `(kind, 固定前缀)`。
- 查表：`src/codist/channel_adapter.py:265` 在项目路径解析前查表，要求记录存在、`is` 同一对象且当前两字段都与快照一致；`src/codist/channel_adapter.py:289` 只取快照前缀创建 spool。普通请求仍用 `codist-spool-`。
- 撤销：`src/codist/channel_adapter.py:61` 在 `finally` 按键删除记录。另用离线夹具验证未登记、伪造子类、记录指向不同对象、双字段篡改和正常／异常退出后的对象均早拒，项目路径解析、`mkdtemp`、runner 均零调用；活动表无残留。

## 新用例与反证

`tests/test_channel_adapter.py:174` 单独运行，先创建真实 probe，再把两个字段一起改成合法 dispatch 配对。沿用既有夹具，断言轮内只有原轮次目录，退出后仓外父目录为空。实跑元组依次为 `(ok, terminal, error, mkdtemp 次数, runner 次数)`：

| 单独运行该用例 | 实际元组 | 结果 |
|---|---|---|
| r4 基线 | `(True, 'succeeded', '', 1, 1)` | FAIL，exit 1 |
| r5 正常实现 | `(False, 'rejected', 'E_FIELD_OUT_OF_RANGE', 0, 0)` | OK，exit 0，父目录 `[]` |
| r5 仅替换比较的反证 | `(True, 'succeeded', '', 1, 1)` | FAIL，exit 1，恰好 1 个断言失败 |

反证在独立 Python 进程中只将 `(env.kind, env.prefix) != record[1]` 替换为 `env.prefix != _ROUND_PREFIXES[env.kind]`，不改身份查表、记录前缀取用或测试。反证前后适配器 SHA-256 均为 `2b7a152061cc1bb52b42685a046efa7c433352b721f2959a0755256946c65d6a`。

## 行数

| 文件 | 改前 | 改后 | 上限 |
|---|---:|---:|---:|
| `src/codist/channel_adapter.py:1` | 475 | 475 | 475 |
| `tests/test_channel_adapter.py:1` | 826 | 829 | 无新上限 |
| `tests/test_m10_dispatch_wiring.py:1` | 1259 | 1259 | 1264 |

PowerShell `ReadAllLines()` 和 Python `bytes.splitlines()` 复算一致；`git diff --check` 通过。

## 套件与图纸检查

- 从 `drawings/DRW-0054.md:499` 逐条读取 T02 的 `run.cmd`，以本机 Python 3.12.9 代入 `{python}` 并加 `-X utf8`。C-01、C-02、C-03、C-04、C-05、C-06、C-07 各跑 1 例；C-08 跑 20 例；八条各自退出 0。
- 分别运行 `py -X utf8 -m unittest <suite>`：`tests.test_m10_dispatch_wiring` 39 例，`tests.test_m10_preflight` 28 例，`tests.test_channel_adapter` 20 例，`tests.test_worker_contract` 182 例（跳过 1 例）；四条均退出 0。
- `py -X utf8 -m codist.drawing check drawings/DRW-0054.md --root .` 输出 `pass`，exit 0。本次验证进程内将未注册解释器的 `py` 临时指向本机 Python 3.12.9，设置 `PYTHONPATH=src` 并使用本机 IANA 时区库，未改系统配置。

## 未动项

保留既有单向互换及其他断言、错误码、probe/dispatch 固定前缀及父层级、三个 TEMP 键指向实际 spool、`xb` 补建日志。未改禁写的生产模块、preflight / dispatch wiring 测试、ARCH、图纸、账本及 `dispatch/` 下其余文件。
