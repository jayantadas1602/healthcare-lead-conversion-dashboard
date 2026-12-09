"""
Data-quality tests for the generated dataset (run: pytest -q).
Because the analysis is only as trustworthy as the data, these checks act as
a QA gate: funnel logic, timestamps, keys, revenue rules and spend coverage.
"""
from pathlib import Path

import pandas as pd
import pytest

DATA = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture(scope="module")
def leads():
    return pd.read_csv(
        DATA / "leads.csv",
        parse_dates=["created_at", "first_contact_at", "appointment_booked_at", "appointment_date", "converted_at"],
    )


@pytest.fixture(scope="module")
def spend():
    return pd.read_csv(DATA / "channel_spend.csv", parse_dates=["month"])


def test_lead_ids_unique_and_not_null(leads):
    assert leads["lead_id"].notna().all()
    assert leads["lead_id"].is_unique


def test_flags_are_binary(leads):
    for c in ["contacted", "appointment_booked", "reminder_sent", "appointment_attended", "converted"]:
        assert set(leads[c].unique()) <= {0, 1}, c


def test_funnel_is_monotonic_per_lead(leads):
    # a lead cannot skip a stage
    assert (leads["appointment_booked"] <= leads["contacted"]).all()
    assert (leads["appointment_attended"] <= leads["appointment_booked"]).all()
    assert (leads["converted"] <= leads["appointment_attended"]).all()
    assert (leads["reminder_sent"] <= leads["appointment_booked"]).all()


def test_funnel_counts_decrease(leads):
    counts = [len(leads)] + [int(leads[c].sum()) for c in ["contacted", "appointment_booked", "appointment_attended", "converted"]]
    assert counts == sorted(counts, reverse=True)


def test_timestamps_are_in_order(leads):
    c = leads[leads.contacted == 1]
    assert (c["first_contact_at"] >= c["created_at"]).all()
    b = leads[leads.appointment_booked == 1]
    assert (b["appointment_booked_at"] >= b["first_contact_at"]).all()
    assert (b["appointment_date"] >= b["appointment_booked_at"].dt.normalize()).all()
    v = leads[leads.converted == 1]
    assert (v["converted_at"] >= v["appointment_date"]).all()


def test_timestamps_missing_when_stage_not_reached(leads):
    assert leads.loc[leads.contacted == 0, "first_contact_at"].isna().all()
    assert leads.loc[leads.appointment_booked == 0, "appointment_date"].isna().all()
    assert leads.loc[leads.converted == 0, "converted_at"].isna().all()


def test_revenue_only_for_converted(leads):
    assert (leads.loc[leads.converted == 0, "revenue_inr"] == 0).all()
    assert (leads.loc[leads.converted == 1, "revenue_inr"] > 0).all()


def test_lost_reason_only_for_unconverted(leads):
    assert leads.loc[leads.converted == 1, "lost_reason"].isna().all()
    assert leads.loc[leads.converted == 0, "lost_reason"].notna().all()


def test_response_time_positive(leads):
    assert (leads["first_response_minutes"] > 0).all()


def test_phase_matches_date(leads):
    expected = (leads["created_at"] >= "2025-07-01").map({True: "Optimised (Jul-Dec)", False: "Baseline (Jan-Jun)"})
    assert (leads["phase"] == expected).all()


def test_spend_covers_every_channel_month(leads, spend):
    lm = leads.assign(month=leads["created_at"].dt.to_period("M").dt.to_timestamp())[["month", "channel"]].drop_duplicates()
    merged = lm.merge(spend, on=["month", "channel"], how="left")
    assert merged["marketing_spend_inr"].notna().all()
    assert (spend["marketing_spend_inr"] >= 0).all()


def test_agents_referenced_exist(leads):
    agents = pd.read_csv(DATA / "agents.csv")
    assert set(leads["agent_id"]) <= set(agents["agent_id"])
