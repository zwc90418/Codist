W-13 已修复，待复审。仅修改 [dsh_bridge.py](../../../../src/codist/dsh_bridge.py:255) 与 [test_dsh_bridge.py](../../../../tests/test_dsh_bridge.py:220)：凭据读取/解析失败统一返回静态错误 `E_DSH_AUTH: DSH credentials unavailable`。

| 验证 | 实测结果 |
|---|---|
| 修前基线 | 389 OK |
| 模块测试 | 28 OK，退出 0 |
| 全量测试 | 392 OK，退出 0 |
| 凭据缺失／非法 | 退出 2，首行 `E_DSH_AUTH` |
| prompt 缺失／不可读／缺参 | 退出 3，首行 `E_USAGE` |
| C-02，模拟拒连执行 `__main__` | 退出 2，首行 `E_DSH_UNREACHABLE` |

凭据负例均断言 HTTP 未调用，输出无密钥、敏感路径或 `dsh-auth-`。golden、四态与成功路径回归通过。

保留债务：p2 `--title` 仅解析；p2 `result.ok=false` 的 detail 固定；p3 `--base ""` 仍按缺省处理并退出 2。

全程未运行 Git、未联网、未接触真实 DSH。

T07 repair r2 回执结束。