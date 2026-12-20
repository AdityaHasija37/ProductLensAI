# Public, mock-only demo on Render

**Status (2026-12-20):** deployed by Aditya from his own Render account at **https://productlens-ai-demo.onrender.com/**, from commit 27ebb28 (its page files match that commit byte for byte). Claude Code then checked it on the live site; the results are in [evidence/web-interface-2026-12-20.md](evidence/web-interface-2026-12-20.md#deployed-site-checks-2026-12-20). Prepared by Claude Code at Aditya's request. Auto-deploy is off, so a later commit reaches the site only when Aditya clicks **Manual Deploy**.

## What is public
- **The landing page and workspace**, in `--public` mode:
  - mock model only: live execution cannot be turned on, and `--public --allow-live` is refused;
  - visitors' runs are not listed;
  - at most 300 stored runs, and 10 new runs per visitor address per 10 minutes.
- **Nothing secret:** no API key, no Claude Code login, no `runs/` or `out/` from this machine (both are git-ignored), and no evaluation runs. The server copies only what is in the GitHub repository.
- **What visitors type:** the names and reasons they enter at the gates are visible to anyone with that run's link. The page tells them not to enter personal information.

## Host: Render, free web service
Configured in [`render.yaml`](render.yaml), a Render Blueprint:
- `runtime: python` and `plan: free`;
- no build step (standard library only); start command `python3 -m productlens_web --public`, which binds 0.0.0.0 on `$PORT` (default 10000);
- health check `/api/config`;
- `autoDeployTrigger: 'off'`, so pushes do not redeploy it;
- Python 3.13.5.

From Render's documentation (read by a Claude subagent on 2026-12-20):
- A free web service **spins down after 15 minutes without traffic**. The next visit takes **about a minute** to wake it.
- The filesystem is ephemeral, so every run is lost on restart, redeploy or spin-down. That suits a demo.
- 750 free instance hours per month.

Render's documentation does not describe how it sets `X-Forwarded-For`. A check on the live site showed that a client can set the last entry freely, so on 27ebb28 the per-visitor limit did not hold (the 300-run cap did not depend on it). The fix reads Cloudflare's `CF-Connecting-IP` first. It reaches the site only after a manual redeploy.

## Steps (Aditya)
1. Sign in at https://render.com with your GitHub account. You type your own credentials and approve access to the `ProductLensAI` repository.
2. In the Render Dashboard, choose **New → Blueprint**.
3. Click **Connect** next to `AdityaHasija37/ProductLensAI`.
4. Name the Blueprint, keep branch `main`, review the one service it lists (`productlens-ai-demo`, free), and click **Deploy Blueprint**.
5. Wait for the deploy to show **Live**. Then copy the URL (`https://productlens-ai-demo….onrender.com`) and send it to Claude Code.

## After it went live (Claude Code)
- Check the page and API: a mock run through both gates; live refused; no runs listed.
- Add the URL to the README with "mock only, may take a minute to wake".

## Not checked
- The test suites have not run on Render's Python 3.13.5. They ran on 3.13.3 and 3.9.6 locally; the deployed site was checked by use.
- No load test.

## To take it down
In the Render Dashboard, open the service, go to **Settings**, and choose **Delete Web Service**.
