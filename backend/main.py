import json
import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env so OPENROUTER_API_KEY is available (try project root, then cwd)
_project_root = Path(__file__).resolve().parents[1]
for _path in (_project_root / ".env", Path.cwd() / ".env"):
    if _path.exists():
        load_dotenv(_path, override=True)
        break
else:
    load_dotenv(_project_root / ".env")

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.core.ai_service import AIProviderConfig, AIService
from backend.core.analytics import (
    compute_frequency,
    compute_hit_baseline,
    compute_odd_even_distribution,
    compute_omission,
    compute_pair_matrix,
    compute_streaks,
    compute_sum_distribution,
    parse_draws_text,
)
from backend.core.chance_table import build_full_chance_table, calculate_chance_table_row
from backend.core.history_context import load_default_lottolyzer_context
from backend.core.lottolyzer_updater import auto_update_latest_lottolyzer
from backend.core.record_analytics import analyze_records
from backend.core.recommendations import generate_algorithm_recommendations
from backend.core.rules import (
    RulesError,
    calculate_banker,
    calculate_multiple,
    calculate_single,
)
from backend.core.strategy import backtest
from backend.schemas import (
    AIExplainRequest,
    AIExplainResponse,
    ChanceTableQueryRequest,
    ChanceTableQueryResponse,
    DrawTextParseRequest,
    DrawTextParseResponse,
    EntryType,
    FrequencyRequest,
    FrequencyResponse,
    HitBaselineRequest,
    HitBaselineResponse,
    OddEvenResponse,
    OmissionRequest,
    OmissionResponse,
    PairMatrixRequest,
    PairMatrixResponse,
    RecordSummaryRequest,
    RecordSummaryResponse,
    RecommendationRequest,
    RecommendationResponse,
    StreaksRequest,
    StreaksResponse,
    SumDistributionRequest,
    SumDistributionResponse,
    StrategyBacktestRequest,
    StrategyBacktestResponse,
    TicketCalcRequest,
    TicketCalcResponse,
)

app = FastAPI(title="AI Mark Six Toolkit API", version="0.1.0")
ai_service = AIService(AIProviderConfig())

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    ai_configured = bool(os.getenv("OPENROUTER_API_KEY", "").strip())
    return {"ok": True, "ai_configured": ai_configured}


@app.post("/api/v1/ticket/calculate", response_model=TicketCalcResponse)
def calculate_ticket(payload: TicketCalcRequest) -> TicketCalcResponse:
    try:
        if payload.entry_type == EntryType.single:
            result = calculate_single(
                numbers=payload.numbers or [],
                stake_per_line=payload.stake_per_line,
                consecutive_draws=payload.consecutive_draws,
            )
        elif payload.entry_type == EntryType.multiple:
            result = calculate_multiple(
                numbers=payload.numbers or [],
                stake_per_line=payload.stake_per_line,
                consecutive_draws=payload.consecutive_draws,
            )
        else:
            result = calculate_banker(
                bankers=payload.bankers or [],
                legs=payload.legs or [],
                stake_per_line=payload.stake_per_line,
                consecutive_draws=payload.consecutive_draws,
            )
        return TicketCalcResponse(**result)
    except RulesError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/v1/analytics/frequency", response_model=FrequencyResponse)
def frequency(payload: FrequencyRequest) -> FrequencyResponse:
    try:
        return FrequencyResponse(
            frequencies=compute_frequency(
                draws=payload.draws,
                min_number=payload.min_number,
                max_number=payload.max_number,
            )
        )
    except (ZeroDivisionError, IndexError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.post("/api/v1/analytics/omission", response_model=OmissionResponse)
def omission(payload: OmissionRequest) -> OmissionResponse:
    try:
        return OmissionResponse(
            **compute_omission(
                draws=payload.draws,
                min_number=payload.min_number,
                max_number=payload.max_number,
                top_n=payload.top_n,
            )
        )
    except (ZeroDivisionError, IndexError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.post("/api/v1/analytics/odd-even", response_model=OddEvenResponse)
def odd_even(payload: FrequencyRequest) -> OddEvenResponse:
    try:
        return OddEvenResponse(distribution=compute_odd_even_distribution(payload.draws))
    except (ZeroDivisionError, IndexError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.post("/api/v1/analytics/sum-distribution", response_model=SumDistributionResponse)
def sum_distribution(payload: SumDistributionRequest) -> SumDistributionResponse:
    try:
        return SumDistributionResponse(
            **compute_sum_distribution(draws=payload.draws, bin_size=payload.bin_size)
        )
    except (ZeroDivisionError, IndexError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.post("/api/v1/analytics/hit-baseline", response_model=HitBaselineResponse)
def hit_baseline(payload: HitBaselineRequest) -> HitBaselineResponse:
    try:
        return HitBaselineResponse(**compute_hit_baseline(pick_size=payload.pick_size))
    except (ZeroDivisionError, IndexError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.post("/api/v1/analytics/pair-matrix", response_model=PairMatrixResponse)
def pair_matrix(payload: PairMatrixRequest) -> PairMatrixResponse:
    try:
        raw = compute_pair_matrix(
            draws=payload.draws,
            min_number=payload.min_number,
            max_number=payload.max_number,
        )
        matrix = {f"({a},{b})": c for (a, b), c in raw.items()}
        return PairMatrixResponse(matrix=matrix)
    except (ZeroDivisionError, IndexError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.post("/api/v1/analytics/streaks", response_model=StreaksResponse)
def streaks(payload: StreaksRequest) -> StreaksResponse:
    try:
        result = compute_streaks(
            draws=payload.draws,
            hot_threshold=payload.hot_threshold,
            cold_threshold=payload.cold_threshold,
        )
        return StreaksResponse(**result)
    except (ZeroDivisionError, IndexError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.post("/api/v1/history/parse", response_model=DrawTextParseResponse)
def parse_history_text(payload: DrawTextParseRequest) -> DrawTextParseResponse:
    return DrawTextParseResponse(**parse_draws_text(payload.text))


@app.get("/api/v1/history/lottolyzer/context")
def lottolyzer_context(draw_limit: int | None = Query(default=None, ge=1)) -> dict:
    try:
        return load_default_lottolyzer_context(draw_limit=draw_limit)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/v1/history/lottolyzer/auto-update")
def auto_update_lottolyzer(pages: int = Query(default=3, ge=1, le=10)) -> dict:
    try:
        return auto_update_latest_lottolyzer(pages=pages)
    except Exception:
        # Graceful fallback: return 200 with local data indicator so UI shows "using local" not "failed"
        from backend.core.history_context import _history_path

        path = _history_path()
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            records = data.get("records", [])
            return {
                "status": "ok",
                "updated_from_remote": False,
                "total_records": len(records),
                "latest_draw": records[0]["draw"] if records else None,
            }
        raise HTTPException(status_code=500, detail="Auto update failed and no local history file.") from None


@app.post("/api/v1/analytics/record-summary", response_model=RecordSummaryResponse)
def record_summary(payload: RecordSummaryRequest) -> RecordSummaryResponse:
    try:
        return RecordSummaryResponse(**analyze_records(payload.records))
    except (ZeroDivisionError, IndexError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@app.get("/api/v1/chance-table")
def chance_table() -> dict:
    return build_full_chance_table()


@app.post("/api/v1/chance-table/query", response_model=ChanceTableQueryResponse)
def chance_table_query(payload: ChanceTableQueryRequest) -> ChanceTableQueryResponse:
    try:
        row = calculate_chance_table_row(
            entry_type=payload.entry_type.value,
            selection_count=payload.selection_count,
            banker_count=payload.banker_count,
            leg_count=payload.leg_count,
        )
        return ChanceTableQueryResponse(entry_type=payload.entry_type, **row)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/v1/ai/explain", response_model=AIExplainResponse)
def explain(payload: AIExplainRequest) -> AIExplainResponse:
    try:
        data = payload.model_dump(exclude_none=True)
        extra = getattr(payload, "__pydantic_extra__", None)
        if extra:
            data.update(extra)
        out = ai_service.explain_metrics(data)
        return AIExplainResponse(**out)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.post("/api/v1/strategy/backtest", response_model=StrategyBacktestResponse)
def strategy_backtest(payload: StrategyBacktestRequest) -> StrategyBacktestResponse:
    try:
        result = backtest(
            draws=payload.draws,
            strategy=payload.strategy,
            lookback_window=payload.lookback_window,
        )
        return StrategyBacktestResponse(
            strategy=payload.strategy,
            lookback_window=payload.lookback_window,
            rounds=result["rounds"],
            avg_red_hits=result["avg_red_hits"],
            points=result["points"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/v1/recommendations", response_model=RecommendationResponse)
def recommendations(payload: RecommendationRequest) -> RecommendationResponse:
    try:
        return RecommendationResponse(
            **generate_algorithm_recommendations(
                payload.draws,
                extra_frequency=payload.extra_frequency,
            )
        )
    except (ZeroDivisionError, IndexError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


# Serve frontend so one URL works when sharing (e.g. via tunnel). API routes take precedence.
_frontend_dir = _project_root / "frontend"
if _frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(_frontend_dir), html=True), name="frontend")
