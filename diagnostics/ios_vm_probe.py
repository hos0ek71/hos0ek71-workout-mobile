"""Disposable iOS test-tool experiment. Only classified synthetic diagnostics leave the job."""
import collections
import datetime as dt
import json
import os
from pathlib import Path
import re
import signal
import subprocess as sp
import sys
import threading
import time
import urllib.request
from urllib.parse import urlsplit

TEMP = Path(os.environ["RUNNER_TEMP"])
SDK = TEMP / "flutter"
SOURCE = "packages/flutter_tools/lib/src/ios/simulators.dart"
DEVICE = os.environ["WORKOUT_TEST_DEVICE"]
LABEL = sys.argv[1]
lock = threading.Lock()
trace = (TEMP / (LABEL + "-trace.txt")).open("w", buffering=1)
state = {}
seen = collections.Counter()
start = time.monotonic()


def emit(label, **values):
    with lock:
        line = json.dumps(dict(utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds"),
                               tag=label, **values), ensure_ascii=False)
        print(line, flush=True)
        print(line, file=trace)


def run(args, timeout=15):
    return sp.run(args, capture_output=True, text=True, errors="replace", timeout=timeout)


def terminate(p):
    if p.poll() is None:
        try:
            os.killpg(p.pid, signal.SIGTERM)
            p.wait(8)
        except (ProcessLookupError, sp.TimeoutExpired):
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait(4)


def install_tool():
    file = SDK / SOURCE
    file.write_bytes(sp.check_output(["git", "-C", str(SDK), "show", "HEAD:" + SOURCE]))
    if LABEL.startswith("ready"):
        sp.run(["git", "-C", str(SDK), "apply", "--include=" + SOURCE, str(TEMP / "upstream.patch")], check=True)
    s = file.read_text()
    def insert(before, after):
        nonlocal s
        assert s.count(before) == 1, before
        s = s.replace(before, after)
    # Record timestamps at the emitting Dart call site. No raw model or VM addresses in reports.
    marker = lambda word: "globals.printTrace('WORKOUT_PROBE " + word + " ${DateTime.now().toUtc().toIso8601String()}');"
    insert("await _simControl.launch(id, bundleIdentifier, launchArguments);",
           marker("before_launch") + "\n      await _simControl.launch(id, bundleIdentifier, launchArguments);\n      " + marker("launch_return"))
    insert("  void _onUnifiedLoggingLine(String line) {",
           "  bool _probeReceivedFirst = false;\n  void _onUnifiedLoggingLine(String line) {\n"
           "    if (!_probeReceivedFirst) { _probeReceivedFirst = true; " + marker("first_reader_line") + " }\n"
           "    if (line.contains('Filtering the log data using')) { " + marker("reader_header") + " }\n"
           "    if (line.contains('Dart VM service is listening on')) { " + marker("reader_vm_record") + " }")
    if LABEL.endswith("delayed"):
        insert("_deviceProcess = await launchDeviceUnifiedLogging(device, _appName);",
               "await Future<void>.delayed(const Duration(seconds: 8));\n      _deviceProcess = await launchDeviceUnifiedLogging(device, _appName);")
    if LABEL.startswith("ready"):
        insert("await logReader._ready.future;", "await logReader._ready.future;\n      " + marker("ready_before_launch"))
    file.write_text(s)
    (SDK / "bin/cache/flutter_tools.stamp").unlink(missing_ok=True)
    ok = run([str(SDK / "bin/flutter"), "--version"], timeout=240)
    emit("tool_snapshot", exit=ok.returncode, gated=(LABEL.startswith("ready")), injected_delay=(LABEL.endswith("delayed")))
    if ok.returncode:
        raise RuntimeError("Flutter tool compilation failed: "+ok.stderr[-1500:])


def handle_event(line, source="device_live"):
    try:
        event = json.loads(line)
    except (ValueError, TypeError):
        return
    if not isinstance(event, dict):
        return
    msg = event.get("eventMessage") or ""
    if not isinstance(msg,str):
        return
    pid = event.get("processIdentifier",event.get("processID"))
    image = Path(event.get("senderImagePath") or "").name
    key = (source,pid)
    if seen[key] == 0:
        emit("first_runner_event", source=source, pid=pid, os_time=event.get("timestamp"))
    seen[key] += 1
    if "Dart VM service is listening on" in msg:
        m = re.search(r'https?://(?:127\.0\.0\.1|\[::1\]|localhost):\d+/[^\s"<>]*',msg)
        if m:
            state["uri"] = m[0].rstrip(".,")
        emit("os_announced_service", source=source, pid=pid, os_time=event.get("timestamp"),
             sender=image, loopback_url_available=bool(m))
    else:
        tags = ["Failed to start Dart", "Could not create root isolate", "Failed to create view",
                "Unable to create", "Library not loaded", "Failed to register", "terminating app",
                "GPU is unavailable", "Failed to bind", "permission denied", "operation not permitted"]
        for t in tags:
            if t.lower() in msg.lower() and seen[(t, pid)] < 3:
                seen[(t,pid)] += 1
                emit("native_observation", category=t, pid=pid, sender=image)


def sample_runner(pid):
    path = TEMP / (LABEL + "-thread-sample.local")
    result = run(["/usr/bin/sample",str(pid),"1","10","-file",str(path)],timeout=25)
    emit("stack_sample", exit=result.returncode)
    if not path.exists():
        return
    text = path.read_text(errors="replace").partition("Call graph:")[2].partition("Total number in stack")[0]
    # Only symbol names from the main thread and Dart/engine threads. Omit paths, addresses and other process data.
    blocks = re.split(r'(?m)(?=^\s*\+\s*\d+\s+Thread_)', text)
    for block in blocks:
        rows=block.splitlines()
        if not rows or not re.search(r'main-thread|com\.apple\.main|dart|io\.flutter',block[:230],re.I):
            continue
        frames=[]
        for row in rows[:37]:
            m=re.search(r'\d+\s+([^\n]+?)\s+\(in ([\w.+-]+)\)', row)
            if m:
                frames.append(m[1][:130]+" @ "+m[2])
        if frames:
            emit("native_stack", frames=frames)
    path.unlink(missing_ok=True)


def independently_check():
    uri=state.get("uri")
    if not uri or state.get("rpc_verified"):
        return
    u=urlsplit(uri)
    if u.scheme!="http" or u.hostname not in ("localhost","127.0.0.1","::1"):
        return
    try:
        # Same disposable simulator, only the endpoint advertised by this Runner.
        with urllib.request.urlopen(uri.rstrip("/")+"/getVM", timeout=3) as response:
            rpc=json.load(response)
        if rpc.get("result",{}).get("type")=="VM":
            state["rpc_verified"]=True
            emit("vm_getVM_verified", server="same_simulator", rpc_type="VM")
    except (OSError, ValueError):
        pass


def tool_output(p):
    matchers = {"port_wait":"Waiting for VM Service port to be available",
                "vm_found":"VM Service URL on device:", "test_started":"합성 루틴 점검에서 휴식만",
                "test_passed":"All tests passed!", "no_tests":"No tests ran.",
                "compile_complete":"Xcode build done.", "tests_failed":"Some tests failed",
                "service_connect":"Connecting to vm service", "bad_log_json":"Logger returned non-JSON"}
    for raw in p.stdout:
        line=raw.strip()
        if len(line)>6000:
            continue
        marker=re.search(r'WORKOUT_PROBE (\w+) ([0-9T:Z.+-]+)',line)
        if marker:
            emit("flutter_marker", action=marker[1], dart_utc=marker[2])
        for name,needle in matchers.items():
            if needle in line and name not in state:
                state[name]=time.monotonic()
                emit(name)


def experiment():
    install_tool()
    device_log=sp.Popen(["/usr/bin/xcrun","simctl","spawn",DEVICE,"log","stream","--level","debug",
                         "--style","ndjson","--predicate",'process == "Runner"'],
                        stdout=sp.PIPE,stderr=sp.DEVNULL,text=True,errors="replace",start_new_session=True)
    t=threading.Thread(target=lambda:[handle_event(l) for l in device_log.stdout], daemon=True)
    t.start()
    cmd = [str(SDK / "bin/flutter"), "test", "--verbose","--no-pub","--reporter","expanded","-d",DEVICE,
           "--dart-define=WORKOUT_DEV_URL=http://127.0.0.1:8766","integration_test/routine_ai04_test.dart"]
    tool=sp.Popen(cmd,stdout=sp.PIPE,stderr=sp.STDOUT,text=True,errors="replace",start_new_session=True)
    reader=threading.Thread(target=tool_output,args=(tool,),daemon=True)
    reader.start()
    last_ping=0
    try:
        while tool.poll() is None:
            time.sleep(2)
            now=time.monotonic()
            independently_check()
            wait=state.get("port_wait")
            if wait and "vm_found" not in state and now-wait>30 and now-last_ping>30:
                last_ping=now
                proc=run(["pgrep","-x","Runner"])
                pids=[int(x) for x in proc.stdout.split() if x.isdigit()]
                emit("waiting_probe", seconds=round(now-wait), pids=pids,
                     log_reader_running=device_log.poll() is None, live_events=sum(v for (k,_),v in seen.copy().items() if k=="device_live"))
                for pid in pids[:1]:
                    sock=run(["/usr/sbin/lsof","-nP","-a","-p",str(pid),"-iTCP","-sTCP:LISTEN","-Fn"])
                    emit("runner_tcp_listeners", count=sum(row.startswith("n") for row in sock.stdout.splitlines()))
                    if not state.get("sampled"):
                        state["sampled"]=True
                        sample_runner(pid)
                    if not state.get("uri"):
                        try:
                            log=run(["/usr/bin/xcrun","simctl","spawn",DEVICE,"log","show","--last","3m","--style","ndjson",
                                     "--info","--debug","--predicate",f'processIdentifier == {pid} AND eventMessage CONTAINS[c] "VM service is listening"'],timeout=22)
                            for line in log.stdout.splitlines():
                                handle_event(line, "device_history")
                        except sp.TimeoutExpired:
                            emit("history_probe_timeout")
            if (wait and "vm_found" not in state and now-wait>115) or now-start>660:
                state["cutoff"]=True
                emit("measurement_deadline", after_port_wait_s=round(now-wait) if wait else None)
                terminate(tool)
                break
    finally:
        terminate(tool)
        terminate(device_log)
        reader.join(3)
        t.join(2)
    record=dict(test_passed=("test_passed" in state and tool.returncode==0),
                tool_exit=tool.returncode, sdk_saw_uri="vm_found" in state, vm_rpc=state.get("rpc_verified",False),
                os_announced=bool(state.get("uri")), cutoff=bool(state.get("cutoff")))
    emit("outcome", **record)
    (TEMP/(LABEL+"-outcome.json")).write_text(json.dumps(record))


if __name__=="__main__":
    experiment()
