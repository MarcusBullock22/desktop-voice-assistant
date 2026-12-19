"""One microphone recording and one model call per invocation."""
import os


def listen_google():
    import speech_recognition as sr

    recognizer = sr.Recognizer()
    recognizer.operation_timeout = 20
    with sr.Microphone() as source:
        print("Listening...")
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        audio = recognizer.listen(source, timeout=8, phrase_time_limit=30)
    return recognizer.recognize_google(audio)


def generate_gpt_response(query, client):
    return client.responses.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        input=query, store=False, max_output_tokens=200,
    ).output_text


def main():
    from openai import OpenAI
    import pyttsx3

    client = OpenAI(timeout=30, max_retries=0)
    command = listen_google().strip()
    if command:
        answer = generate_gpt_response(command, client)
        print(answer)
        engine = pyttsx3.init()
        engine.say(answer)
        engine.runAndWait()


if __name__ == "__main__":
    main()
