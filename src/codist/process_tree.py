"""Process-tree isolated subprocess execution for agent channels."""
from __future__ import annotations
import os, platform, subprocess, sys
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import BinaryIO, NamedTuple


class ProcessResult(NamedTuple):
    exit_code: int
    timed_out: bool = False


class _ProcessNotStarted(OSError): ...


@contextmanager
def _before_spawn():
    try:
        yield
    except (OSError, ValueError, AttributeError) as exc:
        raise _ProcessNotStarted(str(exc)) from exc


def _windows_process(argv: tuple[str, ...], cwd: Path, stdin: BinaryIO,
                     stdout: BinaryIO, stderr: BinaryIO, timeout: int) -> ProcessResult:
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
                                   shell=False, creationflags=0x4 | subprocess.CREATE_NO_WINDOW)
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
            process.wait(timeout=timeout)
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
import ctypes, os, signal, subprocess, sys, time
from contextlib import suppress
from pathlib import Path
children = Path('/proc/thread-self/children')
if not children.is_file() or ctypes.CDLL(None).prctl(36, 1, 0, 0, 0) != 0:
    sys.exit(125)
process = subprocess.Popen(sys.argv[3:], start_new_session=True, shell=False)
timed_out = False
try:
    process.wait(timeout=int(sys.argv[2]))
except subprocess.TimeoutExpired:
    timed_out = True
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
              stderr: Path, timeout: int, windows, linux) -> ProcessResult:
    with ExitStack() as streams:
        with _before_spawn():
            if (executable := _direct_executable(argv[0], cwd)) is None:
                raise OSError("not a direct executable")
            source, out, err = (streams.enter_context(path.open(mode)) for path, mode in
                                ((prompt_file, "rb"), (stdout, "xb"), (stderr, "xb")))
        if os.name != "nt" and sys.platform != "linux":
            raise _ProcessNotStarted("no process tree owner for this platform")
        runner = windows if os.name == "nt" else linux
        return runner((executable, *argv[1:]), cwd, source, out, err, timeout)


def run_process(argv: tuple[str, ...], *, cwd: Path, prompt_file: Path, stdout: Path,
                stderr: Path, timeout: int) -> ProcessResult:
    return _run_tree(argv, cwd=cwd, prompt_file=prompt_file, stdout=stdout, stderr=stderr,
                     timeout=timeout, windows=_windows_process, linux=_linux_process)


def _linux_process(argv, cwd, source, out, err, timeout):
    with ExitStack() as streams, ExitStack() as writer:
        with _before_spawn():
            read_fd, write_fd = os.pipe()
            writer.callback(os.close, write_fd)
            streams.callback(os.close, read_fd)
            status = streams.enter_context(os.fdopen(read_fd, "rb", closefd=False))
        process = subprocess.Popen((sys.executable, "-I", "-c", _LINUX_OWNER, str(write_fd), str(timeout), *argv),
                                   cwd=cwd, stdin=source, stdout=out, stderr=err, shell=False, pass_fds=(write_fd,))
        writer.close()
        if process.wait() != 0:
            raise OSError("process tree owner failed")
        code, timed_out = map(int, status.read().split())
        return ProcessResult(code, bool(timed_out))
