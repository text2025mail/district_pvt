import os
import requests
import json
import time
import random

# =====================================================
# CONFIGURATION
# =====================================================

DATE_DISTRICT = "2026-08-18"

WORKER_URL = "https://districtvenues1.text2029mail.workers.dev/"

# Optional: set GitHub secret WORKER_KEY if your Worker checks it
WORKER_KEY = os.getenv("WORKER_KEY")

CINEMA_IDS = [
    1102304,
    1101355,
    1082714,
    9508,
    1096524,
    1096482,
]

MAX_RETRIES = 3
TIMEOUT = 25

# Delay between cinemas
MIN_DELAY = 1.5
MAX_DELAY = 4.0

# =====================================================
# FETCH SINGLE CINEMA
# =====================================================

def fetch_cinema(cinema_id, date_str):

    url = (
        f"{WORKER_URL}"
        f"?cinema_id={cinema_id}"
        f"&date={date_str}"
        f"&debug=true"
    )

    # Keep GitHub request very simple.
    # The Worker creates the District-facing headers.
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Accept": "*/*",
    }

    if WORKER_KEY:
        headers["x-api-key"] = WORKER_KEY

    for attempt in range(1, MAX_RETRIES + 1):

        try:

            print(
                f"   → Attempt {attempt}/{MAX_RETRIES}"
            )

            response = requests.get(
                url,
                headers=headers,
                timeout=TIMEOUT
            )

            print(
                f"   → Worker HTTP: {response.status_code}"
            )

            # -------------------------------------------------
            # Parse JSON
            # -------------------------------------------------

            try:
                data = response.json()

            except ValueError:

                print(
                    "   ❌ Worker returned non-JSON"
                )

                print(
                    response.text[:500]
                )

                data = None

            # -------------------------------------------------
            # Worker always returns HTTP 200 in your setup,
            # so inspect District's original status from _debug.
            # -------------------------------------------------

            if isinstance(data, dict):

                debug = data.get(
                    "_debug",
                    {}
                )

                upstream_status = debug.get(
                    "response_status"
                )

                upstream_text = debug.get(
                    "response_status_text"
                )

                colo = debug.get(
                    "worker_colocation"
                )

                # Useful diagnostics
                if upstream_status is not None:

                    print(
                        f"   → District HTTP: "
                        f"{upstream_status} {upstream_text}"
                    )

                if colo:
                    print(
                        f"   → Worker colo: {colo}"
                    )

                # -------------------------------------------------
                # Success
                # -------------------------------------------------

                if upstream_status == 200:

                    print(
                        f"   ✅ Cinema {cinema_id} successful"
                    )

                    return data

                # -------------------------------------------------
                # District/Akamai 403
                # -------------------------------------------------

                if upstream_status == 403:

                    print(
                        f"   ⚠ District/Akamai 403 "
                        f"for {cinema_id}"
                    )

                    # Retry anyway because the Worker may execute
                    # through a different edge/network path.
                    if attempt < MAX_RETRIES:

                        wait = (
                            2 ** attempt
                            + random.uniform(0.5, 1.5)
                        )

                        print(
                            f"   ⏳ Retrying in "
                            f"{wait:.1f}s..."
                        )

                        time.sleep(wait)
                        continue

                    return None

                # -------------------------------------------------
                # Other upstream errors
                # -------------------------------------------------

                if (
                    upstream_status is not None
                    and upstream_status >= 500
                ):

                    if attempt < MAX_RETRIES:

                        wait = (
                            2 ** attempt
                            + random.uniform(0.5, 1.5)
                        )

                        print(
                            f"   ⏳ Upstream {upstream_status}; "
                            f"retrying in {wait:.1f}s..."
                        )

                        time.sleep(wait)
                        continue

                    return None

                # -------------------------------------------------
                # Unknown response
                # -------------------------------------------------

                print(
                    f"   ⚠ Unexpected upstream status: "
                    f"{upstream_status}"
                )

                if attempt < MAX_RETRIES:

                    time.sleep(
                        2 + random.uniform(0, 1)
                    )
                    continue

                return None

            # -----------------------------------------------------
            # Response wasn't a dictionary
            # -----------------------------------------------------

            print(
                "   ⚠ Unexpected response format"
            )

            if attempt < MAX_RETRIES:
                time.sleep(
                    2 + random.uniform(0, 1)
                )
                continue

            return None

        except requests.exceptions.Timeout:

            print(
                f"   ⏱ Timeout on attempt {attempt}"
            )

            if attempt < MAX_RETRIES:

                wait = (
                    2 ** attempt
                    + random.uniform(0.5, 1.5)
                )

                print(
                    f"   ⏳ Retrying in "
                    f"{wait:.1f}s..."
                )

                time.sleep(wait)

        except requests.exceptions.RequestException as e:

            print(
                f"   ❌ Request error: {e}"
            )

            if attempt < MAX_RETRIES:

                wait = (
                    2 ** attempt
                    + random.uniform(0.5, 1.5)
                )

                print(
                    f"   ⏳ Retrying in "
                    f"{wait:.1f}s..."
                )

                time.sleep(wait)

        except Exception as e:

            print(
                f"   ❌ Unexpected error: "
                f"{type(e).__name__}: {e}"
            )

            if attempt < MAX_RETRIES:

                time.sleep(
                    2 + random.uniform(0, 1)
                )

    print(
        f"   ❌ Failed cinema {cinema_id}"
    )

    return None


# =====================================================
# MAIN
# =====================================================

def main():

    print("=" * 60)
    print("🚀 DISTRICT CINEMA TEST")
    print("=" * 60)
    print(
        f"📅 Date: {DATE_DISTRICT}"
    )
    print(
        f"🎬 Cinemas: {len(CINEMA_IDS)}"
    )
    print(
        f"🌐 Worker: {WORKER_URL}"
    )
    print("=" * 60)

    results = {}

    for index, cinema_id in enumerate(
        CINEMA_IDS,
        1
    ):

        print()
        print(
            f"[{index}/{len(CINEMA_IDS)}] "
            f"Cinema {cinema_id}"
        )

        data = fetch_cinema(
            cinema_id,
            DATE_DISTRICT
        )

        if data is not None:

            results[str(cinema_id)] = data

            filename = (
                f"{cinema_id}.json"
            )

            with open(
                filename,
                "w",
                encoding="utf-8"
            ) as f:

                json.dump(
                    data,
                    f,
                    indent=2,
                    ensure_ascii=False
                )

            print(
                f"✅ Saved {filename}"
            )

        else:

            print(
                f"⚠ No usable data for "
                f"{cinema_id}"
            )

        # -------------------------------------------------
        # Delay before next cinema
        # -------------------------------------------------

        if index < len(CINEMA_IDS):

            delay = random.uniform(
                MIN_DELAY,
                MAX_DELAY
            )

            print(
                f"⏳ Sleeping {delay:.1f}s..."
            )

            time.sleep(delay)

    # =====================================================
    # SAVE COMBINED RESULT
    # =====================================================

    with open(
        "district_results.json",
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            results,
            f,
            indent=2,
            ensure_ascii=False
        )

    # =====================================================
    # SUMMARY
    # =====================================================

    print()
    print("=" * 60)
    print("✅ FINISHED")
    print("=" * 60)

    print(
        f"Successful: "
        f"{len(results)}/{len(CINEMA_IDS)}"
    )

    if results:

        print(
            "Successful IDs:"
        )

        for cinema_id in results:
            print(
                f"  ✅ {cinema_id}"
            )

    failed = [
        str(x)
        for x in CINEMA_IDS
        if str(x) not in results
    ]

    if failed:

        print()
        print(
            "Failed IDs:"
        )

        for cinema_id in failed:
            print(
                f"  ❌ {cinema_id}"
            )

    print("=" * 60)


if __name__ == "__main__":
    main()
