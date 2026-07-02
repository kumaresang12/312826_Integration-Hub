# Module — `skills/subskills` (LLD)

The `skills/subskills` directory is a composition root for a classifier-driven subskill loader that extends the base `ask_mode.md` capability with 68 domain-specific specializations—ranging from `audit_workpaper_drafter` and `banking_kyc_checker` to `architecture_advisor` and `bias_auditor`. Each markdown file is a self-contained instruction augmentation: the `SubskillClassifier` applies the template in `_classifier_prompt.md` to select the appropriate subskill, then appends its body to the system prompt at runtime. This delegation architecture keeps the core skill definition lightweight while enabling deep vertical capability across research, compliance, writing, analysis, and transformation domains.

The module exhibits zero fan-in and fan-out within the codebase; it is consumed by a higher-layer orchestrator (not visible in this dependency graph) that invokes the loader logic, while the subskills themselves declare cross-references to sibling specialists they may delegate to during multi-turn composition. The `_config.json` codifies confidence thresholds, fast-path triggers, and per-base-skill allow lists that govern which subskills are eligible for a given context, effectively serving as the loader's dispatch policy. With 93 files and no degraded modules, the catalog has grown organically; reviewers should note that the coupling surface is entirely prompt-based—subskills compose through natural-language delegation rather than programmatic dependency.

For the complete file manifest and individual subskill purposes, consult the **Codebase Guide** entry for `skills/subskills`, which enumerates all markdown descriptors and their intent boundaries.

## Responsibility

Defines the catalog of domain-specific subskills that are dynamically composed on top of the base `ask_mode.md` skill by a classifier-driven loader. Each markdown file specifies a self-contained subskill (research, analysis, writing, reading/parsing, planning, compliance, communication, transformation, etc.) with its purpose, inputs/outputs, and cross-references to sibling subskills it may delegate to. The module also contains the loader's supporting artifacts: `_classifier_prompt.md` (LLM prompt template for intent-to-subskill classification) and `_config.json` (confidence thresholds, fast-path triggers, composition rules, and per-base-skill allow lists). The `README.md` documents the overall architecture — how a `SubskillClassifier` picks a subskill and appends its body to the composed system prompt.

## At a glance

| Dimension | Value |
|---|---|
| Files | 93 |
| Public surface | 68 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `_classifier_prompt.md`
- `_config.json`
- `README.md`
- `ask_mode.md (base)`
- `audio_reader`
- `audit_workpaper_drafter`
- `announcement_communicator`
- `architecture_advisor`
- `banking_kyc_checker`
- `bias_auditor`
- `buy_vs_build_advisor`
- `capability_advisor`
- `citation_verifier`
- `claim_verifier`
- `clinical_trial_protocol_reviewer`
- `code_reviewer`
- `company_researcher`
- `competitor_researcher`
- `compliance_auditor`
- `concept_explainer`
- `contract_analyzer`
- `contract_term_extractor`
- `crisis_communicator`
- `crm_updater`
- `data_cleaner`
- `data_extractor`
- `delivery_risk_analyzer`
- `document_comparator`
- `document_explainer`
- `document_filer`
- `docx_reader`
- `email_reader`
- `email_sender`
- `email_writer`
- `event_planner`
- `feedback_analyzer`
- `financial_analyzer`
- `financial_statement_analyzer`
- `format_transformer`
- `healthcare_claim_reviewer`
- _… and 28 more._

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `skills/subskills/README.md` | This README describes an architecture for dynamically loading domain-specific subskills on top of… | `SubskillClassifier`, `SUMMARIZATION_MODEL`, `selected subskill name`, … (+1) |
| `skills/subskills/_classifier_prompt.md` | This file serves as a template prompt for a classifier LLM that analyzes user intent and selects… | `classifier_prompt_template` |
| `skills/subskills/_config.json` | This configuration file defines runtime settings for the dynamic subskill loader system, includin… | `enabled`, `confidence_threshold`, `timeout_seconds`, … (+3) |
| `skills/subskills/announcement_communicator.md` | This file defines a subskill for planning and executing internal corporate announcements across v… | `announcement_communicator` |
| `skills/subskills/architecture_advisor.md` | This file defines the architecture_advisor subskill, which provides senior solution architect gui… | `architecture_advisor` |
| `skills/subskills/audio_reader.md` | This file documents a subskill that transcribes and diarizes audio files, producing speaker-label… | `audio_reader` |
| `skills/subskills/audit_workpaper_drafter.md` | Defines a skill for drafting comprehensive audit workpapers from source data, covering risk asses… | `audit_workpaper_drafter` |
| `skills/subskills/banking_kyc_checker.md` | Defines a skill specification for comprehensive KYC (Know Your Customer) document verification. C… | `banking_kyc_checker`, `identity verification status`, `address verification status`, … (+7) |
| `skills/subskills/bias_auditor.md` | This file defines a 'bias_auditor' skill specification for scanning various content types (text,… | `bias_auditor`, `findings register`, `pattern-level recommendations`, … (+3) |
| `skills/subskills/buy_vs_build_advisor.md` | This file defines a skill for performing structured buy-vs-build analysis. It guides decision-mak… | `buy_vs_build_advisor` |
| `skills/subskills/capability_advisor.md` | Defines a skill specification for answering catalog-style queries about enterprise capabilities,… | `capability_advisor` |
| `skills/subskills/citation_verifier.md` | Defines a skill specification for verifying citations in academic and research documents by retri… | `citation_verifier` |
| `skills/subskills/claim_verifier.md` | This file defines a claim verification skill for fact-checking documents by validating every quan… | `claim_verifier`, `verification_report`, `claim_register`, … (+6) |
| `skills/subskills/clinical_trial_protocol_reviewer.md` | This file defines a skill for comprehensively reviewing clinical trial protocols against multiple… | `clinical_trial_protocol_reviewer`, `SPIRIT completeness assessment`, `findings register`, … (+8) |
| `skills/subskills/code_reviewer.md` | Defines a code reviewer subskill specification that provides senior-level code review feedback on… | `code_reviewer` |
| `skills/subskills/company_researcher.md` | Defines a company researcher subskill specification that produces structured, cited company profi… | `company_researcher subskill`, `structured company profile`, `identity and business model`, … (+9) |
| `skills/subskills/competitor_researcher.md` | Defines a competitor researcher subskill that generates comprehensive competitive intelligence te… | `competitor_researcher` |
| `skills/subskills/compliance_auditor.md` | Defines a compliance auditor subskill specification that evaluates documents, systems, processes,… | `compliance_auditor` |
| `skills/subskills/concept_explainer.md` | Defines a concept explainer subskill that provides calibrated explanations of any concept tailore… | `concept_explainer`, `calibrated explanation`, `spine (1-3 key ideas)`, … (+5) |
| `skills/subskills/contract_analyzer.md` | Defines a contract analyzer subskill specification that extracts and answers questions about comm… | `contract_analyzer` |
| `skills/subskills/contract_term_extractor.md` | Defines a contract term extractor subskill that parses various contract types (MSA, SOW, NDA, lic… | `contract_term_extractor` |
| `skills/subskills/crisis_communicator.md` | This file defines a crisis communicator subskill responsible for generating comprehensive crisis… | `crisis_communicator` |
| `skills/subskills/crm_updater.md` | This file defines a CRM updater skill that logs sales and customer activity to various CRM system… | `crm_updater` |
| `skills/subskills/data_cleaner.md` | Defines a data cleaning subskill that standardizes and validates messy datasets by fixing encodin… | `data_cleaner` |
| `skills/subskills/data_extractor.md` | This file defines a data extraction subskill that converts unstructured documents (invoices, cont… | `data_extractor` |
| `skills/subskills/delivery_risk_analyzer.md` | This file defines the specification for a delivery risk analyzer that evaluates in-flight engagem… | `delivery_risk_analyzer` |
| `skills/subskills/document_comparator.md` | This file defines the document_comparator skill, which performs semantic comparison of two docume… | `document_comparator` |
| `skills/subskills/document_explainer.md` | This file defines the document_explainer subskill, which guides readers through complex documents… | `document_explainer` |
| `skills/subskills/document_filer.md` | Defines the document_filer subskill for filing documents into document management systems (ShareP… | `document_filer` |
| `skills/subskills/docx_reader.md` | This file defines a subskill for parsing Microsoft Word documents (.docx, .doc) while preserving… | `docx_reader` |
| `skills/subskills/email_reader.md` | Defines a subskill for parsing email files and threads, extracting structured components like hea… | `email_reader` |
| `skills/subskills/email_sender.md` | This file defines an email sender subskill that handles drafting and sending emails through vario… | `email_sender`, `send_id`, `status`, … (+5) |
| `skills/subskills/email_writer.md` | This file defines an email writing skill that generates professional emails with appropriate tone… | `email_writer` |
| `skills/subskills/event_planner.md` | Defines a comprehensive event planning framework for organizing conferences, summits, offsites, a… | `event`, `objective`, `success_metrics`, … (+10) |
| `skills/subskills/feedback_analyzer.md` | This file defines a feedback analysis skill that synthesizes customer feedback from multiple chan… | `feedback_analyzer`, `scope`, `executive_summary`, … (+1) |
| `skills/subskills/financial_analyzer.md` | This file defines a financial analysis skill that processes financial data (forecasts, revenue, m… | `financial_analyzer` |
| `skills/subskills/financial_statement_analyzer.md` | This file defines a financial statement analyzer skill that parses financial documents (income st… | `financial_statement_analyzer` |
| `skills/subskills/format_transformer.md` | Defines the format_transformer subskill responsible for converting documents between various form… | `format_transformer`, `source_format`, `target_format`, … (+4) |
| `skills/subskills/healthcare_claim_reviewer.md` | This file defines a healthcare claim reviewer skill that analyzes medical insurance claims for co… | `healthcare_claim_reviewer`, `claim_risk_score`, `findings`, … (+3) |
| `skills/subskills/image_reader.md` | This file defines an image reading skill that performs OCR and visual understanding on various im… | `image_reader`, `text`, `blocks`, … (+6) |
| `skills/subskills/insurance_underwriting_assistant.md` | This file defines a skill for processing insurance submissions by extracting and structuring unde… | `insurance_underwriting_assistant` |
| `skills/subskills/jargon_translator.md` | This file defines a skill for translating content between technical/specialized jargon and plain… | `jargon_translator` |
| `skills/subskills/job_description_writer.md` | This file defines a subskill for generating comprehensive, inclusive, and legally-compliant job d… | `job_description_writer` |
| `skills/subskills/language_translator.md` | Defines a language translation skill that converts text between languages while preserving meanin… | `language_translator`, `translation`, `back_translation_check`, … (+3) |
| `skills/subskills/legal_discovery_reviewer.md` | This file defines a legal discovery reviewer skill that performs automated first-pass document re… | `legal_discovery_reviewer` |
| `skills/subskills/length_transformer.md` | This file defines a content transformation skill that expands or compresses text to meet specific… | `length_transformer` |
| `skills/subskills/market_researcher.md` | Defines a structured methodology for conducting comprehensive market research, covering market si… | `market_researcher`, `market sizing methodology`, `competitive analysis framework`, … (+3) |
| `skills/subskills/meeting_analyzer.md` | Defines a subskill for extracting and analyzing structured data from meeting content (transcripts… | `meeting_analyzer` |
| `skills/subskills/meeting_notes_writer.md` | This file defines a subskill for generating shareable structured meeting notes from various input… | `meeting_notes_writer` |
| `skills/subskills/meeting_planner.md` | This file defines the meeting_planner subskill, which structures productive meetings by creating… | `meeting_planner` |
| `skills/subskills/memo_writer.md` | Defines a skill for generating executive memos (1-3 pages) with Bottom Line Up Front (BLUF) struc… | `memo_writer`, `write-report`, `write-summary`, … (+2) |
| `skills/subskills/methodology_advisor.md` | Defines a methodology advisor skill that provides domain-agnostic, practitioner-level guidance fo… | `methodology_advisor` |
| `skills/subskills/news_researcher.md` | Defines the News Researcher subskill responsible for monitoring and synthesizing time-windowed ne… | `news_researcher` |
| `skills/subskills/onboarding_planner.md` | This file defines a skill for generating comprehensive, structured onboarding plans for new hires… | `onboarding_planner` |
| `skills/subskills/option_comparator.md` | Defines a subskill for comparing multiple options by building a structured decision matrix with w… | `decision_matrix`, `scores_per_option`, `ranking`, … (+5) |
| `skills/subskills/pdf_content_extractor.md` | This file defines a skill for extracting structured content from PDF documents, including text, t… | `pdf_content_extractor` |
| `skills/subskills/pdf_reader.md` | Defines a subskill for answering user questions about PDF or document content by extracting, summ… | `pdf_reader` |
| `skills/subskills/person_researcher.md` | Defines a skill for researching individuals from public sources to create structured, cited profi… | `person_researcher`, `identity_and_current_role`, `career_history`, … (+8) |
| `skills/subskills/pii_auditor.md` | Defines a PII auditor skill that scans documents and datasets for personal data, sensitive identi… | `pii_auditor` |
| `skills/subskills/policy_analyzer.md` | This file defines a policy analyzer skill that processes regulatory documents and compliance stan… | `policy_analyzer`, `requirements_register`, `control_mapping`, … (+6) |
| `skills/subskills/pptx_reader.md` | Defines a skill for extracting structured content from PowerPoint (.pptx) files, including metada… | `pptx_reader`, `read-pptx` |
| `skills/subskills/presentation_writer.md` | Defines a presentation_writer subskill that converts source material (notes, specs, reports, tran… | `presentation_writer` |
| `skills/subskills/press_release_writer.md` | This file provides comprehensive guidelines and templates for writing press releases in standard… | `press release document`, `formatted announcement template`, `wire-service ready text` |
| `skills/subskills/pricing_comparator.md` | This file defines a skill for analyzing and comparing pricing structures across competitors. It e… | `pricing_comparator` |
| `skills/subskills/prioritization_advisor.md` | This file defines a prioritization advisor skill that ranks and prioritizes backlog items using c… | `prioritization_advisor` |
| `skills/subskills/procurement_spend_analyzer.md` | Provides a procurement spend analysis subskill that categorizes and analyzes spending data to ide… | `procurement_spend_analyzer` |
| `skills/subskills/project_planner.md` | Defines a project planning subskill that generates comprehensive project plans from briefs, inclu… | `project_planner`, `plan-rollout`, `decide-risk`, … (+3) |
| `skills/subskills/proposal_writer.md` | This file defines the proposal_writer subskill responsible for drafting comprehensive client-faci… | `proposal_writer` |
| `skills/subskills/quiz_generator.md` | This file defines a quiz generator skill that creates assessments from learning material. It prod… | `quiz_generator`, `question bank`, `answer key with rationale`, … (+5) |
| `skills/subskills/regulation_researcher.md` | This file defines the regulation_researcher skill, which identifies and summarizes applicable reg… | `regulation_researcher` |
| `skills/subskills/report_writer.md` | This file defines the report_writer subskill, which generates comprehensive business reports (10–… | `report_writer` |
| `skills/subskills/resume_analyzer.md` | This file defines a resume analyzer skill that evaluates candidate CVs and resumes against job re… | `resume_analyzer`, `Candidate profile`, `Requirement match matrix`, … (+3) |
| `skills/subskills/rfp_analyzer.md` | This file defines the RFP Analyzer subskill, which parses and decomposes Request for Proposal (RF… | `rfp_analyzer` |
| `skills/subskills/risk_advisor.md` | This file defines a risk advisor subskill that produces structured risk assessments. It generates… | `risk_advisor` |
| `skills/subskills/rollout_planner.md` | Documents a subskill for designing phased rollout plans for change initiatives, covering pilots,… | `rollout_planner` |
| `skills/subskills/security_reviewer.md` | Defines a security reviewer skill that performs comprehensive security assessments on code, confi… | `security_reviewer` |
| `skills/subskills/spreadsheet_analyzer.md` | Defines a spreadsheet analyzer skill that processes CSV/Excel files to extract patterns, anomalie… | `spreadsheet_analyzer`, `schema_profile`, `distribution_profiles`, … (+7) |
| `skills/subskills/stakeholder_communicator.md` | This file defines a skill for generating stakeholder-specific communications around changes or de… | `stakeholder_communicator`, `communicate-announcement` |
| `skills/subskills/status_communicator.md` | This file defines a skill for generating concise, metrics-driven status updates for leadership us… | `STATUS document format`, `RAG status indicator`, `JSON output contract` |
| `skills/subskills/style_transformer.md` | Defines a skill for transforming text style, tone, and voice while preserving meaning. Enables re… | `style-transformer`, `source_tone`, `target_tone`, … (+5) |
| `skills/subskills/summary_writer.md` | Defines a skill for compressing source material (PDFs, documents, webpages, media, etc.) into fai… | `summary_writer`, `depth levels: one_line, tldr, paragraph, executive, brief, digest`, `JSON output contract with fields: depth, audience, word_count, one_line, summary_markdown, key_facts, decisions, action_items, quotes, open_questions, sources, warnings` |
| `skills/subskills/survey_analyzer.md` | Defines a skill for analyzing open-ended survey responses by extracting themes, sentiment, repres… | `survey_analyzer` |
| `skills/subskills/tax_document_extractor.md` | This file defines a skill for extracting structured tax-relevant data from source documents like… | `tax_document_extractor` |
| `skills/subskills/ticket_creator.md` | Defines a skill for creating tickets in work-tracking systems (Jira, ServiceNow, Linear, etc.) wi… | `ticket_creator`, `Created ticket ID(s) and URL(s)`, `JSON output contract` |
| `skills/subskills/topic_researcher.md` | This file defines a skill specification for conducting comprehensive topic research. It establish… | `topic_researcher skill definition` |
| `skills/subskills/training_content_generator.md` | This file defines a skill for generating comprehensive training content from source material. It… | `training_content_generator`, `course_charter`, `module_map`, … (+4) |
| `skills/subskills/travel_planner.md` | Defines a travel planning skill that generates comprehensive business trip itineraries including… | `trip_itinerary_json`, `calendar_ics_file`, `preflight_checklist`, … (+2) |
| `skills/subskills/update_poster.md` | Defines a skill for posting formatted messages to chat platforms (like Slack or Teams) with featu… | `update_poster` |
| `skills/subskills/vendor_advisor.md` | Defines a vendor advisor skill that facilitates structured, multi-stakeholder vendor selection th… | `compare-vendors`, `analyze-contract` |
| `skills/subskills/vendor_comparator.md` | Defines a vendor comparison skill that evaluates multiple vendor proposals side-by-side using sco… | `vendor_comparator` |
| `skills/subskills/video_reader.md` | Defines a video reader skill that transcribes video content using multi-modal extraction techniqu… | `video_reader` |
| `skills/subskills/webpage_reader.md` | Defines the webpage_reader skill specification, which enables scraping and structuring web page c… | `webpage_reader` |
| `skills/subskills/xlsx_reader.md` | Defines a skill specification for reading and parsing XLSX spreadsheet files. It extracts compreh… | `xlsx_reader` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/skills__subskills.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
