def analyze_schema(data: dict) -> dict:
    return {"types":data.get("schema_types",[]),"invalid_jsonld_blocks":data.get("invalid_jsonld_blocks",0)}
