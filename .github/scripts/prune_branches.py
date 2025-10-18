#!/usr/bin/env python3
import os
import sys
import time
import argparse
from datetime import datetime, timezone
from typing import List, Dict, Any, Tuple, Set
import fnmatch
import requests

API_BASE = "https://api.github.com"


def parse_iso8601(dt: str) -> datetime:
    # GitHub returns ISO 8601 like '2023-09-01T12:34:56Z'
    if dt.endswith("Z"):
        dt = dt[:-1] + "+00:00"
    return datetime.fromisoformat(dt)


class GitHubAPI:
    def __init__(self, token: str, base_url: str = API_BASE):
        if not token:
            raise ValueError("Missing GITHUB_TOKEN")
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "branch-pruner/1.0",
        })

    def _request(self, method: str, path: str, *, params: Dict[str, Any] | None = None,
                 json: Dict[str, Any] | None = None, expected: Tuple[int, ...] = (200,)) -> requests.Response:
        url = f"{self.base_url}{path}"
        backoff = 1
        last_resp: requests.Response | None = None
        for attempt in range(8):
            try:
                resp = self.session.request(method, url, params=params, json=json, timeout=30)
            except requests.RequestException as e:
                if attempt >= 7:
                    raise
                time.sleep(backoff)
                backoff = min(backoff * 2, 60)
                continue

            last_resp = resp
            if resp.status_code in expected:
                return resp

            # Rate limit handling
            if resp.status_code == 403:
                remaining = resp.headers.get("X-RateLimit-Remaining")
                reset_at = resp.headers.get("X-RateLimit-Reset")
                body_lower = (resp.text or "").lower()
                if remaining == "0" or "rate limit" in body_lower:
                    sleep_for = 5
                    if reset_at and reset_at.isdigit():
                        reset_ts = int(reset_at)
                        now = int(time.time())
                        sleep_for = max(reset_ts - now + 5, 5)
                    print(f"Hit GitHub rate limit. Sleeping {sleep_for}s before retrying...", flush=True)
                    time.sleep(sleep_for)
                    continue

            if resp.status_code in (502, 503, 504):
                print(f"Server error {resp.status_code}. Retrying in {backoff}s...", flush=True)
                time.sleep(backoff)
                backoff = min(backoff * 2, 60)
                continue

            if resp.status_code == 202 and method.upper() == "GET":
                # Accepted, try again shortly
                time.sleep(1)
                continue

            # Other errors -> retry a couple times with backoff, then give up
            if attempt < 3:
                time.sleep(backoff)
                backoff = min(backoff * 2, 60)
                continue
            break

        assert last_resp is not None
        raise RuntimeError(f"GitHub API {method} {path} failed: {last_resp.status_code} {last_resp.text}")

    def get_repo(self, owner: str, repo: str) -> Dict[str, Any]:
        return self._request("GET", f"/repos/{owner}/{repo}").json()

    def list_branches(self, owner: str, repo: str) -> List[Dict[str, Any]]:
        branches: List[Dict[str, Any]] = []
        page = 1
        while True:
            resp = self._request("GET", f"/repos/{owner}/{repo}/branches", params={"per_page": 100, "page": page})
            items = resp.json()
            if not items:
                break
            branches.extend(items)
            if len(items) < 100:
                break
            page += 1
        return branches

    def get_commit(self, owner: str, repo: str, sha: str) -> Dict[str, Any]:
        return self._request("GET", f"/repos/{owner}/{repo}/commits/{sha}").json()

    def list_open_pr_branches(self, owner: str, repo: str) -> Set[str]:
        refs: Set[str] = set()
        page = 1
        full_name = f"{owner}/{repo}"
        while True:
            resp = self._request("GET", f"/repos/{owner}/{repo}/pulls", params={"state": "open", "per_page": 100, "page": page})
            items = resp.json()
            if not items:
                break
            for pr in items:
                head = pr.get("head") or {}
                head_repo = (head.get("repo") or {}).get("full_name")
                # Only consider PRs whose head branch comes from this repository
                if head_repo != full_name:
                    continue
                ref = head.get("ref")
                if ref:
                    refs.add(ref)
            if len(items) < 100:
                break
            page += 1
        return refs

    def delete_branch(self, owner: str, repo: str, branch: str) -> bool:
        # Git ref path expects slashes for nested branch names, so pass raw branch
        # 204 No Content indicates success
        resp = self._request("DELETE", f"/repos/{owner}/{repo}/git/refs/heads/{branch}", expected=(204, 200))
        return resp.status_code in (204, 200)


def parse_patterns(patterns: str | None) -> List[str]:
    out: List[str] = []
    if patterns:
        for p in patterns.split(","):
            p = p.strip()
            if p:
                out.append(p)
    return out


def is_protected_branch(name: str, default_branch: str, protected_patterns: List[str]) -> bool:
    if name == default_branch:
        return True
    for pat in protected_patterns:
        if fnmatch.fnmatch(name, pat):
            return True
    return False


def compute_branch_commit_time(api: GitHubAPI, owner: str, repo: str, branch: Dict[str, Any]) -> Tuple[str, datetime | None]:
    name = branch.get("name")
    commit = branch.get("commit") or {}
    sha = commit.get("sha")
    dt: datetime | None = None
    if sha:
        try:
            c = api.get_commit(owner, repo, sha)
            cmt = c.get("commit") or {}
            # Prefer committer date; fallback to author
            c_date = (cmt.get("committer") or {}).get("date") or (cmt.get("author") or {}).get("date")
            if c_date:
                dt = parse_iso8601(c_date)
        except Exception as e:
            print(f"Warning: failed to fetch commit for {name}@{sha}: {e}", file=sys.stderr)
            dt = None
    return name, dt


def main() -> int:
    parser = argparse.ArgumentParser(description="Prune remote branches, keeping only the most recently updated non-protected branches.")
    parser.add_argument("--dry-run", action="store_true", help="Do not delete anything, only print the plan.")
    parser.add_argument("--apply", action="store_true", help="Apply changes and delete branches (opposite of --dry-run).")
    parser.add_argument("--keep-count", type=int, default=1, help="Number of most recently updated non-protected branches to keep.")
    parser.add_argument("--protected-patterns", type=str, default="main,develop,release/*,hotfix/*", help="Comma-separated list of branch name patterns to always keep (supports * wildcards). Default: 'main,develop,release/*,hotfix/*'.")
    parser.add_argument("--skip-open-pr-branches", action="store_true", default=False, help="Skip branches that have open pull requests.")

    args = parser.parse_args()

    # Determine dry_run/apply
    dry_run = args.dry_run or not args.apply
    keep_count = max(0, int(args.keep_count))
    patterns = parse_patterns(args.protected_patterns)

    repo_env = os.environ.get("GITHUB_REPOSITORY")
    token = os.environ.get("GITHUB_TOKEN")
    if not repo_env or "/" not in repo_env:
        print("Error: GITHUB_REPOSITORY env var is not set or invalid (expected 'owner/repo').", file=sys.stderr)
        return 2
    if not token:
        print("Error: GITHUB_TOKEN env var is not set.", file=sys.stderr)
        return 2

    owner, repo = repo_env.split("/", 1)
    api = GitHubAPI(token)

    repo_info = api.get_repo(owner, repo)
    default_branch = repo_info.get("default_branch") or "main"

    # Safety: ensure default branch is always protected
    if default_branch not in patterns:
        patterns = patterns + [default_branch]

    branches = api.list_branches(owner, repo)

    open_pr_branches: Set[str] = set()
    if args.skip_open_pr_branches:
        open_pr_branches = api.list_open_pr_branches(owner, repo)

    # Build branch -> last commit time mapping
    branch_times: Dict[str, datetime | None] = {}
    protected: Set[str] = set()
    for br in branches:
        name, dt = compute_branch_commit_time(api, owner, repo, br)
        if name is None:
            continue
        branch_times[name] = dt
        is_prot = br.get("protected", False) or is_protected_branch(name, default_branch, patterns)
        if is_prot:
            protected.add(name)

    # Determine candidates (non-protected, and optionally without open PRs)
    candidates = [b for b in branch_times.keys() if b not in protected]
    if args.skip_open_pr_branches:
        candidates = [b for b in candidates if b not in open_pr_branches]

    # Sort candidates by last commit time desc (None last)
    def sort_key(b: str):
        dt = branch_times.get(b)
        # None should be last
        return (0 if dt is not None else 1, dt if dt is not None else datetime.fromtimestamp(0, tz=timezone.utc))

    candidates_sorted = sorted(candidates, key=sort_key, reverse=True)
    keep_from_candidates = set(candidates_sorted[:keep_count])

    to_delete = [b for b in candidates_sorted if b not in keep_from_candidates]

    # Output plan
    print("Prune branches plan:")
    print(f"- Repository: {owner}/{repo}")
    print(f"- Default branch: {default_branch}")
    print(f"- Protected patterns: {', '.join(patterns) if patterns else '(none)'}")
    print(f"- Skip branches with open PRs: {bool(args.skip_open_pr_branches)}")
    print(f"- Keep count (from non-protected candidates): {keep_count}")
    print(f"- Dry run: {dry_run}")
    print("")

    print(f"Found {len(branch_times)} branches total.")
    if protected:
        print(f"Protected branches (skipped): {', '.join(sorted(protected))}")
    if open_pr_branches and args.skip_open_pr_branches:
        print(f"Branches with open PRs (skipped): {', '.join(sorted(open_pr_branches))}")

    def fmt_dt(b: str) -> str:
        dt = branch_times.get(b)
        return dt.isoformat() if dt else "unknown"

    print("")
    print(f"Candidates (non-protected{', no open PR' if args.skip_open_pr_branches else ''}): {len(candidates_sorted)}")
    if candidates_sorted:
        print("Top candidates to keep:")
        for b in candidates_sorted[:keep_count]:
            print(f"  - {b} (last commit: {fmt_dt(b)})")

    print("")
    print(f"Branches to delete: {len(to_delete)}")
    for b in to_delete:
        print(f"  - {b} (last commit: {fmt_dt(b)})")

    if dry_run:
        print("")
        print("Dry run complete — no branches were deleted.")
        return 0

    # Apply deletions
    deleted = 0
    failed = 0
    for b in to_delete:
        # Safety checks
        if b == default_branch:
            print(f"Skipping default branch '{b}'.")
            continue
        if b in protected:
            print(f"Skipping protected branch '{b}'.")
            continue
        if args.skip_open_pr_branches and b in open_pr_branches:
            print(f"Skipping branch with open PR '{b}'.")
            continue
        try:
            api.delete_branch(owner, repo, b)
            deleted += 1
            print(f"Deleted branch: {b}")
        except Exception as e:
            failed += 1
            print(f"Failed to delete branch {b}: {e}", file=sys.stderr)

    print("")
    print(f"Prune complete. Deleted: {deleted}, Skipped: {len(to_delete) - deleted}, Failed: {failed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
