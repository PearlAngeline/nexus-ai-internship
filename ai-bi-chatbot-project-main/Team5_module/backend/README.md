# Team5 Backend README

This README is the backend integration guide for Team5.

It explains:

- what changed recently
- backend architecture and folder layout
- all major API groups
- how to run backend and frontend together
- which URLs to open
- what to change on a new computer

## 1) Current Status

Backend state: validated and runnable.

Latest full backend :

- Script: backend/scripts/e2e_final.py
- Result: 15/15 checks passed
- Flow covered: health -> auth -> upload -> analyze -> Team4 charts -> chat -> report preview -> PDF -> report history

## 2) What Changed ?

Recent implemented changes include:

1. Path reliability improvements
   - Removed hardcoded absolute Team5 CSV path from backend/interactive_chatbot.py
   - Added legacy report path fallback in backend/api/analysis_routes.py so report metadata remains usable after folder renames
2. Legacy path normalization
   - Replaced stale Team5 path references from older folder names in backend/credentials_of_users.json and generated report metadata
3. Notebook path cleanup
   - Converted Team5 notebooks from absolute paths to relative paths for portability
4. End-to-end validation
   - Re-ran backend E2E  and verified complete pass

## 3) Team5 Backend Scope

Team5 backend is the orchestration layer that connects:

- Team2 NLP modules
- analytics_engine computation modules
- Team4 visualization generation
- Team5 report generation and export

Main capabilities:

1. Session auth
2. Dataset upload and profiling
3. Automatic column mapping and capability detection
4. KPI + advanced analytics
5. NLP Q/A
6. Team4 chart payload generation
7. Report generation, preview, and PDF download
8. Report history persistence

## 4) Backend Directory Map

```text
Team5_module/
  backend/
    app.py
    config.py
    requirements.txt
    .env.example
    api/
      auth_routes.py
      analysis_routes.py
    auth/
      auth_handler.py
    services/
      data_processor.py
      real_analytics_service.py
      unified_nlp_analytics.py
      team4_visualization_adapter.py
      report_generator.py
      chatbot_service.py
    scripts/
      e2e_final.py
      train_column_mapper.py
    tests/
      test_upload_matrix.py
      test_regression_modes.py
      test_chatbot_custom_questions_e2e.py
      test_report_history.py
      test_report_date_range.py
      test_async_job_load.py
      test_error_schema_all_endpoints.py
    reports/
    uploads/
    credentials_of_users.json
    recent_analyses.json
```

## 5) How To Run (Backend + Frontend)

Run these from project root: ai-bi-chatbot-project-main

### 5.1 Backend

```powershell
cd Team5_module/backend
python -m pip install -r requirements.txt
python app.py
```

Backend URL:

- http://127.0.0.1:5000

Health check:

- http://127.0.0.1:5000/api/health

### 5.2 Full Backend Signoff (recommended)

Keep backend running in one terminal, then run:

```powershell
cd Team5_module/backend/scripts
python e2e_final.py
```

### 5.3 Frontend (for full-stack usage)

In a second terminal:

```powershell
cd Team5_module/frontend
python -m http.server 3000
```

Frontend URL to open:

- http://127.0.0.1:3000

## 6) Port and URL Summary

1. Frontend UI: http://127.0.0.1:3000
2. Backend API: http://127.0.0.1:5000
3. Backend health: http://127.0.0.1:5000/api/health

If backend port changes, update frontend base URL in frontend/js/core/ApiClient.js.

## 7) API Groups (Backend)

Base path: /api

### 7.1 Auth

- POST /api/auth/signup
- POST /api/auth/login
- POST /api/auth/logout
- GET /api/auth/profile

### 7.2 Dataset and Mapping

- POST /api/analysis/upload
- GET /api/analysis/profile/<file_id>
- GET /api/analysis/preview/<file_id>
- GET /api/analysis/mapping-suggestions/<file_id>
- POST /api/analysis/remap/<file_id>
- GET /api/analysis/capabilities/<file_id>
- GET /api/analysis/recent-analyses

### 7.3 Core Analysis

- POST /api/analysis/analyze/<file_id>
- POST /api/analysis/analyze-async/<file_id>
- GET /api/analysis/jobs/<job_id>
- GET /api/analysis/dashboard-data/<file_id>
- GET /api/analysis/team4-visualization/<file_id>

### 7.4 Chat and NLP

- POST /api/analysis/chat/<file_id>
- GET /api/analysis/predefined-questions
- GET /api/analysis/suggested-questions/<file_id>
- GET /api/analysis/insights/<file_id>
- GET /api/analysis/full-report/<file_id>
- GET /api/analysis/nlp-status

### 7.5 Reports and Export

- POST /api/analysis/generate-report/<file_id>
- GET /api/analysis/report-preview/<report_id>
- GET /api/analysis/report-download/<report_id>/<format>
- GET /api/analysis/reports
- GET /api/analysis/export/<file_id>/<format>
- GET /api/analysis/export-status/<file_id>/<export_id>

### 7.6 Advanced and Filter Endpoints

- GET /api/analysis/filter/category/<file_id>
- GET /api/analysis/filter/segment/<file_id>
- GET /api/analysis/filter/transactions/<file_id>
- GET /api/analysis/filter/available-values/<file_id>
- GET /api/analysis/cohort-analysis/<file_id>
- GET /api/analysis/geographic-analysis/<file_id>
- GET /api/analysis/timeseries-analysis/<file_id>
- GET /api/analysis/churn-prediction/<file_id>
- GET /api/analysis/sales-forecast/<file_id>
- GET /api/analysis/product-affinity/<file_id>
- GET /api/analysis/clv/<file_id>
- GET /api/analysis/repeat-purchase/<file_id>
- GET /api/analysis/health-score/<file_id>
- GET /api/analysis/anomalies/<file_id>
- GET /api/analysis/product-performance/<file_id>
- GET /api/analysis/promotional-impact/<file_id>

## 8) Important Integration Notes

1. Team2 integration is inside backend/services/unified_nlp_analytics.py
2. analytics_engine integration is used by unified_nlp_analytics.py and backend/api/main flow in root api/main.py
3. Team4 integration is inside backend/services/team4_visualization_adapter.py
4. Team5 does not import Team4_module/app.py directly for APIs; it imports Team4 visualization modules for chart and insight generation

## 9) Files To Update On Another Computer

If someone clones this project on a different machine, check these first:

1. Team5_module/backend/.env
   - GEMINI_API_KEY, GOOGLE_API_KEY
   - SERVER_PORT, SERVER_HOST
   - CORS_ALLOWED_ORIGINS
2. Team5_module/backend/config.py
   - default CORS and runtime defaults if custom local ports are used
3. Team5_module/frontend/js/core/ApiClient.js
   - backend port if not 5000
4. analytics_engine/utils/data_loader.py
   - expects Team1_module/data/processed/master_dataset.csv relative to current working directory
5. Team4_module/.env (if running Team4 app.py with OAuth)
   - CLIENT_ID and CLIENT_SECRET

## 10) Related Documentation

1. Frontend guide: Team5_module/frontend/README.md
2. Project-wide guide: README.md (project root)
3. Team5 runtime flow: TEAM5_MODULE_RUNTIME_FLOW.md (project root)
