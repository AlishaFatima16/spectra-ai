from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
import os
import tempfile

load_dotenv()

app = Flask(__name__)
CORS(app)

from peak_detector import parse_spectrum_data, detect_peaks
from ai_analyzer import analyze_peaks_with_ai, combine_spectral_evidence
from structure_predictor import predict_structures, generate_molecule_image
from image_digitizer import digitize_spectrum_image

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}
SPECTRUM_TYPES = {"ir": "IR", "nmr": "NMR", "ms": "MS", "uvvis": "UV-Vis"}


@app.route("/")
def serve_index():
    return send_from_directory("../frontend", "index.html")

@app.route("/<path:filename>")
def serve_static(filename):
    return send_from_directory("../frontend", filename)


@app.route("/api/analyze", methods=["POST"])
def analyze():
    all_analyses = []

    for key, spec_type in SPECTRUM_TYPES.items():
        raw_data = None

        # Get uploaded file from FormData
        file = request.files.get(key)
        if file and file.filename:
            ext = os.path.splitext(file.filename)[1].lower()

            if ext in IMAGE_EXTENSIONS:
                # Save image to temp file and digitize
                with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
                    file.save(tmp.name)
                    tmp_path = tmp.name
                try:
                    raw_data = digitize_spectrum_image(tmp_path, spec_type)
                except Exception as e:
                    print(f"Image digitize error: {e}")
                    raw_data = None
                finally:
                    os.unlink(tmp_path)
            else:
                # Read as text (CSV/TXT)
                raw_data = file.read().decode("utf-8", errors="ignore")

        if not raw_data:
            continue

        x_vals, y_vals = parse_spectrum_data(raw_data)
        peaks = detect_peaks(x_vals, y_vals, spec_type)

        if not peaks:
            continue

        ai_result = analyze_peaks_with_ai(spec_type, peaks)

        assignments = []
        for a in ai_result.get("assignments", []):
            matching_peak = next(
                (p for p in peaks if p["label"] == a["peak_label"]),
                peaks[0]
            )
            assignments.append({
                "peak": matching_peak,
                "functional_group": a.get("functional_group", ""),
                "bond_vibration": a.get("bond_vibration", ""),
                "reasoning": a.get("reasoning", ""),
                "confidence": a.get("confidence", 0.0)
            })

        all_analyses.append({
            "spectrum_type": spec_type,
            "peaks": peaks,
            "assignments": assignments,
            "summary": ai_result.get("spectrum_summary", "")
        })

    if not all_analyses:
        return jsonify({"error": "No valid spectrum data provided"}), 400

    combined = combine_spectral_evidence(all_analyses)

    return jsonify({
        "spectra_analyses": all_analyses,
        "combined_evidence": combined.get("combined_reasoning", ""),
        "suggested_compound_class": combined.get("compound_class", ""),
        "key_functional_groups": combined.get("key_functional_groups", [])
    })


@app.route("/api/predict-structure", methods=["POST"])
def predict_structure():
    data = request.get_json()
    result = predict_structures(data.get("analysis_result", {}))
    return jsonify(result)


@app.route("/api/generate-image", methods=["POST"])
def generate_image():
    data = request.get_json()
    try:
        b64 = generate_molecule_image(
            data.get("smiles", ""),
            data.get("molecule_name", "molecule")
        )
        return jsonify({"b64_json": b64})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)