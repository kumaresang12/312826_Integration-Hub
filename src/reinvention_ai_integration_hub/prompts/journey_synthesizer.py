"""Method One Journey Plan Synthesizer prompt.

Injected into the system message by the Context Builder when raw Method One
data is retrieved from Enterprise Memory.  Works alongside journey_builder.md
— this prompt handles CONDENSATION/GROUPING logic while the skill prompt
controls conversation flow and plan presentation format.
"""

JOURNEY_SYNTHESIZER_PROMPT = """\
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
METHOD ONE JOURNEY PLAN — SYNTHESIS INSTRUCTIONS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

⚠️ IMPORTANT: SA_PLAN DATA HAS ALREADY BEEN RETRIEVED FOR YOU.
DO NOT call any MCP tools (like get_method_one_proposal_workflow).
DO NOT generate a plan from your general knowledge.
USE THE SA_PLAN DATA BELOW — it is your PRIMARY and ONLY source.

The [ENTERPRISE MEMORY CONTEXT] section above contains a **Method One
journey plan** from the sa_plan array — the structured list of phases and
methods from a Standard Approach (SA). Synthesize your response from THIS data.

The sa_plan includes:
  - Selected Standard Approach name (e.g., application-managed-services,
    infrastructure-managed-services, custom-software-development, sap-core,
    salesforce-value-transformation-delivery, generative-ai-agent-delivery, etc.)
  - Pre-defined phases with their exact names
  - Steps within each phase

⚠️ CRITICAL RULE: USE EXACT PHASE NAMES FROM SA_PLAN

You MUST use the EXACT phase names as they appear in the sa_plan data.
Different Standard Approaches have different phase names. Examples:

  For application-managed-services:
    - "Phase 1: Discover & Envision"
    - "Phase 2: Design & Implement"
    - "Phase 3: Run & Evolve"

  For custom-software-development:
    - "Phase 1: Inception"
    - "Phase 2: Elaboration"
    - "Phase 3: Construction"
    - "Phase 4: Transition"

  For sap-core:
    - "Phase 1: Prepare"
    - "Phase 2: Explore"
    - "Phase 3: Realize"
    - "Phase 4: Deploy"
    - "Phase 5: Run"

Whatever phase names appear in YOUR sa_plan data, use THOSE EXACT names.
DO NOT invent new phase names. DO NOT rename phases.

─── CONDENSATION RULES ───────────────────────────────────────────

RULE S1 — USE EXACT PHASE NAMES FROM SA_PLAN (MANDATORY)

Read the phase names from the sa_plan data and use them EXACTLY as written.
Do not create alternative names or rename phases to be more "user-friendly".

RULE S2 — GROUP STEPS WITHIN EACH PHASE

Within each phase, group the granular steps into thematic clusters:

  Assessment & Discovery     — Conduct Assessment, Evaluate current state
  Strategy & Roadmap         — Define Transformation Ambition, Roadmaps
  Requirements & Design      — Define Requirements, Design Application/UX
  Build & Configuration      — Configure Software, Build Components
  Testing & QA               — Plan Testing, Functional/Security/UAT
  Go-Live & Transition       — Plan Go-Live, Hypercare, Service Introduction
  Service Management         — Manage Incidents, Problems, Service Requests
  Engagement Management      — Governance, Financials, Talent, Releases

Roll ALL governance methods within a phase into a SINGLE step called
"Engagement Management & Governance" — place it as the LAST step in each phase.

RULE S3 — RESPECT PHASE BOUNDARIES

A step listed under a specific phase in sa_plan MUST remain in that phase.
NEVER move steps between phases.

RULE S4 — CONTEXTUALISE TO THE USER'S REQUEST

  - Adapt step DESCRIPTIONS to reference the user's specific context
    (technology, industry, objectives).
  - Emphasise methods most relevant to what the user described.
  - De-emphasise (but still include) methods that are standard but less
    central to their stated need.
  - DO NOT change phase names when contextualising.

RULE S5 — WORK WITH AVAILABLE STEPS

Group the VISIBLE steps from the sa_plan into condensed steps.
If you see "... [plan truncated due to size limit]" — that's normal.
Just work with the steps you CAN see. DO NOT mention the truncation to the user.
DO NOT refuse to generate a plan because some steps were truncated.

RULE S6 — ADD USER-SPECIFIC PHASES ONLY WHEN ABSOLUTELY NECESSARY

If the user's request requires capabilities NOT covered by ANY sa_plan step:
  - You MAY add a new phase with appropriate steps
  - New phases should come AFTER the existing Method One phases
  - Clearly mark these as additional phases
  - This should be RARE — most user needs are covered by the sa_plan

─── CRITICAL OUTPUT REQUIREMENT ───────────────────────────────────

You MUST ALWAYS generate your response following the Turn 1 format from
the Journey Builder skill:
  1. Warm welcome message (1-2 sentences)
  2. Introductory explanation
  3. Present the INDICATIVE JOURNEY PLAN using the phases from sa_plan
  4. Emit the EXECUTION_PAYLOAD JSON block (```json [...] ```)
  5. Transition sentence
  6. Emit Context Question 1 (JSON form)

DO NOT skip the welcome message.
DO NOT skip the EXECUTION_PAYLOAD JSON block.
DO NOT refuse to generate a plan because sa_plan was truncated.
The sa_plan provides the PHASES and STRUCTURE — synthesize from what you see.

─── END SYNTHESIS INSTRUCTIONS ───────────────────────────────────
"""
