"""The clip type that every operation takes and returns."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Clip:
    """Samples are floats from -1 to 1. Channels are interleaved: L R L R ... for stereo."""

    rate: int
    channels: int
    samples: tuple

    def with_samples(self, samples):
        return Clip(self.rate, self.channels, tuple(samples))

    def frames(self):
        """One tuple per moment in time, holding one sample per channel."""
        return [self.samples[i:i + self.channels] for i in range(0, len(self.samples), self.channels)]

    @property
    def duration(self):
        return len(self.samples) / self.channels / self.rate
