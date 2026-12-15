from app.services import document_catalog


def test_catalog_is_optional_without_configuration(monkeypatch):
    monkeypatch.delenv('DATABASE_URL', raising=False)
    monkeypatch.setattr(document_catalog.psycopg, 'connect', lambda *a, **k: (_ for _ in ()).throw(AssertionError('unexpected connection')))
    assert document_catalog.upsert_document('a.pdf', 12) is False
    assert document_catalog.list_catalog() == {}
    document_catalog.sync_local_documents([{'filename': 'a.pdf', 'size_bytes': 12}])


def test_catalog_uses_bound_parameters(monkeypatch):
    commands = []
    class Connection:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def execute(self, query, params=None):
            commands.append((query, params))
    monkeypatch.setenv('DATABASE_URL', 'postgresql://example')
    monkeypatch.setattr(document_catalog.psycopg, 'connect', lambda *a, **k: Connection())
    filename = "paper'; DROP TABLE documents;--.pdf"
    assert document_catalog.upsert_document(filename, 12) is True
    assert commands[-1][1] == (filename, 12, 'upload', None)
    assert filename not in commands[-1][0]
