---
name: training_content_generator
description: Generate training content from source material — curriculum design, lesson modules, exercises, instructor notes, learner handbook. Use for onboarding programs, product training, compliance training, sales enablement, internal upskilling. Output is ready to deliver or to hand to an instructional designer for polish.
---

# train-content

Turn source material (docs, recordings, SME interviews, existing decks) into structured training content: learning objectives, modules, exercises, assessments, and instructor + learner-facing materials. Designed for adult learners in a work context.

## When to use

Invoke this skill when:
- A new product / process / regulation needs a training program
- Onboarding material needs to be built or refreshed
- Compliance training needs to be designed
- Sales enablement curriculum is needed
- A subject expert's knowledge needs to be transferred to a team at scale
- A workshop / certification program needs design

## Inputs

- **topic** (required): subject of training
- **audience** (required): who will be trained (new hires, sales reps, engineers, etc.) + their starting level
- **learning_outcomes** (required): what learners should be able to do after
- **source_material** (required): docs, decks, recordings, SME notes; route via [[read-*]] skills
- **delivery_format** (required): self-paced / live cohort / hybrid / async video / lunch-and-learn
- **time_budget** (required): total contact hours; module length
- **assessment_required** (optional): yes / no
- **certification** (optional): does completion confer a certification?
- **output_format** (optional): `markdown` (default), `scorm`, `pptx` (instructor deck + learner handbook), `lms_export`

## Standard structure

### Curriculum level
1. **Course charter** — objective, audience, prerequisites, learning outcomes (measurable), duration
2. **Module map** — sequenced modules with one-line description each
3. **Assessment plan** — how learners demonstrate competence
4. **Instructor guide** — for live / blended delivery
5. **Learner handbook** — for self-paced reinforcement
6. **Job aids** — quick-reference materials post-training

### Module level (per module)
1. Learning objectives (measurable, e.g. "After this module, learners will be able to identify…")
2. Why-this-matters anchor
3. Content (concepts → demonstration → practice → reflection)
4. Activities / exercises
5. Knowledge check
6. Instructor notes (time, common questions, dos/don'ts)
7. Learner takeaways

## Design principles (adult learning)

- **Relevance first** — connect to learner's actual work
- **Active over passive** — exercises, scenarios, role-play beat lectures
- **Short modules** — 10–25 minute chunks; brain fatigues
- **Spaced repetition** — touch concepts multiple times across the course
- **Scenario-based** — anchor in realistic situations rather than abstract definitions
- **Failure-safe practice** — let learners try and recover, not just consume
- **Differentiation** — multiple paths through for varying levels
- **Application** — explicit "now try this in your work" hand-off
- **Reflection** — explicit time for learners to internalize

## Workflow

1. **Analyze the audience**
   - Starting level (novice, intermediate, advanced)
   - Existing mental models (and where wrong)
   - Time available (busy adults — protect their time)
   - Motivation (mandatory vs voluntary affects engagement design)

2. **Define learning outcomes**
   - Use Bloom's taxonomy verbs (identify, apply, analyze, evaluate, create)
   - Measurable: "Learner will be able to X" — not "Learner will understand X"
   - 3–7 outcomes per course max

3. **Sequence modules**
   - Foundational concepts first
   - Build dependencies in order
   - Mix theory and application early

4. **Per module, design content**
   - Hook / why-it-matters (1–2 min)
   - Concept introduction (with anchor to prior knowledge)
   - Worked example / demonstration
   - Guided practice
   - Independent practice / scenario
   - Knowledge check
   - Reflection / application planning

5. **Build assessments**
   - Formative (during): quick checks within modules
   - Summative (end): final assessment that maps to objectives
   - Use realistic scenarios > trivia
   - Pair with [[quiz-generate]] for question banks

6. **Instructor guide** (for live delivery)
   - Per module: timing, key teaching points, anticipated questions, "watch for" learner misconceptions
   - Energy / pace guidance
   - Slide-by-slide talk-track if applicable

7. **Learner materials**
   - Handbook with summarized content, references, exercises
   - Job aids: one-pagers, checklists, decision trees
   - Glossary

8. **Accessibility**
   - Closed captions for video
   - Alt-text for visuals
   - Reading level appropriate
   - Color-blind-friendly visuals

9. **Pilot and iterate** — first cohort is data; collect feedback, refine

## Example module (illustrative)

```
MODULE 3: Spotting phishing attempts (15 min)

Learning objective: Learner will identify common phishing indicators in real-world email examples.

WHY THIS MATTERS
Last quarter, 4 of 6 successful security incidents originated in phishing. You are our first line of defense.

CONCEPT (3 min)
Phishing emails exploit urgency, authority, and emotion to bypass careful judgment. Common indicators:
- Mismatched sender / display name
- Urgency framing ("immediate action required")
- Unexpected attachments or links
- Requests for credentials or financial info
- Subtle domain misspellings

DEMONSTRATION (3 min)
[Show two real emails — one legitimate, one phishing. Walk through what to notice.]

PRACTICE (5 min)
[Activity: 5 example emails — learner classifies and explains. Discussion follows.]

KNOWLEDGE CHECK (2 min)
[3 quick questions]

WHAT TO DO IF YOU SPOT ONE
Forward to security@. Do not click, do not reply, do not delete.

REFLECTION (2 min)
Have you received what you now think might have been phishing in the last 6 months? What gave it away (in hindsight)?
```

## Output contract

```json
{
  "course": {
    "title": "Security awareness — 2026 refresh",
    "audience": "All employees",
    "delivery": "self-paced LMS + quarterly refresh",
    "total_time_min": 45,
    "outcomes": [
      "Identify common phishing indicators",
      "Apply password / MFA policy correctly",
      "Recognize when to escalate to security team",
      "Know what to do during an incident"
    ]
  },
  "modules": [
    {
      "id": "M1",
      "title": "Why this matters",
      "duration_min": 5,
      "objectives": ["Articulate the personal and company impact of a security incident"],
      "content_outline": [...],
      "activities": [...],
      "knowledge_check": [...]
    }
  ],
  "assessments": {
    "formative": [...],
    "summative": {"format": "scenario-based quiz", "passing_threshold": 0.8}
  },
  "instructor_guide_path": "...",
  "learner_handbook_path": "...",
  "job_aids": [
    {"title": "Phishing one-pager", "purpose": "Desk reference for quick lookup"}
  ],
  "accessibility": {"captions": true, "alt_text": true, "reading_level_grade": 9},
  "pilot_plan": "First cohort N=30; collect post-course survey + retention check at 30/60 days",
  "warnings": ["Compliance training: confirm regulatory minimums met before launch"]
}
```

## Edge cases & failure modes

- **Mandatory compliance training** — has specific content minimums per regulator; verify
- **Overly long courses** — adult learners disengage; chunk and space
- **Death by PowerPoint** — content-dense slides don't teach; redesign for activity
- **No application step** — training that doesn't connect to actual work is forgotten
- **Wrong starting level** — pre-assessment helps; otherwise risk over- or under-teaching
- **One-shot vs reinforcement** — single training rarely sticks; build refresher cadence
- **Sensitive content** (harassment training, etc.) — coordinate with HR and counsel; trauma-informed design
- **Cross-cultural delivery** — examples and references should resonate across regions
- **Translation / localization** — translate content + adapt cultural references
- **LMS technical constraints** — file size, format, interactivity limits
- **Accessibility gaps** — captioning + alt-text + reading level + color contrast non-negotiable
- **Subject-matter expert availability** — SME interviews are bottleneck; capture once, build many uses
- **Stale content** — schedule refresh; sunset outdated material

## Disclaimers

- Compliance training should be reviewed by qualified counsel for regulatory adequacy
- Effectiveness data (completion ≠ competence) requires post-training assessment
- Course design here is a starting point; instructional designers add real value

## Related skills

- [[explain-concept]] — for building concept teaching within modules
- [[quiz-generate]] — for assessment generation
- [[plan-onboarding]] — when training is part of onboarding
- [[read-pdf]] / [[read-docx]] / [[read-audio]] / [[read-video]] — to ingest source material
- [[write-presentation]] — for instructor decks
- [[write-summary]] — for job aids and one-pagers
