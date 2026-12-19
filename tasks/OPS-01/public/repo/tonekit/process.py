"""Level and envelope operations. Every function returns a new clip."""


def db_to_gain(db):
    return 10 ** (db / 20)


def peak(clip):
    """The level of the loudest sample, 0.0 for an empty clip."""
    return max(clip.samples, default=0.0)


def gain(clip, db):
    factor = db_to_gain(db)
    return clip.with_samples(s * factor for s in clip.samples)


def normalize(clip, target_db=-1.0):
    """Scale the clip so that its loudest sample is at target_db. Silence is returned unchanged."""
    level = peak(clip)
    if level <= 0.0:
        return clip
    factor = db_to_gain(target_db) / level
    return clip.with_samples(s * factor for s in clip.samples)


def fade_in(clip, ms):
    """Linear ramp from silence to full level over the first ms milliseconds."""
    length = int(clip.rate * ms / 1000)
    out = list(clip.samples)
    for i in range(min(length, len(out))):
        out[i] *= i / length
    return clip.with_samples(out)


def fade_out(clip, ms):
    """Linear ramp from full level to silence over the last ms milliseconds."""
    length = int(clip.rate * ms / 1000)
    out = list(clip.samples)
    for i in range(min(length, len(out))):
        out[-1 - i] *= i / length
    return clip.with_samples(out)


def trim_silence(clip, threshold=0.001):
    """Remove the silent frames before the first and after the last audible frame."""
    frames = clip.frames()
    loud = [i for i, frame in enumerate(frames) if max(abs(s) for s in frame) > threshold]
    if not loud:
        return clip.with_samples(())
    return clip.with_samples(s for frame in frames[loud[0]:loud[-1]] for s in frame)
