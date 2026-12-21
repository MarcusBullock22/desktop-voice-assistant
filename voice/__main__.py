"""One microphone recording and one model call per invocation."""

from .responses import generate_gpt_response
from .speech import listen_google


def main():
    import pyttsx3
    from openai import OpenAI

    print("Mai · Speak your question")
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
