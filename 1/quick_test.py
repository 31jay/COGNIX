import argparse
import torch
import pandas as pd
from transformers import (
    AutoConfig,
    AutoTokenizer,
    AutoModelForSequenceClassification
)

# --------------------------------------------------
# Tokenizer utilities
# --------------------------------------------------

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


def load_tokenizer(model_path, explicit_tokenizer=None):
    # 1. Explicit tokenizer (recommended)
    if explicit_tokenizer:
        try:
            return AutoTokenizer.from_pretrained(explicit_tokenizer)
        except Exception as e:
            print(f"[WARN] Failed loading tokenizer '{explicit_tokenizer}': {e}")

    # 2. Tokenizer inside model folder
    try:
        return AutoTokenizer.from_pretrained(model_path)
    except Exception:
        pass

    # 3. Fallback from model config
    cfg = AutoConfig.from_pretrained(model_path)
    fallback_id = _fallback_tokenizer_id(getattr(cfg, "model_type", ""))
    print(f"[INFO] Using fallback tokenizer: {fallback_id}")
    return AutoTokenizer.from_pretrained(fallback_id)

# --------------------------------------------------
# Hypothesis builders
# --------------------------------------------------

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


def build_hypothesis(label, mdf, mode):
    if mode == "base":
        return f"This is an example of {label} logical fallacy"

    if mode == "simplify":
        name = mdf.loc[mdf["Original Name"] == label, "Understandable Name"].values[0]
        return f"This is an example of {name}"

    if mode == "description":
        desc = mdf.loc[mdf["Original Name"] == label, "Description"].values[0]
        return f"This is an example of {desc}"

    if mode == "logical-form":
        form = mdf.loc[mdf["Original Name"] == label, "Logical Form"].values[0]
        return f"This article matches the following logical form: {form}"

    if mode == "masked-logical-form":
        form = mdf.loc[mdf["Original Name"] == label, "Masked Logical Form"].values[0]
        form = _replace_masked(form)
        return f"This article matches the following logical form: {form}"

    return f"This is an example of {label} logical fallacy"

# --------------------------------------------------
# Prediction
# --------------------------------------------------

def predict(model, tokenizer, mappings_df, text, mode, device, topk):
    labels = list(mappings_df["Original Name"])
    hypotheses = [build_hypothesis(lbl, mappings_df, mode) for lbl in labels]

    batch = tokenizer(
        [text] * len(labels),
        hypotheses,
        padding=True,
        truncation=True,
        return_tensors="pt"
    )

    batch = {k: v.to(device) for k, v in batch.items()}

    with torch.no_grad():
        logits = model(**batch).logits
        probs = torch.softmax(logits, dim=1)[:, 0]  # entailment

    scores = list(zip(labels, probs.cpu().tolist()))
    scores.sort(key=lambda x: x[1], reverse=True)

    return scores[:topk]

# --------------------------------------------------
# Main (Interactive CLI)
# --------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Logical Fallacy Detector (CLI)")
    parser.add_argument("--model", required=True, help="Path to saved model folder")
    parser.add_argument("--mappings", required=True, help="CSV with fallacy mappings")
    parser.add_argument("--map", default="base",
                        choices=["base", "simplify", "description",
                                 "logical-form", "masked-logical-form"])
    parser.add_argument("--tokenizer", default=None,
                        help="Explicit tokenizer (recommended)")
    parser.add_argument("--topk", type=int, default=5)
    args = parser.parse_args()

    device = "cuda" if torch.cuda.is_available() else "cpu"

    print("[INFO] Loading model...")
    model = AutoModelForSequenceClassification.from_pretrained(
        args.model, num_labels=3
    ).to(device)
    model.eval()

    print("[INFO] Loading tokenizer...")
    tokenizer = load_tokenizer(args.model, args.tokenizer)

    print("[INFO] Loading mappings...")
    mappings_df = pd.read_csv(args.mappings)

    print("\n=== Logical Fallacy Detector ===")
    print("Type an argument and press Enter")
    print("Press Ctrl+C to exit\n")

    while True:
        try:
            text = input("Enter an argument:\n> ").strip()
            if not text:
                continue

            results = predict(
                model,
                tokenizer,
                mappings_df,
                text,
                args.map,
                device,
                args.topk
            )

            print("\nPredicted fallacies:")
            for lbl, score in results:
                print(f"  {lbl:<30} {score:.4f}")
            print()

        except KeyboardInterrupt:
            print("\n[INFO] Exiting.")
            break

# --------------------------------------------------

if __name__ == "__main__":
    main()
