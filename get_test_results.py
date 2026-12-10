import json

# Load both dbt artifacts
with open("target/manifest.json") as f:
    manifest = json.load(f)

with open("target/run_results.json") as f:
    run_results = json.load(f)

# Combine the data using the unique_id
for result in run_results["results"]:
    model_id = result["unique_id"]
    
    # Safely pull tags from the manifest
    model_metadata = manifest["nodes"].get(model_id, {})
    tags = model_metadata.get("tags", [])
    
    print(f"Model: {model_id} | Status: {result['status']} | Tags: {tags}")
