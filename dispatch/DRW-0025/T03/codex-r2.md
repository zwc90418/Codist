{
  "verdict": "fail",
  "findings": [
    {
      "id": "R2-1",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "AC-198/c3、c4：只有明确观测到子进程死亡才能结清",
      "locus": "src/codist/supervisor_loop.py:87",
      "message": "缺 PID 已正确保留在途，但有 PID 时仍是二态探测：Windows 的 GetExitCodeProcess 调用失败直接返回 False；POSIX 第 134 行也将除 PermissionError 外的所有 OSError 当作死亡。第 338 行把 False 写成 dead，可能据一次查询失败永久结清仍在运行的派发。D-0004 只覆盖未调用探测器，不覆盖探测失败。",
      "fix": "让系统探测器直接返回 alive、dead 或 unknown；只把可确认的进程不存在或已退出映射为 dead。补有 PID 但查询失败的用例，断言 process_unknown、未采集差异且账本字节不变。"
    },
    {
      "id": "R2-2",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "AC-198/c2、c3：有完整信封应补 ended，仅无信封且已死才补 reconciled",
      "locus": "src/codist/supervisor_loop.py:338",
      "message": "先查信箱，再探测 PID；探测到 dead 后不再读信箱。worker 可以在两次观测之间正常发布信封并退出。此时会写入 dispatch.reconciled，而下一次启动已不把该派发视为孤儿，完整信封永久漏记。这是正常完成与冷启动相遇的时序，不需要第二个督导。",
      "fix": "探测到 dead 后再按同一关联重读信箱，以第二次读取决定补 ended 还是 reconciled。用注入的探测器在返回 dead 前发布信封，断言只产生一条 ended。"
    },
    {
      "id": "R2-3",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "DRW-0025/T03 X-01、X-04、W-04：不得跨派发借用信封或伪造 ended",
      "locus": "src/codist/supervisor_loop.py:337",
      "message": "按 run_id 回退查字典的问题已修，但关联仍非一对一。两个不同 dispatch_id 的合法元数据可声明同一个 inbox_dir 和 run_id；恢复端会为两个键读取同一个文件，plan 对两笔的 expected_ids 检查都通过，一份终态事实会生成两条 ended。现有交叉标识用例的两个预期 run_id 不同，未覆盖此情形。",
      "fix": "在整批计划落盘前检查同一信封是否被不同 dispatch_id 认领；有歧义时以 E_TYPE_MISMATCH 拒绝整批。增加两份元数据指向同一封信的用例，核对 current.jsonl 与 HEAD.json 均不变。"
    },
    {
      "id": "R2-4",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "DRW-0025/T03 X-01、W-04：恢复端须校验当前孤儿的信箱关联",
      "locus": "src/codist/supervisor_reconcile.py:91",
      "message": "inbox_dir 声明为项目内相对目录，但只检查整个字符串开头有无盘符，未检查后续路径段。Windows 下，后续带盘符的段可使第 296 行的路径拼接脱离原项目根；逐段 lstat 只检查类型，不能证明文件仍在根内。此缺陷在 T03 自己的关联读取与校验中，不属于 T05 接线。",
      "fix": "读写共用同一校验器，逐段拒绝带 drive、anchor 或 Windows 非法目录语义的成分，并在读取前确认目标受项目根约束。补 Windows 路径负例，断言拒收且不读根外文件。"
    },
    {
      "id": "R2-5",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "AC-198/c3、DRW-0025/T03 X-02：不能把差异采集失败当作干净",
      "locus": "src/codist/supervisor_loop.py:306",
      "message": "root 下没有直接的 .git 就返回空字节，随后仍写 reconciled。项目根是 Git 工作树子目录时，即使其中有未提交文件，也会绕过所有 Git 命令和封存。现有 Git 故障用例先创建了 .git，未经过这个提前返回分支。",
      "fix": "用只读 Git 命令确认所属工作树，并按项目路径采集；若无法确定采集范围，应报 E_INTERNAL 并保持在途，而不是返回干净。补项目位于工作树子目录且有未跟踪文件的用例。"
    },
    {
      "id": "R2-6",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "AC-198/c3、DRW-0025/T03 X-02：封存未提交差异",
      "locus": "src/codist/supervisor_loop.py:307",
      "message": "已有 HEAD 时只执行 git diff --binary HEAD，得到的是 HEAD 到工作树的净差异，不包含可独立恢复的暂存状态。例如 HEAD 内容为 A，暂存 B，再把工作树改回 A；此时同时存在暂存和未暂存修改，当前采集结果却为空，会不留补丁直接结清。",
      "fix": "分别采集并可区分地保存 HEAD→索引、索引→工作树两段二进制补丁，再保存未跟踪文件。增加两段修改相互抵消的用例，验证可恢复暂存内容 B，而不只是验证补丁非空。"
    },
    {
      "id": "R2-7",
      "severity": "P2",
      "scope": "contract",
      "contract_ref": "AC-198/c2、DRW-0025/T03 X-01：无损恢复耗时语义",
      "locus": "src/codist/supervisor_reconcile.py:351",
      "message": "延迟重启不再拉长耗时，但 ended.at 被截断到毫秒。真实 worker.py:223 用 total_seconds() 生成可带微秒的 duration_s。若从整秒启动，成功信封耗时 120.0005 秒，恢复后 round_budget 读到 120.0 秒，原本超过 120 秒预算的结果变为未超时。12.5 秒的用例无法发现这个差异。",
      "fix": "恢复 ended.at 时保留 datetime 的微秒精度；用于未来时间校验的重启观测时刻也不要先截断。用 120.0005 秒的成功信封验证 round_budget 的耗时和超时判定。"
    },
    {
      "id": "R2-8",
      "severity": "P2",
      "scope": "contract",
      "contract_ref": "DRW-0025/T03 X-04、W-04：损坏信封必须以 E_TYPE_MISMATCH 拒收",
      "locus": "src/codist/supervisor_reconcile.py:157",
      "message": "duration_s 为 310 位整数时，信封仍远小于 4 KiB，JSON 也能解析，但 math.isfinite 将整数转换为浮点数时可抛 OverflowError。异常发生在第 343 行的溢出捕获之前，不能得到约定的 E_TYPE_MISMATCH 和拒收审计。此处不是孤立代理码位修复失效，而是另一条坏信封分支。",
      "fix": "对整数先做可表示范围检查，或在数值校验处将 OverflowError 转为 E_TYPE_MISMATCH。以第一份合法、第二份超大整数的信封验证错误码和整批零落账。"
    },
    {
      "id": "R2-9",
      "severity": "P3",
      "scope": "advisory",
      "contract_ref": "DRW-0025/T03 X-01 与下游 T05 派发接线边界",
      "locus": "src/codist/supervisor_loop.py:322",
      "message": "共享元数据写入接口和真实 worker 目录布局的消费用例均已存在；当前用例由夹具调用写入接口，不能据此认定机器督导的生产派发端已持久化关联。按督导裁定，这不是 T03 阻断项。",
      "fix": "由 T05 在真实派发路径接入共享写入接口，并用实际产生的关联和信封验证重启恢复；不要求 T03 修改 worker.py 或 dispatch.py。"
    }
  ],
  "summary": "不通过。R1-1：域层三态及无 PID 用例成立，但探测失败仍可误结清；R1-2：共享格式、两种目录布局及重启幂等已核实，生产接线归 T05，T03 自身的路径校验仍有缺口；R1-3：字典回退与快照自证已修，同一信封重复归属未拒绝；R1-4：未跟踪文本、二进制及 Git 命令失败已有覆盖，工作树识别和暂存差异封存仍不完整；R1-5：延迟十分钟重启的 12.5 秒案例成立，微秒截断仍能改变预算判定；R1-6：规范 UTF-8、payload 上限预检及第二份孤立代理码位导致整批零落账的处置已核实，另有超大整数错误码缺口；R1-7：已关闭，plan 不再接收探测回调，持锁服务层传入纯数据。五文件按题列顺序为 366/398/976/439/1057 行。两种只读方法复核：19/19 份输出的 SHA-256 与 gates.log 一致；gates.log SHA-256 为 142076fa8cf3484b02e78f2cd147ae3ec358411792d806f5afeede234cfc59b7。01 为 AssertionError 真红（exit=1），02b–10b 均为 exit=0，09b 记录 15 项通过，10b 仍有两条架构告警。P0=0，P1=6，P2=2，P3=1；P3 仅为 advisory。未修改文件，未运行测试套件。"
}