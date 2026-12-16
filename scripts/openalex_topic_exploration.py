import csv
import json
from collections import Counter
from pathlib import Path

DATA_DIR = Path("openalex_metadata_pilot")

SOURCES = [
    "crossref_work_funders",
    "nih_exporter",
    "kaken"
]

rows = []
domain_counts = Counter()
field_counts = Counter()
topic_counts = Counter()

print("=" * 60)
print("OPENALEX HEALTH TOPIC EXPLORATION")
print("=" * 60)

for source in SOURCES:

    path = DATA_DIR / f"{source}_sample.json"

    if not path.exists():
        raise FileNotFoundError(
            f"Missing sample file: {path}"
        )

    with open(path, encoding="utf-8") as f:
        records = json.load(f)

    classified = 0
    any_topic = 0

    for award in records:

        primary = award.get("primary_topic")

        if not isinstance(primary, dict):
            primary = {}

        topics = award.get("topics") or []

        if primary:
            classified += 1

        if topics:
            any_topic += 1

        domain = (
            primary.get("domain") or {}
        ).get("display_name", "")

        field = (
            primary.get("field") or {}
        ).get("display_name", "")

        subfield = (
            primary.get("subfield") or {}
        ).get("display_name", "")

        topic = primary.get(
            "display_name", ""
        )

        if domain:
            domain_counts[domain] += 1

        if field:
            field_counts[field] += 1

        if topic:
            topic_counts[topic] += 1

        additional_topics = []

        for item in topics:
            if isinstance(item, dict):
                additional_topics.append(
                    item.get("display_name", "")
                )

        rows.append({
            "source": source,
            "award_id": award.get("id", ""),
            "award_title": (
                award.get("display_name") or ""
            ),
            "primary_domain": domain,
            "primary_field": field,
            "primary_subfield": subfield,
            "primary_topic": topic,
            "all_assigned_topics": " | ".join(
                additional_topics
            ),
            "number_of_topics": len(topics)
        })

    print(f"\nSource: {source}")
    print(f"Total awards: {len(records)}")
    print(f"With primary topic: {classified}")
    print(f"With any assigned topics: {any_topic}")

output = (
    DATA_DIR / "topic_exploration.csv"
)

with open(
    output, "w", newline="",
    encoding="utf-8"
) as f:

    writer = csv.DictWriter(
        f,
        fieldnames=[
            "source",
            "award_id",
            "award_title",
            "primary_domain",
            "primary_field",
            "primary_subfield",
            "primary_topic",
            "all_assigned_topics",
            "number_of_topics"
        ]
    )

    writer.writeheader()
    writer.writerows(rows)

print("\nPRIMARY DOMAIN DISTRIBUTION")

for name, count in domain_counts.most_common():
    print(f"{name}: {count}")

print("\nTOP 15 PRIMARY FIELDS")

for name, count in field_counts.most_common(15):
    print(f"{name}: {count}")

print("\nTOP 15 PRIMARY TOPICS")

for name, count in topic_counts.most_common(15):
    print(f"{name}: {count}")

print("\nOutput saved to:")
print(output.resolve())

print("\nExercise 5 completed successfully.")
