{
  "verdict": "fail",
  "findings": [
    {
      "id": "R4-1",
      "severity": "P1",
      "scope": "contract",
      "contract_ref": "DRW-0025/T03 X-01；AC-198/c2：完整信封须在重启首轮无损补记 dispatch.ended 并续流。",
      "locus": "src/codist/supervisor_reconcile.py:335",
      "message": "历史归属把 (st_dev, st_ino) 当作永久身份。若 D-0001 结清后旧信封被清理，文件系统可将同一 inode 分配给 D-0002 的新信封。即使两者路径、run_id、内容哈希均不同，plan 仍会在第 361–362 行仅凭历史 fid 抛出 E_TYPE_MISMATCH，整批合法孤儿无法结清。现有跨启动用例证明了同一信封不能重复认领，但没有区分文件编号复用。",
      "fix": "分开处理同批和历史归属：同批保留裸 fid 去重；跨启动保留精确路径归属，异路径的历史 fid 命中须结合已记录的信封摘要确认是同一发布。增加确定性纯域用例：历史 fid 相同、路径及 run_id 和摘要不同应补记 ended；同一历史信封经硬链接再次认领仍须整批拒收。"
    },
    {
      "id": "R4-2",
      "severity": "P3",
      "scope": "advisory",
      "contract_ref": "DRW-0025/T03 X-01；真实派发端的元数据接线不在 T03 授权写集内，不计入 verdict。",
      "locus": "src/codist/supervisor_loop.py:317",
      "message": "R3-7 维持 T05 交接：write_inflight_meta 已定义，worker.py 和 dispatch.py 未见调用。T03 夹具验证的是已有元数据的恢复，不是真实派发端的持久化。",
      "fix": "由 T05 在真实派发路径接入 write_inflight_meta，并用实际产出的元数据和信封验证冷启动恢复；不扩大 T03 写集。"
    }
  ],
  "summary": "不通过，唯一否决项是 R4-1。R3-1 已闭环：复查后取时，D-RACE 从 10:21:03 推进到 10:21:06，仅补 10:21:05 的 ended，不采集差异。R3-2 已闭环：同句柄 fstat、硬链接整批拒收且账本与 HEAD 不变、仅目录大小写不同的独立文件获准。R3-3 已实现历史路径与 fid 回读，同一 shared-run 跨启动重领被原子拒收，但历史 fid 复用仍会误拒。R3-4 已核实非仓库判定收紧，损坏 gitdir 报 E_INTERNAL 且不写账本。R3-5 已核实两平台 PID 上界和 unknown 降级，超范围默认探测不结算、不取差异。R3-6 已核实尾点 token 显式拒收；R3-7 留 T05。五文件按题述顺序实测 381/399/976/439/1291 行，符合所列上限或基线。gates.log SHA-256 为 6164317f1a707690591ed1796f3381c5c9679d4875bc923db12c665ff3099e8a，37/37 份输出哈希匹配；01 为预期断言真红，02d–10d 均 exit=0，09d 为 15/15 OK，10d 为 0 错误、2 告警。P0=0、P1=1、P2=0、P3=1（advisory）。全程只读，未运行测试。"
}