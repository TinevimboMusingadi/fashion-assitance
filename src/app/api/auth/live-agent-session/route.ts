/**
 * Live Agent session bootstrap: verify Firebase ID token and return a page
 * that signs the headless browser in with the same user, then redirects to dashboard.
 * Used so the agent's browser is already logged in as the current Dripcheck user.
 */

import { NextRequest, NextResponse } from "next/server";
import { adminAuth } from "@/lib/firebase/admin";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

export async function GET(request: NextRequest) {
  const token = request.nextUrl.searchParams.get("token");
  if (!token || typeof token !== "string") {
    return new NextResponse("Missing token", { status: 400 });
  }

  let uid: string;
  try {
    const decoded = await adminAuth.verifyIdToken(token);
    uid = decoded.uid;
  } catch {
    return new NextResponse("Invalid token", { status: 401 });
  }

  let customToken: string;
  try {
    customToken = await adminAuth.createCustomToken(uid);
  } catch (e) {
    console.error("createCustomToken failed:", e);
    return new NextResponse("Server error", { status: 500 });
  }

  const apiKey = process.env.NEXT_PUBLIC_FIREBASE_API_KEY ?? "";
  const authDomain = process.env.NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN ?? "";
  const projectId = process.env.NEXT_PUBLIC_FIREBASE_PROJECT_ID ?? "";
  const appId = process.env.NEXT_PUBLIC_FIREBASE_APP_ID ?? "";
  const customTokenJson = JSON.stringify(customToken);

  const html = `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Signing in…</title>
  <script src="https://www.gstatic.com/firebasejs/10.7.0/firebase-app-compat.js"></script>
  <script src="https://www.gstatic.com/firebasejs/10.7.0/firebase-auth-compat.js"></script>
</head>
<body>
  <p>Signing you in…</p>
  <script>
    (function() {
      var config = {
        apiKey: ${JSON.stringify(apiKey)},
        authDomain: ${JSON.stringify(authDomain)},
        projectId: ${JSON.stringify(projectId)},
        appId: ${JSON.stringify(appId)}
      };
      if (!firebase.apps.length) firebase.initializeApp(config);
      var auth = firebase.auth();
      var customToken = ${customTokenJson};
      auth.signInWithCustomToken(customToken)
        .then(function() {
          window.location.replace('/dashboard');
        })
        .catch(function(err) {
          document.body.innerHTML = '<p>Sign-in failed: ' + (err.message || 'unknown') + '</p>';
        });
    })();
  </script>
</body>
</html>`;

  return new NextResponse(html, {
    headers: { "Content-Type": "text/html; charset=utf-8" },
  });
}
