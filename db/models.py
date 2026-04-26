from pydantic import BaseModel, Field
from typing import List, Optional, Dict

class ExtractedCase(BaseModel):
    place_qualified_name: str = Field(..., description="Maximally qualified place string, e.g., 'City, Region, Country'")
    suspected_cases: int
    confirmed_cases: int
    comment: Optional[str] = None

class Source(BaseModel):
    id: str
    source_name: str
    title: str
    url: str
    summary: str
    extracted_cases: List[ExtractedCase]

class SourceUsed(BaseModel):
    source_id: str
    action: str
    comment: str

class Place(BaseModel):
    id: str
    name: str
    lat: float
    lon: float
    suspected_cases_agg: int
    confirmed_cases_agg: int
    children: List[str] = []
    sources_used: List[SourceUsed] = []
    parent_id: Optional[str] = None
    level: int = 0 # 0 for World, 1 for Continent, 2 for Country, etc.
    leaf_distance: int = 0 # 0 for leaves, 1 for parents of leaves, etc.
