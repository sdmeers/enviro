import json, sys
from pathlib import Path
S = Path(sys.argv[1]); up = S / "stage" / "uploads"; up.mkdir(exist_ok=True)
for f in up.iterdir(): f.unlink()
tpl = json.loads(json.loads(open(S / "received_tls.jsonl").readline())["body"])
tpl.pop("signal_strength", None)  # added at upload time, not stored in the cache file
for i, mm in enumerate(["21_01", "21_02", "21_03", "21_04", "21_05", "21_06"]):
    b = dict(tpl, timestamp=f"2026-12-02T{mm.replace('_', ':')}:05Z")
    (up / f"2026-12-02T{mm}_05Z.json").write_text(json.dumps(b))
(up / "2026-12-02T21_03_30Z.json").write_text("")                                   # empty
(up / "2026-12-02T21_04_30Z.json").write_text(json.dumps(tpl)[:40])                 # truncated
(up / "2026-12-02T21_05_30Z.json.tmp").write_text(json.dumps(tpl)[:60])             # interrupted write
print(sorted(p.name for p in up.iterdir()))
