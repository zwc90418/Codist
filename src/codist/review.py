"""评审命令面（REQ-127 / AC-152）：run / check / status / request / tick / argue / waive。

类型与角色由 review_schema 判定；run 写运行记录与 code 候选收据。code 清单相对 --root，其他制品相对启动目录。
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import os
import re
import stat
import sys
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Sequence

from . import agents_config, code_bundle, review_channel, review_lenses, review_model, review_schema
from . import review_report
from .review_report import evidence_path as _run_path
from .code_registry import KNOWN_REJECT_CODES, is_known_reject_code
from .ledger_core import PRD_AUTHORIZATION, review_fact_payload

REPORT_DIR = "reviews"
#: 报告里记的 rubric 版本；常量只在 :mod:`codist.review_schema` 定义一次。
RUBRIC = review_schema.RUBRIC
#: 子命令 → 落账事件的必要角色由 review_schema 从 REQ-03 能力表取；这里只放事件。
_CHANNEL_NAMES = ("probe", "reuse", "backoff")
#: 惰性导入接口的签名合同（写进 receipt，T02 按这个形状实现）。
CHANNEL_SIGNATURES = {
    "probe": "probe(*, root: str, type: str, artifact: str, artifact_hash: str, known_codes: Collection[str]) -> dict",
    "reuse": "reuse(*, root: str, type: str, artifact: str, artifact_hash: str, known_codes: Collection[str]) -> dict",
    "backoff": 'backoff(*, root: str, known_codes: Collection[str], at: str = "") -> dict',
}
CHANNEL_KEYS = ("ok", "code", "message", "payload")
#: type → 豁免事件 ``object.kind``（``ledger_core.REVIEW_FACT_OBJECT_KINDS`` 的子集）。
WAIVE_KINDS = {"prd": "prd", "arch": "arch", "milestones": "milestone", "drawing": "drawing"}
#: argue 的 review_id / fid 只允许**单个安全文件名**（ASCII，无路径分隔符/`.`/`..`）。
ARGUE_SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
#: Windows 设备名不能做文件名/目录名；`CON` 与 `con` 在 NTFS 上是同一个别名。
WINDOWS_RESERVED = frozenset(
    {"con", "prn", "aux", "nul"}
    | {f"com{number}" for number in range(1, 10)}
    | {f"lpt{number}" for number in range(1, 10)}
)


def _slug_problem(value: Any, *, label: str) -> str:
    """argue 标识符的路径/键安全判定；返回空串即可用。"""
    if not isinstance(value, str) or not value.strip():
        return f"{label} 必须是非空字符串"
    if not ARGUE_SLUG.fullmatch(value):
        return (
            f"{label}={value!r} 必须是单个安全文件名（ASCII 字母/数字/._-，"
            "不得含路径分隔符、盘符、空白或 . / ..）"
        )
    if value in (".", "..") or ".." in value:
        return f"{label}={value!r} 不得含 `..` 段（路径别名会撞同一份反证）"
    if value.endswith(".") or value.endswith(" "):
        return f"{label}={value!r} 不得以点或空格结尾（Windows 会把它折成另一个名字）"
    if value.casefold() in WINDOWS_RESERVED or value.split(".", 1)[0].casefold() in WINDOWS_RESERVED:
        return f"{label}={value!r} 是 Windows 设备名，不能做文件名/目录名"
    return ""


def _canonical_slug(value: Any) -> str:
    """路径与幂等键统一用 ASCII casefold：`F-01` 与 `f-01` 不得落成两份事件。"""
    return value.casefold() if isinstance(value, str) else ""


# --------------------------------------------------------------------------- #
# 输出与拒绝
# --------------------------------------------------------------------------- #


def _emit(findings: list[dict[str, str]], *, as_json: bool = False) -> int:
    """拒绝：stderr 第一条必须是 ``E_<CODE>: …``；``--json`` 另把机器面打到 stdout。"""
    for item in findings:
        print(
            f"{item['code']}: {item['path']}: {item['message']}",
            file=sys.stderr,
        )
    if as_json:
        print(json.dumps(findings, ensure_ascii=False, indent=2, sort_keys=True))
    return 2


def _reject(code: str, message: str, *, path: str = "/") -> int:
    return _emit([review_schema.finding(code, path, message)])


def _internal(message: str, *, as_json: bool = False) -> int:
    print(f"E_INTERNAL: {message}", file=sys.stderr)
    if as_json:
        print(json.dumps(
            [{"code": "E_INTERNAL", "path": "/", "message": message}],
            ensure_ascii=False, indent=2, sort_keys=True,
        ))
    return 3


def _same_bytes(path: Path, data: bytes) -> bool:
    try:
        return path.is_file() and not _is_reparse_link(path) and path.read_bytes() == data
    except OSError:
        return False


def _publish_no_clobber(temp: Path, target: Path, data: bytes) -> str:
    """发布报告：**绝不覆盖**已有文件；返回 ``published`` / ``same`` / ``occupied``。

    用同目录硬链接代替 ``os.replace``：目标已存在时 ``os.link`` 直接失败，不会
    截断/替换任何既有文件（包括被 junction 换进来的制品）。临时文件由调用方在
    确认 inode 不变后清理；本函数不做任何删除。
    """
    try:
        if target.exists():
            return "same" if _same_bytes(target, data) else "occupied"
        os.link(temp, target)
        return "published"
    except FileExistsError:
        return "same" if _same_bytes(target, data) else "occupied"


def _reconfigure(*, newline: str | None = None) -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", newline=newline)  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass


class ReviewParser(argparse.ArgumentParser):
    """用法错误也走统一拒绝面：首行 ``E_FIELD_MISSING: …``，退出 2。"""

    #: ``main`` 在 parse 前根据 argv 设置；只影响用法错误的 --json 机器面。
    as_json = False

    def error(self, message: str) -> None:  # noqa: D401 - argparse 约定
        print(f"E_FIELD_MISSING: /argv: {message}", file=sys.stderr)
        if type(self).as_json:
            print(json.dumps(
                [{"code": "E_FIELD_MISSING", "path": "/argv", "message": message}],
                ensure_ascii=False, indent=2, sort_keys=True,
            ))
        raise SystemExit(2)


# --------------------------------------------------------------------------- #
# 参数解析（review#main 的唯一命令面）
# --------------------------------------------------------------------------- #


def build_parser() -> argparse.ArgumentParser:
    """七个（且只有七个）子命令；参数语义只在这里登记一次。"""
    parser = ReviewParser(
        prog="python -m codist.review",
        description="评审的唯一入口：run/check/status/request/tick/argue/waive（REQ-127）",
    )
    common = ReviewParser(add_help=False)
    common.add_argument("--root", default=".", help="配置/账本/报告的唯一读取基（缺省 .）")
    common.add_argument("--json", action="store_true", help="机器输出（排序固定）")
    common.add_argument("--actor", default="", choices=review_schema.ROLE_NAMES,
                        help="执行者角色；缺省按子命令取，仍过同一张能力表")
    common.add_argument("--at", default="", help="注入时钟（ISO-8601 带时区；不读墙钟）")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", parents=[common],
                         help="跑一轮评审：只写 reviews/ 下的报告")
    run.add_argument("--type", required=True, choices=review_schema.TYPE_CHOICES)
    locator = run.add_mutually_exclusive_group(required=True)
    locator.add_argument("--artifact", default="", help="制品路径；code 为 --root 下的任务清单")
    locator.add_argument("--task", help="仅 type=code：用 DRW-xxxx/Txx 定位同一清单")
    run.add_argument("--report", default="", help="报告文件（必须落在 <root>/reviews/）")
    run.add_argument("--prior-review", help="仅 type=code：显式指定同任务上一轮报告")
    run.add_argument("--dispatch-id", help="调用方注入的派发 ID（与自审轮次一起传入）")
    run.add_argument("--self-review-round", type=int, help="调用方注入的本次自审轮次（从 1 开始）")

    check = sub.add_parser("check", parents=[common],
                           help="校验评审记录或单文件 @2 JSON 报告")
    check.add_argument("--type", choices=review_schema.TYPE_CHOICES)
    selection = check.add_mutually_exclusive_group()
    selection.add_argument("report_path", nargs="?", help="<root>/reviews/ 下的 @2 JSON 报告，可省略 .json")
    selection.add_argument("--report", default="", help="显式报告路径（兼容旧运行报告）")
    check.add_argument("--blast", action="store_true", help="核对未声明改动的 break finding 覆盖")
    check.add_argument("--view", action="store_true", help="校验成功后将派生 Markdown 输出到 stdout，不写盘")

    status = sub.add_parser("status", parents=[common], help="只读状态汇总")
    status.add_argument("--type", default="", choices=("",) + review_schema.TYPES)

    request = sub.add_parser("request", parents=[common],
                             help="督导申请一轮评审（落 review.requested）")
    request.add_argument("--type", required=True, choices=review_schema.TYPE_CHOICES)
    request.add_argument("--artifact", required=True, help="仓库相对 POSIX 路径")
    request.add_argument("--review-id", default="", help="评审标识；缺省取制品 stem")
    request.add_argument("--dispatch-id", default="", help="派工标识")
    request.add_argument("--rubric", default=RUBRIC, help="rubric 版本")

    sub.add_parser("tick", parents=[common], help="按退避到期重试（落 review.requested）")

    argue = sub.add_parser("argue", parents=[common],
                           help="worker 经 argue 入口申请（落 finding.disputed）")
    argue.add_argument("--fid", required=True, help="finding 的稳定 id")
    argue.add_argument("--reason", required=True, help="反证：为什么这条不成立/不该这个级别")
    argue.add_argument("--review-id", default="", help="评审标识；决定反证文件的目录")

    waive = sub.add_parser("waive", parents=[common],
                           help="督导按 operator 授权落豁免（落 review.waived）")
    waive.add_argument("--type", required=True, choices=review_schema.TYPES)
    waive.add_argument("--artifact-id", required=True, help="被豁免对象的 id")
    waive.add_argument("--revision", required=True, type=int, help="被豁免版本（≥1）")
    waive.add_argument("--expires-at", required=True, help="到期（ISO-8601 带时区）")
    waive.add_argument("--authorization", required=True,
                       help="operator 授权来源，形如 operator@<时点或决定号>:<理由>")
    waive.add_argument("--reason", required=True, help="豁免理由")
    return parser


# --------------------------------------------------------------------------- #
# 共用校验：type / actor / root / artifact / 报告目标
# --------------------------------------------------------------------------- #


def artifact_bytes(value: str) -> bytes:
    """``--artifact`` 的解析基是**当前工作目录**，不是 ``--root``。

    签名刻意不接收 root：同一条命令换 root 只换被读的树，不换被评的字节。
    """
    return Path(value).read_bytes()


def artifact_digest(value: str) -> str:
    """被评字节的 sha256；同样不接收 root。"""
    return hashlib.sha256(artifact_bytes(value)).hexdigest()


def check_artifact(value: str) -> list[dict[str, str]]:
    """仓库相对 POSIX 路径；盘符、绝对路径、反斜杠与 ``..`` 一律拒。"""
    if not isinstance(value, str) or not value.strip():
        return [review_schema.finding(
            "E_FIELD_MISSING", "/artifact",
            "缺 --artifact：必须是仓库相对 POSIX 路径（如 drawings/DRW-0001.md）",
        )]
    if "\\" in value or ":" in value or Path(value).is_absolute():
        return [review_schema.finding(
            "E_CMD_NOT_PORTABLE", "/artifact",
            f"--artifact={value!r} 不是仓库相对 POSIX 路径：去掉盘符/绝对路径/反斜杠",
        )]
    if any(part in ("", ".", "..") for part in value.split("/")):
        return [review_schema.finding(
            "E_CMD_NOT_PORTABLE", "/artifact",
            f"--artifact={value!r} 含空段/./..：路径口径必须是仓库相对 POSIX 路径",
        )]
    return []


def _check_root(root: str) -> list[dict[str, str]]:
    if not isinstance(root, str) or not root.strip():
        return [review_schema.finding("E_FIELD_MISSING", "/root", "缺 --root（缺省是 .）")]
    if not Path(root).is_dir():
        return [review_schema.finding(
            "E_FIELD_MISSING", "/root",
            f"--root={root!r} 不是目录：配置/账本/报告的唯一读取基必须存在",
        )]
    return []


def report_path(root: str, artifact: str, requested: str = "", suffix: str = "") -> Path:
    """报告文件的唯一推导：``<root>/reviews/<artifact stem>[.<suffix>].report.md``。

    ``root`` 只拼接一次；显式 ``--report`` 相对路径按同一个 ``root`` 解析，
    且必须落在 ``<root>/reviews/`` 内。默认名带内容后缀，避免同一命令的重跑
    用不同内容撞同一文件（no-clobber 发布不允许覆盖）。
    """
    base = Path(root).resolve()
    if requested:
        target = Path(requested)
        return target if target.is_absolute() else base / target
    marker = f".{suffix}" if suffix else ""
    return base / REPORT_DIR / f"{Path(artifact).stem}{marker}.report.md"


def _within(child: Path, parent: Path) -> bool:
    try:
        child.relative_to(parent)
        return True
    except ValueError:
        return False


def _is_reparse_link(path: Path) -> bool:
    """符号链接 / Windows junction / 其它 reparse point：写入边界一律不跟随。"""
    try:
        if path.is_symlink():
            return True
    except OSError:
        return True
    if os.name != "nt":
        return False
    try:
        attributes = path.lstat().st_file_attributes
    except (OSError, AttributeError):
        return False
    return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _dir_identity(path: Path) -> tuple[int, int] | None:
    """目录的 ``(st_dev, st_ino)``；写入前后比较，检测父目录被换掉。"""
    try:
        info = path.stat(follow_symlinks=False)
    except OSError:
        return None
    return (info.st_dev, info.st_ino)


def _dir_changed(path: Path, identity: tuple[int, int] | None) -> bool:
    return identity is None or _dir_identity(path) != identity


def _bind_directory(path: Path) -> tuple[tuple[int, int] | None, str]:
    """把写入绑定到一个**已验真实目录**；返回 ``(identity, problem)``。

    绑定动作本身不可被链接重定向：先 ``lstat`` 拒 reparse，再要求 ``S_ISDIR``，
    再复查一次 identity。调用方在发布前/后继续用 :func:`_dir_changed` 比较。
    """
    if _is_reparse_link(path):
        return None, f"{path} 是符号链接/junction：目录绑定拒绝"
    try:
        info = path.stat(follow_symlinks=False)
    except OSError as exc:
        return None, f"{path} 无法 stat：{exc}"
    if not stat.S_ISDIR(info.st_mode):
        return None, f"{path} 不是目录"
    identity = (info.st_dev, info.st_ino)
    if _is_reparse_link(path):
        return None, f"{path} 在绑定期间变成符号链接/junction"
    if _dir_changed(path, identity):
        return None, f"{path} 在绑定期间被替换"
    return identity, ""


def reviews_container(root: str) -> Path:
    """``<root>/reviews`` 的**真实**容器；调用方不得再用未解析的路径判边界。"""
    return Path(root).resolve() / REPORT_DIR


def check_reviews_container(root: str) -> list[dict[str, str]]:
    """``reviews/`` 必须是 root 内的真实目录；链接/junction 直接拒（c3 的只读边界）。"""
    container = reviews_container(root)
    if not container.exists():
        return []
    if _is_reparse_link(container):
        return [review_schema.finding(
            "E_CAPABILITY", f"/{REPORT_DIR}",
            f"{REPORT_DIR}/ 是符号链接/junction：报告容器不得指向制品、账本或 root 外",
        )]
    if not container.is_dir():
        return [review_schema.finding(
            "E_CAPABILITY", f"/{REPORT_DIR}",
            f"{REPORT_DIR}/ 必须是目录（实际是文件或其它类型）",
        )]
    try:
        if container.resolve() != container:
            return [review_schema.finding(
                "E_CAPABILITY", f"/{REPORT_DIR}",
                f"{REPORT_DIR}/ 解析后不在 <root>/{REPORT_DIR}/：报告容器不得逃逸",
            )]
    except OSError as exc:
        return [review_schema.finding(
            "E_CAPABILITY", f"/{REPORT_DIR}", f"{REPORT_DIR}/ 无法解析：{exc}",
        )]
    return []


def check_path_links(root: str, target: Path) -> list[dict[str, str]]:
    """目标自身与 ``reviews/`` 到目标父目录的每一段都不得是链接/junction。"""
    container = reviews_container(root)
    if _is_reparse_link(target):
        return [review_schema.finding(
            "E_CAPABILITY", "/path",
            f"写入目标 {target} 是符号链接/junction：不得借链接写回制品或账本",
        )]
    if not _within(target, container):
        return []
    current = container
    for part in target.relative_to(container).parts[:-1]:
        current = current / part
        if current.exists() and _is_reparse_link(current):
            return [review_schema.finding(
                "E_CAPABILITY", "/path",
                f"写入路径上的 {current} 是符号链接/junction：报告不得逃逸 {REPORT_DIR}/",
            )]
    return []


def check_report_target(root: str, artifact: str, requested: str = "") -> list[dict[str, str]]:
    """只读证据：报告只能落在 ``<root>/reviews/``；写制品或账本一律拒。

    写权限本身归 :func:`review_schema.check_write_target`（能力表一处判定）；
    这里补“报告路径”的容器约束、链接逃逸与制品同文件（含硬链接）检查。
    """
    problems = check_reviews_container(root)
    if problems:
        return problems
    target = report_path(root, artifact, requested)
    try:
        resolved = target.resolve()
    except OSError as exc:
        return [review_schema.finding("E_CAPABILITY", "/report", f"报告路径无法解析：{exc}")]
    artifact_path = Path(artifact)
    artifact_target = (artifact_path if artifact_path.is_absolute()
                       else Path.cwd() / artifact_path).resolve()
    ledger_target = (Path(root).resolve() / "ledger").resolve()
    container = reviews_container(root)
    if resolved == artifact_target:
        return review_schema.check_write_target("run", "artifact") + [review_schema.finding(
            "E_CAPABILITY", "/report",
            f"报告不得指向被评制品 {artifact!r}：评审者只读，只写 "
            f"{REPORT_DIR}/ 下的报告文件",
        )]
    if _within(resolved, ledger_target):
        return review_schema.check_write_target("run", "ledger")
    if not _within(resolved, container):
        return [review_schema.finding(
            "E_CAPABILITY", "/report",
            f"报告只能写 <root>/{REPORT_DIR}/ 下的文件，实际目标 {resolved}",
        )]
    if resolved.parent != container:
        return [review_schema.finding(
            "E_CAPABILITY", "/report",
            f"报告必须是 <root>/{REPORT_DIR}/ 的直接子文件（不得写子目录）：{resolved}",
        )]
    problems = check_path_links(root, target)
    if problems:
        return problems
    if resolved.exists():
        try:
            if os.path.samefile(resolved, artifact_target):
                return review_schema.check_write_target("run", "artifact") + [
                    review_schema.finding(
                        "E_CAPABILITY", "/report",
                        "报告路径与制品是同一个文件（硬链接）：评审不得改制品",
                    )
                ]
            if resolved.stat().st_nlink > 1:
                return [review_schema.finding(
                    "E_CAPABILITY", "/report",
                    f"报告目标 {resolved} 已有多个硬链接：不得借共享 inode "
                    "覆盖其它制品或账本",
                )]
        except OSError as exc:
            return [review_schema.finding(
                "E_CAPABILITY", "/report", f"报告目标无法做链接检查：{exc}",
            )]
    return []


def _check_actor(name: str, args: argparse.Namespace) -> tuple[str, list[dict[str, str]]]:
    actor = review_schema.actor_for(name, args.actor)
    return actor, review_schema.check_capability(name, actor)


def _common(name: str, args: argparse.Namespace) -> tuple[list[dict[str, str]], str]:
    """name/type/actor 的共用判定；返回 ``(findings, actor)``。"""
    findings = list(review_schema.check_type(getattr(args, "type", ""))) \
        if hasattr(args, "type") and args.type else []
    actor, actor_findings = _check_actor(name, args)
    findings.extend(actor_findings)
    if any(item["code"] == "E_CAPABILITY" for item in actor_findings):
        # REQ-03：被拒的发起动作本身要留痕；复用账本既有的 capability.denied 审计。
        _audit_capability_denial(name, args, actor)
    return findings, actor


def _audit_capability_denial(name: str, args: argparse.Namespace, actor: str) -> None:
    """把越权的事件申请写进既有 ``capability.denied`` 审计；尽力而为，不掩盖原拒绝。"""
    event = review_schema.ledger_event(name)
    if event is None:
        return
    try:
        root = getattr(args, "root", ".")
        if not _ledger_exists(root):
            return
        identity = (
            str(getattr(args, "review_id", "") or "")
            or str(getattr(args, "artifact_id", "") or "")
            or Path(str(getattr(args, "artifact", "") or "review")).stem
            or "review"
        )
        _ledger(root)._record_denial(  # noqa: SLF001 - 复用账本唯一审计入口
            event,
            {"role": actor, "id": "codist.review"},
            {"kind": "review", "id": identity},
            "role not allowed: review capability table（REQ-03）",
        )
    except Exception:  # noqa: BLE001 - 存在性检查/审计写入失败都不得掩盖原始拒绝
        return


# --------------------------------------------------------------------------- #
# 惰性导入 review_channel（DRW-0019/T02 的消费合同）
# --------------------------------------------------------------------------- #


def _interface_problem(module: Any, name: str) -> list[dict[str, str]]:
    function = getattr(module, name, None) if module is not None else None
    if callable(function):
        return []
    missing = "codist.review_channel" if module is None else f"review_channel.{name}"
    return [review_schema.finding(
        "E_FIELD_MISSING", f"/channel/{name}",
        f"缺接口 {missing}：run/tick 的通道判定属 review_channel（DRW-0019/T02），"
        f"合同是 {CHANNEL_SIGNATURES[name]}；模块/函数缺失时退 2，不静默放行",
    )]


def _load_channel() -> tuple[Any, list[dict[str, str]]]:
    try:
        module = importlib.import_module("codist.review_channel")
    except ImportError as exc:
        return None, [review_schema.finding(
            "E_FIELD_MISSING", "/channel",
            f"缺接口 codist.review_channel（"
            + " / ".join(f"review_channel.{name}" for name in _CHANNEL_NAMES)
            + f"）：{exc}；run/tick 需要 "
            + " / ".join(CHANNEL_SIGNATURES[name] for name in _CHANNEL_NAMES)
            + "（T02 的消费合同，见 receipt）",
        )]
    except Exception as exc:  # noqa: BLE001 - 通道模块自身坏了也是缺接口，不是静默放行
        return None, [review_schema.finding(
            "E_FIELD_MISSING", "/channel",
            f"codist.review_channel 不可用：{type(exc).__name__}: {exc}",
        )]
    return module, []


def _invoke_channel(name: str, **kwargs: Any) -> tuple[dict[str, Any] | None, list[dict[str, str]], int]:
    """调用一个通道接口；返回 ``(result, findings, exit)``，空 findings 才算成功。"""
    module, problems = _load_channel()
    if problems:
        return None, problems, 2
    problems = _interface_problem(module, name)
    if problems:
        return None, problems, 2
    try:
        result = getattr(module, name)(known_codes=KNOWN_REJECT_CODES, **kwargs)
    except TypeError as exc:
        return None, [review_schema.finding(
            "E_FIELD_MISSING", f"/channel/{name}",
            f"review_channel.{name} 签名不符：{exc}；合同是 {CHANNEL_SIGNATURES[name]}",
        )], 2
    except Exception as exc:  # noqa: BLE001 - 接口内部错误是系统故障（3），不是放行
        return None, [review_schema.finding(
            "E_FIELD_MISSING", f"/channel/{name}",
            f"review_channel.{name} 抛了 {type(exc).__name__}: {exc}",
        )], 3
    problems = _check_channel_result(name, result)
    return result, problems, 2 if problems else 0


def _write_problem(name: str, target: str) -> list[dict[str, str]]:
    """能力表判“这个子命令能不能写这种目标”；所有写路径先过这里。"""
    return review_schema.check_write_target(name, target)


def _check_backoff_result(result: dict[str, Any]) -> list[dict[str, str]]:
    """``backoff.payload`` 的严格合同（T02 必须按这个形状返回，tick 才敢落账）。

    - ``due``：数组；每项是**非空** ``review_id`` 字符串，或含非空 ``review_id`` 的对象；
    - ``retry_after``：恰好三段非负整数秒（AC-28 的 15m / 1h / 3h）。
    缺字段/形状不符 → 2 并点名 ``review_channel.backoff.payload.*``，不静默当成 0 条。
    """
    payload = result.get("payload")
    if not isinstance(payload, dict):
        return [review_schema.finding(
            "E_FIELD_MISSING", "/channel/backoff/payload",
            "review_channel.backoff 的 payload 必须是对象（含 due / retry_after）",
        )]
    findings: list[dict[str, str]] = []
    due = payload.get("due")
    if not isinstance(due, list):
        findings.append(review_schema.finding(
            "E_FIELD_MISSING", "/channel/backoff/payload/due",
            "backoff.payload.due 必须是数组（没有到期任务也要返回 []）",
        ))
    else:
        for index, item in enumerate(due):
            identifier = item if isinstance(item, str) else (
                item.get("review_id") if isinstance(item, dict) else None
            )
            if not isinstance(identifier, str) or not identifier.strip():
                findings.append(review_schema.finding(
                    "E_TYPE_MISMATCH", f"/channel/backoff/payload/due/{index}",
                    "due 的每一项必须是非空 review_id 字符串，或含非空 review_id 的对象",
                ))
    retry_after = payload.get("retry_after")
    if (
        not isinstance(retry_after, list)
        or len(retry_after) != 3
        or any(
            not isinstance(value, int) or isinstance(value, bool) or value < 0
            for value in retry_after
        )
    ):
        findings.append(review_schema.finding(
            "E_FIELD_MISSING", "/channel/backoff/payload/retry_after",
            "backoff.payload.retry_after 必须是恰好三段非负整数秒（15m / 1h / 3h）",
        ))
    return findings


def _check_channel_result(name: str, result: Any) -> list[dict[str, str]]:
    """返回结构合同：``{ok: bool, code: str, message: str, payload: dict}``。"""
    if not isinstance(result, dict):
        return [review_schema.finding(
            "E_FIELD_MISSING", f"/channel/{name}",
            f"review_channel.{name} 必须返回 {list(CHANNEL_KEYS)}，实际 {type(result).__name__}",
        )]
    problems: list[dict[str, str]] = []
    missing = [key for key in CHANNEL_KEYS if key not in result]
    if missing:
        problems.append(review_schema.finding(
            "E_FIELD_MISSING", f"/channel/{name}",
            f"review_channel.{name} 的返回缺 {missing}；合同是 {list(CHANNEL_KEYS)}",
        ))
    if "ok" in result and not isinstance(result["ok"], bool):
        problems.append(review_schema.finding(
            "E_TYPE_MISMATCH", f"/channel/{name}/ok", "ok 必须是布尔",
        ))
    for key in ("code", "message"):
        if key in result and not isinstance(result[key], str):
            problems.append(review_schema.finding(
                "E_TYPE_MISMATCH", f"/channel/{name}/{key}", f"{key} 必须是字符串",
            ))
    if "payload" in result and not isinstance(result["payload"], dict):
        problems.append(review_schema.finding(
            "E_TYPE_MISMATCH", f"/channel/{name}/payload", "payload 必须是对象",
        ))
    return problems


def _registered_code_problem(code: Any) -> str:
    """通道返回的拒绝码必须是全仓已登记码，且不能带换行（首行协议）。"""
    if not isinstance(code, str) or not code or "\n" in code or "\r" in code:
        return "code 必须是非空单行字符串"
    if not is_known_reject_code(code):
        return f"code={code!r} 不是已登记的拒绝码（codist.code_registry）"
    return ""


def _channel_refusal(name: str, result: dict[str, Any], *, as_json: bool = False) -> int:
    """``ok=False`` 时把通道的拒绝码原样作为首行输出（W-03/W-04/W-05 的口径）。"""
    code = result.get("code")
    message = result.get("message")
    problems: list[dict[str, str]] = []
    problem = _registered_code_problem(code)
    if problem:
        problems.append(review_schema.finding(
            "E_FIELD_MISSING", f"/channel/{name}/code",
            f"review_channel.{name} 的拒绝结构不成立：{problem}",
        ))
    if not isinstance(message, str) or "\n" in message or "\r" in message:
        problems.append(review_schema.finding(
            "E_FIELD_MISSING", f"/channel/{name}/message",
            f"review_channel.{name} 的 message 必须是单行字符串（首行协议）",
        ))
    if problems:
        return _emit(problems, as_json=as_json)
    print(f"{code}: /channel/{name}: {message}", file=sys.stderr)
    if as_json:
        print(json.dumps(
            [{"code": code, "path": f"/channel/{name}", "message": message}],
            ensure_ascii=False, indent=2, sort_keys=True,
        ))
    return 2


# --------------------------------------------------------------------------- #
# 账本落账（只经 REQ-03 的能力表）
# --------------------------------------------------------------------------- #


def _ledger(root: str):
    from .ledger_store import Ledger

    return Ledger(root)


def _ledger_exists(root: str) -> bool:
    """账本当前段是否存在；**查询失败不能当成“没有账本”**。

    权限/元数据故障返回 ``True``，让真实读写路径暴露错误并按内部故障（3）处理；
    这样存在性检查本身不会抛裸异常、也不会把“查不了”误判成“没有”。
    """
    try:
        return _ledger(root).path.is_file()
    except OSError:
        return True


def _append_event(
    root: str, event: str, review_id: str, payload: dict[str, Any], *, actor: str, at: str
) -> int:
    """按能力表落一条事件；调用方负责先把 ``actor`` 过 review_schema。"""
    appended = _ledger(root).append(
        event,
        {"role": actor, "id": "codist.review"},
        {"kind": "review", "id": review_id, "rev": 1},
        payload,
        at=at or None,
    )
    return int(appended["seq"])


def _ledger_refusal(exc: Exception, *, as_json: bool = False) -> int:
    """只有既有的账本/封套拒绝错误才映射 2/4；其余异常一律内部故障（3）。"""
    from .ledger_core import EnvelopeError, LedgerError

    detail = getattr(exc, "detail", "") or str(exc)
    if isinstance(exc, (LedgerError, EnvelopeError)):
        code = getattr(exc, "code", "")
        if is_known_reject_code(code):
            print(f"{code}: /ledger: {detail}", file=sys.stderr)
            if as_json:
                print(json.dumps(
                    [{"code": code, "path": "/ledger", "message": detail}],
                    ensure_ascii=False, indent=2, sort_keys=True,
                ))
            return 4 if code == "E_LEDGER_BUSY" else 2
    return _internal(
        f"账本写入失败（非账本拒绝，{type(exc).__name__}）：{detail}", as_json=as_json,
    )


def _requested_payload(
    review_id: str, *, source: str, artifact: str = "", type: str = "",
    dispatch_id: str = "", rubric: str = RUBRIC,
) -> dict[str, Any]:
    """``review.requested`` 的形状（``ledger_shapes`` 的六个必填面）。"""
    package: dict[str, Any] = {"source": source}
    checklist: dict[str, Any] = {"source": source}
    if artifact:
        package["artifact"] = artifact
    if type:
        package["type"] = type
        checklist["type"] = type
    return {
        "review_id": review_id,
        "dispatch_id": dispatch_id,
        "package": package,
        "channels": ["auto"],
        "rubric": rubric,
        "checklist": checklist,
    }


# --------------------------------------------------------------------------- #
# 七个子命令
# --------------------------------------------------------------------------- #


def command_run(args: argparse.Namespace) -> int:
    try:
        return run(args, dispatch_id=args.dispatch_id, self_review_round=args.self_review_round)
    except review_lenses.LensError as exc:
        return _emit([{"code": exc.code, "severity": "block", "path": exc.path, "message": exc.detail}], as_json=args.json)
    except code_bundle.BundleError as exc:
        return _emit([review_report.evidence_finding(exc)], as_json=args.json)
    except review_model.AxisError as exc:
        return _emit([review_schema.finding(exc.code, exc.path, exc.detail)], as_json=args.json)
    except agents_config.ConfigError as exc:
        if exc.code == "E_INTERNAL":
            return _internal(exc.message, as_json=args.json)
        return _emit([review_schema.finding(exc.code, exc.path, exc.message)], as_json=args.json)
    except OSError as exc:
        return _internal(f"无法完成评审文件操作：{exc}", as_json=args.json)


def run(
    args: argparse.Namespace, *, dispatch_id: str | None = None, self_review_round: int | None = None,
) -> int:
    findings, _actor = _common("run", args)
    if getattr(args, "task", None) is not None:
        if args.type != "code":
            return _emit([review_schema.finding("E_FIELD_OUT_OF_RANGE", "/task", "--task requires type=code")], as_json=args.json)
        args = argparse.Namespace(**(vars(args) | {"artifact": code_bundle.task_path(args.task)}))
    protected = str(Path(args.root) / args.artifact) if args.type == "code" else args.artifact
    findings.extend(check_artifact(args.artifact))
    findings.extend(_check_root(args.root))
    findings.extend(_write_problem("run", "report"))
    findings.extend(check_report_target(args.root, protected, args.report))
    if not findings:
        findings.extend(review_report.jsonl_findings(Path(args.root).resolve()))
        if args.report and Path(args.report).suffix != ".json":
            findings.append(review_schema.finding("E_FIELD_OUT_OF_RANGE", "/report", "新报告必须使用 .json 后缀"))
    if findings:
        return _emit(findings, as_json=args.json)

    if (dispatch_id is not None or self_review_round is not None) and (not isinstance(dispatch_id, str) or not dispatch_id.strip() or self_review_round is None):
        raise agents_config.ConfigError("E_FIELD_MISSING", "/self_review_round", "dispatch ID and self-review round are required together")
    if self_review_round is not None and (type(self_review_round) is not int or self_review_round < 1):
        raise agents_config.ConfigError("E_FIELD_OUT_OF_RANGE", "/self_review_round", "expected a positive round")
    bundle, rules = None, []
    try:
        if args.type == "code":
            bundle, binding = code_bundle.verify_bundle(args.root, args.artifact)
            digest, size = binding.sha256, binding.bytes_len
            rules = review_lenses.preflight(bundle.code_facts, _load_json(Path(args.root) / "arch" / "discipline.json")[0])
        else:
            data = artifact_bytes(args.artifact)
            digest, size = hashlib.sha256(data).hexdigest(), len(data)
    except OSError as exc:
        return _emit([review_schema.finding("E_FIELD_MISSING", "/artifact", f"读不到 --artifact={args.artifact!r}：{exc}")], as_json=args.json)

    config = agents_config.resolve(args.root, include_legacy=bundle is not None) if bundle or dispatch_id else None
    events = review_model._events(args.root) if bundle else ()
    round_number, dispatch = review_lenses.round_context(events, bundle.task, args.artifact, dispatch_id) if bundle else (1, "")
    if config and (round_number if bundle else self_review_round) > config.max_self_review_rounds:
        raise agents_config.ConfigError("E_FIELD_OUT_OF_RANGE", "/self_review_round", f"max_rounds_reached: configured limit is {config.max_self_review_rounds}")
    container = reviews_container(args.root)
    container.mkdir(exist_ok=True)
    identity, problem = _bind_directory(container)
    if identity is None:
        raise review_lenses.LensError("E_CAPABILITY", "/publish", problem)
    review_report.probe_publication(container, review_channel.rename_no_clobber)
    channel = {}
    phases = (("reuse", "probe") if review_channel.legacy_config_present(args.root) else ("probe",)) if args.type == "code" else ("probe", "reuse")
    for phase in phases:
        if phase == "reuse" and args.type != "code" and review_channel.legacy_config_present(args.root):
            data, _, read_problem = review_channel._read_json(Path(args.root) / review_channel.CONFIG_NAME)
            if read_problem: return _channel_refusal(phase, review_channel._refuse(*read_problem), as_json=args.json)
            if strict_findings := review_channel.config_findings(data): return _channel_refusal(phase, review_channel._findings_refusal(strict_findings), as_json=args.json)
        result, problems, code = _invoke_channel(phase, root=args.root, type=args.type, artifact=args.artifact, artifact_hash=digest)
        if problems:
            return _emit(problems, as_json=args.json) if code == 2 else _internal("; ".join(item["message"] for item in problems), as_json=args.json)
        assert result is not None
        if not result["ok"]: return _channel_refusal(phase, result, as_json=args.json)
        channel[phase] = result.get("payload") or {}

    if args.type == "code" and "reuse" in channel and any(channel["probe"].get(key) != channel["reuse"].get(key)
                                                          for key in ("config_sha256", "probe_sha256")):
        return _emit([review_schema.finding("E_FIELD_OUT_OF_RANGE", "/channel",
                                            "legacy review configuration changed during preflight")], as_json=args.json)

    # 报告正文先算出来（默认文件名带内容后缀），再对真实目标做写前复检。
    document, problems, evidence = _run_report(args, digest, channel, size, bundle, rules, (round_number, dispatch, config, events))
    if problems:
        return _emit(problems, as_json=args.json)
    canonical = review_schema.serialize_report(document)
    suffix = hashlib.sha256(canonical).hexdigest()[:12]
    target = report_path(args.root, args.artifact, args.report or f"{REPORT_DIR}/RV-{args.type}-{suffix}.json")
    if problems := check_report_target(args.root, protected, args.report or f"{REPORT_DIR}/{target.name}"):
        return _emit(problems, as_json=args.json)
    if target.parent.resolve() != container:
        return _emit([review_schema.finding("E_CAPABILITY", "/report", "报告必须是 <root>/reviews/ 的直接子文件；子目录会被拒绝")], as_json=args.json)
    relative = target.relative_to(container.parent).as_posix()
    if bundle:
        document["input"]["run_report"] = relative
        candidate, _, _, _ = review_lenses.pins(document)
        problems, canonical = review_report.validate_document(document)
        if problems:
            return _emit(problems, as_json=args.json)
    files = evidence | ({candidate: canonical} if bundle else {}) | {relative: canonical}
    review_channel.publish_run_files(container.parent, candidate if bundle else None, _run_path,
                                     lambda: _publish_run_batch(container.parent, files, relative, identity))
    payload = {
        "type": args.type, "artifact": args.artifact, "sha256": digest,
        "report": target.relative_to(container).as_posix(), "channel": channel,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(
            f"review run: type={args.type} artifact={args.artifact} "
            f"sha256={digest} report={payload['report']}"
        )
    return 0


def _publish_run_batch(root, files, report, report_identity):
    """Roll back owned evidence only while no formal report has been committed."""
    if (target := _run_path(root, report)).exists() and not _same_bytes(target, files[report]):
        raise review_lenses.LensError("E_CAPABILITY", "/publish", f"不得覆盖既有文件：{report}")
    created = []
    try:
        for relative in [path for path in files if path != report] + [report]:
            _publish_run_file(root, relative, files[relative], created,
                              parent_identity=report_identity if relative == report else None)
        review_report.verify_publication(root, report, files)
    except BaseException as exc:
        if created and created[-1][0] == report:
            if isinstance(exc, (OSError, review_lenses.LensError)):
                raise review_lenses.LensError("E_CAPABILITY", "/publish", f"正式报告已提交，不撤回；发布自检不一致：{exc}") from exc
            raise
        for path, identity in reversed(created):
            try:
                if (target := _owned_run_file(root, path, identity, files[path])) is not None:
                    target.unlink()
            except OSError:
                continue
        raise


def _owned_run_file(root, relative, identity, data):
    try:
        path = _run_path(root, relative)
        if os.path.samestat(identity, path.stat(follow_symlinks=False)) and path.read_bytes() == data:
            return path
    except (OSError, review_lenses.LensError):
        pass
    return None


def _publish_run_file(root: Path, relative: str, data: bytes, created: list[tuple[str, os.stat_result]], *, parent_identity=None) -> None:
    target = _run_path(root, relative)
    target.parent.mkdir(parents=True, exist_ok=True)
    identity, problem = _bind_directory(target.parent)
    if parent_identity is not None and identity != parent_identity:
        raise review_lenses.LensError("E_CAPABILITY", relative, problem or "发布前 reviews/ 目录已被替换")
    if identity is None or (target.exists() and target.stat().st_nlink > 1):
        raise review_lenses.LensError("E_CAPABILITY", relative, problem or "报告目标已有多个硬链接")
    with tempfile.TemporaryDirectory(prefix=".publish-", dir=target.parent) as stage:
        pending = Path(stage) / "record"
        with pending.open("wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
            owned = os.fstat(handle.fileno())
        if _dir_changed(target.parent, identity) or _run_path(root, relative) != target:
            raise review_lenses.LensError("E_CAPABILITY", relative, "发布前目录标识已变化")
        try:
            created.append((relative, owned))
            review_channel.rename_no_clobber(pending, target)
        except BaseException as exc:
            if not (isinstance(exc, FileExistsError) and _same_bytes(target, data)):
                if created and created[-1][0] == relative and not (target.exists() and os.path.samestat(owned, target.lstat())):
                    created.pop()
                if not isinstance(exc, OSError):
                    raise
                raise review_lenses.LensError("E_CAPABILITY", "/publish", f"发布失败：{relative}：{exc}；不得覆盖既有文件，请核对目标并使用本地卷") from exc
    if _dir_changed(target.parent, identity):
        raise review_lenses.LensError("E_CAPABILITY", relative, "发布后目录标识已变化")


def _run_report(
    args: argparse.Namespace, digest: str, channel: dict[str, Any],
    size: int | None = None, bundle: code_bundle.CodeBundle | None = None, rules: list[str] | None = None, context=(1, "", None),
) -> tuple[dict[str, Any], list[dict[str, str]], dict[str, bytes]]:
    """机器计算三轴；按实际汇总声明 coverage 与独立性。"""
    from . import channel_adapter, drawing_inputs, review_inputs

    try:
        root, (round_number, dispatch, config, *rest) = Path(args.root).resolve(), context
        prior_raw, prior, evidence, old_sources = None, {}, {}, {}
        if bundle:
            scope = review_lenses.run_base(args.artifact, dispatch)
            prior_arg = getattr(args, "prior_review", None)
            if prior_arg and prior_arg.startswith("reviews/"):
                prior_path = review_lenses.prior_path(prior_arg, scope, 2)
                prior_raw, prior_document, prior_answer, prior = review_report.prior_receipt(root, prior_path, path_for=_run_path)
                prior_candidate, _, previous, prior_verdict = review_lenses.pins(prior_document)
                review_report.verify_run_evidence(root, prior_document, prior_candidate, prior_answer, previous, path_for=_run_path)
                next_round = prior_verdict["round"] + 1
                completed = review_report.latest_completed_round(root, args.artifact, dispatch) if dispatch else 0
                if next_round < round_number or (completed and next_round <= completed):
                    raise review_lenses.LensError(review_lenses.INVALID, "/prior-review", f"前报轮次过旧（round={prior_verdict['round']}，当前至少应为第 {max(round_number, completed + 1)} 轮）")
                round_number = next_round
                if config and round_number > config.max_self_review_rounds:
                    raise agents_config.ConfigError("E_FIELD_OUT_OF_RANGE", "/self_review_round", f"max_rounds_reached: configured limit is {config.max_self_review_rounds}")
            else:
                prior_path = review_lenses.prior_path(prior_arg, scope, round_number)
                if prior_path is None and (round_number > 1 or dispatch and review_report.latest_completed_round(root, args.artifact, dispatch)):
                    expected = f"{scope}/{max(1, round_number - 1)}/candidate.json"
                    raise review_lenses.LensError(review_lenses.MISSING, "/prior-review", f"需明确提供前报；请用 --prior-review {expected}")
                elif prior_path is not None:
                    prior_raw, prior_document, prior_answer, prior = review_report.prior_receipt(root, prior_path, path_for=_run_path)
                    prior_candidate, _, previous, _ = review_lenses.pins(prior_document)
                    review_report.verify_run_evidence(root, prior_document, prior_candidate, prior_answer, previous, path_for=_run_path)
            base = f"{scope}/{round_number}"
            if prior_path is not None:
                old_sources = {path: review_lenses.source_bytes(_run_path(root, f"{prior_candidate.rsplit('/', 1)[0]}/sources/{sha}").read_bytes(), sha) for path in bundle.changed if (sha := prior_document["input"]["materials"].get(f"file:{path}"))}
        machine = review_model.axes(args.root, args.type, args.artifact, prior_report={"report_sha256": prior["report_sha256"], "round": round_number} if prior else None)
        if bundle:
            sources = {item.path: review_lenses.source_bytes(_run_path(root, item.path).read_bytes(), item.sha256) for item in bundle.files if item.path in bundle.changed}
            lenses = review_lenses.ReviewLenses(rules=rules, code_facts=bundle.code_facts, changed=bundle.changed, declared=bundle.declared, diff_hash=bundle.diff_hash, sources=sources, old_sources=old_sources,
                diff=review_lenses.source_bytes(_run_path(root, bundle.code_facts["diff_path"]).read_bytes(), bundle.diff_hash).decode("utf-8"), task=bundle.task, artifact=args.artifact, round_number=round_number, dispatch=dispatch, prior_raw=prior_raw, prior_sha=prior.get("report_sha256", ""), traces=review_lenses.trace_scope(drawing := drawing_inputs.read_repo_drawing(root, bundle.drawing_id), bundle.task_id))
            raw, proof = review_channel.review_once(config.review["code"], channel["probe"], lambda path: review_report.code_prompt(lenses.prompt(path)), channel_adapter.execute, channel_adapter.ExecRequest)
            verdict = {**lenses.evaluate(review_lenses.answer_object(raw)), "channel": proof}
            evidence = {**{f"{base}/sources/{review_lenses.digest(data)}": data for data in sources.values()}, f"{base}/code-bundle.json": bundle.to_bytes(), f"{base}/{review_lenses.ANSWER_FILE}": raw}
        size = len(artifact_bytes(args.artifact)) if size is None else size
    except (OSError, UnicodeError) as exc:
        return {}, [review_schema.finding("E_FIELD_MISSING", "/artifact", str(exc))], {}
    coverage = review_schema.coverage_from_lenses(verdict, task_id=bundle.task, anchors=review_inputs.trace_anchors(root, lenses.context["traces"], drawing)) if bundle else {field: [] for field in review_schema.COVERAGE_FIELDS}
    independent, note = review_schema.independence_from_proof(proof if bundle else None, review_schema.worker_channel_from_context(rest[0] if rest else (), bundle.code_facts, dispatch_id=dispatch, task_id=bundle.task) if bundle else None)
    document: dict[str, Any] = {
        "schema": review_schema.SCHEMA,
        "type": args.type,
        "mode": machine["mode"],
        "stage": machine["stage"],
        "input": {
            "artifact": {
                "kind": machine["kind"],
                "id": bundle.task if bundle else machine["artifact_id"],
                "rev": machine["revision"],
                "label": args.artifact,
                "sha256": digest,
                "bytes_len": size,
                "path": args.artifact,
            },
            "pins": [],
            "rubric": RUBRIC,
            "materials": bundle.materials() if bundle else {
                "channel": hashlib.sha256(review_schema.canonical_bytes(channel)).hexdigest(),
            },
            **({"lens_answer": review_lenses.receipt(f"{base}/{review_lenses.ANSWER_FILE}", raw)} if bundle else {}),
            **({"prior": prior} if prior else {}),
        },
        "coverage": coverage,
        "findings": verdict["answer"]["findings"] if bundle else [],
        "rubric": {"run_channel": channel, **({"lenses": verdict} if bundle else {})},
        "exits": [],
        "conclusion": (conclusion := review_schema.conclusion_from_findings(verdict["answer"]["findings"]) if bundle else "pass-with-notes"),
        "reviewer": {
            "by": "codist.review",
            "role": "reviewer",
            "independence_declared": independent,
            **({"channel": proof} if bundle else {}),
        },
        "at": args.at or review_schema.AT_UNSPECIFIED,
        "brief": review_schema.run_brief(args.type, machine["mode"], machine["stage"], has_lenses=bool(bundle), coverage=coverage, independent=independent, independence_note=note, at=args.at or review_schema.AT_UNSPECIFIED, conclusion=conclusion),
    }
    problems, _ = review_report.validate_document(document)
    if bundle and not problems:
        code_bundle.verify_bundle(root, args.artifact, expected=(args.artifact, digest, size))
    return document, problems, evidence


def command_check(args: argparse.Namespace) -> int:
    findings, _actor = _common("check", args)
    findings.extend(_check_root(args.root))
    root = Path(args.root).resolve()
    requested = review_report.json_request(args.report_path, args.report)
    path = report_path(args.root, "", requested) if requested else None
    findings.extend(check_report_target(args.root, "", args.report) if args.report and not requested else check_reviews_container(args.root))
    if not findings:
        findings.extend(review_report.jsonl_findings(root))
    if findings:
        return _emit(findings, as_json=args.json)
    if requested:
        report, findings = review_report.ReviewReport.load(root, path, expected_type=args.type, blast=args.blast, path_for=_run_path)
        if report:
            args.type = report.document["type"]
            if args.view:
                sys.stdout.write(report.markdown().decode("utf-8"))
                return 0
    elif args.blast or args.view or not args.type:
        findings = [review_schema.finding("E_FIELD_MISSING", "/argv", "指定 @2 JSON 报告路径，或用 --type 扫描记录")]
    else:
        findings = _record_findings(root, args.type)
        if not args.report:
            findings.extend(review_report.scan(root, args.type, path_for=_run_path))
        findings.extend(_report_findings(root, args.type, report_path(args.root, "", args.report) if args.report else None))
    if findings:
        return _emit(findings, as_json=args.json)
    payload = {"type": args.type, "root": args.root, "records": "ok"}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(f"review check: type={args.type} root={args.root} records=ok")
    return 0


#: ``*.report.md`` 里有 @2 围栏但机器面不是合法 JSON 对象时的哨兵。
_BAD_MACHINE = object()


def _machine_document(text: str) -> object | None:
    """取 ``review run`` 写的 ``codist/review@2`` 围栏机器面。

    返回 ``dict``（解析成功）、:data:`_BAD_MACHINE`（有围栏但内容不是 JSON 对象）、
    ``None``（没有 @2 机器面：人写的报告或旧格式，不归本入口判）。
    """
    marker = "```" + review_schema.SCHEMA
    start = text.find(marker)
    if start < 0:
        return None
    start += len(marker)
    end = text.find("\n```", start)
    if end < 0:
        return _BAD_MACHINE
    try:
        document = json.loads(text[start:end].strip())
    except ValueError:
        return _BAD_MACHINE
    return document if isinstance(document, dict) else _BAD_MACHINE


def _report_findings(root: Path, artifact_type: str, requested: Path | None = None) -> list[dict[str, str]]:
    """``review check`` 也校验真实 ``*.report.md`` 的 ``@2`` 机器面。

    AC-152/c2 要求五个合法 type 都进入检查、缺轴/缺 coverage/缺 pins 一样拒；
    只校验占位/记录 JSON 会漏掉 ``review run`` 落盘的报告。这里读取 run 的产物
    （``<root>/reviews/*.report.md`` 的第二段围栏），按同一份 ``validate_report``
    逐字段判；没有 @2 围栏的人写报告不在此列（它们不是 run 的产物）。
    """
    findings: list[dict[str, str]] = []
    directory = root / REPORT_DIR
    for path in [requested] if requested is not None else sorted(directory.glob("*.report.md")):
        try:
            text = _run_path(root, path.relative_to(root).as_posix()).read_text(encoding="utf-8")
        except (OSError, ValueError) as exc:
            findings.append(review_schema.finding(
                "E_TYPE_MISMATCH", path.as_posix(),
                f"{path.name} 读不了（{type(exc).__name__}: {exc}）：@2 机器面无从核对",
            ))
            continue
        machine = _machine_document(text) if path.parent == directory else review_lenses.json_object(text)
        if machine is None:
            if requested is not None:
                findings.append(review_schema.finding(review_lenses.INVALID, path.as_posix(), "指定文件缺少评审机器面"))
            continue
        if machine is _BAD_MACHINE:
            findings.append(review_schema.finding(
                "E_TYPE_MISMATCH", path.as_posix(),
                f"{path.name} 的 codist/review@2 机器面不是合法 JSON 对象",
            ))
            continue
        assert isinstance(machine, dict)
        declared = machine.get("type")
        # 只有**合法**的其它 type 才按类型过滤；custom / "" / 未知字符串必须交给
        # validate_report 的 check_type 去拒，不能被五类 check 全部跳过洗白。
        if requested is not None and declared != artifact_type:
            findings.append(review_schema.finding(review_lenses.INVALID, path.as_posix(), "指定报告的 type 不匹配"))
            continue
        if path.parent == directory and review_schema.is_supported_type(declared) and declared != artifact_type:
            continue
        problems, _canonical = review_report.validate_document(machine)
        if not problems and declared == "code" and (requested is not None or review_lenses.is_code_run(machine)):
            try:
                candidate, answer, prior, _ = review_lenses.pins(machine)
                declared_path = machine["input"].get("run_report", "")
                if not review_report.report_location(declared_path) or declared_path != path.relative_to(root).as_posix():
                    raise review_lenses.LensError(review_lenses.INVALID, "/input/run_report", "声明报告路径与实参路径不一致")
                if _run_path(root, candidate).read_bytes() != _canonical:
                    raise ValueError("持久化候选与运行记录不一致")
                review_channel.verify_run_channel(text, machine["reviewer"]["channel"])
                review_report.verify_run_evidence(root, machine, candidate, _run_path(root, answer["path"]).read_bytes(), prior, path_for=_run_path, legacy=True)
            except review_lenses.LensError as exc:
                problems = [review_report.evidence_finding(exc)]
            except (OSError, ValueError, KeyError, TypeError) as exc:
                problems = [review_schema.finding(review_lenses.STALE, getattr(exc, "path", "/input"), str(exc))]
        findings.extend(_relocate(problems, path))
    return findings


def _record_findings(root: Path, artifact_type: str) -> list[dict[str, str]]:
    """只校验与 type 有关的占位/记录形状；结论是否可放行归注册门（T02/T12）。"""
    from . import review_placeholder

    findings: list[dict[str, str]] = []
    directory = root / REPORT_DIR
    for path in sorted(directory.glob("*.placeholder.json")):
        data, error = _load_json(path)
        if error:
            findings.append(review_schema.finding(
                "E_PLACEHOLDER_SHAPE", path.as_posix(),
                f"{path.name} 不是合法 JSON 对象：{error}",
            ))
            continue
        assert data is not None
        artifact = data.get("artifact") if isinstance(data.get("artifact"), dict) else {}
        if artifact.get("kind") != artifact_type:
            continue
        findings.extend(_relocate(review_placeholder.validate_placeholder(data), path))
    for path in sorted(directory.glob("*.review.json")):
        data, error = _load_json(path)
        if error:
            findings.append(review_schema.finding(
                "E_TYPE_MISMATCH", path.as_posix(),
                f"{path.name} 不是合法 JSON 对象：{error}",
            ))
            continue
        assert data is not None
        if data.get("schema") == review_schema.SCHEMA:
            # @2 记录：按同一份报告契约逐字段校验；只有合法且不同的 type 才过滤。
            declared = data.get("type")
            if review_schema.is_supported_type(declared) and declared != artifact_type:
                continue
            _, problems = review_report.ReviewReport.load(root, path, expected_type=artifact_type, path_for=_run_path)
            findings.extend(_relocate(problems, path))
            continue
        artifact = data.get("artifact")
        if not isinstance(artifact, dict):
            findings.append(review_schema.finding(
                "E_TYPE_MISMATCH", path.as_posix(),
                f"{path.name} 缺 artifact{{kind,id,rev,hash}}",
            ))
            continue
        if artifact.get("kind") != artifact_type:
            continue
        if not isinstance(artifact.get("id"), str) or not artifact.get("id", "").strip():
            findings.append(review_schema.finding(
                "E_TYPE_MISMATCH", path.as_posix(), f"{path.name} 的 artifact.id 必须是非空字符串",
            ))
    return findings


def _load_json(path: Path) -> tuple[dict[str, Any] | None, str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError) as exc:
        return None, f"{type(exc).__name__}: {exc}"
    if not isinstance(data, dict):
        return None, f"顶层是 {type(data).__name__}，不是 JSON 对象"
    return data, ""


def _relocate(findings: list[dict[str, str]], path: Path) -> list[dict[str, str]]:
    return [
        {**item, "severity": item.get("severity", "block"),
         "path": f"{path.as_posix()}{item['path']}", "message": item["message"]}
        for item in findings
    ]


def command_status(args: argparse.Namespace) -> int:
    findings, _actor = _common("status", args)
    findings.extend(_check_root(args.root))
    if findings:
        return _emit(findings, as_json=args.json)
    directory = Path(args.root) / REPORT_DIR
    placeholders = sorted(directory.glob("*.placeholder.json"))
    records = sorted(directory.glob("*.review.json"))
    reports = sorted([*directory.glob("*.report.md"), *directory.glob("RV-*.json")])
    if args.type:
        placeholders = [path for path in placeholders if _file_kind(path) == args.type]
        records = [path for path in records if _file_kind(path) == args.type]
    counts = {
        "type": args.type or "*",
        "placeholders": len(placeholders),
        "reviews": len(records),
        "reports": len(reports),
    }
    if args.json:
        print(json.dumps(counts, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(f"review status: root={args.root}")
        print(
            f"type={counts['type']} placeholders={counts['placeholders']} "
            f"reviews={counts['reviews']} reports={counts['reports']}"
        )
    return 0


def gates(root: str | Path = ".", **kwargs: Any) -> dict[str, Any]:
    """``review#gates`` 的 service 入口：**一行**转交 ``review_checks#gates``。

    命令面不新增子命令/参数（REQ-63 的 390 项能力基线是冻结的），CLI 只保留
    既有七个子命令；三道门的判定与退出码由 ``review_checks#gates`` 一处给出，
    消费者（dispatch / registration / closure）直接 import 它。
    """
    from . import review_checks

    return review_checks.gates(root, **kwargs)


def _file_kind(path: Path) -> str:
    data, error = _load_json(path)
    if error or data is None:
        return ""
    artifact = data.get("artifact")
    return str(artifact.get("kind", "")) if isinstance(artifact, dict) else ""


def command_request(args: argparse.Namespace) -> int:
    findings, actor = _common("request", args)
    findings.extend(check_artifact(args.artifact))
    findings.extend(_check_root(args.root))
    findings.extend(_write_problem("request", "ledger"))
    event = review_schema.ledger_event("request")
    if event is None:
        findings.append(review_schema.finding(
            "E_CAPABILITY", "/capability/request",
            "能力表里 request 没有落账事件：命令面与能力表漂移",
        ))
    if findings:
        return _emit(findings, as_json=args.json)
    review_id = args.review_id.strip() or Path(args.artifact).stem
    payload = _requested_payload(
        review_id, source="request", artifact=args.artifact, type=args.type,
        dispatch_id=args.dispatch_id, rubric=args.rubric,
    )
    return _land(args, event or "", review_id, payload, actor)


def command_tick(args: argparse.Namespace) -> int:
    findings, actor = _common("tick", args)
    findings.extend(_check_root(args.root))
    findings.extend(_write_problem("tick", "ledger"))
    event = review_schema.ledger_event("tick")
    if event is None:
        findings.append(review_schema.finding(
            "E_CAPABILITY", "/capability/tick",
            "能力表里 tick 没有落账事件：命令面与能力表漂移",
        ))
    if findings:
        return _emit(findings, as_json=args.json)
    result, problems, code = _invoke_channel("backoff", root=args.root, at=args.at)
    if problems:
        return _emit(problems, as_json=args.json) if code == 2 else _internal(
            "; ".join(item["message"] for item in problems), as_json=args.json,
        )
    assert result is not None
    if not result["ok"]:
        return _channel_refusal("backoff", result, as_json=args.json)
    problems = _check_backoff_result(result)
    if problems:
        return _emit(problems, as_json=args.json)
    payload = result.get("payload") or {}
    due = payload.get("due") or []
    identifiers = [
        item if isinstance(item, str) else item["review_id"]
        for item in due
    ]
    if identifiers and not _ledger_exists(args.root):
        return _emit([review_schema.finding(
            "E_LEDGER_MISSING", "/ledger",
            f"tick 有 {len(identifiers)} 条到期评审要落 {event}，但 <root> 下没有账本；"
            "不创建账本，也不静默丢任务",
        )], as_json=args.json)
    landed: list[int] = []
    if _ledger_exists(args.root):
        for review_id in identifiers:
            try:
                landed.append(_append_event(
                    args.root, event or "", review_id,
                    _requested_payload(review_id, source="tick"), actor=actor, at=args.at,
                ))
            except Exception as exc:  # noqa: BLE001 - 账本拒绝有自己的码，不吞
                return _ledger_refusal(exc, as_json=args.json)
    output = {
        "root": args.root,
        "due": len(identifiers),
        "landed": landed,
        "ledger": "present" if _ledger_exists(args.root) else "absent",
        "retry_after": payload.get("retry_after", []),
    }
    if args.json:
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(
            f"review tick: root={args.root} due={len(identifiers)} "
            f"landed={len(landed)} ledger={output['ledger']}"
        )
    return 0


def _render_argue(
    fid: str, review_id: str, actor: str, at: str, reason: str
) -> str:
    return (
        f"# argue {fid}\n\n"
        f"- review: {review_id}\n"
        f"- actor: {actor}\n"
        f"- at: {at or 'unspecified'}\n\n"
        f"## 反证\n\n{reason}\n"
    )


def command_argue(args: argparse.Namespace) -> int:
    findings, actor = _common("argue", args)
    findings.extend(_check_root(args.root))
    findings.extend(_write_problem("argue", "ledger"))
    findings.extend(_write_problem("argue", "argue"))
    event = review_schema.ledger_event("argue")
    if event is None:
        findings.append(review_schema.finding(
            "E_CAPABILITY", "/capability/argue",
            "能力表里 argue 没有落账事件：命令面与能力表漂移",
        ))
    # 只有真正省略（空串）才用默认；首尾/全空白是非法输入，必须原样拒。
    review_id = "argue" if args.review_id == "" else args.review_id
    if not args.reason.strip():
        findings.append(review_schema.finding(
            "E_FIELD_MISSING", "/reason",
            "argue 必须带 fid 与反证：只写“我不同意”不算可核的申请（REQ-127）",
        ))
    for label, value in (("fid", args.fid), ("review_id", review_id)):
        problem = _slug_problem(value, label=label)
        if problem:
            findings.append(review_schema.finding(
                "E_FIELD_OUT_OF_RANGE", f"/{label}", problem,
            ))
    # AC-162/c1：已登记的 finding 必须带证据引用；理由里必须出现仓库相对路径式的
    # 引用（例如 ``reviews/RV/argue/f-01.md``）。不新增 CLI 参数：REQ-63 的 390 项
    # 能力基线是冻结的，证据引用写在已经存在的 --reason 里。
    registered = _find_finding(args.root, args.fid) if not findings else None
    evidence = _reason_evidence(args.reason)
    if registered is not None and not evidence:
        findings.append(review_schema.finding(
            "E_FIELD_MISSING", "/reason",
            f"{args.fid} 是已登记的 finding：argue 必须在理由里带证据引用"
            "（仓库相对路径，如 reviews/RV/argue/f-01.md），只写理由不算可核申请"
            "（AC-162/c1）",
        ))
    if registered is not None and str(registered.get("status")) in (
        "closed", "waived",
    ):
        findings.append(review_schema.finding(
            "E_FIELD_OUT_OF_RANGE", "/fid",
            f"{args.fid} 已是 {registered.get('status')}：已清的 finding 不能再 argue",
        ))
    findings.extend(check_reviews_container(args.root))
    if findings:
        return _emit(findings, as_json=args.json)

    container = reviews_container(args.root)
    # 路径与幂等键都用 casefold 后的稳定 slug：大小写/`.` 别名不会撞同一份反证。
    raw_target = (
        container
        / _canonical_slug(review_id)
        / "argue"
        / f"{_canonical_slug(args.fid)}.md"
    )
    problems = check_path_links(args.root, raw_target)
    if problems:
        return _emit(problems, as_json=args.json)
    target = raw_target.resolve()
    if not _within(target, container):
        return _emit([review_schema.finding(
            "E_CAPABILITY", "/path", "argue 的反证文件只能写 <root>/reviews/ 下",
        )], as_json=args.json)
    if not _ledger_exists(args.root):
        return _emit([review_schema.finding(
            "E_LEDGER_MISSING", "/ledger", "argue 必须落在账本里；<root> 下没有账本",
        )], as_json=args.json)
    body = _render_argue(args.fid, review_id, actor, args.at, args.reason)
    pending = target.with_name(f".{target.name}.pending")
    from . import review_debt
    from .ledger_core import EnvelopeError, LedgerBusy, LedgerError

    ledger = _ledger(args.root)
    updated_row: dict[str, Any] | None = None
    try:
        # 事务起点与账本锁/债表锁统一由 review_debt.argue 决定，CLI 不自行取锁。
        for candidate in (raw_target, pending):
            problems = check_path_links(args.root, candidate)
            if problems:
                return _emit(problems, as_json=args.json)
        for candidate in (pending, target):
            if candidate.exists():
                if candidate.is_dir() or _is_reparse_link(candidate):
                    return _emit([review_schema.finding(
                        "E_CAPABILITY", "/path",
                        f"{candidate} 是目录/链接：恢复文件与反证都必须是普通文件",
                    )], as_json=args.json)
        try:
            appended, updated_row = review_debt.argue(
                args.root, fid=args.fid, review_id=review_id, reason=args.reason,
                evidence=evidence, at=args.at or None, ledger=ledger, actor=actor,
                event_type=event or "finding.disputed", require_row=False,
                match_review=True,
            )
        except review_debt.ArguePersistError as exc:
            payload = [{"code": exc.code, "path": "/ledger", "message": str(exc), "state": exc.state, "rolled_back": exc.rolled_back, "pending": exc.pending}]
            print(f"{exc.code}: /ledger: {exc}", file=sys.stderr)
            if args.json:
                print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
            return 3
        except ValueError as exc:
            code, _, detail = str(exc).partition(": ")
            if code == "E_FIELD_OUT_OF_RANGE":
                return _emit([review_schema.finding(code, "/fid", detail)], as_json=args.json)
            if code == "E_FIELD_MISSING":
                return _emit([review_schema.finding(code, "/reason", detail)], as_json=args.json)
            return _internal(f"argue 状态落不进共享表：{exc}", as_json=args.json)
        if updated_row is not None and updated_row.get("status") != "argued":
            return _internal(f"argue 状态未推进为 argued：{updated_row.get('status')}", as_json=args.json)
        recorded = appended.get("payload") or {}
        recorded_actor = (appended.get("actor") or {}).get("role") or actor
        sequence = int(appended["seq"])
        body = _render_argue(
            str(recorded.get("fid") or args.fid),
            str(recorded.get("review_id") or review_id),
            str(recorded_actor),
            args.at,
            str(recorded.get("reason") or args.reason),
        )
        target.parent.mkdir(parents=True, exist_ok=True)
        argue_dir = target.parent
        container_identity, problem = _bind_directory(container)
        argue_identity, argue_problem = _bind_directory(argue_dir)
        if container_identity is None or argue_identity is None:
            return _emit([review_schema.finding(
                "E_CAPABILITY", "/path",
                f"无法绑定反证目录：{problem or argue_problem}",
            )], as_json=args.json)
        body_bytes = body.encode("utf-8")
        fd, staged_name = tempfile.mkstemp(
            dir=argue_dir, prefix=f".{target.name}.", suffix=".tmp",
        )
        staged, dir_drifted = Path(staged_name), False
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(body_bytes)
                handle.flush()
                os.fsync(handle.fileno())
            if (
                _dir_changed(container, container_identity)
                or _dir_changed(argue_dir, argue_identity)
                or staged.parent.resolve() != argue_dir
            ):
                dir_drifted = True
                return _internal(
                    f"反证目录在写入期间被替换：本次未发布 {pending.name}，不发布、不删除",
                    as_json=args.json,
                )
            if _publish_no_clobber(staged, pending, body_bytes) == "occupied":
                return _emit([review_schema.finding(
                    "E_CAPABILITY", "/path",
                    f"恢复材料 {pending} 已存在且内容不同：不得覆盖，请人工处理",
                )], as_json=args.json)
        finally:
            if _dir_changed(argue_dir, argue_identity):
                dir_drifted = True
            else:
                try:
                    staged.unlink(missing_ok=True)
                except OSError:
                    pass
        if (
            dir_drifted
            or _dir_changed(container, container_identity)
            or _dir_changed(argue_dir, argue_identity)
            or pending.parent.resolve() != argue_dir
        ):
            return _internal(
                "反证目录在发布期间被替换：已停止发布最终反证，不发布、不删除",
                as_json=args.json,
            )
        outcome = _publish_no_clobber(pending, target, body_bytes)
        if outcome == "occupied":
            return _emit([review_schema.finding(
                "E_CAPABILITY", "/path",
                f"既有反证 {target} 与账本事件不同：不得覆盖，恢复材料保留",
            )], as_json=args.json)
        # .pending 是恢复材料：成功发布后也保留（同字节可复用），不做路径删除。
        if (
            _dir_changed(container, container_identity)
            or _dir_changed(argue_dir, argue_identity)
            or target.parent.resolve() != argue_dir
        ):
            return _internal(
                "反证发布后目录标识变化：结果不可信，请重跑", as_json=args.json,
            )
    except LedgerBusy as exc:
        return _ledger_refusal(exc, as_json=args.json)  # 未触碰共享文件
    except (LedgerError, EnvelopeError) as exc:
        return _ledger_refusal(exc, as_json=args.json)  # 先输出原始码，不按可疑路径清理
    except OSError as exc:
        return _internal(
            f"发布 argue 反证失败（恢复材料 {pending}）："
            f"{type(exc).__name__}: {exc}",
            as_json=args.json,
        )
    except Exception as exc:  # noqa: BLE001 - 非账本异常统一走 E_INTERNAL/3
        return _ledger_refusal(exc, as_json=args.json)
    output = {"fid": args.fid, "seq": sequence, "evidence": target.name}
    if updated_row is not None:
        output["status"] = str(updated_row["status"])
        output["cleared"] = False
    if args.json:
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        suffix = f" status={updated_row['status']}" if updated_row is not None else ""
        print(f"review argue: fid={args.fid} seq={sequence} "
              f"evidence={target.name}{suffix}")
    return 0


def _offset_time(value: Any) -> bool:
    """带时区的 ISO-8601；没有时区就判不了到期，按不可核处理（fail-closed）。"""
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def command_waive(args: argparse.Namespace) -> int:
    findings, actor = _common("waive", args)
    findings.extend(_check_root(args.root))
    findings.extend(_write_problem("waive", "ledger"))
    findings.extend(_write_problem("waive", "waiver"))
    event = review_schema.ledger_event("waive")
    if event is None:
        findings.append(review_schema.finding(
            "E_CAPABILITY", "/capability/waive",
            "能力表里 waive 没有落账事件：命令面与能力表漂移",
        ))
    if args.revision < 1:
        findings.append(review_schema.finding(
            "E_FIELD_OUT_OF_RANGE", "/revision", "revision 必须是 ≥1 的整数",
        ))
    if args.type not in WAIVE_KINDS:
        # code 是合法评审类型（AC-152/c2），但它没有注册版本轴，豁免没有可落的对象。
        findings.append(review_schema.finding(
            "E_FIELD_OUT_OF_RANGE", "/type",
            f"type={args.type} 没有可豁免的注册版本（代码评审对象不进注册表）："
            f"waive 只对 {'|'.join(WAIVE_KINDS)} 生效",
        ))
    if not args.artifact_id.strip():
        findings.append(review_schema.finding(
            "E_FIELD_MISSING", "/artifact-id", "waive 必须点名被豁免对象的 id",
        ))
    if not _offset_time(args.expires_at):
        findings.append(review_schema.finding(
            "E_FIELD_OUT_OF_RANGE", "/expires-at",
            f"expires_at={args.expires_at!r} 必须是带时区的 ISO-8601（到期判不了就不许入账）",
        ))
    if not args.reason.strip():
        findings.append(review_schema.finding("E_FIELD_MISSING", "/reason", "waive 必须写理由"))
    if PRD_AUTHORIZATION.fullmatch(args.authorization.strip()) is None:
        findings.append(review_schema.finding(
            "E_CAPABILITY", "/authorization",
            "waive 必须带 operator 授权来源（operator@<时点或决定号>:<理由>）；"
            "督导不能自己豁免（REQ-110）",
        ))
    if findings:
        return _emit(findings, as_json=args.json)
    payload = review_fact_payload(
        object_kind=WAIVE_KINDS[args.type],
        object_id=args.artifact_id,
        revision=args.revision,
        reason=args.reason,
        expires_at=args.expires_at,
        authorization=args.authorization,
    )
    try:
        ledger = _ledger(args.root)
        actor_value = {"role": actor, "id": "codist.review"}
        if event == "review.waived":
            appended, created = ledger.record_waiver(
                payload, actor=actor_value, at=args.at or None,
            )
        else:
            appended = ledger.append(
                event or "",
                actor_value,
                {"kind": WAIVE_KINDS[args.type], "id": args.artifact_id,
                 "rev": args.revision},
                payload,
                at=args.at or None,
            )
            created = True
    except Exception as exc:  # noqa: BLE001 - 五事实/时区/越权都有自己的码
        return _ledger_refusal(exc, as_json=args.json)
    output = {
        "event": event,
        "type": args.type,
        "artifact_id": args.artifact_id,
        "revision": args.revision,
        "seq": appended["seq"],
        "created": created,
    }
    if args.json:
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(
            f"review waive: {args.type} {args.artifact_id} rev{args.revision} "
            f"seq={appended['seq']} created={'yes' if created else 'no'}"
        )
    return 0


def _land(
    args: argparse.Namespace, event: str, review_id: str,
    payload: dict[str, Any], actor: str,
) -> int:
    """request 的落账路径：没有账本就不伪造事件。"""
    if not _ledger_exists(args.root):
        return _emit([review_schema.finding(
            "E_LEDGER_MISSING", "/ledger",
            f"{event} 必须落在账本里；<root> 下没有账本",
        )], as_json=args.json)
    try:
        sequence = _append_event(args.root, event, review_id, payload, actor=actor, at=args.at)
    except Exception as exc:  # noqa: BLE001
        return _ledger_refusal(exc, as_json=args.json)
    output = {"event": event, "review_id": review_id, "seq": sequence}
    if args.json:
        print(json.dumps(output, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(f"review {args.command}: {event} review_id={review_id} seq={sequence}")
    return 0


_HANDLERS: dict[str, Callable[[argparse.Namespace], int]] = {
    "run": command_run,
    "check": command_check,
    "status": command_status,
    "request": command_request,
    "tick": command_tick,
    "argue": command_argue,
    "waive": command_waive,
}


def main(argv: Sequence[str] | None = None) -> int:
    """``review#main``：先解析（doctor 的漂移判定要在 parse_args 处截获），再分派。"""
    values = list(sys.argv[1:] if argv is None else argv)
    ReviewParser.as_json = "--json" in values
    parser = build_parser()
    args = parser.parse_args(values)
    _reconfigure(newline="\n" if args.command == "check" and review_report.json_request(args.report_path, args.report) else None)
    handler = _HANDLERS.get(args.command)
    if handler is None:  # pragma: no cover - argparse 已保证闭集
        return _reject("E_FIELD_OUT_OF_RANGE", f"未知子命令 {args.command!r}")
    return handler(args)


# --------------------------------------------------------------------------- #
# argue 占位（AC-162 / REQ-137）：写可核事件、改状态、**不裁决、不唤醒**
#
# M6 只做三件事：缺理由/证据即拒；状态 open/fixing → argued（不算已清）；
# 超期未裁决转收口债（P2-DEBT 条目，保留原 severity / owner / 到期）。
# 裁决与唤醒是 M7 的职责：这里显式拒绝，越权即拒。
# --------------------------------------------------------------------------- #

#: 能被 argue 的起始状态；``argued`` 本身是幂等目标。
ARGUE_FROM = frozenset({"open", "fixing"})
#: argue 超期（天）：超过即转收口债；不读墙钟，``now`` 由调用方注入。
ARGUE_DEADLINE_DAYS = 3
#: 理由里的证据引用形态：仓库相对路径（可带 ``#锚点``）；只认这种可复核的引用。
_EVIDENCE_REF = re.compile(
    r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+(?:#[0-9]+)?\Z"
)


def _reason_evidence(reason: Any) -> list[str]:
    """从 ``--reason`` 文本里取出证据引用（路径式 token），去重保序。"""
    if not isinstance(reason, str):
        return []
    seen: list[str] = []
    for token in re.split(r"[\s，；、,;]+", reason):
        token = token.strip("。.：:（）()[]")
        if token and _EVIDENCE_REF.fullmatch(token) and token not in seen:
            seen.append(token)
    return seen


class ArgueError(ValueError):
    """argue 合同拒绝；``code`` 用既有码表的码。"""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"{code}: {message}")


def _argue_problems(reason: Any, evidence: Any) -> list[str]:
    """缺理由 / 缺证据引用：两者都是可核事实，缺一即拒（AC-162/c1）。"""
    problems: list[str] = []
    if not isinstance(reason, str) or not reason.strip():
        problems.append("argue 必须带反驳理由（只写“我不同意”不算可核申请）")
    if not isinstance(evidence, (list, tuple)) or not evidence:
        problems.append("argue 必须带证据引用（至少一条可复核的路径/锚点）")
    else:
        bad = [item for item in evidence
               if not isinstance(item, str) or not item.strip()]
        if bad:
            problems.append(f"证据引用含空项/非字符串 {bad!r}：不可复核的引用不算证据")
    return problems


def _find_finding(root: str | Path, fid: str) -> dict[str, Any] | None:
    from . import review_debt

    wanted = fid.strip()
    for row in review_debt.p2_rows(root):
        if str(row.get("id")) == wanted:
            return row
    # 规范化别名：大小写/首尾空白不制造第二条 finding。
    lowered = wanted.casefold()
    for row in review_debt.p2_rows(root):
        if str(row.get("id", "")).strip().casefold() == lowered:
            return row
    return None


def _argue_events(root: str | Path, fid: str) -> list[dict[str, Any]]:
    from .ledger_store import Ledger

    wanted = fid.strip().casefold()
    events = []
    for event in Ledger(root).verified_events():
        if event.get("type") != "finding.disputed":
            continue
        payload = event.get("payload") or {}
        if str(payload.get("fid", "")).strip().casefold() == wanted:
            events.append(event)
    return events


def argue(
    root: str | Path,
    *,
    fid: str,
    review_id: str,
    reason: str,
    evidence: Sequence[str],
    at: str | None = None,
    ledger: Any = None,
) -> dict[str, Any]:
    """**argue 占位**：把一条已登记的 finding 从 open/fixing 改成 argued（经 review_debt.argue 单次持锁完成）。"""
    from . import review_debt

    problems = _argue_problems(reason, evidence)
    if problems:
        raise ArgueError("E_FIELD_MISSING", "；".join(problems))
    clean_evidence = [item.strip() for item in evidence]
    review_value = review_id or "argue"
    try:
        appended, updated = review_debt.argue(
            root, fid=fid, review_id=review_value, reason=reason,
            evidence=clean_evidence, at=at or None, ledger=ledger,
        )
    except ValueError as exc:
        code, _, detail = str(exc).partition(": ")
        if code in ("E_FIELD_MISSING", "E_FIELD_OUT_OF_RANGE"):
            raise ArgueError(code, detail) from exc
        raise
    if updated is None or updated.get("status") != "argued":
        raise ArgueError(
            "E_REVIEW_DEBT_SHAPE",
            f"{fid} 状态未推进为 argued：{None if updated is None else updated.get('status')}",
        )
    return {
        "fid": fid,
        "review_id": review_value,
        "status": str(updated["status"]),
        "severity": updated.get("severity"),
        "owner": updated.get("owner"),
        "due": updated.get("due"),
        "evidence": list((appended.get("payload") or {}).get("evidence") or clean_evidence),
        "event_seq": int(appended["seq"]),
        "cleared": False,
    }


def argue_state(root: str | Path, fid: str) -> str:
    """finding 的当前状态（``adjudicated`` 只可能来自 M7 的裁决事件）。"""
    from . import review_debt

    adjudicated = review_debt.adjudicated_ids(root)
    if adjudicated is not None and fid.strip().casefold() in adjudicated:
        return "adjudicated"
    row = _find_finding(root, fid)
    return str(row.get("status")) if row is not None else "unknown"


def counts_as_cleared(
    root: str | Path, fid: str, *, now: str | None = None,
) -> bool:
    """裁决前**不得**把 argued 当已清：唯一“已清”判据是 ``review_debt.cleared``。

    ``waived`` 只在 ``now < expires_at`` 时为已清；缺 ``now`` 时到期判不了，按未清。
    """
    from . import review_debt

    row = _find_finding(root, fid)
    if row is None:
        return False
    return review_debt.cleared(row, now=now)


def _parse_moment(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def argue_overdue(
    root: str | Path, *, now: str, deadline_days: int = ARGUE_DEADLINE_DAYS,
) -> list[dict[str, Any]]:
    """超期未裁决的 argue → 收口债（保留原 severity / owner / 到期，不计已清）。

    判据：``finding.disputed`` 事件的时点 + 注入的 ``now``；不读墙钟。同一条 finding
    重复调用幂等（第二次已不是 ``argued``，返回空列表）。
    """
    from . import review_debt

    moment = _parse_moment(now)
    if moment is None:
        raise ArgueError("E_FIELD_OUT_OF_RANGE", f"now={now!r} 必须是带时区 ISO-8601")
    converted: list[dict[str, Any]] = []
    for row in review_debt.p2_rows(root):
        if row.get("status") != "argued":
            continue
        events = _argue_events(root, str(row.get("id")))
        moments = [parsed for parsed in (_parse_moment(event.get("at")) for event in events)
                   if parsed is not None]
        if not moments:
            continue
        if (moment - max(moments)).days < deadline_days:
            continue
        converted.append(review_debt.set_status(root, str(row["id"]), "open") or dict(row))
    return converted


def adjudicate(root: str | Path, **kwargs: Any) -> dict[str, Any]:
    """M6 **不裁决**（裁决归 M7）：任何裁决请求都越权拒绝。"""
    raise ArgueError(
        "E_CAPABILITY",
        "M6 只落 argue 占位，不实现裁决：finding.adjudicated 与任务推进归 M7",
    )


def wake(root: str | Path, **kwargs: Any) -> dict[str, Any]:
    """M6 **不唤醒会话**：只写事件与超期转债，唤醒提示词归 M7 的调度。"""
    raise ArgueError(
        "E_CAPABILITY",
        "M6 不许唤醒会话：argue 只落可核事件并转交督导；唤醒由 M7 的调度执行",
    )


# --------------------------------------------------------------------------- #
# 争议裁决合同（AC-164 / REQ-139，M6 只落合同，M7 实现）
#
# 三段：机械筛 → 督导判（通道不同于 findings 来源）→ **只有争议方仍反驳**才
# BLOCK_VERDICT_CONFLICT 问人。裁决前任务状态不得改变；发回证据自查算一次重派。
# 本模块只给纯函数合同：不落账、不发唤醒、不推进真实任务状态。
# --------------------------------------------------------------------------- #

#: 合同阶段。
DISPUTE_STAGES = ("mechanical", "supervisor", "conflict", "closed")
#: 督导结论闭集。
DISPUTE_VERDICTS = ("accepted", "rejected", "evidence-required")
#: 只有这个码会让流程停下来问人。
CONFLICT_CODE = "BLOCK_VERDICT_CONFLICT"


class DisputeError(ValueError):
    """争议合同拒绝；``code`` 用既有码表的码。"""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"{code}: {message}")


@dataclass
class DisputeCase:
    """一次争议的**合同状态**（内存对象；不落盘、不代表真实任务状态）。"""

    case_id: str
    finding: dict[str, Any]
    findings_channel: str
    stage: str = "mechanical"
    verdict: str | None = None
    adjudicator_channel: str | None = None
    redispatches: int = 0
    status: str = "open"
    evidence: list[str] = field(default_factory=list)


def mechanical_filter(
    finding: Any, *, evidence: Any, known_codes: Sequence[str] | None = None,
) -> dict[str, Any]:
    """机械筛（先于督导判）：可核事实不成立就不进督导通道。

    判定项：severity 在闭集、finding 未被标成已清、证据引用非空且是字符串、
    （可选）code 在已知码表里。返回 ``{passed, code, message}``。
    """
    if not isinstance(finding, dict):
        return {"passed": False, "code": "E_TYPE_MISMATCH",
                "message": "争议对象必须是 finding 对象"}
    try:
        from . import review_debt

        review_debt.severity_of(finding.get("severity"))
    except ValueError as exc:
        return {"passed": False, "code": "E_FIELD_OUT_OF_RANGE", "message": str(exc)}
    if finding.get("status") in ("cleared", "closed", "resolved", "fixed"):
        return {"passed": False, "code": "E_FIELD_OUT_OF_RANGE",
                "message": "finding 已清：没有可争议的对象"}
    problems = _argue_problems(finding.get("message") or "反驳", evidence)
    if problems:
        return {"passed": False, "code": "E_FIELD_MISSING",
                "message": "；".join(problems)}
    if known_codes is not None and finding.get("code") not in known_codes:
        return {"passed": False, "code": "E_FIELD_OUT_OF_RANGE",
                "message": f"finding.code={finding.get('code')!r} 不在已知码表里"}
    return {"passed": True, "code": "", "message": ""}


def open_dispute(
    case_id: str, finding: dict[str, Any], *, findings_channel: str,
    evidence: Sequence[str], known_codes: Sequence[str] | None = None,
) -> DisputeCase:
    """开案：机械筛不过 → 拒；过了才进入督导判阶段。"""
    filtered = mechanical_filter(finding, evidence=evidence, known_codes=known_codes)
    if not filtered["passed"]:
        raise DisputeError(filtered["code"], filtered["message"])
    return DisputeCase(
        case_id=case_id, finding=dict(finding), findings_channel=findings_channel,
        stage="supervisor", evidence=[str(item) for item in evidence],
    )


def supervisor_judge(
    case: DisputeCase, *, verdict: str, channel: str,
) -> dict[str, Any]:
    """督导判：机械筛之后；通道不得与 findings 来源同源；发回自查 = 一次重派。"""
    if case.stage != "supervisor":
        raise DisputeError(
            "E_FIELD_OUT_OF_RANGE",
            f"当前阶段是 {case.stage}：机械筛先于督导判，未过筛不进督导通道",
        )
    if not isinstance(channel, str) or not channel.strip():
        raise DisputeError("E_FIELD_MISSING", "督导通道必须写明（哪个会话/角色判的）")
    if channel == case.findings_channel:
        raise DisputeError(
            "E_CAPABILITY",
            f"督导通道 {channel!r} 与 findings 来源同源：裁决者不得是提出者（AC-164/c2）",
        )
    if verdict not in DISPUTE_VERDICTS:
        raise DisputeError(
            "E_FIELD_OUT_OF_RANGE",
            f"verdict 必须是 {list(DISPUTE_VERDICTS)} 之一，实际 {verdict!r}",
        )
    case.adjudicator_channel = channel
    if verdict == "evidence-required":
        # 发回证据要求自查：算**一次**重派，仍停在督导判阶段。
        case.redispatches += 1
        case.verdict = None
        return {"stage": "supervisor", "verdict": None,
                "redispatches": case.redispatches, "code": ""}
    case.verdict = verdict
    case.stage = "conflict"
    return {"stage": "conflict", "verdict": verdict,
            "redispatches": case.redispatches, "code": ""}


def conflict_decision(case: DisputeCase, *, still_objecting: bool) -> dict[str, Any]:
    """争议三段最后一段：**只有争议方仍反驳**才问人（BLOCK_VERDICT_CONFLICT）。"""
    if case.stage != "conflict" or case.verdict is None:
        raise DisputeError(
            "E_DECISION_MISSING",
            "督导尚未裁决：没有裁决就没有“仍反驳”可言",
        )
    if still_objecting:
        case.status = "conflict"
        return {"code": CONFLICT_CODE, "ask_human": True,
                "verdict": case.verdict, "stage": case.stage}
    case.status = "closed"
    case.stage = "closed"
    return {"code": "", "ask_human": False,
            "verdict": case.verdict, "stage": case.stage}


def apply_outcome(case: DisputeCase, *, task_state: str) -> str:
    """裁决前任务状态不得改变；裁决后按结论推进（纯函数，无写盘）。"""
    if case.verdict is None or case.stage == "conflict":
        raise DisputeError(
            "E_DECISION_MISSING",
            "未经督导裁决（或争议未收口）不得改变任务状态（AC-164/c3）",
        )
    if case.status != "closed":
        raise DisputeError(
            "E_DECISION_MISSING", "争议仍在进行：先由 conflict_decision 收口",
        )
    if case.verdict == "accepted":
        return "finding-cleared"
    return "dispatching"


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

