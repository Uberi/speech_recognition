#!/usr/bin/env python3

import unittest
from unittest import mock

import speech_recognition as sr


def _make_mock_pyaudio(open_side_effect=None):
    fake_stream = mock.MagicMock()
    fake_stream.is_stopped.return_value = False

    fake_audio = mock.MagicMock()
    fake_audio.get_device_count.return_value = 1
    fake_audio.get_default_input_device_info.return_value = {
        "defaultSampleRate": 16000.0
    }
    if open_side_effect is not None:
        fake_audio.open.side_effect = open_side_effect
    else:
        fake_audio.open.return_value = fake_stream

    fake_pyaudio = mock.MagicMock()
    fake_pyaudio.paInt16 = 8
    fake_pyaudio.get_sample_size.return_value = 2
    fake_pyaudio.PyAudio.return_value = fake_audio
    return fake_pyaudio, fake_audio, fake_stream


class TestMicrophone(unittest.TestCase):
    def test_enter_reraises_stream_open_error_and_cleans_up(self):
        fake_pyaudio, fake_audio, _ = _make_mock_pyaudio(
            open_side_effect=OSError(-9999, "Unanticipated host error")
        )
        with mock.patch.object(
            sr.Microphone, "get_pyaudio", return_value=fake_pyaudio
        ):
            mic = sr.Microphone()

        fake_audio.terminate.reset_mock()
        entered = False
        with self.assertRaises(OSError) as ctx:
            with mic:
                entered = True

        self.assertFalse(entered)
        self.assertEqual(ctx.exception.errno, -9999)
        fake_audio.terminate.assert_called_once()
        self.assertIsNone(mic.stream)
        self.assertIsNone(mic.audio)

    def test_exit_when_stream_and_audio_are_none(self):
        fake_pyaudio, _, _ = _make_mock_pyaudio()
        with mock.patch.object(
            sr.Microphone, "get_pyaudio", return_value=fake_pyaudio
        ):
            mic = sr.Microphone()

        mic.__exit__(None, None, None)
        self.assertIsNone(mic.stream)
        self.assertIsNone(mic.audio)

    def test_context_manager_normal_open_and_close(self):
        fake_pyaudio, fake_audio, fake_stream = _make_mock_pyaudio()
        with mock.patch.object(
            sr.Microphone, "get_pyaudio", return_value=fake_pyaudio
        ):
            mic = sr.Microphone()

        fake_audio.terminate.reset_mock()
        with mic as source:
            self.assertIs(source, mic)
            self.assertIsNotNone(mic.stream)

        fake_stream.stop_stream.assert_called_once()
        fake_stream.close.assert_called_once()
        fake_audio.terminate.assert_called_once()
        self.assertIsNone(mic.stream)
        self.assertIsNone(mic.audio)


if __name__ == "__main__":
    unittest.main()
