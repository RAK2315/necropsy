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


# ---- Serialiser side (Requirements 11.4 to 11.11, 11.14, 11.15, 11.18; Properties 11 and 12) ----
import ast
import copy
import json
from necropsy.emit import emit_spec
from web import serialise
from web.serialise import reading_keys, to_payload

_MARKED_COUNTS = {"mystery_b": 7, "mystery_i": 19, "external/external_a": 7, "external/external_b": 1}


def _payload(name_or_bytes):
    data = _sample(name_or_bytes) if isinstance(name_or_bytes, str) else name_or_bytes
    return data, to_payload(Engine().run(data), data, 0.0)


def _strip(payload):
    p = copy.deepcopy(payload)
    for r in p.get("rejections", ()):
        r.pop("reading", None)
        r.pop("trailer", None)
    return p


def _cleared(result):
    """The same Engine result with the two recorded values removed from every rejection."""
    rs = [dataclasses.replace(e, reading=None, trailer=None) for e in result.rejections]
    return dataclasses.replace(result, rejections=type(result.rejections)(rs))


def test_mystery_b_payload_values_req_11_14_11_15():
    data, p = _payload("mystery_b")
    rej = p["rejections"]
    expect = ["trailer", "end_of_file", "end_of_file", "trailer", "end_of_file", "trailer", "end_of_file"]
    assert [(r["reading"], r["trailer"]) for r in rej] == [(k, "pcx_palette_256") for k in expect]
    assert [r["source"] for r in rej][2] == "revision:inclusive_bounds"
    assert all(r["source"] == "revision:row_padding_variants" for r in rej[3:])
    a, b = dict(rej[0]), dict(rej[1])
    assert (a["source"], a["stage"], a["reason"], a["discrepancy"], a["detail"]) == \
           ("pcx", "probe", "decoder_unconsumed", None, "")
    assert a["hypothesis"]["declared_data_end"] is None and b["hypothesis"]["declared_data_end"] == 955
    for d in (a, b):
        for k in ("hypothesis", "reading", "trailer"):
            d.pop(k)
    assert a == b
    assert list(rej[0])[-3:] == ["hypothesis", "reading", "trailer"]


def test_external_b_rejection_is_end_of_file_tga2_footer():
    _, p = _payload("external/external_b")
    assert [(r["reading"], r["trailer"]) for r in p["rejections"]] == [("end_of_file", "tga2_footer")]


def test_internal_error_item_and_invalid_values_have_no_keys():
    p = to_payload(None, b"x", 0.0)
    assert p["rejections"][0]["reason"] == "internal_error"
    assert "reading" not in p["rejections"][0] and "trailer" not in p["rejections"][0]
    for reading, trailer in [(None, None), ("trailer", None), ("trailer", ""), ("other", "t"),
                             (None, "t"), ("trailer", 5), (3, "t")]:
        e = RejectionEntry("r", "s", None, None, "", reading, trailer)
        assert reading_keys(e) == {}
    assert reading_keys(RejectionEntry("r", "s", None, None, "", "end_of_file", "t")) == \
        {"reading": "end_of_file", "trailer": "t"}


_ANY = st.one_of(st.none(), st.integers(), st.text(max_size=8), st.binary(max_size=4), st.lists(st.integers()),
                 st.sampled_from(["trailer", "end_of_file"]))


@settings(max_examples=200, deadline=None)
@given(_ANY, _ANY)
def test_reading_keys_never_raises_property_11(reading, trailer):
    e = RejectionEntry("r", "s", None, None, "", reading, trailer)
    out = reading_keys(e)
    assert out == {} or list(out) == ["reading", "trailer"]
    assert reading_keys(object()) == {} and reading_keys(None) == {}


@pytest.mark.parametrize("name", ["mystery_b", "mystery_i", "external/external_a", "external/external_b",
                                  "mystery_a", "mystery_e"])
def test_payload_equals_unmarked_payload_property_12(name):
    data = _sample(name)
    marked = to_payload(Engine().run(data), data, 0.0)
    plain = to_payload(_cleared(Engine().run(data)), data, 0.0)
    assert _strip(marked) == plain
    assert marked["rejection_counts"] == plain["rejection_counts"]
    assert marked["rejections_omitted"] == plain["rejections_omitted"]
    n = sum("reading" in r for r in marked["rejections"])
    assert n == _MARKED_COUNTS.get(name, 0) or marked["rejections_omitted"]
    r1, r2 = Engine().run(data), _cleared(Engine().run(data))
    assert [(f, t) for f, t in emit_spec(r1, data).files] == [(f, t) for f, t in emit_spec(r2, data).files]


@settings(max_examples=40, deadline=None)
@given(st.binary(max_size=1500), st.sampled_from([b"", b"\x0a\x05\x01\x08", b"\x00\x00\x02\x00"]))
def test_payload_unmarked_equal_on_generated_bytes_property_12(body, head):
    data = head + body
    marked = to_payload(Engine().run(data), data, 0.0)
    plain = to_payload(_cleared(Engine().run(data)), data, 0.0)
    marked["engine_ms"] = plain["engine_ms"] = 0.0
    assert _strip(marked) == plain


def test_serialiser_imports_and_calls_no_trailer_logic_req_11_4():
    tree = ast.parse((Path(__file__).resolve().parent.parent / "web" / "serialise.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            assert "trailers" not in (node.module or "")
            assert all(a.name not in ("match_trailer", "trailer_data_end") for a in node.names)
        elif isinstance(node, ast.Import):
            assert all("trailers" not in a.name for a in node.names)
        elif isinstance(node, ast.Call):
            f = node.func
            nm = f.id if isinstance(f, ast.Name) else getattr(f, "attr", "")
            assert nm not in ("match_trailer", "trailer_data_end")
