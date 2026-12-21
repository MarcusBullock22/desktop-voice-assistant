import os


def generate_gpt_response(query, client):
    return client.responses.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        input=query,
        store=False,
        max_output_tokens=200,
    ).output_text
