from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EntryType(str, Enum):
    single = "single"
    multiple = "multiple"
    banker = "banker"


class TicketCalcRequest(BaseModel):
    entry_type: EntryType
    numbers: Optional[List[int]] = None
    bankers: Optional[List[int]] = None
    legs: Optional[List[int]] = None
    stake_per_line: int = Field(default=10)
    consecutive_draws: int = Field(default=1, ge=1)

    @model_validator(mode="after")
    def validate_shape(self) -> "TicketCalcRequest":
        if self.entry_type in {EntryType.single, EntryType.multiple} and not self.numbers:
            raise ValueError("numbers is required for single/multiple entries.")
        if self.entry_type == EntryType.banker and (not self.bankers or not self.legs):
            raise ValueError("bankers and legs are required for banker entries.")
        return self


class TicketCalcResponse(BaseModel):
    entry_type: EntryType
    line_count: int
    stake_per_line: int
    consecutive_draws: int
    cost_per_draw: int
    total_cost: int
    preview_lines: List[List[int]]


class FrequencyRequest(BaseModel):
    draws: List[List[int]] = Field(default_factory=list)
    min_number: int = 1
    max_number: int = 49


class FrequencyResponse(BaseModel):
    frequencies: dict[str, int]


class OmissionRequest(BaseModel):
    draws: List[List[int]]
    min_number: int = 1
    max_number: int = 49
    top_n: int = Field(default=6, ge=1, le=49)


class OmissionResponse(BaseModel):
    omission_table: List[dict]
    recommended: List[int]


class OddEvenResponse(BaseModel):
    distribution: List[dict]


class SumDistributionRequest(BaseModel):
    draws: List[List[int]]
    bin_size: int = Field(default=20, ge=5, le=100)


class SumDistributionResponse(BaseModel):
    distribution: List[dict]
    mean: float
    min_sum: int
    max_sum: int


class HitBaselineRequest(BaseModel):
    pick_size: int = Field(default=6, ge=1, le=6)


class HitBaselineResponse(BaseModel):
    expected_distribution: List[dict]
    expected_hits: float


class DrawTextParseRequest(BaseModel):
    text: str


class DrawTextParseResponse(BaseModel):
    draws: List[List[int]]
    line_count: int
    parsed_count: int
    skipped_count: int


class RecordSummaryRequest(BaseModel):
    records: List[dict]


class RecordSummaryResponse(BaseModel):
    record_count: int
    extra_frequency: dict
    from_last_number_frequency: dict
    low_high_distribution: dict
    odd_even_distribution: dict
    zone_bucket_totals: dict
    zone_bucket_averages: dict
    sum_stats: dict
    average_stats: dict
    consistency: dict


class ChanceTableQueryRequest(BaseModel):
    entry_type: EntryType
    selection_count: Optional[int] = None
    banker_count: Optional[int] = None
    leg_count: Optional[int] = None


class ChanceTableQueryResponse(BaseModel):
    entry_type: EntryType
    line_count: int
    unit_cost: int
    partial_cost: Optional[int] = None


class StrategyBacktestRequest(BaseModel):
    strategy: str = Field(description="frequency | omission")
    draws: List[List[int]]
    lookback_window: int = Field(default=30, ge=5)


class StrategyBacktestResponse(BaseModel):
    strategy: str
    lookback_window: int
    rounds: int
    avg_red_hits: float
    points: List[dict]


class RecommendationRequest(BaseModel):
    draws: List[List[int]]
    extra_frequency: Optional[dict[str, int]] = None  # optional advisory from compute_extra_frequency(records)


class RecommendationResponse(BaseModel):
    draw_count_used: int
    recommendations: List[dict]
    final_consensus: dict


class PairMatrixRequest(BaseModel):
    draws: List[List[int]] = Field(default_factory=list)
    min_number: int = 1
    max_number: int = 49


class PairMatrixResponse(BaseModel):
    matrix: dict[str, int]  # "(i,j)" -> count for JSON-serializable keys


class StreaksRequest(BaseModel):
    draws: List[List[int]]
    hot_threshold: int = Field(default=3, ge=1)
    cold_threshold: int = Field(default=20, ge=1)


class StreaksResponse(BaseModel):
    hot: List[int]
    cold: List[int]
    hot_streaks: dict[int, int]
    cold_streaks: dict[int, int]


class AIExplainRequest(BaseModel):
    model_config = ConfigDict(extra="allow")

    metrics: Optional[dict] = None
    record_count: Optional[int] = None
    extra_frequency: Optional[dict] = None
    from_last_number_frequency: Optional[dict] = None
    sum_stats: Optional[dict] = None
    zone_bucket_averages: Optional[dict] = None
    odd_even_distribution: Optional[dict] = None
    low_high_distribution: Optional[dict] = None
    model: Optional[str] = None
    task: Optional[str] = None
    summary: Optional[dict] = None


class AIExplainResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    provider: Optional[str] = None
    model: Optional[str] = None
    status: Optional[str] = None
    message: Optional[str] = None
    bulletpoints: Optional[List[str]] = None
    raw_text: Optional[str] = None
    detail: Optional[str] = None
    recommendation: Optional[dict] = None
    input_echo: Optional[dict] = None
