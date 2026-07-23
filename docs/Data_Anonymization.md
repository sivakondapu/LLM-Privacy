# Data Anonymization

## Overview
Anonymization is the process of irreversibly transforming data so that individuals can no longer be identified, directly or indirectly, "by all means reasonably likely to be used" (GDPR Recital 26 standard). Properly anonymized data falls **outside the scope of GDPR/HIPAA/CCPA**, unlike pseudonymized data, which remains regulated.

## Simple Examples (Before → After)

| Technique | Before | After | What's happening |
|---|---|---|---|
| **Masking** | Aadhar: `1234 5678 9123` | `XXXX XXXX 9123` | Show only the last 4 digits — the classic example. Reversible in the sense that the full number exists elsewhere in the system, just hidden from this view. |
| **Generalization** | Age: `34` | Age band: `30-40` | Replace a precise value with a coarser range so it's less identifying but still analytically useful. |
| **Generalization** | ZIP: `560034` | `5600*` (truncated) | Same idea applied to location — fewer digits means the group of people it could refer to is bigger. |
| **Suppression** | Dataset row: "Person with rare disease X, ZIP 560034, Age 71" (only 1 such person in the whole dataset) | Row removed entirely from the released dataset | When even generalization can't hide a unique outlier, the safest move is to drop the record rather than risk re-identification. |
| **k-anonymity (k=5)** | Table with unique combos of (ZIP, Age, Gender) | ZIP generalized to 3 digits + Age generalized to 10-year bands until every combination of (ZIP, Age, Gender) matches **at least 5 people** | Now no single row can be picked out — an attacker matching quasi-identifiers always lands on a group of 5+, not one specific individual. |
| **Synthetic data** | Real record: "Anjali, 29, Bangalore, bought an iPhone 15" | Fake but statistically similar record: "Customer_X, 28, Bangalore, bought a flagship smartphone" | A generative model produces data with the same statistical patterns, but the record doesn't correspond to any real person at all. |

## Anonymization vs. Pseudonymization vs. De-identification
| Technique | Reversible? | Still regulated (GDPR)? |
|---|---|---|
| Pseudonymization | Yes (with a key/mapping table) | Yes — still "personal data" |
| Anonymization | No (irreversible) | No, if truly anonymous |
| De-identification (HIPAA term) | Depends on method | PHI-specific; Safe Harbor/Expert Determination removes HIPAA status |

## Key Techniques
- **Generalization**: reducing precision (exact age → age range; exact ZIP → region).
- **Suppression**: removing outlier/rare values entirely (values so unique they'd re-identify someone).
- **Masking**: replacing characters (e.g., showing only last 4 digits of a card number).
- **Noise addition / perturbation**: adding statistical noise to values (basis for [[Differential_Privacy]]).
- **Data swapping/shuffling**: exchanging values between records to break linkage while preserving aggregate statistics.
- **Synthetic data generation**: generating statistically-representative fake data that mimics real data distributions without corresponding to real individuals (increasingly used to train/test AI models safely).
- **k-anonymity**: each record is indistinguishable from at least k-1 others based on quasi-identifiers.
- **l-diversity**: extension of k-anonymity ensuring sensitive attribute values within each group are diverse (defends against homogeneity attacks where all k records share the same sensitive value).
- **t-closeness**: further ensures the distribution of sensitive attributes within a group matches the overall dataset distribution (defends against skewness/background-knowledge attacks).

## Re-identification Risks
- **Linkage attacks**: combining "anonymized" data with external datasets to re-identify individuals (e.g., the famous Netflix Prize dataset re-identification via IMDb cross-referencing).
- **Model inversion attacks**: reconstructing training data characteristics from a trained model's outputs/gradients.
- **Membership inference attacks**: determining whether a specific individual's record was part of a model's training set.
- Anonymization is not a one-time guarantee — re-identification risk should be periodically reassessed as auxiliary datasets grow (the "mosaic effect").

## Application in Enterprise AI / LLM Systems
- Anonymize/synthesize training and fine-tuning data wherever real individual-level detail isn't required for the model's task.
- Use anonymized data for broader experimentation/dev environments to avoid extending PII/PHI compliance boundaries unnecessarily.
- For analytics on user behavior (product usage, prompt analytics), apply k-anonymity/aggregation thresholds before exposing dashboards.
- Recognize the **utility-privacy tradeoff**: aggressive anonymization can degrade model quality/signal; architects must right-size the technique to the actual re-identification risk and use case sensitivity.
- Synthetic data pipelines (e.g., generating synthetic clinical notes) are increasingly preferred for training/testing sensitive-domain models without exposure risk — but must be validated to not leak memorized real records (a known failure mode of poorly-trained generative models).

## Best Practices
- Treat anonymization as risk-reduction, not a binary "safe/unsafe" switch — document the residual re-identification risk.
- Combine multiple techniques (generalization + suppression + k-anonymity) rather than relying on one.
- Re-evaluate anonymized datasets periodically against newly available public data sources.
- Prefer synthetic data over anonymized real data when feasible for high-sensitivity domains (health, finance).

## Real-World Risk Examples & Mitigation Techniques

| # | Risk | Concrete Example | Mitigation Technique |
|---|---|---|---|
| 1 | Linkage attack via cross-dataset joining | The Netflix Prize dataset (anonymized movie ratings) was re-identified by cross-referencing with public IMDb reviews, revealing individual users' full viewing histories. | Avoid releasing high-dimensional, sparse "anonymized" datasets; apply k-anonymity/l-diversity; consider differential privacy for any public data release instead of static anonymization. |
| 2 | Quasi-identifier re-identification | Latanya Sweeney re-identified a state governor's health records from an "anonymized" dataset using only ZIP code + date of birth + gender — the case that motivated k-anonymity. | Generalize/suppress quasi-identifiers (broader ZIP regions, age ranges); validate k-anonymity (k≥5 or higher depending on sensitivity) before release. |
| 3 | Behavioral/search-pattern re-identification | AOL's 2006 release of "anonymized" search logs (user IDs replaced with numbers) allowed journalists to re-identify individuals from the content and pattern of their searches alone. | Aggregate/suppress rare query patterns; never release raw individual-level behavioral logs even with direct identifiers stripped; prefer DP-based aggregate statistics. |
| 4 | Location data re-identification | Research (de Montjoye et al.) showed just 4 spatio-temporal points are enough to uniquely identify 95% of individuals in a "anonymized" mobility dataset. | Spatial generalization (coarser location bins) and temporal cloaking (time-window bucketing); add DP noise to location aggregates rather than releasing raw traces. |
| 5 | Synthetic data memorization | A generative model trained to produce "synthetic" clinical notes for AI training instead reproduces near-verbatim real patient records due to overfitting/memorization. | Train synthetic data generators with DP (see [[Differential_Privacy]]); run similarity/membership-inference checks comparing synthetic outputs against the real training set before release. |

## Expected Interview Questions & Answers

**Q1: Why is pseudonymized data still regulated under GDPR while anonymized data isn't?**
A: Pseudonymization is reversible — a key or mapping table can re-link the data to an individual, so it's still "personal data" under GDPR's definition. Anonymization is deliberately irreversible; if re-identification is not reasonably possible by any party, GDPR doesn't apply. The distinction matters for choosing which datasets can be freely used for training/analytics vs. which need full compliance controls.

**Q2: What is k-anonymity and what's its main weakness?**
A: k-anonymity ensures each record is indistinguishable from at least k-1 others based on quasi-identifiers (e.g., ZIP+age+gender). Weakness: if all k records in a group share the same sensitive attribute (e.g., same medical diagnosis), an attacker still learns the sensitive value even without pinpointing the individual — a homogeneity attack. l-diversity and t-closeness were developed to address this.

**Q3: How would you anonymize a dataset of customer support transcripts before using it to fine-tune an LLM?**
A: Run NER-based PII detection to redact direct identifiers (names, emails, phone numbers, account IDs); generalize or suppress rare quasi-identifiers that could enable linkage; consider generating synthetic transcripts that preserve linguistic patterns without corresponding to real customers; validate residual re-identification risk with a sample re-identification test; and periodically re-audit as new public data sources emerge.

**Q4: What's the difference between anonymization and differential privacy?**
A: Anonymization transforms a static dataset to remove identifying power (a property of the data). Differential privacy is a mathematical guarantee about the *process* — it bounds how much any single individual's data can influence an output/query result, providing quantifiable protection even against future auxiliary-data attacks. DP is generally a stronger, more rigorous standard; anonymization techniques like k-anonymity lack DP's provable guarantees and have known re-identification exploits.

**Q5: Can an anonymized dataset become re-identifiable over time? Give an example relevant to AI systems.**
A: Yes — the "mosaic effect": as more auxiliary datasets become public (social media, breach dumps, other "anonymized" releases), previously safe anonymized data can become linkable. Example: an anonymized RAG document corpus with generalized locations/timestamps might become re-identifiable if combined with a newly leaked dataset containing overlapping quasi-identifiers. This is why anonymization risk assessments need periodic re-review, not a one-time sign-off.
