# DistilBERT Project

A clean Python project structure for running DistilBERT models (like `distilbert-base-uncased`) using Hugging Face's `transformers` library.

## Setup Instructions

1. **Navigate to the project directory**:
   ```bash
   cd d:\DeveloperAI\DEVOLOPER\mlmodels\distilbert_project
   ```

2. **Create a virtual environment** (recommended to keep dependencies isolated):
   ```bash
   python -m venv venv
   .\venv\Scripts\activate
   ```

3. **Install the dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

You can run the main script to process a prompt. The script supports two common DistilBERT tasks: `sentiment-analysis` and `fill-mask`.

### 1. Sentiment Analysis (Default)
Classifies the input prompt.
```bash
python src/main.py --prompt "DistilBERT is a fantastic and fast model!"
```

### 2. Fill Mask
Predicts the missing word in a sentence (the prompt must contain `[MASK]`).
```bash
python src/main.py --task fill-mask --prompt "DistilBERT is a [MASK] and fast model!"
```
