# Phase 6: switching the public URL to 2.0

**Status (2027-01-01): prepared, not deployed.**
https://productlens-ai-demo.onrender.com/ still serves the frozen academic demo from `main`, as shared with the
professor. Do this only **after the INFO 7375 grade is released** (ASSESSMENT.md, decision D4).

After the switch:
- the same URL serves 2.0;
- the academic demo keeps running inside it at `/academic/`, with its code unchanged;
- the tag and release `academic-submission-2026-12-20` stay as they are.

## What's ready (checked by Claude on 2027-01-01)

- **[`render.yaml`](../../render.yaml)**, on branch portfolio-v2:
  - same service name (so the same URL), free plan, auto-deploy off;
  - the build installs `requirements-v2.txt`, then builds the web app with `npm ci --ignore-scripts`;
  - it starts `python -m app_v2` on Render's `$PORT` and checks health at `/v2/api/health`;
  - Python 3.12.14 and Node 23.2.0, the versions every test ran on;
  - the three `SUPABASE_*` settings are declared without values.
- **A dry run of the build and start**, in a clean copy with no `.env` and no existing build:
  - the web app built, with the same output files as the local build;
  - health, the 2.0 pages, `/academic/` and the academic API all answered 200.

  It ran on macOS, not on Render's Linux machines, and used the local Python packages instead of a fresh install.
- **[`.github/workflows/keep-alive.yml`](../../.github/workflows/keep-alive.yml)** (decision D6, free for a
  public repository):
  - pings `/v2/api/health` every 14 minutes, because the free service sleeps after 15 idle minutes;
  - once a week makes one small database query, because Supabase pauses a free project after 7 days of low
    activity.

  GitHub runs scheduled workflows only from the default branch, so it starts working once portfolio-v2 is in
  `main`.
- **The real Supabase project:**
  - the setup checker passed;
  - Aditya signed in with his own email;
  - Claude ran save, edit, share, revoke and delete through the server's database code. All passed, and the
    account was left as it was (PHASE-4.md).

## Steps (Aditya; about 15 minutes)

1. **Render: add the three settings first.** Open the `productlens-ai-demo` service, then **Environment**, and add
   `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` and `SUPABASE_SECRET_KEY` with the values from your `.env`. Type
   or paste them yourself. The academic demo ignores them, so adding them early changes nothing.
2. **GitHub: merge portfolio-v2 into main.** Open a pull request from `portfolio-v2` to `main` and merge it, or
   ask Claude to open it. `main` then has the 2.0 `render.yaml`.
3. **Render: sync and deploy.**
   - The Blueprint syncs `render.yaml` when `main` changes (Render's default). Check that the Blueprint page shows
     the new build and start commands, or click **Manual sync**.
   - Then open the service and click **Manual Deploy**, then **Deploy latest commit**. The build takes a few
     minutes. Wait for **Live**.
   - Render's docs don't say whether a sync starts a deploy on its own when auto-deploy is off. Either way, the
     result is the same.
4. **Supabase: allow the public address.** Open **Authentication**, then **URL Configuration**:
   - **Site URL:** `https://productlens-ai-demo.onrender.com`;
   - **Redirect URLs:** add `https://productlens-ai-demo.onrender.com/**`. Keep the `127.0.0.1` one for local
     testing.
5. **GitHub: turn on keep-alive.** Open **Actions**, then **keep-alive**, then **Run workflow** once. Check that it
   passes.
6. **Tell Claude it's live.** Claude checks the pages, `/academic/`, the security headers and a sign-in.

## If something goes wrong

- **Roll back:** on the Render service, open **Events** (or **Deploys**), pick the last academic deploy and choose
  **Rollback**. Then the URL shows the academic demo again.
- **Build fails on Node:** set `NODE_VERSION` to a current LTS, for example 22, in the service's Environment, and
  deploy again. (23.2.0 is the tested version, but it is no longer supported by Node itself.)
- **Sign-in link opens an error:** check the step 4 addresses. Use `https://`, with no trailing slash on the Site
  URL.
- **No sign-in emails:** the built-in email sends **2 per hour for the whole project**. That's enough for a
  portfolio demo, but not for many visitors. Signing in is optional; the example works without it. For more
  emails, connect a free SMTP provider in Supabase.

## Known limits after the switch

- **Cold start:** if keep-alive is off or delayed, the first visit takes about a minute.
- **Monthly hours:** Render gives 750 free instance hours a month per workspace. One always-awake service uses
  about 744. A second free service in the same workspace would run out before the month ends.
- **Live research stays off** (no-spending rule). The public version shows the example workflow.
