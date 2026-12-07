# Tax Invoice OCR → Label Studio

[中文版 README](README.zh-CN.md)

Local, review-first extraction of Australian tax-invoice and receipt key fields. PaddleOCR identifies text and coordinates, rule-based extraction proposes fields, and Label Studio imports them as **editable annotations**. A reviewer can correct the label, bounding box, and value before exporting structured data.

The repository contains code and small non-sensitive examples only. Invoice images, model files, Label Studio databases, and generated runs are ignored by Git.

## Workflow

```text
invoice image
  → physical image normalization
  → PaddleOCR text + coordinates
  → 14-field extraction and item-row grouping
  → editable Label Studio annotations
  → human review
  → reviewed structured export
```

The image used for OCR, the preview, and the Label Studio task is byte-identical. The import validator checks the image hash, EXIF orientation, dimensions, region coordinates, labels, and editable transcription values before import.

## Field contract

The current schema has 14 fields:

`document_number`, `total_cost`, `seller_business_name`, `date_of_expense`, `date_of_issue`, `line_items`, `paid`, `is_total_cost_equal_to_or_higher_than_1000`, `seller_abn`, `gst`, `payment_due_date`, `payment_options`, `buyer_identity`, and `taxable_sale_extent`.

See [docs/FIELD_SCHEMA.md](docs/FIELD_SCHEMA.md) for field meanings and review rules. The Label Studio configuration is [label-studio/keyfields_label_config.xml](label-studio/keyfields_label_config.xml).

## Quick start

Use Python 3.10. Create an OCR environment and install the locked dependencies:

```powershell
py -3.10 -m venv .venv-ocr
& .\.venv-ocr\Scripts\python.exe -m pip install -r requirements-ocr.lock.txt
```

Run the supplied one-image pipeline:

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\run_pipeline.py
```

Or process a directory explicitly:

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\normalize_invoice_batch.py <input-dir> <normalized-dir> --manifest <manifest.json>
& .\.venv-ocr\Scripts\python.exe .\scripts\run_keyfields_ocr.py <normalized-dir> --output-dir <annotation-dir> --limit 10
& .\.venv-ocr\Scripts\python.exe .\scripts\validate_keyfields_import.py <annotation-dir>\labelstudio_import.json .\label-studio\keyfields_label_config.xml
```

The output `labelstudio_import.json` uses top-level `annotations`, not `predictions`. Each region has an editable `transcription` value in the Label Studio region list.

## Label Studio review

Create a separate Label Studio environment in the cloned repository. Its database, uploaded documents, and media are ignored by Git, so every clone has an independent local instance:

```powershell
py -3.10 -m venv .venv-labelstudio
& .\.venv-labelstudio\Scripts\python.exe -m pip install -r requirements-labelstudio.lock.txt
& .\demo\start_demo.ps1
```

1. Create a dedicated Label Studio project using `label-studio/keyfields_label_config.xml`.
2. Review the generated preview images before import.
3. Import `labelstudio_import.json`.
4. Correct field labels, boxes, and values in the region list. Mark a field absent only after checking the complete document.
5. Export the reviewed Label Studio tasks, then convert them:

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\export_reviewed_keyfields.py <label-studio-export.json> <reviewed-fields.json>
```

Imported annotations are OCR drafts and carry `meta.annotation_origin: ocr_draft_needs_review`; do not use them as training truth until they have been reviewed.

## Repository layout

| Path | Purpose |
| --- | --- |
| `scripts/run_pipeline.py` | One-image normalization, OCR, annotation generation, and validation |
| `scripts/run_keyfields_ocr.py` | OCR result extraction and Label Studio annotation generation |
| `scripts/normalize_invoice_batch.py` | Image normalization and manifest generation |
| `scripts/validate_keyfields_import.py` | Import-contract validation |
| `scripts/export_reviewed_keyfields.py` | Reviewed annotation export |
| `scripts/keyfields_schema.py` | Versioned 14-field contract |
| `label-studio/` | Label Studio configuration |
| `tests/` | Deterministic extraction and contract tests |
| `docs/` | Field schema and design notes |
| `scripts/legacy/`, `archive/` | Historical material; not part of the current runtime path |

## Validation

Run the regression suite:

```powershell
& .\.venv-ocr\Scripts\python.exe .\tests\test_regressions.py
```

The tests cover schema/template alignment, editable values, GST and date handling, item grouping, boolean fields, the $1,000 threshold, and reviewed export behavior.

## Limits

This is a human-in-the-loop OCR baseline, not a trained accounting or tax-decision system. OCR text, grouping, and field proposals can be incorrect. Review every annotation before using it as training data or accounting evidence.
