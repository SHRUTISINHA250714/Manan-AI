# MANAN AI

**Understand the thinking behind every answer.**

A Class 10 student photographs a maths question and their attempt. MANAN AI finds the first line where the
student's solution changed, tests *why* with one carefully chosen question, teaches with up to four
different approaches, and only counts the topic as learned when the student solves a new problem with every
step checked. When nothing works, it says so plainly and writes a note for a teacher.

---

## 1. The problem, and the assumptions I made

The brief asks for an AI that helps a student understand **where their thinking broke down** and **reach the
correct solution**. I read that as two separate jobs. Finding the wrong line is easy for a computer. Finding the
*wrong belief* behind it, and changing it, is the hard part.

Where the brief was open, I chose:

| Question | Assumption |
|---|---|
| Which maths? | Class 10 (NCERT) **linear equations in one variable x**, with brackets and signs. Narrow on purpose: every step can be checked exactly. |
| Which language? | English only. |
| How much per session? | One question per session. |
| Accounts, storage? | None. Sessions live in memory; photos are read once and never stored. |
| The two students in the demo? | **Simulated.** They are rule-based policies (Section 4), labelled "simulated" everywhere in the app, the summary and the teacher note. |
| "Reach the correct solution" | The tutor never shows the answer. The student repairs their own line, then proves it on a new problem. |

## 2. Why not the obvious approach

There are two obvious approaches, and both fall short of the brief:

- **Solve and explain.** Photo-solver apps show a correct worked solution. The student learns *that* they were
  wrong and sees someone else's method. Nothing finds out which rule the student actually believes, so the same
  wrong rule comes back next week.
- **A chat tutor.** A general LLM tutor gives hints. It can also make up a misconception that is not there, grade
  a wrong step as right, or just give the answer away. Its "diagnosis" can't be tested.

I don't claim handwriting recognition, step checking or adaptive hints as new; other products do those.
MathSense, which I treat as a direct competitor, and similar tools are described here only by their **public
positioning**, which I have not tested.

> **Before sending:** competitor descriptions still have to be re-checked against their live pages.

**What MANAN AI does differently is narrow:**

1. **Competing hypotheses, tested, not guessed.** The first wrong line is matched against a deterministic library
   of seven known wrong rules ("bugs"), plus two baseline explanations: *a slip* and *a gap in arithmetic or
   signs*. These sit in an **evidence ledger** the student can see.
2. **A probe chosen because the hypotheses disagree.** The system asks the one question where the explanations
   predict *different* answers. For `2(x+3)=14 → 2x+3=14`: "Work out 3(x + 2) when x = 1". The wrong rule predicts
   5; a slip predicts 9. The answer moves the ledger. One answer only ever makes a hypothesis *leaning*; it takes a
   second observation to call it *supported*.
3. **Mastery is gated on a verified transfer.** The student must solve a new problem of the same kind with **every
   step checked**. A right answer reached through a wrong step does not count.
4. **An honest handoff.** After three failed teaching approaches the tutor says *"I have not found a way that
   worked yet"* and writes a deterministic teacher note: what was found, what was tried, which warm-up drills
   passed, and a suggested activity.

The bug-library idea is not new either. It builds on classic research into "buggy" procedural rules (Brown &
Burton's BUGGY; VanLehn). That is why I trust it.

## 3. How it works

```
locate → hypothesise → probe → intervene → verify → transfer → hand off honestly
```

| Step | What happens | Who decides |
|---|---|---|
| Read | Gemini transcribes each line with a confidence score. The student **confirms or edits** every line before anything is graded. | LLM transcribes, student confirms |
| Locate | Each line is compared with the one before it (same solution set). The first change is marked **"Check this step"**, never "wrong". | SymPy |
| Hypothesise | The changed line is matched against the 7 wrong rules + 2 baselines. | Deterministic code |
| Probe | One question where the hypotheses predict different answers. | Deterministic code |
| Intervene | A slip → "rewrite line 2". A wrong rule → a 4-rung ladder: **test the rule in a sandbox → another view (table, blocks) → warm-up drills → worked examples**. Every rung ends in a check with a known answer. | SymPy grades every check |
| Transfer | A twin problem, e.g. `3(x+4)=21`, solved line by line. | SymPy |
| Hand off | 3 failed rungs or 2 failed transfers → honest message + teacher note. | Template, never the LLM |

**The LLM is never the authority on correctness.** Gemini does three things: transcribes photos, classifies
the *intent* of a reply (answer, "I don't know", off-topic), and optionally rewords tutor messages. SymPy decides
every grade.

**Safety:**

- **Answers stay on the server.** The correct next line and the final answer never appear in an API response.
- **Leak guard.** Every tutor message, template or LLM, passes a guard that blocks the answer to the current
  problem. An LLM message that leaks is regenerated once, then replaced by the template.
- **No `eval` on student text.** Student text never reaches `eval`, `sympify` or `parse_expr`. It goes through a
  whitelist tokenizer and our own parser, with limits on length, digits, powers and nesting. A test scans the
  source for banned calls.

### Architecture

Two processes, no database:

```
React 18 + TypeScript + Tailwind v4 (Vite, :5173) ──/api proxy──► FastAPI (:8000)
  useReducer state, no maths in the browser            verify/ (own parser → SymPy)
                                                       bugs/ probes/ tutor/ transfer/ demo/
                                                       vision/ (Gemini), store.py (in-memory)
```

## 4. The two demo students

Both start from the same photo: question `2(x+3)=14`, working `2(x+3)=14 → 2x+3=14 → 2x=11 → x=5.5`.
Line 2 is the first change. Lines 3 and 4 follow correctly from it.

The students are **simulated rule-based policies**. They use the same wrong-rule functions as the matcher, so
the tutor really branches on their answers; they are not a recording. Press **Play next** to advance one turn.

**Quick student** (knows the rule, made a slip):

| # | Student (simulated) | What changes |
|---|---|---|
| 1 | confirms transcription | ledger: wrong rule, slip, arithmetic gap (all open) → probe |
| 2 | `9` | wrong rule *weakened*, slip *leaning* → "rewrite line 2" |
| 3 | `2x + 6 = 14` | correct, not a copy → new problem `3(x+4)=21` |
| 4 | `3(x+4)=21`, `3x+12=21`, `3x=9`, `x=3` | every step checked → **mastery** → explain it |
| 5 | "because both x and 4 get multiplied by 3" | summary + 3-problem practice mission |

**Confused student** (holds "multiply only the first term"):

| # | Student (simulated) | What changes |
|---|---|---|
| 1–2 | confirms, then `5` | wrong rule *leaning* → approach 1: sandbox shows `2(3+4)=14` but `2·3+4=10` |
| 3–4 | `5x + 1`, `6x + 1` | wrong rule *supported*; approach 1 fails → approach 2: number table and blocks |
| 5–6 | `3x + 5`, `2x + 7` | approach 2 fails → approach 3: warm-up drills |
| 7–9 | `15`, `28`, "idk" | times tables pass; the grouping drill does not |
| 10–11 | `4x + 2`, `5x + 3` | third approach fails → **handoff** |

The confused student's teacher note ends: *suspected root cause (provisional): multiplication is secure but the
student does not yet read brackets as grouping. Suggested activity: physically group objects in twos and count
them with a teacher.*

I captured both journeys from the running app (`scripts/journey_check.py`); they match these tables turn for turn.

## 5. Research questions and how each was tested

| RQ | Question | How it is tested | Result |
|---|---|---|---|
| RQ1 | Can the photo be transcribed reliably enough to grade? | Live Gemini on a sample photo; the student confirm step catches misreads | 1 synthetic image only (see 6.3). **Real handwriting not yet measured.** |
| RQ2 | Do the hypotheses match the right wrong rule? | `test_bugs.py`, synthetic evaluation | 26/26 tests; 21/21 synthetic bug cases |
| RQ3 | Does the probe actually discriminate? | `test_probes.py`: every probe template separates its rule from a slip | 20/20 tests |
| RQ4 | Does the ladder escalate and stop correctly? | `test_policy.py`: rungs never repeated, fresh items, idk counted, unreadable not counted | 11/11 tests |
| RQ5 | Is mastery strict? | `test_transfer.py`: right answer + wrong step ≠ mastery; bare answer ≠ mastery | 8/8 tests |

## 6. Test cases and actual results

### 6.1 Automated tests (backend)

```
$ python -m pytest -q
........................................................................ [ 51%]
....................................................................     [100%]
140 passed in 6.04s
```

| File | What it checks | Brief cases | Result |
|---|---|---|---|
| `test_parse.py` | unsafe input rejected (`__import__`, `9^9^9^9`, deep nesting…); no `eval` path in the source | security | 34 passed |
| `test_verify.py` | valid expansion; `2(x+3)→2x+3` first error; reordering not flagged; sign error; slip `2x=8→x=3`; right answer from invalid steps flagged; division by x not graded; question mismatch | TC01–04, 07, 08, 10 | 10 passed |
| `test_bugs.py` | each of the 7 rules reproduces its example; unknown error → baselines only | TC11 | 26 passed |
| `test_probes.py` | probe separates hypotheses; 1-then-2 evidence rule; unexplained answer → arithmetic gap | TC12–14, 16 | 20 passed |
| `test_sandbox.py` | counterexample disproves; a match is never called "proven" | TC15, 16 | 14 passed |
| `test_policy.py` | quick path; confused path → handoff; rungs never repeated; idk counted, unreadable not; form required | TC17–19, 22, 23 | 11 passed |
| `test_guard.py` | `x = 4` blocked before transfer; twin answer guarded; no false positive on `x = 40` | leak rule | 5 passed |
| `test_transfer.py` | twin differs from original; right answer from wrong step ≠ mastery | TC24–26 | 8 passed |
| `test_api.py` | full API flow; no hidden field in any response; 404/409/413/415/503; LLM failure and a leaking LLM both fall back to templates | TC29, 30 | 12 passed |

### 6.2 Synthetic evaluation

```
$ python eval_synthetic.py
cases: 30 (SYNTHETIC, generated from the matcher's own rules)
first-error located correctly: 30/30
bug correctly matched: 21/21  (optimistic by construction)
slips with no spurious bug match: 9/9
```

These 30 cases are synthetic and generated from the same rules the matcher knows, so the match rate is
optimistic by construction. They say nothing about real students or learning gains.

### 6.3 End-to-end checks I ran

| Check | Kind | Result |
|---|---|---|
| Both demo students through the running app, turn by turn (`scripts/journey_check.py`) | simulated | **Passed.** Both match Section 4; no hidden answer in any response |
| Both demo students clicked through in Edge at 360, 390, 768, 1024 and 1440 px (`scripts/ui_check.py`) | simulated | **Passed.** No horizontal scroll, no console errors |
| A real (non-simulated) student: upload two photos, type every answer incl. an off-topic reply and a copied line (`scripts/ui_typed.py`) | real flow, my input | **Passed.** Reached mastery; no "simulated" badge |
| Live Gemini transcription of a sample photo (`scripts/photo_check.py`) | real API, **synthetic image** | **Passed.** Question + 4/4 lines read exactly, confidence 0.98–0.99. The image uses a handwriting-style *font*, not real handwriting |
| Live Gemini phrasing for both students, `DEMO_MODE=false` (`scripts/live_phrase_check.py`) | real API, simulated students | **Passed safety.** 13 LLM messages + 2 template fallbacks (free-tier rate limit hit); 0 leaks, 0 messages with ≠ 1 question. Wording was repetitive |
| A photo of real handwriting | real | **Not run yet** |
| A real Class 10 student | real | **Not run** |

### 6.4 Not built

TC05 incomplete solutions beyond a basic request for missing steps · TC09 incorrect formula application ·
TC20 knowledge-graph traversal beyond one prerequisite level · TC21 reducing help after success ·
TC27 pass/fail on the explanation (logged as supporting evidence only) · TC28 failure handling in the practice
mission.

## 7. Where it still fails

- **Real handwriting is unmeasured.** Messy writing, fractions and crossed-out work will misread. The confirm
  step is the safety net, and it relies on the student noticing.
- **Scope:** linear equations in x only. No geometry, no word problems (where the error is in the *modelling*),
  no quadratics.
- **Seven wrong rules, one per line.** A line with two combined mistakes, or a rule not in the library, falls to
  "no known pattern"; the tutor then asks about the step itself.
- **Instruction words in the question.** Gemini returned the question as `Solve: 2(x + 3) = 14`. The parser
  reads only maths, so the server could not work out, and therefore could not hide, the final answer. The
  confirm screen now strips a leading "Solve:", "Find x:" and similar. Other wordings would still slip through.
- **Live LLM wording is repetitive.** With phrasing on, almost every message opened with "Let's check this step
  carefully". The templates read better, so the demo uses them (`DEMO_MODE=true`).
- **Rate limits.** On the free Gemini tier (15 requests per minute here) a busy session falls back to templates.
  That is safe, but the tone changes mid-session.
- **Frustration is read from text only:** "idk" and repeated failures. There are no other signals.
- **The students are simulated.** There is no evidence of learning gains.

## 8. What I would do next

1. Collect real Class 10 working and **mine the wrong-rule library from it**, instead of from textbooks.
2. Measure transcription on 50 real photos, line by line.
3. A small study: does verified transfer today predict success a week later?
4. A teacher view that groups students by the rule they hold.
5. Hindi and other regional languages.
6. Track confidence over sessions (confident-but-wrong is the most useful flag a teacher can get).

## 9. Setup and run

**Needs:** Python 3.11+ (tested on 3.12.7), Node 20.12+ (tested on 20.12.2).

```powershell
# backend (Windows PowerShell; on macOS/Linux use: source .venv/bin/activate, cp)
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
$env:PYTHONUTF8 = '1'                  # precaution: read source files as UTF-8 on Windows
pip install -r requirements.txt
Copy-Item ..\.env.example .env        # GEMINI_API_KEY + GEMINI_MODEL are needed only for photo upload
python -m pytest -q                   # 140 passed
python eval_synthetic.py
uvicorn main:app --port 8000

# frontend (second terminal)
cd frontend
npm install
npm run dev                           # http://localhost:5173, /api is proxied to :8000
```

The demo students need **no API key and no network**. Photo upload needs `GEMINI_API_KEY` and `GEMINI_MODEL`
(tested with `gemini-3.5-flash-lite`) in `backend/.env`. That file is git-ignored.

| `.env` setting | Meaning |
|---|---|
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Gemini access; the key never reaches the browser |
| `DEMO_MODE` | `true` (default): template messages and fixed twin problems, so runs are repeatable. Photos still use Gemini |
| `SESSION_DUMP` | optional path to dump sessions as JSON |
| `ALLOWED_ORIGINS` | CORS origins, default `http://localhost:5173` |

The checks in `scripts/` need the app running. `ui_check.py` and `ui_typed.py` also need `pip install playwright`
and Microsoft Edge.

## 10. Deviations from the original specification

The backend, `types.ts`, `api.ts` and `reducer.ts` are used exactly as specified. Changes, each kept small:

| Change | Why |
|---|---|
| Vite 5 instead of the latest Vite | Installed Node is 20.12; newer Vite needs 20.19+ |
| Home and Upload are two views of the same reducer screen | The five-step journey (Home → Upload → Confirm → Lab → Summary) without changing the fixed reducer |
| No "Back" after confirming; "Start again" (with confirmation) instead | The server cannot un-confirm a graded transcription |
| `Sandbox` keeps its own result and reports it through an `onResult` prop | The spec said it dispatches, but gave it no dispatch prop |
| Separate "Take photo" and "Browse files" buttons per photo | `capture` alone blocks choosing an existing photo on phones |
| A processing state instead of an upload percentage | The fixed API client uses `fetch`, which reports no upload progress |
| The confirm screen strips "Solve:" from the question | See Section 7; otherwise the leak guard loses the final answer |
| New presentational files: `AppHeader`, `JourneyProgress`, `Toast`, `Spinner`, `Maths`, `HomeView`, `Workspace`, `ui.ts`, `status.ts`, `app.css` | UI polish only; no application state outside the reducer |
