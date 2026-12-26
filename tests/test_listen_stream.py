#!/usr/bin/env python3

import struct
import unittest

import speech_recognition as sr


class _ChunkStream(object):
    def __init__(self, chunks):
        self.chunks = list(chunks)

    def read(self, size):
        return self.chunks.pop(0) if self.chunks else b""


class _ChunkSource(sr.AudioSource):
    """An ``AudioSource`` that hands out prepared chunks of 0.125 seconds each."""

    SAMPLE_RATE = 8000
    SAMPLE_WIDTH = 2
    CHUNK = 1000

    def __init__(self, chunks):
        self.stream = _ChunkStream(chunks)


def _tone(number):
    """One chunk of constant amplitude, so the chunk can be told apart later."""
    return struct.pack("<h", 3000 * number) * _ChunkSource.CHUNK


def _silence():
    return struct.pack("<h", 0) * _ChunkSource.CHUNK


def _chunk_numbers(frame_data):
    chunk_bytes = _ChunkSource.CHUNK * _ChunkSource.SAMPLE_WIDTH
    return [
        struct.unpack_from("<h", frame_data, offset)[0] // 3000
        for offset in range(0, len(frame_data), chunk_bytes)
    ]


class TestListenStream(unittest.TestCase):
    def recognizer(self):
        recognizer = sr.Recognizer()
        recognizer.dynamic_energy_threshold = False
        recognizer.energy_threshold = 100
        recognizer.phrase_threshold = 0.1
        recognizer.pause_threshold = 0.25
        recognizer.non_speaking_duration = 0.25
        return recognizer

    def listen_streamed(self, chunks, phrase_threshold=0.1, **kwargs):
        recognizer = self.recognizer()
        recognizer.phrase_threshold = phrase_threshold
        pieces = recognizer.listen(_ChunkSource(chunks), stream=True, **kwargs)
        return b"".join(piece.frame_data for piece in pieces)

    def test_phrase_time_limit_does_not_repeat_the_last_buffer(self):
        chunks = [_tone(number) for number in range(1, 11)]
        whole = self.recognizer().listen(_ChunkSource(chunks), phrase_time_limit=0.5)
        streamed = self.listen_streamed(chunks, phrase_time_limit=0.5)
        self.assertEqual(_chunk_numbers(whole.frame_data), [1, 2, 3, 4, 5])
        self.assertEqual(_chunk_numbers(streamed), _chunk_numbers(whole.frame_data))

    def test_phrase_time_limit_shorter_than_one_buffer(self):
        chunks = [_tone(number) for number in range(1, 11)]
        streamed = self.listen_streamed(chunks, phrase_threshold=0, phrase_time_limit=0.05)
        self.assertEqual(_chunk_numbers(streamed), [1])

    def test_pause_ends_the_phrase_with_every_buffer_once(self):
        chunks = [_tone(1), _tone(2), _silence(), _silence(), _silence(), _tone(9)]
        streamed = self.listen_streamed(chunks)
        # The buffer that ends the phrase is part of the stream, once.
        self.assertEqual(_chunk_numbers(streamed), [1, 2, 0, 0, 0])


if __name__ == "__main__":
    unittest.main()
