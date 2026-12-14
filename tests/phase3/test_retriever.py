import json

from src.phase3_rag_engine.retriever import FactRetriever


def test_retrieve_context(tmp_path):
    chunks_file = tmp_path / "chunks.json"
    chunks_file.write_text(
        json.dumps(
            [
                {
                    "text": "The latest NAV of HDFC Mid Cap Fund Direct Growth is ₹218.42.",
                    "metadata": {
                        "source_url": "url1",
                        "fund_slug": "hdfc-mid-cap-fund-direct-growth",
                        "fund_name": "HDFC Mid Cap Fund Direct Growth",
                    },
                },
                {
                    "text": "The latest NAV of HDFC Large Cap Fund Direct Growth is ₹1,300.15.",
                    "metadata": {
                        "source_url": "url2",
                        "fund_slug": "hdfc-large-cap-fund-direct-growth",
                        "fund_name": "HDFC Large Cap Fund Direct Growth",
                    },
                },
            ]
        ),
        encoding="utf-8",
    )

    retriever = FactRetriever(chunks_file=str(chunks_file))
    results = retriever.retrieve_context("HDFC Mid Cap Fund NAV", top_k=2)

    assert len(results) == 1
    assert "218.42" in results[0]["text"]
    assert results[0]["metadata"]["source_url"] == "url1"
    assert results[0]["distance"] == 0.1


def test_daily_chunks_file_still_answers():
    """The scheduled refresh writes this file. The API must keep reading it."""
    retriever = FactRetriever()
    results = retriever.retrieve_context("What is the expense ratio of HDFC Mid Cap Fund?")
    assert results
    assert any("expense ratio" in item["text"].lower() for item in results)
    assert all(
        item["metadata"]["fund_slug"] == "hdfc-mid-cap-fund-direct-growth" for item in results
    )
