"""
Funnel analysis for the Healthcare Lead Conversion project.

Reads  : data/leads.csv, data/channel_spend.csv
Writes : outputs/*.csv  (summary tables used in the memo)
         outputs/metrics.json
         images/*.png   (charts used in the README and memo)

Run:  python analysis/funnel_analysis.py
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "outputs"
IMG = ROOT / "images"
OUT.mkdir(exist_ok=True)
IMG.mkdir(exist_ok=True)

NAVY, TEAL, ORANGE, GREY, RED = "#0B3C5D", "#1FA2A6", "#F28C28", "#9AA5B1", "#D64545"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titleweight": "bold",
        "axes.titlesize": 12,
        "figure.dpi": 140,
    }
)

leads = pd.read_csv(
    DATA / "leads.csv",
    parse_dates=["created_at", "created_date", "first_contact_at", "appointment_booked_at", "appointment_date", "converted_at"],
)
spend = pd.read_csv(DATA / "channel_spend.csv", parse_dates=["month"])
leads["month"] = leads["created_at"].dt.to_period("M").dt.to_timestamp()
BASE, OPT = "Baseline (Jan-Jun)", "Optimised (Jul-Dec)"

STAGES = ["contacted", "appointment_booked", "appointment_attended", "converted"]
STAGE_LABELS = ["Leads", "Contacted", "Appointment booked", "Attended", "Converted"]


def funnel_counts(df: pd.DataFrame) -> list:
    return [len(df)] + [int(df[s].sum()) for s in STAGES]


def pct(a, b):
    return a / b if b else np.nan


# ----------------------------------------------------------------------------
# 1. Overall funnel + before/after
# ----------------------------------------------------------------------------
rows = []
for name, d in [("All", leads), (BASE, leads[leads.phase == BASE]), (OPT, leads[leads.phase == OPT])]:
    c = funnel_counts(d)
    rows.append(
        {
            "segment": name,
            "leads": c[0],
            "contacted": c[1],
            "booked": c[2],
            "attended": c[3],
            "converted": c[4],
            "contact_rate": pct(c[1], c[0]),
            "booking_rate": pct(c[2], c[1]),
            "show_rate": pct(c[3], c[2]),
            "close_rate": pct(c[4], c[3]),
            "lead_to_conversion": pct(c[4], c[0]),
            "revenue_inr": int(d["revenue_inr"].sum()),
            "median_response_min": float(d["first_response_minutes"].median()),
        }
    )
phase_tbl = pd.DataFrame(rows)
phase_tbl.to_csv(OUT / "funnel_by_phase.csv", index=False)

b = phase_tbl[phase_tbl.segment == BASE].iloc[0]
o = phase_tbl[phase_tbl.segment == OPT].iloc[0]
uplift = o.lead_to_conversion / b.lead_to_conversion - 1

# Two-proportion z-test (no scipy dependency)
p1, n1, p2, n2 = b.lead_to_conversion, b.leads, o.lead_to_conversion, o.leads
p_pool = (b.converted + o.converted) / (n1 + n2)
se = np.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2))
z = (p2 - p1) / se
# normal CDF via erf
from math import erf, sqrt

p_value = 2 * (1 - 0.5 * (1 + erf(abs(z) / sqrt(2))))

# ----------------------------------------------------------------------------
# 2. Funnel chart (baseline vs optimised)
# ----------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(9, 4.8))
cb = funnel_counts(leads[leads.phase == BASE])
co = funnel_counts(leads[leads.phase == OPT])
x = np.arange(len(STAGE_LABELS))
w = 0.38
ax.bar(x - w / 2, [v / cb[0] * 100 for v in cb], w, label="Baseline (Jan-Jun)", color=GREY)
ax.bar(x + w / 2, [v / co[0] * 100 for v in co], w, label="Optimised (Jul-Dec)", color=TEAL)
for i, (vb, vo) in enumerate(zip(cb, co)):
    ax.text(i - w / 2, vb / cb[0] * 100 + 1.5, f"{vb / cb[0]:.0%}", ha="center", fontsize=8)
    ax.text(i + w / 2, vo / co[0] * 100 + 1.5, f"{vo / co[0]:.0%}", ha="center", fontsize=8)
ax.set_xticks(x)
ax.set_xticklabels(STAGE_LABELS)
ax.set_ylabel("% of all leads")
ax.set_ylim(0, 115)
ax.set_title("Lead funnel: baseline vs optimised (share of total leads)")
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig(IMG / "01_funnel_before_after.png")
plt.close(fig)

# ----------------------------------------------------------------------------
# 3. Stage-to-stage drop-off (where is the biggest leak?)
# ----------------------------------------------------------------------------
dropoff = pd.DataFrame(
    {
        "stage_transition": ["Lead -> Contacted", "Contacted -> Booked", "Booked -> Attended", "Attended -> Converted"],
        "baseline_rate": [b.contact_rate, b.booking_rate, b.show_rate, b.close_rate],
        "optimised_rate": [o.contact_rate, o.booking_rate, o.show_rate, o.close_rate],
    }
)
dropoff["change_pp"] = (dropoff.optimised_rate - dropoff.baseline_rate) * 100
dropoff.to_csv(OUT / "stage_dropoff.csv", index=False)

fig, ax = plt.subplots(figsize=(9, 4.2))
y = np.arange(len(dropoff))
ax.barh(y + 0.2, dropoff.baseline_rate * 100, 0.38, color=GREY, label="Baseline")
ax.barh(y - 0.2, dropoff.optimised_rate * 100, 0.38, color=TEAL, label="Optimised")
for i, r in dropoff.iterrows():
    ax.text(r.baseline_rate * 100 + 1, i + 0.2, f"{r.baseline_rate:.0%}", va="center", fontsize=8)
    ax.text(r.optimised_rate * 100 + 1, i - 0.2, f"{r.optimised_rate:.0%} ({r.change_pp:+.0f} pp)", va="center", fontsize=8)
ax.set_yticks(y)
ax.set_yticklabels(dropoff.stage_transition)
ax.invert_yaxis()
ax.set_xlim(0, 115)
ax.set_xlabel("Stage conversion rate (%)")
ax.set_title("Stage-to-stage conversion: where the funnel leaks")
ax.legend(frameon=False, loc="lower right")
fig.tight_layout()
fig.savefig(IMG / "02_stage_dropoff.png")
plt.close(fig)

# ----------------------------------------------------------------------------
# 4. Channel performance (baseline vs optimised, + unit economics)
# ----------------------------------------------------------------------------
ch = (
    leads.groupby("channel")
    .agg(
        leads=("lead_id", "count"),
        contacted=("contacted", "sum"),
        booked=("appointment_booked", "sum"),
        attended=("appointment_attended", "sum"),
        converted=("converted", "sum"),
        revenue_inr=("revenue_inr", "sum"),
        median_response_min=("first_response_minutes", "median"),
    )
    .reset_index()
)
ch_spend = spend.groupby("channel")["marketing_spend_inr"].sum().reset_index()
ch = ch.merge(ch_spend, on="channel", how="left")
ch["conversion_rate"] = ch.converted / ch.leads
ch["cost_per_lead"] = ch.marketing_spend_inr / ch.leads
ch["cost_per_conversion"] = np.where(ch.converted > 0, ch.marketing_spend_inr / ch.converted, np.nan)
ch["roas"] = np.where(ch.marketing_spend_inr > 0, ch.revenue_inr / ch.marketing_spend_inr, np.nan)
ch["revenue_per_lead"] = ch.revenue_inr / ch.leads
ch = ch.sort_values("conversion_rate", ascending=False)
ch.to_csv(OUT / "channel_performance.csv", index=False)

ch_phase = (
    leads.groupby(["channel", "phase"])
    .agg(leads=("lead_id", "count"), converted=("converted", "sum"))
    .reset_index()
)
ch_phase["conv"] = ch_phase.converted / ch_phase.leads
ch_phase.to_csv(OUT / "channel_by_phase.csv", index=False)

fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={"width_ratios": [1.2, 1]})
order = ch.sort_values("conversion_rate")["channel"]
cc = ch.set_index("channel").loc[order]
axes[0].barh(order, cc.conversion_rate * 100, color=TEAL)
for i, v in enumerate(cc.conversion_rate * 100):
    axes[0].text(v + 0.3, i, f"{v:.1f}%", va="center", fontsize=8)
axes[0].set_title("Lead-to-conversion rate by channel")
axes[0].set_xlabel("%")
paid = ch[ch.marketing_spend_inr > 0].sort_values("cost_per_conversion")
axes[1].barh(paid["channel"], paid.cost_per_conversion, color=ORANGE)
for i, v in enumerate(paid.cost_per_conversion):
    axes[1].text(v + 20, i, f"₹{v:,.0f}", va="center", fontsize=8)
axes[1].invert_yaxis()
axes[1].set_title("Marketing cost per converted patient")
axes[1].set_xlabel("INR")
fig.tight_layout()
fig.savefig(IMG / "03_channel_performance.png")
plt.close(fig)

# ----------------------------------------------------------------------------
# 5. Speed-to-lead: response time vs contact / conversion
# ----------------------------------------------------------------------------
bins = [0, 5, 15, 30, 60, 180, 480, 1440, 10_000]
labels = ["<5m", "5-15m", "15-30m", "30-60m", "1-3h", "3-8h", "8-24h", ">24h"]
leads["response_bucket"] = pd.cut(leads["first_response_minutes"], bins=bins, labels=labels, include_lowest=True)
rb = (
    leads.groupby("response_bucket", observed=True)
    .agg(leads=("lead_id", "count"), contact_rate=("contacted", "mean"), conversion_rate=("converted", "mean"))
    .reset_index()
)
rb.to_csv(OUT / "response_time_effect.csv", index=False)

fig, ax = plt.subplots(figsize=(9, 4.4))
ax.bar(rb.response_bucket.astype(str), rb.conversion_rate * 100, color=TEAL, label="Lead-to-conversion %")
ax.set_ylabel("Lead-to-conversion (%)")
ax2 = ax.twinx()
ax2.plot(rb.response_bucket.astype(str), rb.contact_rate * 100, color=NAVY, marker="o", label="Contact rate %")
ax2.set_ylabel("Contact rate (%)")
ax2.set_ylim(0, 100)
ax2.spines["right"].set_visible(True)
ax.set_title("Speed-to-lead: contact rate falls as first-response time grows")
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, frameon=False, loc="upper right")
fig.tight_layout()
fig.savefig(IMG / "04_speed_to_lead.png")
plt.close(fig)

# ----------------------------------------------------------------------------
# 6. Monthly trend with intervention marker
# ----------------------------------------------------------------------------
mt = (
    leads.groupby("month")
    .agg(leads=("lead_id", "count"), converted=("converted", "sum"), revenue=("revenue_inr", "sum"), resp=("first_response_minutes", "median"))
    .reset_index()
)
mt["conv_rate"] = mt.converted / mt.leads
mt.to_csv(OUT / "monthly_trend.csv", index=False)

fig, ax = plt.subplots(figsize=(10, 4.4))
ax.plot(mt.month, mt.conv_rate * 100, color=NAVY, marker="o")
ax.axvline(pd.Timestamp("2025-07-01"), color=RED, ls="--")
ax.text(pd.Timestamp("2025-07-05"), ax.get_ylim()[0] + 0.3, "Process changes go live", color=RED, fontsize=8)
ax.set_ylabel("Lead-to-conversion (%)")
ax.set_title("Monthly lead-to-conversion rate")
ax.set_xticks(mt.month)
ax.set_xticklabels([m.strftime("%b") for m in mt.month])
fig.tight_layout()
fig.savefig(IMG / "05_monthly_trend.png")
plt.close(fig)

# ----------------------------------------------------------------------------
# 7. Cohort view: % of each month's leads converted within 7/14/30/60 days
# ----------------------------------------------------------------------------
leads["days_to_convert"] = (leads["converted_at"] - leads["created_at"]).dt.total_seconds() / 86400
windows = [7, 14, 30, 60]
cohort = []
for m, d in leads.groupby("month"):
    row = {"cohort_month": m.strftime("%b %Y"), "leads": len(d)}
    for w_ in windows:
        row[f"conv_{w_}d"] = ((d["days_to_convert"] <= w_) & (d["converted"] == 1)).sum() / len(d)
    cohort.append(row)
cohort = pd.DataFrame(cohort)
cohort.to_csv(OUT / "cohort_conversion_windows.csv", index=False)

fig, ax = plt.subplots(figsize=(7.5, 5.2))
mat = cohort[[f"conv_{w_}d" for w_ in windows]].values * 100
im = ax.imshow(mat, cmap="YlGnBu", aspect="auto")
ax.set_xticks(range(len(windows)))
ax.set_xticklabels([f"≤{w_} days" for w_ in windows])
ax.set_yticks(range(len(cohort)))
ax.set_yticklabels(cohort.cohort_month)
for i in range(mat.shape[0]):
    for j in range(mat.shape[1]):
        ax.text(j, i, f"{mat[i, j]:.1f}", ha="center", va="center", fontsize=7, color="black")
ax.set_title("Cohort view: % of leads converted within N days of enquiry")
fig.colorbar(im, ax=ax, label="%")
fig.tight_layout()
fig.savefig(IMG / "06_cohort_heatmap.png")
plt.close(fig)

# ----------------------------------------------------------------------------
# 8. Lost reasons
# ----------------------------------------------------------------------------
lost = leads[leads.converted == 0].copy()
lr = lost.groupby(["phase", "lost_reason"]).size().reset_index(name="n")
lr["share"] = lr.n / lr.groupby("phase")["n"].transform("sum")
lr.to_csv(OUT / "lost_reasons.csv", index=False)

pv = lr.pivot(index="lost_reason", columns="phase", values="share").fillna(0).sort_values(BASE)
fig, ax = plt.subplots(figsize=(9, 4.8))
yy = np.arange(len(pv))
ax.barh(yy + 0.2, pv[BASE] * 100, 0.38, color=GREY, label="Baseline")
ax.barh(yy - 0.2, pv[OPT] * 100, 0.38, color=TEAL, label="Optimised")
ax.set_yticks(yy)
ax.set_yticklabels(pv.index)
ax.set_xlabel("% of lost leads")
ax.set_title("Why leads are lost")
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig(IMG / "07_lost_reasons.png")
plt.close(fig)

# ----------------------------------------------------------------------------
# 9. Service line, branch, agent, timing cuts
# ----------------------------------------------------------------------------
def cut(col):
    t = (
        leads.groupby(col)
        .agg(leads=("lead_id", "count"), converted=("converted", "sum"), revenue_inr=("revenue_inr", "sum"))
        .reset_index()
    )
    t["conversion_rate"] = t.converted / t.leads
    t["revenue_per_lead"] = t.revenue_inr / t.leads
    return t.sort_values("conversion_rate", ascending=False)


svc = cut("service_line")
svc.to_csv(OUT / "service_line_performance.csv", index=False)
cut("branch").to_csv(OUT / "branch_performance.csv", index=False)
cut("age_group").to_csv(OUT / "age_group_performance.csv", index=False)

agent = cut("agent_id")
agent["conv_gap_vs_avg_pp"] = (agent.conversion_rate - leads.converted.mean()) * 100
agent.to_csv(OUT / "agent_performance.csv", index=False)

leads["dow"] = leads.created_at.dt.day_name()
leads["hour"] = leads.created_at.dt.hour
leads["after_hours"] = np.where((leads.hour < 9) | (leads.hour >= 19), "After hours", "Business hours")
timing = (
    leads.groupby(["phase", "after_hours"])
    .agg(leads=("lead_id", "count"), median_response=("first_response_minutes", "median"), contact_rate=("contacted", "mean"), conv=("converted", "mean"))
    .reset_index()
)
timing.to_csv(OUT / "after_hours_effect.csv", index=False)

# Follow-up attempts effect
fu = (
    leads.groupby("follow_up_attempts")
    .agg(leads=("lead_id", "count"), contact_rate=("contacted", "mean"), conv=("converted", "mean"))
    .reset_index()
)
fu.to_csv(OUT / "follow_up_effect.csv", index=False)

# Reminder effect on show rate
bk = leads[leads.appointment_booked == 1]
rem = bk.groupby("reminder_sent").agg(booked=("lead_id", "count"), show_rate=("appointment_attended", "mean")).reset_index()
rem.to_csv(OUT / "reminder_effect.csv", index=False)

# ----------------------------------------------------------------------------
# 10. Revenue impact sizing
# ----------------------------------------------------------------------------
avg_rev_per_conversion = leads.loc[leads.converted == 1, "revenue_inr"].mean()
leads_per_month = len(leads) / 12
# if the optimised rate had applied to Baseline-phase leads:
incremental_conv_per_6m = (o.lead_to_conversion - b.lead_to_conversion) * b.leads
incremental_rev_6m = incremental_conv_per_6m * avg_rev_per_conversion

# What-if: closing no-show and contact gaps further
what_if = {
    "if_contact_rate_hits_90pct": None,
    "if_show_rate_hits_80pct": None,
}
cur_contact, cur_book, cur_show, cur_close = o.contact_rate, o.booking_rate, o.show_rate, o.close_rate
what_if["if_contact_rate_hits_90pct"] = float(0.90 * cur_book * cur_show * cur_close)
what_if["if_show_rate_hits_80pct"] = float(cur_contact * cur_book * 0.80 * cur_close)
what_if["current_optimised_rate"] = float(o.lead_to_conversion)


# ----------------------------------------------------------------------------
# 10b. Mix vs process decomposition
# Re-weights baseline channel conversion rates to the optimised channel mix.
# "Mix effect"     = what the channel shift alone would have delivered.
# "Process effect" = the remainder (faster response, follow-ups, reminders).
# ----------------------------------------------------------------------------
cp = ch_phase.pivot(index="channel", columns="phase", values="conv")
leads_cp = ch_phase.pivot(index="channel", columns="phase", values="leads")
share_base = leads_cp[BASE] / leads_cp[BASE].sum()
share_opt = leads_cp[OPT] / leads_cp[OPT].sum()
mix_only_rate = float((share_opt * cp[BASE]).sum())
mix_effect_pp = (mix_only_rate - b.lead_to_conversion) * 100
total_pp = (o.lead_to_conversion - b.lead_to_conversion) * 100
decomp = {
    "mix_effect_pp": float(mix_effect_pp),
    "process_effect_pp": float(total_pp - mix_effect_pp),
    "total_effect_pp": float(total_pp),
    "process_share_of_uplift": float((total_pp - mix_effect_pp) / total_pp),
    "process_only_relative_uplift": float(o.lead_to_conversion / mix_only_rate - 1),
}

metrics = {
    "total_leads": int(len(leads)),
    "total_converted": int(leads.converted.sum()),
    "overall_conversion_rate": float(leads.converted.mean()),
    "total_revenue_inr": int(leads.revenue_inr.sum()),
    "baseline_conversion_rate": float(b.lead_to_conversion),
    "optimised_conversion_rate": float(o.lead_to_conversion),
    "relative_uplift": float(uplift),
    "absolute_uplift_pp": float((o.lead_to_conversion - b.lead_to_conversion) * 100),
    "z_stat": float(z),
    "p_value": float(p_value),
    "baseline_median_response_min": float(b.median_response_min),
    "optimised_median_response_min": float(o.median_response_min),
    "baseline_stage_rates": {"contact": float(b.contact_rate), "booking": float(b.booking_rate), "show": float(b.show_rate), "close": float(b.close_rate)},
    "optimised_stage_rates": {"contact": float(o.contact_rate), "booking": float(o.booking_rate), "show": float(o.show_rate), "close": float(o.close_rate)},
    "avg_revenue_per_conversion_inr": float(avg_rev_per_conversion),
    "incremental_conversions_6m_est": float(incremental_conv_per_6m),
    "incremental_revenue_6m_est_inr": float(incremental_rev_6m),
    "total_marketing_spend_inr": int(spend.marketing_spend_inr.sum()),
    "blended_cost_per_lead_inr": float(spend.marketing_spend_inr.sum() / len(leads)),
    "blended_cost_per_conversion_inr": float(spend.marketing_spend_inr.sum() / leads.converted.sum()),
    "what_if": what_if,
    "decomposition": decomp,
}
(OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))

print(json.dumps(metrics, indent=2))
print("\nChannel performance:\n", ch[["channel", "leads", "conversion_rate", "cost_per_lead", "cost_per_conversion", "roas"]].round(3).to_string(index=False))
print("\nStage dropoff:\n", dropoff.round(3).to_string(index=False))
print("\nResponse time:\n", rb.round(3).to_string(index=False))
print("\nService:\n", svc.round(3).to_string(index=False))
print("\nFollow-up:\n", fu.round(3).to_string(index=False))
print("\nReminder:\n", rem.round(3).to_string(index=False))
print("\nLost reasons:\n", lr.round(3).to_string(index=False))
print("\nAfter hours:\n", timing.round(3).to_string(index=False))
print("\nAgent:\n", agent.round(3).to_string(index=False))
print("\nChannel by phase:\n", ch_phase.round(3).to_string(index=False))
