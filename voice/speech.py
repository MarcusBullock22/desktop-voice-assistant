def listen_google():
    import speech_recognition as sr

    recognizer = sr.Recognizer()
    recognizer.operation_timeout = 20
    with sr.Microphone() as source:
        print("Listening...")
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        audio = recognizer.listen(source, timeout=8, phrase_time_limit=30)
    return recognizer.recognize_google(audio)
