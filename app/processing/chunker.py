def chunk(text, size=800, overlap=1):
    lines = []
    for line in text.splitlines():
        lines.extend(line[i:i + size] for i in range(0, len(line), size))
    chunks, current, fresh = [], [], 0
    for line in lines:
        if fresh and len("\n".join(current + [line])) > size:
            chunks.append("\n".join(current))
            current, fresh = current[-overlap:], 0
        current.append(line)
        fresh += 1
    if fresh:
        chunks.append("\n".join(current))
    return chunks
