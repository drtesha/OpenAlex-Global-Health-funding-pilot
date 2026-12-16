import csv
import getpass
import json
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

TOPICS = {
    "T10862": "AI in cancer detection",
    "T11560": "Animal Disease Management",
    "T10534": "Structural Health Monitoring"
}

OUT = Path("openalex_award_validation")
OUT.mkdir(exist_ok=True)


def request_awards(topic_id, key):

    params = {
        "filter": f"topics.id:{topic_id}",
        "per_page": 5,
        "api_key": key
    }

    url = (
        "https://api.openalex.org/awards?"
        + urlencode(params)
    )

    request = Request(
        url,
        headers={"Accept": "application/json"}
    )

    with urlopen(request, timeout=40) as response:
        return json.load(response)


def main():

    print("OPENALEX AWARD-LEVEL VALIDATION")

    key = getpass.getpass(
        "Enter API key (hidden): "
    ).strip()

    if not key:
        print("API key required.")
        return

    rows = []

    for topic_id, topic_name in TOPICS.items():

        print(f"\nTesting {topic_id}: {topic_name}")

        try:
            data = request_awards(topic_id, key)

        except HTTPError as error:
            detail = error.read().decode(
                "utf-8", "replace"
            )[:500]
            print(f"HTTP {error.code}: {detail}")
            continue

        except (URLError, TimeoutError) as error:
            print(f"Network error: {error}")
            continue

        records = data.get("results", [])

        print(
            "Matching awards:",
            data.get("meta", {}).get("count")
        )

        print("Retrieved records:", len(records))

        for award in records:

            primary = award.get("primary_topic") or {}

            assigned = award.get("topics") or []

            topic_names = [
                item.get("display_name", "")
                for item in assigned
                if isinstance(item, dict)
            ]

            rows.append({
                "queried_topic_id": topic_id,
                "queried_topic_name": topic_name,
                "award_id": award.get("id", ""),
                "award_title": award.get(
                    "display_name", ""
                ),
                "award_description": award.get(
                    "description", ""
                ),
                "primary_topic": primary.get(
                    "display_name", ""
                ),
                "assigned_topics": " | ".join(
                    topic_names
                ),
                "manual_health_decision": "PENDING",
                "reviewer_rationale": ""
            })

        time.sleep(0.5)

    if not rows:
        print(
            "\nNo records retrieved. "
            "Please share the API errors."
        )
        return

    output = OUT / "award_validation_sample.csv"

    with output.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys())
        )

        writer.writeheader()
        writer.writerows(rows)

    print("\nTotal records saved:", len(rows))
    print("Output:", output.resolve())


if __name__ == "__main__":
    main()
