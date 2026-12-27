Reuse a local model across recordings
=====================================

A recognizer plugin can accept a model that the application has already
loaded. This example exposes ``recognize_local_pcm`` and converts each
``AudioData`` to a one-dimensional NumPy array of 16 kHz float32 samples.
It resamples and converts the sample width in memory, without writing a WAV
file. The plugin does not load or choose a model during discovery.

From the SpeechRecognition checkout, in a virtual environment:

.. code-block:: console

    python -m pip install . ./examples/pcm_recognizer

Call the experimental plugin loader once at startup, with only trusted
plugins installed. This example runs without a GPU or a microphone:

.. code-block:: python

    import speech_recognition as sr
    from speech_recognition.experimental.plugins import load_recognizer_plugins

    class InspectAudio:
        def transcribe(self, samples, *, sample_rate):
            return f"{len(samples)} samples at {sample_rate} Hz"

    load_recognizer_plugins()
    recognizer = sr.Recognizer()
    model = InspectAudio()
    for length in (1600, 3200):
        audio = sr.AudioData(b"\x00\x00" * length, 16000, 2)
        print(recognizer.recognize_local_pcm(audio, transcriber=model))

For speech recognition, replace ``InspectAudio()`` with a transcriber
whose ``transcribe(samples, sample_rate=16000)`` returns text. For example,
the source-built `Whisper <https://github.com/infinityscroll/whisper-megakernel/blob/main/docs/clients.md>`__
(``from wmk.transcriber import Transcriber``) and
`Voxtral <https://github.com/infinityscroll/voxtral-megakernel/blob/main/docs/clients.md>`__
(``from vox.transcriber import Transcriber``) clients accept that interface.
Those examples require separate CUDA setup and accept clips up to 30 seconds.
The plugin passes the whole buffer and propagates model errors. Keep the
model outside the recording loop:

.. code-block:: python

    model = Transcriber()  # Import and configure your chosen backend first.
    for path in ("first.wav", "second.wav"):
        with sr.AudioFile(path) as source:
            audio = recognizer.record(source)
        print(recognizer.recognize_local_pcm(audio, transcriber=model))
