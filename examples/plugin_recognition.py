#!/usr/bin/env python3
"""Transcribe the bundled sample or a short audio file with an installed plugin."""

import argparse
from pathlib import Path

import speech_recognition as sr
from speech_recognition.experimental.plugins import load_recognizer_plugins


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", help="Plugin method suffix, e.g. dummy or funasr")
    parser.add_argument("audio", nargs="?", default=str(Path(__file__).with_name("english.wav")))
    args = parser.parse_args()

    name = "recognize_" + args.method
    if hasattr(sr.Recognizer, name):
        parser.error(f"{name} is built in. Choose a method provided by a plugin.")

    # Discovery imports every installed recognizer plugin. Only use trusted plugins.
    load_recognizer_plugins()
    recognize = getattr(sr.Recognizer(), name, None)
    if recognize is None:
        parser.error(f"No plugin registered {name}. Check that it is installed in this environment.")

    audio = sr.AudioData.from_file(args.audio)
    try:
        print(recognize(audio))
    except sr.UnknownValueError:
        parser.exit(1, "Could not understand the audio.\n")


if __name__ == "__main__":
    main()
