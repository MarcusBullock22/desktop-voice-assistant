import os


def generate_gpt_response(query, client):
    return client.responses.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        instructions=(
            "You are Mai, a personal voice assistant. Give a concise, natural answer "
            "suitable for reading aloud. You cannot access accounts, send messages, "
            "or execute device actions. Never claim you have done so."
        ),
        input=query,
        store=False,
        max_output_tokens=200,
    ).output_text
