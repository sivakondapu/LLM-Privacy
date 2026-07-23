# PHI (Protected Health Information)

## Overview
PHI is health-related information tied to an identifiable individual, regulated in the US primarily under **HIPAA** (see [[HIPAA]]). It's a specialized, higher-sensitivity subset of PII covering the intersection of health data + identifiers.

HIPAA defines **18 identifiers** that, combined with health information, make it PHI:
name, address (smaller than state), dates (birth, admission, discharge, death — except year), phone/fax, email, SSN, medical record number, health plan beneficiary number, account numbers, certificate/license numbers, vehicle identifiers, device identifiers, URLs, IP addresses, biometric identifiers, full-face photos, and any other unique identifying number/code.

## Simple Examples (Before → After)

| Technique | Before | After | What's happening |
|---|---|---|---|
| **Masking (MRN)** | Medical Record Number: `00456789` | `******89` | Only last 2 digits visible — enough for a clinician to confirm they have the right chart open, not enough to identify the patient from the number alone. |
| **Safe Harbor de-identification (dates)** | Admission date: `15-Mar-2024`, DOB: `12-Jan-1985` | Age band: `39`, Year only: `1985` | HIPAA Safe Harbor requires dropping exact dates down to year-only (and ages ≥90 must be generalized further) since exact dates are re-identifying when combined with other data. |
| **Safe Harbor de-identification (geography)** | ZIP: `560034` | `560XX` (3-digit ZIP) | HIPAA requires truncating ZIP codes to the first 3 digits, and suppressing entirely if that 3-digit region has a population under 20,000. |
| **Redaction (free text)** | Clinical note: "Mr. Kumar visited on 5th May complaining of chest pain" | "The patient visited on `[DATE]` complaining of chest pain" | Name and date stripped from unstructured clinical text before it's sent to an LLM for summarization. |
| **Identifier removal (Safe Harbor)** | "Patient: Priya Nair, Phone: 98765-43210, Photo attached" | "Patient: `[REDACTED]`, Phone: `[REDACTED]`, Photo: `[REMOVED]`" | All 18 HIPAA identifier types (name, phone, full-face photo, etc.) stripped — what's left is no longer PHI at all. |

## Why It Matters for Enterprise AI Architects
Healthcare AI use cases (clinical decision support, medical document summarization, patient chatbots, claims processing) inherently process PHI. This is one of the highest-liability data categories:
- HIPAA violations carry fines from $100 to $50,000+ per violation (up to $1.5M/year per violation category).
- Any AI vendor touching PHI must sign a **Business Associate Agreement (BAA)** — most consumer-facing LLM APIs are NOT HIPAA-eligible by default (e.g., need Azure OpenAI with BAA, AWS Bedrock HIPAA-eligible services, or a self-hosted model).
- De-identified health data (properly stripped of the 18 identifiers) falls outside HIPAA and can be used more freely for model training/research.

## Key Concepts
- **Covered Entities**: healthcare providers, health plans, healthcare clearinghouses.
- **Business Associates**: any vendor (including AI/cloud providers) that processes PHI on behalf of a covered entity — must sign a BAA.
- **Minimum Necessary Standard**: only the minimum PHI needed for the task should be used/disclosed — directly informs RAG context design (don't retrieve/pass full patient records when a summary suffices).
- **De-identification methods** (HIPAA Privacy Rule, §164.514):
  - **Safe Harbor**: strip all 18 identifiers.
  - **Expert Determination**: a qualified statistician certifies re-identification risk is very small.
- **Limited Data Set**: PHI with direct identifiers removed but some dates/geographic info retained, usable under a Data Use Agreement for research.

## Application in Enterprise AI / LLM Systems
- Ensure the LLM/vector DB infrastructure runs within a HIPAA-eligible environment with a signed BAA (Azure OpenAI Service, AWS Bedrock + BAA, on-prem/VPC-hosted open models).
- Never send raw clinical notes to a non-BAA-covered public API endpoint.
- Apply PHI-specific de-identification (beyond generic PII scrubbing — must catch all 18 HIPAA identifiers) before using clinical text for training, evaluation, or analytics.
- Encrypt PHI at rest/in transit (AES-256, TLS 1.2+) and enforce audit logging of every access (HIPAA requires access logs/audit trails).
- Segregate PHI workloads with strict IAM boundaries; disable model-provider data retention/training-use on PHI-handling endpoints.
- Clinical AI outputs (e.g., summarization, decision support) typically require human-in-the-loop review — full autonomy on PHI-based clinical decisions is both a safety and compliance risk.

## Best Practices
- Data flow diagrams showing every system PHI touches, each mapped to a BAA.
- PHI de-identification as a hard gate before data enters non-clinical environments (dev/test/training).
- Immutable, tamper-evident audit logs for all PHI access (required under HIPAA Security Rule).
- Breach notification playbook: HIPAA requires notification within 60 days of discovery for breaches affecting 500+ individuals.

## Real-World Risk Examples & Mitigation Techniques

| # | Risk | Concrete Example | Mitigation Technique |
|---|---|---|---|
| 1 | PHI sent to a non-BAA-covered AI endpoint | A clinician pastes patient notes into a personal ChatGPT account to draft a summary, sending ePHI to a vendor with no BAA in place — a reportable HIPAA violation. | Network-level egress controls/allowlisting so only BAA-covered AI endpoints are reachable from clinical environments; provide a sanctioned in-house AI tool so staff don't resort to "shadow AI"; staff training on approved tools. |
| 2 | Re-identification of "de-identified" clinical data | Latanya Sweeney's classic study re-identified Massachusetts Governor William Weld's health records from "anonymized" discharge data using just ZIP+DOB+gender — the foundational case for k-anonymity. | Use Safe Harbor (strip all 18 identifiers) or Expert Determination with statistical re-identification risk assessment; suppress rare quasi-identifier combinations. |
| 3 | Unreviewed AI clinical output causing harm | An AI decision-support tool suggests a medication without flagging a contraindication; no clinician review step catches it before it reaches the patient. | Mandatory human-in-the-loop sign-off for any AI output influencing diagnosis/treatment; log model confidence and rationale for clinician review; treat AI as decision support, not autonomous decision-maker. |
| 4 | Missing audit trail for PHI access | A HIPAA Security Rule audit finds the AI assistant platform has no record of which clinician accessed which patient's data via the tool, failing the audit-controls requirement. | Mandatory, immutable access logging at the API gateway/model-serving layer for every PHI-touching request (who, what, when); build this into the observability layer as a non-optional interception point. |
| 5 | Uncontrolled sub-processor chain | An AI scribe vendor uses a third-party speech-to-text engine that itself lacks a BAA, even though the primary vendor is covered — PHI flows to an uncovered sub-processor. | Require BAA flow-down clauses obligating vendors to ensure all sub-processors are equally covered; maintain a sub-processor inventory and review it during vendor onboarding/renewal. |
| 6 | Misconfigured cloud storage exposing ePHI | A vector database or S3 bucket backing a clinical RAG system is left publicly accessible due to a misconfiguration, exposing ePHI (pattern behind numerous real OCR-reported breaches). | Automated cloud security posture management (CSPM) scanning for public buckets/databases containing PHI; encryption at rest so exposure doesn't equal disclosure; regular access-control audits. |

## Expected Interview Questions & Answers

**Q1: Your company wants to use GPT-4/Claude via a public API to summarize clinical notes. What's your architecture concern and how do you fix it?**
A: Public consumer API tiers are typically not HIPAA-eligible and may retain data for abuse monitoring. Fix: use an enterprise offering with a signed BAA and zero-retention configuration (Azure OpenAI Service with BAA, AWS Bedrock HIPAA-eligible, or Anthropic's enterprise agreement), ensure data stays within the compliance boundary (VPC/private endpoint), and log/audit every PHI access.

**Q2: How is PHI different from PII, and why does that distinction matter architecturally?**
A: PHI is PII specifically tied to health information under HIPAA's 18-identifier definition; it triggers a distinct regulatory regime (BAAs, Security Rule technical safeguards, breach notification timelines) that generic PII doesn't. Architecturally, PHI-handling systems need stricter isolation, BAA-covered vendors, and audit logging beyond typical PII controls.

**Q3: Explain the two HIPAA de-identification methods and when you'd use each.**
A: Safe Harbor — mechanically strip all 18 identifier types; simple, deterministic, but can reduce data utility (e.g., losing exact dates). Expert Determination — a qualified expert statistically certifies re-identification risk is very small, allowing retention of more contextual data (e.g., approximate dates); used when Safe Harbor would destroy analytical value (e.g., time-series clinical research).

**Q4: How would you design a RAG-based clinical assistant that respects the "minimum necessary" standard?**
A: Scope retrieval to only the fields/sections relevant to the query (e.g., retrieve medication history, not the full chart, for a drug-interaction question), apply role-based access filters so retrieval respects the querying clinician's actual need-to-know, and log what was retrieved and why for audit purposes.

**Q5: What technical safeguards does the HIPAA Security Rule require, and how do they map to a cloud AI architecture?**
A: Access controls (unique user IDs, IAM/RBAC), audit controls (logging every PHI access/action), integrity controls (preventing improper alteration), transmission security (TLS in transit), and encryption at rest. In an AI pipeline this maps to KMS-encrypted storage, per-user IAM roles on the model gateway, immutable audit logs on every inference call touching PHI, and mutual TLS between services.
