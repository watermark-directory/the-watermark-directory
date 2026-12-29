"""Extract only dwelling points and their source IDs from FEMA/ORNL USA Structures."""

import math
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import httpx
import yaml
from pydantic import BaseModel

from watermark.air.aermod.ambient import M_PER_DEG_LAT, ambient_flags
from watermark.air.aermod.runs import published_deck
from watermark.air.aermod.screening import ScreeningDeck
from watermark.air.domain import air_domain_center
from watermark.config import Settings
from watermark.yamlio import safe_load

LAYER = "https://services2.arcgis.com/FiaPA4ga0iQKduv3/arcgis/rest/services/USA_Structures_View/FeatureServer/0"
KINDS = {
    "Single Family Dwelling": "Single-family",
    "Multi - Family Dwelling": "Multifamily",
    "Manufactured Home": "Manufactured",
}


class ResidentialInventory(BaseModel):
    site: str
    source: str
    query: str
    extent: tuple[float, float, float, float]
    credit: str
    retrieved: str
    points: list[tuple[int, float, float, str, int]]

    def write(self, path: Path) -> None:
        path.write_text(
            yaml.safe_dump(
                self.model_dump(mode="json"), sort_keys=False, default_flow_style=None, width=160
            )
        )


def inventory_path(settings: Settings) -> Path:
    return (
        settings.data_dir / "reference" / "air" / settings.site / "residential" / "structures.yaml"
    )


def refresh(settings: Settings) -> Path:
    from watermark.site.export import _grid_geo_ref

    deck = published_deck("NOx", settings)
    if not deck or not deck.grid:
        raise SystemExit("No modeled domain")
    origin = air_domain_center(settings)
    geo = _grid_geo_ref(deck.grid, lon0=origin.lon, lat0=origin.lat)
    extent = (geo.sw_lon, geo.sw_lat, geo.ne_lon, geo.ne_lat)
    params = {
        "geometry": ",".join(map(str, extent)),
        "geometryType": "esriGeometryEnvelope",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "BUILD_ID,OCC_CLS,PRIM_OCC,OUTBLDG,LONGITUDE,LATITUDE,IMAGE_DATE",
        "returnGeometry": "false",
        "f": "json",
    }
    response = httpx.get(f"{LAYER}/query", params=params, timeout=60)
    data = response.raise_for_status().json()
    if data.get("exceededTransferLimit") or not data.get("features"):
        raise ValueError("Incomplete USA Structures response")
    points = []
    for f in data["features"]:
        a = f["attributes"]
        if a["OCC_CLS"] != "Residential" or a["PRIM_OCC"] not in KINDS or a["OUTBLDG"]:
            continue
        x, y = a["LONGITUDE"], a["LATITUDE"]
        if geo.sw_lon <= x <= geo.ne_lon and geo.sw_lat <= y <= geo.ne_lat:
            year = datetime.fromtimestamp(a["IMAGE_DATE"] / 1000, UTC).year
            points.append([a["BUILD_ID"], round(x, 7), round(y, 7), KINDS[a["PRIM_OCC"]], year])
    if not points or len({p[0] for p in points}) != len(points):
        raise ValueError("Empty or duplicate structure IDs")
    record = {
        "site": settings.site,
        "source": LAYER,
        "query": str(response.url),
        "extent": extent,
        "credit": "FEMA and Oak Ridge National Laboratory, USA Structures (CC BY 4.0). Filtered dwelling points with rounded coordinates.",
        "retrieved": datetime.now(UTC).date().isoformat(),
        "points": sorted(points),
    }
    path = inventory_path(settings)
    path.parent.mkdir(parents=True, exist_ok=True)
    ResidentialInventory.model_validate(record).write(path)
    return path


def receptor_inventory(settings: Settings, deck: ScreeningDeck) -> ResidentialInventory | None:
    from watermark.site.export import _grid_geo_ref

    path = inventory_path(settings)
    if not path.is_file() or not deck.grid or not deck.boundary:
        return None
    inventory = ResidentialInventory.model_validate(safe_load(path.read_text()))
    origin = air_domain_center(settings)
    geo = _grid_geo_ref(deck.grid, lon0=origin.lon, lat0=origin.lat)
    if inventory.site != settings.site or inventory.extent != (
        geo.sw_lon,
        geo.sw_lat,
        geo.ne_lon,
        geo.ne_lat,
    ):
        return None
    flags = ambient_flags(deck.boundary, list(receptor_coords(settings, inventory)))
    return inventory.model_copy(
        update={"points": [p for p, ok in zip(inventory.points, flags, strict=True) if ok]}
    )


def receptor_coords(
    settings: Settings, inventory: ResidentialInventory
) -> tuple[tuple[float, float], ...]:
    origin = air_domain_center(settings)
    scale = M_PER_DEG_LAT * math.cos(math.radians(origin.lat))
    return tuple(
        (round((lon - origin.lon) * scale, 2), round((lat - origin.lat) * M_PER_DEG_LAT, 2))
        for _, lon, lat, _, _ in inventory.points
    )


def residential_deck(
    settings: Settings, deck: ScreeningDeck, inventory: ResidentialInventory
) -> ScreeningDeck:
    points = receptor_coords(settings, inventory)
    if (
        not points
        or len(set(points)) != len(points)
        or deck.terrain
        or inventory.site != settings.site
    ):
        raise ValueError("Expected unique site dwelling points on flat terrain")
    before, rest = deck.inp_text.split("RE STARTING\n")
    _, after = rest.split("RE FINISHED")
    receptors = "".join(f"RE DISCCART  {x:.2f} {y:.2f}\n" for x, y in points)
    return replace(
        deck,
        grid=None,
        fenceline=[],
        discrete_only=points,
        inp_text=before + "RE STARTING\n" + receptors + "RE FINISHED" + after,
    )


def residential_root(settings: Settings, halls: int) -> Path:
    root = settings.air_runs_dir or settings.data_dir / "scenarios"
    return root / "air-residential" / (f"{halls}-hall" if halls else "uniform")
