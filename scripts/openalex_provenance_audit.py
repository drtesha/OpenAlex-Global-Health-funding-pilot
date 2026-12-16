#!/usr/bin/env python3

"""
OpenAlex Health Research Funding Pilot
Exercise 2: Complete Awards Provenance Audit

Purpose:
- Retrieve all available award provenance groups
- Include awards with unknown provenance
- Calculate source-level counts and percentages
- Check reconciliation against total award records
- Save reproducible CSV and JSON outputs

Uses Python standard library only.
"""

import csv
import getpass
import json
import time
import urllib.parse
import urllib.request
import urllib.error

from datetime import datetime, timezone
from pathlib import Path


BASE_URL = "https://api.openalex.org/awards"
OUTPUT_DIR = Path("openalex_provenance_results")
PER_PAGE = 100
MAX_PAGES = 1000


def fetch_json(params, api_key):
    """Make an authenticated OpenAlex API request."""

    request_params = dict(params)
    request_params["api_key"] = api_key

    url = BASE_URL + "?" + urllib.parse.urlencode(
        request_params
    )

    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "OpenAlexHealthFundingPilot/1.0"
        }
    )

    for attempt in range(5):
        try:
            with urllib.request.urlopen(
                request, timeout=45
            ) as response:
                return json.load(response)

        except urllib.error.HTTPError as error:
            detail = error.read().decode(
                "utf-8", errors="replace"
            )[:500]

            if error.code == 429 and attempt < 4:
                retry_after = error.headers.get(
                    "Retry-After", "5"
                )
                try:
                    delay = max(1, float(retry_after))
                except ValueError:
                    delay = 5

                print(
                    f"Rate limit reached. "
                    f"Retrying after {delay:.0f} seconds."
                )
                time.sleep(delay)
                continue

            if error.code >= 500 and attempt < 4:
                time.sleep(2 ** attempt)
                continue

            raise RuntimeError(
                f"OpenAlex HTTP {error.code}: {detail}"
            ) from None

        except (
            urllib.error.URLError,
            TimeoutError
        ) as error:
            if attempt < 4:
                time.sleep(2 ** attempt)
                continue

            raise RuntimeError(
                f"Network connection failed: {error}"
            ) from None

    raise RuntimeError("API request failed.")


def main():

    print("=" * 65)
    print("OPENALEX AWARDS PROVENANCE AUDIT")
    print("Global Health Research Funding Pilot")
    print("=" * 65)

    api_key = getpass.getpass(
        "\nPaste your OpenAlex API key "
        "(input will be hidden): "
    ).strip()

    if not api_key:
        raise ValueError("An API key is required.")

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    extracted_at = datetime.now(
        timezone.utc
    ).isoformat()

    cursor = "*"
    page_number = 0
    all_groups = []
    total_awards = None
    seen_cursors = set()

    print("\nConnecting to OpenAlex...")

    while cursor is not None:

        if cursor in seen_cursors:
            raise RuntimeError(
                "Repeated cursor detected. "
                "Stopping to prevent duplicate extraction."
            )

        seen_cursors.add(cursor)

        page_number += 1

        if page_number > MAX_PAGES:
            raise RuntimeError(
                "Maximum page limit exceeded."
            )

        params = {
            "group_by": "provenance:include_unknown",
            "per_page": PER_PAGE,
            "cursor": cursor
        }

        data = fetch_json(params, api_key)

        meta = data.get("meta", {})
        groups = data.get("group_by", [])

        if total_awards is None:
            total_awards = meta.get("count")

            if not isinstance(total_awards, int):
                raise RuntimeError(
                    "Missing total award count."
                )

        print(
            f"Page {page_number}: "
            f"{len(groups)} provenance groups"
        )

        all_groups.extend(groups)

        cursor = meta.get("next_cursor")

        if cursor and not groups:
            raise RuntimeError(
                "Empty page with a next cursor."
            )

        time.sleep(0.25)

    print("\nProcessing provenance data...")

    grouped = {}

    for group in all_groups:

        key = str(
            group.get("key", "unknown")
        )

        count = int(
            group.get("count", 0)
        )

        if key in grouped:
            raise RuntimeError(
                f"Duplicate provenance group: {key}"
            )

        grouped[key] = count

    rows = []

    for source, count in grouped.items():

        percentage = (
            count / total_awards * 100
            if total_awards
            else 0
        )

        rows.append({
            "provenance": source,
            "award_count": count,
            "percentage_of_total": round(
                percentage, 6
            )
        })

    rows.sort(
        key=lambda x: x["award_count"],
        reverse=True
    )

    grouped_total = sum(
        row["award_count"] for row in rows
    )

    difference = total_awards - grouped_total

    reconciled = difference == 0

    csv_path = (
        OUTPUT_DIR /
        "provenance_distribution.csv"
    )

    with open(
        csv_path,
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "provenance",
                "award_count",
                "percentage_of_total"
            ]
        )

        writer.writeheader()
        writer.writerows(rows)

    json_path = (
        OUTPUT_DIR /
        "provenance_distribution.json"
    )

    with open(
        json_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            rows,
            file,
            indent=2,
            ensure_ascii=False
        )

    metadata = {
        "project": (
            "OpenAlex Global Health "
            "Research Funding Pilot"
        ),
        "exercise": "Provenance audit",
        "extraction_timestamp_utc": extracted_at,
        "endpoint": BASE_URL,
        "query_parameters": {
            "group_by": "provenance:include_unknown",
            "per_page": PER_PAGE,
            "cursor_pagination": True
        },
        "total_awards": total_awards,
        "provenance_groups": len(rows),
        "pages_retrieved": page_number,
        "sum_of_group_counts": grouped_total,
        "difference": difference,
        "reconciled": reconciled,
        "note": (
            "Award records are not equivalent "
            "to verified research expenditure. "
            "Provenance counts require interpretation "
            "and may change with database updates."
        )
    }

    metadata_path = (
        OUTPUT_DIR /
        "extraction_metadata.json"
    )

    with open(
        metadata_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            metadata,
            file,
            indent=2
        )

    print("\n" + "=" * 65)
    print("EXTRACTION SUMMARY")
    print("=" * 65)

    print(f"Total awards: {total_awards:,}")
    print(f"Provenance groups: {len(rows):,}")
    print(f"Pages retrieved: {page_number}")
    print(f"Sum of group counts: {grouped_total:,}")
    print(f"Difference: {difference:,}")
    print(f"Reconciled: {reconciled}")

    if not reconciled:
        print(
            "\nWARNING: Group counts do not "
            "reconcile with the total."
        )
        print(
            "Do not interpret provenance "
            "percentages as mutually exclusive "
            "shares until investigated."
        )

    print("\nTOP 15 PROVENANCE SOURCES")
    print("-" * 65)

    for row in rows[:15]:
        print(
            f"{row['provenance'][:35]:35} "
            f"{row['award_count']:>12,} "
            f"{row['percentage_of_total']:>7.2f}%"
        )

    print("\nFiles saved:")
    print(csv_path)
    print(json_path)
    print(metadata_path)

    print("\nAudit completed successfully.")


if __name__ == "__main__":

    try:
        main()

    except (RuntimeError, ValueError) as error:
        print(f"\nERROR: {error}")
        raise SystemExit(1)
