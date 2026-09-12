# Tax Invoice OCR → Label Studio

[中文版 README](README.zh-CN.md)

Local, review-first extraction of Australian tax-invoice and receipt key fields. PaddleOCR identifies text and coordinates, rule-based extraction proposes fields, and Label Studio imports them as **editable annotations**. A reviewer can correct the label, bounding box, and value before exporting structured data.

The repository includes source code, bilingual documentation, tests, a labeling template, and one Coles receipt example. Bulk source data, environments, model caches, and historical annotations are excluded. `.gitignore` covers the documented local directories; review custom output locations before committing them.

## Scope and prerequisites

This project supports local PNG, JPG, and JPEG images. It produces OCR evidence, complete item-row proposals, editable annotations, previews, and structured exports. It does not directly process PDFs, merge multipage documents, train a field model, calculate extraction accuracy, or make tax decisions. Import, review, and export in Label Studio are manual steps.

| Component | Current setup |
| --- | --- |
| Platform | Primarily tested on Windows; launchers use PowerShell and BAT |
| Python | 64-bit Python 3.10; check with `py -3.10 --version` |
| OCR dependencies | Lock snapshot: PaddleOCR 3.7.0 and PaddlePaddle 3.3.1 |
| Label Studio | Lock snapshot: 1.23.0, installed in a separate environment |
| Hardware | CPU workflow; GPU setup is not provided |
| Network | Required for dependency installation and initial model retrieval |
| Local service | Port 8080, bound to 127.0.0.1 |

Run commands from the repository root. PowerShell 7 is recommended for the UTF-8 scripts; Windows PowerShell 5.1 may misinterpret non-ASCII comments in files without a BOM. If script execution is blocked, `Set-ExecutionPolicy -Scope Process Bypass` applies only to the current shell.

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

OCR and the Label Studio task use the same normalized image bytes, embedded as a data URL. The preview draws boxes and labels on that image, so the preview file itself is not byte-identical. The validator checks the embedded image hash, EXIF orientation, dimensions, region coordinates, labels, and transcription configuration. Actual UI rendering still requires visual inspection.

Normalization applies EXIF orientation, converts to RGB, and downsizes to a maximum side of 1280 pixels by default. A sideways photo without correct EXIF is not automatically corrected. OCR orientation classification, unwarping, and text-line rotation are disabled to preserve coordinates.

## Field contract

The current schema has 14 fields:

`document_number`, `total_cost`, `seller_business_name`, `date_of_expense`, `date_of_issue`, `line_items`, `paid`, `is_total_cost_equal_to_or_higher_than_1000`, `seller_abn`, `gst`, `payment_due_date`, `payment_options`, `buyer_identity`, and `taxable_sale_extent`.

See [docs/FIELD_SCHEMA.md](docs/FIELD_SCHEMA.md) for field meanings and review rules. The Label Studio configuration is [label-studio/keyfields_label_config.xml](label-studio/keyfields_label_config.xml).

| Field | Structured type | Meaning |
| --- | --- | --- |
| `document_number` | string | Invoice or receipt number |
| `total_cost` | string | Original total text, such as `$38.11` |
| `seller_business_name` | string | Seller business name |
| `date_of_expense` | string | Expense, purchase, or transaction date text |
| `date_of_issue` | string | Issue date text |
| `line_items` | string[] | Complete item rows, including visible quantities and amounts |
| `paid` | boolean / null | Paid, unpaid, or unknown |
| `is_total_cost_equal_to_or_higher_than_1000` | boolean / null | Whether the total is at least 1000 |
| `seller_abn` | string | ABN text with original spacing |
| `gst` | string | GST amount and inclusion statement, joined with semicolons |
| `payment_due_date` | string | Due date text |
| `payment_options` | string | Detected payment-method text |
| `buyer_identity` | string | Buyer identity text |
| `taxable_sale_extent` | string | Explicit taxable-extent evidence |

Missing strings are `""`, missing item lists are `[]`, and unknown booleans are `null`. Amounts and dates remain text. `line_items` is not an array of objects with description/quantity/cost subfields. `document_type` is not in this schema.

## Quick start

After cloning, use the one-time setup command. It creates separate OCR and Label Studio environments and installs the locked packages:

```powershell
& .\setup.ps1
```

Use `& .\setup.ps1 -SkipLabelStudio` when only OCR is needed. It requires 64-bit Python 3.10 available as `py -3.10`.

The equivalent manual OCR setup is:

```powershell
py -3.10 -m venv .venv-ocr
& .\.venv-ocr\Scripts\python.exe -m pip install -r requirements-ocr.lock.txt
& .\.venv-ocr\Scripts\python.exe -m pip check
```

Run the supplied one-image pipeline:

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\run_pipeline.py
```

Process your own image:

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\run_pipeline.py --image "D:\Invoices\receipt.jpg" --output-root ".\demo\pipeline-output-custom"
```

`demo/run_demo.ps1` wraps the single-image entry point and accepts `-Image`, `-OutputRoot`, and `-Limit`.

### Batch input and output

Use the dedicated batch wrapper with a folder of PNG/JPG/JPEG files. It scans direct child files only. Every invocation creates a timestamped run below `-OutputRoot`:

```powershell
& .\demo\run_batch.ps1 -InputFolder "D:\Invoices\incoming" -OutputRoot ".\demo\batch-output" -Limit 100
```

The import file is written to `demo\batch-output\run_<timestamp>\annotations\labelstudio_import.json`. The equivalent Python command is:

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\run_pipeline.py --image "D:\Invoices\incoming" --output-root ".\demo\batch-output" --limit 100
```

The lower-level three-command workflow is:

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\normalize_invoice_batch.py ".\data\raw" ".\demo\demo-output\batch-01\normalized" --manifest ".\demo\demo-output\batch-01\normalization.manifest.json" --max-side 1280
& .\.venv-ocr\Scripts\python.exe .\scripts\run_keyfields_ocr.py ".\demo\demo-output\batch-01\normalized" --output-dir ".\demo\demo-output\batch-01\annotations" --limit 10
& .\.venv-ocr\Scripts\python.exe .\scripts\validate_keyfields_import.py ".\demo\demo-output\batch-01\annotations\labelstudio_import.json" ".\label-studio\keyfields_label_config.xml"
```

The output `labelstudio_import.json` uses top-level `annotations`, not `predictions`. Each region has an editable `transcription` value in the Label Studio region list.

Batch inputs are direct files, not recursively discovered. The pipeline copies and normalizes every supported input file, then applies `--limit` to OCR; the manifest may list more files than the generated task count. Avoid duplicate stems such as `receipt.jpg` and `receipt.png`, because raw results and previews use the stem as their filename.

## Output files

The Python entry point defaults to `demo/pipeline-output/run_<timestamp>/`; the PowerShell wrapper defaults to `demo/demo-output/`.

```text
run_<timestamp>/
├── input/                         Copied input
├── normalized/                    Image used for OCR and labeling
├── normalization.manifest.json    Source/output hashes, sizes, EXIF
├── pipeline-report.json           normalize / ocr / validate status
└── annotations/
    ├── labelstudio_import.json    File to import
    ├── structured_outputs.json    OCR snapshot and field_status
    ├── raw/                       OCR lines and field evidence
    └── previews/                  Images with boxes and labels
```

`passed` means the local pipeline and format checks completed. It does not mean UI import, review, or accuracy evaluation completed. `structured_outputs.json` is an initial snapshot and does not update after edits in Label Studio.

## Label Studio review

Create a separate Label Studio environment in the cloned repository. Its database, uploaded documents, and media are ignored by Git, so every clone has an independent local instance:

```powershell
py -3.10 -m venv .venv-labelstudio
& .\.venv-labelstudio\Scripts\python.exe -m pip install -r requirements-labelstudio.lock.txt
& .\.venv-labelstudio\Scripts\python.exe -m pip check
& .\demo\start_demo.ps1
```

Open [local Label Studio](http://localhost:8080) and create your own local account when prompted. There are no bundled credentials. `demo/START_DEMO.bat` also launches the service; it does not run OCR.

The launcher reuses a healthy service already on port 8080 without checking its database location. If you see old projects, verify which instance is running. The repository launcher still requires its `.venv-labelstudio` environment to exist.

1. Create a dedicated project. In Settings → Labeling Interface, paste the complete contents of `label-studio/keyfields_label_config.xml` into the code editor and save. The task JSON does not install the project's Labeling Interface, so an incompatible project cannot display these fields correctly.
2. Review the generated preview images before import.
3. Import `labelstudio_import.json`.
4. Open a task, select its imported annotation, and inspect the Regions list. Correct labels, boxes, and `transcription` values. `item_group` is an auxiliary item-row number.
5. Mark a field absent only after checking the complete document. Save, submit, or update the annotation using the available UI action.
6. Export reviewed tasks as native Label Studio JSON, retaining task IDs, annotations, and result records, then convert them:

```powershell
& .\.venv-ocr\Scripts\python.exe .\scripts\export_reviewed_keyfields.py ".\demo\demo-output\reviewed-export.json" ".\demo\demo-output\reviewed-fields.json"
```

If the UI cannot save the Labeling Interface, copy an Access Token from Label Studio's Account & Settings page and create a compatible project plus import all tasks through the local API:

```powershell
$env:LABEL_STUDIO_API_KEY = "your local Access Token"
& .\.venv-ocr\Scripts\python.exe .\scripts\import_to_label_studio.py `
  ".\demo\batch-output\run_<timestamp>\annotations\labelstudio_import.json" `
  --title "Tax Invoice OCR Review"
```

The script prints the created project URL. Keep the token only in the current terminal environment and never commit it.

For a one-command batch run plus compatible-project creation, start Label Studio, obtain an Access Token, then run:

```powershell
& .\demo\run_batch_and_import.ps1 `
  -InputFolder "D:\Invoices\incoming" `
  -OutputRoot ".\demo\batch-output" `
  -Limit 100
```

Set `$env:LABEL_STUDIO_API_KEY = "your local Access Token"` before running it. The script starts Label Studio, completes local OCR and validation, then creates a new project and imports that run's `labelstudio_import.json`.

Imported annotations are OCR drafts and carry `meta.annotation_origin: ocr_draft_needs_review`; do not use them as training truth until they have been reviewed.

The origin marker does not automatically change after review. The converter reads non-cancelled annotations and **cannot distinguish imported OCR drafts from human-reviewed annotations**. It does not filter by that marker. Export only tasks you have reviewed and maintain review records separately. Annotation counts or completion status alone do not prove review.

Each output record has `task_id`, `annotation_id`, `fields`, `confirmed_absent`, and `evidence`. Each annotation is exported separately; reviewer outputs are not merged. Evidence retains field name, transcription, region ID, and rectangle percentages. Prediction-only tasks produce no converted records.

## Annotation contract

Tasks contain `data.image`, `annotations`, and `meta`. Each region uses one shared `id` across the following result records, all targeting `image`:

| Control | Type | Value |
| --- | --- | --- |
| `bbox` | `rectangle` | x, y, width, height, rotation |
| `label` | `labels` | Field name in a labels array |
| `transcription` | `textarea` | String in a text array |
| `item_group` (optional) | `textarea` | Item-row number |

Coordinates are image percentages between 0 and 100. Keep the XML, generator, validator, and exporter aligned when changing controls. This project's validator requires annotations and rejects predictions or mixed imports; that is a project convention, not a claim that all Label Studio prediction workflows prevent editing.

## Repository layout

| Path | Purpose |
| --- | --- |
| `scripts/run_pipeline.py` | One-image normalization, OCR, annotation generation, and validation |
| `scripts/run_keyfields_ocr.py` | OCR result extraction and Label Studio annotation generation |
| `scripts/normalize_invoice_batch.py` | Image normalization and manifest generation |
| `scripts/validate_keyfields_import.py` | Import-contract validation |
| `scripts/export_reviewed_keyfields.py` | Reviewed annotation export |
| `scripts/keyfields_schema.py` | Versioned 14-field contract |
| `scripts/run_optimized_region_trial.py` | Geometry grouping and conservative extraction still used by the current runner |
| `scripts/run_tax_invoice_trial.py` | Historical base rules still required by that module; do not remove |
| `start-label-studio.ps1`, `serve-label-studio.py` | Service environment, data paths, and loopback listener |
| `label-studio/` | Label Studio configuration |
| `tests/` | Deterministic extraction and contract tests |
| `docs/` | Field schema and design notes |
| `demo/selected-input/` | One small example invoice used by the reproducibility check |

## Validation

Run the regression suite:

```powershell
& .\.venv-ocr\Scripts\python.exe -B .\tests\test_regressions.py
```

The tests cover schema/template alignment, editable values, GST and date handling, item grouping, boolean fields, the $1,000 threshold, and reviewed export behavior.

These synthetic OCR/export tests do not download models or measure real-document accuracy. For an end-to-end acceptance check, run a real image, inspect the preview, import the annotation, edit a value in the UI, save, and verify it in an exported native JSON.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Missing OCR or Label Studio environment | Create the corresponding environment in the repository root; keep dependencies separate |
| Dependency installation failure | Verify Python 3.10, network access, and wheel compatibility; retain the pip error before changing pinned versions |
| Slow first OCR run | Model download and initialization may be in progress; inspect logs |
| PowerShell parse errors around Chinese comments | Use PowerShell 7; Windows PowerShell 5.1 can misread UTF-8 without BOM |
| Sideways image or misplaced boxes | Check normalized pixels; correct orientation and rerun OCR rather than rotating only the UI |
| Labels visible but values missing | Check the project/annotation, editable per-region transcription control, and matching textarea region IDs |
| Export `KeyError: id` | Use native JSON exported by Label Studio, not the pre-import OCR file |
| `Threshold contradicts total_cost` | Update the threshold after editing total, or remove its old region so export derives it from total |
| `Unrecognized boolean evidence` | Use `true` or `false`; remove the boolean region when unknown instead of submitting empty text |
| Evidence and confirmed absence conflict | Remove incorrect evidence or uncheck absence |
| Unexpected existing projects | A different Label Studio service may already occupy port 8080 |

The validator uses `assert`; do not run it with `python -O`, which disables those checks.

## Data, backup, and Git

The repository launcher configures `data/app/` for application data and `data/source/` as the local-file root. Default OCR imports embed images and do not require cloud storage. Logs are `label-studio.out.log` and `label-studio.err.log`; the PID is stored in `label-studio.pid`.

Back up application data, referenced images, and native JSON exports. Structured field exports alone are not a complete Label Studio backup. Closing the browser does not stop the service; verify the process recorded in the PID file before stopping it.

Use `git status --short` and `git ls-files --others --exclude-standard` before publishing. The sample at `demo/selected-input/ti-photo-13.jpg` is included; `.gitignore` does not detect or redact private receipts placed elsewhere. No open-source license has been selected; the maintainer should add LICENSE when choosing reuse terms.

## Development and reproducibility

Start field changes in `scripts/keyfields_schema.py`, then update the XML, extraction rules, generator/validator, and exporter. Add focused regression cases and inspect real-image geometry in a separate trial project.

Lock files record the development environment. Tests and an OCR run have passed on the development machine, and the clean upload copy's tests were run using the existing OCR environment. A complete clean-machine reinstall has not been validated. Model names are selected by the current PaddleOCR defaults, and model file hashes are not pinned. Downloaded models, platform differences, and library compatibility can affect output; region IDs, paths, and timestamps naturally differ.

## Limits

This is a human-in-the-loop OCR baseline, not a trained accounting or tax-decision system. OCR text, grouping, and field proposals can be incorrect. Review every annotation before using it as training data or accounting evidence.

Observed gaps include split receipt-number detection, ABN text merged with a preceding word, expense-date omission, APPROVED not mapping automatically to paid, and weight continuation lines becoming extra items. Complex layouts and multiline buyer details require review. Package weight is not necessarily purchased quantity, and GST must not be guessed from the total. The release aims to reproduce the workflow and data contract, not byte-identical cross-machine results or a measured dataset-wide accuracy level.

