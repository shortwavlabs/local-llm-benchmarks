import tempfile
import unittest
from pathlib import Path

from tonekit.clip import Clip
from tonekit.wavio import read_wav, write_wav


class RoundTripTest(unittest.TestCase):
    def test_stereo(self):
        clip = Clip(44100, 2, (0.5, -0.5, 0.25, -1.0))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.wav"
            write_wav(path, clip)
            self.assertEqual(read_wav(path), clip)


if __name__ == "__main__":
    unittest.main()
