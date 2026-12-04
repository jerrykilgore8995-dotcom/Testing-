#!/usr/bin/env python3
"""Fetch the traced model cards needed by the Cat. 22 calibration fixtures."""

import argparse
import hashlib
from pathlib import Path
import re
from urllib.request import urlopen

ORCAD = "https://ltwiki.org/files/LTspiceIV/Mixed%20Part%20List/Spice-Models-collection/"
SOURCES = (
    ("ebipolar.lib", ORCAD + "ebipolar.lib",
     "76bb4b024f91527c84cb28203cc0af1797ab5ba1a0382d82a59198a26a2ba783"),
    ("bipolar.lib", ORCAD + "bipolar.lib",
     "c5e0e8839925adb5e550a6654a8d5d1c0634a0fd0f58e03c9701e24d9aa08b5b"),
    ("jdiode.lib", ORCAD + "jdiode.lib",
     "a8c42c0d489d18c40d5cbbd0ebbd757ab4a621ca3d2032306ccb638a843e3247"),
    ("standard.jft", "https://raw.githubusercontent.com/evenator/LTSpice-Libraries/"
     "8b77969893ad4330b9ec288e4da48121f7914b0a/cmp/standard.jft",
     "5a9f798e94ec31c766e847888652b67ac100b19ee9de00c67794da4d9e577de4"),
    ("1N914.LIB", "https://central.aeminc.com/docs/ENGINEERING/CSM/1N914.LIB",
     "3b9a0db01f2d6ce870a43e07493aa9f4ffd2cb93a858223b5dcbc0d827087413"),
)
NXP_MODELS = (
    ("sst.txt", "https://raw.githubusercontent.com/peteut/spice-models/"
     "f9a7f37b9f58dd87021d0f41eff56a455cb4a23b/nxp/sst/sst.txt",
     "87ee694b758f1dd2f6b7808177927e16dc816c4a591a948048048d6555b816a5"),
    ("diodes.txt", "https://raw.githubusercontent.com/peteut/spice-models/"
     "f9a7f37b9f58dd87021d0f41eff56a455cb4a23b/nxp/diodes/diodes.txt",
     "fdf72148a1b88f328fd74887d001c2c9fda20d9fdb4d0d50d81ddd5040064708"),
    ("pwrbjt.lib", ORCAD + "pwrbjt.lib",
     "30a0b2113b846773bf8dc3f872c0edaed5312f72b3907f053aaba5badf6b8034"),
    ("1N4148.LIB", "https://central.aeminc.com/docs/ENGINEERING/CSM/1N4148.LIB",
     "61e9e5b7ec11b2ed3c0429ace26cf40a436b623701c8935729565b0e9c7941d0"),
)
TONE_MODELS = (
    ("2N4871.LIB", "https://central.aeminc.com/docs/ENGINEERING/CSM/2N4871.LIB",
     "c4e342629b08672f778c8e2c2cd942a6922b3cadeac725ca49ea9f3496812f73"),
    ("thyristor.lib", ORCAD + "thyristor.lib",
     "1beed95886e0dcd3cfabfcbdecb28ec14f3c38a7ea0e478a4702738b3ce1e6e0"),
    ("anl_misc.lib", ORCAD + "anl_misc.lib",
     "c97e24cbaee9c30470f7f7f8fa40835f886f15ddfa0bcdb128573b1ebf5497b1"),
)
STOCK_MODELS = (
    ("ebipolar.lib", "BC550C", ("BC167", "BC184", "BC382")),
    ("ebipolar.lib", "BC560C", ("BC212",)),
    ("sst.txt", "QBCX56", ("BFR40",)),
    ("sst.txt", "QBCX52", ("BFR80",)),
    ("diodes.txt", "BZX79-C6V8", ("BZY88C6V8",)),
    ("diodes.txt", "BZX84-C9V1", ("BZY88C9V1",)),
    ("pwrbjt.lib", "TIP31", ("TIP31",)),
)
DESTINATION = Path(__file__).resolve().parent.parent / "spice/models/band-bench-models.inc"

MODEL_NAMES = (
    ("ebipolar.lib", "BC550C", ("BC168", "BC169", "BC169C")),
    ("ebipolar.lib", "BC560C", ("BC214",)),
    ("bipolar.lib", "Q2N4058", ("2N4058",)),
    ("bipolar.lib", "Q2N3702", ("2N3702",)),
    ("jdiode.lib", "OA95", ("SFD108",)),
    ("standard.jft", "2N5484", ("SPF321",)),
    ("standard.jft", "2N5486", ("SPF321_AMP",)),
)


def load_source(name, url, checksum, directory):
    if directory:
        raw = (directory / name).read_bytes()
    else:
        with urlopen(url, timeout=20) as response:
            raw = response.read()
    if hashlib.sha256(raw).hexdigest() != checksum:
        raise ValueError(f"{name} differed from the reviewed file")
    return raw.decode("latin1").replace("\r\n", "\n")


def selected_models(source, part, aliases):
    pattern = rf"^\.model[ \t]+{re.escape(part)}(?=[ \t])[^\n]*(?:\n\+[^\n]*)*"
    matches = re.findall(pattern, source, flags=re.MULTILINE | re.IGNORECASE)
    if len(matches) != 1:
        raise ValueError(f"Expected one {part} model, found {len(matches)}.")
    model = matches[0]
    if part in ("2N5484", "2N5486"):
        # ngspice level 1 does not implement LTspice's avalanche extensions.
        model = re.sub(r"(?i)\s+(?:Alpha|Vk|mfg)=\s*\S+?(?=\s|\))", "", model)
    return [re.sub(r"^(\.model)\s+\S+", rf"\1 {alias}", model, flags=re.IGNORECASE)
            for alias in aliases]


def subcircuit(source, name):
    pattern = rf"^\.subckt[ \t]+{re.escape(name)}[ \t]+.*?^\.ends[^\n]*"
    matches = re.findall(pattern, source, flags=re.MULTILINE | re.IGNORECASE | re.DOTALL)
    if len(matches) != 1:
        raise ValueError(f"Expected one {name} subcircuit, found {len(matches)}.")
    return matches[0]


def tone_dependencies(libraries):
    # Evaluate the OrCAD helper equations directly. ngspice's XSPICE
    # translation of TABLE/POLY collapsed to a sub-femtosecond timestep.
    helpers = [subcircuit(libraries["thyristor.lib"], name)
               for name in ("gen_ujt", "gen_ujtm", "gen_ujtm1", "gen_ujtl")]
    helpers.extend(subcircuit(libraries["anl_misc.lib"], name) for name in ("yx", "zx"))
    equivalents = (
        ("elimv vbb 0 table { v(b2,b1)} (0,0) (20,20)",
         "blimv vbb 0 v=min(max(v(b2,b1),0),20)"),
        ("eimonlim vmonl 0 table {i(vmon)} (0,0) (50m,50m)",
         "bimonlim vmonl 0 v=min(max(i(vmon),0),50m)"),
        ("ecopy  3 6 poly(2) (1,2) (4,5) 0 0 0 0 1", "bcopy 3 6 v=v(1,2)*v(4,5)"),
        ("eout   4 6 poly(2) (1,2) (3,0) 0 0 0 0 1", "bout 4 6 v=v(1,2)*v(3)"),
    )
    text = "\n".join(helpers)
    for old, new in equivalents:
        if text.count(old) != 1:
            raise ValueError(f"Missing OrCAD compatibility expression: {old}")
        text = text.replace(old, new)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, help="Read reviewed original files from this directory")
    parser.add_argument("--with-power-and-line", action="store_true",
                        help="Also prepare models for the regulator and separate line amplifier")
    parser.add_argument("--full-card", action="store_true",
                        help="Also prepare the original 2N4871 tone-oscillator models")
    args = parser.parse_args()
    include_power = args.with_power_and_line or args.full_card
    sources = SOURCES
    if include_power:
        sources += NXP_MODELS
    if args.full_card:
        sources += TONE_MODELS
    libraries = {name: load_source(name, url, checksum, args.source_dir)
                 for name, url, checksum in sources}
    lines = ["* Locally assembled. Refer to docs/reference.md for provenance."]
    for name, part, aliases in MODEL_NAMES:
        lines.append(f"* {part} from {name}")
        lines.extend(selected_models(libraries[name], part, aliases))
    lines.append(libraries["1N914.LIB"].rstrip())
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    DESTINATION.write_text("\n".join(lines) + "\n", encoding="ascii")
    if include_power:
        lines = ["* Regulator and line amplifier device models."]
        for name, part, aliases in STOCK_MODELS:
            lines.append(f"* {part} from {name}")
            lines.extend(selected_models(libraries[name], part, aliases))
        selected, = selected_models(libraries["diodes.txt"], "BZX79-C6V8",
                                    ("BZY88C6V8_SELECTED",))
        # ADC 441 specifies a selected 1% regulator zener. This shift puts
        # the modeled 5 mA point at 6.82 V (unselected vendor card: 6.67 V).
        lines.append(selected.replace("BV=6.9480", "BV=7.0980"))
        lines.append(libraries["1N4148.LIB"].rstrip())
        DESTINATION.with_name("power-and-line-models.inc").write_text(
            "\n".join(lines) + "\n", encoding="ascii"
        )
    if args.full_card:
        lines = [libraries["2N4871.LIB"].rstrip()]
        lines.append(tone_dependencies(libraries))
        lines.append(".subckt CAT22_2N4871 e b1 b2\nXdevice b2 e b1 2N4871\n.ends")
        DESTINATION.with_name("tone-models.inc").write_text(
            "\n".join(lines) + "\n", encoding="ascii"
        )


if __name__ == "__main__":
    main()
