#!/usr/bin/env bash
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:?set GCP_PROJECT_ID to the Firebase/GCP project to use}"
SA_NAME="dripcheck-backend"
BUCKET_WARDROBES="${GCS_BUCKET_WARDROBES:-${PROJECT_ID}-wardrobes}"
BUCKET_GENERATED="${GCS_BUCKET_GENERATED:-${PROJECT_ID}-generated}"
BUCKET_PROFILES="${GCS_BUCKET_PROFILES:-${PROJECT_ID}-profiles}"
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

echo "========================================"
echo "  Dripcheck Teardown"
echo "  Project: $PROJECT_ID"
echo "========================================"
echo ""
echo "WARNING: This will delete GCP resources."
read -p "Continue? (y/N) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
  echo "Aborted."
  exit 0
fi

echo "==> Deleting storage buckets..."
for BUCKET in "$BUCKET_WARDROBES" "$BUCKET_GENERATED" "$BUCKET_PROFILES"; do
  echo "    Deleting gs://$BUCKET ..."
  gsutil -m rm -r "gs://$BUCKET" 2>/dev/null || echo "    Bucket not found or already deleted."
done

echo "==> Deleting service account: $SA_EMAIL"
gcloud iam service-accounts delete "$SA_EMAIL" \
  --project="$PROJECT_ID" --quiet 2>/dev/null \
  || echo "    Service account not found."

echo "==> Deleting Firestore database..."
gcloud firestore databases delete --project="$PROJECT_ID" --quiet 2>/dev/null \
  || echo "    Firestore database not found or cannot be deleted."

echo ""
echo "==> Teardown complete."
echo "    Note: Firebase Auth and API enablement are NOT reverted."
