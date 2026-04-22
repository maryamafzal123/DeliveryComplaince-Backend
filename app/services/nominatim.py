import requests
from typing import Optional


class NominatimService:
    """
    Reverse geocoding service using OpenStreetMap Nominatim API.
    Converts GPS coordinates (lat/lng) to human-readable addresses.
    
    Used by: Trip Report, Stop Report, Route View
    """
    
    BASE_URL = "https://nominatim.openstreetmap.org"
    
    @classmethod
    def reverse_geocode(cls, lat: Optional[float], lng: Optional[float]) -> str:
        """
        Convert latitude/longitude to human-readable address.
        
        Args:
            lat: Latitude coordinate
            lng: Longitude coordinate
            
        Returns:
            Formatted address string or "lat, lng" if geocoding fails
            
        Example:
            >>> NominatimService.reverse_geocode(31.5204, 74.3587)
            "Lahore, Punjab, Pakistan"
        """
        # Handle invalid or zero coordinates
        if lat is None or lng is None or lat == 0.0 or lng == 0.0:
            return f"{lat}, {lng}"
        
        try:
            response = requests.get(
                f"{cls.BASE_URL}/reverse",
                params={
                    "lat": lat,
                    "lon": lng,
                    "format": "json",
                    "addressdetails": 1,
                },
                headers={
                    # Nominatim requires User-Agent header
                    "User-Agent": "PepsiFleetManagementSystem/1.0"
                },
                timeout=5  # 5 second timeout
            )
            
            if response.status_code == 200:
                data = response.json()
                
                # Try to get display_name (full formatted address)
                address = data.get("display_name")
                if address:
                    return address
                
                # Fallback: build address from components
                addr_parts = []
                address_obj = data.get("address", {})
                
                # Try common address components
                for key in ["road", "suburb", "city", "state", "country"]:
                    if key in address_obj:
                        addr_parts.append(address_obj[key])
                
                if addr_parts:
                    return ", ".join(addr_parts)
                
                # Last fallback to coordinates
                return f"{lat}, {lng}"
            
            elif response.status_code == 404:
                # Location not found in Nominatim database
                return f"{lat}, {lng}"
            
            else:
                # Other HTTP errors
                return f"{lat}, {lng}"
        
        except requests.exceptions.Timeout:
            # Request timeout - return coordinates
            print(f"Nominatim timeout for ({lat}, {lng})")
            return f"{lat}, {lng}"
        
        except requests.exceptions.ConnectionError:
            # Network issue
            print(f"Nominatim connection error for ({lat}, {lng})")
            return f"{lat}, {lng}"
        
        except Exception as e:
            # Any other exception
            print(f"Nominatim error: {str(e)}")
            return f"{lat}, {lng}"
    
    @classmethod
    def batch_reverse_geocode(cls, coordinates: list) -> dict:
        """
        Reverse geocode multiple coordinates.
        Returns a dict mapping (lat, lng) tuple to address.
        
        Args:
            coordinates: List of (lat, lng) tuples
            
        Returns:
            dict: {(lat, lng): "address", ...}
            
        Example:
            >>> coords = [(31.5204, 74.3587), (33.6844, 73.0479)]
            >>> NominatimService.batch_reverse_geocode(coords)
            {
                (31.5204, 74.3587): "Lahore, Punjab, Pakistan",
                (33.6844, 73.0479): "Islamabad, Pakistan"
            }
        """
        results = {}
        for lat, lng in coordinates:
            address = cls.reverse_geocode(lat, lng)
            results[(lat, lng)] = address
        return results
