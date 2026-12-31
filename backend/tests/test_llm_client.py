from app.services import llm_client


def test_query_rewrite_error_falls_back_and_logs_without_exception_details(monkeypatch, caplog):
    class Models:
        def generate_content(self, **kwargs):
            raise RuntimeError("credential-like-sensitive-value")
    class Client:
        models = Models()
    monkeypatch.setattr(llm_client, "_get_client", lambda: Client())
    assert llm_client.generate_search_query("  pytanie  ") == "pytanie"
    assert "Przeformułowanie nie powiodło" in caplog.text
    assert "credential-like-sensitive-value" not in caplog.text
