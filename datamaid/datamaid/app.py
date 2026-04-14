"""
DataMaid - Flask Application Entry Point
=========================================
This is the main file that runs the web server.
Flask handles routing (URL → function mapping).
"""

from flask import Flask, render_template, request, send_file, jsonify
from werkzeug.exceptions import HTTPException
import os
from cleaner import clean_dataset
from describer import describe_dataset

# ── App Setup ──────────────────────────────────────────────────────────────────
app = Flask(__name__)

# Folders where uploaded and cleaned files will be stored
UPLOAD_FOLDER = "uploads"
CLEANED_FOLDER = "cleaned"

# Create folders if they don't exist yet
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(CLEANED_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["CLEANED_FOLDER"] = CLEANED_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB max file size


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """
    Home page — renders the upload form.
    render_template() looks inside the /templates folder.
    """
    return render_template("index.html")


@app.route("/clean", methods=["POST"])
def clean():
    """
    Main processing route.

    Workflow:
      1. Receive uploaded CSV from the HTML form
      2. Save it to /uploads
      3. Clean it with Pandas (cleaner.py)
      4. Generate a description report (describer.py)
      5. Save cleaned file to /cleaned
      6. Return results as JSON → frontend renders them
    """

    # ── Step 1: Validate file ──────────────────────────────────────────────────
    if "file" not in request.files:
        return jsonify({"error": "No file part in the request"}), 400

    file = request.files["file"]

    if file.filename == "" or file.filename is None:            
        return jsonify({"error": "No file selected"}), 400

    if not file.filename or not file.filename.endswith(".csv"):
        return jsonify({"error": "Only CSV files are supported"}), 400

    # ── Step 2: Save uploaded file ─────────────────────────────────────────────
    upload_path = os.path.join(app.config["UPLOAD_FOLDER"], file.filename)
    file.save(upload_path)

    # ── Step 3 & 4: Clean + describe ──────────────────────────────────────────
    try:
        cleaned_df, cleaning_log = clean_dataset(upload_path)
        description = describe_dataset(cleaned_df)
    except Exception as e:
        return jsonify({"error": f"Processing failed: {str(e)}"}), 500

    # ── Step 5: Save cleaned file ──────────────────────────────────────────────
    clean_filename = "cleaned_" + file.filename
    clean_path = os.path.join(app.config["CLEANED_FOLDER"], clean_filename)
    cleaned_df.to_csv(clean_path, index=False)

    # ── Step 6: Build response ─────────────────────────────────────────────────
    # Convert first 10 rows to HTML table for preview
    preview_html = cleaned_df.head(10).to_html(
        classes="preview-table", border=0, index=False
    )

    return jsonify({
        "success": True,
        "description": description,
        "cleaning_log": cleaning_log,
        "preview": preview_html,
        "download_file": clean_filename,
    })


@app.route("/download/<filename>")
def download(filename):
    """
    Serves the cleaned CSV file for download.
    send_file() streams the file to the browser.
    """
    file_path = os.path.join(app.config["CLEANED_FOLDER"], filename)

    if not os.path.exists(file_path):
        return jsonify({"error": "File not found"}), 404

    return send_file(file_path, as_attachment=True, download_name=filename)


@app.errorhandler(Exception)
def handle_exception(e: Exception):
    if isinstance(e, HTTPException):
        response = jsonify({"error": e.description})
        response.status_code = int(e.code or 500)
        return response

    response = jsonify({"error": f"Server error: {str(e)}"})
    response.status_code = 500
    return response


# ── Run ────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # debug=True → auto-reloads on code changes (dev only)
    app.run(debug=True, port=5000)
