from src.api import (
    MAX_QUERY_LENGTH,
    RATE_LIMIT_REQUESTS,
    QueryRequest,
    _request_hits,
    allow_request,
)


def test_query_is_trimmed():
    payload = QueryRequest(query="  What is the NAV of HDFC Mid Cap Fund?  ")
    assert payload.query == "What is the NAV of HDFC Mid Cap Fund?"


def test_query_rejects_empty_and_overlong():
    try:
        QueryRequest(query="   ")
        assert False, "empty query should fail"
    except Exception:
        pass
    try:
        QueryRequest(query="n" * (MAX_QUERY_LENGTH + 1))
        assert False, "overlong query should fail"
    except Exception:
        pass


def test_rate_limit_blocks_burst():
    _request_hits.clear()
    ip = "203.0.113.10"
    now = 1_000_000.0
    for _ in range(RATE_LIMIT_REQUESTS):
        assert allow_request(ip, now=now) is True
    assert allow_request(ip, now=now) is False
    assert allow_request(ip, now=now + 61) is True
