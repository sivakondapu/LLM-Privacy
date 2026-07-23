"""
presidio-analyzer — detects PII in free text.

Feeds a handful of synthetic sentences containing common PII types
(name, email, phone, credit card, SSN, IP address) through the
AnalyzerEngine and prints what it found.

Run: python src/01_presidio_analyzer_demo.py
"""

from presidio_analyzer import AnalyzerEngine

SAMPLE_TEXTS = [
    "My name is Sarah Connor and my email is sarah.connor@example.com.",
    "Please call me at 415-555-0132 or reach my colleague on (628) 555-0199.",
    "Card number 4111 1111 1111 1111 was charged for the order.",
    "His SSN is 219-09-9999 and he lives in Sacramento, California.",
    "The server logged a connection from IP address 192.168.1.100.",
]


def main() -> None:
    analyzer = AnalyzerEngine()

    for text in SAMPLE_TEXTS:
        print(f"\nTEXT: {text}")
        results = analyzer.analyze(text=text, language="en")
        if not results:
            print("  (no PII detected)")
            continue
        for r in sorted(results, key=lambda r: r.start):
            span = text[r.start : r.end]
            print(f"  {r.entity_type:<20} score={r.score:.2f}  -> '{span}'")


if __name__ == "__main__":
    main()
