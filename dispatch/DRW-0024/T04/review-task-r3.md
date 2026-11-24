# DRW-0024/T04 rev1 — R3 只读复审

读取 T04 图纸、ruling-1.md 至 ruling-4.md、review-r1.json 与 review-r2.json。请针对当前工作树逐条核销旧 P0/P1/P2，另外查新问题。只读：不修改工作树，不写 Git/账本，不运行测试套件。评审静态查验；已知命令与测试是否覆盖应按源码判断，不假称实跑。

重点：check 与 accept_code 是否共用闭集、正式路径、活束、作答、候选快照、通道和 delta 前报重验；submit 是否绑定可信派发，已完成的第二轮是否可降级；冻结 manifest 的 path+sha256 只用于兼容回放；RV-0007 不享受静态例外且非空 blast 由真实 break finding 覆盖；check --view 不写盘；失败不会写报告或视图；rev34 非 code 兼容；旧消费者迁移是否在授权边界内。区分按作用域可修的缺陷与必须另获授权的旧测试或组件问题。

仅输出 JSON 对象（无围栏）：{"conclusion":"pass|fail","findings":[{"severity":"P0|P1|P2","path":"...","line":1,"problem":"...","fix":"..."}]}。结论据实，不要降级严重度。没有问题时 findings 为空。
