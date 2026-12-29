Third-party recognizer plugin prototype
=======================================

In a virtual environment, run this from the SpeechRecognition repository root:

.. code-block:: console

    python -m pip install -e ".[dev]" ./examples/dummy_recognizer

.. code-block:: python

    import speech_recognition as sr
    from speech_recognition.experimental.plugins import load_recognizer_plugins

    load_recognizer_plugins()
    r = sr.Recognizer()
    audio = sr.AudioData(b"\x00\x00", 16000, 2)
    print(r.recognize_dummy(audio))  # dummy transcript (16000 Hz)

The loader discovers installed entry points in the ``speech_recognition`` group.
Their modules implement the ``recognizer_methods`` hook with ``@hookimpl`` and
return pairs of a ``recognize_*`` name and a function taking
``(self, audio_data, ...)``. The loader checks that the function accepts
``self`` and ``audio_data`` positionally; backend-specific arguments may also
be required. Once loaded, the methods are available on existing and new
``Recognizer`` instances without changing built-in methods. Duplicate names
are rejected. Call the loader once at startup with only trusted plugins
installed; discovery imports plugin code. Since these methods are added at
runtime, static type checkers and IDEs may not discover them.

Transcribe a WAV file
---------------------

With SpeechRecognition 3.19.0 or later, you can use an external recognizer
without installing the dummy plugin. For example, follow the
`FunASR plugin installation instructions
<https://github.com/modelscope/FunASR/tree/main/examples/speech_recognition>`__
to run SenseVoice locally on the CPU. The first call downloads the model
unless it is already cached.

From the repository root, run the example with the bundled English
recording or supply your own file. The first argument is the part of the
method name after ``recognize_``. Use a plugin that accepts an
``AudioData`` object without additional required arguments.

.. code-block:: console

    python examples/plugin_recognition.py funasr
    python examples/plugin_recognition.py funasr recording.wav

To check discovery without a model, install the dummy plugin above and
run ``python examples/plugin_recognition.py dummy``.

Call the loader once at startup. It imports all installed recognizer plugins,
so install only plugins you trust.

.. code-block:: python

    import speech_recognition as sr
    from speech_recognition.experimental.plugins import load_recognizer_plugins

    load_recognizer_plugins()
    recognizer = sr.Recognizer()
    with sr.AudioFile("recording.wav") as source:
        audio = recognizer.record(source)
    print(recognizer.recognize_funasr(audio))
