
#!/usr/bin/env python3
"""Verify four OpenAlex analytical tables against saved award JSON.

Uses Python standard library only.
No OpenAlex API key or internet connection is required.

Run from the repository root:
    python3 scripts/openalex_offline_verify.py
"""

import argparse
import csv
import json
from pathlib import Path

SOURCES = (
    "crossref_work_funders",
    "nih_exporter",
    "kaken",
)

FIELDS = (
    "display_name",
    "funder",
    "amount",
    "start_year",
    "institution_awarded",
    "recipient_countries",
    "primary_topic",
    "funded_outputs_count",
    "research_scope",
)


def present(record, field):
    value = record.get(field)

    if field in ("funder", "primary_topic"):
        return (
            isinstance(value, dict)
            and bool(value.get("id"))
        )

    if field == "research_scope":
        return (
            isinstance(value, dict)
            and value.get("is_research") is not None
        )

    if field == "funded_outputs_count":
        return (
            isinstance(value, int)
            and not isinstance(value, bool)
        )

    if field in (
        "institution_awarded",
        "recipient_countries",
    ):
        return (
            isinstance(value, list)
            and bool(value)
        )

    return value is not None and value != ""


def country(items):
    return (
        isinstance(items, list)
        and any(
            isinstance(item, dict)
            and bool(item.get("country_code"))
            for item in items
        )
    )


def label(value, field):
    if not isinstance(value, dict):
        return ""

    return (
        (value.get(field) or {})
        .get("display_name", "")
    )


def expected(data):
    completeness = []
    geo_details = []
    geo_summary = []
    topics = []

    for source in SOURCES:
        records = data[source]
        n = len(records)

        # Metadata completeness
        for field in FIELDS:
            count = sum(
                present(record, field)
                for record in records
            )

            completeness.append({
                "source": source,
                "field": field,
                "observed": str(count),
                "n": str(n),
                "completeness_percent": str(
                    round(100 * count / n, 1)
                ),
            })

        source_rows = []

        for record in records:
            institution_country = country(
                record.get("institution_awarded")
            )

            recipient_country = country(
                record.get("recipient_countries")
            )

            reported_country = country(
                record.get("recipients")
            )

            output_count = record.get(
                "funded_outputs_count"
            )

            output_is_int = (
                isinstance(output_count, int)
                and not isinstance(output_count, bool)
            )

            row = {
                "source": source,
                "award_id": record.get("id", ""),
                "institution_country": int(
                    institution_country
                ),
                "recipient_country": int(
                    recipient_country
                ),
                "reported_recipient_country": int(
                    reported_country
                ),
                "any_country_evidence": int(
                    institution_country
                    or recipient_country
                    or reported_country
                ),
                "amount_usd_present": int(
                    record.get("amount_usd") is not None
                    and record.get("amount_usd") != ""
                ),
                "output_count_present": int(
                    output_is_int
                ),
                "has_linked_outputs": int(
                    output_is_int and output_count > 0
                ),
                "funded_outputs_count": (
                    output_count if output_is_int else ""
                ),
            }

            source_rows.append(row)
            geo_details.append(row)

            primary = record.get("primary_topic")
            if not isinstance(primary, dict):
                primary = {}

            assigned = record.get("topics") or []

            topics.append({
                "source": source,
                "award_id": record.get("id", ""),
                "award_title": (
                    record.get("display_name") or ""
                ),
                "primary_domain": label(
                    primary, "domain"
                ),
                "primary_field": label(
                    primary, "field"
                ),
                "primary_subfield": label(
                    primary, "subfield"
                ),
                "primary_topic": primary.get(
                    "display_name", ""
                ),
                "all_assigned_topics": " | ".join(
                    item.get("display_name", "")
                    for item in assigned
                    if isinstance(item, dict)
                ),
                "number_of_topics": len(assigned),
            })

        measures = (
            "institution_country",
            "recipient_country",
            "reported_recipient_country",
            "any_country_evidence",
            "amount_usd_present",
            "output_count_present",
            "has_linked_outputs",
        )

        for measure in measures:
            count = sum(
                row[measure]
                for row in source_rows
            )

            geo_summary.append({
                "source": source,
                "measure": measure,
                "observed": count,
                "sample_size": n,
                "percentage": round(
                    count / n * 100, 1
                ),
            })

    return {
        "field_completeness.csv": completeness,
        "geography_record_indicators.csv": geo_details,
        "geography_summary.csv": geo_summary,
        "topic_exploration.csv": topics,
    }


def main():
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--root",
        type=Path,
        default=Path("."),
    )

    args = parser.parse_args()

    raw = args.root / "data" / "raw"
    derived = args.root / "data" / "derived"

    data = {}

    for source in SOURCES:
        path = raw / f"{source}_sample.json"

        with path.open(encoding="utf-8") as file:
            records = json.load(file)

        if not isinstance(records, list) or not records:
            raise ValueError(
                f"Invalid records: {path}"
            )

        ids = [
            record.get("id")
            for record in records
        ]

        if len(ids) != len(set(ids)):
            raise ValueError(
                f"Duplicate award IDs: {source}"
            )

        data[source] = records

        print(
            f"{source}: {len(records)} raw records"
        )

    all_ok = True

    for filename, expected_rows in expected(data).items():
        path = derived / filename

        with path.open(
            newline="",
            encoding="utf-8-sig",
        ) as file:
            actual = list(csv.DictReader(file))

        normalized = [
            {
                key: str(value)
                for key, value in row.items()
            }
            for row in expected_rows
        ]

        ok = actual == normalized

        print(
            f"{'PASS' if ok else 'FAIL'}: "
            f"{filename} ({len(actual)} rows)"
        )

        all_ok &= ok

    if not all_ok:
        raise SystemExit(
            "At least one derived table differs "
            "from the saved source records."
        )

    print(
        "All four derived tables match "
        "the saved sample records."
    )


if __name__ == "__main__":
    main()
