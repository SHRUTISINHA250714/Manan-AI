# MANAN AI

**Understand the thinking behind every answer.**

A Class 10 student photographs a maths question and their attempt. MANAN AI finds the first line where the
student's solution changed, tests *why* with one carefully chosen question, teaches with up to four
different approaches, and only counts the topic as learned when the student solves a new problem with every
step checked. When nothing works, it says so plainly and writes a note for a teacher.

It covers five Class 10 (NCERT) topics: **linear equations, quadratic equations, arithmetic progressions,
coordinate geometry and trigonometric values**.

**Live app:** https://manan-ai-eight.vercel.app (frontend and API on Vercel; the demo students need no photo)

---

## 1. The problem, and the assumptions I made

The brief asks for an AI that helps a student understand **where their thinking broke down** and **reach the
correct solution**. I read that as two separate jobs. Finding the wrong line is easy for a computer. Finding the
*wrong belief* behind it, and changing it, is the hard part.

Where the brief was open, I chose:

| Question | Assumption |
|---|---|
| Which maths? | Class 10 (NCERT): **linear equations** in x; **quadratic equations** ax² + bx + c = 0; **arithmetic progressions** (n-th term, sum of n terms); **coordinate geometry** (distance, midpoint, section formula); **trigonometric values** at 0°, 30°, 45°, 60°, 90°. Each is narrow on purpose: every step can be checked exactly. Word problems, proofs and identities are out of scope. |
| Which language? | English only. |
| How much per session? | One question per session. |
| Accounts, storage? | None. Photos are read once and never stored. Locally, sessions live in memory. On Vercel (no memory between requests) the session travels with the browser, **encrypted**, so the browser cannot read the answers inside it (Section 3). |
| Which topic is it? | Recognised from the question text by deterministic code, never by the LLM. The student can fix the question on the confirm screen, and the topic is recognised again. |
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
   of **22 known wrong rules** ("bugs") across the five topics, plus two baseline explanations: *a slip* and *a gap
   in arithmetic or signs*. These sit in an **evidence ledger** the student can see.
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
locate → hypothesise → probe → intervene → verify → finish your own solution → transfer → hand off honestly
```

| Step | What happens | Who decides |
|---|---|---|
| Read | Gemini transcribes each line with a confidence score. The student **confirms or edits** every line before anything is graded. | LLM transcribes, student confirms |
| Locate | Each line is compared with the one before it (same solution set). The first change is marked **"Check this step"**, never "wrong". | SymPy |
| Hypothesise | The changed line is matched against the 7 wrong rules + 2 baselines. | Deterministic code |
| Probe | One question where the hypotheses predict different answers. | Deterministic code |
| Intervene | A slip → "rewrite line 2". A wrong rule → a 4-rung ladder: **test the rule in a sandbox → another view (table, blocks) → warm-up drills → worked examples**. Every rung ends in a check with a known answer. | SymPy grades every check |
| Finish your own solution | Back to the student's **own** problem. Lines that still check out are kept (✓); lines built on the old mistake are shown struck through, to redo. The student writes the next line (or several); each is checked against the one before. A rule already taught gets a one-line reminder first; a **new** mistake starts a full diagnosis of that line (locate → probe → teach), then the student carries on. The problem is finished when the last line is the simplified answer. | SymPy |
| Transfer | A twin problem, e.g. `3(x+4)=21`, solved line by line. | SymPy |
| Hand off | 3 failed rungs, 2 failed transfers, or stuck while finishing (3 × "I don't know", or more than 4 mistakes) → honest message + teacher note, including how far the own solution got. | Template, never the LLM |
| Summary | What the student wrote first next to **their own corrected solution** (changed lines highlighted), every mistake worked on in order, the practice mission. After a hand-off, "Show me the full solution" gives every line with its reason, marked as not counting toward mastery. | Templates |

**Why the student finishes their own solution, rather than being shown it.** A worked answer shown straight after the
lesson feels like progress but tests nothing. Making the student write the remaining lines of the problem they came
with checks the fix immediately, in context, and often catches a second mistake (e.g. a sign error when moving a term)
that the first lesson never touched. The complete worked solution is still there, but only after the session
ends, so it cannot replace the student's own work.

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

### 3.1 Five topics, one loop

Linear equations use the original engine (each line has the same solution set as the line before it). The four
new topics share one engine (`backend/domains/`). The question is read into a **problem** (kind and numbers), and
SymPy computes its **named quantities**: the answer, plus checkable steps such as the discriminant `D` or the
distance squared. Each working line is read as `label = value = value …`, and a line is right when its values
equal the quantity its label names (`a10`, `S12`, `D`, `d^2`, `x`, `M`…). A line that is only a formula with
letters (`a_n = a + (n − 1)d`) is shown as **not checked**, never as wrong.

| Topic | Example | A line is checked by | Wrong rules in the library |
|---|---|---|---|
| Linear | `2(x + 3) = 14` | same solution set as the line before | 7 (e.g. multiply only the first term) |
| Quadratic | `x² − 5x + 6 = 0` | its **solution set**: `(x − 2)(x − 3) = 0`, `x = 2 or x = 3`, `x = (5 ± √1)/2` all give {2, 3} | root signs flipped · a root lost · formula ÷2 not ÷2a · sign slip in D |
| AP | 10th term of `3, 7, 11, …` | value of each labelled quantity (`d`, `a10`, `S12`) | a + nd instead of a + (n − 1)d · d taken backwards · sum without n/2 |
| Coordinates | distance `(2, 3)` to `(5, 7)` | value of `d`, `d²`, the point or its x / y | no square root · differences added · coordinates added · midpoint by subtraction · midpoint not halved · section ratio swapped · ratio ignored |
| Trigonometry | `2 sin 30° + tan 60° cos 30°` | value; a fact line like `sin 30 = 1/2` is checked against its own term | sin and cos swapped · tan upside down · sin²θ read as 2 sin θ |

Trig wrong rules are **transformations of the expression tree** (swap sin and cos, invert tan), so their
predictions are computed, not typed in by hand. The parser gained `sqrt`, `sin`, `cos`, `tan` (degrees), switched
**off** by default: the linear path parses exactly as before.

### Architecture

No database:

```
React 18 + TypeScript + Tailwind v4 (Vite) ──/api──► FastAPI
  useReducer state, no maths in the browser    verify/ (own parser → SymPy), domains/ (4 new topics)
                                               bugs/ probes/ tutor/ transfer/ demo/ vision/ (Gemini)
                                               store.py: in memory, or encrypted token (SESSION_SECRET)
Local: Vite :5173 proxies /api to uvicorn :8000.
Vercel: frontend/dist as static files; /api/* → one Python function (api/index.py imports backend/main.py).
```

**Sessions on Vercel.** A serverless function keeps no memory between requests. With `SESSION_SECRET` set, every
response carries the whole session, compressed and encrypted with Fernet (AES + HMAC), in an `X-Manan-State`
header. The browser sends it back with the next request. The browser cannot read it, so the answers inside stay
secret, and it cannot change it: a tampered token is rejected. Tokens expire after 6 hours. The largest token
across all ten demo journeys is 2.8 KB.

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
| 3 | `2x + 6 = 14` | correct, not a copy → back to the own problem: lines 3–4 struck through, "What is line 3?" |
| 3b | `2x = 8`, `x = 4` | each line checked → own solution complete → new problem `3(x+4)=21` |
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

**The new topics** each have the same two simulated students; pick the topic on the home page.

| Topic | Quick student's slip | Confused student's wrong rule | Probe the tutor picks |
|---|---|---|---|
| Quadratic | `(x − 2)(x − 3) = 0 → x = 2 or x = 4` | `(x − 2)(x − 3) = 0 → x = −2 or x = −3` | Solve x² − 7x + 12 = 0 (rule predicts −3, −4) |
| AP | `3 + 36` written as `3 + 35` | `a10 = 3 + 10 × 4` | 12th term of 2, 7, 12, … (rule predicts 62, a slip 57) |
| Coordinates | `9 + 16` written as `24` | `d = (5 − 2) + (7 − 3) = 7` | distance (1, 1) to (7, 9) (rule predicts 14, truth 10) |
| Trigonometry | `1 + 3/2` written as `4/2` | sin 30° and cos 30° swapped | Evaluate sin 60° (rule predicts 1/2) |

In every topic the quick student goes: confirm → "rewrite this line" (their slip is on the last line, so the fix
also finishes their own solution) → new problem solved with every step checked →
explanation → mastery (4 turns). The confused student goes: probe → sandbox counterexample → table view → warm-up
drills → handoff with a topic-specific teacher note (10 turns), with the wrong rule *supported* in the ledger.
`scripts/domain_journey.py` prints all eight journeys.

**Two mistakes in one attempt** (typed path, `scripts/ui_repair.py`): `3(2x − 4) + 5 = 19` written as
`6x − 4 + 5 = 19 → 6x + 1 = 19 → 6x = 18 → x = 3`.

| # | Student | Tutor |
|---|---|---|
| 1 | `9` (probe) | "Line 2 is where things change. What should line 2 say?" |
| 2 | `6x − 12 + 5 = 19` | "Now back to your own problem … What is line 3?" (old lines 3–5 struck through) |
| 3 | `6x − 7 = 19` | "Yes, that checks out. What is line 4?" |
| 4 | `6x = 19 − 7` | **a second mistake**: "Line 4 does not follow from line 3." → probe `x + 5 = 12` |
| 5–6 | `x = 7`, then `6x = 26` | line 4 fixed → "What is line 5?" |
| 7 | `x = 13/3` | "Your solution is now complete, and every line checks out." → new problem |

The summary then lists both mistakes in order and the student's own five-line solution.

**No photo?** "Type it instead" on the home page takes the question and working as text. It offers one example
attempt per topic, each with a mistake. This path is a real student, not simulated.

## 5. Research questions and how each was tested

| RQ | Question | How it is tested | Result |
|---|---|---|---|
| RQ1 | Can the photo be transcribed reliably enough to grade? | Live Gemini on a sample photo; the student confirm step catches misreads | 1 synthetic image only (see 6.3). **Real handwriting not yet measured.** |
| RQ2 | Do the hypotheses match the right wrong rule? | `test_bugs.py`, synthetic evaluation | 26/26 tests; 21/21 synthetic bug cases |
| RQ3 | Does the probe actually discriminate? | `test_probes.py`: every probe template separates its rule from a slip | 20/20 tests |
| RQ4 | Does the ladder escalate and stop correctly? | `test_policy.py`: rungs never repeated, fresh items, idk counted, unreadable not counted | 11/11 tests |
| RQ5 | Is mastery strict? | `test_transfer.py`: right answer + wrong step ≠ mastery; bare answer ≠ mastery | 8/8 tests |
| RQ6 | Does the loop carry over to other topics? | `test_domains.py`: new examples for every topic and every one of the 15 new rules; every rule has a probe that tells it apart from a slip | 125/125 tests |

## 6. Test cases and actual results

### 6.1 Automated tests (backend)

```
$ python -m pytest -q
........................................................................ [ 51%]
....................................................................     [100%]
288 passed in 23.5s
```

| File | What it checks | Brief cases | Result |
|---|---|---|---|
| `test_parse.py` | unsafe input rejected (`__import__`, `9^9^9^9`, deep nesting…); no `eval` path in the source | security | 34 passed |
| `test_verify.py` | valid expansion; `2(x+3)→2x+3` first error; reordering not flagged; sign error; slip `2x=8→x=3`; right answer from invalid steps flagged; division by x not graded; question mismatch | TC01–04, 07, 08, 10 | 10 passed |
| `test_bugs.py` | each of the 7 rules reproduces its example; unknown error → baselines only | TC11 | 26 passed |
| `test_probes.py` | probe separates hypotheses; 1-then-2 evidence rule; unexplained answer → arithmetic gap | TC12–14, 16 | 20 passed |
| `test_sandbox.py` | counterexample disproves; a match is never called "proven" | TC15, 16 | 14 passed |
| `test_policy.py` | quick path (fix → finish own solution → transfer); confused path → handoff; rungs never repeated; idk counted, unreadable not; form required | TC17–19, 22, 23 | 11 passed |
| `test_guard.py` | `x = 4` blocked before transfer; twin answer guarded; no false positive on `x = 40` | leak rule | 5 passed |
| `test_transfer.py` | twin differs from original; right answer from wrong step ≠ mastery | TC24–26 | 8 passed |
| `test_api.py` | full API flow; no hidden field in any response; 404/409/413/415/503; LLM failure and a leaking LLM both fall back to templates | TC29, 30 | 12 passed |
| `test_domains.py` | **new examples, new topics**: functions off by default; unsafe input still rejected; topic recognition (12 phrasings, 6 that must *not* match); 40 line checks incl. every equivalent quadratic form, labelled AP chains, x / y midpoint lines, trig fact lines, decimals; every one of the 15 new rules detected from a typical wrong line; an unknown slip matches no rule; every rule probe-able; every sandbox claim a real counterexample; both students in all four topics; no answer in any message before mastery; typed start; strict transfer | TC09 (formula application), TC11–19, 24–26 per topic | 125 passed |
| `test_repair.py` | **finish your own solution**: after a fix, old lines are marked to redo; correct lines are accepted one or several at a time; a copied line is not progress; a second, new mistake gets a full diagnosis and is fixed; a rule already taught gets a reminder first, then a full diagnosis if that fails; an incomplete attempt is finished, not rejected; stuck → hand-off, then the worked solution (only after the session, marked as not mastery; 409 before); a correct but unsimplified last line (`a10 = 3 + 9 × 4`) is not "finished"; AP fix → own solution | TC05, TC17–19 | 10 passed |
| `test_stateless.py` | Vercel mode: memory wiped before **every** request, all 10 journeys still finish; no token → 404; a tampered token → 404; the token is unreadable without the secret | deployment | 13 passed |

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
| Both students in each **new topic** (8 journeys) plus the typed path, in Edge at 390, 1024 and 1440 px (`scripts/ui_domains.py`) | simulated + typed | **Passed.** All reach the expected ending; no overflow, no console or KaTeX errors |
| All UI checks again with the backend in **encrypted-token mode** (`SESSION_SECRET` set), as on Vercel | simulated + real flow | **Passed** |
| **Production** (https://manan-ai-eight.vercel.app): all 10 simulated journeys over real HTTP (`scripts/prod_check.py`) | simulated | **Passed.** Every journey ends as expected, about 0.3 s per turn, no answer in any response |
| **Production** in Edge: all UI checks above, plus a real student uploading two photos (live Gemini on Vercel) | simulated + real flow | **Passed** |
| **Production photos for the new topics** (`scripts/photo_domains.py`): one photo pair per topic, each with a known mistake | real API, **synthetic images** | **First run 3/4.** Quadratic, AP and coordinates were read exactly (confidence 0.98–0.99) and the right line and wrong rule were found. Trig failed: Gemini wrote `4 sin 30 deg cos 60 deg`, `x` for ×, and LaTeX `\sqrt{3}`, so the topic was missed. I fixed the readers and the prompt and added regression tests. **Second run 4/4** |
| **Finish your own solution** in Edge at 390 and 1440 px: two mistakes in one attempt, both fixed, own solution finished, new problem reached; then a stuck student, hand-off and "Show me the full solution" (`scripts/ui_repair.py`) | typed, my input | **Passed.** No console errors |
| A real (non-simulated) student: upload two photos, type every answer incl. an off-topic reply and a copied line (`scripts/ui_typed.py`) | real flow, my input | **Passed.** Reached mastery; no "simulated" badge |
| Live Gemini transcription of a sample photo (`scripts/photo_check.py`) | real API, **synthetic image** | **Passed.** Question + 4/4 lines read exactly, confidence 0.98–0.99. The image uses a handwriting-style *font*, not real handwriting |
| Live Gemini phrasing for both students, `DEMO_MODE=false` (`scripts/live_phrase_check.py`) | real API, simulated students | **Passed safety.** 13 LLM messages + 2 template fallbacks (free-tier rate limit hit); 0 leaks, 0 messages with ≠ 1 question. Wording was repetitive |
| A photo of real handwriting | real | **Not run yet** |
| A real Class 10 student | real | **Not run** |

### 6.4 Not built

TC20 knowledge-graph traversal beyond one prerequisite level · TC21 reducing help after success ·
TC27 pass/fail on the explanation (logged as supporting evidence only) · TC28 failure handling in the practice
mission.

## 7. Where it still fails

- **Real handwriting is unmeasured.** Messy writing, fractions and crossed-out work will misread. The confirm
  step is the safety net, and it relies on the student noticing.
- **Scope:** five narrow topics. No word problems (where the error is in the *modelling*), no proofs or
  trigonometric identities, no angles other than 0°, 30°, 45°, 60°, 90°. AP covers only the n-th term and the sum
  of n terms; coordinate geometry only distance, midpoint and section formula; quadratics need a real equation
  in x (no "the product of two consecutive numbers is 182").
- **Unlabelled values are judged generously.** In the new topics a line with no label (`= 25`) counts as right if
  it equals *any* checked quantity (e.g. d² as well as d). A wrong value that happens to equal another quantity
  would pass. Labels (`d =`, `a10 =`) remove the doubt.
- **Topic recognition is by keywords and patterns.** An unusual wording ("the term after 17 in …") is not
  recognised and falls back to the linear checker, which then cannot read the lines. The student sees "I could
  not read line 1" rather than a wrong grade.
- **22 wrong rules, one per line.** A line with two combined mistakes, or a rule not in the library, falls to
  "no known pattern"; the tutor then asks about the step itself.
- **The vision model's notation varies.** The trig photo above came back with "deg", "x" for times and LaTeX. The
  readers now accept these, but other notations will appear with real photos.
- **Instruction words in the question.** Gemini returned the question as `Solve: 2(x + 3) = 14`. The parser
  reads only maths, so the server could not work out, and therefore could not hide, the final answer. The
  confirm screen now strips a leading "Solve:", "Find x:" and similar. Other wordings would still slip through.
- **Live LLM wording is repetitive.** With phrasing on, almost every message opened with "Let's check this step
  carefully". The templates read better, so the demo uses them (`DEMO_MODE=true`).
- **Rate limits.** On the free Gemini tier (15 requests per minute here) a busy session falls back to templates.
  That is safe, but the tone changes mid-session.
- **Frustration is read from text only:** "idk" and repeated failures. There are no other signals.
- **The full worked solution for linear equations skips the "expanded but not collected" line** (it goes from
  `3(2x − 4) + 5 = 19` straight to `6x − 7 = 19`). Every line is correct, but a weaker student may want the extra step.
- **"Finished" means the last line is a value.** A student who stops at `x = 26/6` is finished; the tutor does not
  ask them to simplify further. In linear equations a rounded decimal (`x = 4.33` for 13/3) is exact-checked, so it
  is treated as a new mistake rather than accepted; the new topics accept a small decimal tolerance.
- **A reminder is given once per rule per line.** If it does not help, the line gets a full diagnosis; after 4
  mistakes in one problem the tutor hands off rather than keep going.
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
python -m pytest -q                   # 288 passed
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
| `SESSION_SECRET` | leave empty locally. **Set it on Vercel** (any long random string): sessions then travel encrypted with the browser |

### 9.1 Deploy on Vercel (frontend and backend together)

The repository is ready: `vercel.json` builds `frontend/` as static files and serves `/api/*` from one Python
function, `api/index.py`, which imports the FastAPI app from `backend/`. `requirements.txt` at the root lists the
function's dependencies.

```powershell
npx vercel login                      # once, in your own browser
npx vercel link                       # create or pick the project
npx vercel env add GEMINI_API_KEY production
npx vercel env add GEMINI_MODEL production      # gemini-3.5-flash-lite
npx vercel env add DEMO_MODE production         # true
npx vercel env add SESSION_SECRET production    # a long random string
npx vercel --prod
```

The checks in `scripts/` need the app running. `ui_check.py` and `ui_typed.py` also need `pip install playwright`
and Microsoft Edge.

## 10. Deviations from the original specification

The original backend, `types.ts`, `api.ts` and `reducer.ts` were used exactly as specified; the changes since are
listed below, each kept small:

| Change | Why |
|---|---|
| Vite 5 instead of the latest Vite | Installed Node is 20.12; newer Vite needs 20.19+ |
| Home and Upload are two views of the same reducer screen | The five-step journey (Home → Upload → Confirm → Lab → Summary) without changing the fixed reducer |
| No "Back" after confirming; "Start again" (with confirmation) instead | The server cannot un-confirm a graded transcription |
| `Sandbox` keeps its own result and reports it through an `onResult` prop | The spec said it dispatches, but gave it no dispatch prop |
| Separate "Take photo" and "Browse files" buttons per photo | `capture` alone blocks choosing an existing photo on phones |
| A processing state instead of an upload percentage | The fixed API client uses `fetch`, which reports no upload progress |
| The confirm screen strips "Solve:" from the question | See Section 7; otherwise the leak guard loses the final answer. It keeps whole sentences ("Find the 10th term …"), which the new topics need |
| Four new topics in `backend/domains/`; `policy.py` hands non-linear sessions to `domains/engine.py` | The user asked for more of Class 10 maths. The linear path and its 140 tests are unchanged |
| New phase `repair` (`backend/tutor/repair.py`), new move type `repair`, new endpoint `POST /api/solution` (only after the session ends) and new summary fields (`original_steps`, `corrected_solution`, `partial_solution`, `errors`, …) | The student asked to finish the problem they came with, not only to fix one line |
| `backend/api/` renamed to `backend/web/` | On Vercel the root `api/` folder holds the serverless function; the same package name would clash |
| `store.py` encrypted-token mode, `api.ts` sends the token back, a header middleware in `main.py` | Serverless hosting keeps no memory between requests |
| New endpoints `POST /api/start` (typed working) and `GET /api/topics`; `topic` on `/api/demo/start`; `domain` on start responses | Typed path and topic picker |
| `Maths` shows sentences as text and typesets √, sin/cos/tan, ± and subscripts | Questions such as "Find the 10th term of the AP …" are not one formula |
| New presentational files: `AppHeader`, `JourneyProgress`, `Toast`, `Spinner`, `Maths`, `HomeView`, `Workspace`, `ui.ts`, `status.ts`, `app.css` | UI polish only; no application state outside the reducer |
