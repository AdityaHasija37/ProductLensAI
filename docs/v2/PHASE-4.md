# ProductLens AI 2.0, Phase 4: accounts, saved research and share links

**Branch:** `portfolio-v2`. This is continued development, not part of the evaluated academic submission. Nothing
is deployed: the live Render service still runs the frozen academic demo.

Accounts are **optional and off until Supabase settings are provided**. Without them the app behaves exactly as in
Phase 3: everything is saved in the browser.

## Decisions

| Question | Choice | Why |
|---|---|---|
| Storage | Supabase (free tier), Postgres | Hosted Postgres with built-in email sign-in. Free tier, no card needed. |
| Sign-in | Email link (magic link) | No passwords to store or reset. No third-party sign-in setup. |
| Who touches the data | **Only our server** | Browsers talk to Supabase only to sign in. All reads and writes go through `/v2/api/me/…`. |
| What can be saved | Drafts (the request form) and **finalized copies of the example** | While live research is locked, a visitor can't save or publish arbitrary brief content under this site's address. |

Cost: **$0.** No paid service is used. The free tier's limits are listed under "Limits" below.

## How it works

1. **Sign-in.** The visitor enters their email. The browser makes a one-time PKCE pair and keeps the secret half
   in `localStorage`. It calls Supabase Auth (`POST /auth/v1/otp`) with the *publishable* key and the other half.
   Supabase's **default** email link goes through Supabase and back to `/auth/confirm?code=…`. The browser
   exchanges the code and its stored secret (`POST /auth/v1/token?grant_type=pkce`) for a session. A link opened
   in a different browser can't sign anyone in, because that browser doesn't hold the secret. The code is removed
   from the address bar straight away. The session is kept in `localStorage` and refreshed a minute before it
   expires. (Updated 2026-12-24: the first version needed an edited email template, and new free Supabase
   projects can no longer edit templates while using the built-in email.)
2. **Every account request** to our server carries `Authorization: Bearer <access token>`. The server asks
   Supabase who the token belongs to (`GET /auth/v1/user`) and caches the answer for 60 seconds, keyed by a hash of
   the token.
3. **The server reads and writes** through the Supabase Data API with the *secret* key, which never leaves the
   server. Every query is filtered by the visitor's user id.
4. **The tables refuse direct access.** Row level security is on with no policies, and the `anon` and
   `authenticated` roles have no privileges (`supabase/migrations/0001_productlens_v2.sql`). Even with the public
   key, a browser can't read anyone's saved research.

### Rules the server enforces (`app_v2/accounts.py`, `app_v2/main.py`)

- **Drafts** are checked with the engine's own request schema.
- **Briefs** must be a finalized copy of a known example, otherwise unchanged (`is_finalized_example`). The server
  rebuilds the review draft from the submitted brief and compares its hash with the example's. An edited brief is
  refused, even if it was re-sealed.
- **Only finalized briefs can be shared.** A share link is a random 32-character token. Revoking it, or deleting
  the brief, stops it at once.
- **The public shared page** (`GET /v2/api/shared/{token}`) returns only the brief and the date it was shared,
  never the owner's email or id. The page says the reviewer name and notes were written by the person who shared it.
- **Quotas:** 50 saved items and 20 active links per account, and 120 changes per hour.
- Share pages, sign-in pages and saved-item pages are sent with `X-Robots-Tag: noindex, nofollow` and
  `Cache-Control: no-store`. Every page has `Referrer-Policy: no-referrer`, so a token in the address can't leak to
  a linked site.
- The page's Content-Security-Policy adds only the Supabase project URL to `connect-src`.

### API

| Method and path | What it does |
|---|---|
| `GET /v2/api/config` | Adds `accounts: {enabled, url, publishable_key}`. Public values only. |
| `GET /v2/api/me` | The signed-in visitor: `{id, email}` |
| `GET /v2/api/me/research` | Their saved items, newest first, each marked `shared` if it has an active link |
| `POST /v2/api/me/research` | Save `{kind: "draft", request}` or `{kind: "brief", brief}`. Saving the same example again replaces the copy. |
| `GET /v2/api/me/research/{id}` | One item, theirs only |
| `PUT /v2/api/me/research/{id}` | Update a draft |
| `DELETE /v2/api/me/research/{id}` | Delete an item and its links |
| `GET /v2/api/me/research/{id}/shares` | Active links for an item |
| `POST /v2/api/me/research/{id}/shares` | Create a link (finalized briefs only) |
| `DELETE /v2/api/me/shares/{token}` | Revoke a link |
| `GET /v2/api/shared/{token}` | Public, read-only shared brief |

Without a valid token these return 401. If the server has no Supabase settings they return 503, and shared links
return 404.

### Screens

| Screen | What it does |
|---|---|
| Sign in (`/signin`) | Email field, then "Check your email", with a note about the email limit. Says sign-in is optional. |
| Confirm (`/auth/confirm`) | Finishes sign-in and goes to My Research. A used or expired link shows "That link didn't work" and offers a new one. |
| Header | "Sign in" when signed out. "Account" menu (email, My Research, Sign out) when signed in. Hidden when accounts are off. |
| My Research | Signed in: the account's items, plus an "In this browser" section with "Move all to my account". Signed out: browser items, as before. |
| New Research | Signed in: saves the draft to the account. Signed out: saves to the browser. |
| Example | Finalizing while signed in saves the copy to the account and offers "Open in your account to share". |
| Saved brief (`/research/{id}`) | The brief, downloads, Delete, and a share panel (create, copy, revoke). |
| Shared brief (`/s/{token}`) | A read-only copy with a "Shared read-only copy" notice. Works without signing in. A revoked link shows "This link isn't available". |

## Setting it up (to be done by Aditya; Claude doesn't create accounts or handle keys)

Follow [SUPABASE-SETUP.md](SUPABASE-SETUP.md). It covers the project, the SQL, the sign-in settings, the
addresses, the keys in `.env`, and the setup checker (`.venv/bin/python -m app_v2.check_supabase`). The checker
only reads and never prints a key. No email template needs editing.

## Deleting an account (added 2026-12-24)

My Research shows a "Your account" section when signed in, with Sign out and **Delete account…**. The dialog
needs the word `delete` typed. The server (`DELETE /v2/api/me` with `{"confirm": true}`) removes the visitor's
share links, then their saved research, then the sign-in record itself (Supabase's admin API, with the secret
key). Open share links stop working at once. The About page has a Privacy section saying what is stored and how
to delete it.

Other changes the same day:
- The server refuses to start if the two keys look swapped (a secret key in the publishable slot, or the reverse).
- The access log drops query strings, so sign-in codes never reach the log.

## First check against a real Supabase project (2027-01-01)

- **Aditya** created the free project, ran the SQL, set the addresses, filled in `.env`, and signed in with his
  own email in his own browser. He reported that sign-in worked.
- **Claude** ran `python -m app_v2.check_supabase`: every check passed, including that browsers can't read either
  table with the public key. Claude also read the local server log, which showed:
  - the return from the email link logged without its code (`GET /auth/confirm?…`);
  - signed-in requests to `/v2/api/me/research` answered 200, so the server accepted the Supabase token and read
    the table with the secret key.
- Later the same day, **Claude** ran the server's database code against the real project
  (`SupabaseRepo`, with the secret key from `.env`, printing no keys, emails or ids). On one test draft under
  Aditya's account it checked, all passing:
  - insert, list, read, update and delete;
  - another user id can't read it;
  - create a share link, open it (no owner id in the answer), revoke it, and the link stops opening;
  - the account was left exactly as before.

  The delete-everything query and the admin delete-user call were run for a made-up user id: both were accepted,
  and no real account was deleted. Deleting a real account end to end has only been tested against the stand-in
  server.

## Limits on the free tier

- **Email:** Supabase's built-in sender is for testing. At the time of writing it allows only **2 emails per hour
  per project**. For real visitors, connect a free SMTP provider (Authentication > Emails > SMTP Settings). That is
  a separate account to create and isn't needed for local testing.
- **Pausing:** free projects pause after a week with no activity. Phase 6 covers keeping it awake or restoring it.
- **Space:** 500 MB of database. A saved brief is about 12 KB, so the per-account quotas keep usage far below this.
- **Sign-out delay:** after sign-out, the server may accept the old access token for up to 60 seconds (the cache).
  Tokens also expire on their own.

## Tests and checks

New tests in `tests_v2/test_accounts.py` (23): none of them contact a real Supabase project.

- **API, with an in-memory store and a fake sign-in check:**
  - config exposes only public values;
  - the CSP allows only the Supabase URL;
  - share, sign-in and saved pages are not indexed or cached;
  - 401 without a valid token;
  - drafts are validated, saved and edited;
  - only an unchanged finalized example can be saved (the review draft, an edited brief and a re-sealed edited
    brief are all refused);
  - saving again replaces the copy;
  - one account can't see, change, share or revoke another's items;
  - share link lifecycle (no owner details, revoke means 404);
  - drafts can't be shared;
  - deleting removes links;
  - item quota;
  - accounts off by default (503, and shared links 404).
- **Supabase adapters, with a fake HTTP function:**
  - the exact request shapes: the publishable key for sign-in checks, the secret key for data, Bearer only for
    legacy keys, every query filtered by user id;
  - the token cache and its expiry;
  - bad tokens refused;
  - database errors become a 502 without details;
  - shared lookup returns only active links;
  - write limiter;
  - `is_finalized_example`.

**Browser check by Claude, 2026-12-21.** This used a local stand-in for Supabase Auth, a throwaway script outside
the repo that wrote the "email" link to a file, and the in-memory store. Steps:

1. Saved a draft while signed out.
2. Signed in by email link. The token was removed from the address and the page landed on My Research.
3. Moved the browser draft into the account, then edited it there.
4. Finalized the example while signed in. It was saved to the account.
5. Created a share link and opened it signed out. The read-only notice showed, with no owner email.
6. Revoked the link. The page then showed "This link isn't available" and the API returned 404.
7. Reused a spent sign-in link and got the error page.
8. Set the token as expired. It refreshed by itself.
9. Signed out. A broken session also ends signed out.

No horizontal scroll at 375 px. No console errors other than the deliberate 403, 404 and 400 responses above.
Copy-to-clipboard fell back to its "copy it yourself" message, because the automated browser blocks clipboard
access. That was expected there and isn't confirmed in a normal browser.

**Not yet checked:** a real Supabase project (needs the setup above), real email delivery, and the RLS lock-down
on a live database.

## Run

```bash
.venv/bin/python -m unittest discover -s tests_v2 -t .
```

```bash
cd web_v2 && npm run build
```

```bash
.venv/bin/python -m app_v2 --port 8780
```
