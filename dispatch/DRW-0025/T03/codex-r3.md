{
  "verdict": "fail",
  "findings": [
    {
      "id": "R3-1",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "DRW-0025/T03 X-01；AC-198/c2：重启首轮发现完整信封时无损补记 dispatch.ended",
      "locus": "src/codist/supervisor_loop.py:340",
      "message": "死进程分支已复查信封，但 plan 仍用扫描前取得的 start_at 判断信封是否来自未来。若首轮扫描于 10:00:00 开始，worker 于 10:00:01 完成并发布，第二次读取能看到完整信封，却会在 supervisor_reconcile.py:373 以 E_TYPE_MISMATCH 拒绝整批。D-RACE 的固定时钟晚于信封结束时间，未覆盖这个时序。",
      "fix": "在最后一次信封观察之后重新读取注入时钟，用作 plan 的时间上界，保留真正的未来时间拒绝判据。让 D-RACE 的时钟在探测期间前进，并断言只补一条 ended、diff_provider 未被调用。"
    },
    {
      "id": "R3-2",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "DRW-0025/T03 X-01、X-04：无损、幂等补记，不得伪造 dispatch.ended",
      "locus": "src/codist/supervisor_reconcile.py:362",
      "message": "同批去重比较的是路径字符串，不是物理文件。两个不同 inbox 中同名的硬链接可以指向同一份信封；两条路径不同、信封中的 run_id 又都匹配，plan 会生成两条 ended。反过来，无条件 casefold 也会把大小写敏感文件系统中仅目录大小写不同的两个独立文件误判为同一个。",
      "fix": "由 IO 层从实际读取的文件句柄取得文件身份，作为纯数据传给 plan 去重。分别覆盖“不同路径、同一文件”整批拒收，以及“不同文件、仅目录大小写不同”不误拒。"
    },
    {
      "id": "R3-3",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "DRW-0025/T03 X-01、X-04：同一终态事实不得被另一笔派发认领为 dispatch.ended",
      "locus": "src/codist/supervisor_reconcile.py:353",
      "message": "claimed_envelopes 每次 plan 都从空表开始。若 D-0001 已在上次冷启动用某信封补记 ended，之后 D-0002 的元数据误指向同一 run_id 和同一路径，下次启动只遍历仍在途的 D-0002，会再次用原文件补记 ended。现有双孤儿用例只验证同一批次。",
      "fix": "从已验证历史中恢复既有 ended 的信封归属，再检查本批认领；现有 excerpt 已记录 envelope_path、envelope_sha256 和 run_id。增加跨两次冷启动的用例，断言第二次拒收且账本与 HEAD 字节不变。"
    },
    {
      "id": "R3-4",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "DRW-0025/T03 X-02；AC-198/c3：结清死进程孤儿时封存未提交差异",
      "locus": "src/codist/supervisor_loop.py:298",
      "message": "父仓库子目录现已能被识别，但退出码 128 加 stderr 包含“not a git repository”不能区分普通非仓库和损坏的 worktree。例如 .git 文件指向已不存在的 gitdir 时，Git 的报错“not a git repository: <gitdir>”也命中此分支。此时函数返回空字节，调用方不封存补丁却照常写入 reconciled。",
      "fix": "把返回空字节限定为明确的仓库发现未命中；无效 gitdir 或无法分类的探测失败均报 E_INTERNAL。补一个断链 .git 文件用例，断言不写 reconciled。"
    },
    {
      "id": "R3-5",
      "severity": "P2",
      "scope": "contract",
      "contract_ref": "AC-198/c3、c4：只有确认对应子进程已死才能结清；无法确认时不得据此结算",
      "locus": "src/codist/supervisor_loop.py:80",
      "message": "已修复 OSError 分支，但元数据允许任意正整数 PID。Windows 将该值传给 DWORD，超范围值会被截窄，探测结果可能属于另一个 PID；POSIX 的 os.kill 对无法表示的 PID 可抛 OverflowError，不会进入 unknown 分支。两者都没有可靠观察到元数据所指的进程。",
      "fix": "在调用 OS 前检查 PID 能否由目标平台无损表示，不能表示就返回 unknown；POSIX 同时处理转换时的 OverflowError。用超范围正整数验证不结算、不采集差异。"
    },
    {
      "id": "R3-6",
      "severity": "P3",
      "scope": "advisory",
      "contract_ref": "DRW-0025/T03 X-04 相关加固；尾点 token 的跨版本一致性不单独计入 verdict",
      "locus": "src/codist/supervisor_reconcile.py:82",
      "message": "R2-4 的目录段已显式拒绝尾点和尾空格，但单段 token 的正则仍允许尾点，且未像目录段那样显式检查。项目支持的 Python 3.12 上，普通名称末尾的点不能仅靠 PureWindowsPath.is_reserved() 拒绝。因此不能确认“两个校验器均拒绝尾点”的处置说明。",
      "fix": "在 validate_safe_token 显式拒绝尾点，补一个直接调用该校验器的负例。"
    },
    {
      "id": "R3-7",
      "severity": "P3",
      "scope": "advisory",
      "contract_ref": "DRW-0025/T03 X-01 消费端与 T05 派发端的写集边界",
      "locus": "src/codist/supervisor_loop.py:317",
      "message": "R2-9 维持交接：生产源码中可见 write_inflight_meta 的定义，未见派发端调用。T03 的恢复夹具不能证明真实派发已持久化关联，但这不是 T03 的否决项。",
      "fix": "由 T05 接入真实派发路径，并用实际产出的元数据和信封验证恢复；不扩大 T03 写集。"
    }
  ],
  "summary": "不通过。R2-1：常规三态及 OSError 降级已核实，超范围 PID 未闭环；R2-2：dead 后已复查，仍会按扫描前时间误拒新到信封；R2-3：同批同路径原子拒收已核实，物理别名及跨轮重复认领未封住；R2-4：目录盘符、保留名、尾点/空格及逐段根内检查已核实，token 尾点仅列 advisory；R2-5：子目录探测已修，损坏 gitdir 仍可被当作无差异；R2-6：三段补丁及暂存抵消用例已核实；R2-7：完整微秒时间与 round_budget 的 (120.0005, true) 断言已核实；R2-8：超大整数溢出转 E_TYPE_MISMATCH、整批账本和 HEAD 不变的断言已核实。R2-9 仍归 T05。五文件按题述顺序实测 393/399/976/439/1180 行，均符合所列上限或基线。gates.log 的 SHA-256 为 98d79e42b7d8492d708ca4b42a8a3e1e76d0adce48b7035c6285c21dfc462e6c，28/28 个输出哈希匹配；01 为预期断言真红，02c–10c 均 exit=0，09c 为 15/15 OK，10c 为 0 错误、2 告警。T03 收据未列额外五套 67/67 的输出及哈希，未计为独立核实。P0=0、P1=4、P2=1、P3=2；两条 P3 均为 advisory。全程未修改文件、未运行测试。"
}