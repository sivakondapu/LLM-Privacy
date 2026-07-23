# PII (Personally Identifiable Information)

## Overview
PII is any data that can identify a specific individual, either on its own (direct identifiers) or when combined with other data (indirect/quasi-identifiers).

- **Direct identifiers**: name, SSN/national ID, passport number, email, phone number, biometric data, government ID, precise geolocation, IP address (in many jurisdictions), account/device IDs.
- **Quasi/indirect identifiers**: date of birth, ZIP/postal code, gender, job title, employer — individually harmless, but combinable ("linkage attack") to re-identify someone (classic example: ZIP + DOB + gender uniquely identifies ~87% of the US population).
- **Sensitive PII** (a stricter subset, often regulated separately): race, religion, sexual orientation, union membership, criminal history, financial account numbers, biometric/genetic data — usually requires heightened protection (see GDPR "special category data").

## Simple Examples (Before → After)

These show the *technique name* next to what actually happens to the data — the fastest way to remember which mitigation is which.

| Technique | Before | After | What's happening |
|---|---|---|---|
| **Masking** | Aadhar: `1234 5678 9123` | `XXXX XXXX 9123` | Hide most of the value, keep a small visible part (last 4 digits) so support staff can still verify identity without seeing the full number. |
| **Masking** | Credit card: `4111 1111 1111 1234` | `**** **** **** 1234` | Same idea — irreversible display-layer masking, original value still exists safely in the backend. |
| **Redaction** | "My name is Rahul Sharma, email rahul@gmail.com" | "My name is `[NAME]`, email `[EMAIL]`" | The value is stripped out entirely before the text reaches an LLM prompt, log file, or training set — nothing is stored, not even masked. |
| **Tokenization** | Card number `4111111111111234` | `TOK_9f8a7b3c1e` | The real value is swapped for a random token; the mapping is kept in a separate secure vault, so it's *reversible* only by an authorized system — unlike masking/redaction. |
| **Pseudonymization** | Name: `Rahul Sharma` | `Customer_48213` | Identifier is replaced with an artificial one via a lookup table — still "personal data" under GDPR because it *can* be re-linked by whoever holds the table. |
| **Anonymization** | Row: `Rahul Sharma, 34, Bangalore, ₹8,45,000 salary` | Row: `Person, 30-40, Bangalore region, ₹8L-9L salary` | Identifiers generalized/removed so thoroughly that linking it back to Rahul is no longer realistically possible — this is what takes data outside GDPR/PII scope (see [[Data_Anonymization]]). |

**Rule of thumb:** if you can reverse it (with a key/vault/lookup table), it's masking/tokenization/pseudonymization — still regulated data. If you genuinely can't reverse it, it's anonymization — usually no longer regulated as PII.

## Why It Matters for Enterprise AI Architects
LLM and AI pipelines touch PII at multiple points: training data, RAG document stores, prompts/completions logged for observability, fine-tuning datasets, embeddings, and third-party model APIs. A leak can happen through:
- **Model memorization** — LLMs can regurgitate PII seen during training (verbatim extraction attacks).
- **Prompt/response logging** — observability and analytics pipelines capturing raw user input.
- **RAG retrieval** — vector databases indexing documents containing PII, later surfaced to unauthorized users.
- **Third-party API calls** — sending PII to external LLM providers (OpenAI, Anthropic, etc.) without a Data Processing Agreement (DPA) or with retention enabled.
- **Embeddings leakage** — embeddings can sometimes be inverted to reconstruct source text.

## Key Concepts & Techniques
- **PII discovery/classification**: automated scanning (regex, NER models, tools like AWS Macie, Microsoft Purview, Google DLP) to find PII across structured/unstructured data.
- **Data minimization**: collect/process only what's necessary (core privacy-by-design principle).
- **Masking/Redaction**: replacing PII with placeholders (`[NAME]`, `[EMAIL]`) before it enters prompts, logs, or training sets.
- **Tokenization**: replacing PII with a reversible token stored in a secure vault (different from anonymization — re-identifiable by authorized systems).
- **Pseudonymization**: replacing identifiers with artificial identifiers; reduces risk but is still considered personal data under GDPR since re-identification is possible.
- **Anonymization**: irreversible removal of identifying power (see [[Data_Anonymization]]).
- **PII-aware guardrails**: input/output filters (e.g., Presidio, AWS Comprehend PII, Azure AI Content Safety) that detect and block/redact PII in LLM prompts and completions in real time.
- **Access control & encryption**: PII must be encrypted at rest/in transit and access-scoped via IAM/RBAC.

## Application in Enterprise AI / LLM Systems
- Scrub PII from fine-tuning and RAG corpora before ingestion.
- Apply PII detection guardrails at the prompt gateway (pre-inference) and at the response filter (post-inference).
- Redact PII in observability/tracing logs (prompt logging) — critical since traces are often retained long-term and widely accessible to engineers.
- Contractually and technically ensure third-party LLM providers don't train on your PII (zero-retention API tiers, opt-out of data usage).
- Design vector DB metadata filtering so retrieval respects the same access controls as the source PII (avoid "RAG leaks PII across tenants" bugs).

## Handling PII in Agentic Tool-Calling Systems

Sometimes redaction/masking isn't an option — an agent genuinely needs real PII to invoke a third-party service (e.g., book a shipment, process a payment, look up an insurance claim). The fix is architectural: keep PII out of the **LLM's context**, not out of the **API call**.

**Core pattern — detokenization at the tool-execution boundary:** the LLM never sees the raw value; it reasons over a reference/token and emits a structured tool call using that token. A separate, trusted, non-LLM orchestration layer (the "broker") resolves the token to the real PII from a secure vault/CRM and makes the actual third-party API call. The response fed back to the model is similarly scrubbed (e.g., "shipment booked, tracking: FEDEX123") rather than echoing the raw PII into context.

```
Bad:  Prompt → "Book a shipment for customer at 221B Baker Street..." 
      → LLM sees/reasons over/often echoes the raw address in output & trace logs.

Good: Prompt → "Book a shipment for customer_ref: CUST_48213"
      → LLM emits: book_shipment(customer_ref="CUST_48213", carrier="FedEx")
      → Trusted broker (not the LLM) resolves CUST_48213 → real address 
        from a secure vault, and calls the FedEx API directly.
      → Raw address never enters the model's prompt, completion, or trace logs.
```

This is effectively **tokenization** (see the Simple Examples table above) applied to agent tool-calling, plus a few supporting controls:

- **Field-level allow-listing per tool** — explicitly define which PII fields each tool may receive (e.g., the shipping tool gets `address`, never `SSN`), enforced by the broker, not left to the LLM's judgement.
- **Scoped/ephemeral tokens where the third party supports it** — e.g., pass a Stripe/PCI payment token instead of a raw card number, so neither the agent nor your backend ever handles the real number.
- **Data minimization** — send only the fields the third party actually needs for that call, not the full customer profile.
- **Human-in-the-loop for high-risk calls** — require explicit approval before an agent autonomously sends PII to an external service, especially for irreversible actions (payments, external disclosures).
- **Vendor governance** — since PII genuinely leaves your boundary, this is also a DPA/vendor-risk problem: confirm the third party doesn't retain/train on the data and is contractually covered (same logic as sub-processor chains in [[Consent_Management]]).
- **Audit logging without raw values** — log `{tool: "book_shipment", customer_ref: "CUST_48213", fields_sent: ["address","phone"]}` rather than the actual address, preserving traceability without duplicating the exposure.

## Embedding Inversion — Deep Dive

Embeddings (dense vectors like `[0.023, -0.041, 0.87, ...]`) are frequently treated as "safe" derived data — just numbers, not the original text. Embedding inversion breaks that assumption: given only the vector, an attacker can reconstruct the original text or infer sensitive facts about it, without ever seeing the raw input.

**Three attack variants, from cheapest to most powerful:**

1. **Candidate-set / nearest-neighbor confirmation** — when the space of possible inputs is small or guessable, the attacker embeds their own guesses and compares cosine similarity to the target vector; the closest match confirms which guess was correct. No inversion model needed at all.
2. **Attribute inference** — train a simple classifier on labeled embeddings (e.g., "does this embedding correspond to text mentioning a health condition?") to infer sensitive attributes without recovering the exact text. Cheap and often damaging enough on its own.
3. **Full text reconstruction** — if the attacker knows which embedding model produced the vector (common, since most teams use a handful of well-known models), they can generate large volumes of `(text, embedding)` pairs by querying that model themselves, then train a decoder to map embeddings back to text. Real research — *"Text Embeddings Reveal (Almost) As Much As Text"* (Morris et al., 2023) — introduced **Vec2Text**, which recovered the *exact* original text for ~92% of 32-token inputs purely from their embeddings.

**Concrete example:**

```
Raw clinical note: "Patient John Doe, 45, diagnosed with HIV, started antiretroviral therapy."
→ Embedded and stored in a vector DB for semantic search.
→ Team exports the embedding vectors (not the raw text) to a partner team for 
  "usage pattern analysis," reasoning that vectors alone are de-identified.
```

- *Attribute-inference version:* the partner trains a classifier on embeddings known to mention specific diagnoses, scans the exported vectors, and flags which patients' records likely mention HIV — PHI leaked through inference, no raw text ever seen.
- *Candidate-set version:* already suspecting it's John Doe (from other metadata like timestamp/department), the attacker embeds a few candidate notes ("...diagnosed with diabetes," "...with HIV," "...with hypertension") and finds which one's vector is closest to the real one — confirming the actual diagnosis.
- *Full-reconstruction version:* knowing the embedding model used, the attacker runs a Vec2Text-style inversion model against the exported vectors and recovers text close to the original note verbatim — fully defeating the "we only shared vectors" reasoning.

The common failure: **treating embeddings as de-identified.** They're a lossy but recoverable encoding of the original text, not an anonymization technique.

**Mitigations, in priority order:**

| Mitigation | What it does |
|---|---|
| Treat embeddings as sensitive as the source text | Same access control, encryption at rest/in transit, IAM/RBAC on the vector DB — "it's just a vector" doesn't exempt it from PII controls. |
| Never expose raw vectors externally | Only expose *search results* (top-k matches, similarity scores) via API — never let a partner/client pull the raw embedding array itself. |
| Redact/generalize before embedding | Strip names and exact identifiers from text before embedding (e.g., "Patient diagnosed with a chronic condition" instead of "...with HIV") — so a successful inversion still doesn't recover identifying detail. |
| Rate-limit and monitor vector search/embedding APIs | Candidate-set attacks require many probing queries — anomaly detection on query volume/patterns catches bulk-probing behavior. |
| Noise injection / DP on embeddings | Add calibrated noise before storing/releasing embeddings, trading some retrieval quality for a formal reduction in invertibility (active research area, not yet a mature standard). |
| Restrict which embedding models are used for sensitive data | Prefer self-hosted or enterprise-tier models you control over widely-available public embedding APIs — inversion attacks generally require the attacker to have (or replicate) the same model. |

## Best Practices
- Data minimization and purpose limitation as default design constraints.
- PII inventory/data map maintained and kept current (required for GDPR Article 30 records).
- Automated PII scanning integrated into CI/CD for data pipelines.
- Differentiate pseudonymized (still regulated) vs. truly anonymized (regulation may not apply) data.

## Real-World Risk Examples & Mitigation Techniques

| # | Risk | Concrete Example | Mitigation Technique |
|---|---|---|---|
| 1 | Training-data memorization/regurgitation | Researchers (Carlini et al.) extracted verbatim emails, phone numbers, and names from GPT-2 by prompting it with specific prefixes — the model had memorized rare training sequences. | Deduplicate training data (near-duplicates drive memorization); train with DP-SGD to bound any single record's influence (see [[Differential_Privacy]]); run extraction-attack red-teaming before release; prefer RAG over fine-tuning for personal data. |
| 2 | Prompt/response logs leaking PII | A support chatbot logs raw user prompts (including SSNs typed by confused users) into a general-purpose observability tool accessible to the entire engineering org. | Pre-log redaction middleware (Presidio/NER-based scrubber) at the logging layer before persistence; RBAC-restrict log access; short retention windows; tokenize instead of storing raw values when replay is needed. |
| 3 | RAG cross-tenant/cross-user leakage | A multi-tenant SaaS chatbot retrieves and surfaces another customer's uploaded contract because the vector DB query had no tenant filter — embeddings alone carry no access control. | Enforce document/tenant-level ACL filters at retrieval time (metadata-scoped queries); use per-tenant namespaces/indexes in the vector DB; test retrieval isolation as part of CI. |
| 4 | Sending PII to third-party LLM APIs | A dev team pipes raw customer emails into a consumer-tier LLM API for a prototype; the vendor's default terms allow using submitted data to improve their models. | Use enterprise/zero-retention API tiers; redact PII before the call; require a DPA with no-training clauses; add PII scanning at the API gateway as an egress control. |
| 5 | Embedding inversion | Vec2Text-style attacks recovered exact original text for ~92% of 32-token inputs purely from their embeddings (Morris et al., 2023) — see the Embedding Inversion Deep Dive below for the full mechanics and a worked clinical-notes example. | Encrypt embeddings at rest; restrict vector DB access via IAM; never expose raw vectors externally (only search results); redact/generalize sensitive text before embedding; rate-limit vector search APIs. |
| 6 | Linkage/re-identification via quasi-identifiers | Combining a "de-identified" dataset's ZIP+DOB+gender fields with public voter rolls re-identifies specific individuals (classic Sweeney re-identification methodology). | Apply k-anonymity/generalization/suppression on quasi-identifiers (see [[Data_Anonymization]]); prefer differential privacy for aggregate releases. |

## Expected Interview Questions & Answers

**Q1: How would you prevent an LLM from leaking PII it saw during training?**
A: Multiple layers — scrub/redact PII from training data before fine-tuning; use differential privacy (DP-SGD) during training to bound memorization; apply output-side guardrails to detect and block PII in generations; conduct extraction-attack red-teaming before release; prefer RAG over fine-tuning for anything containing PII so the model doesn't "memorize" it, and control access at the retrieval layer instead.

**Q2: What's the difference between pseudonymization and anonymization, and why does it matter legally?**
A: Pseudonymization replaces identifiers with artificial ones but keeps a way to re-link (e.g., a lookup table); GDPR still treats this as personal data. Anonymization irreversibly removes identifying power such that re-identification is not reasonably possible; GDPR does not apply to truly anonymized data. Architecturally, this changes what compliance obligations (breach notification, DSARs) apply to a given dataset.

**Q3: How do you handle PII in prompt logs used for observability/debugging?**
A: Redact/mask PII before it's persisted (using an NER-based or regex-based scrubber at the logging middleware layer), apply short retention windows, restrict log access via RBAC, and where full-fidelity debugging is needed, use reversible tokenization with strict access controls rather than storing raw PII.

**Q4: A RAG system retrieves a document containing another user's PII into a chatbot response. How did this happen and how do you fix it?**
A: Likely a metadata/ACL gap — the vector store didn't enforce document-level access control during retrieval (embeddings don't inherently carry permissions). Fix: enforce row/document-level security filters in the vector DB query (tenant/user scoping), or maintain a permission-aware retrieval layer that checks ACLs before passing chunks to the LLM context.

**Q5: What tools/approaches would you use to automatically detect PII at scale across an enterprise data lake?**
A: Cloud-native DLP scanners (AWS Macie, GCP DLP, Azure Purview), open-source NER-based detectors (Microsoft Presidio, spaCy-based classifiers), pattern/regex matching for structured identifiers (SSN, credit card via Luhn check), combined with a data catalog to tag and continuously monitor newly ingested data.

**Q6: What is a linkage/re-identification attack, and how do you defend against it in an analytics/ML context?**
A: Combining multiple quasi-identifiers (ZIP, DOB, gender) across datasets to re-identify an "anonymized" individual. Defenses: k-anonymity/l-diversity/t-closeness on quasi-identifiers, differential privacy for aggregate queries, limiting the granularity of released data, and suppressing/generalizing rare combinations.

**Q7: An AI agent needs to call a third-party shipping API with a customer's real home address to complete a task. You can't redact the address — the API genuinely needs it. How do you design this safely?**
A: Don't put the raw PII in the LLM's context at all — keep it out of the model, not out of the API call. The LLM should reason and act over a reference/token (e.g., `customer_ref: CUST_48213`), emitting a structured tool call using that token. A separate, trusted, non-LLM orchestration/broker layer intercepts the call, resolves the token to the real address from a secure vault or CRM, and makes the actual third-party API call directly — so the raw address never appears in the model's prompt, completion, or trace logs. Layer on field-level allow-listing per tool (this tool may receive `address`, never `SSN`), data minimization (send only the fields that specific call needs), human approval for high-risk/irreversible calls, and audit logging that records the token and fields sent rather than the raw value. Since the PII does genuinely leave your boundary, this is also a vendor-governance problem — confirm the third party is covered by a DPA and doesn't retain/train on the data.

**Q8: Why is passing a `customer_ref` token to a tool better than just letting the LLM handle the real PII directly, if the data ends up at the third party either way?**
A: The risk isn't only "does the third party get the PII" — it's every place the value passes through *before* that. If the raw address sits in the LLM's prompt/context, it also lands in prompt logs, observability traces, potentially the model provider's abuse-monitoring pipeline, and any conversation history reused in later turns — multiplying the exposure surface far beyond the one legitimate API call. Routing through a token means only the trusted broker component and the final third-party API ever see the real value, and that broker is a piece of code you control and can constrain (allow-listing, logging, approval gates) — unlike an LLM's context window, which you can't fully guarantee won't leak, memorize, or echo back what it was shown.

**Q9: Your team wants to share embedding vectors (not raw text) with a partner team for analytics, reasoning that vectors are already "de-identified." Is that reasoning safe?**
A: No — this is a common but incorrect assumption. Embeddings are a lossy but often recoverable encoding of the original text, not an anonymization technique. If the partner knows (or can guess) the embedding model used, they can run inversion attacks: a full reconstruction model (e.g., Vec2Text-style, shown to recover ~92% of short texts verbatim), a cheaper attribute-inference classifier (e.g., detecting which vectors likely correspond to a sensitive diagnosis), or — if they already have a shortlist of candidates — a simple nearest-neighbor comparison to confirm which candidate matches. The fix: treat embeddings with the same access controls as the source text, never export raw vectors externally (only expose search results/similarity scores through a controlled API), and redact/generalize sensitive fields before embedding in the first place so even a successful inversion doesn't recover identifying detail.

**Q10: How would you design a vector database exposed to an internal analytics team so it can't be used for embedding inversion attacks?**
A: Don't let the analytics team query or export raw embedding vectors at all — expose only an aggregated or search-result interface (e.g., "top-k similar documents" with scores, not the vectors themselves). Apply the same IAM/RBAC and audit logging to the vector DB as any other PII store. Rate-limit and monitor query patterns to catch candidate-set/nearest-neighbor probing (a sudden burst of near-identical embedding queries is a strong signal). If the analytics use case doesn't require the exact source text, redact/generalize sensitive fields before the data is ever embedded, so the vectors are lower-risk even if inverted.
