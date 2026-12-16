#!/usr/bin/env python3

"""
OpenAlex Global Health Funding Pilot
Exercise 6: Health Cohort Definition Test

Tests:
1. All award records
2. Primary Health Sciences domain
3. Any Health Sciences topic domain

No large-scale download is performed.
"""

import getpass
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

BASE = "https://api.openalex.org/awards"

OUTPUT = Path("openalex_health_cohort_test")
OUTPUT.mkdir(exist_ok=True)

TESTS = {
    "all_awards": None,
    "primary_health_sciences":
        "primary_topic.domain.id:4",
    "any_health_sciences_topic":
        "topics.domain.id:4"
}


def fetch_count(name, filter_value, api_key):

    params = {
        "per_page": 1,
        "api_key": api_key
    }

    if filter_value:
        params["filter"] = filter_value

    url = BASE + "?" + urlencode(params)

    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "OpenAlexHealthCohortPilot/1.0"
        }
    )

    try:
        with urlopen(
            request, timeout=45
        ) as response:
            data = json.load(response)

        meta = data.get("meta", {})

        return {
            "test": name,
            "filter": filter_value,
            "status": "success",
            "count": meta.get("count"),
            "sample_record_id": (
                data.get("results", [{}])[0].get("id")
                if data.get("results") else None
            ),
            "cost_usd": meta.get("cost_usd"),
            "error": None
        }

    except HTTPError as error:

        message = error.read().decode(
            "utf-8", errors="replace"
        )[:1000]

        return {
            "test": name,
            "filter": filter_value,
            "status": "http_error",
            "count": None,
            "sample_record_id": None,
            "cost_usd": None,
            "error": f"HTTP {error.code}: {message}"
        }

    except (URLError, TimeoutError) as error:

        return {
            "test": name,
            "filter": filter_value,
            "status": "network_error",
            "count": None,
            "sample_record_id": None,
            "cost_usd": None,
            "error": str(error)
        }


def main():

    print("=" * 65)
    print("OPENALEX HEALTH RESEARCH COHORT TEST")
    print("=" * 65)

    key = getpass.getpass(
        "Enter your OpenAlex API key (hidden): "
    ).strip()

    if not key:
        print("ERROR: API key required.")
        return

    results = []

    for name, filter_value in TESTS.items():

        print(f"\nRunning: {name}")

        result = fetch_count(
            name, filter_value, key
        )

        results.append(result)

        if result["status"] == "success":
            print(
                f"Count: {result['count']:,}"
            )
        else:
            print("Query unsuccessful.")
            print(result["error"])

        time.sleep(0.5)

    counts = {
        item["test"]: item["count"]
        for item in results
        if item["status"] == "success"
        and isinstance(item["count"], int)
    }

    total = counts.get("all_awards")
    narrow = counts.get(
        "primary_health_sciences"
    )
    broad = counts.get(
        "any_health_sciences_topic"
    )

    comparison = {
        "total_awards": total,
        "narrow_count": narrow,
        "broad_count": broad,
        "narrow_percent_total": None,
        "broad_percent_total": None,
        "additional_awards": None,
        "additional_percent_broad": None
    }

    if total and narrow is not None:
        comparison["narrow_percent_total"] = round(
            100 * narrow / total, 2
        )

    if total and broad is not None:
        comparison["broad_percent_total"] = round(
            100 * broad / total, 2
        )

    if narrow is not None and broad is not None:

        comparison["additional_awards"] = (
            broad - narrow
        )

        if broad > 0:
            comparison["additional_percent_broad"] = round(
                100 * (broad - narrow) / broad, 2
            )

        if broad < narrow:
            print(
                "\nWARNING: Broad count is smaller "
                "than narrow count. Investigate filters."
            )

    report = {
        "project": "OpenAlex Health Funding Pilot",
        "exercise": 6,
        "timestamp_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "health_domain_id": 4,
        "tests": results,
        "comparison": comparison,
        "limitations": [
            "API classification counts are not "
            "validated health research totals.",
            "Awards without topics may still "
            "concern health research.",
            "Topic relevance requires validation.",
            "No claim about actual global "
            "research expenditure is made."
        ]
    }

    path = (
        OUTPUT / "health_cohort_results.json"
    )

    with path.open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(
            report, file, indent=2
        )

    print("\n" + "=" * 65)
    print("HEALTH COHORT COMPARISON")
    print("=" * 65)

    for key_name, value in comparison.items():
        print(f"{key_name}: {value}")

    print("\nSaved results to:")
    print(path.resolve())

    print("\nExercise 6 finished.")


if __name__ == "__main__":
    main()
