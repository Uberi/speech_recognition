from unittest.mock import MagicMock, patch

import httpx
import pytest
import respx

from speech_recognition import AudioData, Recognizer
from speech_recognition.recognizers import cohere_api

pytest.importorskip("cohere")


@patch("cohere.ClientV2")
def test_transcribe_default_model(mock_client_cls):
    mock_response = MagicMock()
    mock_response.text = "Transcription by Cohere"
    mock_client = MagicMock()
    mock_client.audio.transcriptions.create.return_value = mock_response
    mock_client_cls.return_value = mock_client

    audio_data = MagicMock(spec=AudioData)
    audio_data.get_wav_data.return_value = b"fake_wav"

    actual = cohere_api.recognize(
        MagicMock(spec=Recognizer), audio_data, language="en"
    )

    assert actual == "Transcription by Cohere"
    audio_data.get_wav_data.assert_called_once()
    mock_client_cls.assert_called_once_with()
    mock_client.audio.transcriptions.create.assert_called_once()
    call_kw = mock_client.audio.transcriptions.create.call_args.kwargs
    assert call_kw["model"] == "cohere-transcribe-03-2026"
    assert call_kw["language"] == "en"
    assert "file" in call_kw


@patch("cohere.ClientV2")
def test_transcribe_with_language(mock_client_cls):
    mock_response = MagicMock()
    mock_response.text = "Japanese transcription"
    mock_client = MagicMock()
    mock_client.audio.transcriptions.create.return_value = mock_response
    mock_client_cls.return_value = mock_client

    audio_data = MagicMock(spec=AudioData)
    audio_data.get_wav_data.return_value = b"fake_wav"

    actual = cohere_api.recognize(
        MagicMock(spec=Recognizer), audio_data, language="ja"
    )

    assert actual == "Japanese transcription"
    call_kw = mock_client.audio.transcriptions.create.call_args.kwargs
    assert call_kw["model"] == "cohere-transcribe-03-2026"
    assert call_kw["language"] == "ja"


@pytest.mark.parametrize("model", ["cohere-transcribe-2.0", "cohere-transcribe-2.0-nano"])
@respx.mock(assert_all_called=True, assert_all_mocked=True)
def test_transcribe_2_with_automatic_language_detection(model, respx_mock, monkeypatch):
    monkeypatch.setenv("CO_API_KEY", "test-cohere-api-key")
    route = respx_mock.post(
        "https://api.cohere.com/v2/audio/transcriptions",
        headers__contains={"Authorization": "Bearer test-cohere-api-key"},
    ).mock(return_value=httpx.Response(200, json={"text": "Transcription by Cohere"}))
    audio_data = AudioData(b"\x00\x00", sample_rate=16000, sample_width=2)

    actual = Recognizer().recognize_cohere_api(audio_data, language="auto", model=model)

    assert actual == "Transcription by Cohere"
    assert route.call_count == 1
    request = route.calls.last.request
    assert request.headers["Content-Type"].startswith("multipart/form-data;")
    assert b'name="model"\r\n\r\n' + model.encode() + b"\r\n" in request.content
    assert b'name="language"\r\n\r\nauto\r\n' in request.content
    assert b'name="file"; filename="SpeechRecognition_audio.wav"' in request.content
    assert audio_data.get_wav_data() in request.content
