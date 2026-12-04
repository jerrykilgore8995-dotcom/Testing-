"""Build the ADC 441 audio reference fixture with ideal rails and mode wiring."""

from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

BENCH = Path(__file__).resolve().parent.parent / "spice/testbenches"
PROCESSING = ("encode", "vocal", "boom")
MODES = (*PROCESSING, "direct", "decode")
MIX_RESISTORS = {
    "encode": (11000, 11300, 8870, 9530),
    "vocal": (1e15, 1e15, 8870, 9530),
    "boom": (11000, 11300, 1e15, 1e15),
}
BAND_OUTPUTS = tuple(f"b{i}_out" for i in range(1, 5))
BAND_CONTROLS = tuple(f"xbands.b{i}_cv_out" for i in range(1, 5))
COMB_TONES = (100, 250, 500, 1000, 2000, 3000, 5000, 7500, 10000)
COMB_TOPS = (10000, 11500)


def comb_program(variant, level, top):
    suffix = "" if top == COMB_TONES[-1] else f"-{top}"
    return f"comb-{variant}-{level}{suffix}"


def make_deck(mode):
    deck = (BENCH / "ideal-rail-audio.cir").read_text(encoding="ascii")
    if mode in ("vocal", "boom"):
        deck = re.sub(r"^\.param mix1=.*$", f'.include "../{mode}-mod/mix-resistors.inc"',
                      deck, flags=re.MULTILINE)
    if mode == "direct":
        deck = deck.replace("Vencode send record 0", "Vencode send record 0\nVdirect record 0 0")
    if mode == "decode":
        deck = deck.replace("Vencode send record 0", "Vdecode send decode 0")
    return deck


def run_spice(executable, deck, commands, timeout=150):
    with TemporaryDirectory(prefix="cat22-reference-") as folder:
        source = Path(folder) / "audio.cir"
        wave = Path(folder) / "wave.dat"
        source.write_text(deck + ".control\nset wr_singlescale\nset wr_vecnames\nset numdgt=12\n"
                          + commands.replace("@WAVE@", str(wave))
                          + "\nquit\n.endc\n.end\n", encoding="ascii")
        job = subprocess.run([executable, "-n", "-b", str(source)], capture_output=True,
                             text=True, cwd=BENCH, timeout=timeout, check=True)
        if not wave.exists() or "aborted" in job.stderr:
            raise RuntimeError(job.stderr[-1600:] or job.stdout[-1600:])
        return wave.read_text(encoding="ascii")
