# Context-Aware Personal Data Privacy Risk Assessment

**A Hybrid AI Framework for Context-Aware Personal Data Privacy Risk Assessment**
M.Sc. Dissertation-I Project (PAAML698) — Streamlit implementation

## What this system does

The user describes a **data-sharing scenario** (what data, shared with whom,
for what purpose, to which jurisdiction, for how long, under what consent),
and the system returns:

- A **risk score (0–100)** and **risk level** (Low / Medium / High)
- A breakdown of the **ML model's** contribution (Logistic Regression classifier
  trained on scenario data)
- A breakdown of the **rule engine's** contribution (deterministic rules
  linked to specific GDPR articles / DPDP Act, 2023 provisions)
- A plain-language **explanation** listing exactly which rules fired and why

This is the "hybrid" (ML + rules) and "context-aware" (score depends on the
full combination of attributes, not just data type alone) core contribution
of the dissertation.

## Research module

See `research/README.md` for the experiments, honest results, novelty position and
the expert-validation kit (`python -m research.expert_validation make-sheet`).

## What the UI looks like

No login: the app opens directly on the Dashboard. Sidebar:

- 🏠 **Dashboard**: overview and how it works.
- 🔍 **Assess Privacy Risk**: scenario form, risk gauge, ML / rule scores, explanation, ranked mitigations, PDF report.
- 📎 **Document Privacy Scanner**: upload PDF, DOCX, TXT, PNG, JPG or JPEG. Shows file name/type/pages, number and categories of identifiers (🔴 high, 🟠 medium, 🟡 low), Privacy Exposure level, risk score, why it is risky, recommended actions, a before/after redaction preview (original values hidden by default), and downloads: **Redacted PDF / DOCX / TXT / Image** (a real file of the same type) plus a PDF risk report. PDFs are processed page by page: pages with a text layer use it, pages without are OCR'd, so mixed PDFs work.
- 🛡️ **PII Scanner**: paste text; detects Aadhaar, PAN, passport / travel ID, phone, email, card, IFSC; redacted TXT download.
- 📊 **Risk History**: log of assessments with a stats strip and CSV download.
- 📄 **Reports**: PDF reports generated this session (session memory only).
- ℹ️ **About**: methodology, limitations, and deployed-vs-research distinction.

Redaction: PDFs get true redaction (text and scanned-image pixels under each identifier are removed and boxed in black); DOCX text is replaced inside the existing runs (tables, headers/footers, text boxes, hyperlink targets and author metadata included); images get black boxes over OCR-detected identifiers. After redacting, the copy is re-read and re-scanned and the result is shown. Known limits: text inside images embedded in a DOCX or in a text-based PDF page is not scanned, and OCR can misread characters.

> **Not legal advice.** Rules are risk factors inspired by privacy principles (e.g. GDPR, India's DPDP Act, 2023). A triggered rule is not a finding of non-compliance. "High-sensitivity data" is this project's own grouping; DPDP does not use GDPR Art.9's special-category scheme.

> **Deployed vs research.** The app uses the rule engine + Logistic Regression only. Conformal prediction, the stacked model and exact counterfactual search live in `research/` and are not integrated into the app (see `research/README.md`).

## Project folder structure

```
privacy-risk-ai/
├── app/
│   ├── streamlit_app.py        # entry point — registers pages (no login)
│   ├── report_store.py         # session-only list of generated reports
│   ├── ui_kit.py                # design system: CSS tokens, icon set, hero illustration
│   └── views/
│       ├── home.py              # landing page
│       ├── document_scan.py     # document privacy scanner + redacted downloads
│       ├── scan.py              # PII scanner (pasted text)
│       ├── reports.py           # session reports
│       ├── assessment.py        # main scoring tool
│       ├── history.py           # assessment log + stats
│       └── about.py             # methodology explainer
├── src/
│   ├── core/
│   │   ├── risk_engine.py      # Fuses ML + rule scores into final result
│   │   └── recommender.py      # Ranked mitigations + what-if re-scoring
│   ├── detection/
│   │   ├── pii_detector.py     # PAN / Aadhaar / phone / email / card / LinkedIn / DOB detection
│   │   ├── doc_extract.py      # per-page PDF text/OCR, DOCX, TXT, image extraction
│   │   ├── docx_utils.py       # shared DOCX XML helpers
│   │   └── redaction.py        # redacted PDF / DOCX / TXT / image output
│   └── reports/
│       └── pdf_report.py       # Downloadable PDF risk-assessment report
│   ├── ml/
│   │   ├── train.py            # Trains & saves the Logistic Regression classifier
│   │   └── classifier.py       # Loads model, exposes predict()
│   ├── rules/
│   │   └── policy_engine.py    # GDPR/DPDP-linked deterministic rules
│   └── utils/
│       └── schema.py           # Shared Scenario dataclass
├── data/
│   └── generate_data.py        # Synthetic training data generator
├── models/                     # Saved model + encoder (.joblib) — generated
├── tests/
│   └── test_*.py               # Pytest suite (run: pytest -q)
├── .streamlit/
│   └── config.toml             # Streamlit theme config
├── config.py                   # Central config: vocab, weights, paths
├── run_cli_demo.py             # Quick no-UI smoke test
├── requirements.txt
├── .gitignore
└── README.md
```

## How to run in VS Code

### 1. Open the project
Open the `privacy-risk-ai` folder in VS Code: **File → Open Folder…**

### 2. Create a virtual environment (recommended)
Open a terminal in VS Code (`` Ctrl+` ``) and run:

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
```

VS Code may prompt "Select Interpreter" — choose the `.venv` one.

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

OCR (for scanned PDF pages and images) needs the `tesseract` system binary, not just a Python package:
```bash
# Windows: install from https://github.com/UB-Mannheim/tesseract/wiki and add it to PATH
# macOS:   brew install tesseract
# Linux:   sudo apt-get install tesseract-ocr
```
If `tesseract` isn't installed, every other feature still works — only OCR on scanned PDFs/images will show an error asking for a clearer or text-based file.

### 4. (Optional) Generate data & train the model manually
The app auto-trains a model on first run if none exists, but you can do it
explicitly (useful to see accuracy metrics for your report):

```bash
python data/generate_data.py
python -m src.ml.train
```

### 5. Run the quick CLI smoke test
```bash
python run_cli_demo.py
```
You should see a risk score, level, and explanation printed to the terminal.

### 6. Launch the Streamlit app
```bash
streamlit run app/streamlit_app.py
```
This opens the app in your browser (usually `http://localhost:8501`).
Use the **Assess Privacy Risk** page to pick scenario attributes and click
**Assess Risk**. The **Risk History** page shows a running log of past
assessments (saved to `data/assessment_log.csv`), and **About** explains the scoring methodology for your report/demo.

### 7. Run the test suite
```bash
pytest -q
```

## Extending for Review-2 / IEEE paper

- **Add more rules**: edit `src/rules/policy_engine.py`, cite the exact
  GDPR article / DPDP Act section for each new rule.
- **Swap the ML model**: `src/ml/train.py` currently uses Logistic Regression;
  you can substitute a Gradient Boosting model, XGBoost, or a small neural
  net without touching the rest of the pipeline, since `classifier.py`
  only depends on `predict()`'s output shape.
- **Add SHAP explainability**: `src/ml/classifier.py` is the natural place
  to add a SHAP explainer for feature-level ML explanations to complement
  the rule-based explanations.
- **Adjust the ML/rule blend weight**: `ML_WEIGHT` / `RULE_WEIGHT` in
  `config.py`.
- **Replace synthetic data**: if you later get access to real
  incident/survey data, replace `data/generate_data.py`'s output with it —
  no other file needs to change as long as column names match
  `FEATURE_COLUMNS`.

## Notes on methodology (for your report)

- Ground-truth labels for training are currently **synthetic**, generated
  from domain heuristics with random noise (see docstring in
  `data/generate_data.py`) since no public scenario-level, ground-truth
  labelled privacy-risk dataset exists at this granularity. This should be
  stated explicitly as a limitation/threat-to-validity in your dissertation,
  with a suggested future direction of validating against expert-annotated
  or survey-based scenarios.
- The rule engine's point values are illustrative weights, not derived from
  a formal legal-risk quantification standard — cite them as an author-defined
  heuristic weighting inspired by the referenced regulations.
