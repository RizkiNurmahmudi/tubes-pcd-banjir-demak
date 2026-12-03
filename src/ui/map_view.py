"""Komponen peta interaktif Folium/Leaflet untuk overlay tile Google Earth Engine."""

from __future__ import annotations

from typing import Any

import folium
from streamlit_folium import st_folium

from src.config.constants import (
    HOMOGENEOUS_ZONE_BOUNDS,
    MAP_LAYER_SPECS,
    ROI_BOUNDS,
    ROI_CENTER_LATLON,
)


def _bounds_to_folium(
    bounds: tuple[float, float, float, float],
) -> list[list[float]]:
    """Mengonversi [lon_min, lat_min, lon_max, lat_max] ke format bounds Folium."""
    lon_min, lat_min, lon_max, lat_max = bounds
    return [[lat_min, lon_min], [lat_max, lon_max]]


def build_gee_folium_map(
    layer_keys: list[str],
    tile_urls: dict[str, str] | None = None,
    roi_bounds: tuple[float, float, float, float] = ROI_BOUNDS,
    homogeneous_bounds: tuple[float, float, float, float] = HOMOGENEOUS_ZONE_BOUNDS,
    default_basemap: str = "satellite",
) -> folium.Map:
    """Membangun objek peta Folium dengan basemap gelap/satelit, ROI, dan layer GEE."""
    center_lat = (roi_bounds[1] + roi_bounds[3]) / 2.0
    center_lon = (roi_bounds[0] + roi_bounds[2]) / 2.0
    if not (-90 <= center_lat <= 90 and -180 <= center_lon <= 180):
        center_lat, center_lon = ROI_CENTER_LATLON

    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=12,
        tiles=None,
        control_scale=True,
    )

    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Imagery",
        name="Satelit (Esri)",
        overlay=False,
        control=True,
        show=(default_basemap == "satellite"),
    ).add_to(m)

    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        attr="Esri World Dark Gray Canvas",
        name="Dark Gray (Esri)",
        overlay=False,
        control=True,
        show=(default_basemap == "dark"),
    ).add_to(m)

    folium.TileLayer(
        tiles="OpenStreetMap",
        name="OpenStreetMap",
        overlay=False,
        control=True,
        show=(default_basemap == "osm"),
    ).add_to(m)

    # Overlay layer tile dari GEE (jika sudah dieksekusi)
    if tile_urls:
        for key in layer_keys:
            url = tile_urls.get(key)
            if not url:
                continue
            spec = MAP_LAYER_SPECS.get(key)
            layer_name = spec.label if spec else key
            folium.TileLayer(
                tiles=url,
                attr="Google Earth Engine",
                name=layer_name,
                overlay=True,
                control=True,
                show=True,
                opacity=0.85,
            ).add_to(m)

    # Batas ROI (merah, sesuai referensi)
    folium.Rectangle(
        bounds=_bounds_to_folium(roi_bounds),
        color="#FF4B4B",
        weight=2,
        fill=False,
        tooltip="ROI: Kec. Karanganyar & Gajah, Demak",
    ).add_to(m)

    # Zona homogen untuk perhitungan ENL (kuning)
    folium.Rectangle(
        bounds=_bounds_to_folium(homogeneous_bounds),
        color="#FACC15",
        weight=1.5,
        dash_array="5",
        fill=False,
        tooltip="Zona Homogen ENL [110.75, -6.86, 110.77, -6.84]",
    ).add_to(m)

    folium.LayerControl(collapsed=True).add_to(m)
    return m


def render_folium_map(
    layer_keys: list[str],
    data: dict[str, Any],
    key: str,
    height: int = 500,
    default_basemap: str = "satellite",
) -> None:
    """Merender peta Folium ke Streamlit tanpa memicu rerun saat pan/zoom."""
    tile_urls = data.get("tile_urls")
    meta = data.get("metadata", {})
    bbox_list = meta.get("roi_bbox")
    roi_bounds = (
        tuple(float(v) for v in bbox_list)
        if isinstance(bbox_list, list) and len(bbox_list) == 4
        else ROI_BOUNDS
    )
    fmap = build_gee_folium_map(
        layer_keys=layer_keys,
        tile_urls=tile_urls,
        roi_bounds=roi_bounds,  # type: ignore[arg-type]
        default_basemap=default_basemap,
    )
    st_folium(
        fmap,
        key=key,
        height=height,
        use_container_width=True,
        returned_objects=[],
    )
