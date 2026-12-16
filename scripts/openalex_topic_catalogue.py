#!/usr/bin/env python3

import csv
import getpass
import json
import time

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


BASE_URL = "https://api.openalex.org/topics"

OUTPUT = Path("openalex_topic_catalogue")
OUTPUT.mkdir(exist_ok=True)

PER_PAGE = 100


def fetch_page(cursor, key):

    params = {
        "per_page": PER_PAGE,
        "cursor": cursor,
        "api_key": key,
        "select": (
            "id,display_name,domain,field,"
            "subfield,works_count,cited_by_count"
        )
    }

    url = BASE_URL + "?" + urlencode(params)

    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "OpenAlexHealthFundingPilot/1.0"
        }
    )

    for attempt in range(4):

        try:
            with urlopen(
                request, timeout=45
            ) as response:
                return json.load(response)

        except HTTPError as error:

            if error.code in (
                429, 500, 502, 503, 504
            ) and attempt < 3:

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
                    f"HTTP {error.code}; "
                    f"retrying in {wait} seconds."
                )

                time.sleep(wait)
                continue

            detail = error.read().decode(
                "utf-8", errors="replace"
            )[:500]

            raise RuntimeError(
                f"HTTP {error.code}: {detail}"
            ) from None

        except (URLError, TimeoutError) as error:

            if attempt < 3:
                time.sleep(2 ** attempt)
                continue

            raise RuntimeError(
                f"Network error: {error}"
            ) from None

    raise RuntimeError("API request failed.")


def get_name(obj):

    if isinstance(obj, dict):
        return obj.get("display_name", "")

    return ""


def get_id(obj):

    if isinstance(obj, dict):
        return obj.get("id", "")

    return ""


def main():

    print("=" * 65)
    print("OPENALEX COMPLETE TOPIC CATALOGUE")
    print("Global Health Research Funding Pilot")
    print("=" * 65)

    key = getpass.getpass(
        "\nEnter OpenAlex API key (hidden): "
    ).strip()

    if not key:
        raise RuntimeError("API key is required.")

    cursor = "*"
    pages = 0
    all_topics = []
    seen_cursors = set()
    total_topics = None

    while cursor is not None:

        if cursor in seen_cursors:
            raise RuntimeError(
                "Repeated cursor detected."
            )

        seen_cursors.add(cursor)

        pages += 1

        print(f"Retrieving page {pages}...")

        data = fetch_page(cursor, key)

        meta = data.get("meta", {})

        if total_topics is None:
            total_topics = meta.get("count")

            if not isinstance(total_topics, int):
                raise RuntimeError(
                    "Total topic count unavailable."
                )

        topics = data.get("results", [])

        if not topics:
            if meta.get("next_cursor"):
                raise RuntimeError(
                    "Empty page with next cursor."
                )

        all_topics.extend(topics)

        cursor = meta.get("next_cursor")

        time.sleep(0.25)

    # Check identifiers
    ids = [
        item.get("id")
        for item in all_topics
    ]

    unique_ids = set(ids)

    duplicate_ids = len(ids) - len(unique_ids)

    if duplicate_ids:
        raise RuntimeError(
            f"Duplicate topic IDs detected: {duplicate_ids}"
        )

    # Save original retrieved topic records
    json_path = (
        OUTPUT / "complete_topic_catalogue.json"
    )

    with json_path.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            all_topics,
            file,
            indent=2,
            ensure_ascii=False
        )

    # Prepare CSV
    rows = []

    for topic in all_topics:

        domain = topic.get("domain") or {}
        field = topic.get("field") or {}
        subfield = topic.get("subfield") or {}

        rows.append({
            "topic_id": topic.get("id", ""),
            "topic_name": topic.get(
                "display_name", ""
            ),
            "domain_id": get_id(domain),
            "domain_name": get_name(domain),
            "field_id": get_id(field),
            "field_name": get_name(field),
            "subfield_id": get_id(subfield),
            "subfield_name": get_name(subfield),
            "works_count": topic.get(
                "works_count", 0
            ),
            "cited_by_count": topic.get(
                "cited_by_count", 0
            )
        })

    csv_path = (
        OUTPUT / "complete_topic_catalogue.csv"
    )

    with csv_path.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys())
        )

        writer.writeheader()
        writer.writerows(rows)

    # Summarise topic domains
    domain_counts = {}

    for row in rows:

        name = row["domain_name"] or "Unknown"

        domain_counts[name] = (
            domain_counts.get(name, 0) + 1
        )

    metadata = {
        "project": "OpenAlex Global Health Funding Pilot",
        "exercise": 7,
        "extraction_timestamp_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "endpoint": BASE_URL,
        "pages_retrieved": pages,
        "reported_topic_count": total_topics,
        "retrieved_topic_count": len(all_topics),
        "unique_topic_ids": len(unique_ids),
        "duplicate_topic_ids": duplicate_ids,
        "reconciled": (
            len(all_topics) == total_topics
        ),
        "domain_distribution": domain_counts,
        "files": [
            str(csv_path),
            str(json_path)
        ]
    }

    metadata_path = (
        OUTPUT / "catalogue_metadata.json"
    )

    with metadata_path.open(
        "w", encoding="utf-8"
    ) as file:

        json.dump(
            metadata,
            file,
            indent=2
        )

    print("\n" + "=" * 65)
    print("TOPIC CATALOGUE SUMMARY")
    print("=" * 65)

    print(
        f"Total reported topics: {total_topics:,}"
    )

    print(
        f"Retrieved topics: {len(all_topics):,}"
    )

    print(
        f"Unique IDs: {len(unique_ids):,}"
    )

    print(
        f"Pages retrieved: {pages}"
    )

    print(
        f"Reconciled: {metadata['reconciled']}"
    )

    print("\nTOPIC DISTRIBUTION BY DOMAIN")

    for domain, count in sorted(
        domain_counts.items()
    ):
        print(f"{domain}: {count}")

    print("\nFiles saved in:")
    print(OUTPUT.resolve())

    print("\nExercise 7 completed.")


if __name__ == "__main__":

    try:
        main()

    except RuntimeError as error:
        print(f"\nERROR: {error}")
        raise SystemExit(1)
