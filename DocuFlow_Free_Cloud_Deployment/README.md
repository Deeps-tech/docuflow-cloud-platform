# DocuFlow – Cloud-Native Intelligent Document Processing Platform

A cloud-hosted document processing platform that enables users to securely upload PDF documents, automatically extract text using OCR, and manage processed documents through a web dashboard.

**Live Application:** https://docuflow-web-zoki.onrender.com  
**Backend API:** https://docuflow-api-mty0.onrender.com  
**API Documentation:** https://docuflow-api-mty0.onrender.com/docs

---

## Overview

DocuFlow is a full-stack cloud-native application designed to simplify document processing and information extraction.

Users can create accounts, upload PDF documents, store them securely in cloud storage, and retrieve extracted text through an interactive dashboard.

The backend processes uploaded documents using Python-based document processing and OCR libraries. Extracted content and document metadata are stored in a PostgreSQL database, while original files are maintained in Supabase Storage.

## Key Features

- **User Authentication:** Secure user registration and login using JWT-based authentication.
- **PDF Upload:** Upload PDF documents through the web interface.
- **Cloud Storage:** Store original documents in Supabase Storage.
- **OCR Processing:** Extract text from scanned documents using Tesseract OCR.
- **PDF Text Extraction:** Extract text from digitally generated PDF documents.
- **Document Dashboard:** View uploaded documents and their processing statuses.
- **Document Management:** Open, inspect, retry processing, and delete documents.
- **Persistent Storage:** Store document metadata and extracted content in PostgreSQL.
- **REST API:** Backend endpoints built using FastAPI.
- **API Documentation:** Interactive API documentation through Swagger UI.
- **Monitoring:** Prometheus-compatible metrics endpoint.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, Vite, JavaScript |
| Backend | Python, FastAPI |
| Database | Supabase PostgreSQL |
| Cloud Storage | Supabase Storage |
| Authentication | JWT |
| OCR | Tesseract OCR, Pytesseract |
| PDF Processing | PyMuPDF, pdf2image, Poppler |
| Image Processing | Pillow |
| API Documentation | Swagger UI, OpenAPI |
| Containerization | Docker |
| Deployment | Render |
| Monitoring | Prometheus metrics |

## System Architecture

The application follows a frontend-backend architecture with managed cloud database and object storage services.

1. Users interact with the React frontend.
2. The frontend communicates with the FastAPI backend through REST APIs.
3. The backend authenticates users and handles document uploads.
4. Original PDF files are stored in Supabase Storage.
5. Document metadata and extracted content are stored in Supabase PostgreSQL.
6. FastAPI background tasks process uploaded documents.
7. PDF processing libraries extract digital text, while Tesseract OCR processes scanned pages.
8. Extracted results are made available through the dashboard.

## Architecture Diagram

```mermaid
flowchart TB
    U["User / Browser"]

    subgraph RENDER["Render Cloud"]
        FE["React + Vite Frontend<br/>Static Site"]
        API["FastAPI Backend<br/>REST API"]
        BG["Background Tasks<br/>Document Processing"]
        OCR["OCR & PDF Extraction<br/>Tesseract / PyMuPDF"]
    end

    subgraph SUPABASE["Supabase Cloud"]
        DB[("PostgreSQL<br/>Users & Document Metadata")]
        ST[("Supabase Storage<br/>Original PDF Files")]
    end

    U --> FE
    FE -->|"HTTPS REST API"| API
    API -->|"Authentication & Metadata"| DB
    API -->|"Upload / Retrieve PDF"| ST
    API --> BG
    BG -->|"Retrieve document"| ST
    BG --> OCR
    OCR -->|"Save extracted text & status"| DB
    FE -->|"Fetch document results"| API
```

## Document Processing Workflow

```mermaid
flowchart TD
    A["User Login"] --> B["Upload PDF"]
    B --> C["Backend Validates File"]
    C --> D["Upload Original File to Supabase Storage"]
    D --> E["Create Document Record"]
    E --> F["Start Background Processing"]
    F --> G["Extract Text from PDF"]
    G --> H{"Text Available?"}
    H -->|"Yes"| I["Save Extracted Text"]
    H -->|"No / Scanned Pages"| J["Run Tesseract OCR"]
    J --> I
    I --> K["Update Processing Status"]
    K --> L["Display Results in Dashboard"]
```

## Deployment Architecture

The project is deployed using free-tier cloud services.

| Component | Hosting | Deployment |
|---|---|---|
| Frontend | Render Static Site | Live |
| Backend | Render Web Service | Live |
| PostgreSQL | Supabase | Live |
| Object Storage | Supabase Storage | Live |

The frontend and backend are independently deployed. The frontend communicates with the backend using the `VITE_API_URL` environment variable.

The backend connects to Supabase using server-side environment variables.

**Note:** Render Free services may sleep after inactivity. Supabase and Render free-tier limits and availability are subject to their respective provider policies.

## Environment Variables

Configure the following variables in the respective hosting dashboards.

### Backend

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Supabase PostgreSQL connection string |
| `JWT_SECRET` | Secret used for JWT signing |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | Server-side Supabase service key |
| `SUPABASE_BUCKET` | Storage bucket name (`documents`) |
| `CORS_ORIGINS` | Allowed frontend origin |
| `MAX_UPLOAD_MB` | Maximum permitted upload size |

### Frontend

| Variable | Purpose |
|---|---|
| `VITE_API_URL` | Backend API base URL |

**Security:** Never expose `JWT_SECRET`, `SUPABASE_SERVICE_ROLE_KEY`, or database credentials in frontend code or commit them to GitHub.

## Local Development

### Prerequisites

- Python 3.12
- Node.js and npm
- Docker Desktop
- Git
- Tesseract OCR
- Poppler utilities

### 1. Clone the repository

```bash
git clone https://github.com/Deeps-tech/docuflow-cloud-platform.git
cd docuflow-cloud-platform
```

Navigate to the project directory containing the `backend` and `frontend` folders.

### 2. Backend setup

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure the backend environment variables using your local `.env` file.

Start the backend:

```bash
uvicorn app.main:app --reload
```

Backend API:

`http://localhost:8000`

Swagger documentation:

`http://localhost:8000/docs`

### 3. Frontend setup

Open another terminal:

```bash
cd frontend
npm install
```

Create a frontend environment file with:

```env
VITE_API_URL=http://localhost:8000
```

Start the frontend:

```bash
npm run dev
```

Open the local URL displayed by Vite.

### 4. Docker

The repository also includes Docker-based local development configuration. Where applicable, use the provided Docker Compose configuration to start the local supporting services.

## API Endpoints

The backend provides REST endpoints for authentication and document management.

| Endpoint | Method | Purpose |
|---|---|---|
| `/health` | GET | Backend health check |
| `/docs` | GET | Swagger API documentation |
| `/metrics` | GET | Prometheus metrics |
| `/api/v1/auth/register` | POST | Register a user |
| `/api/v1/auth/login` | POST | Authenticate a user |

Document management endpoints support uploading, listing, retrieving, reprocessing, and deleting documents.

Refer to the live Swagger documentation for the complete endpoint definitions and request schemas:

https://docuflow-api-mty0.onrender.com/docs

## Testing

The deployed application was manually tested for the following workflows:

- User registration and login
- PDF document upload
- Cloud storage upload
- PDF text extraction
- OCR processing
- Viewing extracted text
- Document persistence after page refresh
- Document reprocessing
- Document deletion

All tested core workflows completed successfully.

## Future Enhancements

- Asynchronous processing with a durable message queue.
- Dedicated scalable OCR worker services.
- Support for DOCX and additional document formats.
- Intelligent field and entity extraction.
- Multi-document batch processing.
- Advanced document search.
- Role-based access control.
- Improved processing analytics and monitoring.
- Automated unit and integration testing.

## Learning Outcomes

This project demonstrates practical experience with:

- Full-stack application development.
- REST API design and backend development.
- JWT authentication.
- Relational database integration.
- Cloud object storage.
- OCR and PDF processing.
- Docker-based development.
- Cloud deployment and environment configuration.
- Frontend-backend integration.
- Troubleshooting production deployment issues.

## Author

**Deepak Ramamoorthy**

B.Tech – Computer Science and Engineering  
Artificial Intelligence and Machine Learning

GitHub: https://github.com/Deeps-tech

---

*DocuFlow – Simplifying document processing through cloud computing and intelligent text extraction.*
