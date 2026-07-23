# HIPAA (Health Insurance Portability and Accountability Act)

## Overview
US federal law (1996) governing the privacy and security of health information. Directly regulates [[PHI]] (Protected Health Information). Enforced by the HHS Office for Civil Rights (OCR).

## Simple Examples (Before → After)

| Technique | Before | After | What's happening |
|---|---|---|---|
| **Masking (SSN)** | SSN: `123-45-6789` | `XXX-XX-6789` | Standard masking — only last 4 digits shown, same pattern as Aadhar masking, just a different national ID format. |
| **Safe Harbor — name/contact removal** | "Patient Priya Nair, ph. 98765-43210, admitted 15-Mar-2024" | "Patient `[REDACTED]`, ph. `[REDACTED]`, admitted `2024`" | Strip all 18 HIPAA identifiers (name, phone, exact date) down to year-only — the record is no longer PHI once this is done. |
| **Encryption at rest** | ePHI stored as plain text in a database column | Stored as `a8f5f167f44f4964e6c998dee827110c...` (AES-256 ciphertext) | Even if the storage is breached, the data is unreadable without the encryption key — a Security Rule technical safeguard. |
| **Access audit logging** | AI assistant answers a clinician's query about a patient — no record kept | Log entry: `{user: Dr.Rao, patient_id: 48213, action: "viewed summary", timestamp: ...}` | Every ePHI access via the AI tool is captured for the mandatory HIPAA audit trail. |
| **BAA-gated routing** | Prompt containing patient notes sent to a public consumer LLM endpoint | Same prompt routed only to a BAA-covered enterprise endpoint (e.g., Azure OpenAI with signed BAA) | Network/API-gateway rule blocks any PHI-tagged request from reaching a non-BAA-covered destination. |

## Structure — The Three Key Rules
1. **Privacy Rule** — governs use/disclosure of PHI; defines patient rights (access, amendment, accounting of disclosures) and the "minimum necessary" standard.
2. **Security Rule** — governs *electronic* PHI (ePHI) specifically; requires administrative, physical, and technical safeguards.
3. **Breach Notification Rule** — requires notifying affected individuals, HHS, and (for breaches ≥500 people) media, within 60 days of discovery.

## Security Rule Safeguards (most relevant to architects)
- **Administrative**: risk assessments, workforce training, designated security officer, incident response plans.
- **Physical**: facility access controls, workstation security, device/media disposal controls.
- **Technical**: 
  - Access control (unique user IDs, automatic logoff, encryption)
  - Audit controls (logging of ePHI access/activity)
  - Integrity controls (prevent improper alteration/destruction)
  - Transmission security (encryption in transit)

## Key Entities
- **Covered Entity**: providers, health plans, clearinghouses that transmit health info electronically.
- **Business Associate**: any vendor performing functions involving PHI on behalf of a covered entity (this includes cloud/AI providers) — requires a **Business Associate Agreement (BAA)**.
- Business Associates are directly liable under HIPAA (since the 2013 Omnibus Rule), not just contractually — so an AI vendor mishandling PHI can be independently fined.

## Application in Enterprise AI / LLM Systems
- **Vendor selection**: only use LLM/cloud services that (a) offer a BAA and (b) are architecturally configured for HIPAA (e.g., Azure OpenAI Service with a BAA, AWS Bedrock in a HIPAA-eligible configuration, Google Vertex AI with a BAA) — most public consumer AI endpoints do not qualify by default.
- **No training on PHI by the vendor**: BAAs typically must prohibit the model provider from using submitted PHI to improve/train their own foundation models; confirm zero-retention / no-training API configurations.
- **De-identification unlocks flexibility**: HIPAA's Safe Harbor / Expert Determination de-identified data is no longer PHI, so it can be used for broader model training, research, and analytics without a BAA.
- **Audit logging**: every inference call touching PHI needs to be logged with who/what/when for the required audit trail — a first-class requirement in the AI observability/tracing layer, not an afterthought.
- **Encryption**: TLS in transit, AES-256 (or equivalent) at rest for any PHI in prompts, vector stores, fine-tuning datasets, or logs.
- **Human oversight**: clinical-facing AI outputs (diagnosis support, treatment suggestions) should be reviewed by licensed clinicians — reduces both patient-safety and liability risk, and aligns with FDA guidance on clinical decision support software.

## Best Practices
- Maintain a Business Associate inventory mapped to every system/vendor touching PHI.
- Conduct HIPAA-specific risk assessments before launching new AI features, not just generic security reviews.
- Isolate PHI-handling workloads (separate VPC/tenant) from general-purpose AI experimentation environments.
- Build de-identification as a pipeline stage before data reaches non-BAA-covered environments (e.g., a dev sandbox using a third-party low-cost LLM).

## Real-World Risk Examples & Mitigation Techniques

| # | Risk | Concrete Example | Mitigation Technique |
|---|---|---|---|
| 1 | Large-scale breach from inadequate technical safeguards | The Anthem breach (2015, ~78.8M records) resulted in a $16M OCR settlement — the largest HIPAA settlement at the time — driven by insufficient access controls and monitoring. | Layered technical safeguards: MFA, least-privilege IAM, network segmentation, continuous monitoring/alerting on anomalous ePHI access patterns. |
| 2 | AI scribe storing raw audio outside BAA-covered infra | An ambient AI scribe tool auto-uploads raw patient visit audio to a general-purpose (non-BAA) cloud storage bucket for convenience during a pilot. | Restrict all PHI-touching services to BAA-covered, HIPAA-eligible infrastructure only; enforce via infrastructure policy (e.g., cloud org policies blocking non-approved storage services from receiving PHI-tagged data). |
| 3 | Employee "shadow AI" usage | Clinical staff use personal consumer AI accounts to summarize case notes for teaching materials, unaware this sends ePHI to a non-BAA vendor. | Egress/DLP controls blocking unsanctioned AI endpoints from clinical networks; provide an approved in-house alternative; recurring HIPAA-and-AI-specific staff training. |
| 4 | Uncovered sub-processor in the AI vendor chain | A transcription or translation sub-component used by the primary AI vendor isn't itself covered by a BAA, breaking the compliance chain even though the primary vendor is compliant. | Require BAA flow-down clauses to all sub-processors; maintain and periodically audit a sub-processor inventory as part of vendor risk management. |
| 5 | Delayed/missing breach notification | A misconfigured cloud storage bucket backing an AI pipeline exposes ePHI (a pattern behind several real-world OCR-reported incidents, e.g., unsecured databases at various health systems), and notification isn't issued within the 60-day window. | Automated breach detection (CSPM/DLP alerting) tied to an incident response runbook with a pre-built notification workflow and defined ownership, so the 60-day clock is met by design, not by scramble. |

## Expected Interview Questions & Answers

**Q1: What is a BAA and why is it critical when architecting a healthcare AI system?**
A: A Business Associate Agreement is a contract required under HIPAA between a covered entity and any vendor handling PHI on its behalf. It legally obligates the vendor to safeguard PHI per HIPAA's rules. Architecturally, this determines which cloud/AI services are even eligible for use — you can't send PHI to an LLM API unless the vendor offers and has signed a BAA, and the specific service/endpoint is covered under it (not all services from a vendor are BAA-eligible).

**Q2: How would you architect an audit logging system to satisfy HIPAA's Security Rule for an AI-powered clinical assistant?**
A: Log every access/inference event touching ePHI with: user identity, timestamp, action taken, data accessed, and outcome. Logs must be tamper-evident/immutable (e.g., write-once storage, hash chaining), retained per policy (commonly 6 years), and access to the logs themselves restricted and audited. This should be built into the AI gateway/observability layer as a mandatory interception point, not optional instrumentation.

**Q3: Can you use a public LLM API (e.g., default ChatGPT/Claude consumer tier) for a healthcare application? Why or why not?**
A: Generally no — consumer-tier APIs typically don't offer a BAA and may retain/use data for abuse monitoring or model improvement, violating HIPAA. You need an enterprise/HIPAA-eligible tier with a signed BAA and contractual/technical guarantees against training on submitted PHI (e.g., Azure OpenAI with BAA, Bedrock HIPAA-eligible services).

**Q4: What safeguards would you put in the Security Rule's three categories (administrative, physical, technical) for an AI platform processing PHI?**
A: Administrative — risk assessments specific to the AI pipeline, workforce HIPAA training for the ML/eng team, an incident response plan covering model-specific breach scenarios (e.g., prompt injection exfiltrating PHI). Physical — cloud provider's data center controls (inherited via shared responsibility model, validated via vendor's compliance attestations). Technical — encryption at rest/in transit, RBAC/IAM on the model gateway and vector store, comprehensive audit logging, and automatic session timeouts on clinician-facing tools.

**Q5: How does de-identification change what you're allowed to do with health data for AI development?**
A: Properly de-identified data (via Safe Harbor or Expert Determination) is no longer considered PHI under HIAA, removing the BAA/audit/access-control obligations — it can be used more freely for model training, benchmarking, and research, including with vendors that aren't BAA-covered. This is why de-identification pipelines are often a prerequisite gate before data reaches ML experimentation environments.
