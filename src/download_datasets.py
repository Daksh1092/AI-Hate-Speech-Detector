import pandas as pd
from datasets import load_dataset

# ===============================
# 1. CIVIL COMMENTS
# ===============================
print("Downloading Civil Comments...")

civil = load_dataset("civil_comments", split="train[:30%]")
civil_df = civil.to_pandas()

# Keep only needed columns
civil_df = civil_df[['text', 'toxicity']]

# Convert to binary
civil_df['toxic'] = (civil_df['toxicity'] > 0.5).astype(int)

# Rename column
civil_df.rename(columns={'text': 'comment_text'}, inplace=True)

# Save
civil_df.to_parquet("civil_comments.parquet", index=False)

print("✅ Civil Comments saved!")


# ===============================
# 2. HATEXPLAIN (FROM PARQUET FILES)
# ===============================
print("Loading HateXplain from local parquet...")

# 👉 YOUR FILE NAMES HERE
train_df = pd.read_parquet("trainn.parquet")
test_df = pd.read_parquet("testt.parquet")

# Merge both
hatexplain_df = pd.concat([train_df, test_df], ignore_index=True)

print("Columns in HateXplain:", hatexplain_df.columns)
print(hatexplain_df.head())


# ===============================
# 3. PROCESS HATEXPLAIN
# ===============================
print("Processing HateXplain...")

rows = []

for _, row in hatexplain_df.iterrows():

    # Safe token handling
    tokens = row.get('post_tokens', [])
    if isinstance(tokens, list):
        text = " ".join(tokens)
    else:
        text = ""

    # Safe annotator handling
    annotators = row.get('annotators', [])
    labels = []

    if isinstance(annotators, list):
        for ann in annotators:
            if isinstance(ann, dict) and 'label' in ann:
                labels.append(ann['label'])

    # Skip if no labels
    if len(labels) == 0:
        continue

    # Majority voting
    label = max(set(labels), key=labels.count)

    # Convert to binary
    toxic = 1 if label in ['hatespeech', 'offensive'] else 0

    rows.append([text, toxic])

# Create dataframe
processed_hatexplain = pd.DataFrame(rows, columns=['comment_text', 'toxic'])

# Save
processed_hatexplain.to_parquet("hatexplain.parquet", index=False)

print("✅ HateXplain processed and saved!")


# ===============================
# DONE
# ===============================
print("\n🚀 All datasets ready!")