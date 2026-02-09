# VADER Sentiment Analysis Project

This project implements sentiment analysis using the VADER (Valence Aware Dictionary and sEntiment Reasoner) sentiment analysis tool. It provides a simple way to analyze the sentiment of text data.

## Project Structure

```
vader-sentiment-python
├── src
│   ├── app.py
│   ├── sentiment
│   │   ├── __init__.py
│   │   ├── analyzer.py
│   │   └── utils.py
│   └── data
│       └── sample_texts.csv
├── tests
│   └── test_analyzer.py
├── requirements.txt
├── pyproject.toml
├── .gitignore
└── README.md
```

## Installation

To set up the project, clone the repository and install the required dependencies:

```bash
git clone <repository-url>
cd vader-sentiment-python
pip install -r requirements.txt
```

## Usage

1. Prepare your text data in a CSV file format and place it in the `src/data` directory.
2. Run the application using:

```bash
python src/app.py
```

3. The application will load the text data and analyze the sentiment using VADER.

## Testing

To run the unit tests for the SentimentAnalyzer class, execute:

```bash
pytest tests/test_analyzer.py
```

## License

This project is licensed under the MIT License. See the LICENSE file for more details.

# VADER Sentiment GUI (Tkinter)

Desktop app for quick sentiment analysis using VADER with a modern Tkinter GUI.

## Project description

This project provides a small desktop application and a CLI to analyze text sentiment using the VADER sentiment engine. It includes:
- A Tkinter GUI with a resizable layout, history of analyses, and summary charts (matplotlib).
- A lightweight CLI for batch processing CSV files.
- An improved analyzer with preprocessing (contraction expansion, URL/mention removal, emoticon handling, elongation normalization), a small custom lexicon, and clause weighting for better accuracy.

## Features

- Analyze single texts or multiple lines.
- Load a CSV (expects a `text` column) and analyze all rows.
- Results table with compound score and label (positive / neutral / negative).
- Analysis history with timestamps.
- Export results to CSV.
- Summary charts: sentiment distribution and compound-score histogram (requires matplotlib).
- Light / dark theme toggle, fullscreen support, and keyboard shortcuts (F11 to toggle fullscreen, Esc to exit).

## Quick start (Windows PowerShell)

1. Open PowerShell in the project root:
   cd "C:\Users\C204-16.C204-16\Documents\Fetesio\SENTIMENTANALYSIS\vader-sentiment-python-1"

2. Create & activate virtual environment:
   ```powershell
   py -3 -m venv .venv
   Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process -Force
   . .venv\Scripts\Activate.ps1
   ```

3. Install dependencies:
   ```powershell
   python -m pip install --upgrade pip
   pip install vaderSentiment pandas matplotlib
   ```

4. Run the GUI:
   ```powershell
   python src\gui.py
   ```

5. CLI usage (analyze CSV or single file):
   ```powershell
   python src\app.py
   ```

## CSV format

CSV should contain a `text` column. Example:

```csv
id,text
1,"I love this product!"
2,"This is terrible."
```

If the file has no `text` column, the loader will try to iterate rows.

## Files of interest

- src/gui.py — main Tkinter GUI (history, charts, export)
- src/sentiment/analyzer.py — improved sentiment analyzer and preprocessing
- src/sentiment/utils.py — CSV loader (expects `text` column)
- src/app.py — CLI
- src/data/sample_texts.csv — sample data

## Troubleshooting

- If the GUI complains about matplotlib, install it in the active venv:
  pip install matplotlib
- If activation fails in PowerShell, use the batch script in cmd:
  .venv\Scripts\activate.bat
- Run the app from the project root so package imports (src/) resolve.

## Development notes

- The analyzer extends VADER's lexicon at runtime with a small set of colloquial tokens and emoticons.
- Clause-weighting gives more weight to clauses after contrast words (e.g., "but"), improving label accuracy for compound sentences.
- The GUI stores analysis history in memory only; export results to persist data.
