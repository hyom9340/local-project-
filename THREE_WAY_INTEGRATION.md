# Three-way local integration

This isolated copy combines the existing OCR-to-Label-Studio workflow with the two downloaded local projects:

```text
PaddleOCR-v3.x native observer → OCR/Layout/XY-Cut evidence
SAM rules                      → typed key-field rules and total rule
Existing workflow              → image contract, predictions, review and export
```

The integration entry point is `three_way_pipeline.py`.

## Run local rules on existing OCR

```powershell
python three_way_pipeline.py `
  --ocr-json runs/initial/local_raw/ti-photo-29-p1.json `
  --output runs/initial/combined-ti-photo-29
```

The result includes `ocr_lines`, geometry-based `rows`, `row_id`, source line IDs, typed field candidates, rule status, and `ground_truth: false`.

## Run the PaddleOCR-v3.x observer

```powershell
python three_way_pipeline.py `
  --native-paddle `
  --image <normalized-image> `
  --output runs/initial/combined-native
```

The external Paddle project is read from its default path. Use `--paddle-root` to point to another checkout. Its native output is stored inside the trial output and is not modified.

## Row reconstruction

`scripts/row_rebuilder.py` clusters OCR boxes by vertical center, orders boxes left-to-right, and emits stable `row_id` values and source `line_ids`. A row ID is an evidence link; it is not automatically asserted to be a purchased item. Item classification remains a separate rule and must be reviewed in Label Studio.

## Ground truth rule

Every result created by this integration is a prediction. It can be imported into the isolated Label Studio project, edited by a reviewer, and exported through `export_trial_annotations.py`. Only a reviewed annotation should later be promoted to ground truth.

## Three-way comparison output

After producing the separate outputs, create a traceable comparison file:

```powershell
python combine_three_way.py `
  --azure runs/initial/azure_raw/ti-photo-29.json `
  --local runs/initial/combined-ti-photo-29/local_rules.json `
  --native runs/initial/combined-native/paddle_native_observer.json `
  --output runs/initial/combined-ti-photo-29/three_way_comparison.json
```

The comparison keeps every source, exposes exact typed values, and marks a
field `agreed` only when the available predictions are identical. Any conflict
is `needs_review`; agreement is never promoted automatically to ground truth.

## Current limitation

The native Paddle observer and the local rule adapter are reproducible outputs.
The comparison layer is intentionally conservative: it does not select a
winner or calculate accuracy until Label Studio annotations are manually
reviewed and exported.
