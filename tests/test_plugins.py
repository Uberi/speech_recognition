from unittest.mock import patch

import pytest

import speech_recognition as sr
from speech_recognition.experimental import plugins


def recognize_test(self, audio_data, *, label):
    return self.energy_threshold, audio_data, label


@pytest.fixture
def recognizer_class(monkeypatch):
    class TestRecognizer(sr.Recognizer):
        pass

    monkeypatch.setattr(plugins, "Recognizer", TestRecognizer)
    return TestRecognizer


def load_test_plugin(methods):
    class Plugin:
        @plugins.hookimpl
        def recognizer_methods(self):
            return methods

    def discover(manager, group):
        assert group == "speech_recognition"
        manager.register(Plugin())
        return 1

    with patch.object(plugins.pluggy.PluginManager, "load_setuptools_entrypoints", discover):
        plugins.load_recognizer_plugins()


def test_load_recognizer_plugins_binds_method_to_existing_instance(recognizer_class):
    recognizer = recognizer_class()
    audio = sr.AudioData(b"\x00\x00", 16000, 2)

    assert not hasattr(recognizer, "recognize_test")
    load_test_plugin([("recognize_test", recognize_test)])

    assert recognizer.recognize_test(audio, label="test") == (300, audio, "test")


def test_load_recognizer_plugins_accepts_required_positional_backend_argument(recognizer_class):
    def recognize_backend(self, audio_data, backend, /):
        return self, audio_data, backend

    load_test_plugin([("recognize_backend", recognize_backend)])
    recognizer = recognizer_class()
    audio = sr.AudioData(b"\x00\x00", 16000, 2)

    assert recognizer.recognize_backend(audio, "test") == (recognizer, audio, "test")


def test_load_recognizer_plugins_accepts_no_methods(recognizer_class):
    original_methods = dict(vars(recognizer_class))

    load_test_plugin([])

    assert vars(recognizer_class) == original_methods


@pytest.mark.parametrize(
    "function",
    [lambda self: None, lambda self, *, audio_data: None],
    ids=["one-argument", "keyword-only-audio"],
)
def test_load_recognizer_plugins_rejects_invalid_signatures_without_adding_methods(recognizer_class, function):
    with pytest.raises(TypeError, match="'recognize_invalid' must accept self and audio_data as positional arguments"):
        load_test_plugin([("recognize_test", recognize_test), ("recognize_invalid", function)])

    assert not hasattr(recognizer_class, "recognize_test")
    assert not hasattr(recognizer_class, "recognize_invalid")


@pytest.mark.parametrize("name", ["recognize_test", "recognize_api"])
def test_load_recognizer_plugins_rejects_conflicts_without_adding_methods(recognizer_class, name):
    with pytest.raises(ValueError, match=f"Recognizer method '{name}' already exists"):
        load_test_plugin([("recognize_test", recognize_test), (name, recognize_test)])

    assert not hasattr(recognizer_class, "recognize_test")
