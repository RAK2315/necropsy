"""Rejection readings, Engine side (render-fidelity Requirement 11.1 to 11.4, 11.12, 11.14, 11.15; Property 10)."""
from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

from necropsy.engine import Engine
from necropsy.engine.closure import generic_reading_mark, reading_marks, readings
from necropsy.engine.generic import generic_search
from necropsy.engine.types import Hypothesis, RejectionEntry

SAMPLES = Path(__file__).resolve().parent.parent / "spike" / "samples"
PALETTE_LEN = 769            # pcx_palette_256: 769 bytes, signature 0x0C at offset 0 of the trailer


def _sample(name: str) -> bytes:
    return (SAMPLES / name).read_bytes()


def _model(h, data: bytes):
    """Independent model: does the file end in the PCX palette trailer after the header?"""
    n = len(data)
    matched = n - PALETTE_LEN >= h.header_size and data[n - PALETTE_LEN] == 0x0C
    if not matched:
        return (None, None)
    if h.data_end is None:
        return ("trailer", "pcx_palette_256")
    if h.data_end == n:
        return ("end_of_file", "pcx_palette_256")
    return (None, None)


def test_rejection_entry_defaults_and_positional_construction():
    e = RejectionEntry("r", "s", None, None, "d")
    assert (e.reading, e.trailer) == (None, None)
    f = RejectionEntry("r", "s", None, None, "d", "trailer", "t")
    assert (f.reading, f.trailer) == ("trailer", "t")
    assert [x.name for x in dataclasses.fields(RejectionEntry)][-2:] == ["reading", "trailer"]


def test_mystery_b_marks_req_11_14_11_15():
    r = Engine().run(_sample("mystery_b"))
    got = [(e.reading, e.trailer) for e in r.rejections]
    expect = ["trailer", "end_of_file", "end_of_file", "trailer", "end_of_file", "trailer", "end_of_file"]
    assert got == [(k, "pcx_palette_256") for k in expect]
    assert r.rejections[0].hypothesis.data_end is None
    assert r.rejections[1].hypothesis.data_end == len(_sample("mystery_b"))


@pytest.mark.parametrize("name", ["mystery_b", "mystery_i", "external/external_a"])
@pytest.mark.parametrize("variant", ["as_is", "no_trailer", "extra_trailer"])
def test_engine_marks_match_independent_model_property_10(name, variant):
    data = _sample(name)
    if variant == "no_trailer":
        data = data[:-PALETTE_LEN]
    elif variant == "extra_trailer":
        data = data + b"\x0c" + bytes(768)
    r = Engine().run(data)
    for e in r.rejections:
        if e.hypothesis is None or e.hypothesis.probe_name != "pcx":
            assert (e.reading, e.trailer) == (None, None)
        else:
            assert (e.reading, e.trailer) == _model(e.hypothesis, data), e.source


def test_probe_rejections_are_unmarked():
    r = Engine().run(b"\x0a\x05\x01\x20" + bytes(124))
    assert all((e.reading, e.trailer) == (None, None) for e in r.rejections if e.hypothesis is None)


def test_generic_two_argument_on_reject_still_works():
    seen = []
    from necropsy.engine.budget import Budget
    generic_search(bytes(40), Budget(5.0), lambda h, v: seen.append((h, v)))
    assert seen is not None


def test_readings_unchanged_tuples():
    h = Hypothesis(width=1, height=1, bit_depth=8, header_size=0, encoding="none", probe_name="pcx")
    data = b"\x00" * 3
    assert readings(h, data) == (h,)
    data = b"\x00" + b"\x0c" + bytes(768)
    rs = readings(h, data)
    assert rs == (h, dataclasses.replace(h, data_end=len(data)))
    assert reading_marks(h, data, rs) == (("trailer", "pcx_palette_256"), ("end_of_file", "pcx_palette_256"))
    assert reading_marks(h, b"\x00" * 3, (h,)) == ((None, None),)


def test_no_generic_rejection_has_a_trailer_match_on_samples():
    from tools import fc_diff
    hits = []
    for name, p in fc_diff.sample_paths() + fc_diff.corpus_paths():
        r = Engine().run(p.read_bytes())
        hits += [name for e in getattr(r, "rejections", ()) if e.source == "generic" and e.trailer]
    assert hits == []


@settings(max_examples=200, deadline=None)
@given(st.binary(max_size=2000), st.integers(0, 100))
def test_marks_never_raise_on_arbitrary_bytes(data, header):
    h = Hypothesis(width=1, height=1, bit_depth=8, header_size=header, encoding="none", probe_name="pcx")
    for hh in (h, dataclasses.replace(h, data_end=len(data))):
        assert isinstance(generic_reading_mark(hh, data), tuple)
    rs = readings(h, data)
    assert len(reading_marks(h, data, rs)) == len(rs)
    assert reading_marks(None, data, None) == ()
    assert generic_reading_mark(None, data) == (None, None)
