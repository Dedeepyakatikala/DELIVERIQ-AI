from __future__ import annotations

from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class TfidfRetriever:
    def __init__(self, root: str = '.'):
        root_path = Path(root)
        documents = []
        for path in [
            root_path / 'README.md', root_path / 'DATA.md', root_path / 'docs' / 'limitations.md',
            root_path / 'docs' / 'architecture.md', root_path / 'docs' / 'runbook.md',
        ]:
            if path.exists():
                documents.append((str(path), path.read_text(encoding='utf-8', errors='ignore')))
        self.documents = documents
        self.vectorizer = TfidfVectorizer(stop_words='english')
        self.matrix = self.vectorizer.fit_transform([text for _, text in documents]) if documents else None

    def retrieve(self, query: str, limit: int = 3) -> list[dict]:
        if not self.documents or self.matrix is None:
            return []
        vector = self.vectorizer.transform([query])
        scores = cosine_similarity(vector, self.matrix)[0]
        ranked = sorted(range(len(scores)), key=lambda index: scores[index], reverse=True)[:limit]
        return [
            {'source': self.documents[index][0], 'score': float(scores[index]), 'text': self.documents[index][1][:1200]}
            for index in ranked if scores[index] > 0
        ]
