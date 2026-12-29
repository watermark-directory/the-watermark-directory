"""Traces of proposed facilities in local sheet coordinates, x right and y down."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

Ring = Annotated[list[tuple[int, int]], Field(min_length=3)]


class PlanGroup(BaseModel):
    """Related features sharing one explanation and one selection target."""

    model_config = ConfigDict(extra="forbid")
    label: str
    detail: str
    rings: list[Ring] = Field(min_length=1)


class HallCandidate(PlanGroup):
    """Each successive scenario adds one candidate in evidence order."""

    plan_use: str
    scenario: str


class SiteArea(PlanGroup):
    """A labeled site use, without assuming a building or equipment footprint."""

    possible_unit: str | None = None


class ContextPlan(BaseModel):
    """Additional plan annotations registered to the base drawing."""

    model_config = ConfigDict(extra="forbid")
    document: str
    record: str
    page: int = Field(gt=0)
    caption: str
    note: str
    references: dict[str, str] = Field(default_factory=dict)
    alternatives: str
    areas: list[SiteArea] = Field(min_length=1)


class SatelliteSeries(BaseModel):
    """Co-registered, native-resolution Sentinel-2 visual clips."""

    model_config = ConfigDict(extra="forbid")
    # Pixel edges in WGS84, ordered upper left, upper right, lower left.
    corners: tuple[tuple[float, float], tuple[float, float], tuple[float, float]]
    scenes: dict[str, str] = Field(min_length=1)


class PlanRegistration(BaseModel):
    """Local similarity transform. Sheet y points clockwise from sheet x."""

    model_config = ConfigDict(extra="forbid")
    origin: tuple[float, float]
    longitude: float = Field(ge=-180, le=180)
    latitude: float = Field(gt=-90, lt=90)
    metres_per_pixel: float = Field(gt=0)
    bearing: float = Field(ge=0, lt=360, description="Sheet x azimuth clockwise from north")
    basis: str = Field(min_length=1)
    record: str | None = None


class BuildingPlan(BaseModel):
    """Keep each sheet independent, even when several describe one campus."""

    model_config = ConfigDict(extra="forbid")
    document: str
    record: str
    page: int = Field(gt=0)
    north: Literal["left", "up"]
    caption: str
    citation: str
    outlines: dict[str, Ring] = Field(min_length=1)
    equipment: list[PlanGroup] = Field(default_factory=list)
    registration: PlanRegistration | None = None
    scope_note: str | None = None
    project_url: HttpUrl | None = None
    candidates: list[HallCandidate] = Field(default_factory=list)
    context_plan: ContextPlan | None = None
    imagery: SatelliteSeries | None = None
