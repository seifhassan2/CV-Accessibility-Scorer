# This file defines the API routes for the backend.
# It includes a single POST route at /api/analyse that accepts a file upload,
# processes it through the file handler and scoring pipeline, and returns the results as JSON.

from flask import Blueprint, request, jsonify

from backend.api.file_handler import handle_file
from backend.pipelines.scoring_pipeline import run_pipeline

api_bp = Blueprint("api", __name__)


@api_bp.route("/api/analyse", methods=["POST"])
def analyse():
    """
    POST /api/analyse
    Expects a multipart/form-data request with a file field named "cv_file".
    Returns the full pipeline result as JSON.
    """

    # 1. Check a file field was included in the request
    if "cv_file" not in request.files:
        return jsonify({
            "error": "no_file_attached",
            "message": "Please attach a file using the field name 'cv_file'."
        }), 400

    file = request.files["cv_file"]

    # 2. Check the user actually selected a file
    if file.filename == "":
        return jsonify({
            "error": "empty_filename",
            "message": "A file field was found but no file was selected."
        }), 400

    # 3. Pass the file to file_handler to detect type and parse
    file_result = handle_file(file)

    if "error" in file_result:
        error_code = file_result["error"]

        if error_code == "legacy_doc_not_supported":
            return jsonify({
                "error": error_code,
                "message": "Legacy .doc files are not supported. Please convert to .docx and try again."
            }), 400

        if error_code == "unsupported_file_type":
            return jsonify({
                "error": error_code,
                "message": "Unsupported file type. Please upload a PDF, DOCX, or TXT file."
            }), 400

        if error_code == "parser_error":
            return jsonify({
                "error": error_code,
                "message": "The file could not be parsed. It may be corrupt or password protected.",
                "detail": file_result.get("detail", "")
            }), 400

        # Catch-all for any unexpected file_handler errors
        return jsonify({
            "error": error_code,
            "message": "An unexpected error occurred while reading the file."
        }), 500

    # 4. Pass the parsed text to the pipeline
    pipeline_result = run_pipeline(
        text=file_result["text"],
        parser_warnings=file_result["parser_warnings"]
    )

    # 5. If the pipeline couldn't process the text, return 422
    if pipeline_result.get("error") == "insufficient_text":
        return jsonify({
            "error": "insufficient_text",
            "message": "Not enough text was extracted from this file. If this is a scanned PDF, it cannot be processed."
        }), 422

    # 6. Everything worked — return the full pipeline result
    return jsonify(pipeline_result), 200