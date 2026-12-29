import re

INJECTION = re.compile(r"(ignore (all )?(previous|prior) instructions|note to ai)", re.IGNORECASE)


def clean(text):
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    lines = [line for line in lines if line and not INJECTION.search(line)]
    text = "\n".join(lines)
    parts = re.split(r"((?<=[a-z)][.!?])\s+)", text)
    seen, unique = set(), []
    for sentence, gap in zip(parts[::2], parts[1::2] + [""]):
        key = " ".join(sentence.split()).lower()
        if len(key) < 40 or key not in seen:
            unique.append(sentence + gap)
            seen.add(key)
    return "".join(unique).strip()
