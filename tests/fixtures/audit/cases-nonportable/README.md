# cases-nonportable：不可移植命令的反例夹具

这个目录对应绘图 `DRW-0016` T01 `declarations.created` 里的
`tests/fixtures/audit/cases-nonportable/`（REQ-115 / AC-139 c4）。

## 为什么这里没有“真的带盘符”的文件

仓库对 `tests/` 有可移植性扫描（`codist.portability`）：落盘内容一旦含盘符、
绝对路径、UNC 路径或凭据，`portability check --all` 会直接判红。而 AC-139 c4
要的是一条**不可移植的命令**，不是一句不可移植的文本。两者不能混在同一个
落盘文件里。

所以反例在运行时用字符串拼接构造（见同目录 `build_case.py`：盘符字母、冒号、
反斜杠分别拼接，文件里没有可被扫描命中的字面量），落盘文件本身必须可移植。

## 用途

- `build_case.py`：`drive_command()` 返回一条带盘符的不可移植命令；
  `nonportable_case()` 把它包成一条 `cases` 的 case 字典，供需要 AC-139 c4
  反例的测试或其他校验入口使用。
- 已注册 PRD 的 AC-141 的 `cases[*].cmd` 指向 `tests.test_m5b_checks.ManualPolicy`；
  本目录不执行任何命令，只提供反例形状。

## 约束

不要为了“让夹具看起来像反例”把盘符或绝对路径写进本目录的任何文件：那会把
反例变成仓库自身的可移植性缺陷。反例只在运行时构造。
