"""Mirror the Garden's GLB models into a Cloudflare R2 bucket.

This is a one-off asset migration helper; the API never runs it. Keys keep the
public path (``garden/models/...``), so the ``model_path`` values stored in
Postgres stay relative and only ``VITE_ASSET_BASE_URL`` changes in production.

    cd server
    uv run python scripts/sync_r2_assets.py --dry-run
    uv run python scripts/sync_r2_assets.py

Environment (``server/.env`` is loaded when present):

    R2_ACCOUNT_ID
    R2_ACCESS_KEY_ID
    R2_SECRET_ACCESS_KEY
    R2_BUCKET
    R2_PUBLIC_BASE_URL   # optional; enables the public HEAD check and URL preview
"""

from __future__ import annotations

import argparse
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[2]
SERVER_DIR = REPO_ROOT / "server"
MODELS_DIR = REPO_ROOT / "vue-project" / "public" / "garden" / "models"
CONTENT_TYPE = "model/gltf-binary"
CACHE_CONTROL = "public, max-age=31536000, immutable"
REQUIRED_ENV = ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET")
NOT_FOUND = {"404", "NoSuchKey", "NotFound"}


def build_client():
    """Create an S3 client pointed at the account's R2 endpoint."""
    missing = [name for name in REQUIRED_ENV if not os.getenv(name)]
    if missing:
        sys.exit(f"Set {', '.join(missing)} in server/.env (or the environment).")
    return boto3.client(
        "s3",
        endpoint_url=f"https://{os.environ['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com",
        aws_access_key_id=os.environ["R2_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["R2_SECRET_ACCESS_KEY"],
        region_name="auto",
        # R2 rejects the checksum headers newer botocore versions add by default.
        config=Config(signature_version="s3v4", request_checksum_calculation="when_required"),
    )


def remote_size(client, bucket: str, key: str) -> int | None:
    """Object size in the bucket, or None when the key does not exist yet."""
    try:
        return int(client.head_object(Bucket=bucket, Key=key)["ContentLength"])
    except ClientError as error:
        if error.response.get("Error", {}).get("Code") in NOT_FOUND:
            return None
        raise


def public_url(base_url: str, key: str) -> str:
    return f"{base_url.rstrip('/')}/{key}"


def verify_public(base_url: str, key: str) -> str | None:
    """HEAD the uploaded object through the public domain; return an error text."""
    url = public_url(base_url, key)
    try:
        request = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(request, timeout=15) as response:
            return None if response.status < 400 else f"HTTP {response.status}"
    except (urllib.error.URLError, TimeoutError) as error:
        return str(error)


def main() -> int:
    parser = argparse.ArgumentParser(description="Upload garden GLB models to Cloudflare R2.")
    parser.add_argument("--dry-run", action="store_true", help="print keys without uploading")
    parser.add_argument(
        "--force", action="store_true", help="re-upload objects whose size already matches"
    )
    parser.add_argument(
        "--prefix", default="garden/models", help="key prefix (default: garden/models)"
    )
    args = parser.parse_args()

    load_dotenv(SERVER_DIR / ".env")

    if not MODELS_DIR.is_dir():
        sys.exit(f"Model directory not found: {MODELS_DIR}")

    files = sorted(path for path in MODELS_DIR.rglob("*") if path.is_file())
    if not files:
        sys.exit(f"No files under {MODELS_DIR}")

    prefix = args.prefix.strip("/")
    total_bytes = sum(path.stat().st_size for path in files)
    if args.dry_run:
        client = None
        bucket = os.getenv("R2_BUCKET") or "<bucket>"
    else:
        client = build_client()
        bucket = os.environ["R2_BUCKET"]

    print(f"{len(files)} files / {total_bytes / 1024 / 1024:.1f} MiB -> s3://{bucket}/{prefix}")

    uploaded = 0
    skipped = 0
    failures: list[tuple[str, str]] = []
    first_key: str | None = None

    for path in files:
        relative = path.relative_to(MODELS_DIR).as_posix()
        key = f"{prefix}/{relative}" if prefix else relative
        if first_key is None:
            first_key = key

        if args.dry_run:
            print(f"+ {key}")
            continue

        try:
            size = path.stat().st_size
            if not args.force and remote_size(client, bucket, key) == size:
                skipped += 1
                continue
            client.upload_file(
                str(path),
                bucket,
                key,
                ExtraArgs={"ContentType": CONTENT_TYPE, "CacheControl": CACHE_CONTROL},
            )
            uploaded += 1
        except (BotoCoreError, ClientError) as error:
            failures.append((key, str(error)))

    if args.dry_run:
        print("Dry run: nothing uploaded.")
        return 0

    print(f"Uploaded {uploaded}, skipped {skipped}, failed {len(failures)}.")
    for key, message in failures[:10]:
        print(f"  ! {key}: {message}", file=sys.stderr)

    base_url = os.getenv("R2_PUBLIC_BASE_URL")
    if first_key and base_url:
        print(f"Public URL: {public_url(base_url, first_key)}")
        error = verify_public(base_url, first_key)
        if error:
            print(f"Public check failed: {error}", file=sys.stderr)
            failures.append((first_key, error))
        else:
            print("Public check: OK")
    elif first_key:
        print("Set R2_PUBLIC_BASE_URL to verify the public object URL.")

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
