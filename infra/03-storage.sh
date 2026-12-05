#!/usr/bin/env bash
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:?set GCP_PROJECT_ID to the Firebase/GCP project to use}"
REGION="${GCP_REGION:-us-central1}"

BUCKET_WARDROBES="${GCS_BUCKET_WARDROBES:-${PROJECT_ID}-wardrobes}"
BUCKET_GENERATED="${GCS_BUCKET_GENERATED:-${PROJECT_ID}-generated}"
BUCKET_PROFILES="${GCS_BUCKET_PROFILES:-${PROJECT_ID}-profiles}"
BUCKETS=("$BUCKET_WARDROBES" "$BUCKET_GENERATED" "$BUCKET_PROFILES")

for BUCKET in "${BUCKETS[@]}"; do
  FULL_NAME="gs://${BUCKET}"
  echo "==> Creating bucket: $FULL_NAME"

  if gsutil ls "$FULL_NAME" &>/dev/null; then
    echo "    Bucket $FULL_NAME already exists, skipping."
  else
    gsutil mb -p "$PROJECT_ID" -l "$REGION" -b on "$FULL_NAME"
    echo "    Created $FULL_NAME"
  fi

  echo "    Setting lifecycle (auto-delete tmp objects after 30 days)..."
  cat <<'LIFECYCLE' | gsutil lifecycle set /dev/stdin "$FULL_NAME"
{
  "rule": [
    {
      "action": { "type": "Delete" },
      "condition": {
        "age": 30,
        "matchesPrefix": ["tmp/"]
      }
    }
  ]
}
LIFECYCLE

  echo "    Setting CORS for browser uploads..."
  cat <<'CORS' | gsutil cors set /dev/stdin "$FULL_NAME"
[
  {
    "origin": ["*"],
    "method": ["GET", "PUT", "POST"],
    "responseHeader": ["Content-Type"],
    "maxAgeSeconds": 3600
  }
]
CORS
done

echo ""
echo "==> Storage buckets ready."
echo "  $BUCKET_WARDROBES  -- user wardrobe images (users/{uid}/wardrobe/)"
echo "  $BUCKET_GENERATED  -- generated outfit images (users/{uid}/generated/)"
echo "  $BUCKET_PROFILES   -- user body/profile photos (users/{uid}/photos/)"
