# Hessa AI Marketing Studio — MVP Test Plan

**Source Specification:** Software Requirements Specification v1.0 (Sections 10, 11, 12, 14, 15, 20)  
**Test Framework:** `pytest` (automated unit/service/validation/export tests) + controlled live Gemini API scenarios + manual UI acceptance verification

---

## 1. Test Objectives & Scope

Verify that the **Hessa AI Marketing Studio** MVP satisfies all **P0** and **P1** functional requirements, business rules (`BR-001`–`BR-015`), error-handling behaviors (`ERR-01`–`ERR-14`), security controls (`NFR-007`–`NFR-015`), and acceptance checklist criteria (Section 20) within the 48-hour delivery window.

---

## 2. Test Pyramid & Automated Test Suites (`tests/`)

| Test File | Scope | Dependencies |
| --- | --- | --- |
| `tests/test_campaign.py` | Prompt construction, campaign config validation, Pydantic schema parsing, bounded retry logic, mock/live Gemini client error handling (`ERR-01`–`ERR-10`) | Mocked `google-genai` client + Pydantic models |
| `tests/test_validation.py` | Deterministic factual checks (price, currency, discount/promo claims, missing product fields, bilingual completeness), quality score formula `Q`, critical-error override (`BR-011`) | `validation_service`, `models/` |
| `tests/test_calendar.py` | Calendar duration matching (`3`, `7`, `14`), chronological ordering, start-date calculation, single-item regeneration preservation, status transitions (`Draft` -> `Reviewed` -> `Approved`) | `calendar_service`, `session_manager` |
| `tests/test_export.py` | UTF-8 BOM CSV output, Arabic character preservation, CSV formula-injection neutralization (`=`, `+`, `-`, `@`, `\t`, `\r`), JSON export integrity, review status & product source attribution | `export_service` |

---

## 3. Functional Test Matrix (`TC-001` through `TC-020`)

| Test ID | Scenario | Test Type | Setup / Input | Expected Result | Linked Req / Rule |
| --- | --- | --- | --- | --- | --- |
| **TC-001** | Load valid product dataset | Automated + UI | Load `data/products.json` (`>= 10` products) | All valid records load cleanly; invalid JSON/fields caught cleanly | `FR-016`, `FR-017` |
| **TC-002** | Select a product | Automated + UI | Select product `HF001` | Full verified product context stored in session and injected into prompt | `FR-020`, `FR-021` |
| **TC-003** | Generate 7-day campaign | Integration / Mocked + Live | Duration = `7`, valid product & config | Campaign strategy + exactly `7` calendar items returned (`< 60s`) | `FR-029`, `BR-006`, `NFR-003` |
| **TC-004** | Generate 3-day campaign | Integration / Mocked + Live | Duration = `3`, valid product & config | Campaign strategy + exactly `3` calendar items returned | `FR-029`, `BR-006` |
| **TC-005** | Select bilingual mode | Automated + Live | Language = `bilingual` | Every calendar item has non-empty `caption_english` and `caption_arabic` | `FR-031`, `FR-041`, `FR-042`, `ERR-12` |
| **TC-006** | Select English-only mode | Automated + Live | Language = `English` | `caption_english` populated; Arabic not required | `FR-031`, `FR-041` |
| **TC-007** | Change campaign objective | Automated + Live | Objective = `Boutique visits` vs `Product discovery` | Prompt reflects new objective; generated strategy & CTAs align | `FR-027`, `FR-034`, `FR-037` |
| **TC-008** | Change target audience | Automated + Live | Audience = `UAE bridal shoppers` | Prompt includes audience; generated messaging reflects selection | `FR-028` |
| **TC-009** | Generate Reel concept | Automated + Live | Format includes `Reel` | `reel_script` includes duration, hook, scenes, camera, overlays, audio, CTA | `FR-053`–`FR-060` |
| **TC-010** | Regenerate one caption | Automated + Mocked | Regenerate day 3 with revision instruction | Day 3 updated (`< 20s` live); days 1–2 & 4–7 unchanged | `FR-048`, `FR-052`, `NFR-004` |
| **TC-011** | Edit generated caption | Automated + UI | Edit Day 1 English/Arabic caption manually | Changes persist in session state; `updated_at` & edit count increment | `FR-050`, `FR-096` |
| **TC-012** | Generate incorrect price | Automated Unit | Product price `1850 AED`; AI text mentions `1200 AED` or `AED 999` | Validation flags price mismatch and sets `critical_error = True` | `FR-075`, `BR-001`, `ERR-11` |
| **TC-013** | Generate unsupported discount | Automated Unit | Text contains `20% off`, `flash sale`, or `promo code` | Validation flags unsupported promotional claim; `critical_error = True` | `FR-077`, `BR-003`, `ERR-11` |
| **TC-014** | Receive invalid JSON | Automated Unit | Mock AI returns malformed JSON twice, then valid JSON (or fails 3rd) | System retries up to 2 times (`ERR-08`); rejects invalid output without crash | `NFR-016`, `NFR-018`, `ERR-08` |
| **TC-015** | Simulate API timeout / failure | Automated Unit | Mock `TimeoutError` / quota `429` / missing API key | Clear message (`ERR-03`..`ERR-07`); user inputs & prior session preserved | `NFR-017`, `NFR-019`, `NFR-020` |
| **TC-016** | Export bilingual calendar | Automated + UI | Export 7-day bilingual calendar to CSV | UTF-8 BOM CSV downloads `< 3s`; Arabic text intact when opened in Excel/Python | `FR-085`, `FR-086`, `NFR-005` |
| **TC-017** | Approve valid content | Automated + UI | Quality review passes (`critical_error == False`) & user clicks Approve | `review_status` updates to `approved`; `human_approved = True` | `FR-084`, `BR-010` |
| **TC-018** | Approve critically invalid content | Automated + UI | `critical_error == True` (e.g., wrong price / discount) | Approve button disabled / blocked in service layer; error banner shown | `BR-011`, `FR-084` |
| **TC-019** | Enter malicious spreadsheet formula | Automated Unit | Caption or title starts with `=CMD(...)`, `+1+1`, `-2+3`, `@SUM(A1)` | Exported CSV neutralizes cell (prefixed with `'`) | `NFR-015` |
| **TC-020** | Inspect public repository | Automated / Static check | Scan repo & `.gitignore` for API keys (`AIza...`, `.env`) | Zero secrets in tracked files; `.env` ignored; `.env.example` placeholder only | `NFR-007`, `NFR-008` |

---

## 4. Error Handling & Edge-Case Verification (`ERR-01`–`ERR-14`)

- **ERR-01 / ERR-02:** Campaign Studio blocks submission when no product is selected or duration is not in `{3, 7, 14}`.
- **ERR-03 / ERR-04 / ERR-05 / ERR-06 / ERR-07:** `ai_client.py` maps missing key, auth error, 429 quota error, network failure, and 90s timeout to distinct typed errors displayed cleanly in UI without clearing form state.
- **ERR-08 / ERR-09 / ERR-10:** Pydantic validation enforces required fields and `len(content_calendar) == campaign_duration`; mismatch triggers bounded correction retry (max 2 attempts).
- **ERR-11 / ERR-12:** `validation_service.py` detects unsupported price/material/discount claims and missing Arabic captions in bilingual mode.
- **ERR-13 / ERR-14:** Export errors retain campaign state and offer retry; missing/unverified product metadata flags verification warning.

---

## 5. Controlled AI Evaluation Scenarios (Section 14.3)

Run against live Gemini API before final demonstration and record measured results in a report:

| Scenario | Objective | Duration | Language | Target Metrics to Record |
| --- | --- | --- | --- | --- |
| **Scenario A** | Product discovery | 7 days | Bilingual | `generation_time`, item count (`7`), factual errors (`0`), `Q >= 80`, Arabic accuracy, manual edits |
| **Scenario B** | Brand awareness | 3 days | English | `generation_time`, item count (`3`), factual errors (`0`), `Q >= 80`, manual edits |
| **Scenario C** | Collection launch / promotion | 7 days | Bilingual | `generation_time`, item count (`7`), factual errors (`0`), `Q >= 80`, Arabic accuracy, manual edits |

---

## 6. Acceptance Targets (Section 15.3 & Section 20)

- **Time reduction ($P_s$):** `>= 60%` in controlled test comparisons
- **Verified product price accuracy:** `100%`
- **Required output field completeness:** `100%`
- **Calendar duration accuracy:** `100%`
- **Brand tone evaluation:** `>= 80 / 100`
- **Bilingual output completeness:** `100%` when bilingual mode selected
- **Critical unsupported claims in approved content:** `0`
- **CSV export success & Arabic integrity:** `100%` across acceptance tests
- **Security hygiene:** `0` committed secrets, `0` unescaped CSV formula payloads, `0` `eval`/`exec` calls on AI output
