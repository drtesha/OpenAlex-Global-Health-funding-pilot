import csv
import getpass
import json
import time

from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


# Three sources selected for our first comparison
SOURCES = [
    "crossref_work_funders",
    "nih_exporter",
    "kaken"
]

# Fields we want to assess
FIELDS = [
    "display_name",
    "funder",
    "amount",
    "start_year",
    "institution_awarded",
    "recipient_countries",
    "primary_topic",
    "funded_outputs_count",
    "research_scope"
]

OUT = Path("openalex_metadata_pilot")


def present(record, field):
    """Check whether a field contains usable information."""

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
        # Zero means no linked outputs were found.
        # It is an observed value, not a missing one.
        return isinstance(value, int)

    if field in (
        "institution_awarded",
        "recipient_countries"
    ):
        return (
            isinstance(value, list)
            and len(value) > 0
        )

    return value is not None and value != ""


def fetch(source, key):
    """Retrieve 20 reproducibly sampled awards."""

    params = {
        "filter": "provenance:" + source,
        "sample": 20,
        "seed": 20261216,
        "per_page": 20,
        "api_key": key
    }

    url = (
        "https://api.openalex.org/awards?"
        + urlencode(params)
    )

    for attempt in range(3):
        try:
            request = Request(
                url,
                headers={
                    "Accept": "application/json",
                    "User-Agent": "OpenAlexPilot/0.3"
                }
            )

            with urlopen(
                request, timeout=40
            ) as response:
                data = json.load(response)

            safe_params = {
                k: v for k, v in params.items()
                if k != "api_key"
            }

            return data, safe_params

        except HTTPError as error:
            if error.code in (
                429, 500, 502, 503, 504
            ) and attempt < 2:
                wait = 3
                if error.code == 429:
                    try:
                        wait = int(
                            error.headers.get(
                                "Retry-After", "3"
                            )
                        )
                    except ValueError:
                        pass

                print(
                    f"HTTP {error.code}. "
                    f"Retrying in {wait} seconds."
                )
                time.sleep(wait)
                continue

            detail = error.read().decode(
                "utf-8", "replace"
            )[:300]

            raise RuntimeError(
                f"HTTP {error.code}: {detail}"
            ) from None

        except (
            URLError, TimeoutError
        ) as error:
            if attempt < 2:
                time.sleep(3)
                continue

            raise RuntimeError(
                f"Network error: {error}"
            ) from None

    raise RuntimeError("API request failed.")


def main():

    print("=" * 60)
    print("OPENALEX METADATA COMPLETENESS PILOT")
    print("=" * 60)

    key = getpass.getpass(
        "Enter OpenAlex API key (hidden): "
    ).strip()

    if not key:
        raise RuntimeError(
            "No API key provided."
        )

    OUT.mkdir(exist_ok=True)

    summary = []

    metadata = {
        "extracted_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "sample_size_per_source": 20,
        "seed": 20261216,
        "source_queries": []
    }

    for source in SOURCES:

        response, params = fetch(
            source, key
        )

        records = response.get(
            "results", []
        )

        if not records:
            raise RuntimeError(
                f"No records for {source}."
            )

        if len(records) != 20:
            print(
                f"WARNING: Expected 20 records "
                f"from {source}, got {len(records)}"
            )

        # Preserve sampled original records
        file_path = (
            OUT / f"{source}_sample.json"
        )

        with file_path.open("w") as file:
            json.dump(
                records,
                file,
                indent=2
            )

        # Calculate completeness for each field
        for field in FIELDS:

            n = sum(
                present(record, field)
                for record in records
            )

            percentage = (
                100 * n / len(records)
            )

            summary.append({
                "source": source,
                "field": field,
                "observed": n,
                "n": len(records),
                "completeness_percent": round(
                    percentage, 1
                )
            })

        metadata["source_queries"].append({
            "source": source,
            "parameters": params,
            "returned": len(records),
            "source_population_count": (
                response.get(
                    "meta", {}
                ).get("count")
            )
        })

        print(
            f"{source}: "
            f"{len(records)} sampled records"
        )

        time.sleep(0.5)

    # Save the completeness table
    csv_path = (
        OUT / "field_completeness.csv"
    )

    with csv_path.open(
        "w", newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "source",
                "field",
                "observed",
                "n",
                "completeness_percent"
            ]
        )

        writer.writeheader()
        writer.writerows(summary)

    # Save reproducibility metadata
    with (
        OUT / "sampling_metadata.json"
    ).open("w") as file:

        json.dump(
            metadata,
            file,
            indent=2
        )

    print(
        "\nMETADATA COMPLETENESS "
        "(SAMPLED RECORDS)"
    )
    print("-" * 60)

    for row in summary:
        print(
            f"{row['source']:23} "
            f"{row['field']:23} "
            f"{row['observed']:2}/"
            f"{row['n']} "
            f"({row['completeness_percent']:5.1f}%)"
        )

    print(
        "\nFiles saved in:",
        OUT.resolve()
    )

    print(
        "\nExercise 3 completed successfully."
    )


if __name__ == "__main__":

    try:
        main()

    except RuntimeError as error:
        print("ERROR:", error)
        raise SystemExit(1)
