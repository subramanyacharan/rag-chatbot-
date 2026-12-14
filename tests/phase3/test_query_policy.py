from src.phase3_rag_engine.query_policy import (
    classify_query,
    can_show_source,
    filter_metrics_for_query,
    is_off_topic,
    needs_fund_specification,
)


def test_greeting():
    assert is_off_topic("hello") is False
    assert classify_query("hello")["kind"] == "greeting"
    assert classify_query("hi'")["kind"] == "greeting"
    assert classify_query("hi'")["show_source"] is False


def test_greeting_does_not_load_retriever():
    from src.phase3_rag_engine.generator import RAGGenerator

    generator = RAGGenerator(retriever=None)
    generator._retriever = None
    result = generator.generate_structured_response("hi'")
    assert result["status"] == "success"
    assert "Hello" in result["answer"]
    assert result["show_source"] is False
    assert generator._retriever is None


def test_needs_fund_without_name():
    assert needs_fund_specification("what is the expense ratio?") is True
    assert classify_query("what is the expense ratio?")["kind"] == "needs_fund"


def test_fund_specific_query():
    policy = classify_query("HDFC Mid Cap Fund NAV")
    assert policy["kind"] == "fund_specific"
    assert policy["fund_slug"] == "hdfc-mid-cap-fund-direct-growth"
    assert policy["show_source"] is True


def test_filter_metrics_only_asked():
    metrics = {
        "Expense Ratio": "0.75%",
        "NAV": "100",
        "Exit Load": "1%",
    }
    filtered = filter_metrics_for_query("What is the NAV of HDFC Mid Cap?", metrics)
    assert "NAV" in filtered
    assert "Expense Ratio" not in filtered


def test_can_show_source_requires_fund_in_query():
    chunks = [
        {
            "text": "NAV is 100",
            "metadata": {"fund_slug": "hdfc-equity-fund-direct-growth"},
            "distance": 0.3,
        }
    ]
    assert can_show_source("what is nav?", chunks, "The NAV is 100.", "success") is False
