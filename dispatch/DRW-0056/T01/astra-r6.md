verdict: pass

**R5 P2-1：已关闭。** `src/codist/review_transport.py:317` 在调用 `io.summarize_error` 前，只接受 `None` 或严格的 `int`。普通失败结果若携带字符串或布尔退出码，首组即记为 `invalid_exec_result`、`exit_code=None`，随后继续回退。原值不进入失败原因，也不会进入由失败原因拼成的最终摘要。超时与启动失败合并后的分支仍使用各自的固定终态和错误码。

`tests/test_doc_review_run.py:710` 覆盖了带 `BAD_EXIT_MARKER_666` 的字符串和 `True` 两种反例；断言核对首组拒绝、次组成功，并检查标记未进入尝试原因、失败原因或摘要。仅作静态复核，未写文件，未运行测试或门禁。

- P0：无
- P1：无
- P2：无
- P3：无

P0=0, P1=0, P2=0, P3=0  
verdict: pass