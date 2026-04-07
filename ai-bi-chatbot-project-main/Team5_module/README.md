# Team5 Backend + Frontend Handoff Guide

This document is the single handoff reference for frontend developers to continue integration with Team5 backend APIs.

## 1. Project Summary

This backend provides an end-to-end analytics workflow:

1. User authentication (session-based)
2. Dataset upload and schema mapping
3. KPI and advanced analytics generation
4. NLP chat over computed analytics
5. Report generation (HTML preview + PDF download)
6. Visualization payload integration from Team4 charts

The latest validated flow supports:

- Plots with labels in report preview and PDF
- Summary + business snapshot + date range in reports
- Chat Q and A inclusion in report content
- Report history endpoint for frontend listing
- PDF-only report export policy

## 1.1 Current Backend Status (Green Signoff)

Backend is currently in a validated, production-like dev state for the internship scope.

Validated checks:

- Automated backend test suite passing (`20 passed`)
- End-to-end flow passing (upload -> analyze -> chat -> plots -> report preview -> PDF)
- Startup stability improved for Windows and repeated local runs
- Chatbot fallback upgraded to avoid generic dead-end replies
- Report generation includes summary, charts, and chat transcript sections

## 2. Quick Start (Local)

### Prerequisites

- Python 3.10+ (3.12 tested)
- Pip

### Install and run

```bash
cd Team5_module/backend
pip install -r requirements.txt
python app.py
```

Backend runs on:

- http://127.0.0.1:5000
- If port 5000 is occupied, backend automatically selects the next free port and prints it at startup.

Health check:

- GET /api/health

### Recommended stable run (without dev auto-reload)

`python app.py` now honors `.env` startup flags and is stable for long E2E checks (Windows-friendly by default).

If you want to force no reloader manually:

```bash
cd Team5_module/backend
python -c "from app import create_app; app=create_app('development'); app.run(host='127.0.0.1', port=5000, debug=False, use_reloader=False)"
```

## 3. Environment and CORS

Environment template:

- backend/.env.example

Important runtime values in backend/config.py:

- CORS_ALLOWED_ORIGINS (comma-separated)
- CORS_SUPPORTS_CREDENTIALS (default true)
- ALLOW_DEMO_USER_FALLBACK (default false)
- GEMINI_API_KEY
- GOOGLE_API_KEY (accepted alias for Gemini key)
- COLUMN_MAPPER_CONFIDENCE_THRESHOLD

Important startup values in backend/.env:

- FLASK_ENV
- FLASK_DEBUG
- FLASK_USE_RELOADER (recommended false on Windows)
- SERVER_HOST
- SERVER_PORT

Default allowed frontend origins:

- http://localhost:3000
- http://127.0.0.1:3000
- http://localhost:5173
- http://127.0.0.1:5173

## 4. Authentication Model (Frontend Critical)

Auth uses Flask session cookies.

- Call signup or login first.
- Frontend must send cookies on every API call:
  - fetch: credentials: 'include'
  - axios: withCredentials: true

Without session, analysis endpoints return:

```json
{ "success": false, "message": "Not authenticated" }
```

Public analysis endpoints (no login required):

- GET /api/analysis/predefined-questions
- GET /api/analysis/nlp-status

## 5. Directory Map (Team5 Module)

```text
Team5_module/
	README.md
	backend/
		app.py                     # Flask app factory, CORS, health endpoint
		config.py                  # Env-driven settings
		requirements.txt
		.env.example
		api/
			auth_routes.py           # /api/auth/*
			analysis_routes.py       # /api/analysis/*
		auth/
			auth_handler.py          # User persistence, report metadata persistence
		services/
			data_processor.py
			real_analytics_service.py
			unified_nlp_analytics.py
			chatbot_service.py
			report_generator.py
			team4_visualization_adapter.py
		reports/                   # Generated md/html/pdf report artifacts
		uploads/                   # Uploaded datasets
		scripts/
			e2e_final.py             # End-to-end signoff script
			train_column_mapper.py
		tests/
			test_upload_matrix.py
			test_regression_modes.py
			test_chatbot_custom_questions_e2e.py
			test_api_contract_snapshot.py
			test_report_history.py
			test_report_date_range.py
			test_async_job_load.py
			test_error_schema_all_endpoints.py
	data/
		retail_sales_dataset.csv
		train.csv
	models/
		*.pkl                      # ML and mapper artifacts
```

    ## 5.1 Why These Python Files Exist

    Core runtime files are split by responsibility so each layer remains testable and replaceable:

    - `backend/app.py`: process bootstrap, Flask app creation, CORS/session setup, startup flags, free-port fallback, cleanup worker.
    - `backend/config.py`: centralized environment and runtime settings (keys, CORS, startup, cleanup, thresholds).
    - `backend/api/auth_routes.py`: HTTP layer for authentication endpoints only.
    - `backend/api/analysis_routes.py`: HTTP orchestration layer for upload, analytics, chat, visualization, reporting, exports.
    - `backend/services/data_processor.py`: dataset ingestion, normalization, schema mapping, capability detection.
    - `backend/services/real_analytics_service.py`: KPI/trend/segment/advanced metric calculations.
    - `backend/services/unified_nlp_analytics.py`: question-answer pipeline (Gemini -> NLP -> deterministic fallback).
    - `backend/services/team4_visualization_adapter.py`: maps Team5 dataframe into Team4 chart schema and conditionally generates charts.
    - `backend/services/report_generator.py`: report composition (MD/HTML) and PDF export (WeasyPrint primary, ReportLab fallback).
    - `backend/auth/auth_handler.py`: user persistence and report-history metadata persistence.

    This separation is intentional so API handlers stay thin, business logic lives in services, and tests can validate modules independently.

## 6. Frontend Integration Flow (Recommended)

Use this exact sequence in UI:

1. Signup/Login
2. Upload dataset
3. (Optional) profile + mapping suggestions + remap
4. Analyze dataset
5. Get dashboard/team4 visualization payload
6. Chat Q and A
7. Generate report
8. Preview report
9. Download PDF
10. Load report history for report list page

## 6.1 One-Read Data Processing Flow

When a user uploads data, backend processing happens in this exact lifecycle:

1. File is parsed and normalized (encoding and type handling).
2. Columns are mapped to canonical business roles (`Date`, `Total Amount`, `Customer ID`, `Product Category`, etc.).
3. Capability matrix is computed to determine what analytics can safely run.
4. Analysis pipeline computes KPI snapshot, trends, categories, segments, forecast, and churn.
5. Team4 adapter transforms dataframe and generates only valid charts for available dimensions.
6. NLP service answers questions using Gemini first, then deterministic fallback if needed.
7. Report generator composes summary + detailed analytics + chat history + chart references.
8. Preview endpoint serves HTML; export endpoint serves PDF.

If a required dimension is missing (for example no `Country/Region`), related chart blocks are skipped intentionally instead of failing the full report.

## 7. API Endpoint Catalog

Base URL: http://127.0.0.1:5000

### 7.1 System

| Method | Endpoint    | Purpose                       |
| ------ | ----------- | ----------------------------- |
| GET    | /api/health | Backend health/version status |

### 7.2 Auth Endpoints

| Method | Endpoint          | Purpose                         |
| ------ | ----------------- | ------------------------------- |
| POST   | /api/auth/signup  | Register user and start session |
| POST   | /api/auth/login   | Login and start session         |
| POST   | /api/auth/logout  | Clear session                   |
| GET    | /api/auth/profile | Current user profile            |

Signup payload:

```json
{
  "firstName": "QA",
  "lastName": "User",
  "email": "qa@example.com",
  "password": "12345678"
}
```

### 7.3 Dataset Ingestion and Preparation

| Method | Endpoint                                    | Purpose                            |
| ------ | ------------------------------------------- | ---------------------------------- |
| POST   | /api/analysis/upload                        | Upload csv/xlsx/xls/json/parquet   |
| GET    | /api/analysis/profile/<file_id>             | Data profile and capability matrix |
| GET    | /api/analysis/preview/<file_id>?rows=10     | Dataset rows preview               |
| GET    | /api/analysis/mapping-suggestions/<file_id> | Auto mapping suggestions           |
| POST   | /api/analysis/remap/<file_id>               | Apply manual column remapping      |
| GET    | /api/analysis/capabilities/<file_id>        | Capability and analysis readiness  |
| GET    | /api/analysis/recent-analyses               | Last persisted analyses list       |

Upload returns key integration fields:

- file_id
- mode
- capabilities
- analysis_plan
- preview
- mapped_columns

### 7.4 Core Analysis

| Method | Endpoint                                    | Purpose                               |
| ------ | ------------------------------------------- | ------------------------------------- |
| POST   | /api/analysis/analyze/<file_id>             | Synchronous analytics run             |
| POST   | /api/analysis/analyze-async/<file_id>       | Queue async analytics job             |
| GET    | /api/analysis/jobs/<job_id>                 | Poll async status/results             |
| GET    | /api/analysis/dashboard-data/<file_id>      | KPI/trends/segments/dashboard payload |
| GET    | /api/analysis/team4-visualization/<file_id> | Team4 chart/insights payload          |

Analyze response includes:

- results.business_snapshot
- predefined_questions
- suggested_questions
- analysis_mode
- capabilities

### 7.5 Chat and NLP

| Method | Endpoint                                     | Purpose                            |
| ------ | -------------------------------------------- | ---------------------------------- |
| POST   | /api/analysis/chat/<file_id>                 | Ask NL question over analyzed data |
| GET    | /api/analysis/predefined-questions           | Public starter questions           |
| GET    | /api/analysis/suggested-questions/<file_id>  | Capability-aware suggestions       |
| GET    | /api/analysis/insights/<file_id>             | Auto insight extraction            |
| GET    | /api/analysis/full-report/<file_id>          | Full analytics report payload      |
| GET    | /api/analysis/nlp-status                     | NLP/analytics integration status   |
| GET    | /api/analysis/metrics/<file_id>/<time_range> | Filtered KPI summary by period     |

Chat request payload:

```json
{
  "question": "What is my revenue trend this month?",
  "use_gemini": false
}
```

Current custom-question behavior:

- If users type a free-text question directly in the interactive menu, it is treated as a custom question.
- Token-boundary matching is used in dataframe fallback to avoid substring false positives (example: "name" no longer triggers "na" missing-value logic).
- Growth and strategy phrasing (focus, recommendations, strategy, improve, increase, boost) is routed to recommendation responses.
- If use_gemini=true and Gemini fails (invalid key/model/network), chat automatically degrades to Team2/fallback analysis and still returns a valid answer.

Gemini key note:

- Provide a valid key in GEMINI_API_KEY or GOOGLE_API_KEY.
- If Gemini returns a 403 leaked-key error, rotate the API key and restart backend.

### 7.6 Report and Export

| Method | Endpoint                                          | Purpose                             |
| ------ | ------------------------------------------------- | ----------------------------------- |
| POST   | /api/analysis/generate-report/<file_id>           | Build report artifacts and metadata |
| GET    | /api/analysis/report-preview/<report_id>          | HTML preview render                 |
| GET    | /api/analysis/reports                             | Report history list for user        |
| GET    | /api/analysis/export/<file_id>/pdf                | Download report PDF                 |
| GET    | /api/analysis/export-status/<file_id>/<export_id> | Export status endpoint              |

Important report generation response fields:

- report_id
- preview_url
- download_pdf_url
- download_format (always pdf)

PDF-only policy:

- /api/analysis/export/<file_id>/csv returns 400
- Message: Invalid format: csv. Use pdf only.

### 7.7 Filtering and Drilldown

| Method | Endpoint                                                | Purpose                         |
| ------ | ------------------------------------------------------- | ------------------------------- |
| GET    | /api/analysis/filter/category/<file_id>?category=<name> | Category-scoped analytics       |
| GET    | /api/analysis/filter/segment/<file_id>?segment=<name>   | Segment-scoped analytics        |
| GET    | /api/analysis/filter/transactions/<file_id>?...         | Transaction-level filtered rows |
| GET    | /api/analysis/filter/available-values/<file_id>         | UI filter options               |

### 7.8 Advanced Analytics

| Method | Endpoint                                                                     | Purpose                   |
| ------ | ---------------------------------------------------------------------------- | ------------------------- |
| GET    | /api/analysis/cohort-analysis/<file_id>                                      | Cohort analysis           |
| GET    | /api/analysis/geographic-analysis/<file_id>                                  | Region-level analysis     |
| GET    | /api/analysis/timeseries-analysis/<file_id>?period=12                        | Time-series decomposition |
| GET    | /api/analysis/churn-prediction/<file_id>?days_threshold=90                   | Churn risk                |
| GET    | /api/analysis/sales-forecast/<file_id>?periods=30                            | Sales forecasting         |
| GET    | /api/analysis/product-affinity/<file_id>?min_support=0.02&min_confidence=0.3 | Market basket affinity    |

### 7.9 Customer Value and Health Endpoints

| Method | Endpoint                                                        | Purpose                          |
| ------ | --------------------------------------------------------------- | -------------------------------- |
| GET    | /api/analysis/clv/<file_id>                                     | Customer lifetime value          |
| GET    | /api/analysis/clv/<file_id>/top/<int:limit>                     | Top CLV customers                |
| GET    | /api/analysis/clv/<file_id>/segment/<segment_name>              | CLV by segment                   |
| GET    | /api/analysis/repeat-purchase/<file_id>                         | Repeat purchase analytics        |
| GET    | /api/analysis/repeat-purchase/<file_id>/cohort                  | Frequency cohorts                |
| GET    | /api/analysis/health-score/<file_id>                            | RFM health scoring               |
| GET    | /api/analysis/health-score/<file_id>/summary                    | Health summary                   |
| GET    | /api/analysis/health-score/<file_id>/status/<status_type>       | Customers by health status       |
| GET    | /api/analysis/anomalies/<file_id>?sensitivity=2.0               | Sales anomaly detection          |
| GET    | /api/analysis/product-performance/<file_id>                     | Product performance analytics    |
| GET    | /api/analysis/product-performance/<file_id>/category/<category> | Products by performance category |
| GET    | /api/analysis/promotional-impact/<file_id>                      | Promotion impact analysis        |

## 8. Frontend Contract Notes

1. Keep session cookies on every API call.
2. Persist file_id in client state after upload.
3. Run analyze before chat/report/export.
4. Use preview_url for report display page.
5. Use download_pdf_url for report download button.
6. Use /api/analysis/reports for report list/history UI.
7. Handle exploratory mode datasets where some advanced blocks are skipped.

## 9. Standard Error Shape

Most error responses follow:

```json
{
  "success": false,
  "message": "Human-readable reason"
}
```

## 10. Persistence and Runtime Behavior

- User credentials and report metadata are persisted in JSON files under backend.
- Uploaded datasets and in-memory analysis context are process memory structures and reset on server restart.
- Report/chart artifacts are written under backend/reports and Team4_module/reports.
- Cleanup worker removes old artifacts based on CLEANUP_MAX_AGE_HOURS.

## 11. Validation Commands

Run backend tests:

```bash
cd Team5_module/backend
pytest -q
```

Run end-to-end signoff script:

```bash
cd Team5_module/backend
python scripts/e2e_final.py
```

If the signoff script prints all PASS checks, backend integration is ready for frontend usage.
