import pandas as pd

from services.unified_nlp_analytics import UnifiedNLPAnalytics


def _sample_df_with_age_and_amount():
    return pd.DataFrame(
        {
            "Customer ID": ["C1", "C2", "C3"],
            "Date": ["2024-01-01", "2024-01-08", "2024-01-15"],
            "Age": [22, 35, 41],
            "Total Amount": [100.0, 250.0, 150.0],
        }
    )


def test_average_phrase_does_not_match_age_column():
    service = UnifiedNLPAnalytics(gemini_api_key="")
    service.set_context(_sample_df_with_age_and_amount(), data_summary={})

    match = service._find_best_column_match("What is the total revenue and average order value?")
    assert match != "Age"


def test_revenue_question_prefers_total_amount_metric():
    service = UnifiedNLPAnalytics(gemini_api_key="")
    service.set_context(_sample_df_with_age_and_amount(), data_summary={})

    answer = service._answer_with_dataframe_ops("What is the total revenue and average order value?")
    assert answer is not None
    assert "Total Amount" in answer
    assert "Age" not in answer
