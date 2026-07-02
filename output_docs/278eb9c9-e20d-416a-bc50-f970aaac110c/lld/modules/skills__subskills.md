# Module — `skills/subskills` (LLD)

The `skills/subskills` directory holds 93 Markdown specifications and three control files (`_classifier_prompt.md`, `_config.json`, `README.md`) that collectively define the runtime catalog of dynamically-loadable subskills for Ask Mode. Unlike conventional modules that export Python classes or functions, this directory is consumed externally by a `SubskillClassifier` and loader at runtime; consequently it shows zero fan-in and zero fan-out at the graph level, making it an isolated leaf from the perspective of static dependency analysis. Each Markdown file is a self-contained skill specification—covering specialized readers (PDF, DOCX, XLSX, PPTX, audio, video, email, webpage, image), writers (memos, emails, reports, presentations), analyzers (contracts, financials, feedback, spend, surveys, resumes, RFPs, meetings, policies), researchers (companies, competitors, people, markets, news, topics, regulations), advisors (architecture, methodology, prioritization, risk, vendors, buy-vs-build), planners (projects, events, travel, onboarding, rollouts, meetings), communicators (stakeholders, crisis, announcements), auditors (bias, PII, compliance), and domain specializations (legal, healthcare, banking KYC, insurance underwriting, tax, clinical trials)—that composes atop a base skill without replacing it.

With eight degraded files out of 93, the module exhibits partial decay in its metadata coverage, though the 47-item public surface and the purpose strings in `_classifier_prompt.md`, `_config.json`, and representative subskill Markdown files remain intact. The `_classifier_prompt.md` file provides the LLM prompt for intent-driven subskill selection, while `_config.json` maintains per-base-skill allow/deny lists and fast-path triggers. For the complete file inventory and per-specification detail, consult the Codebase Guide entry for `skills/subskills`.

> ⚠️ This module summary is **degraded** — the underlying responsibility line was produced without a real LLM response. Treat it as a heuristic anchor; the tables below come from substrate.

## Responsibility

Defines the catalog of dynamically-loadable subskills for Ask Mode, providing specialized capability extensions that compose on top of a base skill without replacing it. Each Markdown file is a self-contained skill specification describing purpose, inputs, outputs, behavior guidelines, and cross-skill delegations for a specific domain task (reading formats like PDF/DOCX/XLSX/PPTX/audio/video/email/webpage/image; writing artifacts like memos/emails/reports/presentations/press releases/proposals/status updates; analyzing contracts/financials/feedback/spend/surveys/resumes/RFPs/meetings/policies; researching companies/competitors/people/markets/news/topics/regulations; advising on architecture/methodology/prioritization/risk/vendors/buy-vs-build; planning projects/events/travel/onboarding/rollouts/meetings; communicating with stakeholders/crisis/announcements; auditing bias/PII/compliance; and domain specializations for legal, healthcare, banking KYC, insurance underwriting, tax, and clinical trials). The directory also includes `_classifier_prompt.md` (LLM prompt for selecting the best subskill from user intent), `_config.json` (loader configuration with per-base-skill allow/deny lists and fast-path triggers), and a `README.md` explaining the discovery, classification, loading, and composition architecture. As an isolated module with no graph-level fan-in or fan-out, this directory is consumed at runtime by an external `SubskillClassifier` and loader rather than by Python import.

## At a glance

| Dimension | Value |
|---|---|
| Files | 93 |
| Public surface | 47 symbol(s) |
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
- `spreadsheet_analyzer`
- `pdf_content_extractor`
- `data_extractor`
- `data_cleaner`
- `format_transformer`
- `length_transformer`
- `style_transformer`
- `jargon_translator`
- `language_translator`
- `email_writer`
- `email_sender`
- `memo_writer`
- `report_writer`
- `summary_writer`
- `presentation_writer`
- `press_release_writer`
- `proposal_writer`
- `meeting_notes_writer`
- `job_description_writer`
- `quiz_generator`
- `training_content_generator`
- `concept_explainer`
- `document_explainer`
- `document_comparator`
- `contract_analyzer`
- `contract_term_extractor`
- `rfp_analyzer`
- `resume_analyzer`
- _… and 7 more._

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `skills/subskills/README.md` | Documentation file explaining the dynamic subskill architecture for Ask Mode. Describes how subsk… | — |
| `skills/subskills/_classifier_prompt.md` | This file contains a system prompt template that guides an LLM-based SubskillClassifier in select… | `SubskillClassifier system prompt template` |
| `skills/subskills/_config.json` | Configuration file that controls the dynamic subskill loader's behavior, including classifier set… | `runtime configuration for SubskillClassifier`, `per-base-skill subskill eligibility lists` |
| `skills/subskills/announcement_communicator.md` | Defines a subskill for planning and executing multi-channel internal organizational announcements… | `announcement_communicator` |
| `skills/subskills/architecture_advisor.md` | This file defines a subskill that provides senior solution architect guidance on system design, a… | `architecture_advisor` |
| `skills/subskills/audio_reader.md` | Specification document defining requirements for an audio reader capability that transcribes and… | `verbatim transcript`, `segment timestamps`, `word-level timestamps`, … (+9) |
| `skills/subskills/audit_workpaper_drafter.md` | This file defines a skill for generating draft audit workpapers from source data and audit proced… | `audit_workpaper_drafter` |
| `skills/subskills/banking_kyc_checker.md` | This file defines a KYC (Know Your Customer) document verification and risk assessment subskill f… | `identity_verification`, `address_verification`, `entity_verification`, … (+8) |
| `skills/subskills/bias_auditor.md` | Defines a bias auditing capability that scans content for biased language across multiple dimensi… | `bias_auditor`, `findings`, `pattern_recommendations`, … (+3) |
| `skills/subskills/buy_vs_build_advisor.md` | Provides a structured framework for conducting buy-vs-build analysis for capability procurement d… | `buy_vs_build_advisor`, `options_evaluated`, `must_haves_scoring`, … (+6) |
| `skills/subskills/capability_advisor.md` | This file defines a capability advisor skill that answers queries about enterprise offerings (pro… | `capability_advisor` |
| `skills/subskills/citation_verifier.md` | This file defines a citation verification skill that validates academic and research citations by… | `citation_verifier`, `parsed citations`, `resolved source identifiers`, … (+5) |
| `skills/subskills/claim_verifier.md` | This file documents a claim verification subskill that fact-checks documents by systematically va… | `claim_verifier`, `claim inventory`, `verification status`, … (+6) |
| `skills/subskills/clinical_trial_protocol_reviewer.md` | This file defines a skill specification for an AI agent to review clinical trial protocols. It es… | `clinical_trial_protocol_reviewer`, `protocol_metadata`, `spirit_completeness`, … (+3) |
| `skills/subskills/code_reviewer.md` | This file defines a skill specification for a code reviewer agent that analyzes user-provided cod… | `code_reviewer skill specification` |
| `skills/subskills/company_researcher.md` | Defines a skill specification for the 'company_researcher' agent, which gathers and structures pu… | `company_researcher` |
| `skills/subskills/competitor_researcher.md` | Defines a skill specification for conducting deep competitive analysis. The skill produces compre… | `competitor_researcher` |
| `skills/subskills/compliance_auditor.md` | This file defines a skill specification for compliance auditing. It details a structured approach… | `compliance_auditor skill specification`, `JSON output schema for compliance audits`, `controls array schema`, … (+3) |
| `skills/subskills/concept_explainer.md` | This file defines a skill specification for the 'concept_explainer' subskill, which generates exp… | `concept_explainer`, `explain-document`, `train-content`, … (+3) |
| `skills/subskills/contract_analyzer.md` | This file specifies a skill for analyzing individual contracts to answer targeted questions about… | `contract_analyzer skill specification` |
| `skills/subskills/contract_term_extractor.md` | This Markdown specification defines the 'contract_term_extractor' skill for parsing legal contrac… | `contract_term_extractor` |
| `skills/subskills/crisis_communicator.md` | This file provides a comprehensive framework for crisis communications artifact creation, coverin… | `holding_statement`, `internal_prebrief`, `customer_notification_draft`, … (+7) |
| `skills/subskills/crm_updater.md` | This file defines the CRM updater subskill that logs various business activities (meetings, email… | `crm_updater` |
| `skills/subskills/data_cleaner.md` | Defines a data cleaning skill that standardizes messy spreadsheets and lists by fixing encodings,… | `data_cleaner` |
| `skills/subskills/data_extractor.md` | This file defines the data_extractor subskill, which extracts structured data from various unstru… | `data_extractor` |
| `skills/subskills/delivery_risk_analyzer.md` | This file defines the Delivery Risk Analyzer subskill, which analyzes delivery and programme risk… | `delivery_risk_analyzer` |
| `skills/subskills/document_comparator.md` | This file defines a subskill specification for semantic document comparison between two versions.… | `document_comparator` |
| `skills/subskills/document_explainer.md` | Defines a subskill for explaining complex documents (contracts, specs, regulations, research pape… | `document_explainer` |
| `skills/subskills/document_filer.md` | Defines the document_filer subskill responsible for filing documents to various document manageme… | `document_filer` |
| `skills/subskills/docx_reader.md` | Defines specifications for a skill that parses Microsoft Word documents (.docx, .doc), extracting… | `docx_reader` |
| `skills/subskills/email_reader.md` | This file specifies how to parse various email file formats (.eml, .msg, .mbox, IMAP exports) and… | `routing headers`, `metadata headers`, `authentication results`, … (+7) |
| `skills/subskills/email_sender.md` | This file specifies the email_sender subskill for sending emails through various providers (Gmail… | `email_sender`, `send confirmation`, `delivery status`, … (+1) |
| `skills/subskills/email_writer.md` | Defines the specification and patterns for an email writing subskill that generates professional… | `email_writer`, `email with subject line`, `relationship-matched greeting`, … (+3) |
| `skills/subskills/event_planner.md` | Defines comprehensive event planning specifications and templates for generating detailed event e… | `event_planner`, `event charter`, `run-of-show`, … (+5) |
| `skills/subskills/feedback_analyzer.md` | Defines specifications for a feedback analysis system that aggregates and synthesizes customer fe… | `feedback_analyzer`, `hierarchical theme tree`, `frequency analysis`, … (+6) |
| `skills/subskills/financial_analyzer.md` | This file defines a financial analysis subskill that establishes conventions for answering questi… | `formatted financial response with units and scale`, `reporting period stated explicitly`, `absolute and percentage deltas for comparisons`, … (+5) |
| `skills/subskills/financial_statement_analyzer.md` | Defines a financial statement analyzer skill that parses income statements, balance sheets, and c… | `financial_statement_analyzer` |
| `skills/subskills/format_transformer.md` | This file defines a skill specification for a format transformer that converts documents between… | `format_transformer skill`, `converted file in target format`, `log of preserved and lost elements` |
| `skills/subskills/healthcare_claim_reviewer.md` | Defines a healthcare claim reviewer skill that analyzes medical insurance claims for completeness… | `healthcare_claim_reviewer` |
| `skills/subskills/image_reader.md` | Documentation file defining an image reader skill that performs OCR, visual understanding, and me… | `image_reader`, `tesseract`, `opencv`, … (+3) |
| `skills/subskills/insurance_underwriting_assistant.md` | Defines a skill specification for an insurance underwriting assistant that analyzes submissions t… | `insurance_underwriting_assistant` |
| `skills/subskills/jargon_translator.md` | Defines a skill specification for translating content between specialized technical jargon and pl… | `jargon_translator`, `translated text in target register`, `preserved_terms`, … (+4) |
| `skills/subskills/job_description_writer.md` | Defines a skill specification for an AI agent that generates job descriptions from role briefs, e… | `job_description_writer` |
| `skills/subskills/language_translator.md` | Defines the Language Translator skill specification, which translates text between languages whil… | `language_translator`, `translated text`, `back_translation_check`, … (+4) |
| `skills/subskills/legal_discovery_reviewer.md` | Defines a specialized skill for legal discovery document review, including tagging documents for… | `legal_discovery_reviewer` |
| `skills/subskills/length_transformer.md` | This file defines the 'length_transformer' skill, which focuses on expanding or compressing conte… | `length_transformer`, `rewrite`, `ratio`, … (+4) |
| `skills/subskills/market_researcher.md` | Defines the 'market_researcher' skill specification, which synthesizes comprehensive market intel… | `market_researcher` |
| `skills/subskills/meeting_analyzer.md` | Defines the 'meeting_analyzer' skill specification for extracting structured information from mee… | `meeting_analyzer` |
| `skills/subskills/meeting_notes_writer.md` | Defines the 'meeting_notes_writer' skill specification for converting raw meeting content (transc… | `meeting_notes_writer` |
| `skills/subskills/meeting_planner.md` | This file defines the 'meeting_planner' skill specification, which describes how to design struct… | `meeting_planner` |
| `skills/subskills/memo_writer.md` | This file defines the 'memo_writer' skill specification, which generates executive memos and brie… | `memo_writer` |
| `skills/subskills/methodology_advisor.md` | Defines the 'methodology_advisor' skill, which provides domain-agnostic practitioner advice for i… | `methodology_advisor` |
| `skills/subskills/news_researcher.md` | Defines the 'news_researcher' skill specification, which monitors and synthesizes news within a t… | `news_researcher` |
| `skills/subskills/onboarding_planner.md` | Defines an onboarding planner skill that generates comprehensive, structured 30-60-90 day onboard… | `onboarding_planner` |
| `skills/subskills/option_comparator.md` | This file defines the option_comparator skill, a structured decision-making tool that creates wei… | `option_comparator`, `decision_matrix`, `weighted_criteria_analysis`, … (+2) |
| `skills/subskills/pdf_content_extractor.md` | This file defines a skill specification for extracting structured content from PDF documents. It… | `pdf_content_extractor` |
| `skills/subskills/pdf_reader.md` | Defines a PDF reader skill specification that instructs an AI assistant to answer questions about… | `pdf_reader`, `delivery_risk_analyzer`, `contract_analyzer`, … (+2) |
| `skills/subskills/person_researcher.md` | Defines a person researcher skill specification that gathers and synthesizes publicly available i… | `person_researcher`, `person profile`, `career history`, … (+8) |
| `skills/subskills/pii_auditor.md` | This file defines a PII auditor skill specification that scans documents and datasets for persona… | `pii_auditor` |
| `skills/subskills/policy_analyzer.md` | This file defines a policy analyzer skill specification that translates regulatory documents and… | `policy_analyzer_skill`, `requirements register`, `control mapping`, … (+6) |
| `skills/subskills/pptx_reader.md` | This file defines a PowerPoint reader skill specification that extracts comprehensive structured… | `pptx_reader`, `read-pptx` |
| `skills/subskills/presentation_writer.md` | Defines a skill specification for an AI agent that generates professional slide deck presentation… | `presentation_writer` |
| `skills/subskills/press_release_writer.md` | Defines a skill specification for writing press releases in standard wire-service format. This fi… | `press_release_writer` |
| `skills/subskills/pricing_comparator.md` | Defines a skill specification for the 'pricing_comparator' subskill that analyzes and compares co… | `pricing_comparator`, `compare-vendors`, `research-competitor` |
| `skills/subskills/prioritization_advisor.md` | Defines a skill specification for the 'prioritization_advisor' that helps prioritize product back… | `prioritization_advisor` |
| `skills/subskills/procurement_spend_analyzer.md` | This file defines a skill specification for analyzing procurement spend data. It provides structu… | `procurement_spend_analyzer` |
| `skills/subskills/project_planner.md` | This file defines a skill specification for the 'project_planner' capability, which generates com… | `project_planner skill specification`, `plan-rollout`, `decide-risk`, … (+3) |
| `skills/subskills/proposal_writer.md` | Defines a skill specification for generating formal client proposals, Statements of Work (SOWs),… | `proposal_writer` |
| `skills/subskills/quiz_generator.md` | This file defines a skill specification for generating educational assessments (quizzes, exams) f… | `quiz_generator`, `assessment_metadata`, `objectives_coverage`, … (+2) |
| `skills/subskills/regulation_researcher.md` ⚠️ | This file defines a subskill for researching regulations. It likely contains documentation or con… | `regulation_researcher` |
| `skills/subskills/report_writer.md` ⚠️ | This file documents the 'report_writer' subskill, which is responsible for generating structured… | `report_writer` |
| `skills/subskills/resume_analyzer.md` ⚠️ | This file provides documentation or configuration for a resume analysis subskill. It likely defin… | `resume_analyzer` |
| `skills/subskills/rfp_analyzer.md` ⚠️ | This file defines the RFP (Request for Proposal) Analyzer skill, which extracts and structures in… | `rfp_analyzer` |
| `skills/subskills/risk_advisor.md` ⚠️ | This file defines the Risk Advisor subskill, which analyzes proposed actions for potential risks,… | `risk_advisor` |
| `skills/subskills/rollout_planner.md` ⚠️ | This markdown file documents the rollout_planner subskill, which is responsible for planning phas… | `rollout_planner` |
| `skills/subskills/security_reviewer.md` ⚠️ | This file defines a security reviewer subskill responsible for reviewing code for security vulner… | `security_reviewer` |
| `skills/subskills/spreadsheet_analyzer.md` ⚠️ | This file defines the specifications and capabilities of a spreadsheet analyzer subskill, which p… | `spreadsheet_analyzer` |
| `skills/subskills/stakeholder_communicator.md` | This file defines a skill for AI agents to generate tailored, multi-stakeholder communications. I… | `stakeholder_communicator`, `stakeholder_map`, `per-stakeholder message`, … (+3) |
| `skills/subskills/status_communicator.md` | This file defines a skill for generating executive-level status reports in Bottom Line Up Front (… | `status_communicator`, `status report`, `BLUF-style status update` |
| `skills/subskills/style_transformer.md` | Defines a style transformation subskill that rewrites text in different tones, voices, registers,… | `style_transformer` |
| `skills/subskills/summary_writer.md` | Defines the summary_writer subskill that compresses source material (PDFs, documents, webpages, a… | `summary_writer`, `summary at requested depth`, `one_line summary`, … (+7) |
| `skills/subskills/survey_analyzer.md` | Defines a skill for analyzing open-ended survey responses by extracting themes, sentiment, repres… | `survey_analyzer` |
| `skills/subskills/tax_document_extractor.md` | Defines a skill for extracting tax-relevant fields from source documents (PDFs, images) into stru… | `tax_document_extractor` |
| `skills/subskills/ticket_creator.md` | Defines the ticket_creator subskill responsible for creating tickets in work-tracking systems (Ji… | `ticket_creator` |
| `skills/subskills/topic_researcher.md` | Defines a research agent that conducts comprehensive, evidence-based investigation on any topic.… | `topic_researcher` |
| `skills/subskills/training_content_generator.md` | This file defines a skill for generating comprehensive structured training content for adult lear… | `training_content_generator` |
| `skills/subskills/travel_planner.md` | Defines a travel planning skill that builds complete business trip itineraries including flights,… | `travel_planner skill`, `per-day itinerary`, `flight confirmations`, … (+8) |
| `skills/subskills/update_poster.md` | Defines a subskill for posting formatted messages to multiple chat platforms (Slack, Teams, Disco… | `update_poster`, `post formatted messages`, `chat platform posting`, … (+3) |
| `skills/subskills/vendor_advisor.md` | Defines a vendor advisor skill that scores and selects vendors from a shortlist using weighted mu… | `vendor_advisor` |
| `skills/subskills/vendor_comparator.md` | This file defines a vendor comparison subskill that evaluates 2-8 vendor proposals side-by-side a… | `vendor_comparator`, `comparison matrix`, `TCO calculations`, … (+3) |
| `skills/subskills/video_reader.md` | Defines the video_reader skill which transcribes video content, extracts visual elements (key fra… | `video_reader` |
| `skills/subskills/webpage_reader.md` | Defines the webpage_reader subskill specification for scraping web pages and converting them to s… | `webpage_reader`, `clean Markdown content`, `title/byline/publish date`, … (+7) |
| `skills/subskills/xlsx_reader.md` | This file defines a skill for parsing Excel spreadsheet files (.xlsx), extracting comprehensive w… | `xlsx_reader`, `cell values with types`, `formulas as text`, … (+11) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/skills__subskills.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
