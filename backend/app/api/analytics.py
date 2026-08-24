"""
ReviveAI — Analytics API
GET /api/analytics/dashboard  — key metrics for dashboard
GET /api/analytics/revenue    — revenue recovery over time
"""
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db.database import get_db
from app.db.models import RecoveryCase, RecoveryCaseStatus
from app.models.schemas import DashboardMetrics

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/dashboard", response_model=DashboardMetrics)
async def get_dashboard_metrics(db: AsyncSession = Depends(get_db)):
    """Return top-level KPI metrics for the dashboard."""
    active_statuses = [
        RecoveryCaseStatus.DETECTED,
        RecoveryCaseStatus.RISK_ASSESSED,
        RecoveryCaseStatus.DIAGNOSED,
        RecoveryCaseStatus.STRATEGY_SELECTED,
        RecoveryCaseStatus.POLICY_CHECK,
        RecoveryCaseStatus.AWAITING_APPROVAL,
        RecoveryCaseStatus.EXECUTING,
        RecoveryCaseStatus.WAITING_FOR_OUTCOME,
    ]

    # Active cases count
    active_result = await db.execute(
        select(func.count(RecoveryCase.id)).where(
            RecoveryCase.status.in_(active_statuses)
        )
    )
    active_cases = active_result.scalar_one() or 0

    # Total cases
    total_result = await db.execute(select(func.count(RecoveryCase.id)))
    total_cases = total_result.scalar_one() or 0

    # Revenue at risk (sum of active cases)
    risk_result = await db.execute(
        select(func.coalesce(func.sum(RecoveryCase.revenue_at_risk), 0)).where(
            RecoveryCase.status.in_(active_statuses)
        )
    )
    revenue_at_risk = risk_result.scalar_one() or 0

    # Revenue recovered
    recovered_result = await db.execute(
        select(func.coalesce(func.sum(RecoveryCase.amount_recovered), 0)).where(
            RecoveryCase.status == RecoveryCaseStatus.RECOVERED
        )
    )
    revenue_recovered = recovered_result.scalar_one() or 0

    # Recovery rate
    recovered_count_result = await db.execute(
        select(func.count(RecoveryCase.id)).where(
            RecoveryCase.status == RecoveryCaseStatus.RECOVERED
        )
    )
    recovered_count = recovered_count_result.scalar_one() or 0
    recovery_rate = (recovered_count / total_cases) if total_cases > 0 else 0.0

    # AI ROI (revenue recovered / estimated AI cost — simplified)
    ai_roi = (revenue_recovered / 100) / max(total_cases * 0.01, 1)  # ₹0.01 per case

    return DashboardMetrics(
        revenue_at_risk=revenue_at_risk,
        revenue_recovered=revenue_recovered,
        active_cases=active_cases,
        total_cases=total_cases,
        recovery_rate=round(recovery_rate, 4),
        ai_roi=round(ai_roi, 2),
    )


@router.get("/revenue")
async def get_revenue_over_time(
    days: int = Query(default=30, ge=1, le=90),
    db: AsyncSession = Depends(get_db),
):
    """Revenue recovered per day over the last N days."""
    since = datetime.now(timezone.utc) - timedelta(days=days)

    result = await db.execute(
        select(
            func.date_trunc("day", RecoveryCase.resolved_at).label("day"),
            func.sum(RecoveryCase.amount_recovered).label("recovered"),
            func.count(RecoveryCase.id).label("cases"),
        )
        .where(
            RecoveryCase.status == RecoveryCaseStatus.RECOVERED,
            RecoveryCase.resolved_at >= since,
        )
        .group_by("day")
        .order_by("day")
    )

    rows = result.all()
    return {
        "data": [
            {"date": str(row.day)[:10], "recovered": row.recovered or 0, "cases": row.cases}
            for row in rows
        ],
        "period_days": days,
    }
