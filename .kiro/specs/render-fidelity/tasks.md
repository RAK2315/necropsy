# Implementation Plan: render-fidelity

## Overview

The plan follows the design's Task Order Sketch (13 tasks), one commit per task, in the same order. Python throughout (the design uses Python). Each leaf task below is one commit. The design's task number maps to a leaf number here as: 1 to 1.1, 2 to 2.1, 3 to 3.1, 4 to 3.2, 5 to 4.1, 6 to 4.2, 7 to 5.1, 8 to 5.2, 9 to 6.1, 10 to 7.1, 11 to 7.2, 12 to 7.3, 13 to 8.1. The top-level numbers only group them, because the task format needs two levels.

### What changed from the design's sketch

- Leaf numbering as above. Order and scope of the 13 tasks are unchanged.
- The design says task 2 finds the pinned expectations "by running the suite". The rules reserve the full suite (21 to 27 minutes) for the final task, so tasks 2.1, 5.1, 5.2, 6.1, 7.1 and 7.2 find pinned expectations by `grep` for the file names and field names, then run the named test files one at a time.
- Task 6.1 (real corpus) also gets a never-raises Hypothesis test for the new `render_comparison` helper, because it takes arbitrary file bytes. The design says "never raises" for it but lists no test.
- Task 7.2 re-runs `python -m tools.real_corpus` and requires that the two regenerated files differ from the 6.1 commit only by added `reading` and `trailer` keys, or not at all (Requirement 8.9). The design's measurement plan states this expectation but assigns it to no task.
- Task 8.1 adds the `public/` check against the parent of the first commit of this spec, the measured MCP sizes with a stated method, and the break-check step.

## Standing rules for every task

These apply to every leaf task. Each task restates only what is specific to it.

- **One commit per task**, made before the next task starts, containing that task's code, tests, regenerated files and, where code changed, the regenerated Power bundle. Stage files by name. The commit subject is `render-fidelity <task number>: <summary> (Requirements <IDs>)`. The body cites each requirement whose expectation the commit changes.
- **Green at every commit.** Never delete, skip or weaken a test. An expectation that a change makes wrong changes in the same task and commit as that change (Decision 15, Requirement 9.2).
- **Power bundle.** In every task that changes `necropsy/` or `web/`, run `python -m tools.build_power` before the commit, then run `tests/test_power.py`, and commit the regenerated bundle files with the task.
- **Single test files.** Run one test file at a time: `python -m pytest <file> -q -p no:cacheprovider > build\out.txt 2>&1`, then read `build\out.txt`. Create `build\` first if it is missing. Do not run the full suite before task 8.1. If the output cannot be read after two attempts, stop and say so.
- **PowerShell 5.1.** Use `;` between statements, never `&&`. Run a script file instead of a long `-c` command. Scratch scripts and snapshots go in `build\` and are not committed.
- **Engine measurement.** Where a task states "engine status/candidates expected 0 differences", run `python -m tools.fc_diff` (read its header for usage) and require 0 differences. If any status moves, stop and report the file, the old status and the new status.
- **Parsers.** Every new parser function gets a Hypothesis test that passes arbitrary bytes and asserts it does not raise and returns its declared success or error type (Requirement 9.4).
- **Scope.** Do not edit `public/` (Requirement 12.6). No path, file name or listing of the sealed evaluation set appears in any tool call, command, file, test, fixture or commit message. Where the set must be mentioned (3.1 and 3.2) it is named only as "the sealed evaluation set". If a task needs a change outside Requirements 1 to 11, stop and report (Requirement 12.8).
- **Stop conditions.** A status change, or a render outcome change for a file outside the task's stated expected diff, stops the work. Report the file name and the change. Do not adjust a test or a comparison to make a result clean.

## Tasks

- [x] 1. Documentation correction
  - [x] 1.1 Correct the Corpus Trace in the engine design
    - Write a script in `build\` that runs `Engine().run` on `mystery_b` and `mystery_i` (both in `spike/samples/`) and prints the total check count of each. Expect 8 and 20. If either differs, leave the file unchanged, report the measured counts and the file, and stop (Requirement 10.6).
    - Edit `.kiro/specs/structure-inference-engine/design.md`, section "Corpus Trace (measured)": the `mystery_b` row ends `| 8 |` instead of `| 4 |`, the `mystery_i` row ends `| 20 |` instead of `| 10 |`. Insert the design's two-sentence note as one paragraph directly after the table and before "Two details from the trace:". Leave the `mystery_h` row and every other cell, requirement and test unchanged.
    - Expected diff: only those two cells and the note in that one file. No picture, payload hash, emitted spec, status or candidate changes, because no code changes. No Power rebuild (no engine or web code).
    - Verify with `git diff` that the diff is exactly two changed cells and one added paragraph. Run the existing test file that asserts the check counts (find it with `grep` for `total_checks`), one file at a time, and make no edit to any test file (Requirement 10.5).
    - Commit message: `render-fidelity 1.1: correct Corpus Trace counts to 8 and 20 (Requirement 10)`.
    - _Requirements: 10.1, 10.2, 10.3, 10.4, 10.5, 10.6_

- [x] 2. TIFF ColorMap as a declared field
  - [x] 2.1 TIFF probe reads `color_map`; closure ignores it; emitter describes it
    - **Before any code change**, record the baseline from the clean tree: write `tests/data/emit_pre_color_map_sha256.json` (SHA-256 of every emitted file of every file in Samples and Real_Corpus, criterion numbers stripped, the method of `tests/test_emit_unchanged_spec.py`), and save in `build\` a snapshot of each file's field list, status and payload. Also save the MCP_Analyse character count of the three palette files before the change.
    - `necropsy/engine/probes.py`: add `TIFF_COLOR_MAP_TAG`, `TIFF_COLOR_MAP_MAX`, `TIFF_COLOR_MAP_NAME` and `_read_color_map(data, order, entry, type_id, n)` with the byte offsets of design Component 1 (entry + 8 for the value field, `I` pointer when `n * 2 > 4`, format `order + f"{n}H"`, 1 to 768 values, type 3 only). Add the `color_map_seen` branch in `_probe_tiff` after the predictor branch and before the `TIFF_ARRAY_NAMES` branch. First tag 320 in directory order only. No rejection, no `values`/`arrays`/`seen_tags` change.
    - `necropsy/engine/closure.py`: add `REPORT_ONLY_FIELDS` and `structural_fields(h)`, and use it in the two Requirement 12 loops (`_check_ranges` and `check_closure`).
    - `necropsy/emit/render.py`: add `DESCRIBED_FIELDS` and `_described(f)` per design Component 6 in `_structure_table` and in `_render_tests`. `layout.py` and every other emit file stay unchanged.
    - Tests: `tests/test_color_map.py` with Property 1 (never raises on `st.binary(max_size=4096)` plus integer order, entry, type and count, returns `None` or one `color_map` record equal to `struct.unpack_from`), Property 2 (engine result equal with and without the record), examples for 1.4 (type 4, count 0, count 769, values outside the file) and 1.5 (bad first entry then a good one), field list unchanged for files with no tag 320, and the corpus sweep of 1.6 and 1.8. `tests/test_emit_color_map.py` with Property 14, the three files' emitted text (description present, no ColorMap value present, equal to the pre-change text once the added lines are removed), and byte-identical emitted text for every other file against the pin file.
    - **Expected diff.** Pictures: none change (the three palette files stay grey until 5.1). Status, termination, candidates, hypothesis keys: 0 differences. Payloads: only `libtiff_palette-1c-8b.tiff`, `goimage_video-001-paletted.tiff` and `goimage_invalid-palette-ref.tiff` gain one `color_map` field entry each. Emitted specs: only those three change, each by one `requirements.md` criterion line and layout entry, one `design.md` structure-table row, one `FIELDS` comment line, and nothing else (Requirement 8.11 and design Open Point 1). Samples payload hashes: unchanged (no Samples file has tag 320).
    - **Measured after.** `python -m tools.fc_diff` for engine status/candidates: expected 0 differences. Compare the `build\` snapshots: only the three files' payloads differ, only by the added field. Check `rejections_omitted` is unchanged for every file. Measure MCP_Analyse sizes of the three files and require each below 30,000 characters.
    - Update in this commit any test that pins the three files' field lists, payloads or emitted text (find them with `grep` for the three file names under `tests/`; likely `tests/test_real_corpus.py`, `tests/test_emit_ranges.py`, `tests/test_emit_tiff.py`). Run each such file, plus `tests/test_data_model.py`, `tests/test_mcp_server.py`, `tests/test_generic.py` and `tests/test_emit_unchanged_spec.py`, one at a time.
    - Run `python -m tools.build_power`, then `tests/test_power.py`.
    - Commit message cites Requirements 1, 7.3, 7.6, 7.7, 8.2, 8.10, 8.11, 8.12, 8.13 and 9.2, and records the three measured MCP_Analyse sizes.
    - _Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 7.3, 7.6, 7.7, 8.2, 8.10, 8.11, 8.12, 8.13, 9.2, 9.4, 9.5, 9.6_

- [x] 3. Sub-byte multi-channel TIFF and the README statement
  - [x] 3.1 Refuse sub-byte multi-channel TIFF in the renderer
    - **Before editing**, capture golden `decode` results from the current code for a spread of argument sets that pass none of the new arguments (used by Property 8's "same as before" clause), and a render snapshot of every file in Samples and Real_Corpus in `build\`.
    - `web/pixels.py`: add the six keyword arguments (`color_map`, `bits_per_sample`, `samples_per_pixel`, `photometric_interpretation`, `image_type`, `image_descriptor`, default `None`) to `decode` and `_decode`. Add step 0 of design 4.2 before the type and geometry checks, with the exact text `no renderer for TIFF with {spp} samples per pixel of {bps} bits each`, and `_is_int` excluding `bool`. No other branch uses the new arguments yet.
    - `web/serialise.py`: pass `bits_per_sample=_int_field(c, "bits_per_sample")` and `samples_per_pixel=_int_field(c, "samples_per_pixel")` to `decode`. The other four are not passed yet.
    - Tests in `tests/test_render_fidelity.py`: Property 7 (BitsPerSample 1 to 7 by SamplesPerPixel 2 to 8, exhaustive, includes 4x4, 4x2, 4x3, with PhotometricInterpretation including 3), Property 8 (arbitrary arguments never raise, typed result, and equal to the golden results when no new argument is passed), the pinned string, the Requirement 6 fixture built in code from the 118-byte table in the design (every header byte, IFD field and pixel byte commented, expectations from the table not from `decode`), an engine plus render test of that fixture (RESOLVED, then the RenderFailure text), the import scan of `web/pixels.py` for `necropsy.engine` (Requirement 7.2), and a corpus test that no Samples or Real_Corpus file gets a RenderFailure under 6.1.
    - **Expected diff.** Pictures: none of the files in Samples and Real_Corpus changes (Requirement 6.7, Decision 11). Payload hashes: unchanged. Emitted specs: unchanged. Only the in-code fixture changes from a grey picture to the RenderFailure.
    - **Measured after.** Compare the `build\` render snapshot with a new one: 0 differences. `python -m tools.fc_diff`: expected 0 differences. Run `tests/test_render_fidelity.py`, `tests/ui/test_render_vs_pillow.py`, `tests/test_data_model.py`, `tests/test_mcp_server.py`, one at a time.
    - Run `python -m tools.build_power`, then `tests/test_power.py`.
    - The fixture is not copied from, derived from or compared with any evaluation file, and no evaluation path appears anywhere.
    - Commit message cites Requirements 6, 7.1, 7.2, 9.3 and 12.4, and states these three things: the case was found on the sealed evaluation set; the sealed evaluation set was not used for development or measurement; it is fixed anyway because showing a wrong picture is the one thing NECROPSY must never do.
    - _Requirements: 6.1, 6.2, 6.3, 6.4, 6.5, 6.6, 6.7, 7.1, 7.2, 7.4, 9.3, 9.5, 9.6, 9.8, 12.2, 12.4_

  - [x] 3.2 README states the sealed-set case
    - Read `README.md` at the repository root first and choose the place that fits its structure (design Open Point 4). Add a short statement that says three things: the case of sub-byte samples with several channels was found on the sealed evaluation set; the sealed evaluation set was not used for development or measurement; it is fixed anyway because showing a wrong picture is the one thing NECROPSY must never do. The text names the set only as "the sealed evaluation set", with no path, file name, count or listing.
    - Expected diff: `README.md` only, by that statement. No picture, payload hash, status or emitted spec changes. No Power rebuild (no engine or web code). Verify with `git diff --stat` that only `README.md` changed, and with a search that the diff contains no `spike/samples/` path.
    - Run any test that reads `README.md` (find with `grep` for `README` under `tests/`), one file at a time. Edit no test.
    - Commit message states the same three things and cites Requirements 9.8 and 12.4.
    - _Requirements: 9.8, 12.4_

- [x] 4. Renderer branches, not yet wired
  - [x] 4.1 `decode` palette branch
    - `web/pixels.py`: add `_decode_tiff_palette` and `_palette_index_failure(idx, map_size)` exactly as design 4.2, with the check order 3.4, 3.10, 3.13 (the `bit_depth` argument of `decode` against `8 × SamplesPerPixel`, also refusing when SamplesPerPixel is not recorded at bits_per_sample 8), 3.1, 3.2, 3.11, 3.6 geometry, 3.3, then Scale16 `v >> 8` with reds at `[0:256]`, greens at `[256:512]`, blues at `[512:768]`, the note text and every RenderFailure text pinned in design 4.4. Insert the step 1 dispatch after the geometry checks and before the existing dispatch. A Palette_TIFF never returns `grey8`.
    - Tests in `tests/test_render_fidelity.py`: Property 3 (exact pixels, 1 to 4096 pixels, any row padding, length 3 times the pixel count), Property 4 (never `grey8`, failure order 3.4, 3.10, 3.13, 3.1, 3.2, 3.11, any `bits_per_sample` 0 to 65535 or `None`, `color_map` 0 to 1024 values), Property 15 (3.13, including bit depth 16 with SamplesPerPixel 1 and bit depth 8 with no SamplesPerPixel), Property 13 (extra refusals, a `bool` in the map, `_palette_index_failure` with `map_size` 1 to 256 and first-index rule), the pinned strings and the palette note, BitsPerSample 1, 2 and 4 refused (Requirement 12.3), and Property 8 re-run. Fixtures built in code, expectations computed from the fixture definition with no tolerance.
    - **Expected diff.** None in any picture, payload hash, status or emitted spec here (amended 8.11: the emitted spec of the palette files changes only in task 2.1, by the color_map description, its criterion line and its layout entry): the Serialiser does not yet pass `color_map` or `photometric_interpretation`, so no corpus render takes the new branch.
    - **Measured after.** Render snapshot of Samples and Real_Corpus equals the one taken before this task: 0 differences. `python -m tools.fc_diff`: 0 differences. Run `tests/test_render_fidelity.py`, `tests/ui/test_render_vs_pillow.py`, one at a time.
    - Run `python -m tools.build_power`, then `tests/test_power.py`.
    - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.6, 3.1, 3.2, 3.3, 3.4, 3.5, 3.7, 3.8, 3.10, 3.11, 3.12, 3.13, 7.4, 8.11, 9.5, 9.6, 12.2, 12.3_

  - [x] 4.2 `decode` 16-bit TGA branches
    - `web/pixels.py`: add `_decode_tga16` per design 4.3 with the step 2 dispatch placed after the existing TIFF branches and before the `SUPPORTED_DEPTHS` check. Colour types 2 and 10 use five-five-five and `v * 255 // 31`, Alpha_Bits only changes the note (strings pinned in design 4.4, including the 2 to 15 case with no failure). Grey types 3 and 11 draw `w & 0xFF` only when Alpha_Bits is 8, otherwise the stated RenderFailure. Row flip derives from bit 5 of `image_descriptor` when passed, else from the existing `bottom_left` argument. Check lengths before slicing.
    - Tests in `tests/test_render_fidelity.py`: Property 5 (exact pixels for Alpha_Bits 0 to 15, either origin, bit 15 either value, note per case), Property 6 (grey low byte at Alpha_Bits 8, failure naming the Alpha_Bits otherwise), short-data failures (4.9 and the grey equivalent), the no-descriptor grey failure, the exact `pillow_rgba16.tga` note ending, and Property 8 re-run.
    - **Expected diff.** None in any picture, payload hash, status or emitted spec: `image_type` and `image_descriptor` are not yet passed, so existing 16-bit TGA files still answer `no renderer for 16-bit pixels`.
    - **Measured after.** Render snapshot equal to the one before this task: 0 differences. `python -m tools.fc_diff`: 0 differences. Run `tests/test_render_fidelity.py`, `tests/ui/test_render_vs_pillow.py`, one at a time.
    - Run `python -m tools.build_power`, then `tests/test_power.py`.
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.8, 4.9, 5.1, 5.2, 5.3, 5.4, 5.6, 7.1, 7.4, 9.5, 9.6, 12.2_

- [x] 5. Wire the renderer and correct the expectations
  - [x] 5.1 Wire the palette; correct the three palette expectations
    - **Before editing**, save a render snapshot of every file in Samples and Real_Corpus in `build\` (note kind, dimensions, bytes hash or failure reason).
    - `web/serialise.py`: add `color_map_for(cand)` per the design (integers only, else `None`) and pass `color_map=color_map_for(c)` and `photometric_interpretation=_int_field(c, "photometric_interpretation")` to `decode`. Do not edit the pixel or size budgets (Requirement 7.5).
    - `tests/ui/test_render_vs_pillow.py`, in this same commit: remove the `render_pending` entries of `goimage_video-001-paletted.tiff` and `libtiff_palette-1c-8b.tiff` so both are compared with Pillow_Render byte for byte with no tolerance; keep the `pillow_fails` entry of `goimage_invalid-palette-ref.tiff`; add a test that its render is a RenderFailure whose reason contains `195` and `768` and that the payload carries `failure` and no `data_b64`; update the comment block to say what is now true. Leave the unused `render_pending` and `no_renderer` branches in the test body.
    - Update any other test that pins the grey render of these three files (find with `grep` for the three file names under `tests/`).
    - Tests: Property 9 for `color_map_for` and `_int_field` in `tests/test_render_fidelity.py` (total, integers only, `to_payload` never raises), a test that the payload carries `color_map` once as one field entry, and the corpus render test of the two palette files.
    - **Expected diff.** Pictures: exactly `libtiff_palette-1c-8b.tiff` (grey8 to rgb8, 157 x 151), `goimage_video-001-paletted.tiff` (grey8 to rgb8, 150 x 103) and `goimage_invalid-palette-ref.tiff` (grey8 to the failure `palette TIFF: ColorMap (tag 320) holds 195 values, 768 required (3 × 2^8)`). Nothing else: every other file's render equals the saved snapshot. Samples payload hashes unchanged. Emitted specs unchanged. Status unchanged.
    - **Measured after.** Compare the render snapshots: only those three files differ. `python -m tools.fc_diff`: 0 differences. Both palette pictures equal Pillow_Render byte for byte (the test asserts it). Check the three payloads still fit the 30,000-character MCP test. Run `tests/ui/test_render_vs_pillow.py`, `tests/test_render_fidelity.py`, `tests/test_data_model.py`, `tests/test_mcp_server.py`, one at a time. If any other file's render changes, stop and report.
    - Run `python -m tools.build_power`, then `tests/test_power.py`.
    - Commit message cites Requirements 2.5, 2.7, 3.6, 3.9, 7.1, 7.6 and 9.2.
    - _Requirements: 2.5, 2.7, 3.6, 3.9, 7.1, 7.5, 7.6, 8.1, 8.7, 9.2, 9.5, 9.6_

  - [x] 5.2 Wire 16-bit TGA; correct the three TGA expectations
    - **Before editing**, save a render snapshot of every file in Samples and Real_Corpus in `build\`.
    - `web/serialise.py`: pass `image_type=_int_field(c, "image_type")` and `image_descriptor=_int_field(c, "image_descriptor")` to `decode`.
    - `tests/ui/test_render_vs_pillow.py`, in this same commit: remove the `no_renderer` entries of `pillow_200x32_la_bl_raw.tga`, `pillow_la.tga` and `pillow_rgba16.tga` so the three are compared with Pillow_Render byte for byte with no tolerance, and update the comment block. Update any other test that pins `no renderer for 16-bit pixels` for these files (find with `grep`).
    - Tests: an end-to-end test that the three files render as in the expected diff (dimensions, kind, pixel bytes of `pillow_rgba16.tga` equal to (172, 0, 255) and (0, 255, 82), note ending text) and that `image_type` and `image_descriptor` come from the candidate's FieldRecords, not from the file bytes.
    - **Expected diff.** Pictures: exactly `pillow_200x32_la_bl_raw.tga` (no picture to grey8, 200 x 32, rows flipped), `pillow_la.tga` (no picture to grey8, 64 x 64, stored order) and `pillow_rgba16.tga` (no picture to rgb8, 2 x 1). Nothing else changes. Hashes, emitted specs and statuses unchanged.
    - **Measured after.** Compare the render snapshots: only those three files differ. `python -m tools.fc_diff`: 0 differences. The three pictures are expected to equal Pillow_Render byte for byte; if a measured result differs, record file, count and cause and do not change the expectation or method (Requirement 8.5). Run `tests/ui/test_render_vs_pillow.py`, `tests/test_render_fidelity.py`, `tests/test_data_model.py`, `tests/test_mcp_server.py`, one at a time.
    - Run `python -m tools.build_power`, then `tests/test_power.py`.
    - Commit message cites Requirements 4.7, 4.10, 5.5, 5.7 and 9.2.
    - _Requirements: 4.7, 4.10, 5.5, 5.7, 7.1, 8.1, 8.7, 9.2, 9.5, 9.6_

- [x] 6. Corpus measurement
  - [x] 6.1 Real-corpus render comparison and regenerated results
    - `tools/real_corpus.py`: add `RENDER_FILES` (the six files of Requirement 8.1) and `render_comparison(path, data)` per design Component 7 (never raises; all keys always present; grey8 expanded to R, G, B by repeating each byte; Pillow refusing the file gives `not_comparable`; dimension mismatch gives `not_comparable`). Only those six rows gain a `render_comparison` key. The `pillow_rgba16.tga` canonical verdict is computed by the unchanged code and stays `mismatch: 2 of 8 canonical bytes differ`, with the new entry beside it. Add the "Render comparison (render-fidelity)" section to `docs/REAL-CORPUS-RESULTS.md` with one row per file.
    - Tests: a Hypothesis test that `render_comparison` does not raise on arbitrary bytes written to a temporary file and returns a dict with all keys; unit tests of the three table situations. Update `tests/test_real_corpus.py` (or whichever file pins the results) in this commit if it pins the regenerated files; do not weaken it.
    - Run `python -m tools.real_corpus`. Compare the new `spike/real_corpus_results.json` with `git show HEAD:spike/real_corpus_results.json` using a `build\` script row by row (statuses, candidates, `pixel_verdicts`, `checks`, notes). Require: every RESOLVED or FAILED status equal (Requirement 8.6); every row other than the six equal except the added key (8.7); the `pillow_rgba16.tga` canonical row equal (8.4).
    - Compare every changed picture with Pillow pixel for pixel. Record in the Markdown section, for any `differing_bytes` above 0, the file name, the count and the cause the author wrote after reading the difference. Never change the comparison method, the expectation or the rendering rule to produce a zero count. `goimage_invalid-palette-ref.tiff` records `ours_failure` with the 195 and 768 reason and `not_comparable` stating that Pillow refuses the file.
    - **Expected diff.** `tools/real_corpus.py`, its test, `docs/REAL-CORPUS-RESULTS.md` (one new section, main table unedited) and `spike/real_corpus_results.json` (six rows gain `render_comparison`, nothing else). Expected measured `differing_bytes`: 0 for the five pictures, not comparable for the invalid-palette file. Payload hashes, emitted specs and statuses unchanged.
    - **Measured after.** `python -m tools.fc_diff`: 0 differences. If any status or any other render outcome differs, stop and report the file, the old value and the new value. The tool makes no network call. Run `tests/test_real_corpus.py` and `tests/ui/test_render_vs_pillow.py`, one at a time. No engine or web code changes, so no Power rebuild.
    - Commit message cites Requirements 8.3, 8.4, 8.5, 8.6, 8.7, 8.8 and 8.9, and lists any mismatch with its cause.
    - _Requirements: 8.3, 8.4, 8.5, 8.6, 8.7, 8.8, 8.9, 9.4, 9.5_

- [x] 7. Rejection readings
  - [x] 7.1 `RejectionEntry` fields and Engine marks
    - **Before editing**, save in `build\` the full `Engine.run` result (status, termination, candidates, hypothesis keys, `total_checks`, every rejection field in order) for every file in Samples and Real_Corpus.
    - `necropsy/engine/types.py`: add `reading` and `trailer` (both `str | None`, default `None`) after `detail`. `necropsy/engine/closure.py`: add `reading_marks(h, data, rs)` and `generic_reading_mark(h, data)`, total, returning `(None, None)` on any exception. Leave `readings` unedited. `necropsy/engine/engine.py`: exactly three changes (`_run`, `_revise`, the non-`None` branch of `_generic.on_reject`), with `on_reject` keeping its two positional arguments. Probe-created rejections keep both values `None`.
    - Tests in `tests/test_rejection_reading.py`: Property 10 against an independent model that counts trailer-signature matches in the bytes (not derived from `readings`), `mystery_b` entries 0 to 6 carry `trailer`, `end_of_file`, `end_of_file`, `trailer`, `end_of_file`, `trailer`, `end_of_file` with `pcx_palette_256` (Requirements 11.14, 11.15), the Generic Search two-argument `on_reject` call still works, `readings` returns the same tuples as before, and never-raises Hypothesis tests for `reading_marks` and `generic_reading_mark` on arbitrary bytes. Report whether any Samples or Real_Corpus file has a Generic Search rejection with a trailer match (design Open Point 3).
    - **Expected diff.** No picture, payload, hash, emitted spec, status, candidate or hypothesis key changes: the Serialiser does not read the new fields yet. The only change is the two new `RejectionEntry` attributes, set on the rejections of trailer-matched hypotheses.
    - **Measured after.** Compare the `build\` engine snapshot with a new one: every pre-existing field of every result equal, same rejection order, same `total_checks`. `python -m tools.fc_diff`: expected 0 differences. Run `tests/test_rejection_reading.py`, `tests/test_generic.py`, `tests/test_data_model.py`, and the existing engine and closure test files (find with `grep` for `check_closure` and `Engine`), one at a time. If a status moves, stop and report.
    - Run `python -m tools.build_power`, then `tests/test_power.py`.
    - _Requirements: 11.1, 11.2, 11.3, 11.4, 11.12, 9.4, 9.5, 9.6, 11.19_

  - [x] 7.2 Serialiser emits `reading` and `trailer`; payload hashes updated
    - **Before editing**, save in `build\` the Web_Payload of every file in Samples and Real_Corpus.
    - `web/serialise.py`: add `READING_VALUES` and `reading_keys(r)` and end `_rejection` with `d.update(reading_keys(r)); return d`. The keys follow `hypothesis`, `reading` then `trailer`, absent and never `null`. The `internal_error` item is not edited. The Serialiser imports nothing from `necropsy.engine.trailers` and does not call `match_trailer` or `trailer_data_end`. `rejection_counts`, the size-budget loop and the budgets stay unedited.
    - Tests in `tests/test_rejection_reading.py`: Property 11 (arbitrary `reading` and `trailer` values of any type, never raises), Property 12 (payload equals the saved payload once the two keys are removed, for every Samples and Real_Corpus file and generated PCX and TGA bytes; `rejection_counts`, `rejections_omitted`, status, candidates, renders and `emit_spec` output equal), the import and call scan of `web/serialise.py` (11.4), `mystery_b` rejections 0 and 1 equal except `hypothesis`, `reading`, `trailer`, with `declared_data_end` `null` and 955 (11.14), the values of 11.15, and absent keys for `internal_error` and for entries with invalid values.
    - **Assert the reading values of 11.14 and 11.15 first**, then run `python -m tools.payload_hashes` and update `spike/payload_hashes.json` and the expectation in `tests/test_data_model.py::test_payload_of_every_sample_unchanged_byte_for_byte` in this same commit, because the hash test is red the moment the keys appear.
    - **Expected diff.** Rejection items gain `reading` and `trailer` in these files only: `mystery_b` (7), `mystery_i` (19), `external_a` (7), and in Real_Corpus `imagemagick_input.pcx`, `pillow_odd_stride.pcx`, `pillow_cross_scan_line.tga` and the fifteen files listed in Requirement 11.17. Payload hashes: `mystery_b`, `mystery_i`, `external_a` change; `mystery_a`, `mystery_c`, `mystery_d`, `mystery_e`, `mystery_f`, `mystery_g`, `mystery_h`, `external_b` stay equal. No picture, render, status, candidate or emitted spec changes.
    - **Measured after.** Compare payloads with the saved ones: equal once the two keys are removed. `python -m tools.fc_diff`: 0 differences. Re-run `python -m tools.real_corpus`: the two regenerated files must equal the 6.1 commit, or differ only by added `reading` and `trailer` keys (Requirement 8.9); commit them if they changed, otherwise confirm `git diff` is empty. Any other difference stops the work and is reported. Run `tests/test_rejection_reading.py`, `tests/test_data_model.py`, `tests/test_real_corpus.py`, `tests/test_emit_unchanged_spec.py`, `tests/test_mcp_server.py`, one at a time.
    - Run `python -m tools.build_power`, then `tests/test_power.py`.
    - Commit message cites Requirements 11.5 to 11.11, 11.14 to 11.18 and states which hashes changed.
    - _Requirements: 11.4, 11.5, 11.6, 11.7, 11.8, 11.9, 11.10, 11.11, 11.14, 11.15, 11.16, 11.17, 11.18, 8.9, 9.5, 9.6, 11.19_

  - [x] 7.3 MCP test covers the two keys
    - `tests/test_mcp_server.py` only: keep the comparison of MCP_Analyse with `to_payload` unchanged, and add one assertion that `reading` and `trailer` appear in the MCP_Analyse rejections of `mystery_b` with the values of Requirement 11.15 (not removed, renamed or summarised).
    - **Expected diff.** One test file. No code, picture, hash, emitted spec or status changes. No Power rebuild (no engine or web code).
    - **Measured after.** Run `tests/test_mcp_server.py` and confirm it passes with the comparison untouched (`git diff` shows only the added assertion).
    - Commit message cites Requirement 11.13.
    - _Requirements: 11.13_

- [x] 8. Final verification
  - [x] 8.1 Final verification and report
    - Make no code change unless a check fails, and then stop and report instead of fixing silently.
    - **Full suite, once.** Start `python -m pytest -q -p no:cacheprovider > build\full.txt 2>&1` as a background process with `control_pwsh_process` (it takes about 21 to 27 minutes). Poll with `list_processes` and by reading the tail of `build\full.txt` until it ends. Require 0 failed and 0 errors, with no test deleted, skipped or weakened compared with the first commit of this spec (`git diff <parent of 1.1 commit> -- tests/` shows only additions and the edits named in the tasks above).
    - **Engine.** `python -m tools.fc_diff`: expected 0 differences for engine status and candidates.
    - **Corpus.** Re-run `python -m tools.real_corpus` and confirm `git diff` over `docs/REAL-CORPUS-RESULTS.md` and `spike/real_corpus_results.json` is empty. Confirm the statuses of every Samples and Real_Corpus file equal those before this work (`git show <parent of 1.1 commit>:spike/real_corpus_results.json`) and that only the six render outcomes changed (Requirements 8.6, 8.7).
    - **Break checks.** If the repository has a break-check tool covering the parsers or the renderer (look in `tools/` and the README), run it and report the result. If none applies, say so and say why.
    - **`public/` unchanged.** Find the first commit of this spec (the one whose subject starts `render-fidelity 1.1`), then run `git diff --stat <its parent> HEAD -- public/` and `git diff --name-only <its parent> HEAD`. The first must be empty and the second must list no path beginning with `public/` (Requirements 7.8, 11.19, 12.6).
    - **Sealed set.** Search the diff of the whole spec (`git diff <parent> HEAD`) and `git log` messages for any path or name of the sealed evaluation set. None may appear; only the phrase "the sealed evaluation set" appears, in the README and the 3.1 and 3.2 commit messages.
    - **MCP sizes.** Measure MCP_Analyse output in characters for `libtiff_palette-1c-8b.tiff`, `goimage_video-001-paletted.tiff` and `goimage_invalid-palette-ref.tiff`, using the exact rendering of `necropsy_mcp/server.py` (`separators=(",", ":")`, `ensure_ascii=False`, the three removals of `agent_sized`). Require each below 30,000 characters, and report the three measured numbers (Requirement 8.13).
    - **Power bundle.** Run `python -m tools.build_power` and confirm `git status` shows no change, then run `tests/test_power.py`.
    - **Report** (write it to `build\final-report.md` and give it as the final message). It states: the full-suite result and duration; the `fc_diff` result; the six render outcomes with their Pillow comparison (`compared_bytes`, `differing_bytes`, causes of any mismatch); the three MCP sizes; the `public/` result; the break-check result; and, for Claude Code, the exact rejection key names and values: the key `reading` with the values `trailer` and `end_of_file`, and the key `trailer` with the values `pcx_palette_256` and `tga2_footer`. It notes that both keys are present together or absent, never `null`, that `trailer` on a rejection names the matched trailer for both readings while `trailer` on a candidate stays `null` unless the data region ended at the trailer, and that `mystery_b` rejections 0 to 6 read `trailer`, `end_of_file`, `end_of_file`, `trailer`, `end_of_file`, `trailer`, `end_of_file`.
    - No commit is required unless a regenerated file changed. If one did, report why before committing it.
    - _Requirements: 7.8, 8.6, 8.7, 8.9, 8.13, 9.1, 9.7, 11.19, 11.20, 12.1, 12.4, 12.6_

## Notes

- No task is optional. The design lists none, and the user runs all tasks. Tests are part of the task that introduces the code they cover, so no task is test-only.
- Leaf numbers map to the design's sketch as stated in the Overview, so commit messages use the leaf number.
- Each expectation that a change makes wrong changes in the commit that makes it wrong: `tests/ui/test_render_vs_pillow.py` in 5.1 and 5.2, the emit pins and corpus expectations in 2.1, `spike/payload_hashes.json` and `tests/test_data_model.py` in 7.2.
- Property numbers refer to the design's Correctness Properties: 1 and 2 in 2.1, 7 and 8 in 3.1, 3, 4 and 13 in 4.1, 5 and 6 in 4.2, 9 in 5.1, 10 in 7.1, 11 and 12 in 7.2, 14 in 2.1.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1"] },
    { "id": 1, "tasks": ["2.1"] },
    { "id": 2, "tasks": ["3.1"] },
    { "id": 3, "tasks": ["3.2"] },
    { "id": 4, "tasks": ["4.1"] },
    { "id": 5, "tasks": ["4.2"] },
    { "id": 6, "tasks": ["5.1"] },
    { "id": 7, "tasks": ["5.2"] },
    { "id": 8, "tasks": ["6.1"] },
    { "id": 9, "tasks": ["7.1"] },
    { "id": 10, "tasks": ["7.2"] },
    { "id": 11, "tasks": ["7.3"] },
    { "id": 12, "tasks": ["8.1"] }
  ]
}
```
