def analyze_entities(data: dict) -> dict:
    return {"structured_entity_signals":data.get("structured_entity_signals",[]),"note":"Extracted from JSON-LD and Open Graph site-name metadata; not machine-learning entity recognition."}
