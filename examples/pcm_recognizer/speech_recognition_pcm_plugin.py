"""Example plugin for a caller-owned model that accepts 16 kHz float32 PCM."""

from speech_recognition.experimental.plugins import hookimpl


def recognize_local_pcm(self, audio_data, *, transcriber):
    import numpy as np

    raw = audio_data.get_raw_data(convert_rate=16000, convert_width=2)
    samples = np.frombuffer(raw, dtype="<i2").astype(np.float32)
    samples /= 32768.0
    return transcriber.transcribe(samples, sample_rate=16000)


@hookimpl
def recognizer_methods():
    return [("recognize_local_pcm", recognize_local_pcm)]
