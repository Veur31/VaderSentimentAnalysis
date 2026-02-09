import pathlib
from sentiment.analyzer import SentimentAnalyzer
from sentiment.utils import load_data

def main():
    # robust path: always resolve sample CSV next to this file
    SRC_DIR = pathlib.Path(__file__).resolve().parent
    csv_path = SRC_DIR / "data" / "sample_texts.csv"

    data = load_data(str(csv_path))

    # normalize to a list of text strings
    if hasattr(data, "columns") and "text" in data.columns:
        texts = data["text"].astype(str).tolist()
    elif hasattr(data, "__iter__") and not isinstance(data, str):
        texts = [str(x) for x in data]
    else:
        texts = [str(data)]

    analyzer = SentimentAnalyzer()

    for text in texts:
        score, sentiment_type = analyzer.analyze_sentiment(text)
        print(f'Text: {text}\nScore: {score}, Sentiment: {sentiment_type}\n')

if __name__ == '__main__':
    main()