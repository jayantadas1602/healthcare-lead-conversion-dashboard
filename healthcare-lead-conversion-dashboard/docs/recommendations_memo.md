# Recommendations Memo: Improving Patient Lead Conversion

**To:** Clinic group leadership & marketing head
**From:** Business Analysis
**Scope:** 6,105 patient enquiries, Jan-Dec 2025, four branches, five service lines
**Data note:** The dataset is **synthetic** (see README). Figures illustrate the method and the reasoning, not a real client's results.

---

## 1. Executive summary

Lead-to-conversion rose from **8.3% to 11.8%** (+3.4 percentage points, **+41% relative**) after the Jul 2025 process changes (statistically significant: z = 4.47, p < 0.001).

| | Baseline (Jan-Jun) | Optimised (Jul-Dec) | Change |
|---|---|---|---|
| Leads | 2,999 | 3,106 | |
| Converted patients | 250 | 366 | +116 |
| **Lead-to-conversion** | **8.3%** | **11.8%** | **+3.4 pp** |
| Median first response | 228 min | 24 min | −89% |
| Revenue | ₹50.3 L | ₹83.3 L | +₹33.0 L |

**Honest attribution.** Not all of the uplift is process. The channel mix also shifted toward higher-converting sources (more referral, website and WhatsApp; less Facebook/Instagram). Re-weighting baseline channel rates to the new mix shows:

- ~**22%** of the uplift (0.75 pp) is **channel-mix effect**
- ~**78%** (2.70 pp) is **process effect**: faster response, structured follow-ups, appointment reminders
- Process effect alone ≈ **+30% relative** conversion improvement

Revenue also grew because of volume and treatment mix, so we use conversion rate, not revenue, as the headline success metric.

---

## 2. What changed, stage by stage

| Funnel step | Baseline | Optimised | Δ |
|---|---|---|---|
| Lead → Contacted | 72.5% | 86.8% | **+14.3 pp** |
| Contacted → Appointment booked | 32.0% | 35.4% | +3.4 pp |
| Booked → Attended (show rate) | 60.5% | 73.1% | **+12.5 pp** |
| Attended → Converted (close rate) | 59.2% | 52.4% | −6.8 pp |

**Reading it:**
- The two big wins are at the **top** (reaching the lead) and **middle** (getting booked patients to show up).
- **Close rate fell.** More marginal patients now reach the consultation (reminders and faster follow-up bring in people who would previously have dropped out). This is expected, but it signals the next problem: consultation-stage conversion needs attention.
- The **largest remaining leak is booking**: two in three contacted leads still don't book.

### Evidence behind each lever

| Lever | Evidence in the data |
|---|---|
| **Speed-to-lead** | Contact rate is **92%** when the first response is under 5 min, falling steadily to **60%** at 8-24 h and **52%** beyond 24 h. |
| **After-hours gap** | In the baseline, after-hours enquiries waited a median of **441 min** vs 186 min in business hours. After the SLA, both are under 40 min. |
| **Follow-up cadence** | Contact rate rises from **70.5%** with no follow-up to **~87%** with 3-4 attempts, with diminishing returns after 3. |
| **Appointment reminders** | Show rate **60.5% without a reminder vs 74.8% with one** (+14 pp). |
| **Lost-lead mix** | "Unreachable / wrong number" fell from **30%** to **15%** of all lost leads. |

---

## 3. Channel economics

| Channel | Leads | Conversion | Cost / lead | **Cost / converted patient** | Share of spend |
|---|---|---|---|---|---|
| Referral | 570 | **20.4%** | ₹61 | **₹302** | 3.5% |
| Website Organic | 920 | 12.4% | ₹42 | ₹335 | 3.8% |
| WhatsApp Click-to-Chat | 706 | 11.5% | ₹93 | ₹807 | 6.5% |
| Google Ads | 1,496 | 11.4% | ₹316 | ₹2,766 | 47.0% |
| Practo / Justdial | 949 | 7.1% | ₹152 | ₹2,157 | 14.4% |
| Facebook / Instagram | 1,259 | **3.5%** | ₹199 | **₹5,686** | 24.9% |
| Walk-in enquiry | 205 | 11.2% | n/a | n/a | n/a |

- **Facebook/Instagram absorbs ~25% of paid spend and produces ~7% of converted patients**, at roughly 19× the cost per patient of referrals.
- **Google Ads takes 47% of spend** for ~28% of conversions: it works, but it is the most expensive volume source.
- Referral, website and WhatsApp are cheap and convert well but are under-invested.

---

## 4. Service line & team

- **Orthopaedics** is 17.5% of leads but **53% of revenue** (16.1% conversion; highest ticket). Dermatology and Health Checkup together bring ~10% of revenue from 38% of leads.
- **Agent conversion ranges from 5.7% to 14.9%.** The top four agents average ~14%; the bottom four ~7%. Part of this gap is chance (small samples), but it is large enough to justify call-review and script-sharing.
- **Branch differences are small** (9.7%-10.7%) and not actionable on their own.

---

## 5. Recommendations (prioritised)

| # | Action | Why | Expected effect* | Effort |
|---|---|---|---|---|
| 1 | **Fix the booking step**: standardise the call script, offer 2-3 slot choices on the first call, send a WhatsApp booking link | Booking is the biggest leak (35%). Raising it to 45% would lift overall conversion from 11.8% to ~**15.0%** (all else equal) | High | Medium |
| 2 | **Keep the 30-minute response SLA, and make it 24×7** with a WhatsApp auto-reply plus an on-call rota | Contact rate collapses as delay grows | Protects the gains | Low |
| 3 | **Extend reminders**: 24-hour and 2-hour WhatsApp reminders, one-tap reschedule | Pushing show rate from 73% to 80% adds ~**+1.1 pp** conversion | Medium | Low |
| 4 | **Reallocate budget**: cut Facebook/Instagram spend by ~half and **test** moving it to WhatsApp click-to-chat, Google (high-value service lines only), and a patient-referral incentive | See section 3. Cost per patient on FB/IG is ~7× that of WhatsApp | High | Low-Medium |
| 5 | **Prioritise Orthopaedics and Eye Care leads** for fastest callback | 53% and 19% of revenue respectively | Medium | Low |
| 6 | **Coach to the top agents' calls**; add agent conversion to a weekly scorecard | Wide, persistent agent gap | Medium | Medium |
| 7 | **Run a Monday re-engagement list** (contacted, not booked, 7+ days idle) | Query provided in `sql/funnel_queries.sql` (Q9) | Low-Medium | Low |
| 8 | **Investigate the falling close rate**: consultation quality, pricing transparency, second-opinion handling | Close rate fell 6.8 pp; "price concern" is now the top lost reason (19.5% of lost leads) | Medium | Medium |

\* Directional estimates from the model in this dataset, **not guarantees**. Pushing contact rate from 86.8% to 90% alone adds only ~0.4 pp, so effort is better spent on booking and show rate.

**Budget reallocation caveat.** At current cost per patient, ₹1.25 L of Facebook/Instagram spend buys ~22 patients; the same money at WhatsApp's cost per patient would nominally buy ~155. That is an upper bound only, because cheap channels rarely scale linearly. Run it as a **4-6 week controlled test**, shifting spend in steps of 20-25% and watching cost per converted patient.

---

## 6. Measurement plan

| KPI | Current | Target (next 2 quarters) |
|---|---|---|
| Lead-to-conversion | 11.8% | 14% |
| % of leads responded to within 30 min | track | ≥ 90% |
| Booking rate (contacted → booked) | 35.4% | 45% |
| Show rate | 73.1% | 80% |
| Cost per converted patient (paid) | track | −20% |

**Review rhythm:** weekly funnel review (ops), monthly channel review (marketing), quarterly agent coaching cycle.

---

## 7. Limitations & next steps

- **Synthetic data**: effect sizes are modelled, so the *method* is what transfers to a real client.
- **Before/after design**: not a randomised test, so seasonality and other changes could contribute. A/B testing the next change (e.g. reminder timing) would give cleaner evidence.
- **Right-censored cohorts**: Nov-Dec leads had less time to convert.
- **Lead quality is not directly observed** (no clinical-need data); channel differences partly reflect intent.
- **Next steps:** add patient lifetime value (repeat visits), cancellation reasons, and call-recording tags to explain the booking drop-off.
