"""Deterministic Healthcare RCM Anomaly Detection & Insight Engine."""

from typing import Any, Dict, List

from services.query_service import execute_safe_query


def generate_rcm_insights() -> List[Dict[str, Any]]:
    """Compute deterministic RCM anomalies and actionable insights from synthetic_claims."""
    insights: List[Dict[str, Any]] = []

    # 1. Payer-specific denial rate spike
    payer_res = execute_safe_query(
        """
        SELECT
            insurance_type,
            COUNT(*) AS total_claims,
            ROUND(100.0 * SUM(CASE WHEN outcome = 'Denied' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS denial_rate_pct,
            ROUND(SUM(CASE WHEN outcome = 'Denied' THEN billed_amount - paid_amount ELSE 0 END), 2) AS revenue_at_risk
        FROM synthetic_claims
        GROUP BY insurance_type
        ORDER BY denial_rate_pct DESC
        """
    )
    if payer_res.success and payer_res.df is not None and not payer_res.df.empty:
        avg_denial = float(payer_res.df["denial_rate_pct"].mean())
        top = payer_res.df.iloc[0]
        if float(top["denial_rate_pct"]) > avg_denial:
            insights.append(
                {
                    "id": "insight-payer-denial",
                    "title": f"Elevated Denial Rate in {top['insurance_type']} Claims",
                    "category": "Denial Intelligence",
                    "severity": "high" if float(top["denial_rate_pct"]) >= 30 else "medium",
                    "metric_affected": "Denial Rate (%)",
                    "observed_value": f"{float(top['denial_rate_pct']):.2f}%",
                    "baseline_value": f"{avg_denial:.2f}% avg",
                    "description": (
                        f"{top['insurance_type']} has the highest denial rate across payers "
                        f"with ${float(top['revenue_at_risk']):,.2f} in uncollected billed charges."
                    ),
                    "recommended_action": f"Audit top denial reason codes for {top['insurance_type']} and prioritize AR follow-up.",
                }
            )

    # 2. Top repeat denial reason
    reason_res = execute_safe_query(
        """
        SELECT reason_code, COUNT(*) AS cnt, ROUND(SUM(billed_amount - paid_amount), 2) AS lost_amt
        FROM synthetic_claims
        WHERE outcome = 'Denied'
        GROUP BY reason_code
        ORDER BY cnt DESC
        LIMIT 1
        """
    )
    if reason_res.success and reason_res.df is not None and not reason_res.df.empty:
        r = reason_res.df.iloc[0]
        insights.append(
            {
                "id": "insight-top-reason",
                "title": f"Top Repeat Denial Driver: {r['reason_code']}",
                "category": "Denial Intelligence",
                "severity": "high",
                "metric_affected": "Denied Claim Volume",
                "observed_value": f"{int(r['cnt']):,} claims",
                "baseline_value": f"${float(r['lost_amt']):,.2f} gap",
                "description": f"'{r['reason_code']}' is the #1 denial reason, driving {int(r['cnt']):,} denied claims.",
                "recommended_action": "Add pre-submission scrubbing rules targeting this reason code before clearinghouse submission.",
            }
        )

    # 3. Monthly collection dip check
    month_res = execute_safe_query(
        """
        SELECT
            strftime('%Y-%m', date_of_service) AS month,
            ROUND(100.0 * SUM(paid_amount) / NULLIF(SUM(billed_amount), 0), 2) AS collection_rate_pct,
            ROUND(SUM(paid_amount), 2) AS total_paid
        FROM synthetic_claims
        GROUP BY month
        ORDER BY month ASC
        """
    )
    if month_res.success and month_res.df is not None and len(month_res.df) >= 2:
        df_m = month_res.df
        avg_coll = float(df_m["collection_rate_pct"].mean())
        lowest = df_m.loc[df_m["collection_rate_pct"].idxmin()]
        insights.append(
            {
                "id": "insight-collection-dip",
                "title": f"Collection Rate Dip in {lowest['month']}",
                "category": "Payment Anomaly",
                "severity": "medium",
                "metric_affected": "Gross Collection Rate (%)",
                "observed_value": f"{float(lowest['collection_rate_pct']):.2f}%",
                "baseline_value": f"{avg_coll:.2f}% period avg",
                "description": (
                    f"Month {lowest['month']} recorded the lowest collection rate "
                    f"(${float(lowest['total_paid']):,.2f} collected)."
                ),
                "recommended_action": "Review pending/open AR claims from this service month for delayed payer remittances.",
            }
        )

    # 4. High-value open/pending AR follow-up
    ar_res = execute_safe_query(
        """
        SELECT COUNT(*) AS cnt, ROUND(SUM(billed_amount - paid_amount), 2) AS open_gap
        FROM synthetic_claims
        WHERE follow_up_required = 'Yes' AND ar_status IN ('Open', 'Pending', 'On Hold')
        """
    )
    if ar_res.success and ar_res.df is not None and not ar_res.df.empty:
        a = ar_res.df.iloc[0]
        insights.append(
            {
                "id": "insight-ar-followup",
                "title": "Actionable Open/Pending AR Queue",
                "category": "A/R Intelligence",
                "severity": "medium",
                "metric_affected": "Follow-Up Queue",
                "observed_value": f"{int(a['cnt']):,} claims",
                "baseline_value": f"${float(a['open_gap']):,.2f} uncollected",
                "description": f"{int(a['cnt']):,} claims flagged for follow-up remain Open, Pending, or On Hold.",
                "recommended_action": "Assign high-balance claims in this queue to billing specialists for immediate payer outreach.",
            }
        )

    return insights
