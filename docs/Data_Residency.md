# Data Residency

## Overview
Data residency refers to legal/regulatory requirements that data about individuals in a given jurisdiction be stored (and sometimes processed) within that jurisdiction's geographic/legal boundaries. Related but distinct concepts:
- **Data residency**: *where data is stored*.
- **Data sovereignty**: data is subject to the laws of the country where it's located (even if a foreign company operates the infrastructure).
- **Data localization**: a stricter legal *requirement* (not just a choice) that certain data must stay within national borders (e.g., Russia, China, India for certain categories).

## Simple Examples (Before → After)

| Technique | Before | After | What's happening |
|---|---|---|---|
| **Regional endpoint routing** | EU user's request sent to `api.openai.com` (routes through US infrastructure) | EU user's request sent to an EU-region endpoint, e.g. Azure OpenAI in `swedencentral`, or a provider's EU Data Boundary deployment | Same model, different physical/legal location for processing and storage — keeps the data inside the EU/EEA. |
| **In-country storage** | Indian bank's customer chat logs replicated across global cloud regions by default | Data pinned to AWS `ap-south-1` (Mumbai) only, replication to other regions blocked by policy | Satisfies RBI/data-localization expectations that certain financial data stays within India. |
| **Sovereign cloud** | Government agency uses a standard multi-tenant global cloud region | Agency uses a region-locked "sovereign cloud" offering operated under local jurisdiction (e.g., Microsoft EU Data Boundary, AWS European Sovereign Cloud) | Addresses not just *where* data sits (residency) but *whose laws* govern it (sovereignty) — relevant when a foreign parent company could otherwise be compelled to disclose data. |
| **Infra guardrail** | Vector DB's auto-replication feature silently copies data to a second region for redundancy | Infrastructure-as-code policy blocks any resource/replica from being created outside the approved region list | Prevents a well-intentioned reliability feature from accidentally causing a residency violation. |

## Why It Matters for Enterprise AI Architects
AI/LLM infrastructure is often cloud-based and globally distributed by default (foundation model APIs frequently route through a small number of regions). This creates direct tension with residency requirements:
- GDPR restricts transferring EU personal data outside the EU/EEA without safeguards (SCCs, adequacy decisions) — see [[GDPR]].
- Many countries have sector-specific or blanket localization laws: China (PIPL — requires security assessment for cross-border transfer of important/personal data), Russia (data localization law requiring Russian citizens' personal data to be initially stored on servers within Russia), India (RBI mandates payment data stored only in India), various Middle Eastern and APAC frameworks.
- Government/public-sector and financial-services contracts frequently mandate in-country or in-region data storage as a contractual/regulatory condition.

## Key Concepts
- **Regional model deployment**: choosing LLM provider regions/endpoints that keep inference and data storage within the required jurisdiction (e.g., Azure OpenAI EU data boundary, AWS Bedrock regional endpoints, Anthropic's regional API options).
- **Data transfer mechanisms** (for when cross-border transfer is unavoidable): Standard Contractual Clauses (SCCs), Binding Corporate Rules (BCRs), adequacy decisions, the EU-US Data Privacy Framework.
- **Sovereign cloud offerings**: cloud providers now offer region-locked, sometimes locally-operated infrastructure (e.g., Microsoft's EU Data Boundary, AWS European Sovereign Cloud) specifically to meet residency + sovereignty requirements together.
- **Sub-processor transparency**: even if your primary infrastructure is in-region, an LLM vendor's own sub-processors (e.g., a third-party moderation API) might process data elsewhere — must be tracked and disclosed.
- **Data-in-transit vs. data-at-rest residency**: some regulations focus only on storage location; others also restrict where processing (including transient inference) can occur — a stricter and harder constraint for real-time AI inference.

## Application in Enterprise AI / LLM Systems
- Select LLM provider regions/endpoints (and confirm via contract, not just marketing) that guarantee both storage and inference occur within the required jurisdiction.
- For multi-region enterprises, architect the AI platform with **regional routing** — a gateway that directs requests to the correct in-region model deployment based on the data subject's jurisdiction/tenant configuration.
- RAG/vector databases must also respect residency — embeddings and indexed documents containing personal data need to be stored in-region, not just the LLM inference call.
- Verify whether the chosen model provider retains prompts/logs in a different region than the primary inference endpoint (a common gap — inference might be EU-based but abuse-monitoring logs shipped to a US region).
- Data residency requirements often intersect with disaster recovery design — a DR region must also satisfy residency constraints, which can limit failover options (see [[../Enterprise_Architecture]] disaster recovery patterns).

## Best Practices
- Maintain a data residency map: which data categories, which jurisdictions, which storage/processing locations, mapped to the specific regulation driving the requirement.
- Contractually require AI vendors to disclose all regions where data is stored/processed/logged, including sub-processors.
- Prefer vendors offering region-pinned or sovereign-cloud deployment options for regulated workloads.
- Test residency compliance as part of the platform's compliance validation — don't assume default cloud region config is correct.

## Real-World Risk Examples & Mitigation Techniques

| # | Risk | Concrete Example | Mitigation Technique |
|---|---|---|---|
| 1 | Default global routing violating transfer restrictions | A team wires a chatbot to a default global LLM API endpoint, unknowingly routing EU health-related conversation data through US servers — the exact scenario Schrems II made legally fraught by invalidating the EU-US Privacy Shield. | Use region-pinned model endpoints (e.g., an EU data-boundary deployment); apply SCCs plus supplementary technical measures (encryption) when any cross-border transfer is unavoidable. |
| 2 | Cross-border transfer breaching localization law | A company processes Chinese users' AI chat logs on US-based servers, breaching PIPL's requirement for a security assessment (or local storage) for cross-border transfer of personal/important data. | Deploy a locally-hosted or licensed in-country model/infrastructure partner for jurisdictions with hard localization requirements; conduct the required cross-border transfer security assessment where transfer is unavoidable. |
| 3 | Silent cross-region replication | A vector database's built-in high-availability feature silently replicates data to a secondary AWS region for redundancy, violating a residency commitment without any team noticing. | Infrastructure-as-code guardrails restricting resource deployment/replication to approved regions; automated compliance scanning (e.g., cloud config rules) flagging out-of-region resources. |
| 4 | Sub-processor processing outside the contracted region | A transcription or moderation API used inside an "EU-hosted" AI pipeline actually processes audio on servers outside the EU, undermining the residency guarantee given to customers. | Contractually require and technically verify (e.g., geo-IP/request logging audits) that every sub-processor in the pipeline honors the same regional constraint as the primary vendor. |
| 5 | DR failover breaking residency | A disaster recovery drill fails over an EU-resident workload to a US DR region for capacity reasons, violating the same transfer restrictions the primary deployment was designed to satisfy. | Design DR/failover pairs within the same adequacy zone (e.g., EU-to-EU cross-region failover only); make residency an explicit DR architecture requirement, tested during drills, not discovered during one. |

## Expected Interview Questions & Answers

**Q1: A multinational company wants a single global AI chatbot, but EU and Chinese regulations both restrict where personal data can be processed. How do you architect this?**
A: Use a regional routing/gateway pattern rather than a single global deployment — route requests to region-pinned model endpoints (e.g., an EU-hosted deployment for EU users honoring GDPR's transfer restrictions, an in-China-compliant deployment or locally licensed provider for Chinese users under PIPL). Keep RAG/vector stores and logs region-scoped to match. The application layer stays global/shared, but the data plane (inference, storage, logs) is jurisdiction-aware.

**Q2: What's the difference between data residency and data sovereignty, and why does that distinction matter when picking a cloud AI vendor?**
A: Residency is about physical/geographic storage location. Sovereignty is about which country's laws apply to the data, which depends not just on location but on who controls the infrastructure — e.g., a US company's servers physically located in the EU can still be subject to US law (e.g., the CLOUD Act) demanding data disclosure, creating a sovereignty gap even when residency is satisfied. This is why some regulated customers require "sovereign cloud" offerings operated by in-country entities, not just in-region data centers of a foreign company.

**Q3: How do you ensure a RAG pipeline doesn't violate data residency requirements?**
A: Residency has to be enforced at every layer the data touches, not just the LLM call: the vector database storing embeddings/documents, the document store holding source content, and any logging/tracing system capturing retrieved context — all need to be deployed in the required region. A common gap is embeddings being computed via a global/US-based embedding API even when the LLM inference itself is region-pinned — the embedding step must also respect residency.

**Q4: A vendor says their LLM API is "hosted in the EU" — what would you verify before trusting that for a GDPR-sensitive workload?**
A: Verify: (1) inference actually occurs in-region, not just the customer-facing endpoint; (2) prompt/completion logs, abuse-monitoring data, and any caching layers are also EU-stored, not shipped elsewhere; (3) sub-processors (e.g., a separate moderation API) are disclosed and also EU-based or covered by valid transfer mechanisms; (4) this is contractually guaranteed (DPA with residency clause), not just a marketing claim — get it in the SCCs/DPA.

**Q5: How does data residency affect disaster recovery design for an AI platform?**
A: DR/failover regions must also satisfy the same residency constraints as the primary region — you can't fail over an EU-resident workload to a US DR region without violating the same transfer restrictions. This narrows DR options to in-region or in-adequate-jurisdiction pairs (e.g., EU-to-EU cross-region failover), which can increase cost/complexity and needs to be an explicit requirement in the AI platform's resilience architecture, not an afterthought discovered during a DR drill.
