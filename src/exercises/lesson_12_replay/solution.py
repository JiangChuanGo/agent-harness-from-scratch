def trimmed(events):
    return [len(e["history"]) - len(e["context"]) for e in events
            if e["kind"] == "request" and e["agent"] == "main"]
