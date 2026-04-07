# Team5 Backend Runtime Flow and Technical Logic

This document explains the backend in detail from startup to report generation, including:

- Internal workflow and file-level responsibilities
- Column separation and mapping logic
- Which data columns become plot axes and why
- End-to-end flow from upload to PDF report
- Complete API endpoint listing

At a glance:

- Runtime status: validated green for local integration flow
- Architecture style: thin API routes + service-layer business logic
- Failure strategy: degrade gracefully (fallback analytics/report export fallback) rather than fail hard

## 1) Backend Structure and Core Python Files

Primary backend folder:

- Team5_module/backend

Key files used in runtime flow:

- app.py: Flask app factory, CORS, blueprint registration, health endpoint, artifact cleanup worker
- config.py: environment-driven runtime configuration
- api/auth_routes.py: signup/login/logout/profile
- api/analysis_routes.py: upload, profiling, mapping, analysis, charts, chat, report, exports, advanced analytics endpoints
- auth/auth_handler.py: user persistence and report history metadata persistence
- services/data_processor.py: dataset loading, validation, canonical mapping, capabilities, forecasting, churn pipeline
- services/real_analytics_service.py: KPI, trends, category analytics, customer segmentation and advanced customer metrics
- services/unified_nlp_analytics.py: NLP question pipeline (Gemini + Team2 + fallback)
- services/team4_visualization_adapter.py: maps Team5 data to Team4 schema, triggers insights and chart creation
- services/report_generator.py: markdown and HTML report build, PDF export (WeasyPrint then ReportLab fallback)

Why Python files are split this way:

- `api/*` modules are HTTP adapters: request validation, session checks, response shaping.
- `services/*` modules are business logic: data processing, analytics, NLP, charts, reporting.
- `auth/*` handles persistence concerns for users/report metadata.
- `app.py` owns process startup/runtime policies.

This keeps logic reusable across endpoints and makes unit/integration testing much more reliable.

Team4 chart rendering source files:

- Team4_module/visualization/charts.py
- Team4_module/visualization/insights.py

## 2) Runtime Bootstrap Flow

Startup sequence in app.py:

1. create_app() initializes Flask app
2. Loads config class from config.py
3. Applies CORS allow-list and credential policy
4. Registers blueprints:
   - /api/auth (auth_routes.py)
   - /api/analysis (analysis_routes.py)
5. Calls initialize_services() from analysis_routes.py:
   - DataProcessor initialized with models path and mapper threshold
   - ChatbotService initialized
   - Unified NLP service initialized
   - Team4 visualization adapter initialized
6. Resolves runtime startup flags from environment:
   - FLASK_ENV
   - FLASK_DEBUG
   - FLASK_USE_RELOADER
   - SERVER_HOST
   - SERVER_PORT
7. Picks a free port starting from SERVER_PORT (auto-fallback if requested port is already in use)
8. Starts artifact cleanup worker (background thread)
9. Exposes /api/health

Startup resilience behavior:

- `FLASK_USE_RELOADER` can be disabled (recommended on Windows) to avoid dev-reloader instability.
- If `SERVER_PORT` is occupied, backend automatically chooses the next free port and prints it.

Important runtime config values in config.py:

- SECRET_KEY
- PERMANENT_SESSION_LIFETIME
- MODELS_PATH
- GEMINI_API_KEY
- GOOGLE_API_KEY (accepted alias for Gemini key)
- COLUMN_MAPPER_CONFIDENCE_THRESHOLD
- CORS_ALLOWED_ORIGINS
- CORS_SUPPORTS_CREDENTIALS
- ALLOW_DEMO_USER_FALLBACK
- CLEANUP_ENABLED / CLEANUP_MAX_AGE_HOURS / CLEANUP_INTERVAL_MINUTES

Important startup values in backend/.env:

- FLASK_ENV
- FLASK_DEBUG
- FLASK_USE_RELOADER (recommended false on Windows)
- SERVER_HOST
- SERVER_PORT

## 3) Auth and Session Logic

Auth is session-cookie based.

Auth routes in api/auth_routes.py:

- POST /api/auth/signup
- POST /api/auth/login
- POST /api/auth/logout
- GET /api/auth/profile

User storage is file-based (auth/auth_handler.py):

- credentials_of_users.json contains users and report history metadata
- Passwords are SHA256 hashed

Analysis auth guard:

- api/analysis_routes.py uses @analysis_bp.before_request
- All /api/analysis endpoints require authenticated session
- Exceptions:
  - GET /api/analysis/predefined-questions
  - GET /api/analysis/nlp-status
- Optional demo fallback only if ALLOW_DEMO_USER_FALLBACK=true

## 4) Dataset Ingestion and Column Separation Logic

Main ingestion entry:

- POST /api/analysis/upload

Core logic in services/data_processor.py (load_user_data):

1. Read tabular file with format-specific fallback:
   - csv/xlsx/xls/json/parquet
   - CSV encoding fallback order: auto, utf-8, utf-8-sig, latin-1, cp1252
2. Sanitize dataframe:
   - Normalize noisy header tokens like blank
   - Normalize text placeholders to null values
3. Build data health snapshot:
   - Missing counts and percentages
   - Duplicate row stats
   - Type groups (text, number, date)
4. Auto-map columns to canonical schema
5. Validate canonical requirements
6. Return either:
   - full_analytics mode, or
   - exploratory_only mode with mapping suggestions

### 4.1 Canonical schema used by backend

Canonical roles used by analytics routes:

- Date
- Total Amount
- Customer ID
- Product Category
- Optional helper roles: Gender, Age, Country, Region

### 4.2 How columns are split and classified

The backend separates columns by inferred type and semantic role:

- Type inference:
  - datetime parse rate
  - numeric parse rate
  - fallback to text
- Semantic role mapping:
  - alias matching
  - normalized-name similarity
  - parseability signals (date/numeric)
  - uniqueness heuristics for Customer ID
  - anti-noise guards (for example transactional ID fields not mapped as Customer ID when confidence is weak)

Relevant DataProcessor methods:

- \_sanitize_dataframe
- \_infer_column_type
- build_data_health_snapshot
- \_build_column_aliases
- \_model_map_columns
- \_auto_map_columns
- suggest_mapping_candidates
- apply_manual_mapping

### 4.3 Capability matrix and analysis plan generation

After mapping, backend computes what can run:

- \_get_dataset_capabilities checks required canonical columns per feature
- build_analysis_plan returns missing columns and enabled/disabled state per capability

Example capability dependencies:

- trends requires Date + Total Amount
- segmentation requires Customer ID + Total Amount
- top_categories requires Product Category + Total Amount
- forecast requires Date + Total Amount
- churn_prediction requires Customer ID + Date + Total Amount plus extra signal columns

## 5) Analysis Pipeline Logic

Main sync execution path:

- POST /api/analysis/analyze/<file_id>

Async path:

- POST /api/analysis/analyze-async/<file_id>
- GET /api/analysis/jobs/<job_id>

Shared internal pipeline function:

- \_run_analysis_pipeline in api/analysis_routes.py

Pipeline stages:

1. Fetch uploaded dataset from in-memory user_datasets
2. Read capabilities + analysis plan
3. Run KPI block (real_analytics_service.get_real_kpis)
4. Normalize stable business snapshot fields:
   - total_revenue
   - average_order_value
   - unique_customers
   - total_orders
5. Run trends block (get_revenue_trends)
6. Run top categories block (get_top_categories)
7. Run segmentation block (get_customer_segments)
8. Run forecasting block (data_processor.apply_forecasting)
9. Run churn block (data_processor.apply_churn_prediction)
10. Attach Team4 visualization payload
11. Persist recent analysis summary
12. Set chatbot and unified NLP context

Data lifecycle stores in analysis_routes.py:

- user_datasets: uploaded + mapped dataframe context
- user_analyses: computed analysis results
- chat_histories: Q/A conversation history per user/file

Important note:

- These stores are in-memory and reset on process restart.

Operational implication:

- API calls are stateful per running process session; upload/analyze must happen before chat/report/export for the same `file_id`.

## 6) Plot Generation: Axis and Label Mapping

Charts are generated via Team4 adapter + Team4 chart functions.

### 6.1 Team5 -> Team4 schema mapping (services/team4_visualization_adapter.py)

Adapter method \_to_team4_frame transforms incoming dataframe to this Team4 schema:

- orderdate: parsed from Date-like source column
- sales: numeric from amount/revenue source
- country: from country/region/location-like source
- productline: from product/category-like source
- customername: from customer-id/name-like source
- dealsize: existing dealsize column or derived buckets from sales quantiles

If date or sales cannot be resolved, chart generation is disabled for that dataset.

### 6.2 Exact chart axis usage (Team4_module/visualization/charts.py)

1. monthly_revenue_chart
   - Input columns: orderdate, sales
   - Grouping: group by orderdate month period
   - X-axis label: Month
   - Y-axis label: Revenue
   - Output file: 1_monthly_revenue.png

2. country_revenue_chart
   - Input columns: country, sales
   - Grouping: group by country, sum sales
   - X-axis label: Country
   - Y-axis label: Revenue
   - Output file: 2_country_revenue.png

3. product_revenue_chart
   - Input columns: productline, sales
   - Grouping: group by productline, sum sales
   - X-axis label: Product Line
   - Y-axis label: Revenue
   - Output file: 3_product_revenue.png

4. top_customers_chart
   - Input columns: customername, sales
   - Grouping: group by customername, sum sales
   - Top N: 10 customers by revenue
   - X-axis label: Customer Name
   - Y-axis label: Revenue
   - Output file: 4_top_customers.png

Chart generation conditions in adapter:

- monthly_revenue always attempted if orderdate + sales exist
- country chart only when country has enough valid groups
- product chart only when productline has enough valid groups
- top customer chart only when customername has enough valid groups

Why chart count can vary (for example 3 vs 4):

- Missing or non-groupable geography dimension (`Country/Region`) skips country chart.
- This is expected behavior and protects report generation from hard failures.

## 7) NLP and Q/A Workflow

Main endpoint:

- POST /api/analysis/chat/<file_id>

Service used:

- services/unified_nlp_analytics.py (UnifiedNLPAnalytics)

Gemini key resolution order:

1. GEMINI_API_KEY
2. GOOGLE_API_KEY

Question processing order:

1. Optional Gemini API answer attempt
2. Team2 intent classification + entity extraction + query building + analytics engine process
3. Keyword/dataframe fallback analysis if above steps are unavailable

Fallback behavior highlights:

- Dataframe fallback now uses token-boundary phrase checks to prevent substring collisions.
- Recommendation-style prompts (for example focus, recommendation, strategy, growth, improve, boost) map to revenue growth guidance.
- Identity prompts (for example "what is my name") return a safe capability response rather than misclassifying as missing-value query.
- If Gemini fails (key/model/network), response still returns via fallback pipeline and source metadata indicates fallback path.

Result quality policy:

- Fallback is designed to return concrete data-driven answers where possible (trend, geography/proxy, demographics, growth recommendations, executive summary), not generic placeholders.

Every chat question/answer pair is persisted in chat_histories and later consumed by report generation.

## 8) Report Generation Flow (From Analysis to PDF)

Main endpoint:

- POST /api/analysis/generate-report/<file_id>

Process:

1. Verify analysis exists for file_id
2. Build report payload via \_build_report_payload
   - inject dataset_summary
   - normalize business_snapshot
   - backfill date_range from Date column if missing
3. Collect chat history for Q/A section
4. Generate report files:
   - Markdown via report_generator.generate_md_report
   - HTML via report_generator.generate_html_report
5. Save report files in backend/reports via report_generator.save_report
6. Persist report metadata to user record via auth_handler.add_report_to_user
7. Return:
   - report_id
   - preview_url
   - download_pdf_url

Preview and export endpoints:

- GET /api/analysis/report-preview/<report_id>
- GET /api/analysis/export/<file_id>/pdf
- GET /api/analysis/reports

PDF logic in services/report_generator.py:

- export_to_pdf chooses primary/fallback renderer
- WeasyPrint is attempted first when available
- ReportLab fallback always available path when WeasyPrint dependencies are missing
- Fallback PDF explicitly embeds charts and tables

Export policy:

- Report download endpoint is PDF-only
- non-pdf formats return HTTP 400

## 9) Persistence and Artifact Lifecycle

Persistent files:

- backend/credentials_of_users.json: users and report history metadata
- backend/recent_analyses.json: recent analysis summaries by user
- backend/reports/\*: md/html/pdf report artifacts
- Team4_module/reports/\*: generated chart images

In-memory runtime stores (reset on restart):

- user_datasets
- user_analyses
- chat_histories
- analysis_jobs

Artifact cleanup worker:

- Removes old artifacts from backend/reports and Team4_module/reports based on configured age and interval.

## 10) Full End-to-End Workflow Summary

1. Client authenticates (signup/login)
2. Client uploads file
3. Backend reads file, sanitizes, maps columns, computes data health and capabilities
4. Client can inspect profile/preview/mapping suggestions
5. Client triggers analysis (sync or async)
6. Backend computes KPIs, trends, categories, segments, forecast, churn, Team4 visuals
7. Client asks chat questions over analyzed data
8. Client requests report generation
9. Backend composes dataset summary + business snapshot + detailed analysis + Q/A + charts
10. Client previews report HTML and downloads PDF
11. Client lists historical reports via report history endpoint

One-read integration mental model:

- Upload establishes data context.
- Analyze materializes computed context.
- Chat and report consume the same computed context.
- Visualization and report are synchronized outputs from that context.
- Export is the final presentation layer (HTML preview + PDF download).

## 11) Complete API Endpoint Listing

Endpoint ownership map:

- `api/auth_routes.py`: `/api/auth/*`
- `api/analysis_routes.py`: `/api/analysis/*`
- `services/*` are invoked by `analysis_routes.py` based on endpoint type.

Base system:

- GET /api/health

Auth endpoints:

- POST /api/auth/signup
- POST /api/auth/login
- POST /api/auth/logout
- GET /api/auth/profile

Analysis and data preparation:

- POST /api/analysis/upload
- GET /api/analysis/profile/<file_id>
- GET /api/analysis/preview/<file_id>
- GET /api/analysis/mapping-suggestions/<file_id>
- POST /api/analysis/remap/<file_id>
- POST /api/analysis/analyze/<file_id>
- POST /api/analysis/analyze-async/<file_id>
- GET /api/analysis/jobs/<job_id>
- GET /api/analysis/recent-analyses
- GET /api/analysis/dashboard-data/<file_id>
- GET /api/analysis/team4-visualization/<file_id>

Chat, insights, and NLP:

- POST /api/analysis/chat/<file_id>
- GET /api/analysis/predefined-questions
- GET /api/analysis/suggested-questions/<file_id>
- GET /api/analysis/insights/<file_id>
- GET /api/analysis/full-report/<file_id>
- GET /api/analysis/nlp-status
- GET /api/analysis/metrics/<file_id>/<time_range>
- GET /api/analysis/capabilities/<file_id>

Advanced analytics:

- GET /api/analysis/cohort-analysis/<file_id>
- GET /api/analysis/geographic-analysis/<file_id>
- GET /api/analysis/timeseries-analysis/<file_id>
- GET /api/analysis/churn-prediction/<file_id>
- GET /api/analysis/sales-forecast/<file_id>
- GET /api/analysis/product-affinity/<file_id>

Report and export:

- POST /api/analysis/generate-report/<file_id>
- GET /api/analysis/report-preview/<report_id>
- GET /api/analysis/reports
- GET /api/analysis/export/<file_id>/<format>
- GET /api/analysis/export-status/<file_id>/<export_id>

Filtering and drilldowns:

- GET /api/analysis/filter/category/<file_id>
- GET /api/analysis/filter/segment/<file_id>
- GET /api/analysis/filter/transactions/<file_id>
- GET /api/analysis/filter/available-values/<file_id>

Customer value and health:

- GET /api/analysis/clv/<file_id>
- GET /api/analysis/clv/<file_id>/top/<int:limit>
- GET /api/analysis/clv/<file_id>/segment/<segment_name>
- GET /api/analysis/repeat-purchase/<file_id>
- GET /api/analysis/repeat-purchase/<file_id>/cohort
- GET /api/analysis/health-score/<file_id>
- GET /api/analysis/health-score/<file_id>/summary
- GET /api/analysis/health-score/<file_id>/status/<status_type>

Diagnostics and product analytics:

- GET /api/analysis/anomalies/<file_id>
- GET /api/analysis/product-performance/<file_id>
- GET /api/analysis/product-performance/<file_id>/category/<category>
- GET /api/analysis/promotional-impact/<file_id>

## 12) Notes for Frontend Continuation

1. Always send session credentials with requests.
2. Persist file_id after upload; it is the key for all downstream calls.
3. Use capabilities and analysis_plan to enable or disable UI modules dynamically.
4. Use report preview URL for browser rendering, and download_pdf_url for download CTA.
5. If a dataset is exploratory_only, show mapping suggestions and remap UI before advanced analytics.
