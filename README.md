# Desktop voice assistant

Jarvis records one question, transcribes it with Google Speech Recognition, sends the transcript to OpenAI and reads the answer aloud locally.

Install PortAudio and a system speech engine if required by your OS. Run `python -m pip install -r requirements.txt`, set OPENAI_API_KEY in the environment, then run `python assistant.py`. Override OPENAI_MODEL to choose another compatible model.

Each invocation opens the microphone once. Audio goes to Google and the transcript goes to OpenAI. API usage can cost money. Avoid sensitive input. There is no background listener or scheduled job.

[Original source](https://github.com/MarcusBullock22/Python/tree/70e2b76dd9da0da7d90f86ea507f0b6caaca1157/Jarvis)
