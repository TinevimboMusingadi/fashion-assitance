# Deploy handoff: Dripcheck → Cloud Run + Firebase

You are taking over deploying this repo (`TinevimboMusingadi/fashion-assitance`) to Google Cloud.
Goal: the app runs fully on GCP + Firebase. No Vercel.

## Target architecture
- **Cloud Run** service `dripcheck` (us-central1): the whole Next.js app (UI + `/api/*` backend), one container.
- **Firebase Hosting** in front, rewriting every request to that Cloud Run service (`firebase.json`).
- **Firebase Auth** for sign-up / login (email/password, Google optional).
- **Firestore** (Native mode) for users, wardrobe, chat sessions, generated-image metadata.
- **Cloud Storage** for images, 3 private buckets: `<project-id>-wardrobes`, `<project-id>-generated`, `<project-id>-profiles`.
  Images are served through the app's `/api/image` route, not publicly.
- **Secret Manager** secret `gemini-api-key`, mounted into Cloud Run as `GEMINI_API_KEY`.
- On Cloud Run the app authenticates with its runtime service account (`dripcheck-run`) via Application
  Default Credentials. No key file is shipped.

## Code: already done
Branch `claude/kind-gates-7o165a`, draft PR https://github.com/TinevimboMusingadi/fashion-assitance/pull/2
- `next.config.js`: `output: "standalone"`
- `Dockerfile`, `.dockerignore`: multi-stage build; `NEXT_PUBLIC_FIREBASE_*` are build args
- `cloudbuild.yaml`: builds and pushes the image to Artifact Registry
- `firebase.json`: Hosting site `dripcheck`, rewrite `**` → Cloud Run `dripcheck` / us-central1
  - **The site name must change** (see "Known issues"). Edit `"site"` and run the deploy with `HOSTING_SITE=<name>`.
- `infra/setup.sh` (+ `01`–`05`): enable APIs, Firestore, buckets, Firebase web app, service account.
  The scripts require `GCP_PROJECT_ID` and have no default, so they can't hit the wrong project.
- `infra/07-deploy-cloud-run.sh`: enables Run/Build/AR/Secret Manager, creates the AR repo and the `dripcheck-run`
  runtime SA with roles (datastore.user, storage.objectAdmin, firebaseauth.admin, secretmanager.secretAccessor),
  stores the Gemini key, runs Cloud Build, deploys Cloud Run, deploys Hosting.
- Verified: `next build` passes; the standalone server serves `/` (200) and redirects `/dashboard` → `/login` when signed out.
- The red "Vercel" check on the PR is a blocked Vercel account, not a code problem. Ignore it or disconnect Vercel.

## Target project
- **Project ID: `dripcheck2-e19c9`** (display name "dripcheck2"). Owner: the user.
- Do **not** use or modify `tpu-builder1`: it belongs to another project (deBroglie).
  Also leave the old `sinuous-wording-445121-f8` alone.

### Already created in `dripcheck2-e19c9`
- Firebase web app `dripcheck-web`. Get its config with:
  `firebase apps:sdkconfig WEB --project=dripcheck2-e19c9`, or with the Firebase Management API
  `GET /v1beta1/projects/dripcheck2-e19c9/webApps` → `/webApps/<appId>/config`.

### Not done yet (blocked on the user)
1. **Billing**: the project has no billing account, so bucket creation fails with "billing account … disabled".
   The user must upgrade to the **Blaze** plan.
2. **Firebase Auth**: in the console, Authentication → Get started → enable **Email/Password**
   (the API returns CONFIGURATION_NOT_FOUND until that first click).
3. **Permissions** for whichever identity does the deploy. Simplest is the user's own Owner account in Cloud Shell.
   If a service account is used, it needs **Owner**, or all of:
   `roles/serviceusage.serviceUsageAdmin`, `roles/cloudbuild.builds.editor`, `roles/artifactregistry.admin`,
   `roles/run.admin`, `roles/secretmanager.admin`, `roles/iam.serviceAccountAdmin`,
   `roles/resourcemanager.projectIamAdmin`, `roles/firebase.admin`.
   (The SA used before, `compute-engine-access@tpu-builder1.iam.gserviceaccount.com`, has only Firebase Admin on
   `dripcheck2-e19c9`. That was not enough.)
4. **Hosting site name**: the user should pick one. Free as of the last check: `dripcheck2`, `dripcheckapp`, `getdripcheck`.
   The project's built-in site `dripcheck2-e19c9.web.app` also works.

## Known issues
- `dripcheck.web.app` is **unavailable**. It was created in `tpu-builder1` and then deleted. Firebase keeps deleted
  site names reserved (likely ~30 days), so it can't be recreated. Pick another name, or retry after the hold expires.
- Security: `/api/image?path=...` does not check auth, so anyone with an image path can read it,
  including other users' profile photos. It should verify the user's ID token (or session cookie) and that `path`
  starts with `users/<uid>/`.
- Firebase Hosting forwards only the cookie named `__session` to Cloud Run. The app already uses `__session`.

## Steps once unblocked
```bash
git checkout claude/kind-gates-7o165a
export GCP_PROJECT_ID=dripcheck2-e19c9
bash infra/setup.sh                    # APIs, Firestore, buckets, web app, SA
firebase apps:sdkconfig WEB --project=$GCP_PROJECT_ID
export GEMINI_API_KEY=...              # the user's Gemini key
export NEXT_PUBLIC_FIREBASE_API_KEY=... NEXT_PUBLIC_FIREBASE_APP_ID=... NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID=...
# set "site" in firebase.json to the chosen name, then:
HOSTING_SITE=<chosen-site> bash infra/07-deploy-cloud-run.sh
```
Then add `<site>.web.app` to Firebase Auth → Settings → Authorized domains, sign up a test user, upload a
wardrobe image, and confirm it lands in `gs://dripcheck2-e19c9-wardrobes/users/<uid>/wardrobe/`.

Note: `infra/05-service-account.sh` creates a downloadable key for local dev. It is not needed for Cloud Run.
Skip it unless running locally.

## Network (if running in a sandbox with an allowlist)
These hosts are needed: run.googleapis.com, us-central1-run.googleapis.com, cloudbuild.googleapis.com,
firestore.googleapis.com, secretmanager.googleapis.com, artifactregistry.googleapis.com, us-central1-docker.pkg.dev,
firebasehosting.googleapis.com, firebase.googleapis.com, identitytoolkit.googleapis.com, storage.googleapis.com,
serviceusage.googleapis.com, iam.googleapis.com, cloudresourcemanager.googleapis.com, logging.googleapis.com,
oauth2.googleapis.com, www.googleapis.com.
