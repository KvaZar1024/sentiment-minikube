"""Generate concurrent requests with persistent HTTP connections."""
import collections
import concurrent.futures
import http.client
import sys
import time
import urllib.parse

query = urllib.parse.urlencode({"text": ("excellent terrible today " * 100).strip()})
duration = int(sys.argv[1]) if len(sys.argv) > 1 else 120
deadline = time.monotonic() + duration


def worker():
    counts = collections.Counter()
    connection = http.client.HTTPConnection("127.0.0.1", 18082, timeout=5)
    try:
        while time.monotonic() < deadline:
            try:
                connection.request("GET", f"/api/sentiment?{query}")
                response = connection.getresponse()
                response.read()
                if response.status == 200:
                    counts[response.getheader("X-Served-By", "unknown")] += 1
                else:
                    counts[f"HTTP {response.status}"] += 1
                    time.sleep(0.05)
            except (OSError, http.client.HTTPException) as error:
                counts[type(error).__name__] += 1
                connection.close()
                time.sleep(0.05)
    finally:
        connection.close()
    return counts


with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
    total = sum(pool.map(lambda _: worker(), range(12)), collections.Counter())
    responses = sum(count for key, count in total.items() if key.startswith("sentiment-"))
    print(f"Duration: {duration}s | Responses: {responses}")
    for pod, count in sorted(total.items()):
        print(f"{pod}: {count}")
    print(f"Errors: {sum(total.values()) - responses}")
