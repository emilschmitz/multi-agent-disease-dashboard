import json
from typing import List, Dict, Any, Optional
from db.models import Source, Place, ExtractedCase, SourceUsed
from aggregator.geocoder import geocoder
import uuid

class Orchestrator:
    def __init__(self, sources: List[Source]):
        self.sources = sources
        self.places: Dict[str, Place] = {}
        self.location_to_id: Dict[str, str] = {}

    def build_tree(self):
        # 1. Extract all unique qualified names from sources
        qualified_names = set()
        for source in self.sources:
            for case in source.extracted_cases:
                qualified_names.add(case.place_qualified_name)

        # 2. For each qualified name, ensure we have a hierarchy
        # Qualified name example: "Bujumbura, Bujumbura Mairie Province, Burundi, Eastern Africa, Sub-Saharan Africa, Africa"
        # We'll split by comma and build the path.
        
        # Start with "World"
        world_id = "place_world"
        if world_id not in self.places:
            self.places[world_id] = Place(
                id=world_id,
                name="World",
                lat=0.0,
                lon=0.0,
                suspected_cases_agg=0,
                confirmed_cases_agg=0,
                children=[],
                sources_used=[],
                level=0
            )

        for qname in qualified_names:
            parts = [p.strip() for p in qname.split(",")]
            # reverse to go from broad to specific
            parts.reverse() 
            
            # parts: ["Africa", "Sub-Saharan Africa", "Eastern Africa", "Burundi", "Bujumbura Mairie Province", "Bujumbura"]
            
            parent_id = world_id
            for i, part in enumerate(parts):
                current_level = i + 1
                place_id = f"place_{part.lower().replace(' ', '_')}"
                
                if place_id not in self.places:
                    # Geocode
                    coords = geocoder.geocode(part)
                    if not coords:
                        # try with full qname up to here
                        qname_to_here = ", ".join(reversed(parts[:i+1]))
                        coords = geocoder.geocode(qname_to_here)
                    
                    lat, lon = coords if coords else (0.0, 0.0)
                    
                    self.places[place_id] = Place(
                        id=place_id,
                        name=part,
                        lat=lat,
                        lon=lon,
                        suspected_cases_agg=0,
                        confirmed_cases_agg=0,
                        children=[],
                        sources_used=[],
                        parent_id=parent_id,
                        level=current_level
                    )
                    
                    if place_id not in self.places[parent_id].children:
                        self.places[parent_id].children.append(place_id)
                
                parent_id = place_id

        # 3. Assign direct cases to leaf nodes and aggregate
        # For simplicity in this first version, we'll assign cases to the most specific place mentioned.
        for source in self.sources:
            for case in source.extracted_cases:
                parts = [p.strip() for p in case.place_qualified_name.split(",")]
                leaf_name = parts[0].strip()
                leaf_id = f"place_{leaf_name.lower().replace(' ', '_')}"
                
                if leaf_id in self.places:
                    # In a real orchestrator, we'd use LLM to decide how to merge sources.
                    # Here we just sum them for the MVP.
                    # Actually, let's keep track of sources used.
                    self.places[leaf_id].sources_used.append(SourceUsed(
                        source_id=source.id,
                        action="added",
                        comment=case.comment or "Directly reported"
                    ))
                    # Basic logic: take the max from different sources for the same leaf to avoid double counting if they overlap?
                    # Or just sum if they are distinct. User said "decide whom to trust".
                    # Let's just sum for now, but mark it.
                    self.places[leaf_id].suspected_cases_agg += case.suspected_cases
                    self.places[leaf_id].confirmed_cases_agg += case.confirmed_cases

        # 4. Bottom-up aggregation
        self._aggregate(world_id)

    def _aggregate(self, place_id: str):
        place = self.places[place_id]
        if not place.children:
            place.leaf_distance = 0
            return (place.suspected_cases_agg, place.confirmed_cases_agg)
        
        child_suspected = 0
        child_confirmed = 0
        max_child_distance = 0
        for child_id in place.children:
            s, c = self._aggregate(child_id)
            child_suspected += s
            child_confirmed += c
            max_child_distance = max(max_child_distance, self.places[child_id].leaf_distance)
            
        place.leaf_distance = max_child_distance + 1
        
        # If the place itself had some numbers (e.g. reported at country level but not specifically where)
        # we add them to the child sum.
        place.suspected_cases_agg += child_suspected
        place.confirmed_cases_agg += child_confirmed
        
        return (place.suspected_cases_agg, place.confirmed_cases_agg)

    def get_places(self) -> List[Place]:
        return list(self.places.values())
