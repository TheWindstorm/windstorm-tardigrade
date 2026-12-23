#!/usr/bin/env python3
"""What decides that a run of the suite is green (G7.12, T108).

    python tests/run_whole.py           the whole of tests/test_tardigrade.py
    python tests/run_whole.py FILE      the same for another test file (the gate's self-test plants some)

A test, or the tool under test where a parent leaves after a fork, can end the test process with exit 0 before the
runner's summary and before the gate, which runs in that same process: such a run printed nothing wrong and ended 0.
So the run is a child of this file, and green is decided here, outside it. All of these must hold:
  - the child's exit is 0;
  - the runner's summary ("Ran N tests in ...") and its "OK" are there, and the gate's own line is the last line;
  - the finished run wrote its own result (a file only its last statement writes; a line a test prints is not it);
  - N is the number of tests the file defines, read from the file's syntax: every test method of every TestCase
    class, inherited ones too. unittest's "Ran N" counts a skipped test as run, so a test skipped on a condition of
    the machine does not change the count;
  - the run's own result counts each test once, as passed, marked as not run here (a skip, with its reason), or
    failed, and the three add up to N (G7.24, T243: on Windows most tests are marked, and the count says how many).
A run with a filter (-k, a test's name) decides nothing, and this file takes none.

G7.23 (T204): the run has a time limit (LIMIT_S; TARDIGRADE_RUN_LIMIT_S sets another, in seconds). When it passes, or
when this file is told to stop, the run and every process it started are ended: on Linux and macOS its process group (a
process that made a session of its own has left that group, and is not reached), on Windows the Job Object the run is put
in before it runs anything. What was left is read afterwards and said. A run that was stopped is never green.
On Linux and macOS the run has a session of its own, so a wrapper that ends this file's group does not reach it: send
this file TERM and give it 30 s before KILL (it needs at most 20). A KILL of this file alone leaves the run going there (on Windows it ends it).
"""
import ast
import json
import math
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time

SUMMARY = re.compile(r"^Ran (\d+) tests? in \d")
OK = re.compile(r"^OK( \(.*\))?$")
GATE_LINE = re.compile(r"^gate: \d+ named test\(s\) passed in this run$")
COUNTS = ("passed", "marked", "failed")
LIMIT_S = 3 * 3600      # a whole run takes about an hour on a quiet machine; GitHub ends a job after six
GRACE_S = 5             # between the request to end and the end by force; and how long what is left is waited for
WINDOWS = sys.platform == "win32"


def defined(path):
    """the number of tests a file defines, as unittest collects them, read from its syntax and never by loading it"""
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    classes = {n.name: n for n in tree.body if isinstance(n, ast.ClassDef)}

    def bases(c):
        return [ast.unparse(b) for b in c.bases]

    def is_case(c, seen=()):
        return any(b in ("unittest.TestCase", "TestCase")
                   or (b in classes and b not in seen and is_case(classes[b], seen + (c.name,))) for b in bases(c))

    def tests(c, seen=()):
        names = {n.name for n in c.body
                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test")}
        for b in bases(c):
            if b in classes and b not in seen:
                names |= tests(classes[b], seen + (c.name,))
        return names
    return sum(len(tests(c)) for c in classes.values() if is_case(c))


def verdict(code, text, result, count):
    """-> why this run is not green, one reason each (none: it is green)"""
    why = []
    if code != 0:
        why.append(f"the run ended with exit {code}")
    lines = [x.rstrip() for x in text.splitlines() if x.strip()]
    ran = [int(m.group(1)) for m in map(SUMMARY.match, lines) if m]
    if not ran:
        why.append('the runner\'s summary line ("Ran N tests in ...") is not there')
    elif ran[-1] != count:
        why.append(f"the runner says it ran {ran[-1]} tests; the file defines {count}")
    if not any(OK.match(x) for x in lines):
        why.append('the runner\'s "OK" is not there')
    if not lines or not GATE_LINE.match(lines[-1]):
        why.append("the gate's own line is not the last line of the run")
    if result is None:
        why.append("the finished run wrote no result: it ended before its own end")
    elif not isinstance(result, dict) or result.get("ok") is not True:
        why.append("the run's own result does not say it passed")
    elif result.get("ran") != count:
        why.append(f"the run's own result counts {result.get('ran')} tests run; the file defines {count}")
    elif not all(type(result.get(k)) is int and result[k] >= 0 for k in COUNTS):
        why.append("the run's own result does not count what passed, what was marked as not run here and what failed")
    elif sum(result[k] for k in COUNTS) != count:
        why.append(f"the run's own counts do not add up: {result['passed']} passed, {result['marked']} marked and "
                   f"{result['failed']} failed are not the {count} tests it ran")
    elif result["failed"]:
        why.append(f"the run's own result counts {result['failed']} failed")
    return why


class Group:
    """the run and every process it starts, so that all of them can be ended together"""

    def __init__(self, words, env):
        self.job = None
        pipes = dict(stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
        if not WINDOWS:
            self.run = subprocess.Popen(words, start_new_session=True, **pipes)
            return
        import ctypes
        from ctypes import wintypes as w
        self.ct, self.k = ctypes, ctypes.WinDLL("kernel32", use_last_error=True)
        self.k.CreateJobObjectW.restype = w.HANDLE
        self.k.CreateJobObjectW.argtypes = [w.LPVOID, w.LPCWSTR]
        self.k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD]
        self.k.QueryInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, w.LPVOID, w.DWORD, w.LPVOID]
        self.k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
        self.k.TerminateJobObject.argtypes = [w.HANDLE, w.UINT]
        resume = ctypes.WinDLL("ntdll").NtResumeProcess
        resume.argtypes = [w.HANDLE]
        self.job = self.k.CreateJobObjectW(None, None)
        if not self.job:
            raise OSError("CreateJobObjectW: " + self._said())
        limits = ctypes.create_string_buffer(144)       # JOBOBJECT_EXTENDED_LIMIT_INFORMATION, 64-bit
        ctypes.c_uint32.from_buffer(limits, 16).value = 0x2000      # LimitFlags: KILL_ON_JOB_CLOSE (this file's own end)
        if not self.k.SetInformationJobObject(self.job, 9, limits, 144):
            raise OSError("SetInformationJobObject: " + self._said())
        # made suspended, so that it is in the job before it runs a single line
        self.run = subprocess.Popen(words, creationflags=0x4, **pipes)
        if not self.k.AssignProcessToJobObject(self.job, int(self.run._handle)):
            said = self._said()
            self.run.kill()
            raise OSError("AssignProcessToJobObject: " + said)
        if resume(int(self.run._handle)) != 0:
            self.run.kill()
            raise OSError("NtResumeProcess failed")

    def _said(self):
        return self.ct.FormatError(self.ct.get_last_error()).strip()

    def left(self):
        """how many processes of the run are still there: 0, a number (Windows), True (Linux, macOS), or why not read"""
        if not WINDOWS:
            try:
                os.killpg(self.run.pid, 0)
                return True
            except ProcessLookupError:
                return 0
            except OSError as e:
                # macOS answers "not permitted" for a group whose processes have all ended and are not yet collected
                return e.strerror or str(e)
        info = self.ct.create_string_buffer(48)         # JOBOBJECT_BASIC_ACCOUNTING_INFORMATION
        if not self.k.QueryInformationJobObject(self.job, 1, info, 48, None):
            return self._said()
        return self.ct.c_uint32.from_buffer(info, 40).value         # ActiveProcesses

    def who(self):
        """Windows: each process of the run that is still there, one line each: its number, when it began, its parent's
        number and its command line, each as read, or that it was not read"""
        w, nt, out = self.ct.wintypes, self.ct.WinDLL("ntdll"), []
        self.k.OpenProcess.restype, self.k.OpenProcess.argtypes = w.HANDLE, [w.DWORD, w.BOOL, w.DWORD]
        self.k.CloseHandle.argtypes = [w.HANDLE]
        self.k.GetProcessTimes.argtypes = [w.HANDLE] + [w.LPVOID] * 4
        nt.NtQueryInformationProcess.argtypes = [w.HANDLE, self.ct.c_int, w.LPVOID, w.ULONG, w.LPVOID]
        ids = self.ct.create_string_buffer(8 + 8 * 256)         # JOBOBJECT_BASIC_PROCESS_ID_LIST, 64-bit
        if not self.k.QueryInformationJobObject(self.job, 3, ids, len(ids), None):
            return ["which ones could not be read: " + self._said()]
        for i in range(self.ct.c_uint32.from_buffer(ids, 4).value):
            pid = self.ct.c_uint64.from_buffer(ids, 8 + 8 * i).value
            h = self.k.OpenProcess(0x1000, False, pid)          # PROCESS_QUERY_LIMITED_INFORMATION
            if not h:
                out.append(f"process {pid}: not read: {self._said()}")
                continue
            try:
                t, basic, words = (self.ct.create_string_buffer(n) for n in (32, 48, 65536))
                began = parent = line = "not read"
                if self.k.GetProcessTimes(h, *(self.ct.byref(t, 8 * n) for n in range(4))):
                    began = time.strftime("%H:%M:%S", time.localtime(self.ct.c_uint64.from_buffer(t).value / 1e7 - 11644473600))
                if nt.NtQueryInformationProcess(h, 0, basic, 48, None) == 0:
                    parent = self.ct.c_uint64.from_buffer(basic, 40).value
                if nt.NtQueryInformationProcess(h, 60, words, len(words), None) == 0:       # its command line
                    n = self.ct.c_uint16.from_buffer(words).value
                    line = words.raw[16:16 + n].decode("utf-16-le", "replace")
                out.append(f"process {pid}, began {began}, its parent {parent}: {line}")
            finally:
                self.k.CloseHandle(h)
        return out

    def _tell(self, signum):
        try:
            os.killpg(self.run.pid, signum)
        except OSError:
            pass                # left() reads what is there

    def end(self):
        """ends the run and what it started -> "" where nothing of it was left, or what was left, in words"""
        if WINDOWS:
            self.k.TerminateJobObject(self.job, 1)
        else:
            self._tell(signal.SIGTERM)
            self._wait()
            self._tell(signal.SIGKILL)
        left = self._wait()
        return "" if left == 0 else ("a process of the run is still there" if isinstance(left, int) else
                                     f"whether a process of the run is left could not be read ({left})")

    def _wait(self):
        end = time.monotonic() + GRACE_S
        while True:
            self.run.poll()         # collected, so that it no longer counts as there
            left = self.left()
            if left == 0 or time.monotonic() > end:
                return left
            time.sleep(0.1)


def main(argv):
    if len(argv) > 1 or (argv and argv[0].startswith("-")):
        print("run_whole: it takes one test file at most and no other word: a filtered run decides nothing.")
        return 2
    path = os.path.abspath(argv[0]) if argv else os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                             "test_tardigrade.py")
    count = defined(path)
    fd, res = tempfile.mkstemp(prefix="tg-run-", suffix=".json")
    os.close(fd)
    os.remove(res)              # the name only: the file is there when the finished run has written it
    flags = (["-I"] if sys.flags.isolated else []) + (["-B"] if sys.flags.dont_write_bytecode else [])
    said = os.environ.get("TARDIGRADE_RUN_LIMIT_S") or str(LIMIT_S)
    try:
        limit = float(said)
    except ValueError:
        limit = 0.0
    if not (math.isfinite(limit) and limit > 0):
        print(f"run_whole: NOT GREEN: the run was not started: TARDIGRADE_RUN_LIMIT_S is {said!r}, and it must be a number of "
              "seconds above 0.")
        return 1
    try:
        group = Group([sys.executable, *flags, path, "-v"], dict(os.environ, TARDIGRADE_RUN_RESULT=res))
    except (OSError, AttributeError) as e:
        print(f"run_whole: NOT GREEN: the run was not started, because nothing could have stopped it here ({e}).")
        return 1
    run, told, kept = group.run, [], bytearray()

    def hand_on(signum, _frame):        # a stop of this file is a stop of the run
        told.append(signum)
        if run.poll() is None:
            try:
                run.send_signal(signum)
            except ValueError:          # Windows hands on SIGTERM alone: any other stop ends the run that way
                run.terminate()
    for s in (signal.SIGTERM, signal.SIGINT, getattr(signal, "SIGHUP", None)):     # Windows has no SIGHUP
        if s is not None:
            signal.signal(s, hand_on)

    def read():
        while True:
            chunk = run.stdout.read1(65536)
            if not chunk:
                return
            sys.stdout.buffer.write(chunk)
            sys.stdout.buffer.flush()
            kept.extend(chunk)
    reader = threading.Thread(target=read, daemon=True)     # a process outside the group may hold the pipe for good
    reader.start()
    end, stopped = time.monotonic() + limit, ""
    while run.poll() is None:
        if told and end > time.monotonic() + GRACE_S:
            end = time.monotonic() + GRACE_S            # told to stop: the run gets this long to end by itself
        if time.monotonic() > end:
            left = group.end()
            stopped = (f"it was told to stop (signal {told[0]})" if told else f"it passed its time limit of {limit:g} s") \
                + ", and " + (f"it could not all be stopped: {left}" if left else
                              "it was stopped with every process it had started")
            break
        time.sleep(0.2)
    if told and not stopped:
        left = group.end()
        stopped = f"it was told to stop (signal {told[0]})" + (f", and {left}" if left else "")
    code = run.wait()
    reader.join(GRACE_S)
    left = 0 if stopped else group.left()
    if left:        # said, and nothing more: what it left does not make a finished run less green
        left = "" if left is True else f" ({left})"
        print(f"\nrun_whole: the run ended by itself, and something it started is still there{left}.")
        for x in group.who() if WINDOWS else ():       # named, so that a program a test left is told from one of the tool's
            print("run_whole: still there: " + x.encode("ascii", "backslashreplace").decode())
    try:
        with open(res, encoding="utf-8") as f:
            result = json.load(f)
    except OSError:
        result = None
    except ValueError:
        result = "not json"
    try:
        os.remove(res)
    except OSError:
        pass
    why = ([stopped] if stopped else []) + verdict(code, bytes(kept).decode("utf-8", "replace"), result, count)
    if kept and not kept.endswith(b"\n"):
        print()                 # a run cut in the middle of a line: this file's own line starts at the margin
    if why:
        print("run_whole: NOT GREEN: " + "; ".join(why) + ".")
        return 1
    print(f"run_whole: GREEN: {count} tests defined and {count} run, exit 0, the summary, the gate's line and the "
          f"run's own result are there: {result['passed']} passed, {result['marked']} marked as not run here, "
          f"{result['failed']} failed.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
