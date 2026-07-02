# Module — `skills/subskills` (LLD)

The `skills/subskills` directory serves as a self-contained plug-in library of 93 domain-specific capability definitions, each encoded as a markdown specification with its own system prompt, input/output contract, and optional dependencies on peer subskills. The module exports a public surface of 70 symbols—including `_classifier_prompt.md`, `_config.json`, and named subskills like `pdf_reader`, `docx_reader`, `summary_writer`, `architecture_advisor`, and `announcement_communicator`—designed to be discovered and composed at runtime by an upstream Ask Mode orchestrator. The `_classifier_prompt.md` template drives a secondary LLM call that selects the single best-matching subskill from a user's natural-language intent, while `_config.json` holds confidence thresholds, fast-path triggers, allow/deny lists, and composition templates that govern the selection and splicing logic.

With zero fan-in and zero fan-out, `skills/subskills` is a true leaf module in the dependency graph: it declares no imports from other modules and no other module directly depends on it. This isolation reflects a deliberate decoupling strategy—the subskills are consumed through runtime file-system enumeration rather than static imports, allowing the catalog to grow or shrink without recompiling or updating upstream code. The trade-off is discoverability: a developer onboarding to the system must read the runtime loader's implementation to understand how these 93 specifications are actually invoked.

For the full file manifest and individual subskill purposes, consult the **Codebase Guide** entry for `skills/subskills`.

## Responsibility

Defines the catalog of domain-specific subskills that can be dynamically loaded and composed on top of a base Ask Mode skill. Each markdown file specifies a discrete capability (document readers, writers, analyzers, advisors, researchers, planners, communicators, transformers, and integrators) with its own system prompt, expected inputs/outputs, and internal dependencies on other subskills. The `_classifier_prompt.md` and `_config.json` files provide the runtime infrastructure — a classifier LLM prompt template and configuration knobs (confidence thresholds, fast-path triggers, composition templates, allow/deny lists) — used to select the single best-matching subskill from a user prompt and splice its body into the composed system prompt. As an isolated module in the graph, the subskills directory functions as a self-contained plug-in library consumed by an upstream Ask Mode orchestrator.

## At a glance

| Dimension | Value |
|---|---|
| Files | 93 |
| Public surface | 70 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `_classifier_prompt.md`
- `_config.json`
- `pdf_reader`
- `docx_reader`
- `xlsx_reader`
- `pptx_reader`
- `email_reader`
- `webpage_reader`
- `image_reader`
- `audio_reader`
- `video_reader`
- `summary_writer`
- `memo_writer`
- `report_writer`
- `email_writer`
- `presentation_writer`
- `press_release_writer`
- `proposal_writer`
- `meeting_notes_writer`
- `job_description_writer`
- `contract_analyzer`
- `financial_analyzer`
- `financial_statement_analyzer`
- `spreadsheet_analyzer`
- `feedback_analyzer`
- `survey_analyzer`
- `meeting_analyzer`
- `resume_analyzer`
- `rfp_analyzer`
- `policy_analyzer`
- `delivery_risk_analyzer`
- `procurement_spend_analyzer`
- `risk_advisor`
- `architecture_advisor`
- `methodology_advisor`
- `capability_advisor`
- `vendor_advisor`
- `buy_vs_build_advisor`
- `prioritization_advisor`
- `topic_researcher`
- _… and 30 more._

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `skills/subskills/README.md` | Documentation file explaining the architecture for dynamically loading domain-specific subskills… | `composed_system_prompt_with_subskill_body`, `subskill_selection_decision`, `classifier_confidence_score` |
| `skills/subskills/_classifier_prompt.md` | This file contains the system prompt template for a subskill classifier LLM. The classifier reads… | `classifier_prompt_template` |
| `skills/subskills/_config.json` | This JSON configuration file defines runtime parameters for the dynamic subskill loader system. I… | `classifier_behavior_knobs`, `fast_path_configuration`, `subskill_composition_template`, … (+1) |
| `skills/subskills/announcement_communicator.md` | Defines the announcement_communicator subskill specification for drafting internal corporate anno… | `announcement_communicator` |
| `skills/subskills/architecture_advisor.md` | Defines the architecture_advisor subskill, which provides context-aware system design guidance in… | `architecture_advisor`, `recommendation_with_verdict`, `trade_off_comparison_table`, … (+3) |
| `skills/subskills/audio_reader.md` | This file defines the audio_reader subskill, which transcribes and diarizes audio files from meet… | `audio_reader`, `verbatim transcript with punctuation`, `segment timestamps`, … (+10) |
| `skills/subskills/audit_workpaper_drafter.md` | This file defines the audit_workpaper_drafter skill which drafts comprehensive audit workpapers f… | `audit_workpaper_drafter` |
| `skills/subskills/banking_kyc_checker.md` | This file defines a KYC (Know Your Customer) document verification skill for banking onboarding a… | `banking_kyc_checker`, `identity verification status`, `address verification status`, … (+9) |
| `skills/subskills/bias_auditor.md` | Defines the bias_auditor subskill for scanning content across multiple bias dimensions (gender, a… | `bias_auditor` |
| `skills/subskills/buy_vs_build_advisor.md` | This file defines a subskill for conducting buy-vs-build (or build-vs-buy-vs-partner-vs-OSS) anal… | `buy_vs_build_advisor` |
| `skills/subskills/capability_advisor.md` | Defines a subskill that answers questions about enterprise capabilities, products, solutions, acc… | `capability_advisor` |
| `skills/subskills/citation_verifier.md` | Defines a citation verification skill that validates citations in documents by retrieving sources… | `citation_verifier` |
| `skills/subskills/claim_verifier.md` | This file documents a claim_verifier subskill that fact-checks documents by systematically verify… | `claim_verifier`, `claim inventory`, `verification status`, … (+7) |
| `skills/subskills/clinical_trial_protocol_reviewer.md` | This file defines a skill specification for reviewing clinical trial protocols. It evaluates prot… | `clinical_trial_protocol_reviewer` |
| `skills/subskills/code_reviewer.md` | This file defines the code_reviewer skill, which specifies how to perform comprehensive code revi… | `code_reviewer skill definition` |
| `skills/subskills/company_researcher.md` | This file defines a skill specification for researching and building comprehensive company profil… | `company_researcher` |
| `skills/subskills/competitor_researcher.md` | Defines a skill for conducting comprehensive competitive analysis, producing structured teardowns… | `competitor_researcher` |
| `skills/subskills/compliance_auditor.md` | Defines a structured compliance auditor skill that evaluates an organization's controls against m… | `compliance_auditor` |
| `skills/subskills/concept_explainer.md` | Defines a 'concept explainer' skill template that provides structured, level-appropriate explanat… | `concept_explainer`, `level`, `time_budget`, … (+7) |
| `skills/subskills/contract_analyzer.md` | Defines a skill specification for analyzing commercial and legal contract content. The skill hand… | `contract_analyzer` |
| `skills/subskills/contract_term_extractor.md` | This file defines a skill specification for extracting and analyzing contract terms from various… | `contract_term_extractor` |
| `skills/subskills/crisis_communicator.md` | This file defines a crisis communication framework that generates structured outputs (holding sta… | `holding_statement`, `internal_prebrief`, `customer_notification_draft`, … (+7) |
| `skills/subskills/crm_updater.md` | This file defines a CRM integration skill that automatically logs various business activities (me… | `crm_updater` |
| `skills/subskills/data_cleaner.md` | Defines a data cleaning skill that standardizes messy spreadsheets and lists by fixing encodings,… | `data_cleaner` |
| `skills/subskills/data_extractor.md` | Defines the data_extractor subskill that extracts structured data from unstructured documents (in… | `data_extractor` |
| `skills/subskills/delivery_risk_analyzer.md` | This file defines a delivery risk analyzer subskill that monitors in-flight engagements across mu… | `delivery_risk_analyzer` |
| `skills/subskills/document_comparator.md` | Provides semantic document comparison functionality that identifies meaningful changes between tw… | `document_comparator`, `analyze-contract`, `analyze-policy`, … (+4) |
| `skills/subskills/document_explainer.md` | This file defines a skill for explaining complex documents (contracts, specs, regulations, papers… | `document_explainer` |
| `skills/subskills/document_filer.md` | Defines the document_filer subskill responsible for filing documents to various document manageme… | `document_filer` |
| `skills/subskills/docx_reader.md` | This file specifies the requirements and API for parsing Microsoft Word documents (.docx, .doc),… | `docx_reader` |
| `skills/subskills/email_reader.md` | This file specifies the email_reader subskill for parsing various email formats (.eml, .msg, .mbo… | `email_reader` |
| `skills/subskills/email_sender.md` | Defines the specification and interface for an email sending subskill that supports multiple prov… | `send confirmation JSON`, `send_id`, `status`, … (+4) |
| `skills/subskills/email_writer.md` | Defines a specification for an email writer skill that generates professional emails with appropr… | `email_writer` |
| `skills/subskills/event_planner.md` | Defines a comprehensive specification for event planning documentation, outlining required sectio… | `event_planner_specification`, `structured_event_plan`, `event_charter`, … (+10) |
| `skills/subskills/feedback_analyzer.md` | Defines a specification for analyzing and clustering customer feedback from multiple sources (sup… | `feedback_analyzer`, `theme_tree`, `structured_theme_output` |
| `skills/subskills/financial_analyzer.md` | This file defines conventions and formatting rules for conducting financial analysis, covering fo… | `financial_analyzer`, `formatted financial analysis with units`, `financial KPI analysis` |
| `skills/subskills/financial_statement_analyzer.md` | Defines a specification for analyzing financial statements by parsing income statements, balance… | `financial_statement_analyzer`, `structured financial analysis JSON`, `read-pdf`, … (+1) |
| `skills/subskills/format_transformer.md` | Documents the format_transformer skill, which provides capabilities for converting documents betw… | `format_transformer`, `convert_document`, `conversion_log`, … (+1) |
| `skills/subskills/healthcare_claim_reviewer.md` | Documents the healthcare_claim_reviewer skill, which reviews medical/healthcare insurance claims… | `healthcare_claim_reviewer` |
| `skills/subskills/image_reader.md` | Documents the image_reader skill, which provides OCR and visual understanding capabilities for va… | `image_reader` |
| `skills/subskills/insurance_underwriting_assistant.md` | Documents the insurance_underwriting_assistant skill, which structures insurance submissions (com… | `insurance_underwriting_assistant` |
| `skills/subskills/jargon_translator.md` | Documents the jargon_translator skill specification for transforming content between specialized… | `jargon_translator`, `translate text between registers`, `preserve_terms with justifications`, … (+4) |
| `skills/subskills/job_description_writer.md` | Documents the job_description_writer skill, which generates structured, inclusive, and legally-co… | `job_description_writer` |
| `skills/subskills/language_translator.md` | Documents the language_translator skill, which provides cross-language translation capabilities w… | `language_translator` |
| `skills/subskills/legal_discovery_reviewer.md` | This file documents the legal_discovery_reviewer skill, which performs first-pass document review… | `legal_discovery_reviewer` |
| `skills/subskills/length_transformer.md` | Defines a length transformation skill that expands or compresses content while preserving meaning… | `length_transformer`, `rewrite`, `direction`, … (+7) |
| `skills/subskills/market_researcher.md` | Defines a market research skill that synthesizes comprehensive market intelligence including sizi… | `market_researcher`, `market sizing`, `growth projections`, … (+8) |
| `skills/subskills/meeting_analyzer.md` | This file defines a skill specification for analyzing meeting transcripts or recordings. It extra… | `meeting_analyzer` |
| `skills/subskills/meeting_notes_writer.md` | Defines a skill module for converting raw meeting content (audio, video, or transcripts) into str… | `meeting_notes_writer` |
| `skills/subskills/meeting_planner.md` | This file defines a meeting planner skill that designs structured meeting agendas with timing, pr… | `meeting_planner` |
| `skills/subskills/memo_writer.md` | Defines a skill for generating executive memos and briefing notes using a BLUF (Bottom Line Up Fr… | `memo_writer` |
| `skills/subskills/methodology_advisor.md` | Defines a skill specification for a methodology advisor that provides practitioner-focused guidan… | `methodology_advisor`, `situation summary`, `preventive methods`, … (+5) |
| `skills/subskills/news_researcher.md` | Defines a skill specification for a news researcher that monitors topics, synthesizes news from m… | `news_researcher skill`, `digest format`, `story clusters`, … (+5) |
| `skills/subskills/onboarding_planner.md` | Generates comprehensive, structured onboarding plans for new hires across multiple timeframes (pr… | `onboarding_planner`, `pre_start_checklist`, `week_1_schedule`, … (+7) |
| `skills/subskills/option_comparator.md` | Defines a systematic decision matrix framework for evaluating and comparing multiple named altern… | `option_comparator`, `compare-vendors`, `decide-buy-vs-build`, … (+1) |
| `skills/subskills/pdf_content_extractor.md` | This file documents a PDF content extraction skill that handles comprehensive parsing of PDF docu… | `pdf_content_extractor` |
| `skills/subskills/pdf_reader.md` | A skill module that enables reading, summarizing, extracting structured data from, and answering… | `pdf_reader` |
| `skills/subskills/person_researcher.md` | Provides a person research capability that profiles individuals from public sources for legitimat… | `person_researcher` |
| `skills/subskills/pii_auditor.md` | Defines a PII auditor skill that scans documents and datasets for personal identifiable informati… | `pii_auditor` |
| `skills/subskills/policy_analyzer.md` | This file defines a policy analyzer subskill that translates external regulatory and standards do… | `policy_analyzer` |
| `skills/subskills/pptx_reader.md` | This file defines a PowerPoint reader subskill that extracts comprehensive structured content fro… | `pptx_reader`, `metadata`, `slides`, … (+4) |
| `skills/subskills/presentation_writer.md` | Documents the presentation_writer subskill for generating professional slide decks from source ma… | `presentation_writer`, `write-summary`, `write-report`, … (+6) |
| `skills/subskills/press_release_writer.md` | Defines the skill specification for writing press releases in standard wire-service format, cover… | `press_release_writer skill specification` |
| `skills/subskills/pricing_comparator.md` | Documents a skill for performing competitive pricing analysis across vendors. It defines how to c… | `pricing_comparator`, `compare-vendors`, `research-competitor` |
| `skills/subskills/prioritization_advisor.md` | Documents a prioritization advisor skill that applies configurable scoring frameworks (RICE, MoSC… | `prioritization_advisor`, `RICE`, `MoSCoW`, … (+8) |
| `skills/subskills/procurement_spend_analyzer.md` | Documents a subskill for analyzing procurement spend data to identify cost savings, maverick spen… | `procurement_spend_analyzer` |
| `skills/subskills/project_planner.md` | Documents a comprehensive project planning methodology that produces structured project artifacts… | `project charter`, `stakeholder map with RACI`, `phase/workstream breakdown`, … (+10) |
| `skills/subskills/proposal_writer.md` | Documents the methodology for creating comprehensive client-facing proposals and Statements of Wo… | `proposal_writer`, `write-report` |
| `skills/subskills/quiz_generator.md` | Documents the quiz_generator subskill which creates assessments from learning material. It specif… | `quiz_generator`, `question bank generation`, `answer key generation`, … (+4) |
| `skills/subskills/regulation_researcher.md` | This file defines a regulation researcher skill that finds and summarizes applicable regulations… | `regulation_researcher` |
| `skills/subskills/report_writer.md` | This file defines a skill for generating comprehensive business reports in multiple formats (mark… | `report_writer` |
| `skills/subskills/resume_analyzer.md` | Provides a resume/CV analysis skill that scores candidates against job requirements by evaluating… | `resume_analyzer` |
| `skills/subskills/rfp_analyzer.md` | This file defines the rfp_analyzer subskill, which decomposes Request for Proposal (RFP) document… | `rfp_analyzer`, `compliance matrix`, `evaluation crosswalk`, … (+5) |
| `skills/subskills/risk_advisor.md` | This file documents the Risk Advisor subskill, which performs comprehensive risk assessments by i… | `risk register`, `risk scoring`, `mitigation assignments`, … (+3) |
| `skills/subskills/rollout_planner.md` | Defines a skill for designing comprehensive phased rollout plans for change initiatives, covering… | `rollout_planner` |
| `skills/subskills/security_reviewer.md` | This file defines a security reviewer subskill that analyzes code, configuration, and architectur… | `security_reviewer` |
| `skills/subskills/spreadsheet_analyzer.md` | This file defines the spreadsheet_analyzer subskill, which examines tabular data to discover patt… | `spreadsheet_analyzer` |
| `skills/subskills/stakeholder_communicator.md` | Defines a skill template for generating stakeholder-specific communications strategies, including… | `stakeholder_map`, `messages`, `sequencing`, … (+2) |
| `skills/subskills/status_communicator.md` | Defines a skill specification for generating concise leadership status updates. The skill produce… | `status_communicator`, `status report format`, `RAG status methodology` |
| `skills/subskills/style_transformer.md` | Defines a skill specification for transforming the style, tone, and register of content to suit d… | `style_transformer`, `rewritten text`, `preserved_facts`, … (+2) |
| `skills/subskills/summary_writer.md` | Defines a skill module for compressing various source materials (PDFs, documents, web pages, audi… | `summary_writer`, `one_line`, `key_facts`, … (+6) |
| `skills/subskills/survey_analyzer.md` | This file defines a skill specification for analyzing open-ended survey responses. It synthesizes… | `survey_analyzer` |
| `skills/subskills/tax_document_extractor.md` | Defines a skill specification for extracting structured tax data from various source documents (W… | `tax_document_extractor` |
| `skills/subskills/ticket_creator.md` | This file defines a skill specification for creating tickets in various work-tracking systems (Ji… | `ticket_creator` |
| `skills/subskills/topic_researcher.md` | This file defines a comprehensive research skill that conducts deep, evidence-based investigation… | `topic_researcher` |
| `skills/subskills/training_content_generator.md` | This file defines a skill for generating comprehensive training content from source materials, in… | `training_content_generator` |
| `skills/subskills/travel_planner.md` | This file defines a travel planning subskill that creates comprehensive business trip itineraries… | `travel_planner` |
| `skills/subskills/update_poster.md` | Defines the 'update_poster' skill for posting formatted messages to various chat platforms (Slack… | `update_poster` |
| `skills/subskills/vendor_advisor.md` | This file defines a vendor advisor skill that performs multi-stakeholder weighted scoring and sen… | `vendor_advisor` |
| `skills/subskills/vendor_comparator.md` | Defines a subskill for comparing vendor proposals through structured analysis of capabilities, pr… | `vendor_comparator` |
| `skills/subskills/video_reader.md` | This file defines a video reader skill that transcribes video files and extracts comprehensive mu… | `video_reader` |
| `skills/subskills/webpage_reader.md` | This file defines a webpage reader subskill that scrapes and structures web page content from URL… | `webpage_reader` |
| `skills/subskills/xlsx_reader.md` | This file defines a subskill for parsing Excel and spreadsheet files (.xlsx, .xls, .ods, .csv) to… | `xlsx_reader`, `parse_spreadsheet`, `extract_cell_values`, … (+5) |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/skills__subskills.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
