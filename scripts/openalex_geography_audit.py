import csv
import json
from pathlib import Path

# Use records downloaded in Exercise 3
DATA_DIR = Path("openalex_metadata_pilot")

SOURCES = [
    "crossref_work_funders",
    "nih_exporter",
    "kaken"
]


def has_country_in_list(items):
    """Identify a valid country code in a list of objects."""
    if not isinstance(items, list):
        return False

    return any(
        isinstance(item, dict)
        and bool(item.get("country_code"))
        for item in items
    )


def field_present(value):
    """Distinguish populated from empty fields."""
    return value is not None and value != ""


def analyze_record(record):
    """Extract indicators from one award."""

    institution_country = has_country_in_list(
        record.get("institution_awarded")
    )

    recipient_country = has_country_in_list(
        record.get("recipient_countries")
    )

    reported_recipient_country = has_country_in_list(
        record.get("recipients")
    )

    outputs = record.get("funded_outputs_count")

    return {
        "award_id": record.get("id", ""),
        "institution_country": int(institution_country),
        "recipient_country": int(recipient_country),
        "reported_recipient_country": int(
            reported_recipient_country
        ),
        "any_country_evidence": int(
            institution_country
            or recipient_country
            or reported_recipient_country
        ),
        "amount_usd_present": int(
            field_present(record.get("amount_usd"))
        ),
        "output_count_present": int(
            isinstance(outputs, int)
        ),
        "has_linked_outputs": int(
            isinstance(outputs, int) and outputs > 0
        ),
        "funded_outputs_count": (
            outputs if isinstance(outputs, int) else ""
        )
    }


def main():

    print("=" * 62)
    print("OPENALEX GEOGRAPHY AND LINKAGE AUDIT")
    print("=" * 62)

    all_rows = []
    summary = []

    for source in SOURCES:

        filepath = DATA_DIR / f"{source}_sample.json"

        if not filepath.exists():
            raise FileNotFoundError(
                f"Missing input file: {filepath}"
            )

        with filepath.open(
            encoding="utf-8"
        ) as file:
            records = json.load(file)

        if not isinstance(records, list) or not records:
            raise ValueError(
                f"No usable records in {filepath}"
            )

        source_rows = []

        for record in records:
            row = analyze_record(record)
            row["source"] = source

            source_rows.append(row)
            all_rows.append(row)

        n = len(source_rows)

        measures = [
            "institution_country",
            "recipient_country",
            "reported_recipient_country",
            "any_country_evidence",
            "amount_usd_present",
            "output_count_present",
            "has_linked_outputs"
        ]

        for measure in measures:

            count = sum(
                row[measure] for row in source_rows
            )

            summary.append({
                "source": source,
                "measure": measure,
                "observed": count,
                "sample_size": n,
                "percentage": round(
                    count / n * 100, 1
                )
            })

    # Save record-level analytical indicators
    details_path = (
        DATA_DIR / "geography_record_indicators.csv"
    )

    with details_path.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "source",
                "award_id",
                "institution_country",
                "recipient_country",
                "reported_recipient_country",
                "any_country_evidence",
                "amount_usd_present",
                "output_count_present",
                "has_linked_outputs",
                "funded_outputs_count"
            ]
        )

        writer.writeheader()
        writer.writerows(all_rows)

    # Save source-level summary
    summary_path = (
        DATA_DIR / "geography_summary.csv"
    )

    with summary_path.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "source",
                "measure",
                "observed",
                "sample_size",
                "percentage"
            ]
        )

        writer.writeheader()
        writer.writerows(summary)

    print("\nSUMMARY OF RESULTS\n")

    for row in summary:
        print(
            f"{row['source']:23} "
            f"{row['measure']:28} "
            f"{row['observed']:2}/"
            f"{row['sample_size']} "
            f"({row['percentage']:5.1f}%)"
        )

    print("\nFiles saved:")
    print(details_path)
    print(summary_path)

    print("\nExercise 4 completed successfully.")


if __name__ == "__main__":
    main()
