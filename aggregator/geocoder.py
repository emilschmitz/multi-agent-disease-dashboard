from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut
import time
from typing import Optional, Tuple

class Geocoder:
    def __init__(self, user_agent: str = "disease_dashboard_hackathon"):
        self.geolocator = Nominatim(user_agent=user_agent)

    def geocode(self, query: str) -> Optional[Tuple[float, float]]:
        try:
            location = self.geolocator.geocode(query, timeout=10)
            if location:
                return (location.latitude, location.longitude)
            # Try to simplify the query if not found
            if "," in query:
                parts = query.split(",")
                if len(parts) > 1:
                    # Try with fewer parts (e.g., skip the hospital name)
                    simplified_query = ",".join(parts[1:]).strip()
                    return self.geocode(simplified_query)
        except GeocoderTimedOut:
            time.sleep(1)
            return self.geocode(query)
        except Exception as e:
            print(f"Geocoding error for {query}: {e}")
            return None
        return None

# Singleton instance
geocoder = Geocoder()
