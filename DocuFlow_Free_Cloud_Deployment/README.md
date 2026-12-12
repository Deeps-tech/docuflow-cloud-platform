# DocuFlow — Cloud Intelligent Document Processing

A cloud-hosted document OCR and extraction app. This package is designed for **Render Free + Supabase Free**. The browser talks to a deployed API; you do not need to run the project on your laptop after deployment.

## Included
- React + Vite dashboard with registration, login, uploads, status, extracted fields, retry and delete.
- FastAPI API with JWT authentication.
- Supabase PostgreSQL for metadata and Supabase private Storage for files.
- OCR using Tesseract; PDF text extraction with OCR fallback.
- Render Blueprint for a free API web service and free static frontend.

## Free-tier architecture and limitations
- Render Free web services sleep when idle and can take around a minute to wake. This is expected.
- Supabase Free quotas and inactivity policies can change. Monitor usage in the Supabase dashboard and keep all services on Free. Do not enable paid upgrades if you require a zero-cost deployment.
- Processing runs as a FastAPI background task in the API process. This keeps the deployment to two Render services, but a service restart during processing can interrupt that job. Failed jobs can be retried from the dashboard.
- This is a portfolio/demo deployment, not a high-availability production system. Add a durable queue and dedicated worker when you have a paid or always-on hosting budget.

## Deploy — no local hosting

### 1. Create Supabase project
1. Create a Supabase project on the Free plan. Choose a nearby region if available.
2. In Project Settings → Database, copy the **URI connection string**. Use the Session pooler URI if direct IPv6 connectivity is unavailable. Replace `[YOUR-PASSWORD]` with your database password. Ensure the URI is compatible with SQLAlchemy/psycopg; Render accepts `postgresql://...` or `postgresql+psycopg://...`.
3. In Project Settings → API, copy Project URL and `service_role` key. Never put the service-role key in frontend code or commit it to GitHub.
4. Open Storage and create a **private** bucket named `documents`, with a 15 MB limit and PDF, PNG, JPEG allowed. Alternatively run `supabase/setup.sql` in SQL Editor.

### 2. Push this folder to GitHub
Create a new empty GitHub repository, extract this ZIP, then upload/push all files in the ZIP to the repository root. Do not commit secrets or `.env` files.

### 3. Deploy both services on Render
1. Sign in to Render and choose **New → Blueprint**. Connect the GitHub repository containing `render.yaml`.
2. Render will detect two services: `docuflow-api` and `docuflow-web`. Keep both on **Free**.
3. For the API service, enter these values when prompted:
   - `DATABASE_URL`: Supabase database connection URI.
   - `SUPABASE_URL`: Supabase Project URL.
   - `SUPABASE_SERVICE_ROLE_KEY`: Supabase `service_role` API key.
   - `SUPABASE_BUCKET`: `documents` (already set by the blueprint).
   - `JWT_SECRET`: generated automatically by Render.
   - `CORS_ORIGINS`: after the static site is created, set this to the exact frontend URL, e.g. `https://docuflow-web.onrender.com` (no trailing slash). Save and redeploy the API after changing it.
4. For the frontend service, set `VITE_API_URL` to the API URL, e.g. `https://docuflow-api.onrender.com` (no trailing slash). Trigger a new frontend deploy after setting it.
5. Wait for both deployments to finish. Open the frontend URL, create an account, sign in, and upload a PDF/image.

### 4. Verify
- API health: `https://YOUR-API.onrender.com/health`
- API documentation: `https://YOUR-API.onrender.com/docs`
- Frontend: `https://YOUR-FRONTEND.onrender.com`

## Important configuration notes
- `DATABASE_URL` must point to Supabase Postgres, not localhost, and must include the correct password.
- `SUPABASE_SERVICE_ROLE_KEY` is a secret. Only enter it in Render's API environment settings.
- If the frontend reports a CORS error, set `CORS_ORIGINS` to the exact deployed frontend origin and redeploy the API.
- If uploads fail, confirm that the private `documents` bucket exists and that the service-role key belongs to the same Supabase project.
- Free Render services may sleep. The first request after idle may be slow; this does not mean the app is broken.
- Do not add a credit card or choose a paid plan. If a provider requires payment verification, stop and do not proceed with that paid/verification-gated option.

## API endpoints
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/documents/upload`
- `GET /api/v1/documents`
- `GET /api/v1/documents/{id}`
- `POST /api/v1/documents/{id}/reprocess`
- `DELETE /api/v1/documents/{id}`
- `GET /health`

## Supported files
PDF, PNG and JPEG; maximum 15 MB. Scanned PDFs use Tesseract OCR (up to the first 10 pages in this starter configuration).
