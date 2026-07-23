# Differential Privacy (DP)

## Overview
Differential Privacy is a mathematical framework that provides a provable, quantifiable privacy guarantee: the output of an analysis/model should be (almost) statistically indistinguishable whether or not any single individual's data was included in the input dataset. It protects against re-identification even by an attacker with arbitrary auxiliary/background knowledge — a much stronger guarantee than anonymization heuristics like k-anonymity.

## Simple Examples (Before → After)

| Technique | Before | After | What's happening |
|---|---|---|---|
| **Noise addition (counting query)** | True answer: "3 employees in this office have diabetes" | Released answer: "5" (or sometimes "1", "2", "4" — varies per query) | Random statistical noise is added to the true count so no one can be certain of the exact number, or confidently infer whether any *specific* person is in that group. |
| **Epsilon comparison** | Query: "average salary in department" | ε=1 → answer noisy, e.g. `₹8.2L` (true value `₹8.45L`) vs. ε=10 → answer close to true, e.g. `₹8.44L` | Small ε = more noise = stronger privacy, less precision. Large ε = less noise = weaker privacy, closer to the real number. |
| **DP-SGD gradient clipping** | One training example produces an unusually large gradient update (e.g., an outlier record) | Gradient is clipped to a max norm before being added to the batch | Bounds how much any single record — including an unusual/identifying one — can influence the final model weights. |
| **Local DP (randomized response)** | User's true answer to "Have you used this sensitive feature?" = "Yes" | User's device sends "Yes" or "No" with some randomized probability (e.g., 75% true answer, 25% flipped) before it ever leaves the device | Even the company collecting the answer can't be sure any single user's true answer — but in aggregate over many users, the real proportion can still be estimated. |

## Core Concept: Epsilon (ε) — the Privacy Budget
- DP works by adding calibrated statistical **noise** to data, queries, or model training.
- **ε (epsilon)** quantifies the privacy loss: smaller ε = more noise = stronger privacy but lower accuracy/utility. Larger ε = less noise = better utility but weaker privacy.
- This is the fundamental **privacy-utility tradeoff** at the heart of every DP system design decision.
- **δ (delta)** (in "approximate DP" / (ε,δ)-DP): a small probability that the pure ε-guarantee fails — used in most practical implementations (like DP-SGD).
- **Privacy budget composition**: each query/training step consumes some of a finite privacy budget; repeated queries against the same dataset accumulate privacy loss (composition theorems) — architects must track cumulative ε across a system's lifetime, not just per-query.

## Mechanisms
- **Laplace mechanism**: adds noise drawn from a Laplace distribution, calibrated to a query's "sensitivity" (max change one individual's data can cause).
- **Gaussian mechanism**: similar, using Gaussian noise; standard for (ε,δ)-DP and used in DP-SGD.
- **Randomized response**: a local-DP technique where individuals randomize their own answers before submission (classic use: sensitive survey questions).
- **Exponential mechanism**: for selecting a discrete output (e.g., "best" category) with DP guarantees.

## Local DP vs. Global (Central) DP
- **Global/Central DP**: a trusted central curator collects raw data, then adds noise before releasing results (e.g., a company's internal analytics pipeline). Better utility for the same privacy level, but requires trusting the data collector with raw data.
- **Local DP**: noise is added on the individual's device *before* data ever reaches the collector (no one, including the company, sees raw data). Stronger trust model, but needs more noise/larger populations for the same utility (used by Apple, Google Chrome/RAPPOR).

## DP-SGD (Differentially Private Stochastic Gradient Descent)
The primary technique for training ML/LLM models with DP guarantees:
1. Compute per-example gradients (not batch-averaged).
2. **Clip** each per-example gradient to bound its L2 norm (limits any single example's influence — bounds "sensitivity").
3. Add calibrated Gaussian **noise** to the summed/averaged gradients.
4. Update model weights with the noisy gradient.
- Tracked via a **privacy accountant** (e.g., Moments Accountant, RDP accountant) that computes cumulative (ε,δ) spent over training.
- Tradeoff: DP-SGD typically reduces model accuracy/convergence speed compared to standard SGD — the "privacy tax."

## Application in Enterprise AI / LLM Systems
- **Training-time protection**: DP-SGD during fine-tuning bounds how much any single training example (e.g., one user's chat log) can influence the final model weights — directly mitigates memorization/extraction attacks (see [[PII]]).
- **Federated learning + DP**: combining on-device federated learning with DP for privacy-preserving model updates across distributed user data without centralizing raw data.
- **Privacy-preserving analytics/telemetry**: DP is used for aggregate usage statistics (e.g., "how many users asked about topic X") without exposing individual query logs — this is how Apple/Google-scale telemetry systems operate.
- **Synthetic data generation**: DP-trained generative models can produce synthetic datasets with formal privacy guarantees for downstream model training.
- **Tradeoff communication**: as an architect, you must set ε in collaboration with legal/privacy stakeholders — there's no universally "correct" ε; it's a risk-tolerance and utility decision (e.g., Apple has publicly used ε values around 1-16 depending on the use case; the US Census Bureau used DP for the 2020 Census).

## Best Practices
- Track cumulative privacy budget spend across the system's lifetime, not just per training run.
- Use a formal privacy accountant library (e.g., Opacus for PyTorch, TensorFlow Privacy) rather than ad-hoc noise addition.
- Communicate ε in business/risk terms to stakeholders, since raw epsilon values aren't intuitive.
- Combine DP with other layers (access control, encryption) — DP protects against a specific class of inference attacks, not all threats.

## Real-World Risk Examples & Mitigation Techniques

| # | Risk | Concrete Example | Mitigation Technique |
|---|---|---|---|
| 1 | Reconstruction attacks against aggregate statistics | The US Census Bureau demonstrated that its own 2010 Census published statistics could be reconstructed and re-identified via reconstruction attacks — the direct motivation for adopting formal DP in the 2020 Census. | Apply calibrated DP noise (Laplace/Gaussian mechanisms) to any published aggregate statistics, not just raw microdata. |
| 2 | Membership inference against trained models | Research has shown that models trained without DP can leak whether a specific individual's record (e.g., a specific patient's genomic data) was part of the training set, purely from model outputs/confidence scores. | Train with DP-SGD to formally bound per-record influence; validate with membership-inference attack testing before deployment. |
| 3 | Epsilon set too high for the sensitivity of the data | A team under deadline pressure sets a very large ε "to preserve model accuracy," effectively adding negligible noise and providing little real protection while claiming DP compliance. | Establish an epsilon-selection process reviewed by privacy/legal with documented risk rationale; empirically validate protection via attack simulation (e.g., membership inference) rather than trusting ε alone. |
| 4 | Uncontrolled privacy budget composition | A analytics platform allows unlimited repeated queries against the same DP-protected dataset; cumulative privacy loss across many queries eventually exceeds the intended protection level (composition). | Implement a centralized privacy budget accountant/ledger that tracks cumulative ε spend per dataset/subject and blocks further queries once the budget is exhausted. |
| 5 | Local DP over-noising destroying utility | A local-DP telemetry system adds so much per-device noise to achieve strong individual privacy that aggregate product analytics become statistically useless. | Increase the aggregation population size to compensate for local DP's higher noise requirement, or shift low-sensitivity aggregate use cases to central DP where less noise is needed for the same guarantee. |

## Expected Interview Questions & Answers

**Q1: Explain differential privacy and why epsilon matters in plain terms an executive would understand.**
A: DP guarantees that whether or not any one specific person's data was used, the model/analysis output looks essentially the same — so no one can learn much about any individual from the output. Epsilon controls the strength of that guarantee: a smaller epsilon means stronger privacy (more noise added, output less precise), a larger epsilon means weaker privacy but more useful/accurate results. It's a dial, not a switch — the business needs to choose a risk-appropriate setting, typically guided by legal/compliance and validated against known attack benchmarks.

**Q2: How does DP-SGD work, and what's the "privacy tax"?**
A: DP-SGD modifies standard training by (1) computing gradients per individual training example rather than batch-averaged, (2) clipping each to a bounded norm so no single example can dominate the update, and (3) adding calibrated Gaussian noise before applying the update. This bounds how much any one training record influences the final model. The "privacy tax" is the resulting drop in model accuracy/convergence speed compared to non-private training — tighter privacy (lower ε) generally means a larger accuracy hit, so architects must balance regulatory/risk requirements against acceptable model performance.

**Q3: What's the difference between local and central differential privacy, and when would you choose each?**
A: Central DP: raw data is collected by a trusted party who adds noise before releasing outputs — better utility per unit of privacy, but requires trusting the collector with raw data. Local DP: noise is added on the user's device before any data leaves it — no one ever sees raw data, stronger trust model, but needs a much larger population or more noise for equivalent utility. Choose central DP for internal/backend analytics where you control the trust boundary; choose local DP for client-side telemetry/product-analytics where user trust in the raw data pipeline is a hard requirement (e.g., mobile OS telemetry).

**Q4: How would you prevent an LLM fine-tuned on customer data from memorizing and leaking specific customer records?**
A: Train with DP-SGD, which formally bounds each record's influence on the final weights, making verbatim memorization much less likely and providing a provable guarantee (not just empirical mitigation). Complement this with data deduplication (near-duplicate text is a major memorization driver), extraction-attack red-teaming before release, and output-side PII filtering as defense-in-depth — DP reduces risk at the training layer, but shouldn't be the only control.

**Q5: A stakeholder asks "why can't we just anonymize the data instead of doing all this DP/noise complexity?" How do you respond?**
A: Static anonymization techniques (k-anonymity, generalization) provide heuristic protection against known attack patterns but have no formal guarantee against future attacks using new auxiliary data (the "mosaic effect") — they've been repeatedly broken in practice (e.g., Netflix Prize re-identification). DP provides a mathematically provable guarantee independent of what auxiliary data an attacker might have, now or in the future. The tradeoff is added complexity and a utility cost, but for high-sensitivity/high-liability use cases (health, biometric, government), the provable guarantee is often worth the engineering investment.
