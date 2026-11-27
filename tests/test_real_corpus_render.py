"""render_comparison of tools/real_corpus.py (render-fidelity Requirements 8.3, 8.4, 8.5)."""
import json
import tempfile
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings, strategies as st

from tools import real_corpus as rc

pytest.importorskip("PIL.Image")

KEYS = {"channels", "ours_failure", "compared_bytes", "differing_bytes", "not_comparable", "cause"}


def _compare(name):
    path = rc.REAL / name
    return rc.render_comparison(path, path.read_bytes())


@settings(max_examples=60, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(st.binary(max_size=2048))
def test_render_comparison_never_raises_on_arbitrary_bytes(data):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "f.bin"
        p.write_bytes(data)
        out = rc.render_comparison(p, data)
    assert isinstance(out, dict) and set(out) == KEYS


def test_picture_equal_to_pillow_records_counts():
    # Requirement 8.3: palette TIFF, 0 differing bytes (measured in render-fidelity 5.1).
    out = _compare("libtiff_palette-1c-8b.tiff")
    assert set(out) == KEYS
    assert out["channels"] == "rgb8" and out["differing_bytes"] == 0 and out["not_comparable"] is None
    assert out["compared_bytes"] > 0 and out["ours_failure"] is None


def test_grey8_is_expanded_before_comparing():
    out = _compare("pillow_la.tga")
    assert out["channels"] == "grey8" and out["differing_bytes"] == 0
    assert out["compared_bytes"] == 64 * 64 * 3


def test_invalid_palette_ref_is_not_comparable_with_the_failure_reason():
    # Requirement 8.3: the reason states that Pillow refuses the file.
    out = _compare("goimage_invalid-palette-ref.tiff")
    assert "195" in out["ours_failure"] and "768" in out["ours_failure"]
    assert out["not_comparable"].startswith("Pillow refuses the file")
    assert out["compared_bytes"] is None and out["differing_bytes"] is None


def test_unresolved_input_is_not_comparable():
    out = rc.render_comparison(Path("missing.bin"), b"")
    assert set(out) == KEYS and out["not_comparable"]


def test_rgba16_has_both_entries_side_by_side():
    # Requirement 8.4: canonical verdict unchanged, render comparison beside it.
    row = rc.run_one(next(e for e in rc.load_manifest() if e["file"] == "pillow_rgba16.tga"))
    assert row["pixel_verdicts"] == ["mismatch: 2 of 8 canonical bytes differ"]
    assert set(row["render_comparison"]) == KEYS


def test_only_the_six_files_have_the_key_in_the_committed_results():
    rows = json.loads(rc.OUT.read_text(encoding="utf-8"))
    assert {r["file"] for r in rows if "render_comparison" in r} == set(rc.RENDER_FILES)
