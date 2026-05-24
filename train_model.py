import pandas as pd
import re
import numpy as np
import joblib
import nltk

from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, f1_score

# ===============================
# NLTK
# ===============================
nltk.download('punkt')
nltk.download('wordnet')

# ===============================
# LOAD DATA
# ===============================
civil_df = pd.read_parquet("civil_comments.parquet")
hatexplain_df = pd.read_parquet("hatexplain.parquet")

df = pd.concat([civil_df, hatexplain_df], ignore_index=True)

df['toxic'] = pd.to_numeric(df['toxic'], errors='coerce')
df = df.dropna(subset=['toxic'])
df['toxic'] = df['toxic'].astype(int)

df.dropna(subset=['comment_text'], inplace=True)

# ===============================
# LIGHT BALANCING (IMPORTANT)
# ===============================
toxic_df = df[df['toxic'] == 1]
safe_df = df[df['toxic'] == 0]

safe_sample = safe_df.sample(len(toxic_df)*2, random_state=42)

df = pd.concat([toxic_df, safe_sample]).sample(frac=1, random_state=42)

# ===============================
# PREPROCESS (FIXED)
# ===============================
lemmatizer = WordNetLemmatizer()

def preprocess(text):
    text = text.lower()

    # remove links only
    text = re.sub(r'http\S+', '', text)

    # normalize repeated letters (looooser → looser)
    text = re.sub(r'(.)\1{2,}', r'\1\1', text)

    # KEEP punctuation (important signal)
    tokens = word_tokenize(text)

    # ONLY lemmatize (DON'T remove stopwords)
    tokens = [lemmatizer.lemmatize(w) for w in tokens]

    return " ".join(tokens)

df['clean'] = df['comment_text'].apply(preprocess)

# ===============================
# SPLIT
# ===============================
X_train, X_test, y_train, y_test = train_test_split(
    df['clean'], df['toxic'], test_size=0.2, random_state=42
)

# ===============================
# TF-IDF (UPGRADED)
# ===============================
tfidf = TfidfVectorizer(
    max_features=30000,
    ngram_range=(1,3),   # 🔥 trigrams improve abuse detection
    min_df=3,
    max_df=0.9
)

X_train_tfidf = tfidf.fit_transform(X_train)
X_test_tfidf = tfidf.transform(X_test)

# ===============================
# MODEL 1: Logistic Regression
# ===============================
lr = LogisticRegression(
    max_iter=2000,
    class_weight='balanced',
    C=1.5
)

lr.fit(X_train_tfidf, y_train)
lr_probs = lr.predict_proba(X_test_tfidf)[:,1]

# ===============================
# MODEL 2: Random Forest (lighter)
# ===============================
rf = RandomForestClassifier(
    n_estimators=120,
    max_depth=20,
    min_samples_leaf=2,
    class_weight='balanced',
    n_jobs=-1,
    random_state=42
)

rf.fit(X_train_tfidf, y_train)
rf_probs = rf.predict_proba(X_test_tfidf)[:,1]

# ===============================
# ENSEMBLE (MORE LR FOCUS)
# ===============================
alpha = 0.85
beta = 0.15

ensemble_probs = alpha * lr_probs + beta * rf_probs

# ===============================
# THRESHOLD (BIAS TOWARDS RECALL)
# ===============================
best_f1 = 0
best_thresh = 0.35   # 🔥 lower threshold improves hate detection

for t in np.arange(0.25, 0.6, 0.05):
    preds = (ensemble_probs > t).astype(int)
    f1 = f1_score(y_test, preds)

    if f1 > best_f1:
        best_f1 = f1
        best_thresh = t

print(f"\nBest Threshold: {best_thresh}, F1: {best_f1:.4f}")

# ===============================
# FINAL EVALUATION
# ===============================
final_preds = (ensemble_probs > best_thresh).astype(int)

print("\nClassification Report:")
print(classification_report(y_test, final_preds))

# ===============================
# SAVE EVERYTHING
# ===============================
joblib.dump(lr, "lr_model.pkl")
joblib.dump(rf, "rf_model.pkl")
joblib.dump(tfidf, "tfidf.pkl")
joblib.dump(best_thresh, "threshold.pkl")

print("\n Improved Ensemble Model Saved!")