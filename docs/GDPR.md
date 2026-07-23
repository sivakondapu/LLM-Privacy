# GDPR (General Data Protection Regulation)

## Overview
GDPR is the EU's comprehensive data protection law (effective 2018), governing the processing of personal data of individuals in the EU/EEA — regardless of where the processing organization is located (extraterritorial reach). Non-compliance fines: up to **€20M or 4% of global annual revenue**, whichever is higher.

## Simple Examples (Before → After)

| Concept | Before | After | What's happening |
|---|---|---|---|
| **Pseudonymization** (Art. 4(5)) | Customer record: `Rahul Sharma, rahul@gmail.com` | `Customer_9f86d0, hash: 9f86d081...` | Email hashed/replaced with an artificial ID; the mapping table is stored separately — still "personal data" under GDPR since it's re-linkable. |
| **Data minimization** (Art. 5) | Signup form collects: full address, DOB, gender, income | Form collects only: country (needed for tax) | Only the fields actually necessary for the stated purpose are collected — everything else is simply never asked for. |
| **Consent for AI training** | Support ticket form has one bundled checkbox: "I agree to the Terms" | Two separate checkboxes: "☐ Use my data to resolve this ticket" and "☐ Use my data to train AI models" (both unchecked by default) | Purpose-specific, granular, opt-in consent instead of one blanket agreement — required for lawful AI-training use of the data. |
| **International transfer safeguard** | EU user prompt sent directly to `api.openai.com` (US) with no safeguard | Sent to an EU-region endpoint, or to the US endpoint *with* Standard Contractual Clauses (SCCs) + encryption in place | Same data, but now the transfer has a documented legal mechanism instead of being an unprotected cross-border transfer. |
| **Right to erasure trigger** | User clicks "Delete My Account" | System deletes/excludes the user's records from the live DB, RAG index, and flags them excluded from future model training | See [[Right_to_be_Forgotten]] for the full mechanics — GDPR Article 17 is the legal basis for this deletion obligation. |

## Key Roles
- **Data Subject**: the individual whose data is processed.
- **Data Controller**: entity that determines the purpose/means of processing (e.g., the enterprise deploying the AI product).
- **Data Processor**: entity processing data on the controller's behalf (e.g., a cloud LLM provider) — governed by a **Data Processing Agreement (DPA)**.
- **DPO (Data Protection Officer)**: mandatory role for organizations doing large-scale sensitive data processing; oversees compliance.

## Core Principles (Article 5)
1. **Lawfulness, fairness, transparency**
2. **Purpose limitation** — data collected for specified purposes only, not reused arbitrarily.
3. **Data minimization** — collect only what's necessary.
4. **Accuracy** — kept up to date.
5. **Storage limitation** — retained only as long as necessary.
6. **Integrity & confidentiality** — security by design.
7. **Accountability** — controller must demonstrate compliance (documentation, DPIAs, records).

## Data Subject Rights
- **Right to access** — obtain a copy of held personal data.
- **Right to rectification** — correct inaccurate data.
- **Right to erasure ("right to be forgotten")** — see [[Right_to_be_Forgotten]].
- **Right to restrict processing**.
- **Right to data portability** — receive data in a machine-readable format.
- **Right to object** — including to automated decision-making.
- **Rights related to automated decision-making & profiling (Article 22)** — individuals can demand human review of purely automated decisions with legal/significant effect (directly relevant to AI/ML scoring systems).

## Legal Bases for Processing (Article 6)
Consent, contract necessity, legal obligation, vital interests, public task, legitimate interests. AI systems most often rely on **consent** or **legitimate interest** — each has different implications for how data can be reused for model training.

## Key Mechanisms Relevant to AI Architects
- **DPIA (Data Protection Impact Assessment)**: mandatory for high-risk processing — explicitly includes large-scale profiling and "systematic and extensive evaluation... based on automated processing, including profiling" — most generative AI/agentic systems making decisions about people will trigger this.
- **Privacy by Design & by Default (Article 25)**: privacy safeguards must be built into system architecture from the start, not bolted on.
- **Special category data (Article 9)**: race, health, biometric, sexual orientation, religion, political opinion — requires explicit consent or another narrow exception; directly overlaps with [[PHI]] and sensitive [[PII]].
- **International transfers (Chapter V)**: personal data can't leave the EU/EEA without an adequacy decision, Standard Contractual Clauses (SCCs), or Binding Corporate Rules — critical when using US-hosted LLM APIs (see [[Data_Residency]]).
- **Breach notification**: must notify the supervisory authority within **72 hours** of becoming aware of a breach.

## Application in Enterprise AI / LLM Systems
- Any EU user data flowing into a US-hosted LLM API requires SCCs or equivalent transfer mechanism, plus a DPA with the vendor.
- Training on EU personal data typically requires a clear legal basis; scraping public web data for pretraining has been challenged under GDPR (legitimate interest arguments used, but scrutinized by EU regulators, e.g., Italian Garante vs. OpenAI/ChatGPT 2023 suspension).
- Article 22 means fully automated high-stakes decisions (credit scoring, hiring screening) generally can't be made by an AI system alone without a human-in-the-loop and a contestability mechanism.
- Must support DSARs (Data Subject Access Requests) even against training data / embeddings / vector stores — operationally very hard for models that have "memorized" data (this is why unlearning/erasure and RAG-over-fine-tuning architectures matter).
- DPIA must be completed before launching any new AI feature that profiles or scores individuals at scale.

## Real-World Risk Examples & Mitigation Techniques

| # | Risk | Concrete Example | Mitigation Technique |
|---|---|---|---|
| 1 | No valid legal basis for training data | Italy's Garante temporarily banned ChatGPT in March 2023, citing lack of a legal basis for processing personal data used in training and inadequate age verification. | Conduct a documented Legitimate Interest Assessment (LIA) or obtain explicit consent before using personal data for training; implement age-verification and opt-out mechanisms; run a DPIA before launch. |
| 2 | Fully automated high-stakes decisions | An AI resume-screening tool auto-rejects candidates with zero human review, violating Article 22's restriction on solely automated decisions with significant effects. | Insert a mandatory human review checkpoint before any adverse automated decision is finalized; provide an explanation and appeal/contest mechanism to the data subject. |
| 3 | Unlawful international transfer | Post-Schrems II, transferring EU user data to a US-hosted LLM API without supplementary safeguards (after Privacy Shield was invalidated over US surveillance law concerns) exposes the company to transfer-restriction violations. | Use SCCs with supplementary technical measures (encryption, pseudonymization); prefer EU-region model endpoints (e.g., an EU Data Boundary deployment); document the transfer impact assessment. |
| 4 | Skipping the DPIA for a profiling feature | A company launches an AI-driven customer risk-scoring feature without a DPIA; a subsequent complaint triggers a regulatory investigation that finds no risk assessment was ever done. | Make DPIA completion a mandatory gate in the AI project intake/governance process for any feature involving profiling or automated decision-making at scale. |
| 5 | Erasure request against a fine-tuned model | A user invokes their right to erasure, but their data was baked into a production model's fine-tuning six months earlier with no clean way to remove it. | Architect personal-data-heavy features around RAG (deletable index) rather than fine-tuning; where fine-tuning is unavoidable, plan periodic retrain cycles that can absorb erasure requests (see [[Right_to_be_Forgotten]]). |

## Expected Interview Questions & Answers

**Q1: How does GDPR's Article 22 affect the design of an AI-powered decision system (e.g., loan approval, résumé screening)?**
A: Article 22 restricts solely automated decisions with legal/significant effects unless based on explicit consent, contract necessity, or authorized by law — and even then, the subject has a right to human intervention, to express their view, and to contest the decision. Architecturally: build in a human-in-the-loop review step, log the model's reasoning/features used for contestability, and provide an appeal workflow.

**Q2: A company wants to send EU customer chat transcripts to a US-based LLM API for processing. What GDPR concerns arise and how do you address them?**
A: This is an international data transfer (Chapter V) — requires an adequacy mechanism: SCCs with supplementary measures, or reliance on an approved framework (e.g., EU-US Data Privacy Framework if the vendor is certified). Also need a DPA establishing the vendor as a processor, ensure the vendor doesn't retain/train on the data unless consented, and document this in the DPIA.

**Q3: When is a DPIA required for an AI project, and what does it cover?**
A: Required for processing likely to result in high risk to individuals — explicitly includes large-scale profiling/automated decision-making, which covers most production ML/LLM systems that score, rank, or make decisions about people. It covers: description of processing, necessity/proportionality assessment, risk identification (to rights/freedoms of data subjects), and mitigation measures — should be done at design time, not after launch.

**Q4: How do you reconcile GDPR's "right to erasure" with an LLM that has been fine-tuned on the data in question?**
A: This is a hard technical problem — fine-tuned weights don't have a clean per-record deletion mechanism. Practical mitigations: prefer RAG (data lives in a retrievable, deletable store) over fine-tuning for anything containing personal data; if fine-tuning is required, maintain data lineage so a targeted retrain/unlearning can be triggered; apply machine unlearning techniques where feasible; and for vector stores, ensure deletion of the source record also deletes/invalidates its embeddings.

**Q5: What's the difference between a data controller and data processor, and why does it matter when choosing an LLM vendor?**
A: The controller decides the "why/how" of processing (the enterprise); the processor acts on the controller's instructions (the LLM vendor). This determines liability allocation and requires a DPA. When selecting a vendor, you need contractual guarantees they process data only per your instructions, don't repurpose it (e.g., for training their own models) without authorization, and support your compliance obligations (breach notification, audits, sub-processor disclosure).

**Q6: How does "purpose limitation" constrain reusing customer support logs to fine-tune a new AI model?**
A: If customers weren't informed/consented that their data could be used for model training when it was originally collected (e.g., it was collected only "to resolve your support ticket"), reusing it for a new purpose (training a product feature) may violate purpose limitation. Requires either a compatible-purpose assessment, fresh consent/notice, or anonymization to take it outside GDPR's scope.
