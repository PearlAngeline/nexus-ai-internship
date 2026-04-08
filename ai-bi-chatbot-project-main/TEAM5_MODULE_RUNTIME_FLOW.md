# Team5 Module Runtime Flow

This document explains how Team5 works end-to-end in simple words.

It covers:

- which Python files call which other files
- where Team1, Team2, Team4, and analytics_engine are integrated
- request flow from frontend to backend
- API endpoint groups
- what data is stored in memory vs files

## 1) One-Read Mental Model

Think of Team5 as the orchestrator layer.

1. Frontend sends API calls.
2. Backend validates user session.
3. Uploaded dataset is cleaned, mapped, and analyzed.
4. NLP questions are answered using Team2 + analytics_engine + fallback logic.
5. Team4 chart/insight functions generate visual payload.
6. Report generator builds markdown/html and exports PDF.
7. Report metadata is saved for history.

## 2) Main Entry Files

### 2.1 Backend process entry

- Team5_module/backend/app.py

Responsibilities:

- Create Flask app
- Load config from backend/config.py
- Configure CORS/session behavior
- Register blueprints:
  - api/auth_routes.py
  - api/analysis_routes.py
- Start cleanup worker for generated artifacts
- Expose /api/health

### 2.2 Backend API orchestration entry

- Team5_module/backend/api/analysis_routes.py

Responsibilities:

- Upload, mapping, analysis, chat, reports, exports, advanced endpoints
- Keep runtime caches for uploaded/analyzed data
- Coordinate service calls across data_processor, analytics, Team4, and report generator

## 3) Service-Level Call Flow

## 3.1 Upload and preprocessing

Triggered by:

- POST /api/analysis/upload

Calls:

1. analysis_routes.py -> DataProcessor.load_user_data()
2. DataProcessor reads tabular file and normalizes columns
3. DataProcessor builds column mapping suggestions and capability matrix
4. analysis_routes stores dataframe and metadata in user_datasets

Main file:

- Team5_module/backend/services/data_processor.py

## 3.2 Core analysis

Triggered by:

- POST /api/analysis/analyze/<file_id>
- POST /api/analysis/analyze-async/<file_id>

Calls:

1. analysis_routes.py -> \_run_analysis_pipeline()
2. real_analytics_service.py for KPI/trend/category/segment metrics
3. DataProcessor forecasting/churn methods (when columns allow)
4. team4_visualization_adapter.py for chart payload
5. Save results in user_analyses

Main files:

- Team5_module/backend/services/real_analytics_service.py
- Team5_module/backend/services/data_processor.py
- Team5_module/backend/services/team4_visualization_adapter.py

## 3.3 Team4 visualization integration

Main integration file:

- Team5_module/backend/services/team4_visualization_adapter.py

How it works:

1. Converts Team5 dataframe columns into Team4 expected schema.
2. Imports Team4 functions from:
   - Team4_module/visualization/charts.py
   - Team4_module/visualization/insights.py
3. Generates charts only when required dimensions exist.
4. Returns payload with chart paths and textual insights.

Note:

- Team5 imports Team4 visualization modules directly.
- Team4_module/app.py is the standalone Team4 Streamlit app entrypoint and is not the API bridge used by Team5 routes.

## 3.4 NLP and analytics_engine integration

Main integration file:

- Team5_module/backend/services/unified_nlp_analytics.py

How it works:

1. Imports Team2 modules:
   - Team2_module/intent_classifier.py
   - Team2_module/entity_extractor.py
   - Team2_module/query_builder.py
   - Team2_module/response_generator.py
2. Imports analytics_engine:
   - analytics_engine/core/engine.py
   - analytics_engine/insights/insight_generator.py
3. For each question:
   - Try Gemini (optional)
   - Else Team2 intent + entity pipeline
   - Else fallback keyword/dataframe response

## 3.5 Report generation and history

Triggered by:

- POST /api/analysis/generate-report/<file_id>

Calls:

1. analysis_routes.py composes payload from analysis results + chat history
2. report_generator.py writes markdown and html
3. report_generator.py exports PDF on demand
4. auth_handler.py persists report metadata to credentials_of_users.json

Main files:

- Team5_module/backend/services/report_generator.py
- Team5_module/backend/auth/auth_handler.py

## 4) Full Request Lifecycle (Frontend to PDF)

1. User opens frontend (http://127.0.0.1:3000)
2. Frontend services call backend (http://127.0.0.1:5000)
3. User signs up/logs in
4. User uploads file
5. Backend preprocesses and maps columns
6. User runs analysis
7. Backend computes KPI blocks and Team4 visualization payload
8. User asks chat questions
9. Unified NLP pipeline answers from Gemini/Team2/analytics/fallback
10. User generates report
11. Backend returns preview URL and PDF download URL
12. Report history endpoint lists saved reports

## 5) Runtime Data Stores

## 5.1 In-memory stores (reset on backend restart)

Defined in analysis_routes.py:

- user_datasets
- user_analyses
- chat_histories
- analysis_jobs

## 5.2 File-backed stores (persist across restarts)

- Team5_module/backend/credentials_of_users.json
- Team5_module/backend/recent_analyses.json
- Team5_module/backend/reports/\*
- Team5_module/backend/uploads/\*
- Team4_module/reports/\* (generated chart files)

## 6) Team5 API Endpoint Groups

Auth:

- POST /api/auth/signup
- POST /api/auth/login
- POST /api/auth/logout
- GET /api/auth/profile

Upload and mapping:

- POST /api/analysis/upload
- GET /api/analysis/profile/<file_id>
- GET /api/analysis/preview/<file_id>
- GET /api/analysis/mapping-suggestions/<file_id>
- POST /api/analysis/remap/<file_id>
- GET /api/analysis/capabilities/<file_id>

Analysis and dashboard:

- POST /api/analysis/analyze/<file_id>
- POST /api/analysis/analyze-async/<file_id>
- GET /api/analysis/jobs/<job_id>
- GET /api/analysis/dashboard-data/<file_id>
- GET /api/analysis/team4-visualization/<file_id>

Chat and NLP:

- POST /api/analysis/chat/<file_id>
- GET /api/analysis/predefined-questions
- GET /api/analysis/suggested-questions/<file_id>
- GET /api/analysis/insights/<file_id>
- GET /api/analysis/full-report/<file_id>
- GET /api/analysis/nlp-status

Report and export:

- POST /api/analysis/generate-report/<file_id>
- GET /api/analysis/report-preview/<report_id>
- GET /api/analysis/report-download/<report_id>/<format>
- GET /api/analysis/reports
- GET /api/analysis/export/<file_id>/<format>
- GET /api/analysis/export-status/<file_id>/<export_id>

Advanced analytics:

- /cohort-analysis, /geographic-analysis, /timeseries-analysis
- /churn-prediction, /sales-forecast, /product-affinity
- /clv and clv subroutes
- /repeat-purchase and subroutes
- /health-score and subroutes
- /anomalies, /product-performance, /promotional-impact

## 7) Frontend File Calls (Simple Mapping)

Frontend API layer files:

- frontend/js/services/AuthService.js -> auth endpoints
- frontend/js/services/DataService.js -> upload/mapping endpoints
- frontend/js/services/AnalyticsService.js -> analyze/dashboard/team4 endpoints
- frontend/js/services/ReportService.js -> chat/report endpoints

Base API client:

- frontend/js/core/ApiClient.js

Route wiring:

- frontend/js/app.js

## 8) What To Change On Another Computer

1. Team5_module/backend/.env
   - API keys, host, port, CORS origins
2. Team5_module/frontend/js/core/ApiClient.js
   - backend port if changed from 5000
3. analytics_engine/utils/data_loader.py
   - confirms Team1 processed dataset path behavior from working directory
4. Team4_module/.env
   - OAuth values if running Team4 app.py

## 9) Recommended Run Order

From ai-bi-chatbot-project-main:

1. Start backend

```powershell
cd Team5_module/backend
python -m pip install -r requirements.txt
python app.py
run me:cd "c:\Users\Tejas\Desktop\team9\ai-bi-chatbot-project-main\Team5_module\backend"
python.exe -m pip install -r requirements.txt
$env:FLASK_ENV="development"
$env:FLASK_DEBUG="true"
$env:SERVER_PORT="5000"
python.exe app.py
```

2. Run backend signoff

```powershell
cd Team5_module/backend/scripts
python e2e_final.py
```

3. Start frontend

```powershell
cd Team5_module/frontend
python -m http.server 3000
run me:cd "c:\Users\Tejas\Desktop\team9\ai-bi-chatbot-project-main\Team5_module\frontend"
python.exe -m http.server 3001
```

4. Open UI

- http://127.0.0.1:3000
