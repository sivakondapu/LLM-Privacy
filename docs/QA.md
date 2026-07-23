# AI Privacy — Follow-up Q&A Log

Ad-hoc questions asked while going through the AI Privacy notes, kept here separately so the per-topic files ([PII.md](PII.md), [PHI.md](PHI.md), [GDPR.md](GDPR.md), [HIPAA.md](HIPAA.md), [Data_Anonymization.md](Data_Anonymization.md), [Differential_Privacy.md](Differential_Privacy.md), [Consent_Management.md](Consent_Management.md), [Data_Residency.md](Data_Residency.md), [Right_to_be_Forgotten.md](Right_to_be_Forgotten.md)) stay focused as reference notes. New questions get appended here going forward.

---

## Q1: In PII, suppose some data is really required to invoke a third-party service by an agent — how do you handle that?

Sometimes redaction/masking isn't an option — an agent genuinely needs real PII to invoke a third-party service (e.g., book a shipment, process a payment, look up an insurance claim). The fix is architectural: keep PII out of the **LLM's context**, not out of the **API call**.

**Core pattern — detokenization at the tool-execution boundary:** the LLM never sees the raw value; it reasons over a reference/token and emits a structured tool call using that token. A separate, trusted, non-LLM orchestration layer (the "broker") resolves the token to the real PII from a secure vault/CRM and makes the actual third-party API call. The response fed back to the model is similarly scrubbed rather than echoing the raw PII into context.

```
Bad:  Prompt → "Book a shipment for customer at 221B Baker Street..." 
      → LLM sees/reasons over/often echoes the raw address in output & trace logs.

Good: Prompt → "Book a shipment for customer_ref: CUST_48213"
      → LLM emits: book_shipment(customer_ref="CUST_48213", carrier="FedEx")
      → Trusted broker (not the LLM) resolves CUST_48213 → real address 
        from a secure vault, and calls the FedEx API directly.
      → Raw address never enters the model's prompt, completion, or trace logs.
```

Supporting controls:
- **Field-level allow-listing per tool** — the shipping tool can receive `address`, never `SSN`, enforced by the broker.
- **Scoped/ephemeral tokens where the third party supports it** — e.g., a Stripe/PCI payment token instead of a raw card number.
- **Data minimization** — send only the fields that specific call needs.
- **Human-in-the-loop for high-risk/irreversible calls** (payments, external disclosures).
- **Vendor governance** — since PII genuinely leaves your boundary, confirm the third party is DPA-covered and doesn't retain/train on the data.
- **Audit logging without raw values** — log the token and which fields were sent, not the actual value.

**Why route through a token instead of letting the LLM handle the real PII directly, if it ends up at the third party either way?** Because the risk isn't just "does the third party get it" — it's every place the value passes through *before* that: prompt logs, observability traces, the model provider's abuse-monitoring pipeline, conversation history reused in later turns. Routing through a token means only the trusted broker (code you control and can constrain) and the final API ever see the real value — not an LLM context window you can't fully guarantee won't leak or echo it back.

---

## Q2: Can you elaborate more on embedding inversion, with an example?

Embeddings (dense vectors like `[0.023, -0.041, 0.87, ...]`) are frequently treated as "safe" derived data — just numbers, not the original text. Embedding inversion breaks that assumption: given only the vector, an attacker can reconstruct the original text or infer sensitive facts about it, without ever seeing the raw input.

**Three attack variants, cheapest to most powerful:**

1. **Candidate-set / nearest-neighbor confirmation** — when the space of possible inputs is small/guessable, the attacker embeds their own guesses and compares cosine similarity to the target vector; closest match confirms the guess. No inversion model needed.
2. **Attribute inference** — train a simple classifier on labeled embeddings (e.g., "does this embedding correspond to text mentioning a health condition?") to infer sensitive attributes without recovering exact text.
3. **Full text reconstruction** — if the attacker knows the embedding model used, they generate large volumes of `(text, embedding)` pairs by querying it themselves, then train a decoder to map embeddings back to text. Real research: *"Text Embeddings Reveal (Almost) As Much As Text"* (Morris et al., 2023) — **Vec2Text** recovered exact original text for ~92% of 32-token inputs purely from their embeddings.

**Concrete example:**
```
Raw clinical note: "Patient John Doe, 45, diagnosed with HIV, started antiretroviral therapy."
→ Embedded and stored in a vector DB for semantic search.
→ Team exports the embedding vectors (not the raw text) to a partner team for 
  "usage pattern analysis," reasoning that vectors alone are de-identified.
```
- *Attribute-inference version:* partner trains a classifier on embeddings known to mention specific diagnoses, scans the exported vectors, flags which patients likely have HIV — PHI leaked through inference alone.
- *Candidate-set version:* already suspecting it's John Doe (from metadata like timestamp/department), attacker embeds a few candidate notes and finds which vector is closest — confirming the actual diagnosis.
- *Full-reconstruction version:* knowing the embedding model, attacker runs a Vec2Text-style inversion model and recovers text close to the original verbatim — fully defeating the "we only shared vectors" reasoning.

**The common failure: treating embeddings as de-identified.** They're a lossy but recoverable encoding of the original text, not an anonymization technique.

**Mitigations, in priority order:**
| Mitigation | What it does |
|---|---|
| Treat embeddings as sensitive as the source text | Same access control, encryption, IAM/RBAC on the vector DB. |
| Never expose raw vectors externally | Only expose search *results* (top-k, scores) via API, never the raw vector array. |
| Redact/generalize before embedding | Strip identifiers before embedding, so inversion doesn't recover identifying detail. |
| Rate-limit/monitor vector search APIs | Candidate-set attacks need many probing queries — catch the pattern. |
| Noise injection / DP on embeddings | Formal reduction in invertibility at some utility cost (active research area). |
| Restrict which embedding models are used for sensitive data | Self-hosted/enterprise models over public APIs — inversion generally needs the attacker to have/replicate the same model. |

---

## Q3: Can I use tokenization with RAG?

Yes — common pattern for regulated RAG systems (healthcare, finance, insurance). But there's a real tension: **tokens are semantically meaningless to an embedding model**, so naive tokenize-then-embed wrecks retrieval quality.

**Approach A — Tokenize, then embed (naive, has a problem):**
```
"Patient John Doe, SSN 123-45-6789, diagnosed with diabetes"
→ tokenize → "Patient PERSON_TOK_881, SSN_TOK_552, diagnosed with diabetes"
→ embed this tokenized text → store in vector DB
```
Problem: a query embedding for "John Doe" won't semantically match `PERSON_TOK_881` — similarity search degrades badly on exactly the fields you tokenized.

**Approach B — Decouple retrieval from generation (recommended):**
```
Ingestion:
  Raw doc → PII detector redacts for indexing: "Patient [PERSON], SSN [ID], diagnosed with diabetes"
  → embed the REDACTED version → store in vector DB (no raw PII, no embedding-inversion risk)
  → the actual tokenized (reversible) full text stored separately in a secure document 
    store, keyed by the same chunk/doc ID

Retrieval + generation:
  User query → semantic search against redacted embeddings → top-k chunk IDs returned
  → trusted broker fetches REAL tokenized content for those chunk IDs from the secure store
  → detokenizes (with access-control check on the requesting user/session)
  → real content passed into the LLM's context for generation only at this final step
```
Keeps PII out of the vector DB entirely, while preserving retrieval quality since search runs against clean, generalized text.

**Key design decisions:**
- **Deterministic tokenization per entity** — the same real "John Doe" must map to the same token everywhere, or cross-document retrieval/aggregation breaks.
- **Detokenize only at generation time, with access control** — same broker pattern as the agentic tool-calling case (Q1).
- **Redact (not tokenize) the indexed/embedded copy** — it only needs to support search, not output, so irreversible redaction is fine there and avoids the semantic-matching problem.
- **Query-side handling** — if a user's query itself contains PII, it needs the same tokenize-or-strip treatment before hitting vector search.

**Tradeoffs:** extra latency (vault/store round trip at generation time), more moving parts (two representations of every document plus the vault mapping), and you still need output-side guardrails since the LLM legitimately has real PII in context during generation.

---

## Q4: Why detokenize before giving data to the LLM — why not keep a reference and only detokenize inside tool calls?

Right for a specific but important subset of cases — need to separate "relay" from "reasoning."

**Where token-passing-all-the-way-through works: relay-only fields.** If the LLM just needs to echo a value back without reasoning about its content, never detokenize into the LLM's context at all — keep the token in the retrieved chunk, let the LLM include the token literally in its generated text, and substitute the real value only in a final post-processing step (broker moved to the *output* boundary instead of the input boundary):
```
Retrieved chunk (tokenized): "Confirmation number: CONF_TOK_881, Address: ADDR_TOK_552"
LLM generates: "Your confirmation number is CONF_TOK_881, and it will ship to ADDR_TOK_552."
Broker substitutes tokens → real values → final text shown to authorized user:
"Your confirmation number is FDX-88213, and it will ship to 221B Baker Street."
```
This is genuinely better than detokenizing before generation for these fields — the LLM's context, completion, and any logs/traces never contain raw PII at all.

**Where it breaks down: reasoning over the value.** An LLM can only generate useful output about information it actually has. If the task requires reasoning/synthesizing/deciding based on the actual content, a token gives it nothing to work with:
- *"Does this patient's blood pressure look abnormal for their age?"* — needs the real number, not `BP_TOK_119`.
- *"Summarize the patient's condition and flag drug interactions with their medication."* — needs to actually know "diabetes" and "metformin," not two opaque tokens.
- *"Given the diagnosis, what follow-up questions should the doctor ask?"* — depends entirely on what the diagnosis actually is.

In these cases the real value has to enter the model's context at generation time — the output is a function of the value's meaning, not a template slot-fill.

**Practical answer: a field-by-field policy, not one blanket rule.**
| Field type | Pattern |
|---|---|
| Pure identifiers/lookup values (confirmation numbers, addresses quoted back, account numbers) | Token stays in context and output end-to-end; broker substitutes only at final display. |
| Content the model must reason/synthesize/decide over (diagnosis, financial figures being analyzed, free-text notes being summarized) | Must be detokenized before generation, with access-control and output guardrails. |

**Security nuance:** if substituting tokens in the LLM's *output* text, don't do a blind regex replace-any-token-shaped-string. The broker must only substitute tokens that were actually part of *this session's* authorized retrieval set — otherwise a prompt injection or hallucination could cause the model to emit a token pattern belonging to a different customer's record, and naive substitution would leak someone else's PII. Maintain an explicit allow-list of "tokens legitimately retrieved for this request" and reject substitution for anything outside it.

---

## Q5: How do you maintain privacy when storing RAG data in embeddings?

Privacy in RAG isn't one control — it's several, at different stages of the pipeline.

**1. Ingestion — decide what should even become an embedding**
- **Data minimization first**: don't embed more than the RAG use case needs. If a field will never be searched on, it doesn't need to be in the indexed representation at all.
- **Redact/generalize sensitive content before embedding** — names, IDs, exact diagnoses/financial figures replaced with placeholders (`[PERSON]`, `[SSN]`, `[DIAGNOSIS]`) or generalized ("a chronic condition" instead of "HIV"). This is what actually keeps the vector DB from becoming a PII store.
- **Consent-aware filtering** — check the record's consent metadata before it ever reaches the embedding step; don't index data that lacks a legal basis for this use.
- **Data residency at the ingestion boundary** — if using a third-party embedding API, confirm it processes/stores in the required region. Sending raw text to a public embedding API is itself an exposure event, not just an inference-time one.

**2. Storage — decouple "searchable" from "sensitive"**

This is the core pattern from Q3 above:
```
Vector DB stores:      embeddings of REDACTED/generalized text  (safe if leaked/inverted)
Secure document store: the real (or reversibly tokenized) full content, keyed by chunk ID
```
- **Never store raw PII directly as vector-DB metadata** — metadata fields (source, user_id, timestamps) are just as leakable as the vector itself and often get overlooked; apply the same access control to metadata as to the vectors.
- **Encrypt at rest** — both the vector DB and the secure document store, with separate encryption keys/vaults if feasible so a single compromised credential doesn't unlock everything.
- **Tenant/document-level isolation** — separate namespaces or index partitions per tenant, not just a shared index with a `tenant_id` filter that a bug could bypass (the classic cross-tenant RAG leak).

**3. Retrieval — enforce access control at query time**
- **ACL-aware retrieval** — the query must carry the requesting user's permissions, and the vector search must filter by document/tenant ACLs *before* returning results, not rely on post-hoc filtering.
- **Rate-limit and monitor vector search** — defends against candidate-set/nearest-neighbor inversion probing (Q2 above).
- **Never expose raw vectors through any API** — only similarity results (top-k + scores), even to internal analytics teams.

**4. Generation — control what enters the LLM's context**
- **Field-by-field detokenization policy** (Q4 above) — relay-only fields stay tokenized through generation and get substituted at output; fields the model must reason over get detokenized just before generation, with an access-control check tied to the requesting user's session.
- **Output guardrails** — since the LLM may legitimately have real PII in context at this stage, run output-side PII/PHI filtering to catch accidental leakage into the wrong response.

**5. Lifecycle — keep it privacy-compliant over time**
- **Erasure propagation** — deleting a source document must cascade to its chunks *and* embeddings in the vector DB, not just the primary record. A stale embedding is still a privacy liability even after the "source of truth" is deleted.
- **Re-indexing on consent change** — if a user revokes AI-use consent, their chunks need to be excluded/removed from the index, not just flagged.
- **Audit logging of retrieval, not just ingestion** — log which chunks were retrieved for which query/user, since that's the actual point of disclosure (relevant for HIPAA's audit-trail requirement).

**Quick mental model:** index what's safe to search on; store what's sensitive separately, behind access control; only let the two meet — real content inside the LLM's context — at the moment generation actually requires it, for the shortest time and narrowest scope possible.
