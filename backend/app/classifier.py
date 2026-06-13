# backend/app/classifier.py
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
import numpy as np

# Training data — small but representative
# In production this would be trained on historical PR data
TRAINING_DATA = [
    # Bug reports
    ("fix null pointer exception on login", "bug"),
    ("app crashes when uploading large files", "bug"),
    ("memory leak in worker thread after 100 requests", "bug"),
    ("fix race condition in cache invalidation", "bug"),
    ("resolve TypeError in webhook handler", "bug"),
    ("hotfix production crash on payment flow", "bug"),
    ("fix broken authentication after token refresh", "bug"),
    ("patch SQL injection vulnerability", "bug"),
    # Features
    ("add dark mode support to dashboard", "feature"),
    ("implement OAuth2 GitHub login", "feature"),
    ("new analytics page with chart visualization", "feature"),
    ("add CSV export functionality", "feature"),
    ("implement real-time notifications via websocket", "feature"),
    ("add PR triage multi-agent workflow", "feature"),
    ("build public profile page with streak display", "feature"),
    # Chores
    ("update dependencies to latest versions", "chore"),
    ("refactor database layer to use SQLAlchemy 2.0", "chore"),
    ("improve test coverage for auth module", "chore"),
    ("migrate from deprecated API endpoints", "chore"),
    ("cleanup unused imports and dead code", "chore"),
    ("update CI pipeline configuration", "chore"),
    ("bump python version to 3.11", "chore"),
    # Blocked
    ("waiting on design approval from team", "blocked"),
    ("blocked by upstream API breaking changes", "blocked"),
    ("on hold pending security review", "blocked"),
    ("paused waiting for legal sign off", "blocked"),
    ("blocked needs input from product team", "blocked"),
]

texts = [t for t, _ in TRAINING_DATA]
labels = [l for _, l in TRAINING_DATA]

# Pipeline: TF-IDF with bigrams -> Naive Bayes
pipeline = Pipeline([
    ('tfidf', TfidfVectorizer(
        ngram_range=(1, 2),     # unigrams + bigrams
        max_features=500,
        stop_words='english'
    )),
    ('clf', MultinomialNB(alpha=0.5))
])

pipeline.fit(texts, labels)


def classify_pr(title: str, body: str = "") -> dict:
    """
    Classify a PR into: bug, feature, chore, blocked
    Returns label and confidence score.
    """
    text = f"{title} {body or ''}".strip()
    if not text:
        return {"label": "unknown", "confidence": 0.0}

    label = pipeline.predict([text])[0]
    proba = pipeline.predict_proba([text])[0]
    confidence = float(np.max(proba))

    return {
        "label": label,
        "confidence": round(confidence, 2)
    }


# Quick test
if __name__ == "__main__":
    tests = [
        "fix segfault in memory allocator",
        "add user preferences page",
        "update readme and docs",
        "blocked waiting on infra team",
    ]
    for t in tests:
        result = classify_pr(t)
        print(f"{t!r:50} -> {result['label']:10} ({result['confidence']:.0%})") 