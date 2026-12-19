# Normalize is too loud on some files, and stereo fades are wrong

Version 0.3.0.

**Normalize.** `--normalize -1` should leave the loudest sample at -1 dBFS. Most of my files are fine. On a few kick drum
recordings the result is clipped instead. One of them comes out with no change at all. In an editor, those files have
their biggest swing below the zero line.

**Stereo fades.** `--fade-in 100` on a stereo file reaches full level after about 50 ms, not 100 ms, and during the fade
the two channels are not quite at the same level. Mono files are right. I only tried the fade-in.
