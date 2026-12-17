# Hessa AI Marketing Studio

An AI-powered luxury modest-fashion marketing workspace built for **Hessa Falasi Boutique** using **Streamlit**, **Python 3.12**, **Pydantic**, and the **Google Gen AI SDK (Gemini)**.

## Key Features

- **Workspace Overview (`UI-01`):** KPI cards, recent session campaigns, and one-click cached offline demo campaign loader.
- **Brand Knowledge Base (`UI-09`):** Editable brand identity, tone of voice, target markets, prohibited claims, and public source URLs injected into every prompt.
- **Verified Product Library (`UI-02`):** 12 publicly verified Hessa Falasi product records (`data/products.json`) with search, category filter, and manual add/update forms (unknown fields remain `null`).
- **AI Campaign Studio (`UI-03`):** Context-grounded strategy, key messages, organic KPIs, and structured 3-, 7-, or 14-day Instagram deliverables.
- **AI Content & Creative Studios (`UI-04`, `UI-05`):** English + right-to-left (RTL) Arabic copy editing, caption length variations, single-item regeneration, Reel scene scripts, Carousel slide plans, and Story sequences.
- **Content Calendar & Safe Export (`UI-06`):** Chronological table/card schedule, configurable start date, status workflow, and Excel-ready UTF-8 BOM CSV (with formula-injection neutralization) + JSON export.
- **Brand Quality Checker (`UI-07`):** Deterministic verification of prices, discounts, urgency claims, and Arabic completeness paired with weighted quality scoring ($Q = 0.30F + 0.25B + 0.20L + 0.15R + 0.10C$) and a mandatory human approval gate.
- **Productivity Evaluation (`UI-08`):** Session timing metrics, manual correction tracking, and interactive $T_s$ / $P_s$ time-savings calculator.

## Local Setup

```powershell
git clone <repository-url>
cd hessa-ai-marketing-studio
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit .env and add your GEMINI_API_KEY
streamlit run app.py
```

## Running Tests

```powershell
.\venv\Scripts\pytest.exe -v
```

## Documentation

- [User Stories](docs/user_stories.md)
- [MVP Test Plan](docs/test_plan.md)
- [Brand Audit](docs/brand_audit.md)
- [Architecture Overview](docs/architecture.md)
- [Live Demonstration Guide](docs/demonstration_guide.md)
