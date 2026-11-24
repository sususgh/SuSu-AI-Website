#!/usr/bin/env python3
"""Prepare an auditable teacher-output distillation dataset for SuSu AI.

Input: one JSON object per line with prompt, teacher_response, teacher_model,
license, and source. This script is offline: it does not call teacher APIs,
download models, or collect web content.
"""
import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

REQUIRED = ("prompt", "teacher_response", "teacher_model", "license", "source")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Teacher samples JSONL")
    parser.add_argument("--output", required=True, help="Approved SFT JSONL output")
    parser.add_argument("--report", default="distillation-report.json")
    parser.add_argument("--min-response-chars", type=int, default=20)
    args = parser.parse_args()

    src, dst = Path(args.input), Path(args.output)
    if not src.is_file():
        parser.error(f"Input file not found: {src}")
    if src.resolve() == dst.resolve():
        parser.error("Input and output must be different files.")
    if args.min_response_chars < 1:
        parser.error("--min-response-chars must be positive.")

    accepted: list[dict[str, str]] = []
    rejected: list[dict[str, Any]] = []
    seen: set[str] = set()

    with src.open("r", encoding="utf-8") as f:
        for line_no, raw in enumerate(f, 1):
            if not raw.strip():
                continue
            try:
                item = json.loads(raw)
            except json.JSONDecodeError as exc:
                rejected.append({"line": line_no, "reason": f"invalid_json: {exc.msg}"})
                continue
            if not isinstance(item, dict):
                rejected.append({"line": line_no, "reason": "record_must_be_object"})
                continue
            missing = [k for k in REQUIRED if not isinstance(item.get(k), str) or not item[k].strip()]
            if missing:
                rejected.append({"line": line_no, "reason": "missing_or_empty_fields", "fields": missing})
                continue

            prompt = item["prompt"].strip()
            answer = item["teacher_response"].strip()
            if len(answer) < args.min_response_chars:
                rejected.append({"line": line_no, "reason": "teacher_response_too_short"})
                continue

            # Explicitly reject records that have not had usage rights reviewed.
            rights = item["license"].strip().lower()
            if rights in {"unknown", "unverified", "none", "未核验", "未知"}:
                rejected.append({"line": line_no, "reason": "license_not_verified"})
                continue

            text = f"<|user|>\n{prompt}\n<|assistant|>\n{answer}"
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
            if digest in seen:
                rejected.append({"line": line_no, "reason": "duplicate"})
                continue
            seen.add(digest)
            accepted.append({
                "text": text,
                "metadata": {
                    "teacher_model": item["teacher_model"].strip(),
                    "license": item["license"].strip(),
                    "source": item["source"].strip(),
                    "sample_sha256": digest,
                },
            })

    if not accepted:
        raise SystemExit("No samples passed validation; no training dataset was written.")

    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", encoding="utf-8", newline="\n") as f:
        for row in accepted:
            f.write(json.dumps({"text": row["text"]}, ensure_ascii=False) + "\n")

    report = {
        "input": str(src),
        "input_sha256": sha256_file(src),
        "output": str(dst),
        "accepted": len(accepted),
        "rejected": len(rejected),
        "rejection_reasons": rejected,
        "teacher_models": sorted({x["metadata"]["teacher_model"] for x in accepted}),
        "license_labels": sorted({x["metadata"]["license"] for x in accepted}),
        "notice": "Metadata is summarized here; retain the original input and rights evidence. This report is not a legal license determination.",
    }
    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"accepted": len(accepted), "rejected": len(rejected), "output": str(dst), "report": str(report_path)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
