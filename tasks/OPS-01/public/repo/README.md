# tonekit

A small utility for 16-bit WAV files: gain, normalize, fades and silence trimming. Python standard library only.

```
python3 -m tonekit.cli in.wav out.wav --normalize -1 --fade-in 20 --fade-out 50
python3 -m tonekit.cli in.wav --info
```

Run the tests with `python3 -m unittest`.
