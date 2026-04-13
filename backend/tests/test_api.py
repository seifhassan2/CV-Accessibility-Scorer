# This file contains tests for the backend API routes.
# It uses the Flask test client to send requests to the /api/analyse endpoint,
# and checks that the responses are correct for both happy paths and various error scenarios.


def post_file(client, file_tuple):
    """
    Helper that sends a POST request to /api/analyse with a file attached.
    file_tuple is (BytesIO, filename) as produced by the conftest fixtures.
    """
    data = {"cv_file": file_tuple}
    return client.post(
        "/api/analyse",
        data=data,
        content_type="multipart/form-data"
    )


# ── Happy path tests ──────────────────────────────────────────────────────────

def test_txt_upload_returns_200(client, txt_file):
    response = post_file(client, txt_file)
    assert response.status_code == 200
    body = response.get_json()
    assert "overall_score" in body
    assert body["error"] is None


def test_docx_upload_returns_200(client, docx_file):
    response = post_file(client, docx_file)
    assert response.status_code == 200
    body = response.get_json()
    assert "overall_score" in body
    assert body["error"] is None


def test_response_contains_all_expected_keys(client, txt_file):
    response = post_file(client, txt_file)
    body = response.get_json()
    assert "overall_score" in body
    assert "grade" in body
    assert "feedback" in body
    assert "detail" in body
    assert "word_count" in body


def test_response_detail_contains_all_analysers(client, txt_file):
    response = post_file(client, txt_file)
    body = response.get_json()
    detail = body["detail"]
    assert "structure" in detail
    assert "readability" in detail
    assert "jargon" in detail
    assert "bias_language" in detail
    assert "ats_signals" in detail


# ── Error path tests ──────────────────────────────────────────────────────────

def test_no_file_returns_400(client):
    response = client.post("/api/analyse", data={}, content_type="multipart/form-data")
    assert response.status_code == 400
    body = response.get_json()
    assert body["error"] == "no_file_attached"


def test_empty_filename_returns_400(client):
    data = {"cv_file": (b"", "")}
    response = client.post("/api/analyse", data=data, content_type="multipart/form-data")
    assert response.status_code == 400
    body = response.get_json()
    assert body["error"] == "empty_filename"


def test_unsupported_file_type_returns_400(client):
    import io
    data = {"cv_file": (io.BytesIO(b"fake image content"), "photo.jpg")}
    response = client.post("/api/analyse", data=data, content_type="multipart/form-data")
    assert response.status_code == 400
    body = response.get_json()
    assert body["error"] == "unsupported_file_type"


def test_legacy_doc_returns_400(client):
    import io
    data = {"cv_file": (io.BytesIO(b"fake doc content"), "old_cv.doc")}
    response = client.post("/api/analyse", data=data, content_type="multipart/form-data")
    assert response.status_code == 400
    body = response.get_json()
    assert body["error"] == "legacy_doc_not_supported"


def test_corrupt_pdf_returns_400(client, corrupt_pdf):
    response = post_file(client, corrupt_pdf)
    assert response.status_code == 400
    body = response.get_json()
    assert body["error"] == "parser_error"


def test_insufficient_text_returns_422(client, insufficient_txt):
    response = post_file(client, insufficient_txt)
    assert response.status_code == 422
    body = response.get_json()
    assert body["error"] == "insufficient_text"