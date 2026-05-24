from flask import Flask, request, jsonify
from flask_cors import CORS
import joblib
import re
import os
import numpy as np
import traceback

# ---------------------------------------
# CONFIG
# ---------------------------------------
THRESHOLD = 0.60   # tune this later

base_dir = os.path.dirname(__file__)

lr_path = os.path.join(base_dir, "lr_model.pkl")
rf_path = os.path.join(base_dir, "rf_model.pkl")
vectorizer_path = os.path.join(base_dir, "tfidf_vectorizer.pkl")

# ---------------------------------------
# LOAD MODELS
# ---------------------------------------
try:
    lr_model = joblib.load(lr_path)
    rf_model = joblib.load(rf_path)
    vectorizer = joblib.load(vectorizer_path)
    print("✅ Models loaded")
except Exception as e:
    print("❌ Model loading failed:", e)
    raise e

# ---------------------------------------
# APP
# ---------------------------------------
app = Flask(__name__)
CORS(app)

# ---------------------------------------
# CLEAN TEXT (FAST VERSION)
# ---------------------------------------
def clean_text(text):
    text = text.lower()
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"[^a-z\s!?]", "", text)
    return text.strip()

# ---------------------------------------
# ENSEMBLE PREDICTION
# ---------------------------------------
def ensemble_predict(texts):
    cleaned = [clean_text(t) for t in texts]

    X = vectorizer.transform(cleaned)

    lr_probs = lr_model.predict_proba(X)[:, 1]
    rf_probs = rf_model.predict_proba(X)[:, 1]

    # Weighted ensemble
    final_probs = 0.6 * lr_probs + 0.4 * rf_probs

    preds = (final_probs >= THRESHOLD).astype(int)

    return preds, final_probs

# ---------------------------------------
# ROUTES
# ---------------------------------------
@app.route("/")
def home():
    return jsonify({"status": "AI Moderator Running 🚀"})

# SINGLE
@app.route("/predict", methods=["POST"])
def predict():
    try:
        data = request.get_json(force=True)
        text = data.get("text", "").strip()

        if not text:
            return jsonify({"error": "Empty input"}), 400

        pred, prob = ensemble_predict([text])

        return jsonify({
            "text": text,
            "is_hate": bool(pred[0]),
            "confidence": round(float(prob[0]), 3)
        })

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

# BATCH (USED BY EXTENSION)
@app.route("/moderate", methods=["POST"])
def moderate():
    try:
        data = request.get_json(force=True)
        comments = data.get("comments", [])

        if not comments:
            return jsonify({"results": []})

        texts = [c.get("text", "") for c in comments]
        ids = [c.get("id", "") for c in comments]

        preds, probs = ensemble_predict(texts)

        results = []
        for i in range(len(texts)):
            results.append({
                "id": ids[i],
                "text": texts[i],
                "is_hate": bool(preds[i]),
                "confidence": round(float(probs[i]), 3)
            })

        return jsonify({"results": results})

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

# ---------------------------------------
# RUN
# ---------------------------------------
if __name__ == "__main__":
    app.run(debug=True, port=5000)