import unittest

from tonekit import process
from tonekit.clip import Clip


def mono(*samples, rate=1000):
    return Clip(rate, 1, samples)


class LevelTest(unittest.TestCase):
    def test_gain(self):
        self.assertAlmostEqual(process.gain(mono(0.25), 6.0206).samples[0], 0.5, places=5)

    def test_normalize(self):
        out = process.normalize(mono(0.1, -0.2, 0.4), -6.0206)
        self.assertAlmostEqual(process.peak(out), 0.5, places=5)

    def test_normalize_silence(self):
        self.assertEqual(process.normalize(mono(0.0, 0.0)).samples, (0.0, 0.0))


class FadeTest(unittest.TestCase):
    def test_fade_in(self):
        self.assertEqual(process.fade_in(mono(1, 1, 1, 1, 1, 1), 4).samples, (0, 0.25, 0.5, 0.75, 1, 1))

    def test_fade_out(self):
        self.assertEqual(process.fade_out(mono(1, 1, 1, 1, 1, 1), 4).samples, (1, 1, 0.75, 0.5, 0.25, 0))


class TrimTest(unittest.TestCase):
    def test_leading_silence(self):
        out = process.trim_silence(mono(0, 0, 0.5, 0.4, 0.3, 0, 0))
        self.assertEqual(out.samples[0], 0.5)

    def test_all_silent(self):
        self.assertEqual(process.trim_silence(mono(0, 0)).samples, ())


if __name__ == "__main__":
    unittest.main()
