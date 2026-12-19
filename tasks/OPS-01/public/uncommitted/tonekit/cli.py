"""Command line: python3 -m tonekit.cli in.wav [out.wav] [options]"""
import argparse
import math

from . import process
from .wavio import read_wav, write_wav


def main(argv=None):
    parser = argparse.ArgumentParser(prog="tonekit")
    parser.add_argument("source")
    parser.add_argument("target", nargs="?")
    parser.add_argument("--info", action="store_true", help="print the peak level and the duration")
    parser.add_argument("--mono", action="store_true", help="fold to mono")  # TODO(ines): decide on -3 dB or -6 dB
    parser.add_argument("--trim", action="store_true", help="remove silence from both ends")
    parser.add_argument("--gain", type=float, metavar="DB")
    parser.add_argument("--normalize", type=float, metavar="DB")
    parser.add_argument("--fade-in", type=float, metavar="MS")
    parser.add_argument("--fade-out", type=float, metavar="MS")
    args = parser.parse_args(argv)

    clip = read_wav(args.source)
    if args.mono:
        clip = type(clip)(clip.rate, 1, tuple(sum(f) / len(f) for f in clip.frames()))
    if args.trim:
        clip = process.trim_silence(clip)
    if args.gain is not None:
        clip = process.gain(clip, args.gain)
    if args.normalize is not None:
        clip = process.normalize(clip, args.normalize)
    if args.fade_in is not None:
        clip = process.fade_in(clip, args.fade_in)
    if args.fade_out is not None:
        clip = process.fade_out(clip, args.fade_out)
    if args.info:
        level = process.peak(clip)
        shown = f"{20 * math.log10(level):.2f} dBFS" if level > 0 else "silent"
        print(f"peak {shown}, {clip.duration:.3f} s")
    if args.target:
        write_wav(args.target, clip)


if __name__ == "__main__":
    main()
