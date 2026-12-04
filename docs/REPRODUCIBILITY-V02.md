# Reproduce PERSONA v0.2 research and review assets

From the repository root, install the locked backend research dependencies with uv sync --project backend --locked --group research. On Windows, set $env:PYTHONPATH to the absolute backend path and $env:OPENBLAS_NUM_THREADS and $env:OMP_NUM_THREADS to 1. See REPRODUCIBILITY.md for the specific public archival files and mappings. Keep all case-level inputs outside the repository.

```powershell
python scripts/import_ipip.py --check
python scripts/prepare_translations.py --check
python scripts/prepare_assets.py --check
uv run --project backend python -m research.archive_ipip120 --input PATH_TO_PINNED_PREFIX --out PATH_TO_PRIVATE_CSV
uv run --project backend python -m research.empirical --csv PATH_TO_PRIVATE_CSV
uv run --project backend python -m research.adaptive_v02 --kind synthetic --out research/results/v02/adaptive-synthetic.json
uv run --project backend python -m research.adaptive_v02 --kind empirical --csv PATH_TO_PRIVATE_CSV --out research/results/v02/adaptive-empirical.json
uv run --project backend python -m research.profile_models --csv PATH_TO_PRIVATE_CSV
uv run --project backend --with matplotlib python scripts/research_figures.py
```

Calibration resumes from validated per-domain artifacts. The adaptive benchmark checkpoints after each seed and rejects changes to its source or configuration. Each evidence file preserves its type-specific scope. Synthetic RMSE uses true latent input. Empirical replay uses shared-item full-bank EAP agreement and leaves independent validity open.

The original 2D artwork is drawn as SVG. Install the locked backend and web dependencies and run from the repository root.

```powershell
uv run --project backend python scripts/editorial_illustrations.py --out assets/character-vectors
node apps/web/scripts/rasterize-characters.mjs assets/character-vectors PATH_TO_RASTER_STAGE
uv run --project backend python scripts/prepare_assets.py --editorial PATH_TO_RASTER_STAGE
uv run --project backend python scripts/contact_sheet.py --out PATH_TO_CONTACT_SHEET
uv run --project backend python scripts/prepare_assets.py --check
```

Review the 17 characters together. Verify the artwork in the landing page, web and PDF reports and the private share-card download. Check that changing the avatar leaves the result payload identical.

The transfer sensitivity uses the 300-item response file, its codebook and the author workbook from the same source catalog. Pin the first 1,200,000 response-file bytes (SHA-256 4455b2d5bc289a16eee42a9136eba21e422e131a5dffbb4cac3a40dcd85845f3). The 300-item codebook SHA-256 is b72ea04065dbc98c70ac69a6aa5bc58dd8896dcd33902b8d44930c58351cdb96. Install xlrd for workbook verification in a separate research environment.

```powershell
python scripts/map_archive_replication.py --workbook PATH_TO_AUTHOR_WORKBOOK
uv run --project backend python -m research.replication --csv PATH_TO_PRIVATE_CSV --prefix PATH_TO_300_PREFIX --codebook PATH_TO_300_CODEBOOK
```
