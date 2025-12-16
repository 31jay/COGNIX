from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import os
from dotenv import load_dotenv
import requests
import torch
import pandas as pd
from transformers import (
    AutoConfig,
    AutoTokenizer,
    AutoModelForSequenceClassification
)

# ==============================
# Load environment variables
# ==============================
load_dotenv()

app = Flask(__name__)
CORS(app)

# ==============================
# OpenRouter Configuration
# ==============================
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = "google/gemma-3-27b-it:free"
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

if not OPENROUTER_API_KEY:
    print("❌ OPENROUTER_API_KEY not found in environment variables")

HEADERS = {
    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
    "Content-Type": "application/json",
    "HTTP-Referer": "http://localhost:5000",
    "X-Title": "Argument Analysis API"
}

# ==============================
# Load Prompt Templates
# ==============================
TEMPLATES_PATH = os.path.join(os.path.dirname(__file__), "templates.json")
DB_PATH = os.path.join(os.path.dirname(__file__), "../public/data/db.json")

try:
    with open(TEMPLATES_PATH, "r", encoding="utf-8") as f:
        templates = json.load(f)
except FileNotFoundError:
    print("❌ templates.json not found")
    templates = {}

# Ensure DB directory exists
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

# ==============================
# Fallacy Detection Model Setup
# ==============================
MODEL_PATH = os.path.join(os.path.dirname(__file__), "../1/electra-logic-structaware")
MAPPINGS_PATH = os.path.join(os.path.dirname(__file__), "../1/mappings.csv")

# Global variables for model
fallacy_model = None
fallacy_tokenizer = None
fallacy_mappings = None
device = "cuda" if torch.cuda.is_available() else "cpu"

def _fallback_tokenizer_id(model_type):
    if model_type == "electra":
        return "google/electra-base-discriminator"
    if model_type == "deberta":
        return "microsoft/deberta-base"
    if model_type == "roberta":
        return "roberta-base"
    if model_type == "bert":
        return "bert-base-uncased"
    return "bert-base-uncased"

def load_tokenizer_helper(model_path):
    try:
        return AutoTokenizer.from_pretrained(model_path)
    except Exception:
        pass
    try:
        cfg = AutoConfig.from_pretrained(model_path)
        fallback_id = _fallback_tokenizer_id(getattr(cfg, "model_type", ""))
        return AutoTokenizer.from_pretrained(fallback_id)
    except Exception as e:
        print(f"❌ Error loading tokenizer: {e}")
        return None

def _replace_masked(form):
    j = 0
    for i in range(10):
        p1 = f"MSK<{i}>"
        p2 = f"<MSK{i}>"
        if p1 in form:
            form = form.replace(p1, f"[{chr(ord('A') + j)}]")
            j += 1
        if p2 in form:
            form = form.replace(p2, f"[{chr(ord('A') + j)}]")
            j += 1
    return form

def build_hypothesis(label, mdf, mode="base"):
    if mode == "base":
        return f"This is an example of {label} logical fallacy"
    # Simplified for backend usage, we stick to base or simple modes if needed
    return f"This is an example of {label} logical fallacy"

def load_fallacy_model():
    global fallacy_model, fallacy_tokenizer, fallacy_mappings
    try:
        print("⏳ Loading Fallacy Detection Model...")
        fallacy_model = AutoModelForSequenceClassification.from_pretrained(
            MODEL_PATH, num_labels=3
        ).to(device)
        fallacy_model.eval()
        
        fallacy_tokenizer = load_tokenizer_helper(MODEL_PATH)
        fallacy_mappings = pd.read_csv(MAPPINGS_PATH)
        print("✅ Fallacy Detection Model Loaded")
    except Exception as e:
        print(f"❌ Failed to load Fallacy Model: {e}")

# Load model on startup
load_fallacy_model()

def predict_fallacy(text, topk=1):
    if not fallacy_model or not fallacy_tokenizer or fallacy_mappings is None:
        return None
        
    try:
        labels = list(fallacy_mappings["Original Name"])
        hypotheses = [build_hypothesis(lbl, fallacy_mappings, "base") for lbl in labels]

        batch = fallacy_tokenizer(
            [text] * len(labels),
            hypotheses,
            padding=True,
            truncation=True,
            return_tensors="pt"
        )

        batch = {k: v.to(device) for k, v in batch.items()}

        with torch.no_grad():
            logits = fallacy_model(**batch).logits
            probs = torch.softmax(logits, dim=1)[:, 0]  # entailment

        scores = list(zip(labels, probs.cpu().tolist()))
        scores.sort(key=lambda x: x[1], reverse=True)

        return scores[:topk]
    except Exception as e:
        print(f"❌ Prediction Error: {e}")
        return None

# ==============================
# Helper Functions
# ==============================
def clean_json_response(response_text):
    """
    Cleans the LLM response to ensure it's valid JSON.
    Removes markdown code blocks and whitespace.
    """
    if not response_text:
        return None
    
    cleaned = response_text.strip()
    
    # Remove markdown code blocks if present
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    elif cleaned.startswith("```"):
        cleaned = cleaned[3:]
        
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
        
    return cleaned.strip()

# ==============================
# OpenRouter LLM Call
# ==============================
def llm_completion(system_role, prompt):
    payload = {
        "model": OPENROUTER_MODEL,
        "messages": [
            {"role": "system", "content": system_role},
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt + "\n\nReturn ONLY valid JSON. No explanation. No markdown."
                    }
                ]
            }
        ],
        "temperature": 0.7
    }

    try:
        response = requests.post(
            OPENROUTER_URL,
            headers=HEADERS,
            data=json.dumps(payload),
            timeout=60
        )

        if response.status_code != 200:
            print("❌ OpenRouter error:", response.text)
            return None

        data = response.json()
        content = data["choices"][0]["message"]["content"]
        return clean_json_response(content)

    except Exception as e:
        print("❌ OpenRouter exception:", e)
        return None

def generate_chat_title(argument_text):
    template = templates.get("generate_title")
    if not template:
        return "New Conversation"
        
    prompt = template["prompt"].replace("{{ARGUMENT_TEXT}}", argument_text)
    
    # We don't need JSON for the title, just the text
    # But llm_completion enforces JSON in the prompt usually.
    # Let's make a simpler call or just use llm_completion and expect a string if we change the prompt in templates.json
    # The template I added says "Return ONLY valid JSON" in the system prompt? No, I didn't add that to the template.
    # But llm_completion adds "\n\nReturn ONLY valid JSON..." to the prompt.
    # I should probably make llm_completion more flexible or just handle the string return.
    
    # Actually, let's just use a separate call logic or modify llm_completion to take an optional "json_mode" param.
    # For now, to minimize changes, I'll just use llm_completion but I need to be careful about the "Return ONLY valid JSON" suffix.
    # I'll modify llm_completion to accept an optional suffix override.
    
    payload = {
        "model": OPENROUTER_MODEL,
        "messages": [
            {"role": "system", "content": template["role"]},
            {
                "role": "user",
                "content": prompt
            }
        ],
        "temperature": 0.7
    }
    
    try:
        response = requests.post(
            OPENROUTER_URL,
            headers=HEADERS,
            data=json.dumps(payload),
            timeout=60
        )
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"].strip().strip('"')
    except:
        pass
        
    return "New Conversation"

# ==============================
# API ROUTES
# ==============================
@app.route("/api/extract_toulmin", methods=["POST"])
def extract_toulmin():
    data = request.get_json(force=True)
    argument_text = data.get("argument_text")

    if not argument_text:
        return jsonify({"error": "Missing argument_text"}), 400

    # Run Fallacy Detection
    detected_fallacy = "None"
    fallacy_results = predict_fallacy(argument_text, topk=1)
    if fallacy_results:
        # fallacy_results is a list of (label, score) tuples
        detected_fallacy = fallacy_results[0][0]
        print(f"🔍 Model Detected Fallacy: {detected_fallacy} (Score: {fallacy_results[0][1]:.4f})")

    template = templates.get("extract_toulmin")
    if not template:
        return jsonify({"error": "Template not found"}), 500

    prompt = template["prompt"].replace("{{ARGUMENT_TEXT}}", argument_text)
    prompt = prompt.replace("{{DETECTED_FALLACY}}", detected_fallacy)

    result = llm_completion(template["role"], prompt)
    if result is None:
        return jsonify({"error": "Response Generation Failed"}), 500

    try:
        json_result = json.loads(result)
        # Add the model's raw detection to the response for the frontend to use if needed
        json_result["model_detected_fallacy"] = detected_fallacy
        return jsonify(json_result)
    except json.JSONDecodeError:
        return jsonify({"raw_response": result})

@app.route("/api/support_mode", methods=["POST"])
def support_mode():
    data = request.get_json(force=True)
    argument_text = data.get("argument_text")
    fallacy_type = data.get("fallacy_type")

    if not argument_text or not fallacy_type:
        return jsonify({"error": "Missing argument_text or fallacy_type"}), 400

    template = templates.get("support_mode")
    if not template:
        return jsonify({"error": "Template not found"}), 500

    prompt = (
        template["prompt"]
        .replace("{{ARGUMENT_TEXT}}", argument_text)
        .replace("{{FALLACY_TYPE}}", fallacy_type)
    )

    result = llm_completion(template["role"], prompt)
    if result is None:
        return jsonify({"error": "LLM failed"}), 500

    try:
        return jsonify(json.loads(result))
    except json.JSONDecodeError:
        return jsonify({"raw_response": result})

@app.route("/api/oppose_mode", methods=["POST"])
def oppose_mode():
    data = request.get_json(force=True)
    argument_text = data.get("argument_text")
    context = data.get("context", "")

    if not argument_text:
        return jsonify({"error": "Missing argument_text"}), 400

    template = templates.get("oppose_mode")
    if not template:
        return jsonify({"error": "Template not found"}), 500

    prompt = (
        template["prompt"]
        .replace("{{ARGUMENT_TEXT}}", argument_text)
        .replace("{{CONTEXT}}", context)
    )

    result = llm_completion(template["role"], prompt)
    if result is None:
        return jsonify({"error": "LLM failed"}), 500

    try:
        return jsonify(json.loads(result))
    except json.JSONDecodeError:
        # Fallback if LLM returns plain text despite instructions
        return jsonify({"counter_argument": result, "fallacy_used": "Unknown"})

@app.route("/api/evaluate_user_response", methods=["POST"])
def evaluate_user_response():
    data = request.get_json(force=True)
    opponent_argument = data.get("opponent_argument")
    user_response = data.get("user_response")

    if not opponent_argument or not user_response:
        return jsonify({"error": "Missing opponent_argument or user_response"}), 400

    template = templates.get("evaluate_user_response")
    if not template:
        return jsonify({"error": "Template not found"}), 500

    prompt = (
        template["prompt"]
        .replace("{{OPPONENT_ARGUMENT}}", opponent_argument)
        .replace("{{USER_RESPONSE}}", user_response)
    )

    result = llm_completion(template["role"], prompt)
    if result is None:
        return jsonify({"error": "LLM failed"}), 500

    try:
        return jsonify(json.loads(result))
    except json.JSONDecodeError:
        return jsonify({"raw_response": result})

@app.route("/api/get_chat_history", methods=["GET"])
def get_chat_history():
    try:
        if os.path.exists(DB_PATH):
            with open(DB_PATH, "r", encoding="utf-8") as f:
                db_data = json.load(f)
            return jsonify(db_data)
        else:
            return jsonify({"chats": []})
    except Exception as e:
        print(f"❌ Error reading chat history: {e}")
        return jsonify({"error": str(e)}), 500

def recalculate_insights(db_data):
    """
    Recalculates global insights based on all chats and arguments.
    Updates db_data in-place.
    """
    total_args = 0
    
    # Accumulators for scores
    acc_scores = {
        "fallacy_resistance": 0,
        "logical_consistency": 0,
        "clarity": 0
    }
    
    # Accumulators for Toulmin elements
    acc_toulmin = {
        "claim": 0, "data": 0, "warrant": 0, 
        "backing": 0, "qualifier": 0, "rebuttal": 0
    }
    
    # Fallacy counter
    fallacy_counts = {}
    
    for chat in db_data.get("chats", []):
        for arg in chat.get("arguments", []):
            # Only consider support mode or arguments that have analysis data
            resp = arg.get("response", {})
            
            # Debug print
            # print(f"Processing arg {arg.get('argument_id')}, keys: {resp.keys()}")

            # Check if it has the metrics we need
            if "fallacy_resistance_score" in resp:
                total_args += 1
                acc_scores["fallacy_resistance"] += resp.get("fallacy_resistance_score", 0)
                acc_scores["logical_consistency"] += resp.get("logical_consistency_score", 0)
                acc_scores["clarity"] += resp.get("clarity_score", 0)
                
                # Toulmin elements
                elements = resp.get("elements", {})
                for key in acc_toulmin:
                    if key in elements:
                        # Handle nested strength if it exists, or direct value
                        val = elements[key]
                        if isinstance(val, dict):
                            acc_toulmin[key] += val.get("strength", 0)
                        elif isinstance(val, (int, float)):
                            acc_toulmin[key] += val
                        
                # Common fallacies (from model detection or LLM verification)
                # The LLM returns "fallacies_present" list
                fallacies = resp.get("fallacies_present", [])
                for f in fallacies:
                    # Normalize string a bit
                    f_name = f.strip()
                    fallacy_counts[f_name] = fallacy_counts.get(f_name, 0) + 1
                    
                # Also check model_detected_fallacy if available and not "None"
                model_f = resp.get("model_detected_fallacy")
                if model_f and model_f != "None":
                    # We might double count if LLM also lists it, but that's okay for "frequency"
                    # Or we can choose to only count unique fallacies per argument.
                    # Let's just count what's in fallacies_present as that's the "verified" list usually.
                    pass

    if total_args > 0:
        # Calculate averages
        insights = db_data.get("insights", {})
        
        insights["fallacy_resistance_score"] = round(acc_scores["fallacy_resistance"] / total_args, 1)
        insights["logical_consistency_score"] = round(acc_scores["logical_consistency"] / total_args, 1)
        insights["clarity_score"] = round(acc_scores["clarity"] / total_args, 1)
        
        # Radar metrics (0-10 scale usually, convert to 0-100 if needed or keep as is. 
        # Frontend expects 0-100 for radar? 
        # In chat.html: "const scores = [...]; currentData = scores.map(s => s * 10);"
        # So frontend expects 0-100. The DB stores 0-10 usually? 
        # Let's check db.json example. "claim": 7.5. So DB has 0-10.
        # Frontend multiplies by 10. So we should store 0-10 averages here.
        
        radar = insights.get("radar_metrics", {})
        for key in acc_toulmin:
            radar[key] = round(acc_toulmin[key] / total_args, 1)
        insights["radar_metrics"] = radar
        
        # Common fallacies
        sorted_fallacies = sorted(fallacy_counts.items(), key=lambda x: x[1], reverse=True)
        insights["common_fallacies_faced"] = [{"type": k, "count": v} for k, v in sorted_fallacies[:5]]
        
        db_data["insights"] = insights
    else:
        print("⚠️ No valid arguments found for insights calculation.")

@app.route("/api/save_chat", methods=["POST"])
def save_chat():
    try:
        data = request.get_json(force=True)
        chat_id = data.get("chat_id")
        new_entry = data.get("entry")
        
        if not new_entry:
             return jsonify({"error": "Missing entry data"}), 400
        
        if os.path.exists(DB_PATH):
            with open(DB_PATH, "r", encoding="utf-8") as f:
                try:
                    db_data = json.load(f)
                except json.JSONDecodeError:
                    db_data = {"chats": []}
        else:
            db_data = {"chats": []}
            
        # Ensure structure
        if "chats" not in db_data:
            db_data["chats"] = []
            
        target_chat = None
        
        # Try to find existing chat
        if chat_id:
            for chat in db_data["chats"]:
                if chat["chat_id"] == chat_id:
                    target_chat = chat
                    break
        
        # Create new chat if not found or no ID provided
        if not target_chat:
            # Generate title from the first argument text
            first_arg_text = new_entry.get("raw_text", "")
            title = generate_chat_title(first_arg_text)
            
            new_chat_id = "chat_" + str(os.urandom(4).hex())
            target_chat = {
                "chat_id": new_chat_id,
                "title": title,
                "created_at": new_entry.get("timestamp"),
                "arguments": []
            }
            # Prepend to list so it shows at top
            db_data["chats"].insert(0, target_chat)
            
        # Add the new argument/interaction
        target_chat["arguments"].append(new_entry)
        
        # Recalculate global insights
        recalculate_insights(db_data)
        
        with open(DB_PATH, "w", encoding="utf-8") as f:
            json.dump(db_data, f, indent=2)
            
        return jsonify({
            "status": "success", 
            "chat_id": target_chat["chat_id"],
            "title": target_chat["title"]
        })
    except Exception as e:
        print(f"❌ Error saving chat: {e}")
        return jsonify({"error": str(e)}), 500

# ==============================
# Run App
# ==============================
if __name__ == "__main__":
    app.run(debug=True, use_reloader=False, port=5000)
