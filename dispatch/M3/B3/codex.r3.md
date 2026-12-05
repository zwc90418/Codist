P0
无。

P1
src/codist/dispatch.py:202：P1-1 关闭；当前规格未见新误判，旧事件缺指纹会拒绝复用；最小修法：无。
src/codist/note.py:336：P1-2 关闭，按 claim 即接手事实的约定，空 claim 窗口已消除；最小修法：无。
src/codist/note.py:358：P1-3 关闭，满足约定的进程内并发范围；最小修法：无。

P2
src/codist/dispatch.py:41：P2-1 仍为 P2，crash→默认推进、auth→能力授权阻塞仍缺领域依据；最小修法：结合默认值及授权上下文判档，补消费者语义测试。
tests/test_dispatch_events.py:307：P2-2 未完全关闭；已保护锁内复检，但仅比较账本中的哈希，无法发现摘录文件被覆盖；最小修法：读取实际摘录，断言仍为 inner 内容且哈希匹配。

P0=0 P1=0 P2=2