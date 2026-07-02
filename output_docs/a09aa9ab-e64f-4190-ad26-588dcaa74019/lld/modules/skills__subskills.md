# Module — `skills/subskills` (LLD)

The `skills/subskills` directory serves as the subskill catalog for Ask Mode's dynamic skill-composition system, housing 93 markdown specifications that span readers (audio, docx, email, image), writers (memo, report, proposal, presentation), analyzers (contract, financial, survey, resume), researchers (company, market, news), advisors (architecture, risk, vendor), and domain-specific workflows (KYC, healthcare claim, legal discovery). At runtime, the system matches user intent to one or more subskills via fast-path trigger matching and an LLM classifier fallback; `_config.json` defines `confidence_threshold` and `min_trigger_matches`, while `_classifier_prompt.md` supplies the prompt template that drives the classifier when triggers alone are inconclusive. Each subskill file declares its own composition template and per-base-skill allow list, enabling the loader to overlay domain capabilities onto the base Ask Mode skill without static wiring.

This module exhibits zero fan-in and zero fan-out—it declares no collaborators and no dependent modules—because the subskill loader consumes these files as data artifacts rather than importing them as code. The public surface enumerates configuration keys and representative subskill names (audio_reader, docx_reader, image_reader), signaling that discovery happens by directory scan rather than explicit symbol export. This data-driven isolation allows the catalog to grow without recompilation, but it also means tooling that relies on static import analysis will miss the runtime dependency from the skill composition layer.

For the complete file inventory and per-subskill purpose statements, see the **Codebase Guide** entry for `skills/subskills`.

## Responsibility

This module is the subskill catalog for Ask Mode's dynamic skill-composition system. It contains a large library of markdown skill specifications (one file per subskill) covering readers (PDF, DOCX, XLSX, PPTX, image, audio, video, email, webpage), writers (email, memo, report, summary, proposal, meeting notes, press release, presentation, job description), analyzers (contract, financial, spreadsheet, feedback, survey, meeting, policy, resume, RFP, competitor, financial statement), researchers (company, competitor, market, news, person, regulation, topic), advisors (architecture, buy-vs-build, capability, methodology, prioritization, risk, vendor, rollout), transformers (format, jargon, length, style, language), planners (project, meeting, event, onboarding, travel, rollout), auditors (bias, PII, compliance, citation, claim), communicators (announcement, crisis, stakeholder, status), and domain-specific specs (KYC, healthcare claim, clinical trial, insurance underwriting, legal discovery, tax, audit workpaper, CRM/ticket/email/document/update posting). Alongside these specs, `_config.json`, `_classifier_prompt.md`, and `README.md` define the discovery, fast-path trigger matching, and LLM classifier fallback used to dynamically compose the appropriate subskill onto the base Ask Mode skill at runtime.

## At a glance

| Dimension | Value |
|---|---|
| Files | 93 |
| Public surface | 52 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `_config.json`
- `_classifier_prompt.md`
- `README.md`
- `confidence_threshold`
- `min_trigger_matches`
- `composition template`
- `per_base_skill allow list`
- `classifier_prompt_template`
- `audio_reader`
- `docx_reader`
- `email_reader`
- `image_reader`
- `pdf_reader`
- `pdf_content_extractor`
- `pptx_reader`
- `video_reader`
- `webpage_reader`
- `xlsx_reader`
- `email_writer`
- `email_sender`
- `memo_writer`
- `report_writer`
- `summary_writer`
- `proposal_writer`
- `meeting_notes_writer`
- `press_release_writer`
- `presentation_writer`
- `job_description_writer`
- `contract_analyzer`
- `contract_term_extractor`
- `financial_analyzer`
- `financial_statement_analyzer`
- `spreadsheet_analyzer`
- `feedback_analyzer`
- `survey_analyzer`
- `meeting_analyzer`
- `policy_analyzer`
- `resume_analyzer`
- `rfp_analyzer`
- `document_comparator`
- _… and 12 more._

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `skills/subskills/README.md` | Documents the dynamic subskill loading architecture for Ask Mode, explaining how domain-specific… | `subskill discovery rules`, `composition format`, `fast-path trigger matching logic`, … (+1) |
| `skills/subskills/_classifier_prompt.md` | This file contains the system prompt template used by the SubskillClassifier LLM to analyze user… | `classifier_prompt_template` |
| `skills/subskills/_config.json` | This configuration file controls the dynamic subskill loader's behavior, defining classifier thre… | `confidence_threshold`, `timeout_seconds`, `min_trigger_matches`, … (+2) |
| `skills/subskills/announcement_communicator.md` | This file defines a subskill for planning and executing internal company announcements (product l… | `announcement_communicator`, `pre-brief deck/memo`, `all-hands email`, … (+5) |
| `skills/subskills/architecture_advisor.md` | Defines the architecture_advisor subskill, which provides situational system-design and architect… | `architecture_advisor` |
| `skills/subskills/audio_reader.md` | This markdown file documents a workflow for transcribing and diarizing audio files from various s… | `verbatim transcript`, `segment timestamps`, `word-level timestamps`, … (+10) |
| `skills/subskills/audit_workpaper_drafter.md` | This file defines a skill specification for drafting audit workpapers from source data, supportin… | `audit_workpaper_drafter` |
| `skills/subskills/banking_kyc_checker.md` | This file defines a skill specification for banking KYC (Know Your Customer) document verificatio… | `banking_kyc_checker` |
| `skills/subskills/bias_auditor.md` | This file defines a skill specification for a bias auditor that scans content for biased language… | `bias_auditor`, `Findings`, `Pattern-level findings`, … (+1) |
| `skills/subskills/buy_vs_build_advisor.md` | Defines a skill specification for conducting structured buy-vs-build decision analysis. It provid… | `buy_vs_build_advisor` |
| `skills/subskills/capability_advisor.md` | Defines a markdown skill specification for a 'capability_advisor' that answers queries about ente… | `capability_advisor` |
| `skills/subskills/citation_verifier.md` | Documents a citation verification process that validates whether citations actually support the c… | `citation_verifier` |
| `skills/subskills/claim_verifier.md` | Defines a claim verification skill that fact-checks documents by systematically verifying every q… | `claim_verifier`, `Verification report`, `Claim register`, … (+1) |
| `skills/subskills/clinical_trial_protocol_reviewer.md` | This file defines a skill specification for reviewing clinical trial protocols. It establishes cr… | `clinical_trial_protocol_reviewer` |
| `skills/subskills/code_reviewer.md` | Defines a subskill for performing senior-level code reviews, evaluating code changes across corre… | `code_reviewer` |
| `skills/subskills/company_researcher.md` | Defines a skill specification for researching companies and building comprehensive structured pro… | `company_researcher` |
| `skills/subskills/competitor_researcher.md` | Defines a competitor research subskill that produces comprehensive competitive intelligence deliv… | `competitor_researcher`, `competitive teardown`, `battlecard`, … (+3) |
| `skills/subskills/compliance_auditor.md` | This file defines a subskill specification for conducting systematic compliance audits against re… | `compliance_auditor` |
| `skills/subskills/concept_explainer.md` | This file defines a reusable skill specification for explaining concepts at calibrated comprehens… | `concept_explainer skill specification` |
| `skills/subskills/contract_analyzer.md` | This file defines a 'contract_analyzer' subskill responsible for extracting and analyzing contrac… | `contract_analyzer` |
| `skills/subskills/contract_term_extractor.md` | This file defines a skill specification for extracting structured legal terms, obligations, and r… | `contract_term_extractor` |
| `skills/subskills/crisis_communicator.md` | Defines the crisis_communicator subskill, which generates comprehensive crisis communication mate… | `crisis_communicator` |
| `skills/subskills/crm_updater.md` | Provides functionality to log sales and customer activities (meetings, emails, calls, deal update… | `crm_updater` |
| `skills/subskills/data_cleaner.md` | This file documents a data cleaning subskill that standardizes messy spreadsheets and lists by fi… | `data_cleaner`, `cleaned dataset`, `transformation log`, … (+3) |
| `skills/subskills/data_extractor.md` | This file defines the data_extractor subskill responsible for extracting structured data from var… | `data_extractor`, `extracted rows`, `validation_failures`, … (+4) |
| `skills/subskills/delivery_risk_analyzer.md` | This file documents a skill for analyzing delivery and programme risk across active engagements.… | `delivery_risk_analyzer` |
| `skills/subskills/document_comparator.md` | Provides semantic document comparison capabilities that identify material changes in meaning betw… | `document_comparator` |
| `skills/subskills/document_explainer.md` | Defines a skill for systematically breaking down and explaining complex documents section-by-sect… | `document_explainer` |
| `skills/subskills/document_filer.md` | Defines the document filing subskill responsible for organizing and storing documents in various… | `document_filer` |
| `skills/subskills/docx_reader.md` | This file defines a skill for parsing Microsoft Word documents (.docx, .doc) and extracting their… | `docx_reader` |
| `skills/subskills/email_reader.md` | This file defines email parsing functionality to extract structured data from email files and thr… | `email_reader`, `headers`, `body`, … (+6) |
| `skills/subskills/email_sender.md` | Documentation file describing the email_sender subskill, which handles dispatching finalized emai… | `email_sender` |
| `skills/subskills/email_writer.md` | Defines the email_writer skill specification for generating professional emails across various co… | `email_writer`, `to`, `cc`, … (+7) |
| `skills/subskills/event_planner.md` | Documents the event_planner subskill, which generates comprehensive event plans covering all phas… | `event_planner` |
| `skills/subskills/feedback_analyzer.md` | This file defines a feedback analyzer subskill that synthesizes customer feedback from multiple c… | `feedback_analyzer` |
| `skills/subskills/financial_analyzer.md` | This file defines a financial analyzer subskill that provides structured formatting and reasoning… | `financial_analyzer`, `formatted financial analysis`, `comparisons with deltas`, … (+3) |
| `skills/subskills/financial_statement_analyzer.md` | This file defines a financial statement analyzer skill that parses income statements, balance she… | `financial_statement_analyzer` |
| `skills/subskills/format_transformer.md` | This file documents the format_transformer skill, which is responsible for converting documents b… | `format_transformer`, `source_format`, `target_format`, … (+4) |
| `skills/subskills/healthcare_claim_reviewer.md` | This file specifies the healthcare claim reviewer skill, which validates medical insurance claims… | `healthcare_claim_reviewer`, `claim_details`, `risk_score`, … (+4) |
| `skills/subskills/image_reader.md` | Defines the specification and interface for an image reading subskill that combines OCR and visua… | `image_reader` |
| `skills/subskills/insurance_underwriting_assistant.md` | Defines the specification for an insurance underwriting assistant skill that extracts and structu… | `insurance_underwriting_assistant` |
| `skills/subskills/jargon_translator.md` | This file specifies a jargon translation skill that converts content between specialized professi… | `jargon_translator`, `source_register`, `target_register`, … (+7) |
| `skills/subskills/job_description_writer.md` | Defines the specification and requirements for generating comprehensive job descriptions from rol… | `job_description_writer` |
| `skills/subskills/language_translator.md` | Defines the specification and structured output format for a cross-language translation subskill… | `language_translator specification`, `translation output schema with source_lang/target_lang/register/translation/back_translation_check/glossary_applied/preserved_tokens/ambiguities_flagged/warnings` |
| `skills/subskills/legal_discovery_reviewer.md` | Defines the specification for an AI subskill that performs first-pass legal discovery document re… | `legal_discovery_reviewer` |
| `skills/subskills/length_transformer.md` | This file specifies a length transformation capability for content rewriting. It defines how to e… | `length_transformer` |
| `skills/subskills/market_researcher.md` | This file defines the market_researcher subskill, which provides a comprehensive methodology for… | `market_researcher`, `structured market overview document`, `TAM/SAM/SOM sizing`, … (+6) |
| `skills/subskills/meeting_analyzer.md` | This file defines a meeting analyzer skill that processes meeting content (transcripts, recording… | `meeting_analyzer` |
| `skills/subskills/meeting_notes_writer.md` | Defines the 'meeting_notes_writer' skill specification for converting meeting transcripts, record… | `meeting_notes_writer` |
| `skills/subskills/meeting_planner.md` | Defines a skill for designing comprehensive, outcome-focused meeting agendas across various forma… | `meeting_planner` |
| `skills/subskills/memo_writer.md` | Defines a subskill for generating short (1-3 page) executive memos in BLUF (Bottom Line Up Front)… | `memo_writer`, `write-report`, `write-summary`, … (+2) |
| `skills/subskills/methodology_advisor.md` | This file defines a methodology advisor subskill that provides domain-agnostic practitioner advic… | `methodology_advisor` |
| `skills/subskills/news_researcher.md` | This file defines a news researcher subskill that monitors time-windowed news within defined topi… | `news_researcher` |
| `skills/subskills/onboarding_planner.md` | Generates comprehensive, structured new-hire onboarding plans tailored to role, level, and functi… | `onboarding_planner` |
| `skills/subskills/option_comparator.md` | Defines a reusable skill for systematically comparing multiple options using weighted criteria ma… | `option_comparator`, `decision matrix`, `ranking`, … (+4) |
| `skills/subskills/pdf_content_extractor.md` | This file defines a skill specification for extracting structured content from PDF documents, inc… | `pdf_content_extractor` |
| `skills/subskills/pdf_reader.md` | This file defines a skill specification for reading and analyzing PDF documents. It provides capa… | `pdf_reader` |
| `skills/subskills/person_researcher.md` | Defines a subskill for researching individuals from public sources to build structured, cited pro… | `person_researcher` |
| `skills/subskills/pii_auditor.md` | Defines a PII auditor skill that scans documents and datasets for personally identifiable informa… | `pii_auditor` |
| `skills/subskills/policy_analyzer.md` | This file defines a policy analyzer skill that interprets regulatory documents and compliance sta… | `policy_analyzer` |
| `skills/subskills/pptx_reader.md` | Defines the pptx_reader subskill that extracts structured content from PowerPoint presentations,… | `pptx_reader` |
| `skills/subskills/presentation_writer.md` | Defines the presentation_writer subskill responsible for converting written materials (notes, spe… | `presentation_writer` |
| `skills/subskills/press_release_writer.md` | This file defines a skill specification for drafting press releases in standard wire-service form… | `press_release_writer` |
| `skills/subskills/pricing_comparator.md` | This file defines a skill specification for performing comprehensive competitor pricing analysis.… | `pricing_comparator` |
| `skills/subskills/prioritization_advisor.md` | This file defines a prioritization advisor skill that ranks backlog items using various framework… | `prioritization_advisor` |
| `skills/subskills/procurement_spend_analyzer.md` | Defines a procurement spend analysis skill that categorizes and analyzes organizational spending… | `procurement_spend_analyzer` |
| `skills/subskills/project_planner.md` | Defines a comprehensive project planning skill that generates structured project plans including… | `project_planner` |
| `skills/subskills/proposal_writer.md` | This file defines a skill specification for generating client-facing proposals, including RFP res… | `proposal_writer` |
| `skills/subskills/quiz_generator.md` | Defines a skill specification for an AI agent that generates educational assessments and quizzes… | `quiz_generator`, `assessment`, `question_bank`, … (+4) |
| `skills/subskills/regulation_researcher.md` | Defines a skill specification for researching and summarizing regulations applicable to a given a… | `regulation_researcher`, `regulation research report`, `regulation inventory` |
| `skills/subskills/report_writer.md` | Defines the report_writer skill specification for generating comprehensive business reports (10-6… | `report_writer` |
| `skills/subskills/resume_analyzer.md` | This file defines the resume_analyzer skill, which evaluates candidate CVs and resumes against jo… | `resume_analyzer`, `Structured candidate profile`, `Requirement-by-requirement match scores`, … (+3) |
| `skills/subskills/rfp_analyzer.md` | Defines the rfp_analyzer skill for extracting and structuring information from RFP/RFI/RFQ docume… | `rfp_analyzer` |
| `skills/subskills/risk_advisor.md` | This file defines the risk_advisor skill, which identifies, scores, and prioritizes organizationa… | `risk_advisor` |
| `skills/subskills/rollout_planner.md` | Provides a structured framework for designing phased rollout plans for change initiatives. It cov… | `rollout_charter`, `pilot_design`, `wave_plan`, … (+7) |
| `skills/subskills/security_reviewer.md` | Defines the security_reviewer skill for performing security reviews, vulnerability assessments, t… | `security_reviewer` |
| `skills/subskills/spreadsheet_analyzer.md` | Defines a specialized skill for analyzing spreadsheet data (CSV/Excel), identifying patterns, ano… | `spreadsheet_analyzer` |
| `skills/subskills/stakeholder_communicator.md` | Defines the stakeholder_communicator skill that produces tailored communications for different st… | `stakeholder_communicator` |
| `skills/subskills/status_communicator.md` | This file defines a skill template for generating structured status updates (weekly, monthly, qua… | `STATUS document with TL;DR`, `progress vs plan metrics`, `wins`, … (+5) |
| `skills/subskills/style_transformer.md` | Defines a style transformation skill that rewrites content for different tones, audiences, or pur… | `style_transformer`, `rewrite`, `preserved_facts`, … (+2) |
| `skills/subskills/summary_writer.md` | This file defines a skill template for the summary_writer capability, which compresses various so… | `summary_writer`, `one_line`, `tldr`, … (+11) |
| `skills/subskills/survey_analyzer.md` | This file defines a skill template for analyzing open-ended survey responses. It extracts themes,… | `survey_analyzer` |
| `skills/subskills/tax_document_extractor.md` | Defines a skill template for extracting and structuring tax-relevant data from various source doc… | `tax_document_extractor` |
| `skills/subskills/ticket_creator.md` | This file documents the ticket_creator skill, which provides functionality for creating tickets i… | `ticket_creator skill`, `created ticket IDs and URLs`, `JSON response format with system/created/duplicates_warned_but_proceeded/failed/rollback_instructions` |
| `skills/subskills/topic_researcher.md` | Defines a skill template for the 'topic_researcher' subskill that conducts comprehensive research… | `topic_researcher` |
| `skills/subskills/training_content_generator.md` | This file defines a skill template for generating comprehensive training content from source mate… | `training_content_generator` |
| `skills/subskills/travel_planner.md` | Defines a comprehensive travel planning skill specification that orchestrates complete business t… | `travel_planner`, `complete travel itinerary`, `flight confirmations`, … (+8) |
| `skills/subskills/update_poster.md` | Defines the 'update_poster' skill responsible for posting formatted messages to various chat plat… | `update_poster` |
| `skills/subskills/vendor_advisor.md` | Defines a vendor selection framework that produces defensible, auditable decisions by scoring sho… | `compare-vendors`, `analyze-contract`, `audit-pii` |
| `skills/subskills/vendor_comparator.md` | Provides vendor comparison capabilities for evaluating 2-8 vendor proposals through structured an… | `vendor_comparator` |
| `skills/subskills/video_reader.md` | Defines a video reading skill that processes video files by transcribing audio, detecting scenes,… | `video_reader` |
| `skills/subskills/webpage_reader.md` | This file documents the webpage_reader skill, which fetches and extracts clean, structured conten… | `webpage_reader`, `read-pdf`, `read-docx`, … (+6) |
| `skills/subskills/xlsx_reader.md` | Defines a subskill for reading and parsing Excel/XLSX spreadsheet files, extracting comprehensive… | `xlsx_reader` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/skills__subskills.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
