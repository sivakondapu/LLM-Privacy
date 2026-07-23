"""
presidio-structured — anonymizes PII in tabular data (CSV / DataFrame).

Generates a synthetic customer CSV with Faker (saved to data/), then:
  1. Uses PandasAnalysisBuilder to sample the DataFrame and figure out
     which column holds which PII entity type (name, email, phone, ...).
  2. Feeds that column->entity mapping into StructuredEngine.anonymize()
     with per-entity operators, and saves the anonymized CSV to data/.

Run: python src/04_presidio_structured_demo.py
"""

from pathlib import Path

import pandas as pd
from faker import Faker
from presidio_anonymizer.entities import OperatorConfig
from presidio_structured import PandasAnalysisBuilder, StructuredEngine

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SOURCE_CSV = DATA_DIR / "synthetic_customers.csv"
ANONYMIZED_CSV = DATA_DIR / "synthetic_customers_anonymized.csv"

NUM_ROWS = 15

# Faker's fake.city() invents place-sounding names (e.g. "Port Colleenhaven")
# that spaCy's NER often misreads as PERSON. Real city names get a clean
# LOCATION tag, which keeps this demo's detected mapping easy to follow.
REAL_CITIES = [
    "Chicago", "Denver", "Austin", "Seattle", "Boston", "Atlanta",
    "Phoenix", "Portland", "Nashville", "Columbus", "Sacramento",
    "Orlando", "Pittsburgh", "Cleveland", "Baltimore",
]


def make_synthetic_csv(path: Path) -> pd.DataFrame:
    fake = Faker()
    Faker.seed(42)

    rows = []
    for i in range(NUM_ROWS):
        rows.append(
            {
                "customer_id": f"CUST-{1000 + i}",
                "full_name": fake.name(),
                "email": fake.email(),
                "phone_number": fake.phone_number(),
                "city": REAL_CITIES[i % len(REAL_CITIES)],
                "order_total": round(fake.pyfloat(min_value=10, max_value=500), 2),
            }
        )

    df = pd.DataFrame(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return df


def main() -> None:
    df = make_synthetic_csv(SOURCE_CSV)
    print(f"Created synthetic CSV: {SOURCE_CSV}")
    print(df.to_string(index=False))

    # 1. Figure out which columns contain which PII entity, by sampling values.
    #    A 0.5 score threshold filters out the analyzer's "weak" guesses (e.g.
    #    treating a plain dollar amount as a low-confidence phone number).
    analysis_builder = PandasAnalysisBuilder(analyzer_score_threshold=0.5)
    structured_analysis = analysis_builder.generate_analysis(df)
    print("\nDetected column -> entity mapping:")
    for column, entity in structured_analysis.entity_mapping.items():
        print(f"  {column:<15} -> {entity}")

    # 2. Anonymize using per-entity operators (a per-column DEFAULT fallback
    #    replaces anything else that was flagged as PII).
    engine = StructuredEngine()
    operators = {
        "PERSON": OperatorConfig("replace", {"new_value": "<NAME>"}),
        "EMAIL_ADDRESS": OperatorConfig("replace", {"new_value": "<EMAIL>"}),
        "PHONE_NUMBER": OperatorConfig("mask", {"chars_to_mask": 100, "masking_char": "*", "from_end": False}),
        "LOCATION": OperatorConfig("replace", {"new_value": "<CITY>"}),
        "DEFAULT": OperatorConfig("replace", {"new_value": "<PII>"}),
    }

    anonymized_df = engine.anonymize(df, structured_analysis, operators)
    anonymized_df.to_csv(ANONYMIZED_CSV, index=False)

    print(f"\nAnonymized CSV saved to: {ANONYMIZED_CSV}")
    print(anonymized_df.to_string(index=False))


if __name__ == "__main__":
    main()
