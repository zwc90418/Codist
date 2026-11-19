STATUS: done

## 修复

- P2-1 的目录、包和源码探测与图纸字节读取由 `drawing_readers` 承接。`drawing_audit` 按对象重导出两个读取入口。`drawing_parse` 负责 UTF-8 解码与解析诊断，非法 UTF-8 保留 `E_BLOCK_NOT_JSON`。
- P3-1 恢复 `drawing` 的 `parse_document`、`TargetFile`、`TargetResolver`、`strings`、`unreachable_acs`。离线测试用 `is` 核对五个兼容符号和两个读取入口。

## 读盘与行数

```text
git grep -n 'read_text\|read_bytes\|iterdir\|glob(' -- src/codist/drawing_audit.py
```

改前命中 `read_text`、`read_bytes` 各 1 处。改后输出为空，退出码 1（无匹配）。`drawing_readers` 的 finding 构造、错误码与阻断判定扫描同样无匹配。

| 文件 | 改前 → 改后 |
| --- | ---: |
| `src/codist/drawing_audit.py` | 386 → 255 |
| `src/codist/drawing_readers.py` | 新建 139 |
| `src/codist/drawing_inputs.py` | 390 → 390 |
| `src/codist/drawing_parse.py`（未入棘轮） | 86 → 95 |
| `src/codist/drawing.py`（已入棘轮） | 1468 → 1468 |

`arch/ratchet.json` 修改前后 SHA-256 均为 `c1fc5ccf76d74b502dd02ab692a580f895a32150a2ba3c1d01ef4143a856bba4`。

## ARCH

`-m codist.arch check arch/ARCH-0001.md` 改前、改后均退出 2。按诊断内容对比（忽略导入位置行号），error 从 22 条增至 27 条，新增项由督导在 rev21 注册。

- `E_ARCH_MODULE_UNMAPPED` 新增 `src/codist/drawing_readers.py`。
- `E_ARCH_LAYER_IMPORT_INPUT` 新增 `drawing → drawing_readers`、`drawing_audit → drawing_readers`、`drawing_readers → drawing_parse`、`drawing_readers → drawing_selfproof`。

6 条既有 warning 全部保留，`W_ARCH_LAYER_IMPORT_STALE` 为 0。

## 指定复跑

Python 3.12.9，在仓库根目录设置 `PYTHONPATH=.;src`，用已安装的解释器运行以下入口。

```powershell
& $interpreter -B -m unittest tests.test_drawing_audit tests.test_drawing_checks tests.test_drawing_selfproof tests.test_drawing_contract tests.test_deliverable_trace tests.test_artifact_closure tests.test_m5c_rules tests.test_arch_progression tests.test_code_registry tests.test_review_channel tests.test_run_debt -q
```

```text
----------------------------------------------------------------------
Ran 293 tests in 16.024s

OK
unittest_exit=0
```
