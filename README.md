<p align="center">
  <img src="docs/images/necropsy-icon.svg" width="112" height="112" alt="NECROPSY icon: a grid of raw bytes with one data region bracketed">
</p>

<h1 align="center">NECROPSY</h1>

<p align="center">
  <b>Recover image files nothing can open.</b><br>
  NECROPSY reads the raw bytes, proves the layout by arithmetic and gives you the picture back.<br>
  When the bytes allow more than one answer, it shows you every one and refuses to guess.
</p>

<p align="center">
  <a href="https://github.com/RAK2315/necropsy/actions/workflows/tests.yml"><img src="https://github.com/RAK2315/necropsy/actions/workflows/tests.yml/badge.svg?branch=main" alt="tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-blue.svg" alt="MIT licence"></a>
  <a href="https://necropsy.vercel.app"><img src="https://img.shields.io/badge/live-necropsy.vercel.app-e3a35c.svg" alt="live demo"></a>
  <img src="https://img.shields.io/badge/python-3.10-3776ab.svg" alt="Python 3.10">
  <img src="https://img.shields.io/badge/Kiroween%202026-Resurrection-555.svg" alt="Kiroween 2026, Resurrection">
</p>

<p align="center">
  <a href="https://necropsy.vercel.app"><b>Try it live</b></a> ·
  <a href="https://youtu.be/suc6bkXSCg8"><b>Demo video</b></a> ·
  <a href="#from-spec-to-working-parser">Spec to parser</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#proof">Proof</a> ·
  <a href="#held-out-files">Held-out files</a> ·
  <a href="#for-agents-mcp-server-and-kiro-power">MCP and Power</a> ·
  <a href="#built-with-kiro">Built with Kiro</a>
</p>

<p align="center">
  <img src="docs/images/landing.png" width="900" alt="The NECROPSY landing page on the live site: the headline, the button that recovers a real PCX file, how it works in three steps, and the three answers it gives, each examined live as the page loads">
</p>

---

Files outlive the software that wrote them. An image saved in a format nothing installed today can open is lost, even though every byte of it is intact. NECROPSY brings that file back.

Drop in the bytes. NECROPSY works out how they are laid out as an image (the header, its fields, where the pixels start and end, how they are encoded, how long each row is) and accepts a layout only when the arithmetic closes exactly. Then it hands you three things:

- **The recovered image**, on screen and as a PNG download.
- **The evidence**: every field it read, the closure arithmetic, and each step of the search, replayed.
- **A Kiro spec for the format**: `requirements.md`, `design.md` and an acceptance test. Give it to Kiro and you get a working parser.

## What makes it different

**It proves, it does not guess.** A layout is accepted only if decoding its data region yields exactly `row_stride × height` bytes and consumes the whole region. That gate is binary. There is no score, no threshold and no model deciding what looks right.

**It refuses to choose when the bytes cannot.** When several layouts all close, NECROPSY reports every one, each with its own image, and chooses none. On the headerless 104-byte `mystery_d`, 18 readings fit the bytes exactly. Most tools would pick one and call it an answer. NECROPSY reports all eighteen.

**It reads what a file says about itself, and shows when a declaration does not fit.** Probes read a file's own declarations, such as the PCX encoding byte or the TIFF byte-order mark. When the declared layout does not close, revision tries small corrections, and the screen shows the declaration beside the reading that fits. It does not say which one is true: closure proves the arithmetic is consistent, nothing more.

<p align="center">
  <img src="docs/acceptance/lying_header.png" width="900" alt="RESOLVED screen for mystery_i on the live site: the header declares the data uncompressed, closure holds only as PCX RLE, and the screen shows declared none against actual rle_pcx">
  <br><sub><code>mystery_i</code>. Declared: no compression. Only run-length decoding fits. Closure fails as declared, revision tries RLE, and closure holds.</sub>
</p>

## From spec to working parser

The emitted spec deliberately ships without a parser: the acceptance test is the contract, and you write the parser from the document. This example puts that to work on a real file.

[`examples/spec-to-parser/pillow_odd_stride/`](examples/spec-to-parser/pillow_odd_stride) starts from `odd_stride.pcx`, a 14,313-byte PCX from Pillow's test suite, compressed with RLE and with an odd row length. NECROPSY emitted its spec, which was committed unedited, with its hashes in [`PROVENANCE.md`](examples/spec-to-parser/pillow_odd_stride/PROVENANCE.md). A fresh Kiro session was then given that folder and nothing else, and wrote `parser_pcx.py` from the spec alone.

```
$ python -m pytest examples/spec-to-parser/pillow_odd_stride -q -p no:cacheprovider
....                                                                     [100%]
4 passed
```

<p align="center">
  <img src="examples/spec-to-parser/pillow_odd_stride/recovered.png" width="742" alt="The recovered 371 by 150 image: three rows of blue tram sprites with captions such as Hereford Interurban Tram, 1940, 60kph, 40 passengers">
  <br><sub>The image decoded by Kiro's parser. Its pixel indices, and the PNG's RGB values, are identical to Pillow's decode of the same file.</sub>
</p>

- The parser imports only `struct`. Kiro reports that its first complete version passed all four tests.
- The acceptance test checks a SHA-256 of the decoded pixels, so a parser that skips the decoding cannot pass.
- One step is not in the spec: the palette. The spec names the 769-byte `pcx_palette_256` trailer but does not say what it holds, so `show.py` reads its 768 bytes as 256 R,G,B entries and says so. Kiro's [`README`](examples/spec-to-parser/pillow_odd_stride/README.md) records this and the four places where the spec was silent.

## Three outcomes

`Engine().run(data)` returns exactly one of these, and each has its own screen in the UI.

| Outcome | Meaning |
|---|---|
| `RESOLVED` | Exactly one layout closes. You get its fields, the closure arithmetic, the revision path that reached it, and the recovered image. |
| `UNRESOLVED_AMBIGUITY` | Several layouts close and the bytes cannot separate them. Every candidate is reported, each with its own image, and none is preferred. This is a correct answer, not a failure. |
| `FAILED` | Nothing closed. You get every rejection, grouped by stage, and the reason the search stopped. |

<p align="center">
  <img src="docs/acceptance/ambiguity.png" width="900" alt="UNRESOLVED_AMBIGUITY screen for mystery_d on the live site: 18 readings fit these bytes exactly, each with its own image and layout">
  <br><sub><code>mystery_d</code>: 18 readings fit these bytes exactly. Each passes closure, so NECROPSY does not choose.</sub>
</p>

## Architecture

One engine, three ways in: the web UI, an MCP server for agents, and a Kiro Power. Every path calls the same `Engine().run(data)`.

```mermaid
flowchart LR
    user(["You: a file nothing can open"])
    agent(["Your agent: Kiro or any MCP client"])

    subgraph web ["Web: necropsy.vercel.app"]
        ui["Front end, public/<br/>hex pane, replay, outcome screens"]
        api["FastAPI, app.py<br/>POST /api/analyze<br/>POST /api/spec.zip"]
        ser["web/serialise.py, web/pixels.py<br/>payload and pixels"]
        zip["web/speczip.py"]
    end

    subgraph mcp ["Agents"]
        server["MCP server, necropsy_mcp/<br/>analyse, emit_spec"]
        power["Kiro Power, powers/necropsy/<br/>server plus unknown-file skill"]
    end

    engine[["Engine, necropsy/engine/<br/>standard library only"]]
    emit["Spec emitter, necropsy/emit/"]
    spec[/"Kiro spec folder<br/>requirements.md, design.md, test_*.py"/]

    user --> ui --> api
    api --> engine
    api --> ser
    api --> zip --> emit
    agent --> power --> server
    agent --> server
    server --> engine
    server --> emit
    engine --> emit --> spec
```

Inside the engine, every hypothesis passes through the same binary gate. Nothing is scored or ranked:

```mermaid
flowchart TD
    bytes[/"Raw bytes"/] --> probes{"Probes: PCX, TGA, PBM, PNM, TIFF<br/>does a signature match?"}
    probes -- "yes: read the file's declarations" --> seed["Seed hypothesis"]
    probes -- "no probe matched" --> generic["Generic search<br/>header 4 to 256, six integer reads,<br/>bit depths 1, 4, 8, 16, 24, 32<br/>10,000 checks, 5 s"]
    seed --> gate{{"Closure gate<br/>each data range decoded by its declared encoding<br/>decoded bytes = stride x rows, every range consumed"}}
    gate -- "fails" --> revision["Revision, breadth-first to depth 3<br/>inclusive_bounds, rle_pcx, row_padding_variants"]
    revision --> gate
    generic --> gate
    trailers[("Trailer registry<br/>PCX palette, TGA 2.0 footer")] -.-> gate
    gate -- "collect every closing layout" --> count{"How many closed?"}
    count -- "exactly one" --> resolved(["RESOLVED"])
    count -- "more than one" --> ambiguous(["UNRESOLVED_AMBIGUITY<br/>all candidates, none chosen"])
    count -- "none" --> failed(["FAILED<br/>every rejection and why"])
    coherence["Row coherence<br/>reported, never decides"] -.-> ambiguous
```

## How it works

The engine lives in `necropsy/engine/` and uses only the Python standard library.

1. **Probes read what a file declares.** Five probes (PCX, TGA, PBM, PNM, TIFF) read the file's own declarations at their fixed offsets: the PCX encoding byte, planes and bytes per line, the TGA image type, descriptor and colour map, the PNM magic, size and maximum value, and the TIFF byte-order mark, BitsPerSample array, compression, predictor, and its strip or tile arrays. A signature match always produces a seed, even when the values read are wrong, so a damaged file can still be revised. When a probe matches, the file's declarations are the reading, and generic search does not run.
2. **Revision recovers what a file does not state.** A seed that fails closure is revised by three strategies: `inclusive_bounds`, `rle_pcx` and `row_padding_variants`. The search is breadth-first to depth 3 and collects every closing candidate at a depth before deciding, so the order strategies are listed in never picks the answer.
3. **Generic search handles files with no header at all.** It tries header lengths 4 to 256 in steps of 4, widths and heights read as `<H`, `>H`, `<I`, `>I`, `<i` and `>i`, and bit depths 1, 4, 8, 16, 24 and 32, within 10,000 closure checks and 5.0 seconds per run.
4. **Closure is the gate.** `row_stride = round_up(ceil(width × bit_depth / 8), row_alignment)`. Each data range (one region, or a TIFF's strips or tiles) is decoded by the encoding the file declares: none, PCX or TGA run-length, PackBits, LZW, Deflate, LZMA, or PNM numbers written as text. The decoded size must equal `row_stride` times the rows the range holds, and the decoder must stop exactly at the end of the range, with nothing left over. Trailers a file writes about itself (the 769-byte PCX palette, the 26-byte TGA 2.0 footer) come from a registry the gate reads as data. A matched trailer counts as one reading, not a fact: the engine also checks the reading that runs to the end of the file, and reports both if both close.
5. **Coherence is shown, never used to decide.** Each candidate gets a row-coherence figure (`row_mad_ratio`). On `mystery_d`, the true 8×8 at 8 bpp and a wrong 64×8 at 1 bpp both score 0.3342, and a wrong 8×64 at 1 bpp scores 0.1646, which reads as more coherent than the truth. That measurement is why coherence never gates, promotes or orders anything.

The principle underneath, from the engine spec's Decision Record: **a probe reads declarations and never applies conventions.** "This data is RLE compressed" is a declaration, so a probe reads it. "Width is `xmax − xmin + 1`" is a convention the file does not state, so revision discovers it.

## Proof

### The corpus

Nine samples in `spike/samples/`, written byte by byte by `spike/make_samples.py`, plus two files written by Pillow's encoders in `spike/samples/external/`. Results from running the engine on each file now:

| File | Bytes | Outcome | Stage | Closing | Checks | Layout found |
|---|---:|---|---|---:|---:|---|
| `mystery_a` | 11 | RESOLVED | probe (PBM) | 1 | 1 | 4×4, 1 bpp, header 7 |
| `mystery_b` | 955 | RESOLVED | revision, depth 1 | 1 | 8 | 8×8, 8 bpp, PCX RLE, region [128, 186), palette trailer; path `inclusive_bounds` |
| `mystery_c` | 786 | RESOLVED | probe (TGA) | 1 | 1 | 16×16, 24 bpp, header 18 |
| `mystery_d` | 104 | UNRESOLVED_AMBIGUITY | generic | 18 | 18 | includes 8×8, 8 bpp, header 40 |
| `mystery_e` | 150 | RESOLVED | probe (TIFF) | 1 | 1 | 8×8, 8 bpp, region [86, 150) |
| `mystery_f` | 132 | UNRESOLVED_AMBIGUITY | generic | 8 | 8 | includes 12×10, 8 bpp, header 12 |
| `mystery_g` | 212 | UNRESOLVED_AMBIGUITY | generic | 8 | 8 | includes 8×8, 24 bpp, header 20 |
| `mystery_h` | 176 | RESOLVED | revision, depth 2 | 1 | 10 | 6×6, 8 bpp, rows padded to 4; path `inclusive_bounds`, `row_padding_variants` |
| `mystery_i` | 955 | RESOLVED | revision, depth 2 | 1 | 20 | 8×8, 8 bpp, PCX RLE despite an encoding byte of 0x00; path `inclusive_bounds`, `rle_pcx` |
| `external_a` | 1,162 | RESOLVED | revision, depth 1 | 1 | 8 | 64×48, 8 bpp, PCX RLE, palette trailer (Pillow 12.2.0) |
| `external_b` | 9,260 | RESOLVED | probe (TGA) | 1 | 2 | 64×48, 24 bpp, header 18, TGA 2.0 footer (Pillow 12.2.0) |

For each ambiguous file, the true layout is among the closing candidates. Files with a matching trailer are checked under both readings (Decision Record 24), which doubles their check counts.

**Independently reproduced.** [`spike/verify_independent.py`](spike/verify_independent.py) reimplements the engine's requirements from the text alone and shares no code with it. On all nine samples it reaches the same outcome, stage, closing count and check count as the engine ([`spike/VERIFY.md`](spike/VERIFY.md)).

### Real files

[`spike/samples/real/`](spike/samples/real) holds 81 files taken from the test suites of six image decoders (Pillow 38, libtiff 15, Go `image` 14, ImageMagick 8, SDL_image 4, image-rs 2), each pinned to an upstream commit with its licence recorded. The engine runs on every file and its pixels are compared with Pillow 12.2.0. Whether a file is in scope comes only from what the file declares, recorded in `manifest.json`, never from the engine's result.

| | Files | Result |
|---|---:|---|
| In scope | 65 | **54 RESOLVED with decoded pixels identical to Pillow's** (5 of them after Pillow's WhiteIsZero inversion). 3 RESOLVED where only 16-bit or 12-bit scaling differs: the engine shows `v × 255 // maxval`, Pillow rounds or clips. 1 RESOLVED with alpha not compared (`pillow_rgb32rle.tga` declares no alpha; Pillow reports 255). 1 RESOLVED with a recorded mismatch (`pillow_rgba16.tga`: 2 of 8 bytes, because Pillow reads bit 15 as alpha). 1 RESOLVED that is invalid by construction and that Pillow refuses (`goimage_invalid-palette-ref.tiff`, below). 3 FAILED that are invalid by construction. 2 FAILED that Pillow decodes, listed as open failures with their measured reason. |
| Out of scope | 16 | 15 FAILED with the reason named (CCITT, JPEG, old-style JPEG, WebP, LogLuv, planar configuration 2, Predictor 2, and one malformed PPM). 1 RESOLVED only as a literal one-file layout, with no format claim made. |

Engine totals: **61 RESOLVED, 20 FAILED**, up from 25 RESOLVED before the `format-coverage` spec. Of the 20 FAILED, 15 are outside the stated scope and refused with the reason named, 3 are invalid by construction, and 2 are open failures, each with its measured cause:

- `pillow_cross_scan_line.tga`: its run-length data needs one byte that lies inside its own declared TGA 2.0 footer. Pillow decodes it because it does not read the footer.
- `libtiff_deflate-last-strip-extra-data.tiff`: its last strip inflates to 8,000 bytes where its rows need 2,000. Its upstream name, `deflate-last-strip-extra-data`, says as much. Principle call 2 does not accept a strip that decodes to more than its rows.

`goimage_invalid-palette-ref.tiff` is invalid because its pixel values point past the end of its palette. It now RESOLVES, because the engine reads palette indices as stored and does not check them against the palette. This is a known limit, not a recovery.

The full table is [`docs/REAL-CORPUS-RESULTS.md`](docs/REAL-CORPUS-RESULTS.md), regenerated by `python -m tools.real_corpus`.

### The recovered image is what the file declares

The image on screen follows the file's own declarations: B,G,R order for TGA, R,G,B for TIFF, TIFF's WhiteIsZero, the TGA colour map from its declared first entry, the PCX header palette for planar files, the PNM maximum value, the TIFF ColorMap, and the alpha bits a TGA declares. A check separate from the corpus tool compared the picture the web service actually sends (`web.serialise.to_payload`) with Pillow's decode, on all 61 real files that resolve: **55 are identical byte for byte**, up from 50 before the `render-fidelity` spec drew palette TIFFs in colour and 16-bit TGA files at all. Of the other 6:

- 3 are 16-bit or 12-bit, where the picture is scaled to 8 bits differently from Pillow (above).
- 1 is not previewed because it is too large for the payload (a 7795 × 3122 LZW TIFF).
- 1 is `goimage_invalid-palette-ref.tiff`, whose ColorMap holds 195 values where 768 are required: it shows no picture and says so, and Pillow refuses it too.
- 1 is the fuzz-test PCX that Pillow refuses, shown as a literal one-file layout.

Among the samples, `mystery_e` is a TIFF that declares no photometric interpretation: NECROPSY shows it as BlackIsZero and says so on screen.

### Held-out files

The `format-coverage` work (PNM P1 to P6, TGA run-length, multi-plane PCX, multi-strip, tiled and compressed TIFF) was measured on a set of real files that the agent building it never saw.

- **Fixed before the work began.** On 25 Nov, before Kiro wrote any `format-coverage` code, Claude Code took 55 real files from three decoder test suites the corpus above does not use (GDAL, TwelveMonkeys, Apache Commons Imaging), all under permissive licences and pinned to commits. The files were kept outside the repository. Only their hashes were committed ([`COMMITMENT.md`](spike/samples/heldout/COMMITMENT.md), commit `33469d0`).
- **Kept away from the agent.** A Kiro `PreToolUse` hook (`.kiro/hooks/heldout-guard.json`) blocked any agent tool call that named them.
- **Run once.** On 26 Nov, Claude Code evaluated the finished engine on them once. The published manifest matches the committed hashes, which `python tools/heldout.py verify` checks.

| | Files | Result |
|---|---:|---|
| In scope | 52 | **43 RESOLVED**: 39 with pixels identical to Pillow's (every one Pillow can also show); 3 that Pillow refuses; 1 with no renderer yet (16-bit TGA). 9 FAILED: 4 invalid by construction, which Pillow also refuses; 1 valid file that Pillow also refuses; 4 valid files Pillow reads that NECROPSY does not yet. |
| Out of scope | 3 | 3 FAILED with the reason named (Predictor 2, planar configuration 2). |

**On files Pillow cannot open, NECROPSY recovered pictures:** two multi-plane PCX files that Pillow refuses render identically to sibling files that Pillow does read. **Where it did not recover a valid file, it refused rather than guessed:** the four are a TGA 2.0 extension-area size rule that rejects two TGA files (one written by Autodesk 3ds Max), a binary PBM whose magic is followed by a space instead of a newline, and a PackBits strip that ends inside a packet. Each is one specific rule, now on the list. The third, a 4-bit RGBA TIFF, resolves but is drawn wrongly, as grey. Every file, cause and caveat is in [`spike/samples/heldout/RESULTS.md`](spike/samples/heldout/RESULTS.md). The numbers above are the single run, as it came out.

**One fix that came from the held-out run.** The 4-bit RGBA TIFF above, drawn as grey, showed that a TIFF with several sub-byte samples per pixel could be drawn as the wrong picture. The `render-fidelity` spec fixed it afterwards, without using the held-out files: such a file now shows no picture and says why. It is the one change made because of the held-out results, made because showing a wrong picture is the one thing NECROPSY must never do. The results above are the original single run.

### Tests

At commit `8585f32`, in GitHub Actions (Ubuntu):

- **Python suite: 1733 passed, 2 expected failures** (the two open in-scope failures above, held as strict expected failures, so the suite fails if either starts to pass before the record is updated).
- **Front-end tests: 27 passed.**
- **Property tests:** 92 Hypothesis `@given` tests across 39 files, covering the 17 numbered correctness properties in the engine design, including "Never raises", "Closure soundness", "Coherence cannot change the outcome" and "Emitted layout reproduces the engine". Every new decoder and probe has a never-raises property test.
- **Browser checks:** tests that drive the real page in headless Chrome or Edge (keyboard, contrast, error copy, downloads) run in CI.
- **Break checks:** `tools/break_check.py` applies a deliberate defect, confirms the named test fails, and restores the file byte for byte. One of them replaces the parser with a do-nothing parser and confirms every emitted RLE spec fails it. For the new layouts, Kiro's 13 breaks (`tests/break_checks/new_layouts.json`) and 6 written independently by Claude Code against the principle calls (`tests/break_checks/principle_calls.json`: leftover bytes after a Deflate stream, after an LZW end code, after a full LZW strip, after a full TGA picture; Predictor 2 decoded as 1; a PNM sample above its maximum) were all caught, and every file was restored byte for byte.

[`.github/workflows/tests.yml`](.github/workflows/tests.yml) runs both suites on every push and pull request.

## Web UI

**[necropsy.vercel.app](https://necropsy.vercel.app)** serves a FastAPI analysis service (`app.py`, `web/`) and a static front end (`public/`) over the unchanged engine.

- A landing page with one primary action, "See it recover a real file", which runs a PCX from Pillow's test suite, and three real outcomes examined live as the page loads.
- A state line under the header on every screen: the file, what is running, and the verdict.
- A verdict heading on every result, and a title and one plain line on every region. Engine terms are translated into plain words (`public/js/words.js`, each mapping citing the engine function it translates) and kept beside them in small type.
- A hex pane with the header, data and trailer regions marked, and a table of every field read.
- A result read top to bottom: the recovered image, why it fits, how the engine got there, then the evidence (the bytes and the header values, collapsed until opened).
- A replay of the engine's recorded steps with a running caption, one rejected layout at a time.
- A distinct screen for each outcome; on the ambiguity screen, every reading at a glance and one card per reading.
- PNG and data-region downloads, and the emitted spec as a zip.
- Keyboard navigation, checked contrast, and dark and light themes.
- Twelve samples one click away, each with one plain line from a fresh engine run.

The interface up to UI task 23 was built by Kiro; tasks 24 to 53 were built by Claude Code: 24 to 28 (landing page, state line, region titles and plain words, replay caption, ambiguity grid) and a second pass, 29 to 36 (single-column result, collapsed evidence, image filling its frame, the sample busy flow, a bigger and slower replay, light and dark themes, a visible "Examine another file", Roboto and Poppins) and a third, 37 to 39 (real pictures leading the samples, and the engine's steps shown one by one on the examining screen; 37 is superseded by 39) and a fourth, 40 to 46 (a header that stays on screen, the evidence shown in full again, plain explanations of every finding, the checks of first-try files shown too, a favicon and home link, a new landing page, and a formatting cleanup) and 47 (the reading cards as labelled rows), 48 (plain words for the new decoders' reasons), 49 (a photograph behind the landing hero), 50 (a page that describes itself to crawlers and link previews), and 51, a redesign on 27 Nov: one typeface with character (Bricolage Grotesque) in place of the default pair, three real results on the first screen as exhibits of different size instead of a row of identical cards, outcome colours, sample files that read as buttons, tried layouts that say what sets each apart, and the examiner, a small line-drawn ghost who says one dry line, ending with what to do next, wherever a person might be stuck; then 52 (the exhibits balanced, with Exhibit A a real PCX from Pillow's test suite) and 53 (each tried layout says which reading it was). See [Built with Kiro](#built-with-kiro) and [`docs/UI-CLARITY-PASS.md`](docs/UI-CLARITY-PASS.md).

**Privacy:** uploads are analysed in memory and the service writes nothing to disk. Files up to 65,536 bytes are accepted.

The final acceptance pass ran on the live URL at 1280×720, each beat in a fresh page. All ten passed. Times and captures are in [`docs/acceptance/results.md`](docs/acceptance/results.md).

## For agents: MCP server and Kiro Power

NECROPSY is also a tool other agents can call. `necropsy_mcp/` exposes the engine over MCP (stdio, official SDK `mcp==2.3.0`):

- **`analyse`** returns the web payload with three things removed to keep it readable: the pixel buffers, the emitted spec, and each field's `value_repr`. Tests prove it equals the web serialiser's output minus exactly those keys, byte for byte, on all 92 corpus files. The largest result in the corpus is 25,891 characters (`mystery_d`), under the 30,000 at which Kiro truncates a tool result.
- **`emit_spec`** returns the spec folder's files inline and writes nothing.

[`powers/necropsy/`](powers/necropsy) packages the same server as a **Kiro Power**, with a bundled copy of the engine and an `unknown-file` skill that tells the agent to report every candidate and choose none. Installed in a separate empty workspace and asked about `mystery_d`, Kiro listed all 18 candidates and chose none. Install steps are in [`powers/necropsy/README.md`](powers/necropsy/README.md).

## Quickstart

Requires Python 3.10. The engine has no third-party dependencies.

```bash
git clone https://github.com/RAK2315/necropsy.git
cd necropsy
python -m pip install pytest hypothesis fastapi httpx uvicorn mcp==2.3.0 pillow==12.2.0
```

Examine a sample and print the report:

```bash
python -c "from necropsy.engine import Engine; from necropsy.report import render; print(render(Engine().run(open('spike/samples/mystery_e', 'rb').read())))"
```

The report starts with `RESOLVED` and ends with:

```
closure: [86, 150) holds 64 bytes = 8 x 8
revision_path: []
```

Swap in `mystery_d` for `UNRESOLVED_AMBIGUITY: 18 candidates close; the bytes cannot distinguish them`.

Emit the spec for `mystery_e` into `build/emitted/tiff/`:

```bash
python -c "from necropsy.engine import Engine; from necropsy.emit import emit_spec, write_spec; d = open('spike/samples/mystery_e', 'rb').read(); print(write_spec(emit_spec(Engine().run(d), d), 'build/emitted'))"
```

Run the tests:

```bash
python -m pytest tests -q
node --test tests/ui/js/logic.test.mjs tests/ui/js/screens.test.mjs
```

## Scope

NECROPSY's claim is that it never reports what it did not establish, and that includes its own limits.

- **Raster images.** A layout is width, height, bit depth, row alignment, header and data region.
- **Formats:** PCX (one or more planes, uncompressed or run-length), TGA (image types 1, 2, 3 and run-length 9, 10, 11), PBM, PGM and PPM (P1 to P6), and TIFF (one strip, several strips or tiles; uncompressed, PackBits, LZW, Deflate or LZMA).
- **Refused, with the reason named:** CCITT G3 and G4, JPEG, old-style JPEG, WebP, SGILog and ZSTD TIFF; planar configuration 2; any TIFF Predictor other than 1. These are recognised from the file's declarations and never decoded as something else.
- **Not read yet:** TIFF FillOrder, old-style LSB-first LZW, and LZMA in any form but xz.
- **The TGA 2.0 extension area must declare at least 495 bytes.** Files that declare less are not recovered: two in the held-out set declare 494 and 0, and the first names Autodesk 3ds Max as its writer.
- **Rows are shown as stored.** The TGA origin bit is read and reported, not acted on.
- **Not previewed:** a TIFF with several sub-byte samples per pixel (it says why), and any image over the payload's pixel budget. These resolve with their full evidence but show no picture.
- **A probe match decides the reading.** A headerless file whose bytes 1 and 2 happen to pass the TGA probe's signature check is examined only as TGA.
- **Generic search is bounded.** `FAILED` means nothing closed within the axes and budget above, not that no layout exists.

## Built with Kiro

Everything here can be checked in [`.kiro/`](.kiro), [`docs/KIRO-LOG.md`](docs/KIRO-LOG.md) and the git history.

**Specs.** Seven specs, each with `requirements.md`, `design.md` and `tasks.md`, every task checked:

| Spec | Requirements | Tasks |
|---|---:|---:|
| [`structure-inference-engine`](.kiro/specs/structure-inference-engine) | 12 | 22 (95 checklist items with sub-tasks) |
| [`necropsy-ui`](.kiro/specs/necropsy-ui) | 20 | 23 (tasks 24 to 53 were built outside the spec by Claude Code: [`docs/UI-CLARITY-PASS.md`](docs/UI-CLARITY-PASS.md)) |
| [`gate-adversary`](.kiro/specs/gate-adversary) | 3 | 3 |
| [`real-corpus`](.kiro/specs/real-corpus) | 6 | 4 |
| [`necropsy-mcp`](.kiro/specs/necropsy-mcp) | 6 | 8 |
| [`format-coverage`](.kiro/specs/format-coverage) | 20 | 40 (task 31 folded into 30) |
| [`render-fidelity`](.kiro/specs/render-fidelity) | 12 | 8 (13 sub-tasks) |

**The Decision Record.** The engine requirements open with 33 numbered decisions. Items 28 to 33 came with the `format-coverage` spec: the five principle calls it was written against, and one reversal (item 33: an LZW strip may end without its end code when its output is exactly full and no whole byte is left). Each records a design decision or reversal and the alternatives not taken; most also record the measurement behind it. The design states 17 numbered correctness properties.

**Steering.** Five files in `.kiro/steering/`. Always on: `project.md` (scope, free-tier hosting, commit discipline) and `parsers.md` (structured errors, never raise, a property test for each parser). Path-scoped: `engine.md` (standard library only, bounds-checked lengths, explicit endianness), `tests.md` (offline, deterministic, fixtures from documented byte layouts) and `ui.md` (the UI calls the engine and never re-implements inference).

`ui.md` never applied. Its pattern was `necropsy/ui/**`, a path that never existed, because the UI was built in `public/` and `web/`, so Kiro never included it automatically. It was found on 25 Nov 2026 during a UI audit; the front end, read by hand, formats the engine's payload and runs no inference of its own. The pattern was corrected on 25 Nov to `public/**` and `web/**`, and `tests/test_steering.py` now fails if any steering pattern matches no tracked file.

**Hooks.** `.kiro/hooks/kiro-usage-log.json` appends every file the Kiro agent saves or creates, with the time and git HEAD, to `docs/KIRO-LOG.md`: 1,376 rows at `8585f32`. `.kiro/hooks/heldout-guard.json` runs before every agent tool call and blocks any call that names the held-out files ([above](#held-out-files)). Files written by commands Kiro ran, rather than by its file tools, are not logged. A git pre-commit hook (`.githooks/pre-commit`) blocks a UTF-8 byte-order mark in `.kiro/`, because a BOM before `---` breaks steering front matter.

**Agents.** Three custom agents are defined in `.kiro/agents/` with scoped permissions: `dev` (read, write, shell) implements one task, runs its tests and commits it; `reviewer` (read and shell, no write tool) reviews without editing; `spec` (read and write) is told to write only inside `.kiro/specs/`. In practice the work ran through the default agent: Kiro's session history records no invocation of any of the three. The only subagents it delegated to were its own built-in spec workflow agents (task execution, requirements, requirement detailing).

**MCP and Powers.** Kiro built the MCP server and the Power from the `necropsy-mcp` spec, and both were checked from inside Kiro: through the workspace server, and through the Power installed in an empty workspace.

**Spec to parser.** Kiro also closed the loop the other way: from a spec NECROPSY emitted, it wrote a working parser in a clean-room session ([above](#from-spec-to-working-parser)).

**Division of work.**

- **Kiro wrote**, through its spec workflow, the specs, the engine, emitter, report, web service, the original front end (UI tasks 1 to 23), MCP server, Power, the example parser and their tests. 157 of the 276 commits at `8585f32` are per-task commits (named `Task <n>: ...`, or `render-fidelity <n>: ...` for the last spec). Kiro wrote the `format-coverage` spec and ran its 40 tasks from a single prompt; the questions it stopped to ask are recorded in its commits.
- **Claude Code built the final UI clarity passes**, outside Kiro's spec workflow, on Rehaan's call of 25 Nov 2026: UI tasks 24 to 28, which are the landing page, the state line under the header, a title and plain-word line on every region (the glossary in `public/js/words.js`), the replay caption and pending placeholder, and the ambiguity grid. A second pass on 25 Nov, also Rehaan's call, added UI tasks 29 to 36: a single-column result in reading order, the evidence (bytes and header values) collapsed by default, the recovered image scaled to fill its frame, a sample click that runs the same busy upload flow as a dropped file, a bigger and slower replay, a light and dark theme switch, a more visible "Examine another file" button, and self-hosted Roboto and Poppins fonts. A third pass, also on 25 Nov, added UI tasks 37 to 39: three real pictures from ImageMagick's and Pillow's test suites lead the sample list, and the engine's recorded steps are shown one by one on the examining screen before the result opens (task 39 supersedes 37, which hid the replay's controls during its first run). A fourth pass the same day added UI tasks 40 to 46: the header stays on screen, the evidence is shown in full again (reversing task 30), every finding is explained in plain words (why the reading fits, what each step and correction did, what each header value holds), files that fit at the first check show that check too, a favicon and a home link, a rewritten landing page, and a formatting cleanup. UI task 47 set the reading cards out as labelled rows. UI tasks 48 to 51 (26 and 27 Nov) added plain words for the new decoders' reasons, a page that describes itself to crawlers and link previews, and a redesign: a typeface with character, the first screen's real results as exhibits of different size, outcome colours, and the examiner ghost. UI tasks 52 and 53 (27 and 29 Nov) balanced the exhibits, with Exhibit A a real PCX from Pillow's test suite, and made each tried layout say which reading it was. That is the whole visible surface of the product as it stands. Claude Code also wrote those tasks' tests, edited older Kiro-written UI tests where the markup changed, and fixed `.kiro/steering/ui.md`. Commits are named `UI task <n>:`; the record, with every break-and-restore run, is [`docs/UI-CLARITY-PASS.md`](docs/UI-CLARITY-PASS.md).
- **Claude Code** also did the scaffolding, git, CI, deploy configuration, the steering, hook and agent files, this README and its icon, and the prompts Rehaan gave Kiro (written in a separate Claude chat until 20 Nov, in Claude Code after that).
- **Claude Code also verified Kiro's work independently**, from the spec rather than the code: the independent reimplementation above, pixel comparisons against Pillow, a do-nothing parser run against every emitted RLE spec, and, for `format-coverage`, its own render-versus-Pillow check, six break checks on the principle calls, and the held-out set (sourced, sealed and run once). It also made the principle calls that spec was written against, on Rehaan's delegation, and recorded them as such. Commits made with Claude Code carry a `Co-Authored-By: Claude` trailer: 66 of the 276 at `8585f32`.

## Repository layout

```
.kiro/                 specs, steering, hooks and agents
necropsy/engine/       probes, closure gate, trailer registry, revision, generic search, coherence
necropsy/emit/         spec emitter and the necropsy-layout block
necropsy/report/       plain-text report renderer
app.py, web/           FastAPI analysis service: payload, pixel decoding, spec zip
necropsy_mcp/          MCP server: analyse and emit_spec over stdio
powers/necropsy/       Kiro Power: the server bundled with a skill
public/                static front end and the sample files it offers
examples/              a parser Kiro wrote from an emitted spec, clean room
tests/                 engine, emitter and property tests; tests/ui/ for the service and front end
spike/                 corpus generator, samples, real files, held-out files, independent verification
tools/                 usage-log hook, BOM guard, browser probes, deploy helpers
docs/                  Kiro usage log, acceptance captures, README images
.github/workflows/     CI
```

## Licence

MIT. See [LICENSE](LICENSE).
