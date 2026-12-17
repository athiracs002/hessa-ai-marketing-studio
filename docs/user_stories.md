# Hessa AI Marketing Studio — Detailed User Stories

**Source Specification:** Software Requirements Specification v1.0 (`Hessa AI Marketing Studio`)  
**Target Organization:** Hessa Falasi Boutique  
**Scope:** MVP (P0 mandatory + P1 priority enhancements, with P2 noted as future/optional)

---

## Persona Reference (Section 2.3)

| Code | User Class | Primary Focus |
| --- | --- | --- |
| **ME** | Marketing Executive | Campaign generation, bilingual social content, exports |
| **SMM** | Social Media Manager | Content calendar, publishing dates, status workflow |
| **CD** | Creative Designer | Reel scripts, scene breakdowns, photography & carousel briefs |
| **MM** | Marketing Manager | Brand review, factual validation, human approval |
| **SA** | System Administrator | Brand knowledge base, product library, API & environment config |

---

## Epic 1: Dashboard & Workspace Overview (`MOD-01`, `UI-01`)

### US-001: View Workspace Overview & Navigate Modules
- **Priority:** P0 (`FR-003`, `FR-004`)
- **As a** Marketing Executive, **I want** a centralized dashboard showing available products and sidebar navigation to every studio module, **so that** I can start or resume marketing workflows quickly.
- **Acceptance Criteria:**
  - Sidebar navigation provides direct links to: Overview, Product Library, Campaign Studio, Content Studio, Creative Studio, Content Calendar, Brand Review, Productivity, and Brand Settings.
  - Overview displays the count of loaded products from `data/products.json` (`FR-003`) and provides a `+ New campaign` action leading to Campaign Studio.
  - Warm-start initial load completes within 5 seconds (`NFR-001`).

### US-002: Monitor Session Campaign & Review Metrics
- **Priority:** P1 (`FR-001`, `FR-002`, `FR-005`, `FR-006`, `FR-007`)
- **As a** Marketing Manager, **I want** to see session campaign counts, generated content item counts, review statuses, AI generation durations, and recent campaigns on the dashboard, **so that** I can track studio output at a glance.
- **Acceptance Criteria:**
  - KPI cards display total session campaigns, total generated content items, available products, and approved items.
  - Recent campaigns list shows campaign title, duration/type summary, measured generation time (seconds), and review status badge (Draft / Under review / Approved) using text + visual cues (`NFR-028`).
  - When no campaigns have been generated yet in the session, an informative empty state is shown (with optional clearly labeled cached demo campaign loader).

---

## Epic 2: Brand Knowledge Base (`MOD-02`, `UI-09`)

### US-003: Maintain & Inject Brand Identity Context
- **Priority:** P0 (`FR-008`–`FR-012`, `FR-014`, `FR-015`)
- **As a** System Administrator, **I want** the boutique's brand identity, tone of voice, target markets, supported languages, prohibited claims, and public source URLs stored in a structured profile, **so that** every AI prompt is grounded in Hessa Falasi's luxury positioning.
- **Acceptance Criteria:**
  - `data/brand_profile.json` stores brand name, description, brand personality, marketing tone, primary/secondary markets (UAE, GCC), languages (English, Arabic), communication style, prohibited marketing claims, and public source URLs.
  - All AI generation services (`campaign_service`, `content_service`, `creative_service`, `validation_service`) automatically include the active brand context in prompts (`FR-014`).

### US-004: Edit Brand Guidelines in Workspace
- **Priority:** P1 (`FR-013`)
- **As a** System Administrator, **I want** to review and edit brand tone, target audience descriptions, and restricted claims in Brand Settings, **so that** marketing outputs adapt as brand guidelines evolve.
- **Acceptance Criteria:**
  - Brand Settings UI displays all brand profile fields and source URLs clearly.
  - Edits validate required fields (`NFR-011`), update session state immediately, and persist cleanly (with option to reset to default `brand_profile.json`).

---

## Epic 3: Product Library (`MOD-03`, `UI-02`)

### US-005: Browse & Inspect Verified Products
- **Priority:** P0 (`FR-016`, `FR-017`, `FR-020`, `FR-021`, `FR-022`)
- **As a** Marketing Executive, **I want** to view verified product cards with attributes, source URLs, and verification dates, **so that** I can select an accurate product for a campaign.
- **Acceptance Criteria:**
  - Products load from `data/products.json` (`>= 10` verified records for MVP acceptance).
  - Each product displays required fields (`product_id`, `product_name`, `category`, `description`, `product_url`, `verification_date`) and optional fields (`collection`, `price`, `currency`, `colour`, `material`, `image_url`) when present.
  - Unknown/missing attributes remain empty/null and are never fabricated (`BR-002`).
  - Clicking "Select for Campaign" stores the product in session state (`FR-020`) and links directly to Campaign Studio.

### US-006: Search & Filter Products
- **Priority:** P1 (`FR-018`, `FR-019`)
- **As a** Marketing Executive, **I want** to search products by name and filter by category, **so that** I can locate the target item within 1 second (`NFR-002`).
- **Acceptance Criteria:**
  - Search input filters products case-insensitively by product name (and optionally ID/collection) in real time (`< 1s`).
  - Category dropdown filters by all available categories plus "All".

### US-007: Add or Update Product Records Manually
- **Priority:** P1 (`FR-023`, `FR-024`)
- **As a** System Administrator, **I want** to manually add or update product records in the Product Library, **so that** new seasonal pieces can be marketed without editing JSON files directly.
- **Acceptance Criteria:**
  - Form validates required attributes (`product_id`, `product_name`, `category`, `description`, `product_url`, `verification_date`) and requires `currency` whenever `price` is supplied.
  - Added or updated products validate via Pydantic `Product` model and become immediately selectable for campaigns.

---

## Epic 4: AI Campaign Studio (`MOD-04`, `UI-03`)

### US-008: Configure & Generate a Structured AI Marketing Campaign
- **Priority:** P0 (`FR-026`–`FR-031`, `FR-033`–`FR-037`, `FR-039`, `FR-040`, `UC-01`)
- **As a** Marketing Executive, **I want** to select a product and configure objective, target audience, duration (3, 7, or 14 days), language (English, Arabic, bilingual), and tone to generate a complete AI campaign strategy, **so that** I can replace hours of manual planning.
- **Acceptance Criteria:**
  - Submitting without a selected product triggers `ERR-01` requesting product selection.
  - Supported durations are strictly `3`, `7`, or `14` days (`ERR-02` otherwise).
  - Prompt combines system role, brand context, verified product context, user requirements, restrictions, and strict JSON output schema.
  - Loading feedback (`NFR-024`) displays while Gemini API processes; generation targets `< 60s` for a 7-day campaign (`NFR-003`), with a 90s timeout (`ERR-07`) and up to 2 bounded retries on invalid JSON (`ERR-08`).
  - Generated campaign includes `campaign_name`, `strategy`, `key_messages`, recommended content formats, CTA strategy, and a `content_calendar` whose item count matches `duration` (`BR-006`, `ERR-10`).
  - Campaign is preserved in `st.session_state` (`FR-040`); API errors preserve all form inputs and offer retry (`NFR-019`).
  - All generated items start with `review_status = "draft"` (`BR-009`).

### US-009: Configure Campaign Theme & View Recommended KPIs
- **Priority:** P1 (`FR-032`, `FR-038`)
- **As a** Marketing Executive, **I want** to select a campaign theme (Product launch, Seasonal campaign, Craftsmanship, Lifestyle, Custom) and receive recommended KPIs, **so that** the strategy aligns with boutique goals without inventing unverified performance promises.
- **Acceptance Criteria:**
  - Theme selector influences prompt instructions and campaign strategy.
  - Recommended KPIs focus on measurable organic metrics (e.g., product page visits, content saves, profile visits) without fabricating sales/analytics claims (`BR-015`).

---

## Epic 5: AI Content Studio (`MOD-05`, `UI-04`)

### US-010: Review, Edit & Copy Bilingual Social Media Captions
- **Priority:** P0 (`FR-041`–`FR-044`, `FR-049`–`FR-051`)
- **As a** Marketing Executive, **I want** to inspect, manually edit, and copy English captions, Arabic captions (with RTL display), hashtags, and calls to action per campaign day, **so that** copy is accurate and ready for review.
- **Acceptance Criteria:**
  - Bilingual campaigns generate both `caption_english` and `caption_arabic` (`FR-041`, `FR-042`), conveying equivalent marketing messages (`BR-005`).
  - Arabic text renders right-to-left (`dir="rtl"`) cleanly (`NFR-027`).
  - Every item includes at least one hashtag (`FR-043`) and a relevant CTA (`FR-044`, `BR-008`).
  - Manual edits update the item in session state immediately, update `updated_at`, and increment the manual corrections counter (`FR-096`).
  - Copy controls allow one-click copying of English/Arabic captions and hashtags (`FR-049`).

### US-011: Generate Variations, Configure Length & Regenerate Single Items
- **Priority:** P1 (`FR-045`–`FR-048`, `FR-052`, `UC-04`)
- **As a** Marketing Executive, **I want** to request short-form or long-form caption variations and regenerate a single content item with custom revision instructions, **so that** I can refine specific posts without losing the rest of the campaign.
- **Acceptance Criteria:**
  - Caption length configuration (Short / Standard / Long-form) and alternative variation generation preserve verified product context (`FR-051`).
  - Regenerating a single item targets `< 20s` (`NFR-004`) and leaves all other calendar items untouched (`FR-052`).

---

## Epic 6: AI Creative Studio (`MOD-06`, `UI-05`)

### US-012: Generate & Review Actionable Reel, Story & Photography Directions
- **Priority:** P0 (`FR-053`, `FR-057`, `FR-058`) & P1 (`FR-054`–`FR-056`, `FR-059`–`FR-061`)
- **As a** Creative Designer, **I want** structured creative briefs including Reel hooks, scene-by-scene visual directions, camera framing, audio mood, text overlays, Story sequences, and carousel slide concepts, **so that** production shoots can execute directly from AI briefs.
- **Acceptance Criteria:**
  - Reel items display full `reel_script` fields: title, objective, duration (seconds), hook, sequential scene breakdown, camera direction, text overlays, audio direction, supporting caption, and CTA.
  - Carousel items display slide-by-slide concepts (`carousel_slides`); Story and Post items include actionable photography and visual directions.
  - Designers can generate or regenerate a detailed creative brief for any campaign item without altering unrelated items.

---

## Epic 7: Content Calendar (`MOD-07`, `UI-06`)

### US-013: View & Manage Chronological Publishing Schedule
- **Priority:** P0 (`FR-062`–`FR-067`, `FR-071`, `UC-02`) & P1 (`FR-068`–`FR-070`, `FR-072`)
- **As a** Social Media Manager, **I want** to view the entire campaign in chronological table or card view, set a campaign start date, adjust publishing dates, edit items, regenerate a day's item, and update review statuses, **so that** the publishing schedule is organized and export-ready.
- **Acceptance Criteria:**
  - Calendar contains exactly `3`, `7`, or `14` items matching campaign duration (`BR-006`).
  - Each item displays day number, publishing date (computed from configurable start date), format (`Post`, `Reel`, `Story`, `Carousel`), objective (`BR-007`), title, and review status (`Draft`, `Reviewed`, `Approved`).
  - Toggle switches smoothly between Table view and Card view (`FR-066`).
  - Updating status to `Approved` is blocked if human approval requirements or critical error checks in `MOD-08` are not satisfied (`BR-010`, `BR-011`).
  - No automated publishing action exists (`BR-012`).

---

## Epic 8: Brand Quality Checker (`MOD-08`, `UI-07`)

### US-014: Run Deterministic Factual Checks & AI Brand Quality Evaluation
- **Priority:** P0 (`FR-073`–`FR-077`, `FR-083`, `FR-084`) & P1 (`FR-078`–`FR-082`, `UC-03`)
- **As a** Marketing Manager, **I want** automated validation against verified product data plus AI-assisted brand/language scoring before I approve content, **so that** hallucinations, wrong prices, and unapproved discounts never reach export as approved content.
- **Acceptance Criteria:**
  - Deterministic checks verify:
    1. Required fields present (`FR-073`) and calendar length matches duration (`FR-074`).
    2. Any price mentioned matches the product's verified `price` and `currency`, or flags an error if product price is missing/different (`FR-075`, `TC-012`).
    3. Any discount/promotional claim (e.g., `% off`, `sale`, `promo`, `discount`, `free shipping`) is flagged (`FR-077`, `TC-013`, `BR-003`).
    4. Product name / unsupported materials / unverified availability claims are flagged (`FR-076`, `ERR-11`).
    5. Bilingual items missing Arabic captions are flagged (`ERR-12`).
  - Scoring rubric computes `Q = 0.30*F + 0.25*B + 0.20*L + 0.15*R + 0.10*C` on a 0–100 scale with interpretation band (`90–100`, `75–89`, `60–74`, `<60`).
  - Any `critical_error == True` overrides `Q` and disables the "Approve" action (`FR-084`, `BR-011`, `TC-018`) until corrected (`FR-083`).
  - UI clearly notes that AI quality scores are advisory indicators (`Section 4.8`).

---

## Epic 9: Export Manager (`MOD-09`, `UI-06` / `UI-07`)

### US-015: Export Safe, UTF-8 Bilingual CSV & Strategy JSON
- **Priority:** P0 (`FR-085`, `FR-086`, `FR-089`, `FR-090`, `UC-05`) & P1 (`FR-087`, `FR-088`)
- **As a** Marketing Executive, **I want** to download the content calendar as an Excel-safe UTF-8 CSV and the campaign strategy as JSON (or export individual items), **so that** the team can share deliverables externally with full source attribution and review status.
- **Acceptance Criteria:**
  - CSV export completes within 3 seconds (`NFR-005`) using UTF-8 with BOM (`utf-8-sig`) so Arabic text renders properly in Excel (`FR-086`, `TC-016`).
  - Spreadsheet formula injection (`=`, `+`, `-`, `@`, tab, CR prefixes) is neutralized (e.g., prefixed with `'`) in all exported CSV cells (`NFR-015`, `TC-019`).
  - Exported data includes `review_status` (`FR-089`, identifying drafts clearly) and `product_id`, `product_url`, `verification_date` (`FR-090`, `BR-013`).
  - JSON export downloads full structured campaign + content + review metadata (`FR-087`).
  - On export failure (`ERR-13`), session state is preserved and a retry option is shown.

---

## Epic 10: Productivity Evaluation (`MOD-10`, `UI-08`)

### US-016: Measure AI Time Savings & Manual Correction Effort
- **Priority:** P0 (`FR-092`, `FR-093`) & P1 (`FR-094`–`FR-097`)
- **As a** Marketing Manager, **I want** the studio to record AI generation duration, generated item count, and manual edits, and compare AI-assisted workflow time against manual baseline time, **so that** I can quantify productivity gains for the office demonstration.
- **Acceptance Criteria:**
  - System automatically records `generation_time` (seconds), total generated items, and number of manual corrections (`FR-092`, `FR-093`, `FR-096`).
  - User can input manual preparation time ($T_m$), review/editing time, and monthly campaigns (`FR-094`).
  - System computes $T_s = T_m - T_a$ and $P_s = ((T_m - T_a) / T_m) \times 100$ (`Section 15.1`), handling $T_m \le 0$ safely without division-by-zero errors.
  - Displays clear comparison charts/metrics without claiming unverified sales or engagement lift (`Section 15.1`).
