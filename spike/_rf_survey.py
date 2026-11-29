"""Survey for the render-fidelity spec: which files are touched by each of the three cases. Reads spike/samples/ files and spike/samples/real/ only."""
import io
from pathlib import Path
from PIL import Image
from necropsy.engine import Engine
from web.serialise import to_payload

DIRS = [Path("spike/samples"), Path("spike/samples/real")]
for d in DIRS:
    for p in sorted(d.iterdir()):
        if not p.is_file():
            continue
        data = p.read_bytes()
        try:
            r = Engine().run(data)
        except Exception as e:
            print(p.name, "ENGINE", e)
            continue
        if r.status != "RESOLVED":
            continue
        c = r.candidate
        h = c.hypothesis
        names = {f.name: f.value for f in h.fields}
        if h.probe_name == "tiff":
            spp = names.get("samples_per_pixel", (1,))[0]
            bps = names.get("bits_per_sample", (0,))[0]
            pi = names.get("photometric_interpretation", (None,))[0]
            flag = []
            if pi == 3:
                flag.append("PALETTE")
            if bps < 8 and spp > 1:
                flag.append("SUBBYTE-MULTI")
            if bps >= 8 and spp == 2:
                flag.append("SPP2")
            if flag:
                rend = to_payload(r, data, 1.0)["candidates"][0]["render"]
                print(p.name, "tiff", "bps", bps, "spp", spp, "pi", pi, flag, rend.get("note") or rend.get("failure"))
        if h.probe_name == "tga" and h.bit_depth == 16:
            it = names["image_type"][0]
            desc = names["image_descriptor"][0]
            rend = to_payload(r, data, 1.0)["candidates"][0]["render"]
            print(p.name, "tga16 type", it, "desc", hex(desc), rend.get("note") or rend.get("failure"))
for n in ["libtiff_palette-1c-8b.tiff", "goimage_video-001-paletted.tiff"]:
    im = Image.open("spike/samples/real/" + n)
    cm = im.tag_v2.get(320)
    k = len(cm) // 3
    pal = im.getpalette()
    hi = all(pal[3 * i + c] == cm[c * k + i] >> 8 for i in range(k) for c in range(3))
    sc = all(pal[3 * i + c] == cm[c * k + i] * 255 // 65535 for i in range(k) for c in range(3))
    print(n, im.mode, "count", len(cm), "bps", im.tag_v2.get(258), "high-byte rule equal:", hi, "x*255//65535 equal:", sc)
