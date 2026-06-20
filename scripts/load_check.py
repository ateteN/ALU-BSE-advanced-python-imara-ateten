import argparse
import statistics
import time
import urllib.request
import urllib.error
import json
from concurrent.futures import ThreadPoolExecutor, as_completed


def get_token(base_url, username, password):
    req = urllib.request.Request(
        f'{base_url}/api/auth/token/',
        data=json.dumps({'username': username, 'password': password}).encode(),
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())['access']


def timed_request(base_url, token):
    req = urllib.request.Request(
        f'{base_url}/api/financing/requests/',
        headers={'Authorization': f'Bearer {token}'},
        method='GET',
    )
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            resp.read()
            status = resp.status
    except urllib.error.HTTPError as exc:
        status = exc.code
    elapsed_ms = (time.perf_counter() - start) * 1000
    return status, elapsed_ms


def main():
    parser = argparse.ArgumentParser(description='Lightweight load check for the financing list endpoint.')
    parser.add_argument('--base-url', default='http://localhost:8000')
    parser.add_argument('--username', required=True, help='lender_partner, compliance_admin, or is_staff user')
    parser.add_argument('--password', required=True)
    parser.add_argument('--requests', type=int, default=50)
    parser.add_argument('--concurrency', type=int, default=10)
    args = parser.parse_args()

    print(f'Authenticating as {args.username}...')
    token = get_token(args.base_url, args.username, args.password)

    print(f'Firing {args.requests} requests at {args.concurrency} concurrency '
          f'against GET /api/financing/requests/...')

    latencies = []
    statuses = []
    overall_start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futures = [pool.submit(timed_request, args.base_url, token) for _ in range(args.requests)]
        for future in as_completed(futures):
            status, elapsed_ms = future.result()
            statuses.append(status)
            latencies.append(elapsed_ms)

    overall_elapsed = time.perf_counter() - overall_start
    success_count = sum(1 for s in statuses if s == 200)

    latencies.sort()
    p50 = statistics.median(latencies)
    p95 = latencies[int(len(latencies) * 0.95) - 1]
    p99 = latencies[int(len(latencies) * 0.99) - 1] if len(latencies) >= 100 else max(latencies)

    print()
    print('--- Results ---')
    print(f'Total requests:     {args.requests}')
    print(f'Successful (200):   {success_count}')
    print(f'Failed:             {args.requests - success_count}')
    print(f'Wall time:          {overall_elapsed:.2f}s')
    print(f'Throughput:         {args.requests / overall_elapsed:.1f} req/s')
    print(f'Latency p50:        {p50:.1f} ms')
    print(f'Latency p95:        {p95:.1f} ms')
    print(f'Latency p99:        {p99:.1f} ms')
    print(f'Latency min/max:    {min(latencies):.1f} / {max(latencies):.1f} ms')

    if success_count < args.requests:
        print()
        print('WARNING: not all requests succeeded — see status codes below.')
        from collections import Counter
        print(dict(Counter(statuses)))


if __name__ == '__main__':
    main()
