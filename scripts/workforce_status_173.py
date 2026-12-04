"""Merge workforce-verify runs into one 173-row status CSV.

  python scripts/workforce_status_173.py OUT.csv RUN_DIR [RUN_DIR ...]

Each RUN_DIR is a workforce-verify output (verification.json). A later run wins
over an earlier one for the same row when it verified the row. The Linux
follow-up result (ba7b80f, 75 rows) is not re-run here: it is listed as the
documented status of every registered probe except HSP, and marked as such.
"""
import csv
import json
from pathlib import Path
import sys

LINUX_REF = "linux@ba7b80f (reported in docs/WORKFORCE_VERIFICATION.md; not re-run here)"
# Pre-existing registered probes at ba7b80f minus HSP = the documented 75.
BATCH6 = ("C#", "AnimCJK", "Shan Shui", "Pymo")
# Named blockers found on the Windows machine (2026-12-04).
KNOWN = {"Dolittle": "local runtime-profiles/dolittle-3.31.zip is not a valid zip (SHA-256 45604591...b662); no adapter"}


def main(out, *runs):
    rows = {}
    order = []
    for run in runs:
        data = json.loads((Path(run) / "verification.json").read_text(encoding="utf-8"))
        for e in data["entries"]:
            if e["name"] not in rows:
                order.append(e["name"])
                rows[e["name"]] = dict(e)
                continue
            if e["verification"].startswith("verified") or rows[e["name"]]["verification"] in ("not_selected", "probe_available"):
                keep = rows[e["name"]]
                rows[e["name"]] = dict(e)
                if not e["verification"].startswith("verified") and keep.get("reason") and not e.get("reason"):
                    rows[e["name"]]["reason"] = keep["reason"]
    assert len(order) == 173, len(order)
    fields = ("name", "group", "status_ar", "status", "windows_today", "windows_version",
              "windows_artifact", "windows_artifact_sha256", "linux_followup", "reason")
    counts = {}
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(fields)
        for name in order:
            e = rows[name]
            v = e["verification"]
            win_ok = v.startswith("verified")
            linux = ("verified" if e["registered_probe"] and name not in ("HSP",) + BATCH6 else "")
            if e["proposed_job"] == "research methods":
                status, ar = "research_reference", "مرجع بحثي"
            elif win_ok or linux:
                status, ar = "working_now", "شغّال حاليًا"
            elif name == "HSP":
                status, ar = "old_proof", "إثبات قديم"
            else:
                status, ar = "needs_runtime_or_adapter", "محتاج اعتماد أو محوّل"
            counts[status] = counts.get(status, 0) + 1
            reason = "" if win_ok else (KNOWN.get(name) or e.get("reason") or
                     ("no validated adapter yet" if v == "not_qualified" else ""))
            w.writerow([name, e["proposed_job"], ar, status, v if v != "not_qualified" else "",
                        str(e.get("version") or "")[:120], e.get("artifact", "") if win_ok else "",
                        e.get("artifact_sha256", "") if win_ok else "", LINUX_REF if linux else "", reason[:220]])
    print(json.dumps(counts))


if __name__ == "__main__":
    main(*sys.argv[1:])
