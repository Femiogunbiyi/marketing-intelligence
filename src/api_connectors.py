from typing import Any
import pandas as pd
import requests


META_GRAPH_VERSION = "v21.0"


def fetch_meta_ads_insights(
    ad_account_id: str,
    access_token: str,
    date_preset: str = "last_30d",
    level: str = "campaign",
) -> pd.DataFrame:
    """Fetch campaign or ad-set performance insights from the Meta Marketing API.

    Args:
        ad_account_id: Numeric Meta Ad Account ID (with or without 'act_' prefix).
        access_token: Meta Graph API access token with 'ads_read' permission.
        date_preset: Meta date range preset (e.g., 'last_7d', 'last_30d', 'last_90d').
        level: Aggregation level ('campaign', 'adset', or 'ad').

    Returns:
        A raw DataFrame formatted for `clean_marketing_data()`.
    """
    clean_account_id = ad_account_id.strip().removeprefix("act_")
    url: str | None = f"https://facebook.com{META_GRAPH_VERSION}/act_{clean_account_id}/insights"

    params: dict[str, Any] | None = {
        "access_token": access_token.strip(),
        "level": level,
        "date_preset": date_preset,
        "time_increment": 1,  # Daily rows so trend & date filtering work
        "fields": (
            "date_start,campaign_name,adset_name,impressions,"
            "inline_link_clicks,spend,actions,action_values"
        ),
        "limit": 500,
    }

    purchase_types = {
        "purchase",
        "omni_purchase",
        "offsite_conversion.fb_pixel_purchase",
    }

    rows: list[dict[str, Any]] = []

    while url:
        response = requests.get(url, params=params, timeout=30)
        if not response.ok:
            error_msg = response.json().get("error", {}).get("message", response.text)
            raise RuntimeError(f"Meta Graph API Error ({response.status_code}): {error_msg}")

        payload = response.json()
        for item in payload.get("data", []):
            purchases = sum(
                float(a.get("value", 0))
                for a in item.get("actions", [])
                if a.get("action_type") in purchase_types
            )
            revenue = sum(
                float(v.get("value", 0))
                for v in item.get("action_values", [])
                if v.get("action_type") in purchase_types
            )

            rows.append(
                {
                    "date": item.get("date_start"),
                    "campaign": item.get("campaign_name", "Unknown Campaign"),
                    "channel": "Meta Ads",
                    "impressions": int(item.get("impressions", 0)),
                    "clicks": int(item.get("inline_link_clicks", 0)),
                    "conversions": int(round(purchases)),
                    "spend": float(item.get("spend", 0.0)),
                    "revenue": round(revenue, 2),
                }
            )

        # Follow Meta's pagination cursor if more pages exist
        url = payload.get("paging", {}).get("next")
        params = None  # Query parameters are already embedded inside `next` URL

    return pd.DataFrame(rows)

def fetch_paystack_transactions(
    secret_key: str,
    max_pages: int = 5,
    per_page: int = 100,
) -> pd.DataFrame:
    """Fetch settled customer transactions from Paystack API for RFM & LTV analysis.

    Args:
        secret_key: Paystack Secret Key (e.g., 'sk_live_...' or 'sk_test_...').
        max_pages: Maximum number of API pages to pull (default: 5 -> up to 500 transactions).
        per_page: Records per page (Paystack max is 100).

    Returns:
        A raw DataFrame formatted for `clean_marketing_data()` and `compute_rfm_and_ltv()`.
    """
    url = "https://paystack.co"
    headers = {"Authorization": f"Bearer {secret_key.strip()}"}

    rows: list[dict[str, Any]] = []

    for page in range(1, max_pages + 1):
        params: dict[str, Any] = {"status": "success", "perPage": per_page, "page": page}
        response = requests.get(url, headers=headers, params=params, timeout=30)
        if not response.ok:
            error_msg = response.json().get("message", response.text)
            raise RuntimeError(f"Paystack API Error ({response.status_code}): {error_msg}")

        payload = response.json()
        records = payload.get("data", [])
        if not records:
            break

        for tx in records:
            # Paystack reports amounts in kobo/cents -> divide by 100
            amount_major = float(tx.get("amount", 0)) / 100.0
            customer: dict[str, Any] = tx.get("customer") or {}
            customer_id = customer.get("email") or customer.get("customer_code") or "unknown"

            rows.append(
                {
                    "date": tx.get("paid_at") or tx.get("created_at"),
                    "customer_id": customer_id,
                    "campaign": f"Paystack - {str(tx.get('channel', 'card')).title()}",
                    "channel": "Paystack",
                    "conversions": 1,
                    "spend": 0.0,
                    "revenue": round(amount_major, 2),
                }
            )

        meta = payload.get("meta", {})
        if page >= int(meta.get("pageCount", page)):
            break

    return pd.DataFrame(rows)
