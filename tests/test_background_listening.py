import unittest
from threading import Event
from unittest.mock import MagicMock, Mock

import speech_recognition as sr


class TestBackgroundListening(unittest.TestCase):
    def setUp(self):
        self.source = MagicMock(spec=sr.AudioSource)
        self.source.__enter__.return_value = self.source
        self.source.CHUNK = 160
        self.source.SAMPLE_RATE = 16000
        self.source.SAMPLE_WIDTH = 2
        self.source.stream = Mock()

    def test_stop_while_waiting_for_speech(self):
        self.check_stop_between_reads(b"\x00\x00")

    def test_stop_during_speech(self):
        self.check_stop_between_reads(b"\xff\x7f")

    def check_stop_between_reads(self, sample):
        reading = Event()
        resume = Event()
        callback = Mock()

        def read(size):
            if self.source.stream.read.call_count == 2:
                reading.set()
                resume.wait(5)
            # Keep the test bounded even if the listener misses the stop request.
            if self.source.stream.read.call_count > 2:
                return b""
            return sample * size

        self.source.stream.read.side_effect = read
        stop = sr.Recognizer().listen_in_background(self.source, callback)
        try:
            self.assertTrue(reading.wait(5))
            stop(wait_for_stop=False)
        finally:
            resume.set()
            stop()

        self.assertEqual(self.source.stream.read.call_count, 2)
        self.source.__exit__.assert_called_once()
        callback.assert_not_called()
