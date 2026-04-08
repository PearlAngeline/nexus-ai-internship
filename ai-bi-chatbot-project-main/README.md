# Nexus ai analytics paltform

This is the integrated multi-team business analytics project.

It combines:

- Team1 data preparation and feature engineering
- Team2 NLP intent understanding
- analytics_engine metric/query execution
- Team4 visualization generation and dashboard UI
- Team5 end-to-end backend + frontend product orchestration

## 1) Integration Status

Current integrated runtime focus is Team5.

What is actively used in this integrated flow:

1. Team1 data model output and processed dataset patterns are used as input conventions for analytics and model artifacts.
2. Team2 NLP modules are imported by Team5 for intent classification and entity extraction.
3. analytics_engine is used by Team5 NLP pipeline for structured query processing.
4. Team4 visualization functions are imported by Team5 to generate charts used in report preview and PDF.
5. Team4 app.py is available and used as the Team4 standalone dashboard entrypoint.

## 2) Repository Structure (Top Level)

```text
ai-bi-chatbot-project-main/
  analytics_engine/
  api/
  Team1_module/
  Team2_module/
  Team4_module/
  Team5_module/
  requirements.txt
```

## 3) Module-by-Module Explanation

### 3.1 Team1_module

Purpose:

- Clean raw data
- Merge datasets
- Add engineered features and KPIs
- Build processed dataset and analysis artifacts

Key scripts:

- Team1_module/scripts/data_cleaning.py
- Team1_module/scripts/data_merging.py
- Team1_module/scripts/feature_engineering.py
- Team1_module/scripts/eda_analysis.py
- Team1_module/scripts/run_pipeline.py

Typical output location:

- Team1_module/data/processed/master_dataset.csv

### 3.2 Team2_module

Purpose:

- NLP intent classification and entity extraction
- Query building and response text generation

Key files:

- Team2_module/intent_classifier.py
- Team2_module/entity_extractor.py
- Team2_module/query_builder.py
- Team2_module/response_generator.py

### 3.3 analytics_engine

Purpose:

- Structured query execution engine over business dataset
- Filtering, grouping, ranking, forecasting, and insight generation

Key files:

- analytics_engine/core/engine.py
- analytics_engine/core/query_validator.py
- analytics_engine/processors/\*
- analytics_engine/forecasting/\*
- analytics_engine/insights/insight_generator.py

### 3.4 Team4_module

Purpose:

- Chart and insight generation
- Standalone Streamlit dashboard

Key files:

- Team4_module/app.py (standalone Team4 app entry)
- Team4_module/visualization/charts.py
- Team4_module/visualization/insights.py
- Team4_module/visualization/dashboard.py

### 3.5 Team5_module (Primary Integrated Product)

Purpose:

- Full-stack product orchestration
- User auth, upload, mapping, analytics, NLP chat, report lifecycle, and PDF export

Backend location:

- Team5_module/backend

Frontend location:

- Team5_module/frontend

Team5 integration points:

1. Team2 imported in Team5_module/backend/services/unified_nlp_analytics.py
2. analytics_engine imported in Team5_module/backend/services/unified_nlp_analytics.py
3. Team4 imported in Team5_module/backend/services/team4_visualization_adapter.py
4. Team5 report system in Team5_module/backend/services/report_generator.py

## 4) Team5 API Overview

Base URL:

- http://127.0.0.1:5000

Major route groups:

1. Auth
   - /api/auth/signup, /api/auth/login, /api/auth/logout, /api/auth/profile
2. Upload and mapping
   - /api/analysis/upload, /profile/<file_id>, /preview/<file_id>, /mapping-suggestions/<file_id>, /remap/<file_id>
3. Analysis
   - /api/analysis/analyze/<file_id>, /analyze-async/<file_id>, /jobs/<job_id>, /dashboard-data/<file_id>
4. Visualization and chat
   - /api/analysis/team4-visualization/<file_id>, /chat/<file_id>, /insights/<file_id>
5. Reports
   - /api/analysis/generate-report/<file_id>, /report-preview/<report_id>, /report-download/<report_id>/<format>, /reports
6. Advanced analytics
   - cohort, geographic, timeseries, churn, forecast, affinity, CLV, repeat purchase, health score, anomalies, product performance, promotional impact

For full Team5 runtime and endpoint explanation, see:

- TEAM5_MODULE_RUNTIME_FLOW.md

## 5) How To Run Full Product (Backend + Frontend)

Run from project root: ai-bi-chatbot-project-main

### 5.1 Start Team5 backend

```powershell
cd Team5_module/backend
python -m pip install -r requirements.txt
python app.py
```

Backend URL:

- http://127.0.0.1:5000

Health:

- http://127.0.0.1:5000/api/health

### 5.2 Run backend end-to-end signoff

Keep backend running, then in another terminal:

```powershell
cd Team5_module/backend/scripts
python e2e_final.py
```

### 5.3 Start Team5 frontend

In another terminal:

```powershell
cd Team5_module/frontend
python -m http.server 3000
```

Open website:

- http://127.0.0.1:3000

### 5.4 Necessary Python Files Used When Running Only Team5

If you run this project through Team5 (recommended), these are the main Python files involved:

1. Team5_module/backend/app.py
   - Starts the Flask backend server.
2. Team5_module/backend/api/auth_routes.py
   - Handles signup, login, logout, and profile.
3. Team5_module/backend/api/analysis_routes.py
   - Main API layer for upload, analysis, chat, reports, and exports.
4. Team5_module/backend/services/data_processor.py
   - Reads uploaded data and performs mapping/preprocessing.
5. Team5_module/backend/services/real_analytics_service.py
   - KPI and analytics calculations.
6. Team5_module/backend/services/unified_nlp_analytics.py
   - Team2 NLP + analytics_engine integration.
7. Team5_module/backend/services/team4_visualization_adapter.py
   - Team4 chart and insight integration.
8. Team5_module/backend/services/report_generator.py
   - Generates markdown/html and PDF report outputs.
9. Team5_module/backend/auth/auth_handler.py
   - Stores users and report history metadata.
10. Team5_module/backend/scripts/e2e_final.py

- End-to-end backend validation script.

### 5.5 Integration File Paths You May Need To Change

In most cases, if folder structure is unchanged, no code path edits are needed.

Change these files only if your folder locations are different:

1. Team5_module/backend/.env
   - Set GEMINI_API_KEY or GOOGLE_API_KEY only if you want Gemini responses.
2. Team5_module/backend/services/unified_nlp_analytics.py
   - If your folders are moved/renamed, ensure project_root points to ai-bi-chatbot-project-main.
3. Team5_module/backend/services/team4_visualization_adapter.py
   - If Team4_module location changed, ensure team4_root points to the correct Team4 folder.
4. analytics_engine/utils/data_loader.py
   - If Team1 processed dataset path is different, update master_dataset.csv path.

## 6) Optional Module-Specific Runs

### Team4 standalone app

```powershell
cd Team4_module
streamlit run app.py
```

### Root FastAPI integration endpoint

```powershell
cd api
uvicorn main:app --reload --port 8000
```

### Team2 intent model training script

```powershell
cd Team2_module
python intent_classifier.py
```

### Team1 pipeline

```powershell
cd Team1_module/scripts
python run_pipeline.py
```

## 7) Required Changes On Another Computer (Simple Step-by-Step)

Follow these steps if someone else wants to run the project successfully.

1. Configure backend environment first
   - Open Team5_module/backend/.env
   - This file is local-only and is ignored by git (`.gitignore` already contains `.env`).
   - Set GEMINI_API_KEY (or GOOGLE_API_KEY) only if you want Gemini responses.

2. Check integration paths only if folder layout is different
   - Team5_module/backend/services/unified_nlp_analytics.py
     Ensure project_root resolves correctly to ai-bi-chatbot-project-main
   - Team5_module/backend/services/team4_visualization_adapter.py
     Ensure team4_root resolves correctly to Team4_module
   - analytics_engine/utils/data_loader.py
     Ensure master_dataset.csv path matches your Team1 processed data location

3. Optional Team4 standalone app credentials
   - If running Team4 app.py directly, configure Team4_module/.env for OAuth values

4. Quick validation after setup
   - Start backend and confirm: http://127.0.0.1:5000/api/health
   - Run Team5_module/backend/scripts/e2e_final.py
   - Start frontend and open: http://127.0.0.1:3000

## 8) Documentation Index

1. Team5 backend README: Team5_module/README.md
2. Team5 frontend README: Team5_module/frontend/README.md
3. Team5 runtime flow (detailed): TEAM5_MODULE_RUNTIME_FLOW.md
