# System Architecture — Hessa AI Marketing Studio

## 1. Layered Design

1. **Presentation Layer (`app.py`, `pages/`, `components/`, `assets/styles.css`):**
   - Multi-page Streamlit workspace (`UI-01` through `UI-09`) styled in an editorial luxury palette (Ivory `#F7F4EF`, Charcoal `#1C1C1C`, Champagne `#B6A184`, Taupe `#6F6258`, White `#FFFFFF`) with right-to-left Arabic rendering.
2. **State & Configuration Layer (`core/`):**
   - `config.py` loads `GEMINI_API_KEY` and `GEMINI_MODEL` from `.env` or Streamlit secrets.
   - `session_manager.py` preserves products, brand settings, active campaigns, quality reviews, and manual edit metrics in `st.session_state`.
3. **Domain & Validation Models (`models/`):**
   - Pydantic v2 models enforce required product fields, currency-with-price rules, calendar durations (`3`, `7`, `14`), and weighted quality scores (`Q = 0.30F + 0.25B + 0.20L + 0.15R + 0.10C`).
4. **Prompt Layer (`prompts/`):**
   - Isolated prompt builders separate system role, brand context, verified product ground truth, and revision rules from UI components (`NFR-030`).
5. **Service & AI Engine Layer (`services/`):**
   - `ai_client.py` communicates with Google Gemini via `google-genai` structured JSON output, bounded retries (`max_retries = 2`), 90s timeout, and typed error mapping (`ERR-03`–`ERR-09`).
   - `validation_service.py` combines deterministic factual checks (prices, discounts, urgency, Arabic script presence) with optional low-temperature AI brand evaluation.
   - `export_service.py` neutralizes spreadsheet formula injection (`NFR-015`) and outputs UTF-8 BOM CSV (`utf-8-sig`) and JSON.
6. **Knowledge Base (`data/`):**
   - `brand_profile.json`, `products.json` (`>= 10` verified records), and `sample_campaign.json` (offline fallback).
