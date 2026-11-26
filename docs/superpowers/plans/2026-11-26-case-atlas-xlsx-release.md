# Case Atlas XLSX Release Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Preserve CSV source files, add matching XLSX workbooks to the data room, and deliver all filtered releases as valid XLSX downloads.

**Architecture:** Use `openpyxl` to convert generated CSVs into XLSX files and to emit filtered release workbooks. Keep the existing catalog, source hashing, release decisions, and persistent artifact lifecycle. Update HTTP download headers and operator-facing documentation.

**Tech Stack:** Python 3.12, `openpyxl`, `unittest`, Docker.

**Spec:** `docs/superpowers/specs/2026-11-26-case-atlas-xlsx-release-design.md`

## Global Constraints

- Never alter original CSV files during export.
- Only catalogued CSV files and columns can be released.
- Date filtering remains inclusive and uses the catalogued date field.
- No facilitator files are mounted into the consultant AnythingLLM instance.
- Release artifacts and SQLite remain in persistent storage outside Git.
- XLSX must be a valid workbook, not a file renamed from CSV.

## Review Focus

- Identifiers with leading zeros or numeric-looking values remain text in cells: test the converter and release exporter with representative string values.
- Empty result sets retain approved headers and row count zero: test release XLSX workbook.
- Any export failure removes temporary/final partial artifacts: preserve existing cleanup tests and adapt extensions.
- Download headers accurately identify XLSX bytes and extension: test through HTTP integration.
- Re-running the Data Room generator regenerates both formats reproducibly: test CSV/XLSX presence and workbook content from generated data.

---

### Task 1: XLSX conversion and release artifacts

**Files:**
- Modify: `release_service/exporter.py`
- Modify: `release_service/service.py`
- Modify: `release_service/http_api.py`
- Modify: `tests/test_exporter.py`
- Modify: `tests/test_release_service.py`
- Modify: `tests/test_http_api.py`
- Create: `requirements.txt`
- Modify: `Dockerfile.release`

**Interfaces:**
- `export_xlsx(source_dir: Path, artifact_dir: Path, scope: dict[str, Any]) -> tuple[Path, str, int]` returns XLSX path, artifact SHA-256, and exported row count.
- Release metadata retains the existing database schema and source filename; artifact filename ends in `.xlsx`.

- [x] Write tests that open filtered/empty release files with `openpyxl`, verify only approved columns/rows, and verify temporary artifacts are cleaned up on invalid source rows.
- [x] Run targeted tests and confirm failures because exporter still writes CSV.
- [x] Implement workbook creation with write-only rows and text cell values; atomically replace the temporary `.xlsx`.
- [x] Update service calls to use XLSX exporter and HTTP headers to XLSX MIME/name.
- [x] Add `openpyxl` dependency to `requirements.txt` and install it in `Dockerfile.release`.
- [x] Run exporter, service, and HTTP tests.

### Task 2: Base Data Room XLSX copies

**Files:**
- Modify: `99_Facilitador/gerar_data_room.py`
- Modify: `tests/test_data_room_generation.py` (create)
- Modify: `99_Facilitador/README.md`

**Interfaces:**
- `csv_to_xlsx(csv_path: Path, xlsx_path: Path) -> None` creates a one-sheet workbook named `Dados` that preserves header and field values as text.

- [x] Write tests for CSV/XLSX paired generation, workbook readability, and preserved header/representative values.
- [x] Run the test and confirm the XLSX copy generation is absent.
- [x] Add conversion after generation of CSV sources and document both extensions.
- [x] Run the generator in a temporary output directory and verify all 15 CSV/XLSX pairs.

### Task 3: Documentation and repository readiness

**Files:**
- Modify: `README.md`
- Modify: `release_service/README.md`
- Modify: `docs/fluxo-liberacao-de-dados.md`
- Modify: `00_Para_Consultores/data_room/README.md`
- Modify: `00_Para_Consultores/index.html`
- Modify: `99_Facilitador/README.md`
- Modify: `99_Facilitador/guia_facilitador.md`

- [x] Update API examples, release flow, local dependencies, file-format guidance, and public repository wording.
- [x] Run the full unittest suite and the Data Room consistency verifier.
- [x] Generate the 15 XLSX siblings in the repository data room and open every workbook with `openpyxl` read-only mode.
- [x] Review `git diff`, confirm no secrets or real user data are included, commit on a branch, and push the requested synchronization to GitHub.
