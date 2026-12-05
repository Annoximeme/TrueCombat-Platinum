#!/usr/bin/env python3
"""Copies every published release, byte for byte, from one repository to another.

Used once to move the public downloads into a fresh releases-only repository
that later takes over the old repository's name, so every download URL
(github.com/<owner>/<repo>/releases/download/<tag>/<file>) keeps working.

  * releases are created oldest first, so the API lists them in the same order;
  * each asset keeps its name, label and content type, and its SHA-256 is checked
    against the source asset's digest after download and after upload;
  * tags are created on the destination's default branch head (a README-only commit);
  * only the newest release is marked latest; drafts are never copied;
  * it can be run again at any time: finished releases and assets are skipped,
    a half-uploaded asset is replaced (an upload cut off mid-way stops the run;
    the next run picks it up);
  * --dates writes {tag: original published_at} for tools/website/release-dates.json.

    SRC_TOKEN=... DST_TOKEN=... python3 tools/release/copy_releases.py \\
        --src Annoximeme/TrueCombat-Platinum --dst Annoximeme/TrueCombat-Platinum-Releases \\
        [--tag v0.40.0-sandbox45 ...] [--dates release-dates.json] [--check-only]

Python standard library only. Never deletes anything in the source repository.
"""
import argparse
import hashlib
import http.client
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

API = 'https://api.github.com'
UA = 'truecombat-release-tools'


def call(method, url, token, body=None, data=None, headers=None, raw=False, timeout=120):
    """One GitHub request. Retries network errors and 5xx answers, and waits out rate limits
    (thousands of uploads can hit GitHub's secondary limit on content creation)."""
    hdrs = {'Accept': 'application/vnd.github+json', 'User-Agent': UA, 'X-GitHub-Api-Version': '2022-11-28'}
    if token:
        hdrs['Authorization'] = 'Bearer ' + token
    if headers:
        hdrs.update(headers)
    if body is not None:
        data = json.dumps(body).encode()
        hdrs['Content-Type'] = 'application/json'
    failures = limits = 0
    while True:
        if hasattr(data, 'seek'):
            data.seek(0)
        req = urllib.request.Request(url, data=data, method=method, headers=hdrs)
        try:
            if raw:  # the caller reads and closes the stream
                return urllib.request.urlopen(req, timeout=timeout)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                text = r.read()
                return json.loads(text) if text else None
        except urllib.error.HTTPError as e:
            text = e.read()[:300]
            limited = e.code == 429 or (e.code == 403 and (b'rate limit' in text.lower()
                                                           or e.headers.get('Retry-After')
                                                           or e.headers.get('X-RateLimit-Remaining') == '0'))
            if limited and limits < 40:
                limits += 1
                if e.headers.get('Retry-After', '').isdigit():
                    wait = int(e.headers['Retry-After']) + 1
                elif e.headers.get('X-RateLimit-Remaining') == '0' and e.headers.get('X-RateLimit-Reset', '').isdigit():
                    wait = max(1, int(e.headers['X-RateLimit-Reset']) - int(time.time()) + 1)
                else:
                    wait = min(60 * 2 ** (limits - 1), 900)
                print(f'  rate limited; waiting {wait}s', flush=True)
                time.sleep(wait)
                continue
            if e.code < 500 or failures >= 5:
                raise SystemExit(f'{method} {url}: HTTP {e.code} {text!r}')
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if failures >= 5:
                raise SystemExit(f'{method} {url}: gave up after retries ({e})')
            print(f'  network: {e}', flush=True)
        failures += 1
        time.sleep(2 ** failures)


def releases(repo, token):
    out = []
    for page in range(1, 11):
        batch = call('GET', f'{API}/repos/{repo}/releases?per_page=100&page={page}', token)
        out += batch
        if len(batch) < 100:
            break
    return out


def digest_of(asset):
    d = asset.get('digest') or ''
    return d[7:] if d.startswith('sha256:') else None


def download(asset, token, folder):
    """Streams a release asset to disk and returns (path, sha256)."""
    path = os.path.join(folder, 'asset.bin')
    sha = hashlib.sha256()
    for attempt in range(5):
        try:
            sha = hashlib.sha256()
            with call('GET', asset['url'], token, headers={'Accept': 'application/octet-stream'},
                      raw=True, timeout=600) as r, open(path, 'wb') as f:
                while True:
                    block = r.read(1 << 20)
                    if not block:
                        break
                    f.write(block)
                    sha.update(block)
            if os.path.getsize(path) == asset['size']:
                return path, sha.hexdigest()
            print(f'  short download of {asset["name"]}; retry', flush=True)
        except (urllib.error.URLError, http.client.HTTPException, OSError) as e:
            print(f'  download of {asset["name"]} failed ({e}); retry', flush=True)
        time.sleep(2 ** attempt)
    raise SystemExit(f'could not download {asset["name"]}')


def upload(dst_release, asset, path, token):
    base = dst_release['upload_url'].split('{')[0]
    query = {'name': asset['name']}
    if asset.get('label'):
        query['label'] = asset['label']
    url = base + '?' + urllib.parse.urlencode(query)
    with open(path, 'rb') as f:
        return call('POST', url, token, data=f, timeout=3600, headers={
            'Content-Type': asset.get('content_type') or 'application/octet-stream',
            'Content-Length': str(asset['size'])})


def same(a, b):
    """True when two assets hold the same bytes (by size and SHA-256 digest when GitHub gives one)."""
    if a['size'] != b['size'] or b.get('state') != 'uploaded':
        return False
    da, db = digest_of(a), digest_of(b)
    return da is None or db is None or da == db


def copy_release(src_rel, dst_rel, args, newest):
    tag = src_rel['tag_name']
    src_assets = {a['name']: a for a in src_rel['assets'] if a.get('state') == 'uploaded'}
    if dst_rel is None:
        if args.check_only:
            return [f'{tag}: missing']
        dst_rel = call('POST', f'{API}/repos/{args.dst}/releases', args.dst_token, body={
            'tag_name': tag, 'target_commitish': args.head, 'name': src_rel.get('name') or tag,
            'body': src_rel.get('body') or '', 'draft': True, 'prerelease': bool(src_rel.get('prerelease')),
            'make_latest': 'false'})
        print(f'{tag}: draft created', flush=True)
    problems = []
    dst_assets = {a['name']: a for a in dst_rel.get('assets', [])}
    for name in sorted(set(dst_assets) - set(src_assets)):
        problems.append(f'{tag}: unexpected asset {name}')
    todo = sorted(src_assets.values(), key=lambda a: a['size'])
    for number, asset in enumerate(todo, 1):
        have = dst_assets.get(asset['name'])
        if have and same(asset, have):
            continue
        if args.check_only:
            problems.append(f'{tag}: {asset["name"]} missing or different')
            continue
        if have:  # broken or different copy: replace it
            call('DELETE', f'{API}/repos/{args.dst}/releases/assets/{have["id"]}', args.dst_token)
        with tempfile.TemporaryDirectory() as tmp:
            path, sha = download(asset, args.src_token, tmp)
            want = digest_of(asset)
            if want and sha != want:
                raise SystemExit(f'{tag}/{asset["name"]}: downloaded SHA-256 {sha} != source digest {want}')
            made = upload(dst_rel, asset, path, args.dst_token)
        got = digest_of(made)
        if made['size'] != asset['size'] or (got and got != sha):
            raise SystemExit(f'{tag}/{asset["name"]}: uploaded copy does not match (size {made["size"]}, digest {got})')
        print(f'{tag}: [{number}/{len(todo)}] {asset["name"]} {asset["size"] / 1e6:.1f} MB ok', flush=True)
    if args.check_only:
        if dst_rel.get('draft'):
            problems.append(f'{tag}: still a draft')
        return problems
    if problems:
        return problems
    fresh = call('GET', f'{API}/repos/{args.dst}/releases/{dst_rel["id"]}', args.dst_token)
    left = [a['name'] for a in src_assets.values()
            if not any(b['name'] == a['name'] and same(a, b) for b in fresh['assets'])]
    if left:
        return [f'{tag}: assets not verified after upload: {left}']
    if fresh.get('draft'):
        call('PATCH', f'{API}/repos/{args.dst}/releases/{dst_rel["id"]}', args.dst_token,
             body={'draft': False, 'make_latest': 'true' if newest else 'false'})
        print(f'{tag}: published ({len(src_assets)} assets{", latest" if newest else ""})', flush=True)
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--src', required=True)
    parser.add_argument('--dst', required=True)
    parser.add_argument('--tag', action='append', default=[], help='copy only these tags (default: all published)')
    parser.add_argument('--dates', help='write {tag: published_at} of the source releases to this file')
    parser.add_argument('--check-only', action='store_true', help='compare only, change nothing')
    args = parser.parse_args()
    args.src_token = os.environ.get('SRC_TOKEN') or os.environ.get('GITHUB_TOKEN')
    args.dst_token = os.environ.get('DST_TOKEN')
    if not args.dst_token:
        sys.exit('DST_TOKEN is not set')
    if args.src.lower() == args.dst.lower():
        sys.exit('source and destination are the same repository')

    src = [r for r in releases(args.src, args.src_token) if not r.get('draft')]
    src.sort(key=lambda r: r['published_at'])
    if args.dates:
        dates = {r['tag_name']: r['published_at'] for r in sorted(src, key=lambda r: r['published_at'], reverse=True)}
        with open(args.dates, 'w', encoding='utf-8') as f:
            json.dump(dates, f, indent=1)
            f.write('\n')
    newest = src[-1]['tag_name'] if src else None
    if args.tag:
        unknown = set(args.tag) - {r['tag_name'] for r in src}
        if unknown:
            sys.exit(f'not published in {args.src}: {sorted(unknown)}')
        src = [r for r in src if r['tag_name'] in args.tag]

    repo = call('GET', f'{API}/repos/{args.dst}', args.dst_token)
    args.head = call('GET', f'{API}/repos/{args.dst}/commits/{repo["default_branch"]}', args.dst_token)['sha']
    dst = {r['tag_name']: r for r in releases(args.dst, args.dst_token)}

    problems = []
    for rel in src:
        problems += copy_release(rel, dst.get(rel['tag_name']), args, rel['tag_name'] == newest)
    total = sum(a['size'] for r in src for a in r['assets'])
    print(f'{len(src)} releases, {total / 1e9:.1f} GB checked', flush=True)
    if problems:
        print('\n'.join(problems))
        sys.exit(1)
    print('all releases match', flush=True)


if __name__ == '__main__':
    main()
