import json
import os
from typing import List, Dict, Any
from db.models import Source, Place

class Storage:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)
        self.sources_file = os.path.join(data_dir, "sources.jsonl")
        self.places_file = os.path.join(data_dir, "places.jsonl")

    def save_source(self, source: Source):
        with open(self.sources_file, "a") as f:
            f.write(source.model_dump_json() + "\n")

    def save_sources(self, sources: List[Source]):
        with open(self.sources_file, "w") as f:
            for s in sources:
                f.write(s.model_dump_json() + "\n")

    def load_sources(self) -> List[Source]:
        if not os.path.exists(self.sources_file):
            return []
        sources = []
        with open(self.sources_file, "r") as f:
            for line in f:
                if line.strip():
                    sources.append(Source.model_validate_json(line))
        return sources

    def save_places(self, places: List[Place]):
        with open(self.places_file, "w") as f:
            for p in places:
                f.write(p.model_dump_json() + "\n")

    def load_places(self) -> List[Place]:
        if not os.path.exists(self.places_file):
            return []
        places = []
        with open(self.places_file, "r") as f:
            for line in f:
                if line.strip():
                    places.append(Place.model_validate_json(line))
        return places

    def clear_all(self):
        if os.path.exists(self.sources_file):
            os.remove(self.sources_file)
        if os.path.exists(self.places_file):
            os.remove(self.places_file)
