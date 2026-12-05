#!/usr/bin/env bash
# Deploy Dripcheck to Cloud Run (backend + UI) and Firebase Hosting (front door).
#
# Prereqs (run once): bash infra/setup.sh   (APIs, Firestore, buckets, Auth)
# Needs: gcloud + firebase CLIs logged in as a project Owner/Editor.
#
# Required env:
#   GCP_PROJECT_ID  (the new Firebase project)
#   GEMINI_API_KEY
#   NEXT_PUBLIC_FIREBASE_API_KEY, NEXT_PUBLIC_FIREBASE_APP_ID,
#   NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID
#   (get them with: firebase apps:sdkconfig WEB --project=$GCP_PROJECT_ID)
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:?set GCP_PROJECT_ID to the Firebase/GCP project to use}"
REGION="${GCP_REGION:-us-central1}"
SERVICE="${SERVICE:-dripcheck}"
HOSTING_SITE="${HOSTING_SITE:-dripcheck}"   # must match "site" in firebase.json
REPO="${AR_REPO:-dripcheck}"
RUN_SA_NAME="${RUN_SA_NAME:-dripcheck-run}"
RUN_SA="${RUN_SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

: "${GEMINI_API_KEY:?set GEMINI_API_KEY}"
: "${NEXT_PUBLIC_FIREBASE_API_KEY:?set NEXT_PUBLIC_FIREBASE_API_KEY}"
: "${NEXT_PUBLIC_FIREBASE_APP_ID:?set NEXT_PUBLIC_FIREBASE_APP_ID}"
: "${NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID:?set NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID}"
AUTH_DOMAIN="${NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN:-${PROJECT_ID}.firebaseapp.com}"
STORAGE_BUCKET="${NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET:-${PROJECT_ID}.firebasestorage.app}"

echo "==> Enabling Cloud Run, Cloud Build, Artifact Registry, Secret Manager"
gcloud services enable run.googleapis.com cloudbuild.googleapis.com \
  artifactregistry.googleapis.com secretmanager.googleapis.com \
  firebasehosting.googleapis.com --project="$PROJECT_ID"

echo "==> Artifact Registry repo: $REPO"
gcloud artifacts repositories describe "$REPO" --location="$REGION" --project="$PROJECT_ID" >/dev/null 2>&1 \
  || gcloud artifacts repositories create "$REPO" --repository-format=docker \
       --location="$REGION" --project="$PROJECT_ID"

echo "==> Runtime service account: $RUN_SA"
gcloud iam service-accounts describe "$RUN_SA" --project="$PROJECT_ID" >/dev/null 2>&1 \
  || gcloud iam service-accounts create "$RUN_SA_NAME" --display-name="Dripcheck Cloud Run" --project="$PROJECT_ID"
for ROLE in roles/datastore.user roles/storage.objectAdmin roles/firebaseauth.admin roles/secretmanager.secretAccessor; do
  gcloud projects add-iam-policy-binding "$PROJECT_ID" --member="serviceAccount:$RUN_SA" \
    --role="$ROLE" --condition=None --quiet >/dev/null
done

echo "==> Storing GEMINI_API_KEY in Secret Manager"
if gcloud secrets describe gemini-api-key --project="$PROJECT_ID" >/dev/null 2>&1; then
  printf '%s' "$GEMINI_API_KEY" | gcloud secrets versions add gemini-api-key --data-file=- --project="$PROJECT_ID" >/dev/null
else
  printf '%s' "$GEMINI_API_KEY" | gcloud secrets create gemini-api-key --data-file=- --project="$PROJECT_ID" >/dev/null
fi

echo "==> Building image with Cloud Build"
BUILD_ID=$(gcloud builds submit "$ROOT" --config="$ROOT/cloudbuild.yaml" --project="$PROJECT_ID" \
  --substitutions="_REGION=$REGION,_SERVICE=$SERVICE,_REPO=$REPO,_FIREBASE_API_KEY=$NEXT_PUBLIC_FIREBASE_API_KEY,_FIREBASE_AUTH_DOMAIN=$AUTH_DOMAIN,_FIREBASE_STORAGE_BUCKET=$STORAGE_BUCKET,_FIREBASE_MESSAGING_SENDER_ID=$NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID,_FIREBASE_APP_ID=$NEXT_PUBLIC_FIREBASE_APP_ID" \
  --format='value(id)')
IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO}/${SERVICE}:${BUILD_ID}"

echo "==> Deploying $IMAGE to Cloud Run"
gcloud run deploy "$SERVICE" --image="$IMAGE" --region="$REGION" --project="$PROJECT_ID" \
  --service-account="$RUN_SA" --allow-unauthenticated \
  --memory=1Gi --cpu=1 --timeout=300 --min-instances=0 --max-instances=5 \
  --set-secrets="GEMINI_API_KEY=gemini-api-key:latest" \
  --set-env-vars="GCP_PROJECT_ID=$PROJECT_ID,GCS_BUCKET_WARDROBES=${GCS_BUCKET_WARDROBES:-${PROJECT_ID}-wardrobes},GCS_BUCKET_GENERATED=${GCS_BUCKET_GENERATED:-${PROJECT_ID}-generated},GCS_BUCKET_PROFILES=${GCS_BUCKET_PROFILES:-${PROJECT_ID}-profiles}"

echo "==> Deploying Firebase Hosting (rewrites everything to Cloud Run)"
# firebase.json targets region us-central1 / service dripcheck
if [[ "$REGION" != "us-central1" || "$SERVICE" != "dripcheck" ]]; then
  sed -i.bak "s/\"serviceId\": \"[^\"]*\"/\"serviceId\": \"$SERVICE\"/; s/\"region\": \"[^\"]*\"/\"region\": \"$REGION\"/" "$ROOT/firebase.json"
fi
(cd "$ROOT" && firebase deploy --only hosting --project="$PROJECT_ID")

echo ""
echo "Done."
echo "  Cloud Run: $(gcloud run services describe "$SERVICE" --region="$REGION" --project="$PROJECT_ID" --format='value(status.url)')"
echo "  Hosting:   https://${HOSTING_SITE}.web.app"
echo "Add ${HOSTING_SITE}.web.app to Firebase Auth > Settings > Authorized domains if sign-in fails."
