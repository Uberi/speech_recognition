import struct
from unittest.mock import Mock

import numpy as np
import pytest

import speech_recognition as sr
from examples.pcm_recognizer.speech_recognition_pcm_plugin import recognizer_methods


def test_pcm_example_reuses_transcriber_and_preserves_signed_samples():
    ((name, recognize),) = recognizer_methods()
    assert name == "recognize_local_pcm"
    recognizer = sr.Recognizer()
    model = Mock()
    model.transcribe.side_effect = ["first", "second"]
    frames = struct.pack("<hhh", -32768, 0, 32767)
    audio = sr.AudioData(frames, 16000, 2)

    assert recognize(recognizer, audio, transcriber=model) == "first"
    assert recognize(recognizer, audio, transcriber=model) == "second"
    samples = model.transcribe.call_args.args[0]
    assert samples.dtype == np.float32
    np.testing.assert_array_equal(samples, [-1.0, 0.0, 32767 / 32768])
    assert model.transcribe.call_args.kwargs == {"sample_rate": 16000}
    assert audio.frame_data == frames


def test_pcm_example_resamples_unsigned_audio_and_propagates_errors():
    ((_, recognize),) = recognizer_methods()
    model = Mock()
    model.transcribe.side_effect = ValueError("unsupported length")
    audio = sr.AudioData(bytes([128, 192, 128]), 8000, 1)

    with pytest.raises(ValueError, match="unsupported length"):
        recognize(sr.Recognizer(), audio, transcriber=model)
    samples = model.transcribe.call_args.args[0]
    np.testing.assert_array_equal(samples, [0.0, 0.25, 0.5, 0.25, 0.0])
    assert model.transcribe.call_args.kwargs == {"sample_rate": 16000}
