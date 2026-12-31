"""P63：顺序跑全部 CDP 套件（本地 server 8765 + Chrome 9222），逐套记录退出码与尾行。"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(__file__).resolve().parent.parent
NODE = r"C:\Users\Administrator\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"
TESTS = sorted((ROOT / "tests").glob("_cdp_p*_test.js"), key=lambda p: [int(x) if x.isdigit() else x for x in p.stem.replace("_cdp_p", "").replace("_test", "").replace("1b", "1.5").split(".")]) if False else sorted((ROOT / "tests").glob("_cdp_p*_test.js"))


def key(p: Path):
    n = p.stem.replace("_cdp_p", "").replace("_test", "")
    parts = []
    for tok in n.replace("b", ".5").split("."):
        parts.append(float(tok))
    return parts


TESTS = sorted(TESTS, key=key)
out_path = ROOT / "p64_audit" / "cdp_all_results.json"
only = set(sys.argv[1:])
if only:
    TESTS = [p for p in TESTS if p.name in only or p.stem.replace("_cdp_", "").replace("_test", "") in only]
res = []
t_all = time.time()
log_path = ROOT / "p64_audit" / "cdp_all_console.log"


def logline(s):
    print(s, flush=True)
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(s + "\n")


with open(log_path, "a", encoding="utf-8") as fh:
    fh.write(f"\n=== RUN {time.strftime('%Y-%m-%d %H:%M:%S')} ({len(TESTS)} tests) ===\n")
for p in TESTS:
    t0 = time.time()
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    try:
        r = subprocess.run([NODE, str(p)], cwd=str(ROOT), capture_output=True, timeout=360, env=env)
        out = (r.stdout or b"").decode("utf-8", "replace") + (r.stderr or b"").decode("utf-8", "replace")
        code = r.returncode
    except subprocess.TimeoutExpired as e:
        out = (e.stdout or b"").decode("utf-8", "replace") if isinstance(e.stdout, bytes) else str(e.stdout or "")
        code = -9
    except Exception as e:  # noqa: BLE001 - keep the suite going on any harness error
        out = f"RUNNER ERROR: {type(e).__name__}: {e}"
        code = -1
    tail = [x for x in out.strip().splitlines() if x.strip()][-3:]
    fails = [x for x in out.splitlines() if x.lstrip().startswith("FAIL")][:8]
    row = {"name": p.name, "rc": code, "sec": round(time.time() - t0, 1), "tail": tail, "fails": fails}
    res.append(row)
    logline(f"[{len(res):02d}/{len(TESTS)}] {p.name} rc={code} {row['sec']}s")
    for f in fails:
        logline("   " + f[:300])
    out_path.write_text(json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "elapsed": round(time.time() - t_all, 1), "results": res}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
logline(f"DONE {len(res)} fail {sum(1 for r in res if r['rc'] != 0)} elapsed {round(time.time() - t_all, 1)}")
