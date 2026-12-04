#!/usr/bin/env python3
"""Extract the two source-attributed Philips models for local ngspice use."""

import argparse
from pathlib import Path
import re
import urllib.request

LIBRARY_URL = (
    "https://raw.githubusercontent.com/evenator/LTSpice-Libraries/"
    "8b77969893ad4330b9ec288e4da48121f7914b0a/cmp/standard.bjt"
)
MODELS = {"BC547C": "NPN", "BC557B": "PNP"}
DESTINATION = Path(__file__).resolve().parent.parent / "spice/models/front-end-models.inc"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library", type=Path, help="Use an existing standard.bjt file")
    args = parser.parse_args()
    if args.library:
        text = args.library.read_text(encoding="latin1")
    else:
        with urllib.request.urlopen(LIBRARY_URL, timeout=30) as response:
            text = response.read().decode("latin1")
    lines = []
    for name, polarity in MODELS.items():
        pattern = rf"^\.model\s+{name}\s+{polarity}\s*\(.*\)\s*$"
        matches = re.findall(pattern, text, flags=re.IGNORECASE | re.MULTILINE)
        if len(matches) != 1:
            raise ValueError(f"Expected one {name} model, got {len(matches)}")
        # Drop LTspice library metadata that ngspice does not recognize.
        model = re.sub(r"\s+(?:Vceo|Icrating|mfg)=\S+?(?=\s|\))", "", matches[0])
        lines.append(model.strip())
    DESTINATION.write_text("* Local Philips model cards extracted from standard.bjt\n" +
                           "\n".join(lines) + "\n", encoding="ascii")


if __name__ == "__main__":
    main()
