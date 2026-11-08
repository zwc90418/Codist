"""AC-132…AC-140 的验收方法：每条对应 PRD 里一条 case。

这些方法**故意是红的**：它们描述的是施工（DRW-0016）之后才应成立的行为。
每完成一条 REQ，对应方法由施工者写成真正的断言（构造夹具 → 跑命令 → 断言退出码与副作用），
独立评审逐条比对「方法体断言了什么」与 PRD 里该 case 的 criterion 是否同一件事。

红是诚实的：实现没到位就该红。不许用 ``skipTest`` 或空断言把它变成绿的
（REQ-108 的本意就是「不许把没做到的记成通过」）。
"""

from __future__ import annotations

import unittest


def _pending(case: str, must_assert: str) -> None:
    """未实现：抛 NotImplementedError，消息里写清这条 case 必须断言什么。"""
    raise NotImplementedError(f"{case} 尚未实现，必须断言：{must_assert}")


class ReviewRecord(unittest.TestCase):
    """REQ-108 / AC-132：评审记录必须可核。"""

    def test_c1_complete_record_accepted(self) -> None:
        _pending("c1", "conclusion/reviewer/at/scope 四项齐全且 conclusion=pass 的记录可用于放行")

    def test_c2_stub_record_rejected(self) -> None:
        _pending("c2", "只写 conclusion=pass 的 4 字段 stub 被注册门拒绝（不得放行）")

    def test_c3_fail_conclusion_not_releasing(self) -> None:
        _pending("c3", "conclusion=fail 的记录不得作为放行依据，只能登记为债务")

    def test_c4_naive_timestamp_rejected(self) -> None:
        _pending("c4", "at 不带时区的记录被拒（没有时区就无法与注册时刻比较）")


class SignIdentity(unittest.TestCase):
    """REQ-109 / AC-133：签名身份必须绑定四角色。"""

    def test_c1_default_by_agent(self) -> None:
        _pending("c1", "没有显式授权时 confirmation.by 与账本 confirmed_by 都是 agent，不是 operator")

    def test_c2_no_impersonation(self) -> None:
        _pending("c2", "手写 by=operator 而没有授权来源时被拒，且留下越权痕迹")

    def test_c3_unauthorized_substitution_rejected(self) -> None:
        _pending("c3", "非本人、无授权的代签被拒")

    def test_c4_delegated_with_grant(self) -> None:
        _pending("c4", "操作员显式授权后：confirmed_by 记实际签署者，另记授权来源，两个事实都能从账本读出")

    def test_c5_readonly_verifiable(self) -> None:
        _pending("c5", "只读校验者不改任何文件即可复算摘要并核对签名与内容一致")


class WaiverGrant(unittest.TestCase):
    """REQ-110 / AC-134：豁免与授权入账。"""

    def test_c1_waiver_event(self) -> None:
        _pending("c1", "占位放行写出一条含对象/版本/理由/到期/来源的事件")

    def test_c2_grant_event(self) -> None:
        _pending("c2", "授权写出一条含对象/版本/理由/到期/授权来源的事件")

    def test_c3_ledger_distinguishes(self) -> None:
        _pending("c3", "账本能区分「评审过」与「豁免放行」（两者的 fold 结果不同）")


class Resign(unittest.TestCase):
    """REQ-111 / AC-135：升版后的重签。"""

    def test_c1_resign_updates_digest(self) -> None:
        _pending("c1", "prd confirm --resign 重算摘要并写入新签名，摘要与机器块内容一致")

    def test_c2_history_kept(self) -> None:
        _pending("c2", "旧签名不被覆盖，历史签名仍可读出")

    def test_c3_idempotent(self) -> None:
        _pending("c3", "同内容重复重签：文件字节不变且不新增事件")

    def test_c4_no_manual_edit(self) -> None:
        _pending("c4", "整个重签过程不需要人手改机器块（无需删 confirmation 段）")


class AcResolvability(unittest.TestCase):
    """REQ-112 / AC-136：AC 可解析门 fail-closed。"""

    def test_c1_declared_module_suffices(self) -> None:
        _pending("c1", "没有源码树，但图纸声明的模块与 path_prefix 足以判定可解析 → 放行")

    def test_c2_unresolvable_rejected(self) -> None:
        _pending("c2", "没有源码树且声明不到 → 拒（不得因为目录不存在就整段关闭）")


class EntryProducer(unittest.TestCase):
    """REQ-113 / AC-137：入口必须有生产者。"""

    def test_c1_declared_owner_ok(self) -> None:
        _pending("c1", "入口模块由本图 modules 声明且被 created/authority 覆盖 → 放行")

    def test_c2_covered_but_not_declared(self) -> None:
        _pending("c2", "有任务覆盖但没在 modules 里声明 → 拒")

    def test_c3_declared_but_not_covered(self) -> None:
        _pending("c3", "在 modules 里声明了但没有任何任务覆盖 → 拒")

    def test_c4_is_new_not_bypass(self) -> None:
        _pending("c4", "is_new 的新建文件仍要走属主判定，不能绕过")


class UpstreamPin(unittest.TestCase):
    """REQ-114 / AC-138：上游事实只认已注册版本。"""

    def test_c1_pinned_revision_accepted(self) -> None:
        _pending("c1", "下游引用的版本与账本里已注册的那一版一致 → 放行")

    def test_c2_draft_mismatch_rejected(self) -> None:
        _pending("c2", "Markdown 工作稿与已注册版本不一致 → 拒")

    def test_c3_historical_drawing_pin(self) -> None:
        _pending("c3", "按 REQ-37：历史图纸钉住旧版本仍可取 hash，不因 PRD 升版而失效")

    def test_c4_anchor_baseline_enforced(self) -> None:
        _pending("c4", "PRD 新版本注册：删锚点或把判定降级 → 拒；锚点单调基线生效")

    def test_c5_milestone_confirm_reads_pin(self) -> None:
        _pending("c5", "里程碑确认从账本读 pin；计划工作稿的 pin 与账本不一致 → 拒")

    def test_c6_three_way_pin_mismatch(self) -> None:
        _pending("c6", "PRD、ARCH、计划三方 pin 各自有登记但互不一致 → 拒")


class CasesContract(unittest.TestCase):
    """REQ-115 / AC-139：AC 契约的 cases 表达。"""

    def test_c1_valid_cases_accepted(self) -> None:
        _pending("c1", "合法的 cases AC（criterion 点名了全部 case id）通过 prd check")

    def test_c2_missing_case_id_rejected(self) -> None:
        _pending("c2", "criterion 漏掉某个 case id → E_AC_CASE_UNBOUND，且 message 点名缺的那个 id")

    def test_c3_duplicate_id_rejected(self) -> None:
        _pending("c3", "两条 case 用同一个 id、或 id 不是 cN 形式 → 拒")

    def test_c4_nonportable_cmd_rejected(self) -> None:
        _pending("c4", "case 的 cmd 含盘符/绝对路径，或 setup 里一条不可移植命令 → 拒")

    def test_c5_setup_must_be_verify_level(self) -> None:
        _pending("c5", "setup 写在验收级才被接受；写在 case 里被拒并点名")


class CasesExecution(unittest.TestCase):
    """REQ-116 / AC-140：收口与出图按 case 逐条执行。"""

    def test_c1_all_cases_pass(self) -> None:
        _pending("c1", "全部 case 退出码符合期望 → 这条 AC 通过，收据里逐条有记录")

    def test_c2_unexecuted_case_rejected(self) -> None:
        _pending("c2", "有一条 case 没被执行、收据里没有它 → 不通过（不得默认算过）")

    def test_c3_mismatched_exit_rejected(self) -> None:
        _pending("c3", "有一条 case 退出码与期望不符 → 不通过，且失败点名是哪条 case")

    def test_c4_receipt_deterministic(self) -> None:
        _pending("c4", "同一成品两次收口的收据除时间字段外逐字相同（case 顺序稳定）")

    def test_c5_setup_failure_blocks_cases(self) -> None:
        _pending("c5", "setup 退出码非 0 → 一条 case 都不执行，且这条验收不通过")

    def test_c6_setup_result_in_receipt(self) -> None:
        _pending("c6", "setup 成功时每条 setup 命令与其退出码也进收口收据")

    def test_c7_partial_case_coverage_rejected(self) -> None:
        _pending("c7", "任务步骤只覆盖部分 case → 整条验收被判缺覆盖，并点名漏掉的 case 编号")

    def test_c8_setup_once_before_cases(self) -> None:
        _pending("c8", "setup 只执行一次且在所有 case 之前；收据里的 case 顺序与声明一致")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
