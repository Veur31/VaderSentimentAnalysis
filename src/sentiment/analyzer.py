from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import pandas as pd
from typing import Tuple
import re

# small contractions map
_CONTRACTIONS = {
    "don't": "do not", "doesn't": "does not", "didn't": "did not",
    "can't": "cannot", "won't": "will not", "i'm": "i am",
    "it's": "it is", "you're": "you are", "that's": "that is",
    "i've": "i have", "we're": "we are", "isn't": "is not",
    "couldn't": "could not", "wouldn't": "would not", "shouldn't": "should not"
}

# small custom lexicon additions (domain / colloquial/emoticon boosts)
_CUSTOM_LEXICON = {
    ":-)": 2.0, ":)": 2.0, ":-(": -2.0, ":(": -2.0, ":-D": 2.5, "<3": 2.0,
    "lol": 1.5, "lmao": 2.0, "omg": 0.5, "fyi": 0.0, "meh": -0.5, "luv": 2.0,
    "hate": -3.0, "terrible": -2.5, "amazing": 2.5, "incredible": 2.3
}

def _expand_contractions(text: str) -> str:
    def replace(match):
        key = match.group(0).lower()
        return _CONTRACTIONS.get(key, key)
    pattern = re.compile(r"\b(" + "|".join(re.escape(k) for k in _CONTRACTIONS.keys()) + r")\b", flags=re.IGNORECASE)
    return pattern.sub(replace, text)

def _remove_urls_mentions(text: str) -> str:
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"@\w+", "", text)
    return text

def _normalize_elongation(word: str) -> str:
    # reduce repeated characters to max 3 (sooooo -> sooo)
    return re.sub(r'(.)\1{2,}', r'\1\1\1', word)

def _preprocess(text: str) -> str:
    if not text:
        return ""
    text = _remove_urls_mentions(text)
    text = _expand_contractions(text)
    # replace common emoticons with word tokens (helpful for lexicon matching)
    text = text.replace(":-)", " smile ").replace(":)", " smile ").replace(":-(", " sad ").replace(":(", " sad ")
    text = text.replace(":-D", " laugh ").replace("<3", " love ")
    # normalize elongation per word
    words = []
    for w in text.split():
        words.append(_normalize_elongation(w))
    text = " ".join(words)
    return text.strip()

class SentimentAnalyzer:
    def __init__(self):
        self._analyzer = SentimentIntensityAnalyzer()
        # extend lexicon with some domain/emoticon tokens to improve handling
        try:
            self._analyzer.lexicon.update(_CUSTOM_LEXICON)
        except Exception:
            # safe fallback if lexicon not writable
            pass

    def analyze_text(self, text: str) -> dict:
        """Return VADER polarity scores for a single text (on preprocessed text)."""
        cleaned = _preprocess(text or "")
        return self._analyzer.polarity_scores(cleaned)

    def analyze_series(self, texts: pd.Series) -> pd.DataFrame:
        """Analyze a pandas Series of texts, return DataFrame with scores and label."""
        rows = []
        for idx, t in texts.items():
            compound, label = self.analyze_sentiment(t)
            scores = self.analyze_text(t)
            row = {"id": idx, "text": t, **scores, "compound_adjusted": compound, "label": label}
            rows.append(row)
        return pd.DataFrame(rows)

    def _apply_clause_weighting(self, text: str) -> float:
        """
        Split on strong contrast words like ' but ' and weight the post-contrast clause more.
        Returns an adjusted compound score in [-1, 1].
        """
        cleaned = _preprocess(text or "")
        contrast_tokens = [" but ", " however ", " although "]
        for tok in contrast_tokens:
            if tok in cleaned.lower():
                parts = re.split(tok, cleaned, flags=re.IGNORECASE)
                if len(parts) >= 2:
                    pre = self._analyzer.polarity_scores(parts[0])["compound"]
                    post = self._analyzer.polarity_scores(parts[1])["compound"]
                    # post has more influence
                    combined = (0.4 * pre) + (0.6 * post)
                    return max(-1.0, min(1.0, combined))
        # no contrast -> full text score
        return self._analyzer.polarity_scores(cleaned)["compound"]

    def analyze_sentiment(self, text: str) -> Tuple[float, str]:
        """
        Return (compound_score_adjusted, label).
        Adjustments:
         - preprocess raw text (contractions, emoticons, elongation)
         - apply clause weighting for contrast tokens (e.g. 'but')
         - amplify magnitude for exclamation emphasis and ALL-CAPS words
         - cap final score in [-1, 1]
        """
        if not text:
            return 0.0, "neutral"

        # base via clause weighting / preprocessing
        compound = self._apply_clause_weighting(text)

        # punctuation emphasis: each '!' up to 3 adds small boost to magnitude
        exclaim_count = min(3, text.count("!"))
        if exclaim_count:
            factor = 1.0 + (0.06 * exclaim_count)  # small amplification
            compound = compound * factor

        # ALL CAPS emphasis: if many words are in ALL CAPS, increase magnitude
        words = [w for w in text.split() if w.isalpha()]
        if words:
            all_caps = sum(1 for w in text.split() if w.isalpha() and w.isupper())
            ratio = all_caps / len(words)
            if ratio > 0.35:
                compound = compound * 1.12  # modest boost for shouting

        # final safe cap to [-1, 1]
        if compound > 1.0:
            compound = 1.0
        if compound < -1.0:
            compound = -1.0

        # label thresholds retained from VADER
        if compound >= 0.05:
            label = "positive"
        elif compound <= -0.05:
            label = "negative"
        else:
            label = "neutral"

        return compound, label