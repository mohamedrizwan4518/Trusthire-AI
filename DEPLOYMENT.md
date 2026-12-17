# TrustHire AI — Public Cloud Hosting Guide (24/7 Free Tier)

This guide deploys **TrustHire AI** permanently to the public internet using **Render** (FastAPI Backend + PostgreSQL) and **Vercel** (React + TypeScript Frontend), using the blueprint files already included in this repository ([render.yaml](./render.yaml) and [frontend/vercel.json](./frontend/vercel.json)).

---

## Option A — Permanent Free Public Hosting (Render + Vercel)

### Step 1: Deploy Backend on Render
1. Sign in to [https://dashboard.render.com](https://dashboard.render.com) with your GitHub account.
2. Click **New +** &rarr; **Blueprint**.
3. Select your repository: **`mohamedrizwan4518/Trusthire-AI`**.
4. Render automatically reads [render.yaml](./render.yaml), provisions the free **PostgreSQL** database (`trusthire-ai-db`), installs [requirements-cloud.txt](./requirements-cloud.txt), and deploys `trusthire-ai-api`.
5. Once live, copy your backend URL (e.g., `https://trusthire-ai-api.onrender.com`) and verify `https://trusthire-ai-api.onrender.com/health` returns `{"status":"ok",...}`.

> **Note:** On Render's 512 MB free tier, [requirements-cloud.txt](./requirements-cloud.txt) uses TrustHire AI's fast deterministic TF-IDF/n-gram semantic fallback so memory stays safely under 512 MB. On a 2 GB+ server/Docker host, use `requirements.txt` for full `all-MiniLM-L6-v2` + `RapidOCR` + `spaCy`.

### Step 2: Deploy Frontend on Vercel
1. Sign in to [https://vercel.com](https://vercel.com) with your GitHub account.
2. Click **Add New...** &rarr; **Project** and import **`mohamedrizwan4518/Trusthire-AI`**.
3. Set **Root Directory** to `frontend`.
4. Add an **Environment Variable**:
   - **Name:** `VITE_API_URL`
   - **Value:** `https://trusthire-ai-api.onrender.com` *(your exact Render URL from Step 1, no trailing slash)*
5. Click **Deploy**. Vercel reads [frontend/vercel.json](./frontend/vercel.json) and publishes your permanent `https://*.vercel.app` URL!
6. *(Optional)* In Render &rarr; `trusthire-ai-api` &rarr; **Environment**, add your exact Vercel URL to `CORS_ORIGINS` (though `*.vercel.app` is already allowed via `allow_origin_regex`).

---

## Option B — Instant Temporary Public Link (From Your PC)
When running locally on ports `8010` (backend) and `5175` (frontend), run:
```powershell
cloudflared tunnel --url http://127.0.0.1:5175
```
This creates an instant HTTPS `https://*.trycloudflare.com` link while your PC stays running.
