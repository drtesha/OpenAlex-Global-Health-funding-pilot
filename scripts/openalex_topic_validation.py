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

TOPIC_IDS = [
    "T10862",
    "T11244",
    "T10391",
    "T10804",
    "T10052",
    "T10112",
    "T12955",
    "T10534",
    "T11560",
    "T12827",
    "T10054",
    "T11396"
]

OUT = Path("openalex_topic_validation")
OUT.mkdir(exist_ok=True)


def fetch_topic(topic_id, api_key):

    params = urlencode({
        "api_key": api_key
    })

    url = (
        f"https://api.openalex.org/topics/"
        f"{topic_id}?{params}"
    )

    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "OpenAlexHealthPilot/1.0"
        }
    )

    for attempt in range(3):

        try:
            with urlopen(
                request, timeout=30
            ) as response:
                return json.load(response)

        except HTTPError as error:
            if error.code in (
                429, 500, 502, 503, 504
            ) and attempt < 2:
                time.sleep(3 * (attempt + 1))
                continue

            raise RuntimeError(
                f"{topic_id}: HTTP {error.code}"
            ) from None

        except (URLError, TimeoutError) as error:
            if attempt < 2:
                time.sleep(3 * (attempt + 1))
                continue

            raise RuntimeError(
                f"{topic_id}: {error}"
            ) from None

    raise RuntimeError(
        f"Unable to retrieve {topic_id}"
    )


def label(obj):
    if isinstance(obj, dict):
        return obj.get("display_name", "")
    return ""


def main():

    print("=" * 60)
    print("OPENALEX TOPIC VALIDATION")
    print("=" * 60)

    key = getpass.getpass(
        "Enter OpenAlex API key (hidden): "
    ).strip()

    if not key:
        raise RuntimeError("API key required.")

    rows = []

    for topic_id in TOPIC_IDS:

        topic = fetch_topic(topic_id, key)

        row = {
            "topic_id": topic_id,
            "topic_name": topic.get(
                "display_name", ""
            ),
            "description": topic.get(
                "description", ""
            ),
            "domain": label(
                topic.get("domain")
            ),
            "field": label(
                topic.get("field")
            ),
            "subfield": label(
                topic.get("subfield")
            ),
            "human_health_relevance": "PENDING",
            "inclusion_decision": "PENDING",
            "reviewer_rationale": ""
        }

        rows.append(row)

        print(
            f"Retrieved: {topic_id} - "
            f"{row['topic_name']}"
        )

        time.sleep(0.25)

    csv_file = OUT / "topic_validation_sample.csv"

    with csv_file.open(
        "w", newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys())
        )

        writer.writeheader()
        writer.writerows(rows)

    metadata = {
        "extracted_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "topic_count": len(rows),
        "topic_ids": TOPIC_IDS,
        "purpose": (
            "Purposive topic description review; "
            "not an accuracy estimation sample."
        ),
        "review_status": "Pending"
    }

    with (
        OUT / "validation_metadata.json"
    ).open("w", encoding="utf-8") as file:

        json.dump(metadata, file, indent=2)

    print("\nTopics retrieved:", len(rows))
    print("CSV saved to:", csv_file.resolve())
    print("\nExercise 9 completed successfully.")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        print("ERROR:", error)
        raise SystemExit(1)
