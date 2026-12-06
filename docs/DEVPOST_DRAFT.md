# Devpost draft: Dripcheck (Econet E-Novate Hackathon 2026)

Everything in [BRACKETS] must be filled with something true before you submit. I could not verify it.

---

## PROJECT OVERVIEW

**Project name** (max 50 chars)
Dripcheck

**Elevator pitch** (max 179 chars)
An AI stylist for small fashion sellers and everyday shoppers: upload your wardrobe once, and get weather-aware outfit plans and try-on images in seconds.

---

## PROJECT DETAILS

### About the project

## Inspiration
Choosing what to wear takes time, and for small clothing businesses and stylists it is also the work: photographing stock, matching pieces, and showing customers how an outfit looks. We wanted one tool that knows what is actually in your wardrobe or stockroom, knows the weather, and remembers what was already worn this week.

## What it does
- **Wardrobe upload and indexing:** you upload photos of clothes. Gemini reads each image and tags category, colours, style and occasion, so the catalogue builds itself.
- **Chat stylist:** you ask "what should I wear to a meeting tomorrow?" and an agent searches your wardrobe, checks the forecast, and proposes outfits.
- **Weekly memory:** it tracks what you wore and avoids repeating pieces. The log resets every Sunday.
- **Outfit images:** it generates an image of you wearing the suggested outfit from your profile photo.
- **Feed:** scroll your wardrobe like Pinterest, filter by category, tag a piece with a vibe (#street, #weekend), and Gemini generates you wearing it.
- **Drip Studio:** for tailors and designers. Describe a garment or outfit in plain words and get a studio-style design, or a technical flat sketch with front and back views and labelled seams.
- **Accounts:** sign-up and login, with every user's wardrobe and photos kept separate.

## How we built it
- **Frontend and API:** Next.js 14, TypeScript, Tailwind.
- **Agent:** Gemini with tool calling. The tools are `cloth_search`, `plan_outfit` and `generate_outfit`, plus an indexing step that tags uploaded images.
- **Weather:** Open-Meteo.
- **Google Cloud and Firebase:** Firebase Auth for sign-up, Firestore for wardrobe, chat and memory, Cloud Storage for images, Cloud Run for the app, Firebase Hosting as the public front door, and Secret Manager for the API key.
- **CAIMEX:** [ONE TRUE SENTENCE on what CAIMEX did in your project, for example "we used CAIMEX to ... and kept the result in ..."].

## Challenges
- Getting consistent tags from clothing photos, since lighting and angles vary.
- Keeping the agent grounded: it must only suggest items that exist in the user's wardrobe.
- Keeping each user's images private while still serving them in the app.
- Deployment: moving from a hosted preview to Google Cloud, with billing, permissions and project setup to sort out.

## What we learned
[2 or 3 honest lines from your team.]

## What's next
Sharing outfits with customers, pulling in stock from seller catalogues, and inspiration boards. Pinterest is not part of this version.

### Built with (tags)
`next.js` `typescript` `react` `tailwindcss` `gemini-api` `google-cloud-run` `firebase-auth` `cloud-firestore` `google-cloud-storage` `firebase-hosting` `secret-manager` `open-meteo` `docker` `caimex`

### Try it out links
- Live app: [YOUR DEPLOYED URL]
- Code: https://github.com/TinevimboMusingadi/fashion-assitance

### Video demo link
[YouTube or Vimeo URL]

---

## ADDITIONAL INFO (judges only)

**Which category is your team entering?**
SMEs

**What team name did you register under?**
[EXACT SPELLING from registration]

**How did your team use CAIMEX?**
Give one real example. Template:

> **Prompt:** "[the real prompt you gave CAIMEX]"
> **What it produced:** [what came back, in one or two sentences]
> **What we changed or checked:** [what you edited, tested or rejected afterwards]

Do not submit this answer until the template is filled with something that actually happened.

**How can judges try your project?**
1. Open [YOUR DEPLOYED URL] and click **Sign up**. Use any email and password.
2. In onboarding, upload 3 or more clothing photos and one photo of yourself.
3. Wait for the wardrobe to be indexed. Each item should appear with a category and colours.
4. In the chat, type: *"I have a client meeting tomorrow, what should I wear?"*
5. Expected result: a short outfit plan using only items from your wardrobe, mentioning tomorrow's weather, and an option to generate an image of the outfit.

[Add a test login here if you want judges to skip sign-up.]

**What did you test, and what did you learn?**
Fill in with what you really ran. Suggested risks to check:
- **Made-up items:** ask for an outfit with an empty or tiny wardrobe and check that the agent says it lacks items instead of inventing them. Result: [WHAT HAPPENED].
- **Privacy:** check that one account cannot open another account's images. Known limitation: [STATE THE TRUTH. At the time of writing, the image endpoint does not verify the logged-in user, so anyone with an exact image path can load it. Fix this before launch or say so here.]
- **Weather failure:** if the weather service is down, the agent should still answer. Result: [WHAT HAPPENED].

**Project demo URL**
[YOUR DEPLOYED URL, or the video link if the app isn't live yet]
