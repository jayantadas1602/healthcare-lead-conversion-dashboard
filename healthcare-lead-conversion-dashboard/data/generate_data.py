"""
Synthetic data generator for the Healthcare Lead Conversion Analytics project.

WHY SYNTHETIC?
Real client data is confidential. This script generates a realistic, fully
artificial dataset for a multi-branch clinic group in Kolkata so the entire
analysis can be reproduced and published on GitHub.

THE STORY BEHIND THE DATA
- Jan-Jun 2025 ("Baseline"): slow lead response, a single follow-up attempt,
  no appointment reminders.
- Jul-Dec 2025 ("Optimised"): speed-to-lead SLA, WhatsApp-first follow-up
  cadence, automated appointment reminders, and budget shifted toward the
  better-converting channels.

The effect sizes are modelled from the mechanisms above (they are NOT copied
from any real client). Results are illustrative.

Run:  python data/generate_data.py
Outputs (in data/): leads.csv, agents.csv, channel_spend.csv, dim_date.csv
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)
OUT = Path(__file__).resolve().parent

START = pd.Timestamp("2025-01-01")
END = pd.Timestamp("2025-12-31")
INTERVENTION_DATE = pd.Timestamp("2025-07-01")

# ----------------------------------------------------------------------------
# Reference data
# ----------------------------------------------------------------------------
CHANNELS = {
    # name: (baseline monthly share, optimised share, cost per lead INR,
    #        contact-ability, booking propensity, intent-quality)
    "Google Ads":          (0.26, 0.24, 310, 0.86, 0.46, 1.10),
    "Facebook/Instagram":  (0.24, 0.17, 190, 0.74, 0.30, 0.80),
    "Website Organic":     (0.14, 0.17,  40, 0.90, 0.50, 1.15),
    "Practo/Justdial":     (0.16, 0.14, 150, 0.80, 0.38, 0.95),
    "WhatsApp Click-to-Chat": (0.08, 0.15, 90, 0.92, 0.52, 1.05),
    "Referral":            (0.08, 0.10,  60, 0.95, 0.62, 1.25),
    "Walk-in Enquiry":     (0.04, 0.03,   0, 0.98, 0.58, 1.20),
}

SERVICES = {
    # name: (share, mean ticket INR, ticket sigma, conversion difficulty)
    "Dental":              (0.30, 14000, 0.55, 1.00),
    "Orthopaedics":        (0.18, 42000, 0.60, 0.80),
    "Dermatology":         (0.20,  9000, 0.50, 1.05),
    "Eye Care":            (0.14, 26000, 0.55, 0.95),
    "Health Checkup":      (0.18,  5500, 0.35, 1.15),
}

BRANCHES = {
    "Salt Lake":  0.32,
    "Park Street": 0.28,
    "New Town":   0.22,
    "Howrah":     0.18,
}

AGE_GROUPS = {"18-29": 0.22, "30-44": 0.36, "45-59": 0.27, "60+": 0.15}

LOST_REASON_BY_STAGE = {
    "No Response":       ["Unreachable / No answer", "Wrong number / Invalid"],
    "Not Booked":        ["Price concern", "Chose competitor", "Just enquiring", "Distance / location"],
    "No-show":           ["No-show", "Rescheduled, never returned"],
    "Not Converted":     ["Price concern", "Chose competitor", "Needs second opinion", "Treatment not required"],
}

N_AGENTS = 12


def weighted_choice(options: dict, size: int, probs=None):
    keys = list(options.keys())
    if probs is None:
        p = np.array([v if np.isscalar(v) else v[0] for v in options.values()], dtype=float)
    else:
        p = np.array(probs, dtype=float)
    p = p / p.sum()
    return rng.choice(keys, size=size, p=p)


# ----------------------------------------------------------------------------
# Agents
# ----------------------------------------------------------------------------
def build_agents() -> pd.DataFrame:
    names = [
        "Ananya Sen", "Rohit Banerjee", "Priya Das", "Sourav Mondal",
        "Ishita Ghosh", "Arjun Roy", "Sneha Paul", "Debashis Dutta",
        "Moumita Saha", "Rahul Chatterjee", "Tania Bose", "Kaushik Nandi",
    ]
    branches = list(BRANCHES.keys())
    rows = []
    for i, n in enumerate(names[:N_AGENTS], start=1):
        rows.append(
            {
                "agent_id": f"AG{i:02d}",
                "agent_name": n,
                "branch": branches[(i - 1) % len(branches)],
                # latent skill drives conversion differences between agents
                "tenure_months": int(rng.integers(3, 48)),
            }
        )
    agents = pd.DataFrame(rows)
    return agents


# ----------------------------------------------------------------------------
# Leads
# ----------------------------------------------------------------------------
def monthly_lead_volume() -> dict:
    """Lead volume with mild growth and seasonality (festive dip in Oct)."""
    months = pd.period_range(START, END, freq="M")
    base = 480
    vol = {}
    for i, m in enumerate(months):
        growth = 1 + 0.012 * i
        season = {10: 0.90, 11: 0.95, 12: 1.05, 3: 1.04}.get(m.month, 1.0)
        vol[m] = int(base * growth * season * rng.uniform(0.96, 1.04))
    return vol


def build_leads(agents: pd.DataFrame) -> pd.DataFrame:
    vols = monthly_lead_volume()
    frames = []
    for period, n in vols.items():
        optimised = period.start_time >= INTERVENTION_DATE
        ch_probs = [(v[1] if optimised else v[0]) for v in CHANNELS.values()]
        channels = weighted_choice(CHANNELS, n, probs=ch_probs)

        days_in_month = period.days_in_month
        day = rng.integers(0, days_in_month, size=n)
        # more leads on weekdays, working-hours skew
        hour = np.clip(rng.normal(14, 4.5, size=n), 7, 22).astype(int)
        minute = rng.integers(0, 60, size=n)
        created = (
            period.start_time
            + pd.to_timedelta(day, unit="D")
            + pd.to_timedelta(hour, unit="h")
            + pd.to_timedelta(minute, unit="m")
        )
        frames.append(pd.DataFrame({"created_at": created, "channel": channels, "optimised": optimised}))

    df = pd.concat(frames, ignore_index=True).sort_values("created_at").reset_index(drop=True)
    n = len(df)
    df["lead_id"] = [f"L{100000 + i}" for i in range(n)]

    df["service_line"] = weighted_choice(SERVICES, n)
    df["branch"] = weighted_choice(BRANCHES, n)
    df["age_group"] = weighted_choice(AGE_GROUPS, n)

    # Assign agent from the lead's branch
    agent_by_branch = agents.groupby("branch")["agent_id"].apply(list).to_dict()
    df["agent_id"] = [rng.choice(agent_by_branch[b]) for b in df["branch"]]
    skill = {a: rng.normal(0, 0.05) for a in agents["agent_id"]}
    df["_skill"] = df["agent_id"].map(skill)

    # ------------------------------------------------------------------
    # Stage 1 - first response time (minutes)
    # Baseline: median ~3h, heavy tail, worse after hours / weekends.
    # Optimised: SLA-driven, median ~20 min.
    # ------------------------------------------------------------------
    hour = df["created_at"].dt.hour
    weekend = df["created_at"].dt.dayofweek >= 5
    after_hours = (hour < 9) | (hour >= 19)

    med = np.where(df["optimised"], 20, 180).astype(float)
    med = med * np.where(after_hours, 2.2, 1.0) * np.where(weekend, 1.6, 1.0)
    sigma = np.where(df["optimised"], 0.75, 1.0)
    resp = rng.lognormal(mean=np.log(med), sigma=sigma)
    # instant channels respond faster (bots / click-to-chat templates)
    resp = np.where(df["channel"].eq("WhatsApp Click-to-Chat") & df["optimised"], resp * 0.35, resp)
    resp = np.where(df["channel"].eq("Walk-in Enquiry"), rng.uniform(1, 10, size=n), resp)
    df["first_response_minutes"] = np.clip(resp, 1, 4320).round(0).astype(int)

    # ------------------------------------------------------------------
    # Stage 2 - contacted (a two-way conversation actually happened)
    # Probability decays with response delay; extra follow-up attempts
    # in the optimised phase rescue some leads.
    # ------------------------------------------------------------------
    ch_contact = df["channel"].map({k: v[3] for k, v in CHANNELS.items()})
    decay = np.exp(-df["first_response_minutes"] / 900.0)  # ~15h time constant
    follow_ups = np.where(
        df["optimised"],
        rng.choice([1, 2, 3, 4], size=n, p=[0.15, 0.30, 0.35, 0.20]),
        rng.choice([0, 1, 2], size=n, p=[0.35, 0.45, 0.20]),
    )
    df["follow_up_attempts"] = follow_ups
    rescue = 1 - (0.78 ** follow_ups)  # each follow-up recovers some
    p_contact = ch_contact * (0.55 + 0.45 * decay)
    p_contact = p_contact + (1 - p_contact) * rescue * 0.30
    p_contact = np.clip(p_contact + df["_skill"], 0.05, 0.99)
    df["contacted"] = rng.random(n) < p_contact

    # ------------------------------------------------------------------
    # Stage 3 - appointment booked
    # ------------------------------------------------------------------
    ch_book = df["channel"].map({k: v[4] for k, v in CHANNELS.items()})
    svc_diff = df["service_line"].map({k: v[3] for k, v in SERVICES.items()})
    p_book = ch_book * 0.78 / svc_diff + df["_skill"] * 0.6
    p_book = p_book + np.where(df["optimised"], 0.0, 0.0)
    p_book = np.clip(p_book, 0.05, 0.9)
    df["appointment_booked"] = df["contacted"] & (rng.random(n) < p_book)

    # ------------------------------------------------------------------
    # Stage 4 - attended
    # Baseline: no reminders -> many no-shows. Optimised: WhatsApp/SMS reminders.
    # ------------------------------------------------------------------
    df["reminder_sent"] = df["appointment_booked"] & df["optimised"] & (rng.random(n) < 0.88)
    p_attend = np.where(df["reminder_sent"], 0.72, np.where(df["optimised"], 0.62, 0.60))
    p_attend = p_attend + df["_skill"] * 0.5
    df["appointment_attended"] = df["appointment_booked"] & (rng.random(n) < np.clip(p_attend, 0.2, 0.95))

    # ------------------------------------------------------------------
    # Stage 5 - converted (treatment started / package purchased)
    # ------------------------------------------------------------------
    intent = df["channel"].map({k: v[5] for k, v in CHANNELS.items()})
    p_conv = np.clip(0.50 * intent / svc_diff + df["_skill"] * 0.6, 0.15, 0.92)
    df["converted"] = df["appointment_attended"] & (rng.random(n) < p_conv)

    # ------------------------------------------------------------------
    # Timestamps for each stage
    # ------------------------------------------------------------------
    created = df["created_at"]
    df["first_contact_at"] = pd.NaT
    df.loc[df["contacted"], "first_contact_at"] = (
        created[df["contacted"]] + pd.to_timedelta(df.loc[df["contacted"], "first_response_minutes"], unit="m")
    )

    book_delay_days = rng.integers(0, 4, size=n)
    df["appointment_booked_at"] = pd.NaT
    m = df["appointment_booked"]
    df.loc[m, "appointment_booked_at"] = df.loc[m, "first_contact_at"] + pd.to_timedelta(book_delay_days[m], unit="D")

    appt_gap = rng.integers(1, 8, size=n)
    df["appointment_date"] = pd.NaT
    df.loc[m, "appointment_date"] = (df.loc[m, "appointment_booked_at"] + pd.to_timedelta(appt_gap[m], unit="D")).dt.normalize()

    conv_delay = rng.integers(0, 10, size=n)
    df["converted_at"] = pd.NaT
    c = df["converted"]
    df.loc[c, "converted_at"] = df.loc[c, "appointment_date"] + pd.to_timedelta(conv_delay[c], unit="D")

    # ------------------------------------------------------------------
    # Revenue (only converted leads)
    # ------------------------------------------------------------------
    mean_ticket = df["service_line"].map({k: v[1] for k, v in SERVICES.items()}).astype(float)
    sig = df["service_line"].map({k: v[2] for k, v in SERVICES.items()}).astype(float)
    ticket = rng.lognormal(mean=np.log(mean_ticket) - (sig ** 2) / 2, sigma=sig)
    df["revenue_inr"] = np.where(df["converted"], (ticket / 100).round() * 100, 0).astype(int)

    # ------------------------------------------------------------------
    # Lost reason + final stage reached
    # ------------------------------------------------------------------
    def stage(row):
        if row.converted:
            return "Converted"
        if row.appointment_attended:
            return "Attended - Not Converted"
        if row.appointment_booked:
            return "Booked - No-show"
        if row.contacted:
            return "Contacted - Not Booked"
        return "New - No Contact"

    df["final_stage"] = df.apply(stage, axis=1)

    def lost_reason(row):
        if row.converted:
            return ""
        key = {
            "New - No Contact": "No Response",
            "Contacted - Not Booked": "Not Booked",
            "Booked - No-show": "No-show",
            "Attended - Not Converted": "Not Converted",
        }[row.final_stage]
        opts = LOST_REASON_BY_STAGE[key]
        return rng.choice(opts)

    df["lost_reason"] = df.apply(lost_reason, axis=1)

    df["phase"] = np.where(df["optimised"], "Optimised (Jul-Dec)", "Baseline (Jan-Jun)")

    # tidy
    df["created_date"] = df["created_at"].dt.normalize()
    cols = [
        "lead_id", "created_at", "created_date", "channel", "service_line", "branch", "age_group",
        "agent_id", "first_response_minutes", "follow_up_attempts", "contacted", "first_contact_at",
        "appointment_booked", "appointment_booked_at", "appointment_date", "reminder_sent",
        "appointment_attended", "converted", "converted_at", "revenue_inr",
        "final_stage", "lost_reason", "phase",
    ]
    df = df[cols]
    for b in ["contacted", "appointment_booked", "reminder_sent", "appointment_attended", "converted"]:
        df[b] = df[b].astype(int)
    return df


# ----------------------------------------------------------------------------
# Channel spend (monthly)
# ----------------------------------------------------------------------------
def build_spend(leads: pd.DataFrame) -> pd.DataFrame:
    tmp = leads.copy()
    tmp["month"] = tmp["created_at"].dt.to_period("M").dt.to_timestamp()
    g = tmp.groupby(["month", "channel"]).size().reset_index(name="leads")
    cpl = {k: v[2] for k, v in CHANNELS.items()}
    g["marketing_spend_inr"] = (
        g["leads"] * g["channel"].map(cpl) * rng.uniform(0.92, 1.12, size=len(g))
    ).round(-1).astype(int)
    return g[["month", "channel", "marketing_spend_inr"]]


def build_dim_date() -> pd.DataFrame:
    d = pd.DataFrame({"date": pd.date_range(START, END, freq="D")})
    d["year"] = d["date"].dt.year
    d["month_num"] = d["date"].dt.month
    d["month_name"] = d["date"].dt.strftime("%b")
    d["month_start"] = d["date"].dt.to_period("M").dt.to_timestamp()
    d["quarter"] = "Q" + d["date"].dt.quarter.astype(str)
    d["week_num"] = d["date"].dt.isocalendar().week.astype(int)
    d["day_name"] = d["date"].dt.day_name()
    d["is_weekend"] = (d["date"].dt.dayofweek >= 5).astype(int)
    d["phase"] = np.where(d["date"] >= INTERVENTION_DATE, "Optimised (Jul-Dec)", "Baseline (Jan-Jun)")
    return d


def main():
    agents = build_agents()
    leads = build_leads(agents)
    spend = build_spend(leads)
    dim_date = build_dim_date()

    leads.to_csv(OUT / "leads.csv", index=False)
    agents.to_csv(OUT / "agents.csv", index=False)
    spend.to_csv(OUT / "channel_spend.csv", index=False)
    dim_date.to_csv(OUT / "dim_date.csv", index=False)

    base = leads[leads["phase"].str.startswith("Baseline")]
    opt = leads[leads["phase"].str.startswith("Optimised")]
    print(f"Leads: {len(leads):,}")
    print(f"Baseline conversion : {base['converted'].mean():.2%}  (n={len(base):,})")
    print(f"Optimised conversion: {opt['converted'].mean():.2%}  (n={len(opt):,})")
    print(f"Relative uplift     : {opt['converted'].mean() / base['converted'].mean() - 1:.1%}")


if __name__ == "__main__":
    main()
