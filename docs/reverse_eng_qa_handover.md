# Reverse Engineering — QA Handover & Testing Guide

**Date:** June 25, 2026  
**For:** QA Team  

---

## 1. What Is the Reverse Engineering Flow?

The Reverse Engineering flow allows a user to point the system at a Git
repository (GitHub or GitLab) and automatically generate comprehensive
documentation for that codebase. The agent analyses the source code through
multiple stages and produces functional specifications, architecture diagrams,
and technical appendices — all without manual documentation effort.

The flow is triggered through the standard conversational chat interface. The
system collects the necessary repository details through a series of questions,
confirms the plan with the user, and then executes the analysis.

---

## 2. How It Is Triggered

The user starts a conversation with any message that mentions reverse
engineering or codebase documentation. Examples:

- "I want to reverse engineer this codebase"
- "Can you document our repository?"
- "Analyse and generate documentation for our GitHub repo"
- "We need architecture documentation from our codebase"

The system detects the intent automatically and switches into the Reverse
Engineering flow.

---

## 3. Information the System Collects

The system asks the user four questions in sequence before showing the journey
plan. Each question is presented as a form — the user types a free-text answer.

| # | What the system asks for | Notes |
|---|--------------------------|-------|
| 1 | **Repository URL** | GitHub or GitLab HTTPS URL |
| 2 | **Analysis Branch** | The branch to clone and analyse. Must be an unprotected branch |
| 3 | **Personal Access Token (PAT)** | Required even for public repos. GitHub tokens start with `github_pat_` or `ghp_`. GitLab tokens start with `glpat-` |
| 4 | **Output Documentation Branch** | The branch where the generated documentation will be pushed after analysis |

If the user provides any of these details upfront in their first message, the
system skips the corresponding question and asks only for what is missing.

---

## 4. Journey Plan & Approval

After all four details are collected, the system presents a **single-step
journey plan** for the user to review:

- Phase: Codebase Analysis & Documentation
- Step: Codebase Reverse Engineering Documentation

The user reviews and approves the plan. Once approved, execution begins and
the agent analyses the repository.

---

## 5. Test Scenarios

### Scenario 1 — Full Conversational Flow (No Details Upfront)

**Goal:** Verify the system collects all four inputs in sequence and produces
the journey plan.

| Step | User Action | Expected System Response |
|------|-------------|--------------------------|
| 1 | Send: *"I want to reverse engineer a codebase"* | System presents a question asking for the repository URL |
| 2 | Enter a valid repo URL | System asks for the analysis branch with a note about unprotected branches |
| 3 | Enter a branch name (e.g. `main`) | System asks for the personal access token |
| 4 | Enter a valid PAT | System asks for the output documentation branch |
| 5 | Enter a branch name (e.g. `docs/generated`) | System shows the 1-step journey plan |
| 6 | Click Approve | Execution begins |

---

### Scenario 2 — All Details Provided in the First Message

**Goal:** Verify the system skips all four questions when the user supplies
everything upfront.

**User action:** Send one message containing the repo URL, branch, token, output
documentation branch, and what they want to do (e.g. "generate documentation").

**Expected:** The system immediately shows the journey plan — no questions are
asked.

---

### Scenario 3 — Partial Details Upfront

**Goal:** Verify the system only asks for what is missing.

**Example:** User provides the repo URL and branch in their first message but
not the token or output documentation branch.

**Expected:** The system skips the repo URL and branch questions, and asks only
for the token (question 3) and then the output documentation branch (question 4).

---

### Scenario 4 — Invalid PAT Token

**Goal:** Verify the system rejects invalid tokens and re-asks the question.

**User action:** When asked for the PAT, enter a plain word (e.g. `mypassword`
or `public`).

**Expected:** The system displays an error message explaining the expected token
format and re-asks the same question. The flow does not advance until a
correctly formatted token is entered.

---

### Scenario 5 — User Tries to Skip the Token for a Public Repo

**Goal:** Verify the token is enforced even for public repositories.

**User action:** When asked for the PAT, state that the repo is public and a
token is not needed.

**Expected:** The system explains that a token is mandatory for the analysis
pipeline and re-asks the token question.

---

### Scenario 6 — Plan Review and Modification

**Goal:** Verify the user can modify the journey plan before approving.

**User action:** After the plan is shown, ask to change the step description or
add a note.

**Expected:** The system updates the plan according to the user's instruction
and presents the revised plan for approval.

---

### Scenario 7 — Plan Approved and Execution Completes

**Goal:** Verify end-to-end execution after approval.

**User action:** Approve the plan.

**Expected:**
- Execution starts and progress events are streamed to the UI
- The agent analyses the repository (this may take several minutes)
- On completion, the output results are displayed including the documentation
  delivery status and the pull request or branch where docs were pushed

---

### Scenario 8 — Pre-Supplied Project Context (Canvas Integration)

**Goal:** Verify that when the canvas pre-populates repository details in the
project context, the system uses them without asking the user.

**Setup:** Configure a project in the canvas with repo URL, branch, token, and
output documentation branch pre-filled.

**Expected:** On first message, the system recognises all four values are
already known and shows the journey plan directly — no questions asked.

**Partial context:** If the canvas provides only some values (e.g. repo URL and
branch but not output documentation branch), the system asks only for the
missing values.

---

## 6. Use Cases for Testing

| Use Case | Description | What to Verify |
|----------|-------------|----------------|
| Small public repo (GitHub) | Reverse engineer a small open-source project | Flow completes; documentation generated |
| Private enterprise repo (GitLab) | Reverse engineer an internal service | Token accepted; docs pushed to specified branch |
| Large monorepo | Repository with many modules and services | Pipeline completes within timeout; no data loss |
| Repo with no existing documentation | Starting from scratch | System produces architecture diagrams and functional specs |
| User changes output branch mid-flow | User enters a different branch in Q4 than expected | Correct branch used in execution |
| User restarts the flow | User abandons and starts a new conversation | New flow starts cleanly; no carryover from previous session |

---

## 7. What a Successful Execution Looks Like

After the agent completes:

- The UI shows execution progress events for each internal analysis stage
- A completion event is shown with delivery results
- The documentation is available on the output documentation branch specified
  by the user (either as a pull request URL or a committed branch)
- No errors in the execution event stream

---

## 8. Known Constraints

- The analysis can take **up to 25 minutes** for large repositories. This is
  expected behaviour — do not treat a long-running execution as a failure
  unless the timeout is exceeded.
- The output documentation branch must already exist in the repository, or the
  agent must have permission to create it. If the branch does not exist and the
  token lacks create-branch permission, the agent will report an error at
  execution time.
- The token must have at least **read access** to the repository for analysis
  and **write access** to the output documentation branch for pushing results.
