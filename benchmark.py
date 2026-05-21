"""
benchmark.py - Main benchmark runner
Compares Server A (Sync) vs Server B (Async-Style) across multiple load levels.
Run AFTER starting both server_a.py and server_b.py in separate terminals.
"""

import requests
import time
import concurrent.futures
import csv
import os
import statistics

# ── Configuration ─────────────────────────────────────────────
URL_A = "http://localhost:8001/data"
URL_B = "http://localhost:8002/data"

# Different concurrency levels to test (simulates light → heavy load)
CONCURRENCY_LEVELS = [5, 10, 25, 50, 100]

# How many times to repeat each test (for statistical reliability)
RUNS_PER_LEVEL = 5

OUTPUT_FILE = "results.csv"
# ──────────────────────────────────────────────────────────────


def fetch_once(url):
    """Send a single HTTP request and return (latency_ms, status_code)."""
    start = time.perf_counter()
    try:
        response = requests.get(url, timeout=10)
        latency_ms = (time.perf_counter() - start) * 1000  # convert to ms
        return latency_ms, response.status_code
    except Exception:
        return None, "Error"


def run_load_test(url, system_name, concurrency, run_id):
    """
    Fire `concurrency` requests simultaneously.
    Returns a dict with all measured statistics for this run.
    """
    latencies = []
    errors = 0

    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(fetch_once, url) for _ in range(concurrency)]
        for f in concurrent.futures.as_completed(futures):
            lat, status = f.result()
            if lat is not None:
                latencies.append(lat)
            else:
                errors += 1

    if not latencies:
        return None

    latencies.sort()
    n = len(latencies)

    # Calculate percentiles
    def percentile(data, pct):
        idx = int(len(data) * pct / 100)
        idx = min(idx, len(data) - 1)
        return data[idx]

    total_time_s = sum(latencies) / 1000  # rough total in seconds
    throughput = n / (max(latencies) / 1000) if latencies else 0  # requests/sec

    return {
        "system":        system_name,
        "concurrency":   concurrency,
        "run_id":        run_id,
        "num_requests":  n,
        "errors":        errors,
        "mean_ms":       round(statistics.mean(latencies), 3),
        "median_ms":     round(statistics.median(latencies), 3),
        "stdev_ms":      round(statistics.stdev(latencies) if n > 1 else 0, 3),
        "min_ms":        round(min(latencies), 3),
        "max_ms":        round(max(latencies), 3),
        "p90_ms":        round(percentile(latencies, 90), 3),
        "p99_ms":        round(percentile(latencies, 99), 3),
        "throughput_rps": round(throughput, 2),
    }


def save_to_csv(rows, filename):
    """Save all collected results to a CSV file."""
    if not rows:
        print("No data to save.")
        return
    fieldnames = rows[0].keys()
    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nResults saved to: {os.path.abspath(filename)}")


def check_server(url, name):
    """Quick check that a server is reachable before starting."""
    try:
        r = requests.get(url, timeout=3)
        if r.status_code == 200:
            print(f"  ✓ {name} is reachable")
            return True
    except Exception:
        pass
    print(f"  ✗ {name} is NOT reachable at {url}")
    print(f"    → Make sure {name.lower().replace(' ', '_')}.py is running!")
    return False


# ── Main ──────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 55)
    print("  HTTP SERVER BENCHMARK - Comparing Systems")
    print("=" * 55)

    # 1. Check both servers are up
    print("\nChecking servers...")
    ok_a = check_server(URL_A, "Server A (Sync)")
    ok_b = check_server(URL_B, "Server B (Async-Style)")

    if not ok_a or not ok_b:
        print("\nERROR: Please start both servers before running the benchmark.")
        print("  Terminal 1:  python server_a.py")
        print("  Terminal 2:  python server_b.py")
        exit(1)

    # 2. Run tests
    all_results = []
    total_runs = len(CONCURRENCY_LEVELS) * RUNS_PER_LEVEL * 2
    completed = 0

    print(f"\nStarting benchmark: {len(CONCURRENCY_LEVELS)} load levels × "
          f"{RUNS_PER_LEVEL} runs × 2 servers = {total_runs} test runs\n")

    for concurrency in CONCURRENCY_LEVELS:
        print(f"── Concurrency level: {concurrency} simultaneous requests ──")

        for run_id in range(1, RUNS_PER_LEVEL + 1):
            # Test Server A
            result_a = run_load_test(URL_A, "Server_A_Sync", concurrency, run_id)
            if result_a:
                all_results.append(result_a)
                completed += 1
                print(f"  [A] run {run_id}/{RUNS_PER_LEVEL} | "
                      f"mean={result_a['mean_ms']:.1f}ms | "
                      f"p99={result_a['p99_ms']:.1f}ms | "
                      f"throughput={result_a['throughput_rps']:.0f} rps")

            # Small pause between tests to avoid port exhaustion
            time.sleep(0.3)

            # Test Server B
            result_b = run_load_test(URL_B, "Server_B_Async", concurrency, run_id)
            if result_b:
                all_results.append(result_b)
                completed += 1
                print(f"  [B] run {run_id}/{RUNS_PER_LEVEL} | "
                      f"mean={result_b['mean_ms']:.1f}ms | "
                      f"p99={result_b['p99_ms']:.1f}ms | "
                      f"throughput={result_b['throughput_rps']:.0f} rps")

            time.sleep(0.3)

        print()

    # 3. Save results
    save_to_csv(all_results, OUTPUT_FILE)

    # 4. Quick summary
    print("\n" + "=" * 55)
    print("  QUICK SUMMARY")
    print("=" * 55)
    for system in ["Server_A_Sync", "Server_B_Async"]:
        rows = [r for r in all_results if r["system"] == system]
        if rows:
            all_means = [r["mean_ms"] for r in rows]
            overall_mean = round(statistics.mean(all_means), 2)
            print(f"  {system:20s} → overall avg latency: {overall_mean} ms")

    print("\nDone! Now run:  python analyze.py")