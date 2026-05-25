---
name: travel_planner
description: Itineraries with logistics — flights, ground transport, hotels, meetings, meals, visa/insurance, expense codes. Use for business travel (single trip or multi-city), customer-visit tours, conference attendance, and executive travel. Produces a per-day plan with backups and policy compliance.
---

# plan-travel

Build a complete travel itinerary tying flights, hotels, ground transport, meeting schedule, and expense / visa / insurance logistics into a single coherent plan. Handles single-trip and multi-city; sensitive to travel policy and risk.

## When to use

Invoke this skill when:
- A business trip needs end-to-end planning
- A multi-city customer-visit tour needs sequencing
- Conference attendance + customer dinners need calendar integration
- Executive travel needs concierge-grade planning (security, lounges, alternates)

## Inputs

- **traveler(s)** (required): names, roles, loyalty programs (optional), seating/dietary preferences, passport country
- **purpose** (required): meeting type, customer name, conference, etc.
- **dates** (required): start, end, flexibility
- **legs** (required): cities + dates per leg
- **time_zones** (handled automatically)
- **policy** (optional): company travel policy — cabin class, hotel star rating, ground transport rules, per-diem
- **budget** (optional): hard cap or flexibility
- **preferences** (optional): airline / hotel loyalty, seat choice, dietary
- **must_attend** (required): fixed meetings, conferences, time-locked items
- **risk_signals** (optional): destination geopolitics, health/security advisories
- **output_format** (optional): `markdown` (default), calendar invites (`.ics`), printable card, json

## Standard structure

```
Trip: <name>  ·  <traveler>  ·  <total days>
Purpose: <one line>

KEY DATES
- <date>: <city> — <main item>
- ...

DOCUMENTS
- Passport: <expiry>
- Visa: <required? status?>
- Insurance: <policy #>
- Vaccinations: <required>

DAY 1 · <Date> · <Origin> → <City A>
06:00  Depart home for airport (Uber)
07:30  Flight XX123 origin → A · Seat 2A · TZ:...
14:20  Arrive A · Immigration · ~30min
15:30  Hotel check-in: <name>, <conf #>
18:00  Dinner with <person>, <restaurant>
21:00  Free

DAY 2 · <Date> · <City A>
08:00  Breakfast at hotel
09:30  Customer meeting <name>, <address> — 60 min
...

[per day...]

LOGISTICS
- Flight confirmations
- Hotel confirmations
- Ground transport (pre-booked / on-demand policy)
- Meal reservations
- Loyalty numbers
- Lounges available

CONTINGENCIES
- Alternate flights if delay >2h
- Backup hotel (if primary issue)
- Emergency contacts (local, traveler's emergency contact)

EXPENSES
- Cost code / approver
- Per-diem (if applicable)
- Receipt policy

LOCAL
- Currency: rate snapshot · ATM at airport
- SIM / eSIM
- Language: key phrases / translation app
- Power adapter type
- Time zone differences (jet lag plan)
```

## Workflow

1. **Confirm purpose & priorities** — what must happen on this trip? Which meetings are anchors?
2. **Sequence cities optimally** — minimize backtracking; consider connection feasibility
3. **Build the meeting calendar first** — anchor meetings to local times in destination TZ
4. **Layer flights**
   - Outbound: arrive ≥4h before first meeting (allow for delays/jet lag)
   - Inbound: depart with buffer after last commitment
   - For long-haul: arrive day before high-stakes meetings
   - Prefer direct over connection where price/time allow
   - Note loyalty programs for status/upgrade chances
5. **Hotels**
   - Proximity to most meetings; rideshare ETA
   - Policy compliance (star rating, max nightly rate)
   - Loyalty match
   - Walkable to dinners (preferred)
6. **Ground transport**
   - Airport ↔ hotel (pre-book if late-night arrival)
   - Hotel ↔ meetings (rideshare; black-car for executive)
   - For multi-meeting days, book ahead
7. **Meals & dinners**
   - Customer dinners booked 1–2 weeks ahead in popular cities
   - Reservations with backup options
   - Dietary disclosures sent to restaurant in advance
8. **Logistics**
   - Passport ≥6 months validity
   - Visa requirements (eTA, ESTA, EU ETIAS, visa-on-arrival, full visa)
   - Travel insurance
   - Vaccinations / health requirements
   - eSIM or roaming
   - Power adapter
9. **Risk pass**
   - Travel advisory level (gov.uk / state.gov / DFAT) for destination
   - Health alerts (CDC / WHO)
   - Weather / strikes / events
   - For high-risk destinations: security escort, briefings, check-in cadence
10. **Backup planning**
    - Alternate flights if major delay
    - Backup hotel
    - Emergency contacts (local fixer, embassy, company travel desk, family)
11. **Calendar integration** — emit `.ics` for each block including flight, meeting, dinner; share with traveler + EA
12. **Pre-trip checklist** — issued 1 week before; updated 24h before

## Special cases

| Case | Considerations |
|---|---|
| Multi-time-zone | Jet-lag plan; light exposure / sleep schedule; reduced first-day commitments |
| Customer-visit tour | Tight sequencing; transport reliability; gift / token by region |
| Conference travel | Hotel block; conference shuttle; networking events; carry-on for swag |
| Executive | Black-car; lounge access; airport meet-and-greet; security where needed |
| International | Visa, customs (laptop / samples), tax (some countries), entry compliance |
| High-risk destination | Security briefing; PMC where appropriate; check-in cadence; alternate exit plan |
| Disability / mobility | Pre-arrange accessibility at airport, hotel, venues |
| Dietary / medical | Pre-disclose; carry meds in original packaging; doctor letter for controlled meds |
| Pregnancy / family | Stage-appropriate flights; insurance check |
| Pet travel | Outside business scope but flag if mentioned |

## Output contract

```json
{
  "trip": {"name": "...", "traveler": "...", "purpose": "...", "start": "2026-06-10", "end": "2026-06-14"},
  "legs": [
    {"day": 1, "date": "2026-06-10", "city": "London", "items": [...]}
  ],
  "flights": [
    {"leg": "SFO→LHR", "carrier": "BA", "flight": "BA286", "depart": "2026-06-09T18:55-07:00", "arrive": "2026-06-10T12:55+01:00", "seat": "5A", "pnr": "...", "loyalty": "BA Executive Club Gold"}
  ],
  "hotels": [
    {"city": "London", "name": "...", "checkin": "2026-06-10", "checkout": "2026-06-12", "confirmation": "...", "nightly_rate_local": 380, "currency": "GBP"}
  ],
  "ground_transport": [...],
  "meetings": [...],
  "meals": [...],
  "documents_required": ["Passport (valid through 2027-03)", "UK eTA not required (US passport)", "Travel insurance policy ABC-123"],
  "policy_compliance": {"cabin_class": "Premium economy (policy: economy for <6h, business for >6h international)", "compliant": true},
  "budget_usd": {"flights": 3800, "hotel": 2300, "ground": 600, "meals_est": 800, "total_est": 7500},
  "risk_level": "Low",
  "contingencies": [...],
  "calendar_ics_path": "trip.ics",
  "checklist_preflight": ["Confirm meetings T-3d", "Print itinerary backup", "Notify bank of travel"]
}
```

## Edge cases & failure modes

- **Tight connections** — minimum legal connection time + airport-specific buffer
- **Weather/strike-prone hubs** — build buffer days
- **Visa surprises** — eTA / ESTA / ETIAS rules change; check current
- **Document expiry** — passport ≥6 months validity required for many destinations
- **Vaccination requirements** — Yellow Fever certificate for some routes
- **Lost luggage risk** — carry meds, charger, laptop in carry-on; one change of clothes
- **Time zone meeting math** — confirm meeting time in BOTH zones in invites
- **High-risk destination** — coordinate with security; consider postponing if advisory rises
- **Lone traveler safety** — sharing itinerary with company travel desk; check-in cadence
- **Pregnant traveler / medical concerns** — confirm fitness to fly; coordinate with health team
- **Bleisure (business + leisure)** — separate billing; confirm policy allows
- **Cross-border data** — laptop with sensitive data: confirm travel data policy
- **Sanctioned destinations** — refuse if user is on a sanctions-restricted destination
- **Pet, family, dependents** — outside business travel scope; refer

## Disclaimers

- Itineraries are point-in-time; flights and conditions change — confirm 24h before
- Visa / health requirements change; verify with official source
- Travel policy compliance is the traveler's responsibility; this is advisory

## Related skills

- [[plan-meeting]] — for the meetings themselves
- [[plan-event]] — for traveling-to-event planning
- [[write-email]] — for confirmation comms to hosts
- [[communicate-status]] — for executive travel updates
- [[create-ticket]] — to file travel approvals where required
