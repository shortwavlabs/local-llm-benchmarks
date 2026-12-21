"""Reading and writing 16-bit PCM WAV files."""
import array
import sys
import wave

from .clip import Clip


def read_wav(path):
    with wave.open(str(path), "rb") as f:
        if f.getsampwidth() != 2:
            raise ValueError(f"{path}: only 16-bit files are supported")
        data = array.array("h", f.readframes(f.getnframes()))
        rate, channels = f.getframerate(), f.getnchannels()
    if sys.byteorder == "big":
        data.byteswap()
    return Clip(rate, channels, tuple(s / 32768 for s in data))


def write_wav(path, clip):
    """Values outside the 16-bit range are clipped."""
    data = array.array("h", (max(-32768, min(32767, round(s * 32768))) for s in clip.samples))
    if sys.byteorder == "big":
        data.byteswap()
    with wave.open(str(path), "wb") as f:
        f.setnchannels(clip.channels)
        f.setsampwidth(2)
        f.setframerate(clip.rate)
        f.writeframes(data.tobytes())
