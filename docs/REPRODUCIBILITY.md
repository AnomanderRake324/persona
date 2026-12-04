# Reproducibility

Regenerate the original banks from the versioned IPIP scoring table snapshots with `python scripts/import_ipip.py`. Run the same command with `--check` to compare exact bytes and hashes. New snapshots require a new bank version if content or keys change.

## Seeded simulation and validation
From the repository root on Windows PowerShell:

```powershell
uv sync --project backend --locked --group research
$env:PYTHONPATH = (Resolve-Path backend).Path
$env:OPENBLAS_NUM_THREADS = '1'
uv run --project backend python -m research.simulation --seed 718 --recovery-n 1600 --cat-n 150 --out research/runs/grm-cat-seed-718.json
uv run --project backend python -m research.validation --csv PATH_TO_REVIEWED_DISCOVERY_CSV --config research/config/exploratory.json --out research/runs/exploratory.json
uv run --project backend python -m research.validation --csv PATH_TO_REVIEWED_HOLDOUT_CSV --config research/config/confirmatory.json --out research/runs/confirmatory.json
uv run --project backend python -m research.calibrate --csv PATH_TO_REVIEWED_CSV --config research/config/exploratory.json --domain O --artifact-version study-v1 --provenance empirical-research --out research/runs/grm-o.json
```

On POSIX shells use `export PYTHONPATH="$PWD/backend" OPENBLAS_NUM_THREADS=1`. The simulation artifact includes seeds, calibration values, program version labels, solver convergence trace and test policy. The cohort CLI records input and configuration hashes and retains only aggregate outputs. Use a `column_map` in the preregistered JSON to map canonical PERSONA item IDs to dataset fields. CSV values are unkeyed integers in 1–5. Complete-case exclusion is recorded. To add retest and validity studies, set `pairing_column` and `reference_columns`, and pass `--retest-csv` where applicable. Group analyses use `group_column` and exactly two planned groups. Apply appropriate disclosure protection to any small cohort outputs.

The Gaussian CFA and invariance implementation are continuous-response approximations. The DIF routine uses a keyed rest-score proxy, nested ordinal logistic effects, and within-domain Benjamini–Hochberg adjustment. Externally validate suitability and missingness. Use confirmatory ordinal threshold invariance and anchor purification as separate study work.

## Benchmark workload
From backend with an isolated database in DATABASE_URL run `uv run python ../scripts/benchmark.py --iterations 80 --workers 4 --workload 15`. Record the hardware, database, process environment and wall-clock timing scope. For a production Next.js build, start both services and run `node tests/performance.mjs` from apps/web. It measures five Chromium contexts per viewport with no bandwidth or CPU throttling. The browser metrics are synthetic local timings.

## Archived IPIP-NEO-120 prefix
Download the author's IPIP120.dat prefix and use the frozen analysis plan in research/config/johnson-prefix-plan.md. The author workbook and codebook hashes are recorded in research/config/johnson-ipip120-map.json. The optional xlrd verification rechecks both recorded inputs and derives item positions from keyed wording.

```powershell
curl.exe -fsSL --range 0-1199999 https://osf.io/download/q9jrh/ -o IPIP120-prefix.dat
curl.exe -fsSL https://osf.io/download/yk3fd/ -o IPIP-NEO-ItemKey.xls
curl.exe -fsSL https://osf.io/download/hgm7n/ -o DAT120.doc
uv run --project backend --with xlrd==2.0.2 python scripts/verify_archive_mapping.py --workbook IPIP-NEO-ItemKey.xls --codebook DAT120.doc
$env:PYTHONPATH = (Resolve-Path backend).Path
$env:OPENBLAS_NUM_THREADS = '1'
uv run --project backend python -m research.archive_ipip120 --input IPIP120-prefix.dat --out research/runs/mapped-private.csv
uv run --project backend python -m research.validation --csv research/runs/mapped-private.csv --config research/config/johnson-prefix.json --out research/runs/johnson-prefix-exploratory.json
uv run --project backend python -m research.calibrate --csv research/runs/mapped-private.csv --config research/config/johnson-prefix.json --domain C --artifact-version johnson-prefix-c-v1 --provenance empirical-research --out research/runs/johnson-prefix-grm-c.json
```

Keep source downloads and mapped participant rows outside version control.
