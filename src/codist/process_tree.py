"""Process-tree isolated subprocess execution for agent channels."""
from __future__ import annotations
import os, platform, subprocess, sys, threading, time
from collections.abc import Mapping
from contextlib import ExitStack, contextmanager
from pathlib import Path
from shlex import split as split_command
from tempfile import TemporaryFile
from typing import BinaryIO, NamedTuple

from .worker_budget import stall_exceeded


def run_registered_gate(root, gate, timeout_s):
    interpreter, *args = split_command(gate["cmd"])
    if interpreter != "{python}":
        raise ValueError("registered gate must use {python}")
    with TemporaryFile() as output:
        result = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=root, stdin=subprocess.DEVNULL,
                                stdout=output, stderr=subprocess.STDOUT, timeout=timeout_s, check=False)
        output.seek(0)
        return result.returncode, output.read(4096).decode("utf-8", errors="replace")


class ProcessResult(NamedTuple):
    exit_code: int
    timed_out: bool = False


class _ProcessNotStarted(OSError): ...


class TreeControl:
    """Single-use cancellation signal owned by the coordinator, never a bare PID."""

    def __init__(self):
        self.cancelled = threading.Event()
        self.error: OSError | None = None

    def cancel(self):
        self.cancelled.set()

    def runner(self, argv, **kwargs):
        if self.cancelled.is_set():
            return ProcessResult(1, True)
        try:
            return run_process(argv, control=self, **kwargs)
        except OSError as exc:
            self.error = exc
            raise


def reclaim_if_stalled(control, last_activity, stall_timeout_s, *, now) -> bool:
    if not stall_exceeded(last_activity, stall_timeout_s, now=now):
        return False
    control.cancel()
    return True


def _wait(process, timeout, control):
    if control is None:
        process.wait(timeout=timeout)
        return False
    deadline = None if timeout is None else time.monotonic() + timeout
    while process.poll() is None:
        if control.cancelled.is_set():
            return True
        if deadline is not None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(process.args, timeout)
            control.cancelled.wait(min(0.05, remaining))
        else:
            control.cancelled.wait(0.05)
    return False


@contextmanager
def _before_spawn():
    try:
        yield
    except (OSError, ValueError, AttributeError) as exc:
        raise _ProcessNotStarted(str(exc)) from exc


def _windows_process(argv: tuple[str, ...], cwd: Path, stdin: BinaryIO,
                     stdout: BinaryIO, stderr: BinaryIO, timeout: int | None, control=None, *, env=None) -> ProcessResult:
    import ctypes
    from ctypes import wintypes
    class JobLimits(ctypes.Structure):
        _fields_ = [("per_process", ctypes.c_int64), ("per_job", ctypes.c_int64), ("flags", wintypes.DWORD),
                    ("min_working_set", ctypes.c_size_t), ("max_working_set", ctypes.c_size_t), ("process_limit", wintypes.DWORD),
                    ("affinity", ctypes.c_size_t), ("priority", wintypes.DWORD), ("scheduling", wintypes.DWORD)]
    class ExtendedLimits(ctypes.Structure):
        _fields_ = [("basic", JobLimits), ("io", ctypes.c_uint64 * 6), ("memory", ctypes.c_size_t * 4)]
    with _before_spawn():
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        def api(name, *args, result=wintypes.BOOL):
            function = getattr(kernel, name)
            function.argtypes, function.restype = args, result
            return function
        handle_type, dword, pointer = wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p
        create = api("CreateJobObjectW", pointer, wintypes.LPCWSTR, result=handle_type)
        configure = api("SetInformationJobObject", handle_type, ctypes.c_int, pointer, dword)
        assign = api("AssignProcessToJobObject", handle_type, handle_type)
        terminate = api("TerminateJobObject", handle_type, wintypes.UINT)
        open_process = api("OpenProcess", dword, wintypes.BOOL, dword, result=handle_type)
        close = api("CloseHandle", handle_type)
        resume = ctypes.WinDLL("ntdll").NtResumeProcess
        resume.argtypes, resume.restype = (handle_type,), ctypes.c_long
        job = create(None, None)
        if not job:
            raise ctypes.WinError(ctypes.get_last_error())
    limits, process = ExtendedLimits(), None
    limits.basic.flags, attached, timed_out = 0x2000, False, False
    try:
        with _before_spawn():
            if not configure(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
                raise ctypes.WinError(ctypes.get_last_error())
        process = subprocess.Popen(argv, cwd=cwd, stdin=stdin, stdout=stdout, stderr=stderr,
                                   shell=False, creationflags=0x4 | subprocess.CREATE_NO_WINDOW,
                                   **({"env": env} if env is not None else {}))
        handle = open_process(0x0001 | 0x0100 | 0x0800, False, process.pid)
        if not handle:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            if not assign(job, handle):
                raise ctypes.WinError(ctypes.get_last_error())
            attached = True
            if resume(handle) != 0:
                raise OSError("could not resume job process")
        finally:
            close(handle)
        try:
            timed_out = _wait(process, timeout, control)
            if timed_out and not terminate(job, 1):
                raise ctypes.WinError(ctypes.get_last_error())
        except subprocess.TimeoutExpired:
            timed_out = True
    finally:
        close(job)
        if process is not None:
            if not attached:
                process.kill()
            process.wait()
    return ProcessResult(process.returncode, timed_out)


def _direct_executable(token: str, cwd: Path) -> str | None:
    def locate(name: str, suffixes: tuple[str, ...]) -> str | None:
        bases = (cwd / name,) if os.path.dirname(name) else (cwd / path / name for path in os.get_exec_path())
        return next((str(path) for base in bases for suffix in suffixes if base.name
                     and (path := base.with_name(base.name + suffix)).is_file() and os.access(path, os.X_OK)), None)
    suffixes = ("",) if os.name != "nt" or Path(token).suffix.lower() in (".exe", ".com") else (".exe", ".com")
    executable = locate(token, suffixes)
    if executable is None and os.name == "nt" and token == "codex" and (shim := locate("codex.cmd", ("",))):
        arch = {"amd64": "x64", "arm64": "arm64"}.get(platform.machine().lower())
        vendor = Path(shim).parent / "node_modules/@openai/codex/node_modules/@openai"
        executable = next(map(str, sorted(vendor.glob(f"codex-win32-{arch}/vendor/*/bin/codex.exe"))), None)
    return executable


_LINUX_OWNER = """
import ctypes, os, select, signal, subprocess, sys, time
from contextlib import suppress
from pathlib import Path
children = Path('/proc/thread-self/children')
if not children.is_file() or ctypes.CDLL(None).prctl(36, 1, 0, 0, 0) != 0:
    sys.exit(125)
cancel_fd = int(sys.argv[3])
process = subprocess.Popen(sys.argv[4:], start_new_session=True, shell=False)
timed_out = False
try:
    raw_timeout = int(sys.argv[2])
    deadline = None if (cancel_fd >= 0 and raw_timeout == 0) else time.monotonic() + raw_timeout
    while process.poll() is None:
        if (deadline is not None and time.monotonic() >= deadline) or (cancel_fd >= 0 and select.select([cancel_fd], [], [], 0.05)[0]):
            timed_out = True
            break
        if cancel_fd < 0:
            time.sleep(0.05)
finally:
    with suppress(ProcessLookupError):
        os.killpg(process.pid, signal.SIGKILL)
    process.wait()
    while True:
        for pid in children.read_text().split():
            with suppress(ProcessLookupError):
                os.kill(int(pid), signal.SIGKILL)
        try:
            if os.waitpid(-1, os.WNOHANG) == (0, 0):
                time.sleep(0.01)
        except ChildProcessError:
            break
os.write(int(sys.argv[1]), f'{process.returncode} {int(timed_out)}'.encode())
"""


def _run_tree(argv: tuple[str, ...], *, cwd: Path, prompt_file: Path, stdout: Path,
              stderr: Path, timeout: int | None, windows, linux, control=None,
              env: Mapping[str, str] | None = None) -> ProcessResult:
    bad_timeout = (timeout is not None and (type(timeout) is not int or timeout <= 0)) if control is not None else (type(timeout) is not int or timeout <= 0)
    if bad_timeout:
        raise ValueError("E_FIELD_OUT_OF_RANGE: timeout must be a positive integer unless supervised by TreeControl")
    with ExitStack() as streams:
        with _before_spawn():
            if (executable := _direct_executable(argv[0], cwd)) is None:
                raise OSError("not a direct executable")
            source, out, err = (streams.enter_context(path.open(mode)) for path, mode in
                                ((prompt_file, "rb"), (stdout, "xb"), (stderr, "xb")))
        if os.name != "nt" and sys.platform != "linux":
            raise _ProcessNotStarted("no process tree owner for this platform")
        runner = windows if os.name == "nt" else linux
        args = ((executable, *argv[1:]), cwd, source, out, err, timeout)
        options = {"control": control} if control is not None else {}
        if env is not None:
            options["env"] = env
        return runner(*args, **options)


def run_process(argv: tuple[str, ...], *, cwd: Path, prompt_file: Path, stdout: Path,
                stderr: Path, timeout: int | None, control: TreeControl | None = None,
                env: Mapping[str, str] | None = None) -> ProcessResult:
    return _run_tree(argv, cwd=cwd, prompt_file=prompt_file, stdout=stdout, stderr=stderr,
                     timeout=timeout, windows=_windows_process, linux=_linux_process, control=control, env=env)


def _linux_process(argv, cwd, source, out, err, timeout, control=None, *, env=None):
    with ExitStack() as streams, ExitStack() as writer, ExitStack() as cancellation:
        with _before_spawn():
            read_fd, write_fd = os.pipe()
            writer.callback(os.close, write_fd)
            streams.callback(os.close, read_fd)
            status = streams.enter_context(os.fdopen(read_fd, "rb", closefd=False))
            cancel_read, inherited = -1, (write_fd,)
            if control is not None:
                cancel_read, cancel_write = os.pipe()
                writer.callback(os.close, cancel_read)
                cancellation.callback(os.close, cancel_write)
                inherited += (cancel_read,)
        timeout_arg = "0" if (control is not None and timeout is None) else str(timeout)
        process = subprocess.Popen((sys.executable, "-I", "-c", _LINUX_OWNER, str(write_fd), timeout_arg, str(cancel_read), *argv),
                                   cwd=cwd, stdin=source, stdout=out, stderr=err, shell=False, pass_fds=inherited,
                                   **({"env": env} if env is not None else {}))
        writer.close()
        if control is not None:
            while process.poll() is None:
                if control.cancelled.wait(0.05):
                    cancellation.close()
                    break
        if process.wait() != 0:
            raise OSError("process tree owner failed")
        code, timed_out = map(int, status.read().split())
        return ProcessResult(code, bool(timed_out))
