from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    osrm_base_url: str = "https://router.project-osrm.org"
    nbi_feature_url: str = (
        "https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/"
        "NTAD_National_Bridge_Inventory/FeatureServer/0"
    )
    nti_feature_url: str = (
        "https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/"
        "NTAD_National_Tunnel_Inventory/FeatureServer/0"
    )
    narn_lines_url: str = (
        "https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/"
        "NTAD_North_American_Rail_Network_Lines/FeatureServer/0"
    )
    narn_nodes_url: str = (
        "https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/"
        "NTAD_North_American_Rail_Network_Nodes/FeatureServer/0"
    )
    overpass_url: str = "https://overpass-api.de/api/interpreter"
    route_buffer_m: float = 500.0
    obstacle_snap_m: float = 200.0
    hs20_tons: float = 36.287  # HS-20 design truck in metric tons


settings = Settings()
