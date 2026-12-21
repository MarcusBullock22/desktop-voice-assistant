import os


STYLES = {
    "warm": "Speak warmly and offer practical encouragement.",
    "direct": "Lead with the answer. Keep it short and matter-of-fact.",
    "witty": "Use a little playful dry humor when appropriate. Be kind and avoid jokes in serious situations.",
}


def generate_gpt_response(query, client, tone="warm"):
    return client.responses.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        instructions=(
            "You are Mai, a personal voice assistant. Give a concise, natural answer "
            "suitable for reading aloud. You cannot access accounts, send messages, "
            "or execute device actions. Never claim you have done so."
        )
        + " "
        + STYLES[tone],
        input=query,
        store=False,
        max_output_tokens=200,
    ).output_text
