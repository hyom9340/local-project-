import csv
import json
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[2] / "runs" / "evaluation_30" / "manifest.json"
OUT = MANIFEST.with_name("metrics.json")
CSV_OUT = MANIFEST.with_name("per_file_metrics.csv")

def norm(v):
    if isinstance(v, str):
        return " ".join(v.lower().split())
    if isinstance(v, list):
        return [norm(x) for x in v]
    if isinstance(v, dict):
        return {k: norm(x) for k, x in sorted(v.items())}
    return v

def classify(truth, pred):
    t = norm(truth)
    p = norm(pred)
    present_t = t is not None
    present_p = p is not None
    if present_t and present_p and t == p:
        return "tp"
    if present_p and not present_t:
        return "fp"
    if present_t and (not present_p or t != p):
        return "fn"
    return "tn"

def add_metrics(counts):
    total = sum(counts[k] for k in ("tp", "fp", "fn", "tn"))
    result = dict(counts)
    result["accuracy"] = (counts["tp"] + counts["tn"]) / total if total else None
    result["precision"] = counts["tp"] / (counts["tp"] + counts["fp"]) if counts["tp"] + counts["fp"] else None
    result["recall"] = counts["tp"] / (counts["tp"] + counts["fn"]) if counts["tp"] + counts["fn"] else None
    result["f1"] = (2 * result["precision"] * result["recall"] / (result["precision"] + result["recall"])) if result["precision"] is not None and result["recall"] is not None and result["precision"] + result["recall"] else None
    return result

def main():
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    pending = [s["document"] for s in data["selected"] if s.get("manual_review") != "complete"]
    if pending:
        raise SystemExit(f"Manual ground truth pending for {len(pending)} samples; refusing to invent metrics")
    samples = data["selected"]
    all_fields = sorted({field for sample in samples for field in set(sample["field_reviews"]) | set(sample["azure_candidates"])})
    scored_fields = [field for field in all_fields if any(sample["field_reviews"].get(field) is not None or sample["azure_candidates"].get(field) is not None for sample in samples)]
    stats = {field: {"tp": 0, "fp": 0, "fn": 0, "tn": 0} for field in scored_fields}
    file_results = []
    for sample in samples:
        truth = sample["field_reviews"]
        pred = sample["azure_candidates"]
        file_counts = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
        field_outcomes = {}
        for field in scored_fields:
            outcome = classify(truth.get(field), pred.get(field))
            stats[field][outcome] += 1
            file_counts[outcome] += 1
            field_outcomes[field] = outcome
        file_results.append({"document": sample["document"], "category": sample.get("category"), **add_metrics(file_counts), "field_outcomes": field_outcomes})
    fields = {field: add_metrics(counts) for field, counts in stats.items()}
    overall = add_metrics({key: sum(result[key] for result in file_results) for key in ("tp", "fp", "fn", "tn")})
    payload = {
        "samples": len(samples),
        "scored_fields": scored_fields,
        "excluded_all_empty_fields": sorted(set(all_fields) - set(scored_fields)),
        "scoring_note": "A wrong non-null value is counted as FN only, matching the previously published aggregate metrics.",
        "overall": overall,
        "fields": fields,
        "files": file_results,
    }
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    with CSV_OUT.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["document", "category", "tp", "fp", "fn", "tn", "accuracy", "precision", "recall", "f1"])
        writer.writeheader()
        for result in file_results:
            writer.writerow({key: result[key] for key in writer.fieldnames})
    print(OUT)
    print(CSV_OUT)

if __name__ == "__main__":
    main()
