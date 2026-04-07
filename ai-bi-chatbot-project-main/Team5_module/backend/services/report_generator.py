import os
import json
from datetime import datetime
from typing import Dict, Any, List
import base64
import re
from html import unescape
from io import BytesIO
import pandas as pd
import io
import contextlib

# Lazy-loaded to avoid startup warning noise when native libs are missing.
HTML = None
CSS = None
WEASYPRINT_AVAILABLE = None
import traceback

class ReportGenerator:
    """Generate executive PDF reports"""
    
    def __init__(self):
        self.report_data = {}

    def _get_team4_report_dir(self) -> str:
        return os.path.normpath(
            os.path.join(os.path.dirname(__file__), '..', '..', '..', 'Team4_module', 'reports')
        )

    def _get_chart_entries(self) -> List[Dict[str, str]]:
        """Return chart entries from current analysis payload, fallback to known Team4 files."""
        payload_entries = []
        team4_payload = self.report_data.get('team4_visualization', {}) if isinstance(self.report_data, dict) else {}
        payload_charts = team4_payload.get('charts', []) if isinstance(team4_payload, dict) else []

        for chart in payload_charts:
            if not isinstance(chart, dict):
                continue

            path = chart.get('path')
            if not path:
                continue

            if not os.path.isabs(path):
                path = os.path.join(self._get_team4_report_dir(), path)

            if os.path.exists(path):
                title = chart.get('title') or chart.get('name', 'Chart').replace('_', ' ').title()
                payload_entries.append({'title': title, 'path': path})

        if payload_entries:
            return payload_entries

        # Legacy fallback for older analysis payloads.
        report_dir = self._get_team4_report_dir()
        known = [
            ('1_monthly_revenue.png', 'Monthly Revenue Trend'),
            ('2_country_revenue.png', 'Country-wise Revenue'),
            ('3_product_revenue.png', 'Product-wise Revenue'),
            ('4_top_customers.png', 'Top Customers by Revenue'),
        ]
        entries = []
        for fname, title in known:
            path = os.path.join(report_dir, fname)
            if os.path.exists(path):
                entries.append({'title': title, 'path': path})
        return entries

    def _image_to_data_uri(self, image_path: str) -> str:
        with open(image_path, 'rb') as f:
            encoded = base64.b64encode(f.read()).decode('utf-8')
        return f"data:image/png;base64,{encoded}"

    def _ensure_weasyprint(self) -> bool:
        """Lazily import WeasyPrint with stderr suppression."""
        global HTML, CSS, WEASYPRINT_AVAILABLE

        if WEASYPRINT_AVAILABLE is not None:
            return WEASYPRINT_AVAILABLE

        try:
            with contextlib.redirect_stderr(io.StringIO()):
                from weasyprint import HTML as _HTML, CSS as _CSS
            HTML = _HTML
            CSS = _CSS
            WEASYPRINT_AVAILABLE = True
        except Exception:
            WEASYPRINT_AVAILABLE = False

        return WEASYPRINT_AVAILABLE
    
    def set_data(self, data: Dict[str, Any]):
        """Set the analysis data for report generation"""
        self.report_data = data
    
    def generate_md_report(self, user_info: Dict[str, Any], chat_log: List[Dict] = None) -> str:
        """Generate Markdown format report"""

        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        username = user_info.get('username', 'User')

        snapshot = self.report_data.get('business_snapshot', {})
        avg_order_value = snapshot.get('average_order_value', snapshot.get('avg_order_value', 0))
        chart_entries = self._get_chart_entries()
        dataset_summary = self.report_data.get('dataset_summary', {}) if isinstance(self.report_data, dict) else {}
        mapped_columns = dataset_summary.get('mapped_columns', {})
        mapped_display = ', '.join(f"{k}: {v}" for k, v in mapped_columns.items()) if mapped_columns else 'N/A'
        capability_list = [k for k, v in dataset_summary.get('capabilities', {}).items() if v]
        capability_display = ', '.join(capability_list) if capability_list else 'N/A'

        md_content = f"""# EXECUTIVE BUSINESS ANALYSIS REPORT

**Generated**: {timestamp}  
**User**: {username}  
**Report Type**: Comprehensive Analytics & Insights

---

## 1. VISUAL ANALYSIS CHARTS

"""

        if chart_entries:
            for chart in chart_entries:
                md_content += f"- {chart['title']}: {chart['path']}\n"
        else:
            md_content += "No chart artifacts were available at report generation time.\n"

        md_content += f"""

---

## 2. DATASET SUMMARY

| Field | Value |
|------|-------|
| Dataset Name | {dataset_summary.get('dataset_name', 'N/A')} |
| Rows | {dataset_summary.get('row_count', 'N/A')} |
| Columns | {dataset_summary.get('column_count', 'N/A')} |
| Analysis Mode | {dataset_summary.get('analysis_mode', self.report_data.get('analysis_mode', 'N/A'))} |
| Enabled Capabilities | {capability_display} |
| Column Mapping | {mapped_display} |

---

## 3. BUSINESS SNAPSHOT

| Metric | Value |
|--------|-------|
| Total Revenue | ${snapshot.get('total_revenue', 0):,.2f} |
| Average Order Value | ${avg_order_value:.2f} |
| Total Orders | {snapshot.get('total_orders', 0):,} |
| Unique Customers | {snapshot.get('unique_customers', 0):,} |

**Date Range**: {snapshot.get('date_range', {}).get('start', 'N/A')} to {snapshot.get('date_range', {}).get('end', 'N/A')}

---

## 4. DETAILED ANALYSIS

"""

        segments = self.report_data.get('segments', {})
        if segments:
            md_content += "### Customer Segmentation\n\n"
            for segment_name, data in segments.items():
                avg_recency = data.get('avg_recency', 0)
                avg_frequency = data.get('avg_frequency', 0)
                avg_monetary = data.get('avg_monetary', data.get('revenue', 0))
                total_revenue = data.get('total_revenue', data.get('revenue', 0))
                md_content += (
                    f"- **{segment_name}**: {data.get('count', data.get('customers', 0))} customers, "
                    f"Avg Recency {avg_recency:.1f} days, Avg Frequency {avg_frequency:.2f}, "
                    f"Avg Monetary ${avg_monetary:.2f}, Total Revenue ${total_revenue:,.2f}\n"
                )
            md_content += "\n"

        forecast = self.report_data.get('forecast', {})
        if forecast.get('success'):
            md_content += "### Forecast\n\n"
            for item in forecast.get('forecast', [])[:12]:
                md_content += f"- Week {item['week']}: ${item['forecast']:,.2f}\n"
            md_content += "\n"

        churn = self.report_data.get('churn', {})
        if churn.get('success'):
            md_content += "### Churn and Risk\n\n"
            md_content += f"- Customers at Risk: {churn.get('at_risk_count', 0)}\n"
            md_content += f"- Revenue at Risk: ${churn.get('revenue_at_risk', 0):,.2f}\n\n"

        md_content += """
---

## 5. QUESTIONS & ANSWERS LOG

"""

        if chat_log:
            qa_entries = []
            current_q = None
            for item in chat_log[-20:]:
                role = item.get('role')
                message = item.get('message', '')
                if role == 'user':
                    current_q = message
                elif role == 'assistant' and current_q:
                    qa_entries.append((current_q, message))
                    current_q = None

            if qa_entries:
                for idx, (q, a) in enumerate(qa_entries, 1):
                    md_content += f"\n### Q{idx}: {q}\n{a}\n"
            else:
                md_content += "No paired Q&A entries were captured for this session.\n"
        else:
            md_content += "No chat history available for this report.\n"

        md_content += f"""

---

## 6. STRATEGIC RECOMMENDATIONS

1. Prioritize top-performing products/regions visible in the charts.
2. Use forecast ranges for inventory and campaign planning.
3. Run retention actions for at-risk customers.

---

**Report Generated**: {timestamp}  
**Next Review**: Recommended within 30 days
"""

        return md_content
    
    def generate_html_report(self, user_info: Dict[str, Any], chat_log: List[Dict] = None) -> str:
        """Generate HTML format report"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        username = user_info.get('username', 'User')

        chart_entries = self._get_chart_entries()
        dataset_summary = self.report_data.get('dataset_summary', {}) if isinstance(self.report_data, dict) else {}
        mapped_columns = dataset_summary.get('mapped_columns', {})
        mapped_display = ', '.join(f"{k}: {v}" for k, v in mapped_columns.items()) if mapped_columns else 'N/A'
        capability_list = [k for k, v in dataset_summary.get('capabilities', {}).items() if v]
        capability_display = ', '.join(capability_list) if capability_list else 'N/A'

        snapshot = self.report_data.get('business_snapshot', {})
        avg_order_value = snapshot.get('average_order_value', snapshot.get('avg_order_value', 0))
        date_start = snapshot.get('date_range', {}).get('start', 'N/A') if isinstance(snapshot.get('date_range', {}), dict) else 'N/A'
        date_end = snapshot.get('date_range', {}).get('end', 'N/A') if isinstance(snapshot.get('date_range', {}), dict) else 'N/A'

        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Business Analysis Report</title>
    <style>
        :root {{
            --ink: #1f2937;
            --muted: #6b7280;
            --line: #d1d5db;
            --surface: #ffffff;
            --canvas: #f8fafc;
            --accent: #0f766e;
            --soft: #f1f5f9;
        }}

        html, body {{
            margin: 0;
            padding: 0;
            background: var(--canvas);
            color: var(--ink);
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.55;
        }}

        .report-shell {{
            max-width: 980px;
            margin: 24px auto;
            background: var(--surface);
            border: 1px solid var(--line);
            border-radius: 10px;
            padding: 28px 32px;
        }}

        .report-head {{
            border-bottom: 2px solid var(--accent);
            padding-bottom: 14px;
            margin-bottom: 20px;
        }}

        .report-head h1 {{
            margin: 0;
            font-size: 2rem;
            letter-spacing: 0.2px;
        }}

        .meta-row {{
            margin-top: 8px;
            color: var(--muted);
            font-size: 0.95rem;
        }}

        .report-block {{
            margin: 20px 0;
            background: var(--soft);
            border-left: 4px solid var(--accent);
            border-radius: 8px;
            padding: 14px 16px;
        }}

        .report-block h2 {{
            margin: 0 0 10px 0;
            font-size: 1.35rem;
        }}

        .report-block h3 {{
            margin: 10px 0 8px 0;
            font-size: 1.05rem;
        }}

        .figure-frame {{
            width: 100%;
            border: 1px solid var(--line);
            border-radius: 8px;
            margin: 6px 0 16px 0;
            background: #fff;
        }}

        .kpi-grid {{
            display: grid;
            grid-template-columns: repeat(2, minmax(180px, 1fr));
            gap: 10px;
        }}

        .kpi-card {{
            border: 1px solid var(--line);
            border-radius: 8px;
            background: #fff;
            padding: 10px 12px;
        }}

        .kpi-name {{
            color: var(--muted);
            font-size: 0.85rem;
            text-transform: uppercase;
        }}

        .kpi-number {{
            margin-top: 4px;
            color: var(--accent);
            font-size: 1.35rem;
            font-weight: 700;
            text-align: left;
        }}

        .data-table {{
            width: 100%;
            border-collapse: collapse;
            background: #fff;
            border: 1px solid var(--line);
        }}

        .data-table th,
        .data-table td {{
            border-bottom: 1px solid var(--line);
            padding: 9px 10px;
            text-align: left !important;
            vertical-align: top;
        }}

        .data-table th {{
            background: #e2e8f0;
            font-weight: 600;
        }}

        .qa-card {{
            border: 1px solid var(--line);
            border-radius: 8px;
            background: #fff;
            padding: 10px;
            margin-bottom: 8px;
        }}

        .qa-user {{
            border-left: 3px solid #2563eb;
            padding-left: 8px;
            margin-bottom: 8px;
        }}

        .qa-ai {{
            border-left: 3px solid #059669;
            padding-left: 8px;
        }}

        .strategy-list {{
            margin: 0;
            padding-left: 20px;
        }}

        .strategy-list li {{
            margin-bottom: 6px;
        }}

        .report-foot {{
            margin-top: 24px;
            padding-top: 12px;
            border-top: 1px solid var(--line);
            color: var(--muted);
            font-size: 0.9rem;
        }}

        @media print {{
            body {{
                background: #fff;
            }}

            .report-shell {{
                margin: 0;
                border: none;
                border-radius: 0;
                padding: 0;
            }}
        }}
    </style>
</head>
<body>
    <main class="report-shell">
        <header class="report-head">
            <h1>Executive Business Analysis Report</h1>
            <div class="meta-row"><strong>Generated:</strong> {timestamp}</div>
            <div class="meta-row"><strong>User:</strong> {username}</div>
            <div class="meta-row"><strong>Report Type:</strong> Comprehensive Analytics and Insights</div>
        </header>

        <section class="report-block">
            <h2>1. Visual Analysis Charts</h2>
"""

        if chart_entries:
            for chart in chart_entries:
                data_uri = self._image_to_data_uri(chart['path'])
                html_content += f"""
            <h3>{chart['title']}</h3>
            <img src="{data_uri}" alt="{chart['title']}" class="figure-frame" />
"""
        else:
            html_content += """
            <p>No chart images were available at report generation time.</p>
"""

        html_content += f"""
        </section>

        <section class="report-block">
            <h2>2. Dataset Summary</h2>
            <table class="data-table">
                <tbody>
                    <tr><th>Dataset Name</th><td>{dataset_summary.get('dataset_name', 'N/A')}</td></tr>
                    <tr><th>Rows</th><td>{dataset_summary.get('row_count', 'N/A')}</td></tr>
                    <tr><th>Columns</th><td>{dataset_summary.get('column_count', 'N/A')}</td></tr>
                    <tr><th>Analysis Mode</th><td>{dataset_summary.get('analysis_mode', self.report_data.get('analysis_mode', 'N/A'))}</td></tr>
                    <tr><th>Enabled Capabilities</th><td>{capability_display}</td></tr>
                    <tr><th>Column Mapping</th><td>{mapped_display}</td></tr>
                </tbody>
            </table>
        </section>

        <section class="report-block">
            <h2>3. Business Snapshot</h2>
            <div class="kpi-grid">
                <div class="kpi-card">
                    <div class="kpi-name">Total Revenue</div>
                    <div class="kpi-number">${snapshot.get('total_revenue', 0):,.2f}</div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-name">Average Order Value</div>
                    <div class="kpi-number">${avg_order_value:.2f}</div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-name">Total Orders</div>
                    <div class="kpi-number">{snapshot.get('total_orders', 0):,}</div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-name">Unique Customers</div>
                    <div class="kpi-number">{snapshot.get('unique_customers', 0):,}</div>
                </div>
            </div>
            <p><strong>Date Range:</strong> {date_start} to {date_end}</p>
        </section>

        <section class="report-block">
            <h2>4. Detailed Analysis</h2>
"""

        segments = self.report_data.get('segments', {})
        if segments:
            html_content += """
            <h3>Customer Segmentation</h3>
            <table class="data-table">
                <thead>
                    <tr>
                        <th>Segment</th>
                        <th>Count</th>
                        <th>Avg Recency (days)</th>
                        <th>Avg Frequency</th>
                        <th>Avg Monetary</th>
                        <th>Total Revenue</th>
                    </tr>
                </thead>
                <tbody>
"""
            for segment_name, data in segments.items():
                seg_count = data.get('count', data.get('customers', 0))
                seg_avg_recency = data.get('avg_recency', 0)
                seg_avg_frequency = data.get('avg_frequency', 0)
                seg_avg_monetary = data.get('avg_monetary', data.get('revenue', 0))
                seg_total_revenue = data.get('total_revenue', data.get('revenue', 0))
                html_content += f"""
                    <tr>
                        <td>{segment_name}</td>
                        <td>{seg_count}</td>
                        <td>{seg_avg_recency:.1f}</td>
                        <td>{seg_avg_frequency:.2f}</td>
                        <td>${seg_avg_monetary:,.2f}</td>
                        <td>${seg_total_revenue:,.2f}</td>
                    </tr>
"""
            html_content += """
                </tbody>
            </table>
"""

        forecast = self.report_data.get('forecast', {})
        if isinstance(forecast, dict) and forecast.get('success'):
            html_content += """
            <h3>Forecast</h3>
            <table class="data-table">
                <thead>
                    <tr>
                        <th>Week</th>
                        <th>Forecast Value</th>
                    </tr>
                </thead>
                <tbody>
"""
            for item in forecast.get('forecast', [])[:12]:
                html_content += f"""
                    <tr>
                        <td>{item.get('week', 'N/A')}</td>
                        <td>${float(item.get('forecast', 0)):,.2f}</td>
                    </tr>
"""
            html_content += """
                </tbody>
            </table>
"""

        churn = self.report_data.get('churn', {})
        if isinstance(churn, dict) and churn.get('success'):
            html_content += f"""
            <h3>Churn and Risk</h3>
            <ul>
                <li><strong>Customers at Risk:</strong> {churn.get('at_risk_count', 0)}</li>
                <li><strong>Revenue at Risk:</strong> ${float(churn.get('revenue_at_risk', 0)):,.2f}</li>
            </ul>
"""

        if not segments and not (isinstance(forecast, dict) and forecast.get('success')) and not (isinstance(churn, dict) and churn.get('success')):
            html_content += """
            <p>No additional detailed analysis artifacts were available for this dataset.</p>
"""

        html_content += """
        </section>

        <section class="report-block">
            <h2>5. Questions and Answers Log</h2>
"""

        if chat_log:
            qa_entries = []
            current_q = None
            for item in chat_log[-20:]:
                role = item.get('role')
                message = item.get('message', '')
                if role == 'user':
                    current_q = message
                elif role == 'assistant' and current_q:
                    qa_entries.append((current_q, message))
                    current_q = None

            if qa_entries:
                for idx, (q, a) in enumerate(qa_entries, 1):
                    html_content += f"""
            <div class="qa-card">
                <div class="qa-user"><strong>Q{idx}:</strong> {q}</div>
                <div class="qa-ai"><strong>Answer:</strong> {a}</div>
            </div>
"""
            else:
                html_content += """
            <div class="qa-card">
                <div class="qa-ai"><strong>Answer:</strong> No paired Q&A entries were captured for this session.</div>
            </div>
"""
        else:
            html_content += """
            <div class="qa-card">
                <div class="qa-ai"><strong>Answer:</strong> No chat history available for this report.</div>
            </div>
"""

        html_content += """
        </section>

        <section class="report-block">
            <h2>6. Strategic Recommendations</h2>
            <ol class="strategy-list">
                <li>Prioritize top-performing products and regions highlighted in the chart section.</li>
                <li>Use forecast windows to plan inventory and campaign timing.</li>
                <li>Run targeted retention actions for high-risk customer cohorts.</li>
            </ol>
        </section>

        <footer class="report-foot">
            <p>This report was automatically generated by Nexus AI Analytics Platform.</p>
            <p>For additional analysis, upload a new dataset or ask follow-up questions in chat.</p>
        </footer>
    </main>
</body>
</html>
"""

        return html_content
    
    def save_report(self, report_content: str, filename: str, format: str = 'md') -> Dict[str, Any]:
        """Save report to file"""
        try:
            reports_dir = os.path.join(os.path.dirname(__file__), '..', 'reports')
            os.makedirs(reports_dir, exist_ok=True)
            
            if format == 'html':
                filepath = os.path.join(reports_dir, f"{filename}.html")
            else:
                filepath = os.path.join(reports_dir, f"{filename}.md")
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(report_content)
            
            return {
                'success': True,
                'filepath': filepath,
                'filename': os.path.basename(filepath)
            }
        
        except Exception as e:
            return {
                'success': False,
                'message': str(e)
            }
    
    def export_to_pdf(self, html_content: str, filename: str, user_info: Dict[str, Any] = None, chat_log: List[Dict] = None) -> Dict[str, Any]:
        """Export report to PDF using WeasyPrint, with ReportLab fallback."""
        try:
            if self._ensure_weasyprint():
                reports_dir = os.path.join(os.path.dirname(__file__), '..', 'reports')
                os.makedirs(reports_dir, exist_ok=True)

                filepath = os.path.join(reports_dir, f"{filename}.pdf")

                # Convert HTML to PDF
                HTML(string=html_content).write_pdf(filepath)

                return {
                    'success': True,
                    'filepath': filepath,
                    'filename': os.path.basename(filepath),
                    'format': 'pdf',
                    'engine': 'weasyprint'
                }

            # Native WeasyPrint libs are unavailable. Produce a real PDF via ReportLab.
            fallback = self._export_to_pdf_reportlab(html_content, filename, user_info=user_info, chat_log=chat_log)
            if fallback.get('success'):
                fallback['message'] = 'WeasyPrint native dependencies unavailable; generated PDF with ReportLab fallback.'
            return fallback
        
        except Exception as e:
            traceback.print_exc()
            return {
                'success': False,
                'message': f'PDF export error: {str(e)}'
            }

    def _html_to_plain_text(self, html_content: str) -> str:
        """Convert basic HTML content into plain text suitable for PDF paragraph rendering."""
        if not html_content:
            return ''

        # Drop non-content blocks so CSS/JS do not leak into fallback PDF text.
        text = re.sub(r'(?is)<style[^>]*>.*?</style>', ' ', html_content)
        text = re.sub(r'(?is)<script[^>]*>.*?</script>', ' ', text)

        text = re.sub(r'(?i)<br\s*/?>', '\n', text)
        text = re.sub(r'(?i)</(p|h1|h2|h3|h4|h5|h6|li|tr|table|section|div)>', '\n', text)
        text = re.sub(r'<[^>]+>', '', text)
        text = unescape(text)

        # Normalize whitespace while preserving line boundaries for readable paragraphs.
        lines = [re.sub(r'\s+', ' ', line).strip() for line in text.splitlines()]
        return '\n'.join(line for line in lines if line)

    def _get_chart_caption(self, title: str) -> str:
        """Return a short human-readable caption for a known chart title."""
        t = (title or '').lower()
        if 'monthly' in t or 'trend' in t:
            return 'Shows how revenue changes over time and highlights growth or decline periods.'
        if 'country' in t or 'region' in t:
            return 'Compares revenue contribution across geographic markets.'
        if 'product' in t or 'category' in t:
            return 'Ranks products or categories by revenue performance.'
        if 'customer' in t:
            return 'Highlights highest-value customers by total revenue.'
        return 'Visual summary generated from the latest analyzed dataset.'

    def _export_to_pdf_reportlab(self, html_content: str, filename: str, user_info: Dict[str, Any] = None, chat_log: List[Dict] = None) -> Dict[str, Any]:
        """Fallback PDF renderer that does not require system GTK dependencies."""
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, PageBreak, Table, TableStyle

            reports_dir = os.path.join(os.path.dirname(__file__), '..', 'reports')
            os.makedirs(reports_dir, exist_ok=True)
            filepath = os.path.join(reports_dir, f"{filename}.pdf")

            doc = SimpleDocTemplate(
                filepath,
                pagesize=A4,
                leftMargin=36,
                rightMargin=36,
                topMargin=36,
                bottomMargin=36,
            )

            styles = getSampleStyleSheet()
            body_style = ParagraphStyle(
                name='BodyTextWrapped',
                parent=styles['BodyText'],
                leading=13,
                spaceAfter=6,
            )
            caption_style = ParagraphStyle(
                name='ChartCaption',
                parent=styles['BodyText'],
                textColor='#4b5563',
                leading=12,
                spaceAfter=6,
            )

            story = [
                Paragraph('Executive Business Analysis Report', styles['Title']),
                Spacer(1, 10),
            ]

            username = (user_info or {}).get('username', 'User')
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            story.append(Paragraph(f'Generated: {timestamp}', body_style))
            story.append(Paragraph(f'User: {username}', body_style))
            story.append(Paragraph('Report Type: Comprehensive Analytics and Insights', body_style))
            story.append(Spacer(1, 6))

            # Section 1: enforce visual-first layout so plot integration is always explicit.
            story.append(Paragraph('1. Visual Analysis Charts', styles['Heading2']))
            story.append(Spacer(1, 6))

            chart_entries = self._get_chart_entries()
            rendered_charts = 0
            missing_charts = []

            for chart in chart_entries:
                chart_path = chart.get('path')
                chart_title = chart.get('title', 'Chart')
                safe_title = chart_title.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

                if not chart_path or not os.path.exists(chart_path):
                    missing_charts.append(safe_title)
                    continue

                try:
                    story.append(Paragraph(safe_title, styles['Heading3']))
                    story.append(Paragraph(self._get_chart_caption(chart_title), caption_style))

                    image = Image(chart_path)
                    image._restrictSize(6.8 * inch, 4.5 * inch)
                    story.append(image)
                    story.append(Spacer(1, 12))
                    rendered_charts += 1
                except Exception:
                    missing_charts.append(safe_title)

            if rendered_charts == 0:
                story.append(Paragraph(
                    'No chart images were available for embedding at PDF generation time.',
                    body_style,
                ))
                story.append(Spacer(1, 8))

            if missing_charts:
                story.append(Paragraph(
                    'Some charts could not be embedded: ' + ', '.join(missing_charts),
                    body_style,
                ))
                story.append(Spacer(1, 8))

            dataset_summary = self.report_data.get('dataset_summary', {}) if isinstance(self.report_data, dict) else {}
            capabilities = dataset_summary.get('capabilities', {}) if isinstance(dataset_summary.get('capabilities', {}), dict) else {}
            capability_display = ', '.join([k for k, v in capabilities.items() if v]) or 'N/A'
            mapped_columns = dataset_summary.get('mapped_columns', {}) if isinstance(dataset_summary.get('mapped_columns', {}), dict) else {}
            mapped_display = ', '.join(f"{k}: {v}" for k, v in mapped_columns.items()) or 'N/A'

            story.append(Paragraph('2. Dataset Summary', styles['Heading2']))
            summary_data = [
                ['Field', 'Value'],
                ['Dataset Name', str(dataset_summary.get('dataset_name', 'N/A'))],
                ['Rows', str(dataset_summary.get('row_count', 'N/A'))],
                ['Columns', str(dataset_summary.get('column_count', 'N/A'))],
                ['Analysis Mode', str(dataset_summary.get('analysis_mode', self.report_data.get('analysis_mode', 'N/A')))],
                ['Enabled Capabilities', capability_display],
                ['Column Mapping', mapped_display],
            ]
            summary_table = Table(summary_data, colWidths=[2.0 * inch, 4.7 * inch], repeatRows=1, hAlign='LEFT')
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e2e8f0')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#cbd5e1')),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('LEFTPADDING', (0, 0), (-1, -1), 6),
                ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))
            story.append(summary_table)
            story.append(Spacer(1, 10))

            snapshot = self.report_data.get('business_snapshot', {}) if isinstance(self.report_data, dict) else {}
            avg_order_value = snapshot.get('average_order_value', snapshot.get('avg_order_value', 0) or 0)
            date_range = snapshot.get('date_range', {}) if isinstance(snapshot.get('date_range', {}), dict) else {}

            story.append(Paragraph('3. Business Snapshot', styles['Heading2']))
            snapshot_data = [
                ['Metric', 'Value'],
                ['Total Revenue', f"${float(snapshot.get('total_revenue', 0) or 0):,.2f}"],
                ['Average Order Value', f"${float(avg_order_value):,.2f}"],
                ['Total Orders', f"{int(snapshot.get('total_orders', 0) or 0):,}"],
                ['Unique Customers', f"{int(snapshot.get('unique_customers', 0) or 0):,}"],
                ['Date Range', f"{date_range.get('start', 'N/A')} to {date_range.get('end', 'N/A')}"],
            ]
            snapshot_table = Table(snapshot_data, colWidths=[2.5 * inch, 4.2 * inch], repeatRows=1, hAlign='LEFT')
            snapshot_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e2e8f0')),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTNAME', (0, 1), (0, -1), 'Helvetica-Bold'),
                ('GRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#cbd5e1')),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('LEFTPADDING', (0, 0), (-1, -1), 6),
                ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ]))
            story.append(snapshot_table)
            story.append(Spacer(1, 10))

            story.append(Paragraph('4. Detailed Analysis', styles['Heading2']))

            segments = self.report_data.get('segments', {}) if isinstance(self.report_data, dict) else {}
            if isinstance(segments, dict) and segments:
                story.append(Paragraph('Customer Segmentation', styles['Heading3']))
                seg_rows = [['Segment', 'Count', 'Avg Recency', 'Avg Frequency', 'Avg Monetary', 'Total Revenue']]
                for segment_name, data in segments.items():
                    seg_rows.append([
                        str(segment_name),
                        str(int(data.get('count', data.get('customers', 0)) or 0)),
                        f"{float(data.get('avg_recency', 0) or 0):.1f}",
                        f"{float(data.get('avg_frequency', 0) or 0):.2f}",
                        f"${float(data.get('avg_monetary', data.get('revenue', 0)) or 0):,.2f}",
                        f"${float(data.get('total_revenue', data.get('revenue', 0)) or 0):,.2f}",
                    ])
                seg_table = Table(
                    seg_rows,
                    colWidths=[1.2 * inch, 0.8 * inch, 1.0 * inch, 1.0 * inch, 1.3 * inch, 1.4 * inch],
                    repeatRows=1,
                    hAlign='LEFT',
                )
                seg_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e2e8f0')),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('GRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#cbd5e1')),
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                    ('LEFTPADDING', (0, 0), (-1, -1), 5),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 5),
                    ('TOPPADDING', (0, 0), (-1, -1), 4),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ]))
                story.append(seg_table)
                story.append(Spacer(1, 8))

            forecast = self.report_data.get('forecast', {}) if isinstance(self.report_data, dict) else {}
            if isinstance(forecast, dict) and forecast.get('success'):
                story.append(Paragraph('Forecast', styles['Heading3']))
                forecast_rows = [['Week', 'Forecast Value']]
                for item in forecast.get('forecast', [])[:12]:
                    forecast_rows.append([
                        str(item.get('week', 'N/A')),
                        f"${float(item.get('forecast', 0) or 0):,.2f}",
                    ])
                forecast_table = Table(forecast_rows, colWidths=[1.4 * inch, 2.2 * inch], repeatRows=1, hAlign='LEFT')
                forecast_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e2e8f0')),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('GRID', (0, 0), (-1, -1), 0.35, colors.HexColor('#cbd5e1')),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('LEFTPADDING', (0, 0), (-1, -1), 5),
                    ('RIGHTPADDING', (0, 0), (-1, -1), 5),
                    ('TOPPADDING', (0, 0), (-1, -1), 4),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ]))
                story.append(forecast_table)
                story.append(Spacer(1, 8))

            churn = self.report_data.get('churn', {}) if isinstance(self.report_data, dict) else {}
            if isinstance(churn, dict) and churn.get('success'):
                story.append(Paragraph('Churn and Risk', styles['Heading3']))
                story.append(Paragraph(f"Customers at Risk: {int(churn.get('at_risk_count', 0) or 0)}", body_style))
                story.append(Paragraph(
                    f"Revenue at Risk: ${float(churn.get('revenue_at_risk', 0) or 0):,.2f}",
                    body_style,
                ))
                story.append(Spacer(1, 8))

            story.append(Paragraph('5. Questions and Answers Log', styles['Heading2']))
            qa_entries = []
            current_q = None
            for item in (chat_log or [])[-20:]:
                role = item.get('role')
                message = str(item.get('message', '')).strip()
                if role == 'user':
                    current_q = message
                elif role == 'assistant' and current_q:
                    qa_entries.append((current_q, message))
                    current_q = None

            if qa_entries:
                for idx, (q, a) in enumerate(qa_entries, 1):
                    safe_q = q.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                    safe_a = a.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
                    story.append(Paragraph(f"Q{idx}: {safe_q}", styles['Heading3']))
                    story.append(Paragraph(f"Answer: {safe_a}", body_style))
                    story.append(Spacer(1, 6))
            else:
                story.append(Paragraph('No paired Q&A entries were captured for this session.', body_style))

            story.append(Paragraph('6. Strategic Recommendations', styles['Heading2']))
            for idx, rec in enumerate([
                'Prioritize top-performing products and regions highlighted in the chart section.',
                'Use forecast windows to plan inventory and campaign timing.',
                'Run targeted retention actions for high-risk customer cohorts.',
            ], 1):
                story.append(Paragraph(f"{idx}. {rec}", body_style))

            story.append(Spacer(1, 8))
            story.append(Paragraph('This report was automatically generated by Nexus AI Analytics Platform.', body_style))
            story.append(Paragraph('For additional analysis, upload a new dataset or ask follow-up questions in chat.', body_style))

            doc.build(story)

            return {
                'success': True,
                'filepath': filepath,
                'filename': os.path.basename(filepath),
                'format': 'pdf',
                'engine': 'reportlab'
            }
        except Exception as e:
            traceback.print_exc()
            return {
                'success': False,
                'message': f'ReportLab PDF export error: {str(e)}'
            }
    
    def export_to_excel(self, filename: str) -> Dict[str, Any]:
        """Export analysis results to Excel multi-sheet workbook"""
        try:
            reports_dir = os.path.join(os.path.dirname(__file__), '..', 'reports')
            os.makedirs(reports_dir, exist_ok=True)
            
            filepath = os.path.join(reports_dir, f"{filename}.xlsx")
            
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                
                # Sheet 1: KPIs
                kpis = self.report_data.get('kpis', {})
                kpi_df = pd.DataFrame({
                    'Metric': ['Total Revenue', 'Average Order Value', 'Total Orders', 'Unique Customers', 'Date Range Start', 'Date Range End'],
                    'Value': [
                        kpis.get('total_revenue', 0),
                        kpis.get('average_order_value', 0),
                        kpis.get('total_orders', 0),
                        kpis.get('unique_customers', 0),
                        str(kpis.get('date_range', {}).get('start', 'N/A')),
                        str(kpis.get('date_range', {}).get('end', 'N/A'))
                    ]
                })
                kpi_df.to_excel(writer, sheet_name='KPIs', index=False)
                
                # Sheet 2: Revenue Trends
                trends = self.report_data.get('trends', [])
                if trends:
                    trends_df = pd.DataFrame(trends)
                    trends_df.to_excel(writer, sheet_name='Revenue Trends', index=False)
                
                # Sheet 3: Top Categories
                top_cats = self.report_data.get('top_categories', [])
                if top_cats:
                    cats_df = pd.DataFrame(top_cats)
                    cats_df.to_excel(writer, sheet_name='Top Categories', index=False)
                
                # Sheet 4: Customer Segments
                segments = self.report_data.get('segments', {})
                if segments:
                    segment_rows = []
                    for seg_name, seg_data in segments.items():
                        segment_rows.append({
                            'Segment': seg_name,
                            'Count': seg_data.get('count', 0),
                            'Percentage': seg_data.get('percent', 0),
                            'Revenue': seg_data.get('revenue', 0),
                            'Avg Recency': seg_data.get('avg_recency', 0),
                            'Avg Frequency': seg_data.get('avg_frequency', 0),
                            'Avg Monetary': seg_data.get('avg_monetary', 0)
                        })
                    seg_df = pd.DataFrame(segment_rows)
                    seg_df.to_excel(writer, sheet_name='Customer Segments', index=False)
                
                # Sheet 5: Forecast
                forecast = self.report_data.get('forecast', {})
                if forecast.get('success'):
                    forecast_rows = []
                    for pred in forecast.get('predictions', []):
                        forecast_rows.append({
                            'Month': pred.get('month', ''),
                            'Predicted Revenue': pred.get('predicted_revenue', 0),
                            'Confidence': pred.get('confidence', 0)
                        })
                    if forecast_rows:
                        forecast_df = pd.DataFrame(forecast_rows)
                        forecast_df.to_excel(writer, sheet_name='Forecast', index=False)
                
                # Sheet 6: Churn Prediction
                churn = self.report_data.get('churn', {})
                if churn.get('success') and churn.get('at_risk_customers'):
                    churn_rows = []
                    for customer in churn.get('at_risk_customers', []):
                        churn_rows.append({
                            'Customer ID': customer.get('customer_id', ''),
                            'Risk Score': customer.get('risk_score', 0),
                            'Days Since Purchase': customer.get('days_since_purchase', 0),
                            'Customer Value': customer.get('customer_value', 'Unknown')
                        })
                    if churn_rows:
                        churn_df = pd.DataFrame(churn_rows)
                        churn_df.to_excel(writer, sheet_name='At-Risk Customers', index=False)
                
                # Sheet 7: Report Metadata
                metadata_df = pd.DataFrame({
                    'Property': ['Report Type', 'Generated Date', 'Data Rows', 'Analysis Type'],
                    'Value': [
                        'Executive Business Analysis',
                        datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                        '≈1000',
                        'Comprehensive'
                    ]
                })
                metadata_df.to_excel(writer, sheet_name='Metadata', index=False)
            
            return {
                'success': True,
                'filepath': filepath,
                'filename': os.path.basename(filepath),
                'format': 'excel'
            }
        
        except Exception as e:
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Excel export error: {str(e)}'
            }
    
    def export_to_csv(self, filename: str) -> Dict[str, Any]:
        """Export analysis results to CSV"""
        try:
            reports_dir = os.path.join(os.path.dirname(__file__), '..', 'reports')
            os.makedirs(reports_dir, exist_ok=True)
            
            filepath = os.path.join(reports_dir, f"{filename}.csv")
            
            # Create a comprehensive CSV with KPIs and overview
            data_rows = []
            
            # Add KPIs
            data_rows.append(['BUSINESS SNAPSHOT', '', ''])
            data_rows.append(['Metric', 'Value', 'Date'])
            
            kpis = self.report_data.get('kpis', {})
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            data_rows.append(['Total Revenue', kpis.get('total_revenue', 0), timestamp])
            data_rows.append(['Average Order Value', kpis.get('average_order_value', 0), timestamp])
            data_rows.append(['Total Orders', kpis.get('total_orders', 0), timestamp])
            data_rows.append(['Unique Customers', kpis.get('unique_customers', 0), timestamp])
            
            # Add segments
            data_rows.append(['', '', ''])
            data_rows.append(['CUSTOMER SEGMENTS', '', ''])
            data_rows.append(['Segment', 'Count', 'Revenue', 'Percentage'])
            
            segments = self.report_data.get('segments', {})
            for seg_name, seg_data in segments.items():
                data_rows.append([
                    seg_name,
                    seg_data.get('count', 0),
                    seg_data.get('revenue', 0),
                    f"{seg_data.get('percent', 0):.1f}%"
                ])
            
            # Add trends summary
            data_rows.append(['', '', '', ''])
            data_rows.append(['REVENUE TRENDS', '', '', ''])
            data_rows.append(['Period', 'Revenue', 'Date', ''])
            
            trends = self.report_data.get('trends', [])
            for trend in trends[-12:]:  # Last 12 periods
                data_rows.append([
                    trend.get('period', ''),
                    trend.get('revenue', 0),
                    trend.get('date', ''),
                    ''
                ])
            
            # Write to CSV
            df = pd.DataFrame(data_rows)
            df.to_csv(filepath, index=False, header=False)
            
            return {
                'success': True,
                'filepath': filepath,
                'filename': os.path.basename(filepath),
                'format': 'csv'
            }
        
        except Exception as e:
            traceback.print_exc()
            return {
                'success': False,
                'message': f'CSV export error: {str(e)}'
            }
    
    def get_binary_export(self, export_type: str, user_info: Dict[str, Any] = None, chat_log: List[Dict] = None) -> Dict[str, Any]:
        """Get binary file data for download"""
        try:
            if export_type == 'pdf':
                # Generate HTML first
                html_report = self.generate_html_report(user_info or {'username': 'User'}, chat_log)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"analysis_report_{timestamp}"

                result = self.export_to_pdf(
                    html_report,
                    filename,
                    user_info=user_info,
                    chat_log=chat_log,
                )
                if result.get('success'):
                    with open(result['filepath'], 'rb') as f:
                        pdf_data = f.read()
                    return {
                        'success': True,
                        'data': pdf_data,
                        'filename': result.get('filename', f"{filename}.pdf"),
                        'mimetype': 'application/pdf'
                    }
                return result
            
            elif export_type == 'excel':
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"analysis_report_{timestamp}"
                result = self.export_to_excel(filename)
                
                if result['success']:
                    with open(result['filepath'], 'rb') as f:
                        excel_data = f.read()
                    return {
                        'success': True,
                        'data': excel_data,
                        'filename': result['filename'],
                        'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                    }
            
            elif export_type == 'csv':
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"analysis_report_{timestamp}"
                result = self.export_to_csv(filename)
                
                if result['success']:
                    with open(result['filepath'], 'rb') as f:
                        csv_data = f.read()
                    return {
                        'success': True,
                        'data': csv_data,
                        'filename': result['filename'],
                        'mimetype': 'text/csv'
                    }
            
            return {
                'success': False,
                'message': f'Unknown export type: {export_type}'
            }
        
        except Exception as e:
            traceback.print_exc()
            return {
                'success': False,
                'message': f'Export error: {str(e)}'
            }
