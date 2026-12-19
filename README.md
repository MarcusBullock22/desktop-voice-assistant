# Jarvis · Desktop voice assistant

Jarvis captures one spoken question, transcribes it through Google Speech Recognition and sends the transcript to OpenAI. Local text-to-speech reads the answer aloud. The process exits after one exchange.

## Local run

The application requires microphone access, a working audio output and `OPENAI_API_KEY` in the process environment. Some systems also need PortAudio and a speech engine. The optional `OPENAI_MODEL` selects a compatible model.

```sh
python -m pip install -r requirements.txt
python assistant.py
```

Audio leaves the device for transcription. OpenAI receives the text and API charges may apply. The assistant has no background listener.
