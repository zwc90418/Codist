r7 已完成。派工分流、跨图比较和收口检查共用图号规范化。首段图号解析失败返回 `E_FIELD_OUT_OF_RANGE`，图号与绑定不符返回 `E_DRAWING_NOT_ACTIVE`。两种拒绝均未调用 runner，也未写入 `dispatch.started`。同图且已注册激活的 `DRW-0021/T03` 正常放行。[dispatch.py](F:/codist/src/codist/dispatch.py:397)

三组指定验证全部通过，分别为派工事件 39 项、`Stage` 与 `Activation` 23 项、r1 指定回归 302 项。`py` 未找到解释器，验证使用本机 Python 3.12.9。r7 已追加到收据，r1–r6 保留，日志写入 `run/`。[receipt.md](F:/codist/dispatch/DRW-0021/T03/receipt.md:119)

STATUS: done