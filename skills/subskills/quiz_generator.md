---
name: quiz_generator
description: Generate assessments from learning material — multiple choice, true/false, short answer, scenario-based, free-response. Calibrated to learning objectives and difficulty levels. Use for training validation, certification exams, knowledge checks, hiring assessments, study aids. Outputs question bank + answer key + rubric.
---

# quiz-generate

Build assessments that actually measure learning rather than just trivia. Match question type to learning objective; calibrate difficulty; include distractors that reveal misunderstanding; provide answer keys with rationale.

## When to use

Invoke this skill when:
- Training material needs an assessment for completion / certification
- A knowledge check / pre-test is needed
- Hiring screens need technical or domain questions
- A study aid for learners is needed
- An LMS course needs question banks
- A certification exam pool needs to be built

## Inputs

- **source** (required): training material, document, curriculum — what the assessment covers
- **learning_objectives** (required): what learners should be able to do
- **question_count** (required): total questions
- **types** (optional): mix of MCQ / true-false / short-answer / scenario / free-response (default = mix)
- **difficulty** (optional): mix of easy / medium / hard
- **bloom_levels** (optional): per Bloom's taxonomy — remember / understand / apply / analyze / evaluate / create
- **stakes** (optional): low (knowledge check) / medium (course pass) / high (certification, hiring)
- **time_per_question** (optional): drives complexity calibration
- **output_format** (optional): `markdown` (default), `csv` / `xlsx` for LMS import, `qti`, `json`

## Question type playbook

| Type | When to use | Pros | Cons |
|---|---|---|---|
| Multiple choice (MCQ) | Wide content coverage; auto-grading | Scalable | Guessable; hard to test reasoning |
| Multi-select | When multiple right answers exist | More discrimination than MCQ | Harder to write distractors |
| True/false | Quick check; rarely best choice | Fast | Often trivial; high guess rate |
| Short answer | Specific term / value recall | Targeted | Manual grading; ambiguous responses |
| Fill-in-the-blank | Vocabulary / specific facts | Recall focus | Limited domain |
| Matching | Relationships, sets | Visual | Limited scope |
| Ordering / sequencing | Procedural understanding | Process check | Limited concepts |
| Scenario-based | Application of judgment | Realistic; high validity | Time per question; design effort |
| Case-study free response | Higher-order thinking | Deep assessment | Expensive to grade |
| Code / artifact submission | Technical roles | Realistic skill | Effort and grading time |

## Workflow

1. **Map objectives to Bloom levels**
   - Remember (define, list) → MCQ, fill-in-blank
   - Understand (explain, summarize) → short answer, MCQ
   - Apply (use, demonstrate) → scenario-based, code submission
   - Analyze (compare, differentiate) → case study, scenario
   - Evaluate (critique, justify) → free response with rubric
   - Create (design, construct) → portfolio / artifact submission

2. **Determine question distribution**
   - Cover all objectives (every objective has at least one question)
   - Calibrate by stakes: high-stakes assessments distribute more deeply
   - Default mix: 60% MCQ + 20% scenario + 20% short answer for medium-stakes

3. **Write each question**
   - **Stem**: clear question or scenario
   - For MCQ: 1 correct + 3 plausible distractors
   - Distractors should reflect actual misconceptions, not random wrong
   - Avoid: "all of the above" / "none of the above"
   - Avoid: grammatical clues (verb-tense match)
   - Avoid: clue-leaking across questions

4. **Distractor design** (the hardest part of MCQ)
   - Each distractor encodes a common misconception
   - Equally plausible-looking length / format
   - No technically correct distractors (unless multi-select)
   - Test distractors empirically — if no one picks one, replace it

5. **Scenario design**
   - Realistic context (mirror actual work situations)
   - Embedded decision point
   - Wrong answers represent real ways things go wrong
   - Avoid trivia disguised as scenarios

6. **Calibrate difficulty**
   - Easy: direct recall / single-step
   - Medium: application; some inference
   - Hard: multi-step reasoning; integration; uncommon edge cases

7. **Provide answer keys with rationale**
   - For each question: correct answer + why
   - For each distractor: why it's tempting and why it's wrong
   - For free response: rubric anchored on observable evidence

8. **Bias audit**
   - Scenarios should not encode stereotypes
   - Names should be diverse
   - Examples shouldn't presume US-centric / male-default / etc.
   - Pair with [[audit-bias]]

9. **Cultural / contextual fairness**
   - Avoid trivia that depends on cultural specifics (sports, pop references) unless directly relevant
   - For global audience: localize examples

10. **Statistical concerns** (for high-stakes)
    - Reliability: do parallel forms measure consistently?
    - Validity: does the assessment measure what it claims?
    - Item analysis post-deployment (which questions discriminate well; which everyone gets right or wrong)

## Sample formats

### MCQ
```
Q: A team deploys a service to production and within 10 minutes notices elevated 5xx errors on the new version. According to your runbook, the FIRST action should be:

A) Page the engineer who made the change
B) Roll back to the prior version
C) Open an incident channel and assign an incident commander
D) Begin investigating the root cause in logs

Correct: C
Rationale: The runbook (Module 4) directs IC convening as the first step; rollback (B) follows once IC is in place; (D) and (A) come after IC has scoped impact.
Distractors:
  A — common misconception that the change author leads; the runbook explicitly assigns IC to a neutral coordinator
  B — correct action but premature without IC scoping
  D — important but parallel to IC, not before
```

### Scenario-based
```
Scenario: You receive an email from a major customer's CTO asking for a feature commitment by Q3. You believe the feature is technically possible but it conflicts with your team's announced quarterly priorities. Reply paths:

(A) Commit on the call to meet the deadline
(B) Decline politely citing other priorities
(C) Acknowledge receipt and propose a structured conversation to evaluate
(D) Forward to your VP and let them decide

Best response: C, because…
Acceptable: D in some org cultures (escalate-without-decline)
Avoid: A (over-commitment), B (loses the relationship without exploring trade-offs)
```

### Free response with rubric
```
Q: A customer experienced a 24-minute outage on your platform Tuesday and is requesting a credit beyond your SLA terms. Draft your reply.

Rubric (5 points):
- Acknowledges impact specifically (1)
- Apologizes appropriately without admitting legal liability beyond SLA (1)
- States the SLA-driven credit specifically (1)
- Offers something beyond SLA only if authorized (or escalates) (1)
- Sets expectation for further follow-up / post-mortem (1)
```

## Output contract

```json
{
  "assessment": {
    "title": "Security awareness — knowledge check",
    "total_questions": 20,
    "estimated_time_min": 15,
    "passing_threshold": 0.8
  },
  "objectives_coverage": [
    {"objective": "Identify phishing indicators", "questions": ["Q3", "Q5", "Q12"]},
    {"objective": "Apply password policy", "questions": ["Q7", "Q14"]}
  ],
  "questions": [
    {
      "id": "Q3",
      "type": "mcq",
      "difficulty": "medium",
      "bloom": "apply",
      "objective": "Identify phishing indicators",
      "stem": "...",
      "options": ["A...", "B...", "C...", "D..."],
      "correct": "B",
      "rationale": "...",
      "distractor_rationale": {"A": "...", "C": "...", "D": "..."}
    }
  ],
  "bias_audit_notes": ["All scenario names diversified", "No US-only references"],
  "warnings": ["Question 8 may be too easy — consider replacing if data shows >95% pass rate"]
}
```

## Edge cases & failure modes

- **Trivia disguised as competence** — testing recall of definitions when objective is application; redesign
- **Ambiguous correct answer** — multiple defensible answers; tighten stem or accept multiple
- **Trick questions** — questions designed to mislead don't measure learning; remove
- **Cultural bias** — examples that work for some learners, alienate others; diversify
- **Reading-level mismatch** — assessment harder than the content; calibrate
- **Time pressure** — too few minutes for thoughtful questions; reduce count or simplify
- **High-stakes without psychometric validation** — for certification, get statistical review
- **Leakage** — same question across multiple assessments → memorization not learning; rotate question bank
- **Untested distractors** — distractors no one picks suggest poor calibration; rotate
- **Free-response grading inconsistency** — rubric helps; multi-grader reliability requires calibration sessions
- **AI-graded free response** — useful for low-stakes; insufficient for high-stakes
- **Accessibility** — screen-reader friendliness; alt-text on images; time accommodations
- **Translation** — translate AND adapt scenarios for context

## Disclaimers

- Assessment design is a discipline; high-stakes exams benefit from psychometric review
- Question quality > question quantity
- Item analysis after first deployment improves the bank

## Related skills

- [[train-content]] — to build the underlying training
- [[explain-concept]] — when generated questions reveal learners need more teaching
- [[audit-bias]] — to vet for biased framing
- [[analyze-feedback]] — to mine learner feedback on the assessment
