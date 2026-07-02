# Module — `skills/subskills` (LLD)

The `skills/subskills` module is a zero-dependency catalog of 93 markdown-formatted subskill specifications that power Ask Mode's domain-aware composition layer. With zero fan-in and zero fan-out, it sits entirely outside the runtime dependency graph—subskills reference each other by string identifiers (`read-pdf`, `write-memo`) rather than code imports, enabling the classifier to compose delegation chains dynamically at prompt time. The public surface exposes 51 entries: configuration artifacts (`_config.json`, `_classifier_prompt.md`, `README.md`) that drive the LLM-based classifier and fast-path routing logic, plus shorthand names for document readers (`pdf_reader`, `docx_reader`, `xlsx_reader`, `pptx_reader`, `image_reader`, `audio_reader`, `video_reader`, `email_reader`, `webpage_reader`) and the broader taxonomy of domain analyzers, writers, planners, researchers, advisors, transformers, and vertical-industry skills covering banking KYC, healthcare claims, legal discovery, and audit workpapers.

Because this module carries no code-level collaborators, its contract is expressed entirely through markdown schema: each file is a self-contained specification defining system prompt, expected inputs/outputs, and delegation graph. The `_config.json` and `_classifier_prompt.md` files orchestrate per-mode allow/deny lists and composition templates that gate which subskills the classifier may select, making this module the single source of truth for Ask Mode's capability surface without introducing coupling to the orchestration runtime. For the complete file inventory and individual subskill purposes, see the **Codebase Guide** entry for `skills/subskills`.

## Responsibility

Defines the catalog of dynamic subskills for Ask Mode — domain-specific skill specifications that can be composed on top of a base skill when the classifier determines a user prompt matches a particular domain. Each markdown file is a self-contained subskill contract (system prompt, expected inputs/outputs, delegation graph) covering document readers (PDF, DOCX, XLSX, PPTX, image, audio, video, email, webpage), domain analyzers (contracts, financials, RFPs, resumes, compliance, security, PII, feedback), writers (memos, reports, emails, meeting notes, presentations, press releases, proposals), planners (project, rollout, event, meeting, travel, onboarding), researchers (company, competitor, market, person, topic, news, regulation), advisors (architecture, vendor, methodology, prioritization, risk, capability), transformers (style, length, format, jargon, language), and industry-specific skills (banking KYC, healthcare claims, clinical trials, insurance underwriting, tax, legal discovery, audit workpapers). Supporting files (`_config.json`, `_classifier_prompt.md`, `README.md`) configure the classifier, fast-path routing, composition templates, and per-mode allow/deny lists that orchestrate which subskills are loaded. The module is isolated in the dependency graph — subskills reference each other by name (e.g. `read-pdf`, `write-memo`) as delegation targets rather than through code imports.

## At a glance

| Dimension | Value |
|---|---|
| Files | 93 |
| Public surface | 51 symbol(s) |
| Collaborators | 0 |
| Fan-in | 0 module(s) |
| Fan-out | 0 module(s) |

## Public surface

- `_config.json`
- `_classifier_prompt.md`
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
- `contract_analyzer`
- `financial_analyzer`
- `financial_statement_analyzer`
- `spreadsheet_analyzer`
- `meeting_analyzer`
- `feedback_analyzer`
- `survey_analyzer`
- `resume_analyzer`
- `rfp_analyzer`
- `policy_analyzer`
- `delivery_risk_analyzer`
- `document_comparator`
- `document_explainer`
- `pricing_comparator`
- `vendor_comparator`
- `option_comparator`
- `memo_writer`
- `report_writer`
- `email_writer`
- `meeting_notes_writer`
- `presentation_writer`
- `press_release_writer`
- `proposal_writer`
- `summary_writer`
- `job_description_writer`
- `project_planner`
- `rollout_planner`
- `event_planner`
- _… and 11 more._

## Files in this module

| File | Purpose | Exports |
|---|---|---|
| `skills/subskills/README.md` | Documents the architecture and design for Ask Mode dynamic subskills, which are domain-specific s… | `SubskillClassifier`, `subskill system prompt composition`, `enterprise-memory context injection`, … (+1) |
| `skills/subskills/_classifier_prompt.md` | This file contains the system prompt template used to instruct an LLM to classify user requests a… | `classifier prompt template` |
| `skills/subskills/_config.json` | Configuration file that controls the dynamic subskill loader system, defining classifier settings… | `classifier`, `fast_path`, `composition`, … (+1) |
| `skills/subskills/announcement_communicator.md` | This file defines a subskill for planning and writing internal corporate announcements across var… | `announcement_communicator`, `pre-brief deck/memo`, `all-hands email`, … (+8) |
| `skills/subskills/architecture_advisor.md` | Defines the architecture_advisor subskill that provides senior solution architect guidance on sys… | `architecture_advisor` |
| `skills/subskills/audio_reader.md` | This file defines a subskill for transcribing and diarizing audio files (meetings, calls, voice n… | `audio_reader` |
| `skills/subskills/audit_workpaper_drafter.md` | This file provides a structured template and guidance for drafting audit workpapers covering risk… | `audit_workpaper_drafter` |
| `skills/subskills/banking_kyc_checker.md` | Defines a KYC (Know Your Customer) verification skill for banking and financial compliance. It pe… | `banking_kyc_checker`, `identity_verification`, `address_verification`, … (+6) |
| `skills/subskills/bias_auditor.md` | Defines a bias auditing skill that scans professional content (job descriptions, marketing materi… | `bias_auditor` |
| `skills/subskills/buy_vs_build_advisor.md` | Provides a structured framework for conducting buy-vs-build analysis by evaluating options (build… | `buy_vs_build_advisor`, `compare-options` |
| `skills/subskills/capability_advisor.md` | This file defines a capability advisor subskill that acts as an enterprise capability librarian,… | `capability_advisor` |
| `skills/subskills/citation_verifier.md` | This file defines a citation verification skill that validates citations by retrieving sources, c… | `citation_verifier`, `Citation audit`, `verification status categories` |
| `skills/subskills/claim_verifier.md` | Defines the claim_verifier skill specification, which fact-checks documents by verifying quantita… | `claim_verifier` |
| `skills/subskills/clinical_trial_protocol_reviewer.md` | This file documents a skill for reviewing clinical trial protocols against regulatory standards (… | `clinical_trial_protocol_reviewer` |
| `skills/subskills/code_reviewer.md` | This file defines a code reviewer subskill specification that enables senior-level code review an… | `code_reviewer subskill` |
| `skills/subskills/company_researcher.md` | Defines a company researcher subskill specification that instructs an agent to build comprehensiv… | `company_researcher subskill` |
| `skills/subskills/competitor_researcher.md` | Defines a competitor researcher subskill that produces comprehensive competitive intelligence tea… | `competitor_researcher` |
| `skills/subskills/compliance_auditor.md` | Defines a compliance auditor subskill specification that evaluates documents, systems, or process… | `compliance_auditor` |
| `skills/subskills/concept_explainer.md` | Defines a reusable subskill for explaining concepts at calibrated audience levels (child through… | `concept_explainer subskill`, `explanation calibrated to audience level`, `spine (1-3 key ideas)`, … (+5) |
| `skills/subskills/contract_analyzer.md` | Defines a contract analyzer subskill specification that provides capabilities for answering quest… | `contract_analyzer subskill specification` |
| `skills/subskills/contract_term_extractor.md` | This file defines a contract term extractor subskill specification that extracts structured infor… | `contract_term_extractor` |
| `skills/subskills/crisis_communicator.md` | Defines a crisis communicator subskill responsible for generating comprehensive crisis communicat… | `crisis_communicator` |
| `skills/subskills/crm_updater.md` | Defines a CRM updater subskill that logs activities, creates records, and updates data across mul… | `crm_updater` |
| `skills/subskills/data_cleaner.md` | This file documents a data cleaning subskill that standardizes and cleans messy datasets through… | `data_cleaner` |
| `skills/subskills/data_extractor.md` | Defines a data extraction subskill that processes unstructured documents (invoices, contracts, re… | `data_extractor`, `extracted rows`, `validation_failures`, … (+4) |
| `skills/subskills/delivery_risk_analyzer.md` | This file defines the delivery_risk_analyzer subskill, which assesses risk across in-flight engag… | `delivery_risk_analyzer` |
| `skills/subskills/document_comparator.md` | This file defines the document_comparator subskill, which performs semantic comparison between tw… | `document_comparator` |
| `skills/subskills/document_explainer.md` | Defines a subskill for providing guided, section-by-section explanations of complex documents (co… | `document_explainer`, `roadmap`, `walkthrough`, … (+4) |
| `skills/subskills/document_filer.md` | Defines the document_filer skill responsible for filing documents to various document management… | `document_filer` |
| `skills/subskills/docx_reader.md` | This file defines a skill for parsing Word documents (.docx and .doc formats), extracting structu… | `docx_reader` |
| `skills/subskills/email_reader.md` | This file defines the email_reader subskill responsible for parsing email files and threads in va… | `email_reader` |
| `skills/subskills/email_sender.md` | Defines the email_sender subskill responsible for sending drafted emails through various email pr… | `email_sender`, `send_id`, `message_id`, … (+4) |
| `skills/subskills/email_writer.md` | Defines the email_writer subskill responsible for generating professional emails with appropriate… | `email_writer`, `to`, `cc`, … (+7) |
| `skills/subskills/event_planner.md` | This file defines the event_planner subskill, which generates comprehensive event plans including… | `event_planner` |
| `skills/subskills/feedback_analyzer.md` | This file defines a feedback analysis capability that ingests customer feedback from multiple cha… | `feedback_analyzer`, `theme tree`, `frequency counts`, … (+4) |
| `skills/subskills/financial_analyzer.md` | This file defines the financial_analyzer subskill specification, which provides guidelines for an… | `financial_analyzer` |
| `skills/subskills/financial_statement_analyzer.md` | This file documents a financial statement analysis subskill that parses income statements, balanc… | `financial_statement_analyzer`, `income statement data`, `balance sheet data`, … (+7) |
| `skills/subskills/format_transformer.md` | Defines a skill for converting documents between multiple formats (PDF, DOCX, PPTX, XLSX, HTML, M… | `format_transformer` |
| `skills/subskills/healthcare_claim_reviewer.md` | This file defines a skill specification for an AI agent to review healthcare insurance claims. It… | `healthcare_claim_reviewer` |
| `skills/subskills/image_reader.md` | Specifies a skill for optical character recognition (OCR) and visual understanding of images. Doc… | `image_reader_skill`, `OCR`, `visual_understanding`, … (+6) |
| `skills/subskills/insurance_underwriting_assistant.md` | Defines a skill specification for an insurance underwriting assistant that structures submission… | `insurance_underwriting_assistant`, `submission_details`, `exposures`, … (+8) |
| `skills/subskills/jargon_translator.md` | Defines a skill specification for translating between technical jargon and plain language across… | `jargon_translator skill specification`, `translation JSON structure`, `source_register`, … (+5) |
| `skills/subskills/job_description_writer.md` | Defines a skill specification for an AI agent that generates comprehensive job descriptions from… | `job_description_writer` |
| `skills/subskills/language_translator.md` | This file defines a skill specification for a language translator that performs context-aware, bi… | `language_translator skill specification`, `translation JSON output format`, `back_translation_check`, … (+3) |
| `skills/subskills/legal_discovery_reviewer.md` | This markdown file specifies a skill for conducting first-pass legal discovery document review. I… | `legal_discovery_reviewer`, `JSON output structure with matter, review_pass, documents_in_population, documents_processed_this_pass, tags_applied, quality_metrics, redaction_candidates, batches_for_human_review, review_protocol_compliance, open_issues_for_attorney, disclaimers`, `Document tagging taxonomy: Responsiveness tags, Privilege tags, Hot/key document flags, Confidentiality tiers, Foreign language indicators, PII/PHI/PCI flags, Trade secret markers, Junk classification, Family grouping` |
| `skills/subskills/length_transformer.md` | Defines a skill specification for content length transformation (expansion or compression) while… | `length_transformer skill specification`, `direction (expand/compress)`, `ratio calculation`, … (+2) |
| `skills/subskills/market_researcher.md` | Defines a comprehensive market research framework and methodology for analyzing markets, includin… | `market_researcher`, `market definition and scope`, `TAM/SAM/SOM sizing`, … (+5) |
| `skills/subskills/meeting_analyzer.md` | Defines the meeting_analyzer skill for extracting structured data from meeting recordings, identi… | `meeting_analyzer` |
| `skills/subskills/meeting_notes_writer.md` | This file defines a skill for generating structured, shareable meeting notes from various input f… | `meeting_notes_writer` |
| `skills/subskills/meeting_planner.md` | This file defines the meeting_planner subskill, which designs structured, productive meeting agen… | `meeting_planner` |
| `skills/subskills/memo_writer.md` | Defines a skill for generating executive memos in BLUF (Bottom Line Up Front) format, optimized f… | `memo_writer` |
| `skills/subskills/methodology_advisor.md` | Provides a structured advisory framework for diagnosing and responding to in-flight operational s… | `situation summary`, `preventive methods`, `immediate actions`, … (+4) |
| `skills/subskills/news_researcher.md` | This file defines the News Researcher subskill, which monitors and synthesizes time-windowed news… | `news_researcher` |
| `skills/subskills/onboarding_planner.md` | This file defines an onboarding planner skill that generates comprehensive, structured onboarding… | `onboarding_planner` |
| `skills/subskills/option_comparator.md` | Provides a structured decision-making framework for comparing and evaluating multiple options (pr… | `option_comparator`, `compare-vendors`, `decide-buy-vs-build`, … (+3) |
| `skills/subskills/pdf_content_extractor.md` | Defines a skill for extracting comprehensive structured content from PDF files, including text, t… | `pdf_content_extractor` |
| `skills/subskills/pdf_reader.md` | Defines a PDF reader skill that answers questions about user-supplied PDF documents by extracting… | `pdf_reader` |
| `skills/subskills/person_researcher.md` | Defines a person research skill that aggregates public information about an individual into a str… | `person_researcher` |
| `skills/subskills/pii_auditor.md` | This file defines a skill specification for a PII auditor that scans documents and datasets to de… | `pii_auditor` |
| `skills/subskills/policy_analyzer.md` | Defines a subskill for analyzing policy and regulatory documents, extracting compliance obligatio… | `policy_analyzer` |
| `skills/subskills/pptx_reader.md` | This file documents a PowerPoint reader skill that extracts structured content from PPTX files. I… | `pptx_reader` |
| `skills/subskills/presentation_writer.md` | This file defines a presentation writer subskill that generates audience-tuned slide decks from s… | `presentation_writer` |
| `skills/subskills/press_release_writer.md` | This file defines a subskill guide for generating professional press releases in standard wire-se… | `press_release_writer` |
| `skills/subskills/pricing_comparator.md` | Defines a skill framework for performing comprehensive vendor pricing comparisons, covering list… | `pricing_comparator`, `compare-vendors`, `research-competitor` |
| `skills/subskills/prioritization_advisor.md` | This file provides a comprehensive framework for prioritizing backlogs and work items using multi… | `prioritization_advisor`, `compare-options`, `decide-risk`, … (+3) |
| `skills/subskills/procurement_spend_analyzer.md` | Defines a procurement spend analysis subskill that examines purchasing data to identify cost savi… | `procurement_spend_analyzer` |
| `skills/subskills/project_planner.md` | Defines a comprehensive project planning framework that provides structure for creating detailed… | `project_planner`, `plan-rollout`, `decide-risk`, … (+3) |
| `skills/subskills/proposal_writer.md` | Defines a skill template for generating comprehensive client-facing proposals and Statements of W… | `proposal_writer` |
| `skills/subskills/quiz_generator.md` | Defines a skill framework for generating educational assessments (quizzes, tests) from learning m… | `quiz_generator`, `assessment generation`, `question types`, … (+3) |
| `skills/subskills/regulation_researcher.md` | This file defines a regulation research subskill that identifies and analyzes applicable regulati… | `regulation_researcher` |
| `skills/subskills/report_writer.md` | Defines the specification and requirements for generating comprehensive business reports (10-60 p… | `report_writer` |
| `skills/subskills/resume_analyzer.md` | Defines a specification for analyzing resumes and CVs against job requirements. Produces structur… | `resume_analyzer`, `candidate profile`, `match matrix`, … (+4) |
| `skills/subskills/rfp_analyzer.md` | Defines a specification for an RFP analyzer skill that decomposes procurement documents (RFPs/RFI… | `rfp_analyzer` |
| `skills/subskills/risk_advisor.md` | This file specifies a risk assessment and advisory system that produces structured risk registers… | `risk register with scored risks`, `inherent and residual risk scores`, `treatment decisions`, … (+3) |
| `skills/subskills/rollout_planner.md` | This file specifies a methodology for designing phased rollout plans for change initiatives. It c… | `rollout charter with success metrics`, `pilot design with exit criteria`, `wave plan with cohort sequencing`, … (+5) |
| `skills/subskills/security_reviewer.md` | This file defines the specification and methodology for conducting security reviews of code, conf… | `security review specification`, `severity scoring system (CRITICAL/HIGH/MEDIUM/LOW/INFO)`, `vulnerability finding format`, … (+2) |
| `skills/subskills/spreadsheet_analyzer.md` | This file specifies the requirements and output format for a spreadsheet analyzer subskill that p… | `spreadsheet_analyzer specification` |
| `skills/subskills/stakeholder_communicator.md` | This file specifies how to produce stakeholder-specific communications, mapping each stakeholder'… | `stakeholder_communicator` |
| `skills/subskills/status_communicator.md` | This file defines a skill specification for generating structured status updates for leadership a… | `status_communicator`, `write-status-update`, `weekly-status`, … (+2) |
| `skills/subskills/style_transformer.md` | Defines a skill module for transforming the style, tone, voice, or register of content to suit di… | `style_transformer`, `rewritten text`, `preserved_facts`, … (+3) |
| `skills/subskills/summary_writer.md` | Defines a skill specification for compressing source material into faithful summaries at configur… | `summary_writer`, `one_line`, `tldr`, … (+10) |
| `skills/subskills/survey_analyzer.md` | Defines a skill for analyzing free-text survey responses to extract themes, sentiment, representa… | `survey_analyzer` |
| `skills/subskills/tax_document_extractor.md` | Defines a skill specification for extracting tax-relevant data from source documents (W-2, 1099,… | `tax_document_extractor` |
| `skills/subskills/ticket_creator.md` | Defines the 'ticket_creator' subskill for creating tickets in work-tracking systems (Jira, Servic… | `ticket_creator`, `created ticket IDs and URLs`, `duplicates_warned_but_proceeded`, … (+2) |
| `skills/subskills/topic_researcher.md` | Defines the 'topic_researcher' skill specification for conducting comprehensive research on any s… | `topic_researcher` |
| `skills/subskills/training_content_generator.md` | This file defines a skill specification for an AI agent that generates comprehensive training con… | `training_content_generator` |
| `skills/subskills/travel_planner.md` | This file serves as a specification document defining the Travel Planner subskill, which generate… | `travel_planner`, `trip itinerary`, `documents checklist`, … (+6) |
| `skills/subskills/update_poster.md` | This file documents a subskill responsible for posting formatted messages to various chat platfor… | `update_poster` |
| `skills/subskills/vendor_advisor.md` | Defines a vendor advisor skill that evaluates and selects vendors from a shortlist using weighted… | `vendor_advisor` |
| `skills/subskills/vendor_comparator.md` | This file defines a vendor comparison subskill that evaluates multiple vendor proposals against s… | `vendor_comparator` |
| `skills/subskills/video_reader.md` | Defines a video reader subskill that transcribes video content and extracts multi-modal informati… | `video_reader` |
| `skills/subskills/webpage_reader.md` | Defines a webpage reader skill that fetches and extracts clean, structured content from web URLs,… | `webpage_reader` |
| `skills/subskills/xlsx_reader.md` | Defines a skill for parsing spreadsheet files (XLSX and related formats) to extract structured da… | `xlsx_reader` |


---

**Related surfaces.** [Codebase Guide entry](../../guide/modules/skills__subskills.md) · [LLD overview](../index.md) · [HLD Components](../../hld/components.md)
