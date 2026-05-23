---
name: concept_explainer
description: Explain any concept at a chosen level — from "I'm 12 and curious" to "graduate seminar" — with the right pace, analogies, examples, and depth. Use for onboarding, executive briefings, technical deep-dives, customer explanations, classroom teaching. Different from [[write-summary]] (compression) — this is constructive teaching.
---

# explain-concept

Teach a concept at a calibrated level. Pick the right depth, pace, analogies, and examples for the audience. Different from translating jargon ([[translate-jargon]]) — this skill builds understanding from the ground up.

## When to use

Invoke this skill when:
- The user asks "explain X to me" / "I'm trying to understand Y"
- A new joiner needs background on a domain concept
- An executive needs a primer before a strategic conversation
- A customer needs help understanding a technical capability
- Cross-functional partners need a common mental model

For step-by-step walkthrough of a specific document use [[explain-document]]; for training course material use [[train-content]].

## Inputs

- **concept** (required): what to explain
- **audience_level** (required): `child`, `general`, `informed_adult`, `professional_other_field`, `professional_same_field`, `expert` — or specify domain background
- **time_budget** (optional): 2 min / 10 min / 30 min / 1 hour read or talk
- **purpose** (optional): general curiosity / decision support / pre-meeting briefing / classroom / customer call
- **analogies** (optional): prefer / avoid certain analogies (e.g. "no sports analogies")
- **prior_knowledge** (optional): what the learner already knows / has read
- **stop_when** (optional): "when they could explain it back" / "when they can make a decision about X"
- **output_format** (optional): `markdown` (default), `script` (talk-track), `slides`, `dialogue`

## Levels of explanation

| Level | Approximate analog | Tools |
|---|---|---|
| Child / general | "Explain Like I'm 5" | Concrete examples, no jargon, simple analogies, vivid imagery |
| General adult | Magazine science article | Light technical, defined terms inline, real-world examples |
| Professional outside field | Briefing for an executive | Frame in their domain, use familiar terms, reduce jargon density |
| Professional in field | Conference talk | Domain vocabulary OK, focus on novel aspects, faster pace |
| Expert / specialist | Academic seminar | Full technical, focus on novel claims, depth on edge cases |

## Workflow

1. **Confirm level + purpose** — same concept explained 5 different ways for 5 audiences
2. **Identify what they already know** — anchor new ideas to existing ones
3. **Decide what NOT to cover** — every level has detail it can omit; over-explanation kills understanding
4. **Pick the spine** — 1–3 key ideas at the chosen level. If listener leaves with just these, the explanation worked.
5. **Choose analogies carefully**
   - Map concretely to the new concept; flag where the analogy breaks
   - Use one analogy and stick with it; switching analogies confuses
   - For experts: skip analogies; they often distort more than clarify at depth
6. **Use concrete examples**
   - Multiple, varied examples beat one
   - Edge cases reveal the shape of the concept
   - Real examples beat invented ones
7. **Pace based on time budget**
   - Short: spine only, one example
   - Medium: spine + 2–3 examples + one common confusion
   - Long: spine + examples + edge cases + history / why it matters + connection to adjacent concepts
8. **Active understanding checks**
   - "Can you think of a case where this would matter?"
   - "What would happen if X varied?"
   - Pose, then answer, or invite the learner
9. **Common-confusion preemption**
   - For most concepts, there's a well-known misunderstanding; address it explicitly
   - "It's tempting to think X, but actually Y, because Z"
10. **End with so-what**
    - Why does this matter / what does it let them do / how does this connect to what they care about

## Patterns

**Concrete-first**
- Don't lead with the abstract definition; lead with a concrete instance, then generalize

**Why-it-exists**
- Many concepts make sense only against the problem they solve; start there

**Compare to known**
- Most concepts are differentiated against a known nearby concept (compiled vs interpreted; debt vs equity; supervised vs unsupervised)

**Three-pass**
- First pass: spine only (≤90 seconds worth)
- Second pass: same spine with one example
- Third pass: full with edge cases and "but also..."

**Steel-manned mental model**
- Articulate the strongest version of what they probably already believe; then show where it falls short and the concept fills the gap

## Output contract

```json
{
  "concept": "Eventual consistency",
  "level": "Professional outside field (PM at SaaS company)",
  "time_budget": "10 minute read",
  "spine": [
    "In a distributed system, when you write data to one node, it takes time for that change to propagate to other nodes",
    "Eventual consistency = the system guarantees all nodes will see the same data eventually, but not immediately",
    "Trade-off: faster writes / higher availability, but reads might briefly return stale data"
  ],
  "explanation": "...full markdown explanation...",
  "analogies_used": [
    {"analogy": "A team Slack channel where some members briefly see different versions of a pinned message", "limit": "Breaks down when explaining quorum reads — Slack doesn't have that mechanic"}
  ],
  "examples": [
    "DNS: changes propagate over hours, you might still hit the old IP",
    "DynamoDB default reads: occasionally returns recent-but-not-newest value",
    "When two team members edit a Notion page in parallel, both versions exist briefly"
  ],
  "common_confusions_addressed": [
    "Eventual consistency does NOT mean data is lost — it means the timing of synchronization isn't instant"
  ],
  "so_what": "When you're choosing a database or designing an API, eventual consistency is a deliberate trade-off you make to gain availability and performance. Knowing when to choose it (vs strong consistency) is a key engineering decision your team will face.",
  "next_concepts": ["Strong consistency", "CAP theorem", "Quorum reads/writes"]
}
```

## Edge cases & failure modes

- **Wrong level diagnosed** — over-explaining bores experts; under-explaining alienates novices; iterate based on response
- **Analogies that distort** — every analogy has a limit; flag it
- **Jargon defined too late** — define on first use, not after multiple uses
- **Too many concepts at once** — three rule: max three new ideas per explanation
- **No "why this matters"** — without the so-what, the listener forgets
- **Showing all the nuance** — sometimes you need to lie a little ("first approximation: X; the real story has subtleties we'll get to")
- **Cultural-context analogies** — sports / pop-culture analogies don't translate across cultures
- **AI-fluent listener** — they pattern-match to surface; check that they actually understand by asking
- **Disrespecting the listener** — talking down; assume intelligence + unfamiliarity, not stupidity
- **Skipping the prerequisite** — concept B requires concept A; teach A first or anchor to it
- **Real example unavailable due to confidentiality** — use anonymized or generic equivalents
- **Concept is contested** — represent multiple valid framings; don't pretend consensus where there isn't

## Disclaimers

- Explanations are calibrated; the listener's questions reveal whether the level is right
- Multiple valid explanations exist; pick one and commit
- For high-stakes domain content (medical, legal, financial), recommend SME review

## Related skills

- [[translate-jargon]] — when terminology is the barrier, not concept depth
- [[explain-document]] — walking through a specific document
- [[train-content]] — for full curriculum
- [[quiz-generate]] — to check learner understanding
- [[write-summary]] — for the compressed reference version after the explanation
