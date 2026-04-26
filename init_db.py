import shutil
import os
from agents.orchestrator import Orchestrator
from db.storage import Storage

def init_data():
    mock_file = "data/mock_sources.jsonl"
    target_file = "data/sources.jsonl"
    
    if os.path.exists(mock_file):
        shutil.copy(mock_file, target_file)
        print(f"Copied {mock_file} to {target_file}")
    
    storage = Storage()
    sources = storage.load_sources()
    
    if sources:
        print(f"Loaded {len(sources)} sources. Building tree...")
        orchestrator = Orchestrator(sources)
        orchestrator.build_tree()
        places = orchestrator.get_places()
        storage.save_places(places)
        print(f"Saved {len(places)} places.")

if __name__ == "__main__":
    init_data()
