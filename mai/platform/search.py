"""Opt-in local similarity search. One loopback request per uncached archive."""

import json
import math
import os
from functools import lru_cache
from urllib.request import Request, urlopen


@lru_cache(maxsize=2)
def vectors(model, texts):
    req = Request(
        "http://127.0.0.1:11434/api/embed",
        data=json.dumps({"model": model, "input": texts}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=10) as response:
        values = json.load(response)["embeddings"]
    if len(values) != len(texts):
        raise ValueError
    result = []
    for row in values:
        norm = math.hypot(*row) or 1
        result.append(tuple(v / norm for v in row))
    return result


def ranked(rows, term):
    model = os.getenv("MAI_EMBED_MODEL")

    def literal(row):
        return term.casefold() in " ".join(row).casefold()

    if model and term and rows:
        try:
            archive = vectors(model, tuple(" ".join(row)[:3000] for row in rows))
            query = vectors(model, (term[:3000],))[0]

            def score(pair):
                row, embedding = pair
                return (
                    literal(row),
                    sum(a * b for a, b in zip(query, embedding, strict=True)),
                )

            pairs = sorted(zip(rows, archive, strict=True), key=score, reverse=True)
            return [row for row, _ in pairs[:10]]
        except (ValueError, OSError, TypeError, KeyError, IndexError):
            pass
    return [r for r in rows if literal(r)][:10]
