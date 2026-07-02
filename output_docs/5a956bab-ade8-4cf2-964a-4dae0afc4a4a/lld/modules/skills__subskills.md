# Module — `skills/subskills` (LLD)

The `skills/subskills` directory serves as the subskill catalog for Ask Mode's dynamic skill composition system, providing a library of 93 domain-specific prompt specifications and three orchestration files (`_classifier_prompt.md`, `_config.json`, `README.md`) that together enable runtime layering of expertise onto base skills. The public surface exports readers (`pdf_reader`, `docx_reader`, `xlsx_reader`, `pptx_reader`, `image_reader`, `audio_reader`, `video_reader`, `email_reader`, `webpage_reader`), writers (memo, report, email, presentation, proposal, meeting notes), analyzers (contract, financial statement, feedback, survey, RFP, resume), researchers (company, competitor, market, person, topic), advisors (architecture, methodology, risk, vendor), planners (project, rollout, meeting, event), communicators (crisis, status, stakeholder, announcement), transformers (style, length, format, language), auditors (bias, PII, compliance, citation), reviewers (code, security, clinical trial protocol, legal discovery), and integration actions (email sender, CRM updater, ticket creator). The classifier prompt defines the LLM-based intent router, while `_config.json` controls thresholds, fast-path triggers, and allow/deny lists consumed by an external loader that dynamically composes subskills without replacing the base skill.

This module exhibits zero fan-in and zero fan-out within the scanned graph, making it a leaf content directory whose consumers—the runtime subskill loader and classifier—live outside the analyzed codebase. No internal collaborators or dependency modules appear, reinforcing its role as a pure specification repository rather than executable code. The isolation implies that changes to individual subskill Markdown files carry low architectural risk, though modifications to `_classifier_prompt.md` or `_config.json` will propagate to every Ask Mode invocation that triggers dynamic composition.

For the complete file inventory and per-file purpose annotations, consult the **Codebase Guide** entry for `skills/subskills`.

## Responsibility

This module is the subskill catalog for Ask Mode's dynamic skill composition system. It contains a large library of domain-specific subskill specifications (as Markdown prompt/spec files) covering readers (PDF, DOCX, XLSX, PPTX, image, audio, video, email, webpage), writers (memo, report, email, presentation, press release, proposal, meeting notes, summary, job description), analyzers (contract, financial statement, spreadsheet, feedback, survey, meeting, RFP, resume, policy, pricing, procurement spend), researchers (company, competitor, market, news, person, topic, regulation), advisors (architecture, methodology, risk, vendor, prioritization, capability, buy-vs-build), planners (project, rollout, meeting, event, onboarding, travel), communicators (crisis, status, stakeholder, announcement), transformers (style, length, format, jargon, language), auditors (bias, PII, compliance, citation, claim), reviewers (code, security, clinical trial protocol, legal discovery, healthcare claim), and integration actions (email sender, CRM updater, ticket creator, update poster, document filer). Alongside the specs, `_classifier_prompt.md` defines the LLM-based intent classifier prompt, `_config.json` holds runtime settings (thresholds, fast-path triggers, allow/deny lists), and `README.md` documents the composition architecture. Together these files are consumed by an external subskill loader/classifier to dynamically layer domain expertise onto a base Ask Mode skill without replacing it. The graph reports this module as isolated, indicating it is a leaf content directory whose consumers live outside the scanned graph (the runtime loader).

## At a glance

| Dimension | Value |
|---|---|
| Files | 93 |
| Public surface | 54 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `_classifier_prompt.md`
- `_config.json`
- `README.md`
- `pdf_reader`
- `docx_reader`
- `xlsx_reader`
- `pptx_reader`
- `image_reader`
- `audio_reader`
- `video_reader`
- `email_reader`
- `webpage_reader`
- `data_extractor`
- `data_cleaner`
- `pdf_content_extractor`
- `tax_document_extractor`
- `contract_term_extractor`
- `memo_writer`
- `report_writer`
- `summary_writer`
- `email_writer`
- `presentation_writer`
- `proposal_writer`
- `press_release_writer`
- `meeting_notes_writer`
- `job_description_writer`
- `quiz_generator`
- `training_content_generator`
- `spreadsheet_analyzer`
- `financial_analyzer`
- `financial_statement_analyzer`
- `feedback_analyzer`
- `survey_analyzer`
- `meeting_analyzer`
- `rfp_analyzer`
- `resume_analyzer`
- `policy_analyzer`
- `pricing_comparator`
- `procurement_spend_analyzer`
- `contract_analyzer`
- _… and 14 more._

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `skills/subskills/README.md` | Documents the subskill architecture for Ask Mode, explaining how domain-specific subskills (like… | — |
| `skills/subskills/_classifier_prompt.md` | This file contains the system prompt template for an LLM-based subskill classifier. It instructs… | `classifier_prompt_template` |
| `skills/subskills/_config.json` | Configures runtime behavior for the dynamic subskill loader, specifying classifier thresholds, fa… | — |
| `skills/subskills/announcement_communicator.md` | Defines the announcement_communicator subskill, which plans and writes multi-stage internal compa… | `announcement_communicator` |
| `skills/subskills/architecture_advisor.md` | Defines the architecture_advisor subskill specification, which provides system-design feedback, a… | `architecture_advisor` |
| `skills/subskills/audio_reader.md` | Defines the audio_reader subskill specification for transcribing and diarizing audio files, inclu… | `audio_reader` |
| `skills/subskills/audit_workpaper_drafter.md` | This file defines the audit_workpaper_drafter skill for creating structured audit workpapers from… | `audit_workpaper_drafter` |
| `skills/subskills/banking_kyc_checker.md` | This file defines a banking KYC (Know Your Customer) checker subskill that performs comprehensive… | `banking_kyc_checker`, `identity_verification`, `address_verification`, … (+8) |
| `skills/subskills/bias_auditor.md` | Provides a skill/subskill definition for auditing content to detect biased language across multip… | `bias_auditor` |
| `skills/subskills/buy_vs_build_advisor.md` | Provides a structured framework for buy-vs-build-vs-partner-vs-OSS analysis, guiding capability p… | `buy_vs_build_advisor`, `options_evaluated`, `must_haves`, … (+7) |
| `skills/subskills/capability_advisor.md` | This file documents a skill for looking up and presenting enterprise capabilities, products, solu… | `capability_advisor` |
| `skills/subskills/citation_verifier.md` | This file defines the Citation Verifier skill, which validates that citations in documents actual… | `citation_verifier`, `citation audit report`, `verification status codes`, … (+2) |
| `skills/subskills/claim_verifier.md` | This file defines a fact-checking skill that verifies every quantitative and factual claim in a d… | `claim_verifier`, `verification report`, `claim register`, … (+3) |
| `skills/subskills/clinical_trial_protocol_reviewer.md` | This file defines a subskill for reviewing clinical trial protocols against regulatory standards… | `clinical_trial_protocol_reviewer` |
| `skills/subskills/code_reviewer.md` | This markdown file serves as a specification document defining the code reviewer subskill. It out… | `code reviewer subskill specification`, `review priorities`, `severity categories`, … (+1) |
| `skills/subskills/company_researcher.md` | Defines the company researcher subskill specification for building comprehensive, structured comp… | `company_researcher`, `structured company profile`, `company identity`, … (+11) |
| `skills/subskills/competitor_researcher.md` | Defines a subskill specification for competitive research that produces comprehensive competitive… | `competitor_researcher` |
| `skills/subskills/compliance_auditor.md` | Defines the compliance_auditor subskill specification for conducting systematic control-by-contro… | `compliance_auditor` |
| `skills/subskills/concept_explainer.md` | Defines the concept explainer subskill specification, which provides a framework for explaining c… | `concept_explainer`, `explain-document`, `train-content`, … (+3) |
| `skills/subskills/contract_analyzer.md` | This file defines the specification for a contract analyzer subskill that extracts and analyzes k… | `contract_analyzer` |
| `skills/subskills/contract_term_extractor.md` | Defines the contract term extractor subskill specification for extracting structured terms, oblig… | `contract_term_extractor` |
| `skills/subskills/crisis_communicator.md` | Defines the crisis_communicator subskill specification for generating various crisis communicatio… | `crisis_communicator` |
| `skills/subskills/crm_updater.md` | This documentation file defines the crm_updater subskill specification, which is responsible for… | `crm_updater`, `write-meeting-notes`, `send-email`, … (+7) |
| `skills/subskills/data_cleaner.md` | This is a documentation file describing the data_cleaner subskill, which standardizes and validat… | `data_cleaner`, `cleaned dataset`, `transformation log`, … (+4) |
| `skills/subskills/data_extractor.md` | This file documents the data_extractor subskill, which provides functionality for converting unst… | `data_extractor` |
| `skills/subskills/delivery_risk_analyzer.md` | This documentation file describes the delivery_risk_analyzer subskill, which assesses delivery/pr… | `delivery_risk_analyzer` |
| `skills/subskills/document_comparator.md` | This documentation file describes the document_comparator subskill, which produces semantic diffs… | `document_comparator`, `analyze-contract`, `analyze-policy`, … (+4) |
| `skills/subskills/document_explainer.md` | This markdown file documents the document_explainer subskill, which provides structured, interact… | `document_explainer` |
| `skills/subskills/document_filer.md` | This file documents the document_filer subskill, which handles filing documents to document manag… | `document_filer` |
| `skills/subskills/docx_reader.md` | Documentation file describing the docx_reader subskill, which parses Microsoft Word (.docx) docum… | `docx_reader` |
| `skills/subskills/email_reader.md` | This file documents a subskill for parsing and extracting structured information from email files… | `email_reader` |
| `skills/subskills/email_sender.md` | Provides email sending capabilities through multiple services (Gmail, Outlook, SMTP), supporting… | `email_sender`, `write-email`, `send confirmation`, … (+1) |
| `skills/subskills/email_writer.md` | Defines the email_writer subskill specification for generating professional emails across various… | `email_writer`, `structured email output format`, `tone calibration guidelines`, … (+1) |
| `skills/subskills/event_planner.md` | This file defines an event planner skill that generates comprehensive event plans including runbo… | `event_planner` |
| `skills/subskills/feedback_analyzer.md` | Defines a feedback analyzer skill that synthesizes customer feedback from multiple channels (audi… | `feedback_analyzer`, `read-audio`, `analyze-survey` |
| `skills/subskills/financial_analyzer.md` | This file defines the financial_analyzer subskill, which is responsible for answering questions a… | `financial_analyzer` |
| `skills/subskills/financial_statement_analyzer.md` | Defines a financial statement analyzer skill that parses income statements, balance sheets, and c… | `financial_statement_analyzer` |
| `skills/subskills/format_transformer.md` | This file defines a format transformation skill for converting documents between various formats… | `format_transformer`, `convert documents between formats`, `conversion with structure preservation` |
| `skills/subskills/healthcare_claim_reviewer.md` | This file specifies a healthcare claim reviewer skill for validating insurance claims (CMS-1500,… | `healthcare_claim_reviewer`, `risk_score`, `findings`, … (+4) |
| `skills/subskills/image_reader.md` | This file defines the image_reader skill specification, which extracts text via OCR and provides… | `image_reader` |
| `skills/subskills/insurance_underwriting_assistant.md` | Defines a structured skill for processing insurance underwriting submissions. Takes raw applicati… | `insurance_underwriting_assistant` |
| `skills/subskills/jargon_translator.md` | This file defines a skill for translating content between specialized jargon registers (technical… | `jargon_translator` |
| `skills/subskills/job_description_writer.md` | Defines a skill for generating comprehensive, legally-compliant job descriptions from role briefs… | `job_description_writer` |
| `skills/subskills/language_translator.md` | Defines a language translation subskill that translates text between languages while preserving m… | `language_translator` |
| `skills/subskills/legal_discovery_reviewer.md` | Defines a legal discovery reviewer subskill that performs first-pass document review for litigati… | `legal_discovery_reviewer` |
| `skills/subskills/length_transformer.md` | Defines a length transformation skill that adjusts content to meet specific length targets (word/… | `length_transformer` |
| `skills/subskills/market_researcher.md` | This file defines a structured methodology for comprehensive market research, including market si… | `market research process`, `TAM/SAM/SOM sizing methodology`, `growth projections (CAGR)`, … (+6) |
| `skills/subskills/meeting_analyzer.md` | Defines a subskill for extracting structured meeting insights (decisions, action items, risks, de… | `meeting_analyzer`, `decisions`, `action_items`, … (+4) |
| `skills/subskills/meeting_notes_writer.md` | Provides a subskill for converting meeting transcripts, recordings, or notes into structured, sha… | `meeting_notes_writer` |
| `skills/subskills/meeting_planner.md` | Defines a subskill for designing outcome-focused meeting agendas that include timing, roles, pre-… | `meeting_planner`, `meeting agenda with time-boxed sections`, `pre-read requirements`, … (+6) |
| `skills/subskills/memo_writer.md` | This file defines a subskill for generating executive-level memos using Bottom Line Up Front (BLU… | `memo_writer` |
| `skills/subskills/methodology_advisor.md` | Defines a methodology advisor subskill that provides domain-agnostic practitioner guidance for in… | `methodology_advisor` |
| `skills/subskills/news_researcher.md` | Defines a news researcher subskill that monitors, de-duplicates, clusters, and synthesizes time-w… | `news_researcher` |
| `skills/subskills/onboarding_planner.md` | This file defines the onboarding_planner skill that generates comprehensive, structured new-hire… | `onboarding_planner` |
| `skills/subskills/option_comparator.md` | Defines the option_comparator skill specification, which provides a structured methodology for co… | `option_comparator` |
| `skills/subskills/pdf_content_extractor.md` | This file defines the pdf_content_extractor skill specification, which is responsible for extract… | `pdf_content_extractor` |
| `skills/subskills/pdf_reader.md` | Defines the pdf_reader skill specification for processing PDF documents. This file describes how… | `pdf_reader` |
| `skills/subskills/person_researcher.md` | Defines the person_researcher skill, which constructs privacy-aware, structured profiles of indiv… | `person_researcher` |
| `skills/subskills/pii_auditor.md` | Defines the pii_auditor skill specification, which scans documents and datasets for personally id… | `pii_auditor` |
| `skills/subskills/policy_analyzer.md` | Defines the policy_analyzer skill specification, which provides capabilities for analyzing regula… | `policy_analyzer` |
| `skills/subskills/pptx_reader.md` | Defines the pptx_reader skill specification, which extracts structured content from PowerPoint pr… | `pptx_reader` |
| `skills/subskills/presentation_writer.md` | Defines the presentation_writer skill, which generates audience-tuned slide decks from various in… | `presentation_writer` |
| `skills/subskills/press_release_writer.md` | This file defines a subskill for generating corporate press releases in standard wire-service for… | `press_release_writer` |
| `skills/subskills/pricing_comparator.md` | This file defines a skill for analyzing and comparing competitor pricing models across multiple v… | `pricing_comparator`, `compare-vendors`, `research-competitor` |
| `skills/subskills/prioritization_advisor.md` | This file defines a prioritization advisor skill that ranks backlog items using configurable fram… | `prioritization_advisor` |
| `skills/subskills/procurement_spend_analyzer.md` | This file defines a procurement spend analyzer skill that processes spend data to identify cost s… | `procurement_spend_analyzer` |
| `skills/subskills/project_planner.md` | Provides a project planning skill that generates comprehensive project plans including phases, mi… | `project_planner`, `plan-rollout`, `decide-risk`, … (+3) |
| `skills/subskills/proposal_writer.md` | This file defines a proposal_writer subskill responsible for drafting comprehensive client-facing… | `proposal_writer` |
| `skills/subskills/quiz_generator.md` | This file defines a quiz generator skill that creates training assessments with multiple question… | `quiz_generator` |
| `skills/subskills/regulation_researcher.md` | This file defines a skill for researching and analyzing regulatory frameworks. It identifies appl… | `regulation_researcher` |
| `skills/subskills/report_writer.md` | Defines the specification for generating comprehensive business reports (10-60 pages) with struct… | `report_writer` |
| `skills/subskills/resume_analyzer.md` | Defines a skill for analyzing resumes/CVs against job descriptions. It produces structured candid… | `resume_analyzer`, `candidate profile`, `match matrix`, … (+2) |
| `skills/subskills/rfp_analyzer.md` | This file defines a subskill for analyzing RFPs, RFIs, and RFQs by decomposing them into structur… | `rfp_analyzer` |
| `skills/subskills/risk_advisor.md` | This Markdown file documents a risk advisor subskill that produces structured risk assessments. I… | `risk register with identified risks`, `scored risks (inherent and residual)`, `prioritized risks by zone`, … (+3) |
| `skills/subskills/rollout_planner.md` | Defines a structured skill for designing phased rollout plans for large-scale changes. Specifies… | `rollout_planner`, `rollout charter`, `pilot design`, … (+9) |
| `skills/subskills/security_reviewer.md` | This file defines a security reviewer skill that performs comprehensive security reviews on code,… | `security_reviewer` |
| `skills/subskills/spreadsheet_analyzer.md` | This file defines a subskill for analyzing spreadsheet data (CSV/Excel) to generate comprehensive… | `spreadsheet_analyzer` |
| `skills/subskills/stakeholder_communicator.md` | This file defines a skill for creating tailored stakeholder communications by mapping stakeholder… | `stakeholder_communicator`, `communicate-announcement` |
| `skills/subskills/status_communicator.md` | Defines the status_communicator skill, which generates structured leadership status updates (week… | `status_communicator` |
| `skills/subskills/style_transformer.md` | Defines a skill for rewriting content in different tones, voices, or registers to suit different… | `style_transformer`, `rewritten text`, `preserved_facts`, … (+2) |
| `skills/subskills/summary_writer.md` | This file defines a skill specification for generating executive summaries and TL;DRs at various… | `summary_writer` |
| `skills/subskills/survey_analyzer.md` | Defines a survey analysis skill that synthesizes open-ended survey responses into actionable insi… | `survey_analyzer` |
| `skills/subskills/tax_document_extractor.md` | This file defines a skill specification for extracting tax-relevant data from various source docu… | `tax_document_extractor` |
| `skills/subskills/ticket_creator.md` | Defines a skill specification for creating tickets/issues in various work-tracking systems (Jira,… | `ticket_creator` |
| `skills/subskills/topic_researcher.md` | Defines a skill specification for an AI agent that conducts comprehensive research on any topic,… | `topic_researcher` |
| `skills/subskills/training_content_generator.md` | Defines a skill specification for generating comprehensive training content from source material.… | `training_content_generator` |
| `skills/subskills/travel_planner.md` | Documents the complete workflow and requirements for planning business travel, covering flights,… | `complete travel itinerary`, `per-day plan`, `logistics documentation`, … (+4) |
| `skills/subskills/update_poster.md` | This file documents the update_poster subskill, which is responsible for posting formatted messag… | `update_poster`, `posted message URL`, `message timestamp`, … (+2) |
| `skills/subskills/vendor_advisor.md` | Defines a vendor advisor subskill that performs multi-stakeholder weighted evaluation of vendor s… | `vendor_advisor` |
| `skills/subskills/vendor_comparator.md` | Defines a vendor comparison and evaluation subskill that produces comprehensive side-by-side anal… | `vendor_comparator` |
| `skills/subskills/video_reader.md` | Defines a video_reader subskill that transcribes video files and extracts multi-modal content inc… | `video_reader` |
| `skills/subskills/webpage_reader.md` | Defines a webpage reader subskill that scrapes and structures web page content from URLs. It hand… | `webpage_reader`, `read-pdf`, `read-docx`, … (+5) |
| `skills/subskills/xlsx_reader.md` | This file defines the xlsx_reader subskill responsible for parsing Excel spreadsheet files (.xlsx… | `xlsx_reader`, `cell values with types`, `formulas as text`, … (+10) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/skills__subskills.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
