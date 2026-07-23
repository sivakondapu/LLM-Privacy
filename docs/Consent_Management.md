# Consent Management

## Overview
Consent management covers how an organization captures, stores, honors, and proves an individual's permission for specific uses of their data. It's a legal basis for processing under GDPR (Article 6/7), a core CCPA/CPRA mechanism (opt-out rights), and increasingly a first-class requirement for AI systems that use personal data for training, personalization, or profiling.

## Simple Examples (Before → After)

| Technique | Before | After | What's happening |
|---|---|---|---|
| **Opt-in vs. dark pattern** | ☑ "Yes, use my chat history to train your AI" (box pre-checked by default) | ☐ "Yes, use my chat history to train your AI" (box unchecked — user must actively click it) | GDPR requires an affirmative action; a pre-ticked box is not valid consent (this is exactly what the CJEU's Planet49 ruling struck down). |
| **Bundled vs. granular consent** | One checkbox: "I agree to the Terms of Service" (covers support, marketing, and AI training all at once) | Three separate checkboxes: "☐ Process my data to resolve support tickets", "☐ Send me marketing emails", "☐ Use my data to train AI models" | Each purpose gets its own explicit consent — a user can agree to support handling without agreeing to AI training. |
| **Consent record (what gets stored)** | — | `{"user_id": 48213, "purpose": "ai_training", "consent": true, "timestamp": "2026-06-01T10:00:00Z", "policy_version": "v3.2"}` | A structured, auditable record — not just a policy PDF — so the system can query "is this user's data allowed for training?" at the pipeline level. |
| **Revocation propagation** | User unchecks "AI training" consent in account settings | Event `consent_revoked: {user_id: 48213, purpose: ai_training}` is published; training pipeline, feature store, and vector index each remove/exclude the user's data | One toggle change fans out automatically to every system holding that data, instead of relying on someone manually finding and deleting it. |

## What Makes Consent Valid (GDPR Standard)
Consent must be:
- **Freely given** — no coercion; can't be a condition of service unless the processing is necessary for that service.
- **Specific** — tied to a particular purpose, not a blanket "we may use your data for anything."
- **Informed** — the individual understands what they're consenting to (clear, plain language, not buried in dense legalese).
- **Unambiguous** — a clear affirmative action (pre-ticked boxes don't count).
- **Revocable** — as easy to withdraw as it was to give; withdrawal must be honored going forward.
- **Granular** — separate consent for separate purposes (e.g., "use my data to answer support tickets" vs. "use my data to train your AI model" should not be bundled).

## Key Concepts
- **Consent Management Platform (CMP)**: software (e.g., OneTrust, TrustArc, Osano) that captures, timestamps, and stores consent records, and syncs consent state across systems (cookie banners, account settings, data pipelines).
- **Consent receipt/record**: an auditable log of what was consented to, when, under what policy version — required to demonstrate compliance (Accountability principle).
- **Purpose-based consent**: consent tied to specific processing purposes (analytics, marketing, AI training) rather than one global toggle.
- **Opt-in vs. opt-out models**: GDPR generally requires opt-in (affirmative consent) for non-essential processing; CCPA/CPRA is largely opt-out-based (process by default, but honor "Do Not Sell/Share My Info" requests).
- **Consent versioning**: when privacy policies/purposes change, previously given consent may no longer cover new uses — requires re-consent workflows.
- **Children's data**: heightened consent requirements (GDPR Article 8, COPPA in the US) — typically requires parental consent below an age threshold (13-16 depending on jurisdiction).

## Application in Enterprise AI / LLM Systems
- **AI training consent**: using customer data (chat logs, documents, behavioral data) to train/fine-tune models is a distinct purpose from the original service delivery — typically requires separate, explicit consent (this is precisely what regulators flagged with several 2023-2024 enforcement actions, e.g., against companies reusing user data for AI training without adequate notice).
- **Consent-aware data pipelines**: the data platform must be able to filter/exclude records lacking consent for "AI training" purpose *before* that data reaches a training or fine-tuning job — this requires consent state to be queryable at the record level, not just a policy document.
- **Chatbot/voice assistant consent**: conversational AI systems collecting voice/behavioral biometrics need explicit, purpose-specific consent (and often can't rely on legitimate interest given the sensitivity).
- **Revocation propagation**: when a user withdraws consent, the architecture must propagate that to every downstream system — RAG indexes, feature stores, cached embeddings, analytics warehouses — not just the primary database. This is one of the hardest engineering problems in consent management (the "data has spread" problem).
- **Third-party/sub-processor consent chains**: if data flows through multiple AI vendors (foundation model provider, evaluation vendor, observability tool), consent scope must be honored at every hop.

## Best Practices
- Build consent as structured, queryable metadata attached to each data record (not just a policy PDF) — e.g., a `consent_purposes: [analytics, ai_training]` field with timestamp and policy version.
- Integrate consent checks into the data ingestion layer for any training/fine-tuning pipeline — a hard technical gate, not a manual review step.
- Design revocation as an event that triggers deletion/exclusion workflows across all downstream stores (event-driven architecture: publish a "consent revoked" event, consumers act on it).
- Maintain immutable consent audit logs for regulatory defensibility.
- Default to the most protective consent model globally if operating across jurisdictions with different standards (simplifies compliance vs. maintaining N different consent logics).

## Real-World Risk Examples & Mitigation Techniques

| # | Risk | Concrete Example | Mitigation Technique |
|---|---|---|---|
| 1 | Repurposing data for AI training without new consent | Zoom's 2023 Terms of Service update, which appeared to permit using customer video/audio content to train AI models, triggered public backlash and a rapid contractual rollback. | Treat "use my data for AI training" as a distinct, granular consent purpose separate from service delivery; require explicit opt-in before repurposing existing data for a new AI use case. |
| 2 | Recording without adequate disclosure/consent | Amazon settled with the FTC for $25M (2023) over Alexa retaining children's voice recordings indefinitely without adequate parental consent, violating COPPA. | Explicit parental/guardian consent flows for any data collection involving minors; clear, real-time recording indicators; enforce data retention limits by default. |
| 3 | Consent revocation not propagating downstream | A user withdraws AI-training consent in their account settings, but their historical data remains in a feature store and cached embeddings continue to influence model behavior for months. | Event-driven "consent revoked" architecture — a single revocation event fans out to every downstream consumer (training pipeline, feature store, vector index) which independently purges/excludes the data. |
| 4 | Non-compliant consent UI patterns (dark patterns) | The CJEU's Planet49 ruling found pre-ticked consent checkboxes invalid under EU law — consent must be an active, affirmative action, not a default state the user must opt out of. | Default all non-essential processing toggles to "off"; require an explicit affirmative click per purpose; avoid bundling multiple purposes behind one checkbox. |
| 5 | Consent scope not honored across vendor chain | A prompt is sent to a foundation model provider under training-opt-out terms, but a downstream evaluation/observability vendor in the pipeline retains it under different (looser) terms. | Maintain a data flow map of every vendor touching each data category; ensure every sub-processor's DPA terms are at least as protective as the original consent scope. |

## Expected Interview Questions & Answers

**Q1: How would you design a system to ensure only consented data is used to fine-tune an LLM?**
A: Attach purpose-scoped consent metadata to each data record at the point of collection (e.g., `ai_training_consent: true/false` with a timestamp and policy version). Build a hard filter/gate in the training data pipeline that queries this consent state and excludes non-consented records before they ever reach the training job — this should be enforced architecturally (e.g., a data access layer that refuses to serve non-consented rows to the training pipeline), not just a one-time manual data pull.

**Q2: A user revokes consent for their data to be used in AI training. What has to happen across your system?**
A: This needs to propagate as an event to every downstream consumer of that data: exclude/remove the record from future training pipelines, invalidate or remove any derived artifacts already produced from it if feasible (embeddings in a vector store, cached features), and flag whether any already-trained model needs remediation (retraining, unlearning, or risk acceptance if the model is already in production and per-record removal isn't feasible). This is best handled with an event-driven "consent revoked" pub/sub pattern so every downstream system reacts independently rather than requiring a central script to hunt down every copy.

**Q3: What's the difference between GDPR's opt-in consent model and CCPA's opt-out model, and how does that affect AI system design?**
A: GDPR generally requires affirmative opt-in before non-essential processing begins (e.g., before including a user's data in an AI training set). CCPA/CPRA allows processing by default but requires honoring an opt-out request ("Do Not Sell/Share"). Practically, this means a system serving both EU and California users needs jurisdiction-aware consent logic — EU users' data should be excluded from AI training until they opt in, while California users' data can be included by default until they opt out, and then excluded going forward.

**Q4: Why can't a company just rely on "legitimate interest" instead of getting explicit consent to use user data for AI training?**
A: Legitimate interest requires a balancing test weighing the company's interest against the individual's rights/expectations, and it must be something the user would reasonably expect. Using personal conversations/documents to train a new AI product is generally not something users expect when they, say, filed a support ticket — regulators (e.g., Italian Garante's 2023 action against OpenAI) have pushed back on relying on legitimate interest for AI training on personal data without clear notice, favoring explicit, specific consent instead. Architecturally, this means the system should default to requiring explicit opt-in consent for AI-training use rather than assuming legitimate interest covers it.

**Q5: How do you handle consent when data passes through multiple third-party AI vendors (e.g., foundation model provider, an eval tool, an observability platform)?**
A: Consent scope needs to travel with the data through the vendor chain — each sub-processor should be contractually bound (via DPAs) to only use the data for the consented purpose, and the architecture should only send data to vendors whose processing aligns with what was consented to (e.g., don't send data to an eval vendor with data-retention-for-training terms if the user only consented to service delivery). Maintain a data flow map showing every vendor each data category reaches, cross-referenced against consent purposes, and re-validate this map whenever a new vendor is added to the pipeline.
