"""
presidio-anonymizer — masks or replaces PII previously found by presidio-analyzer.

Runs AnalyzerEngine to locate PII in a synthetic sentence, then anonymizes
the same text with several different operators (replace, mask, redact,
hash) so you can compare the output styles side by side.

Run: python src/02_presidio_anonymizer_demo.py
"""

from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

TEXT = (
    "Hi, this is Sarah Connor. You can reach me at sarah.connor@example.com "
    "or 415-555-0132. My SSN is 219-09-9999."
)


def main() -> None:
    analyzer = AnalyzerEngine()
    anonymizer = AnonymizerEngine()

    results = analyzer.analyze(text=TEXT, language="en")
    print(f"ORIGINAL:\n  {TEXT}\n")

    # 1. Default operator: replace every entity with "<ENTITY_TYPE>"
    default_result = anonymizer.anonymize(text=TEXT, analyzer_results=results)
    print(f"REPLACE (default):\n  {default_result.text}\n")

    # 2. Mask: keep the entity length but swap characters for a symbol
    mask_result = anonymizer.anonymize(
        text=TEXT,
        analyzer_results=results,
        operators={
            "DEFAULT": OperatorConfig(
                "mask",
                {"chars_to_mask": 100, "masking_char": "*", "from_end": False},
            )
        },
    )
    print(f"MASK:\n  {mask_result.text}\n")

    # 3. Redact: remove the PII entirely, leaving no trace
    redact_result = anonymizer.anonymize(
        text=TEXT,
        analyzer_results=results,
        operators={"DEFAULT": OperatorConfig("redact")},
    )
    print(f"REDACT:\n  {redact_result.text}\n")

    # 4. Hash: replace with a deterministic SHA-256 digest (useful for
    #    linking records without exposing the raw value)
    hash_result = anonymizer.anonymize(
        text=TEXT,
        analyzer_results=results,
        operators={"DEFAULT": OperatorConfig("hash", {"hash_type": "sha256"})},
    )
    print(f"HASH:\n  {hash_result.text}\n")

    # 5. Per-entity operators: keep names, fully mask everything else
    mixed_result = anonymizer.anonymize(
        text=TEXT,
        analyzer_results=results,
        operators={
            "PERSON": OperatorConfig("keep"),
            "DEFAULT": OperatorConfig("replace", {"new_value": "[REDACTED]"}),
        },
    )
    print(f"MIXED (keep PERSON, replace rest):\n  {mixed_result.text}")


if __name__ == "__main__":
    main()
