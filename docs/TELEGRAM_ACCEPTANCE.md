# Real Telegram staging acceptance

Use this guide after hosted tests pass for the source on the staging server. Mocked CI proves
the internal flows; it does not prove Telegram delivery, provider accuracy or actual billing.
Use a dedicated test bot/account and synthetic content. Keep secrets and customer data out of
evidence. Deployment and paid launch are separate decisions.

## Before the journey

Record `git rev-parse HEAD`, deployment method and the hosted workflow link for that source.
Inspect the existing installation before making runtime changes. With an existing Compose setup:

```bash
docker compose ps -a
curl --fail http://127.0.0.1:8000/health
```

Check migration success and API/bot/worker health. For a uv/systemd installation, inspect its
actual units and equivalent health endpoint. Do not start a second polling process for the
same bot. Configure Telegram/admin IDs and AI credentials/rates privately according to README;
never paste `.env` or tokens into a report. AI services remain disabled until the operator enables
them with `/enable SERVICE_SLUG` on this test installation.

## Customer journeys

### Sequential editing qualification and worker source

Qualify text editing before moving to summary. Use the existing isolated runner on
the reviewed installation with `editing_proofread editing_rewrite`, retaining its
current production-provider pause requirement. The wrapper never pauses/resumes
production automatically. A staging installation avoids interrupting live work.

The runner now compares effective worker files with a clean checkout manifest
before creating the acceptance database and again inside the actual execution
container before migrations or provider calls. A mismatch stops the run; inspect
the selected Compose worker image and rebuild it through the deployment procedure.
Do not bypass the check or mount all current application files over an old image.

Retain `source-commit.txt`, `source-manifest.json` and `source-verification.json`
from the results ZIP. They bind the effective application/migration source and
dependency/build declaration files to the checkout. They do not prove installed
dependency versions, system libraries, deployment health or professional quality.
Earlier ZIPs containing only `source-commit.txt` identify the checkout, not the
source of the worker image; artifact hashes alone do not close that gap.

Review both returned `revision.txt` and `changes.txt` against each original. Check
actual corrections, formal Arabic register, names, negations, uncertainty, amounts,
leading zeros, recipient/copy addresses and deadlines. Editing v3 retains protected
numeric/contact order; a reordered but otherwise faithful clause may require the
existing repair. This literal check cannot prove semantic fidelity by itself.
Inspect delivery and opening on the target Telegram/mobile client. Record actual
provider calls/cost assumptions and final reserved credit. Mark editing qualified
only after these checks, not from a passing mocked CI run.

First send `/start` from the test customer. From the administrator account, use
`/addbalance TEST_USER_ID 50` to issue test credit, then record `/balance TEST_USER_ID`.
The placeholder is the dedicated customer's numeric Telegram ID. This is test credit.

| Case | Customer action | Acceptance |
| --- | --- | --- |
| Echo | Select echo, enter `Acceptance 123`, confirm | Exact text returned; available decreases by the displayed price; reserved returns to zero |
| English UI | Use `/lang`, select English, reopen services/balance | Preference persists after `/start`; menus, prompts and delivery envelope are English |
| Professional Word | Send content → Word → purchase confirmation; test a letter, short note, report and bilingual records with 00123, 125.50 and a date | No mode/title question; meaningful organization without filler or invented facts; editable sections/lists/tables where useful; exact supplied IDs/dates/amounts. Compare against source, not merely whether the file opens |
| Multipage Word | Supply repeated records that warrant a table and long prose | Repeated table headers, readable wrapped cells, correct RTL/LTR, no clipped rows/blank terminal page; inspect every page in Word or LibreOffice |
| Literal Word | Put `بدون تعديل النص` or `Keep text unchanged` on the first line, followed by the body; select Word and confirm | Only directive omitted; exact body/blank lines/leading zeros preserved, apart from normalized line endings; no generated title or provider/cost-usage records. Embedded/partial phrases do not switch modes; empty body rejected before reservation |
| Direct PDF | Text-to-pdf → direct; test a short title and No title using the same sample | Arabic/English readable, words/numbers and blank lines preserved; display whitespace/reflow may differ; heading absent when skipped; no provider/cost-usage records |
| Disabled provider | In staging only, use disabled/paused AI with an enabled mixed service | Direct Word/PDF work; AI organization and Excel reject before credit reservation; never change production credentials to test this |
| Excel | Select text-to-office → Excel; provide Arabic/English records with 00123, 0, 125.50, an explicit Gregorian date/percentage, missing and duplicate data | Native editable `Records` table; visible title, numeric/date/percentage types where unambiguous, source rows/notes intact. Blank is not zero; duplicate rows retained; title/header/customer formulas remain safe text. Edit/save/reopen in Excel; inspect print layout and compare every record with source |
| PowerPoint | Select text-to-pptx; provide a short presentation brief | Delivers an editable PPTX and matching PDF in one order. Review each slide and PDF page, including Arabic reading order, exact dates, and the Telegram mobile preview |
| PDF | Select text-to-pdf; provide an Arabic/English report | Opens as PDF; inspect Arabic shaping, mixed text, page breaks and font coverage |
| PDF to Word | Upload a fully text-based sample PDF | DOCX is editable and preserves extracted facts; original layout, images and tables are outside this service |
| Rejected PDF | Upload a blank, encrypted or mixed text/scanned sample | No output file; clear failure; no net credit charge; reserved returns to zero |
| OCR | Try clear Arabic/English images, then an unreadable image | Clear text matches source; unreadable input fails honestly and releases reservation |
| Bottom navigation | Use Services, My orders, Credit, Help and Home during intake | Navigation is not saved as content; draft remains resumable; keyboard has two columns |
| Language during intake | Enter the first field, switch language, then resume | Entered content is preserved; current question and persistent keyboard use the selected language |
| Support during intake | Open support, send a synthetic question, return to draft | Existing draft and prompt index survive; navigation labels are not forwarded to support |
| Order history | Submit two test orders; open My orders and refresh details | Only own orders appear, newest first; current status, original price and Saudi timestamp are correct |
| Confirmation via history | Open a waiting-for-approval order in My orders; approve or reject | Existing order resumes or releases its reservation once; repeated controls cannot settle twice |
| Cancel | Cancel a draft before confirmation | No order charge; old confirmation buttons cannot submit it |
| Confirmation replay | Tap an old confirmation again after completion | No second financial charge; old control is rejected safely |

Word uses AI organization automatically; PDF retains its explicit AI choice. Both paths keep the displayed
service price. Direct mode is not a free-service switch. Restart old version-1 drafts after upgrading.

Inspect each balance using `/balance TEST_USER_ID`. No successful case may capture before
required delivery; no failed case may leave an ordinary customer reservation stranded.
For a provider call of unknown cost, operational budget reconciliation is separate from the
customer's released reservation.

Apply [service-specific output quality gates](OUTPUT_QUALITY.md). Office editability is required
for DOCX/XLSX/PPTX; PDF is fixed-layout. A basic bullet deck or extracted-text DOCX must not be
advertised as supporting unimplemented charts, original layout or table reconstruction.

## Recovery and evidence

Use the disposable integration suite for forced transport failure, retries and financial
concurrency. Do not induce failures in production to run this checklist. Any staging restart
test must preserve volumes and use the existing deployment procedure and backup plan.

For each case retain source SHA, timestamp, service slug, order ID, PASS/FAIL/NOT RUN,
file-open result, final available/reserved amounts and sanitized notes. Record actual provider
model/rate assumptions separately; configured cost calculations are not supplier invoices.
Inspect temporary-file cleanup without retaining test document contents in the engineering log.
At-least-once external delivery can duplicate a message across a send/commit crash; settlement
must remain idempotent. Finish with the operational backup/restore checks in OPERATIONS.md.
