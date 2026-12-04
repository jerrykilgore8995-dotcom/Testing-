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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, help="Read reviewed original files from this directory")
    args = parser.parse_args()
    libraries = {name: load_source(name, url, checksum, args.source_dir)
                 for name, url, checksum in SOURCES}
    lines = ["* Locally assembled. Refer to docs/reference.md for provenance."]
    for name, part, aliases in MODEL_NAMES:
        lines.append(f"* {part} from {name}")
        lines.extend(selected_models(libraries[name], part, aliases))
    lines.append(libraries["1N914.LIB"].rstrip())
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    DESTINATION.write_text("\n".join(lines) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
