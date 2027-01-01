# Setting up Supabase for ProductLens 2.0 (local testing)

About 10 minutes, and free: no card is needed. Aditya does each step. Claude doesn't create accounts or handle
keys, and keys never go in a chat, a commit or a screenshot.

Menu names follow Supabase's docs as of December 2026. If a name differs slightly on screen, look for the
nearest match.

## 1. Create the project

1. Go to **supabase.com** and choose **Start your project**. Sign in or create an account.
2. Choose **New project**:
   - **Name:** `productlens-v2`.
   - **Database password:** use **Generate a password** and save it in your password manager. ProductLens
     doesn't need it, but you'll want it if you ever connect to the database directly.
   - **Region:** one near you, for example East US.
   - **Plan:** Free.
3. Wait for it to finish setting up (a minute or two).

## 2. Create the tables

1. Open **SQL Editor**, then **New query**.
2. Paste the whole of `supabase/migrations/0001_productlens_v2.sql` from the repo and choose **Run**.
3. If it warns about a destructive operation, that's the `drop trigger if exists` line, which is safe on a new
   project. Confirm it.
4. You should see "Success. No rows returned".

It creates the `research` and `shares` tables, turns row level security on, and removes all public access, so
only the ProductLens server can read or write them.

## 3. Check email sign-in

Open **Authentication**, then **Sign In / Providers**, then **Email**:
- **Email** is on (the default);
- leave **Confirm email** on (the default);
- **Allow new users to sign up** is on.

**You don't need to edit any email template.** New free projects can't change templates while they use
Supabase's built-in email, so ProductLens works with the default email as it is.

## 4. Allow the local address

Open **Authentication**, then **URL Configuration**:
- **Site URL:** `http://127.0.0.1:8780`
- **Redirect URLs:** add `http://127.0.0.1:8780/**`

Save. Use `127.0.0.1`, not `localhost`. A sign-in link only works in the browser and address that asked for it.

## 5. Put the three values in `.env`

1. In Terminal, in the `ProductLensAI` folder:

   ```bash
   cp .env.example .env && open -e .env
   ```

2. From Supabase, copy:
   - **SUPABASE_URL:** the **Project URL** on the project's home page (also under **Settings**, then
     **Data API**). It looks like `https://abcdefghijklmnop.supabase.co`.
   - **SUPABASE_PUBLISHABLE_KEY:** from **Settings**, then **API Keys**. It starts `sb_publishable_`.
   - **SUPABASE_SECRET_KEY:** same page. It starts `sb_secret_`. Reveal it and copy it. **Server-side only.**
3. Paste them after the `=` signs, with no quotes or spaces, and save.

`.env` is git-ignored. Check with `git status`: it must not appear.

## 6. Run the setup checker

```bash
.venv/bin/python -m app_v2.check_supabase
```

It only reads. It never prints a key, so its output is safe to share. It checks:
- the settings are present and the keys aren't swapped;
- sign-in answers;
- the tables exist;
- **browsers can't read the tables**.

Fix any `FAIL` line using the hint under it, then run it again.

## 7. Try signing in

1. Start the app:

   ```bash
   .venv/bin/python -m app_v2 --port 8780
   ```

   It should print `accounts: on (Supabase)`.
2. Open **http://127.0.0.1:8780/signin** and enter your email.
3. Open the email **in the same browser** and click the link. The first email for a new address may be titled
   "Confirm your signup"; it signs you in the same way.
4. You should land on **My Research**, signed in.

**The built-in email allows only 2 emails per hour for the whole project**, and one per minute per address. If
nothing arrives, check spam and wait before asking again.

## If something goes wrong

| What you see | Likely cause |
|---|---|
| Checker: "settings present: missing …" | `.env` isn't in the `ProductLensAI` folder, or a value is empty |
| Checker: "table … exists" FAIL | Step 2 hasn't been run, or didn't finish |
| Checker: "browsers can't read" FAIL | **Stop and rerun the whole SQL file.** The tables are readable by anyone |
| "That link didn't work: Open the link in the same browser…" | The email was opened in a different browser or app. Ask for a new link and open it in the browser you used |
| The link opens Supabase's site or an error about redirect | The Redirect URLs in step 4 are missing or use `localhost` |
| "Too many sign-in emails were sent recently" | The 2-per-hour limit. Wait, or set up custom SMTP (optional, separate signup) |
| Checker can't reach the project | The project is paused after a week without use. Restore it from the dashboard |

## Later (Phase 6, at deploy time)

- Change the **Site URL** to the Render address and add it to **Redirect URLs**.
- Put the same three values in Render's environment settings, not in a file.
- For real visitors, connect a free SMTP provider so more than 2 emails an hour can be sent.
