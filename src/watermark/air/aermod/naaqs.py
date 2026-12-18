"""The committed NAAQS reference table and the statistic each standard's form calls for.

Split out of :mod:`watermark.air.aermod.dispersion` (AQ-09) so the deck builder can read a
standard's **rank** — the receptor statistic AERMOD must report for a comparison with that
standard to mean anything — without importing the screen that consumes the deck.

The standards are published federal values (40 CFR Part 50), tagged ``reference``. Their *forms*
are probabilistic (NO2 1-hr: the 98th percentile of daily maximum 1-hr values, 3-year average)
and a first-high receptor value is a different, larger statistic. The table therefore carries, per
standard, the rank AERMOD reports in its place (AERMOD User's Guide, EPA-454/B-26-001, §3.2.16 and
§3.2.17): the 8th-highest daily maximum 1-hr value for NO2, the 4th for SO2, the 8th-highest
24-hr value for PM2.5, the high-second-high for the once-per-year forms (CO, PM10) and the mean
for the annual standards. ``years_averaged`` records how many years each form averages over (3 for
most; 1 for CO and annual NO2); with one year of met, a single year's value stands in where it
is 3.
"""

from __future__ import annotations

from typing import Any, cast

from pydantic import BaseModel, ConfigDict, Field

from watermark.air.aermod.model import AveragePeriod
from watermark.air.model import Pollutant
from watermark.config import Settings, get_settings
from watermark.yamlio import safe_load

# The committed NAAQS reference dataset, relative to ``settings.reference_dir``.
NAAQS_RELPATH = "air/naaqs/naaqs.yaml"

_ANNUAL_TOKENS = frozenset({"ANNUAL", "PERIOD"})


def ordinal(n: int) -> str:
    """AERMOD's rank token for ``n`` (``1ST``, ``2ND``, ``3RD``, ``8TH``, ``11TH``…)."""
    suffix = "TH" if 10 <= n % 100 <= 20 else {1: "ST", 2: "ND", 3: "RD"}.get(n % 10, "TH")
    return f"{n}{suffix}"


class NaaqsStandard(BaseModel):
    """One federal ambient standard: our pollutant, the NAAQS species, period, limit and form.

    ``pollutant`` / ``averaging_period`` are the typed literals so the committed reference YAML
    is validated at load time — a typo or mismatched casing/spacing is rejected, not screened.
    ``rank`` is the receptor high value the standard's form calls for (``None`` for an annual
    mean); ``daily_max`` says the rank is over **daily maximum** 1-hr values (NO2 / SO2), which
    AERMOD computes only when the deck's ``POLLUTID`` names that species.
    """

    model_config = ConfigDict(extra="forbid")

    pollutant: Pollutant  # our Pollutant label (NOx is screened as NO2)
    naaqs_species: str
    averaging_period: AveragePeriod  # AERMOD AVE token: "1", "8", "24", "ANNUAL", ...
    standard_ug_m3: float
    basis: str
    rank: int | None = Field(default=None, ge=1, le=999)
    daily_max: bool = False
    # How many years the form averages over (3: NO2/SO2 1-hr, PM2.5, the PM10 expected-exceedance
    # form; 1: CO's once-per-year form, annual NO2's single-year mean).
    years_averaged: int = Field(ge=1)

    def model_post_init(self, _ctx: Any) -> None:
        annual = self.averaging_period in _ANNUAL_TOKENS
        if annual and self.rank is not None:
            raise ValueError(f"{self.pollutant} {self.averaging_period}: a mean carries no rank")
        if not annual and self.rank is None:
            raise ValueError(
                f"{self.pollutant} {self.averaging_period}-hr: a short-term standard needs the "
                "rank its form calls for"
            )

    @property
    def statistic(self) -> str:
        """The modeled statistic in words — what the screen's concentration *is*."""
        if self.rank is None:
            return "annual mean at each receptor (one met year)"
        what = "daily maximum 1-hr" if self.daily_max else f"{self.averaging_period}-hr"
        if self.rank == 1:
            return f"highest {what} value at each receptor (one met year)"
        return f"{ordinal(self.rank).lower()}-highest {what} value at each receptor (one met year)"


def load_naaqs(*, settings: Settings | None = None) -> list[NaaqsStandard]:
    """The committed NAAQS reference table (all pollutants / averaging periods)."""
    settings = settings or get_settings()
    path = settings.reference_dir / NAAQS_RELPATH
    if not path.is_file():
        raise FileNotFoundError(f"NAAQS reference dataset missing: {path}")
    data = cast("dict[str, Any]", safe_load(path.read_text(encoding="utf-8")))
    return [NaaqsStandard.model_validate(row) for row in data.get("standards", [])]


def naaqs_for(
    pollutant: Pollutant, averaging_period: str, *, settings: Settings | None = None
) -> NaaqsStandard | None:
    """The NAAQS for one (pollutant, averaging period), or ``None`` if none is defined."""
    for std in load_naaqs(settings=settings):
        if std.pollutant == pollutant and std.averaging_period == averaging_period:
            return std
    return None


def naaqs_periods(
    pollutant: Pollutant, *, settings: Settings | None = None
) -> tuple[AveragePeriod, ...]:
    """The averaging periods the NAAQS defines for ``pollutant``, in reference-table order.

    The single source of the per-pollutant period set (AQ-24) — derived from the committed
    ``naaqs.yaml`` so the library default, the CLI and the export can't drift apart. Empty for
    a pollutant with no NAAQS (VOC).
    """
    return tuple(
        std.averaging_period for std in load_naaqs(settings=settings) if std.pollutant == pollutant
    )


def naaqs_ranks(pollutant: Pollutant, *, settings: Settings | None = None) -> dict[str, int]:
    """``{short-term period: rank}`` for ``pollutant`` — what the deck's ``OU`` pathway reports."""
    return {
        str(s.averaging_period): s.rank
        for s in load_naaqs(settings=settings)
        if s.pollutant == pollutant and s.rank is not None
    }
