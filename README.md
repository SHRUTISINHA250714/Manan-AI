# MANAN AI: a maths tutor that finds where a student's thinking broke

**Live app:** https://manan-ai-eight.vercel.app (no sign-up; the demo students need no photo)  
**Slides:** [docs/MANAN_AI_Seekho.pptx](docs/MANAN_AI_Seekho.pptx) (10 editable slides; the speaker notes hold the demo-video script)

## In one minute

A Class 10 student uploads **two photos**: the question and their handwritten attempt. MANAN AI then:

1. **Reads** every line with Google Gemini, **twice**. Each line is shown next to a crop of the student's photo, and
   the student confirms it before anything is graded.
2. **Checks each line against the one before it** with exact maths (SymPy) and marks the first line that changed:
   *"Check this step"*, never "wrong".
3. **Works out why.** It matches the line against **34 known wrong rules**. If none fits, **Gemini proposes new rules
   and SymPy keeps only those that rebuild the student's step exactly.** "A slip" and "a gap in the basics" stay open
   as explanations too.
4. **Asks one question that tells the explanations apart.** "Work out 3(x + 2) when x = 1": the wrong rule says 5, a
   slip says 9. The answer moves an **evidence ledger** the student can see.
5. **Teaches with up to four approaches:** a number sandbox → another view (table, blocks, or the situation) →
   warm-up drills → worked examples.
6. **Sends the student back to finish their own solution**, checking every new line.
7. **Counts it as learned only** when the student solves a **new problem** with every step checked. If nothing
   works, it says so and writes a **note for the teacher**.

**Seven topics**, each narrow so every step can be checked exactly: linear equations, quadratic equations,
arithmetic progressions, coordinate geometry, trigonometric values, simple and compound interest, and word problems
(rectangle area, consecutive integers, ages).

## Technology

| Layer | What is used | Why |
|---|---|---|
| Frontend | React 18 + TypeScript, Tailwind CSS v4, Vite 5, KaTeX, lucide-react | Light on low-end phones; no maths runs in the browser, so answers can't be read from it |
| Backend | Python 3.12, FastAPI, Pydantic | One small API |
| Correctness | **SymPy**, behind the project's own whitelist parser | Every grade is exact. Student or LLM text never reaches `eval` or `sympify` |
| AI | **Google Gemini** (`gemini-3.5-flash-lite`) | Reads photos, understands replies, words messages, proposes wrong rules. **Never judges correctness** |
| Hosting | Vercel: static frontend + one Python serverless function | Sessions travel with the browser, **encrypted** (Fernet), so no database is needed |
| Tests | pytest (**330 tests**), Playwright + Edge for browser checks | Section 6 |

## Where to find what the brief asks for

| The brief asks for | Section |
|---|---|
| My approach, and why it beats the obvious one | [1](#1-the-problem-and-my-assumptions), [2](#2-why-not-the-obvious-approach), [3](#3-how-it-works) |
| One quick student and one confused student | [5](#5-the-demo-students) |
| Test cases I tried | [6](#6-tests-and-results) |
| Where it still fails, and what I'd do next | [7](#7-where-it-still-fails), [8](#8-what-i-would-do-next) |
| How to run it | [9](#9-setup-and-run) |

---

## 1. The problem, and my assumptions

The brief asks for an AI that shows a student **where their thinking broke down** and helps them **reach the correct
solution**. Those are two jobs. Finding the wrong line is easy for a computer. Finding the **wrong belief** behind it,
and changing it, is the hard part.

| Open question | What I assumed |
|---|---|
| Which maths? | Class 10 (NCERT): the seven topics above. Interest was added because logic errors are common there. Proofs and identities are out of scope |
| Language, length | English only; one question per session |
| Accounts, storage | None. Photos are read once and never stored |
| Which topic is it? | Recognised from the question by code, never by the LLM |
| The two demo students | **Simulated** rule-based students, labelled "simulated" everywhere |
| "Reach the correct solution" | The student fixes the line, **finishes their own solution**, then solves a new problem. The full worked solution is shown only after the session and never counts as mastery |
| "Where their thinking broke down" | Not only *which line* but *what kind* of mistake: a calculation slip, a wrong rule, or a **logic error** (the method doesn't fit the situation) |

## 2. Why not the obvious approach

- **Solve and explain** (photo-solver apps): the student sees someone else's correct method. Nobody finds out which
  rule they believe, so the same mistake comes back next week.
- **A chat tutor** (a general LLM): it can invent a misconception, grade a wrong step as right, or give the answer
  away. Its diagnosis can't be tested.

I don't claim handwriting reading, step checking or hints as new; other products do those. What MANAN AI does
differently:

1. **Competing explanations, tested, not guessed.** A wrong rule, a slip and a basics gap all stay open in a visible
   ledger.
2. **One question where they disagree.** One answer makes an explanation *leaning*; a second is needed for
   *supported*.
3. **Mastery means a new problem with every step checked.** A right answer from a wrong step doesn't count.
4. **Logic errors are treated differently.** If a student used simple interest where money compounds, every number
   is right, so re-checking sums finds nothing. The tutor says *"Your arithmetic may well be right. The question is
   whether the method fits this situation"* and starts from the situation (₹1000 in the bank, year by year).
5. **The student finishes their own solution**, so a second mistake further down is caught too.
6. **An honest handoff.** After three failed approaches it says *"I have not found a way that worked yet"* and
   writes a teacher note.

The wrong-rule library builds on classic research into "buggy" rules (Brown & Burton's BUGGY; VanLehn).

## 3. How it works

```
read → locate → explain → probe → teach → finish your own solution → new problem → (or hand off honestly)
```

| Step | What happens | Decided by |
|---|---|---|
| Read | Gemini reads each line twice; the student confirms or edits every line | Gemini, then the student |
| Locate | Each line is compared with the one before; the first change is marked "Check this step" | SymPy |
| Explain | The line is matched against the wrong rules, plus "slip" and "basics gap" | Code (+ Gemini proposals, checked by SymPy) |
| Probe | One question where the explanations predict different answers | Code |
| Teach | A slip → "rewrite line 2". A wrong rule → up to four approaches, each ending in a check | SymPy grades every check |
| Finish | Back to the student's own problem; each new line is checked; a second mistake is diagnosed the same way | SymPy |
| New problem | A twin problem, e.g. `3(x+4)=21`, solved line by line | SymPy |
| Hand off | 3 failed approaches, 2 failed transfers, or stuck → honest message + teacher note | Templates, never the LLM |

### 3.1 Three kinds of mistake

| Kind | Example | How the tutor helps |
|---|---|---|
| **Calculation slip** | `8000 × 1.21 = 9860` | "What should line 3 say?" The student rewrites only that line |
| **Rule error** | `2(x + 3) → 2x + 3`, `aₙ = a + nd` | Test the rule with numbers in the sandbox, then other views, drills, worked examples |
| **Logic error** | Simple interest where money compounds; giving the amount when the interest is asked | No algebra sandbox: starts from the situation, then asks situation questions |

A correct-looking solution can still be flagged: working that ends `A = 9680` has no wrong arithmetic, but answers
a different question than "find the compound interest".

### 3.2 The topics

| Topic | Example | A line is right when… | Wrong rules include |
|---|---|---|---|
| Linear | `2(x + 3) = 14` | it has the same solution as the line before | multiplying only the first term (7 rules) |
| Quadratic | `x² − 5x + 6 = 0` | its solution set is right (factorised, formula or roots) | flipped root signs, a lost root, ÷2 instead of ÷2a |
| AP | 10th term of `3, 7, 11, …` | each labelled value (`d`, `a10`, `S12`) is right | a + nd, sum without n/2 |
| Coordinates | distance `(2, 3)` to `(5, 7)` | the value of `d`, `d²` or the point is right | no square root, midpoint not halved, ratio swapped |
| Trigonometry | `2 sin 30° + tan 60° cos 30°` | the value is right | sin and cos swapped, tan upside down |
| Interest | CI on ₹8000, 2 years, 10% | `A`, `CI`, `SI` or a yearly balance is right | **logic:** simple for compound, amount for interest, half-yearly ignored |
| Word problems | rectangle: length 3 m more than breadth, area 40 m² | the **equation** is true for the real values, whatever the letter stands for | **logic:** perimeter written for area, years added for one person only |

For word problems the tutor checks the **equation the student set up** against each sentence of the question, and
points at the sentence, never at the answer.

### 3.3 Where AI is used, and why

The LLM does what needs judgement; exact maths decides everything that has a right answer. An LLM that grades
maths is usually right and sometimes confidently wrong, and a confidently wrong tutor hurts a 15-year-old.

| Job | Who | Why |
|---|---|---|
| Read the photo (each line, its position, why a retake is needed) | **Gemini vision, twice** | Handwriting is perception. Two readings expose unsure lines |
| Propose a wrong rule when none of the 34 fits | **Gemini** proposes up to 3; **SymPy** keeps one only if it rebuilds the step | The library can never be complete, but LLM ideas must be checked |
| Understand replies ("idk", an answer, off-topic) | **Gemini**, with a rule-based fallback | Students write freely |
| Word tutor messages | **Gemini** (templates in demo mode), all passed through a leak guard | Tone matters; the guard stops it giving the answer away |
| Is this line right? What is the answer? | **SymPy only** | Must be exact |
| Which question to ask, has the student mastered it | **Code** | Must be computed, not guessed |

**How an AI-proposed rule is checked** (`backend/tutor/hypothesize.py`). A student writes `x/2 + x/3 = 5` then
`2x/5 = 5`, and no known rule fits. Gemini proposes rules in a form code can run. One is kept only if it:

1. parses with the whitelist parser (LLM text is never `eval`ed);
2. is **false in general** (a true law isn't a mistake) and isn't trivial;
3. matches something really in the student's line;
4. turns the line into **exactly** the student's next line.

A kept rule appears in the ledger as **"AI-proposed · maths-checked"** and is tested like any other: a probe on
fresh numbers ("Work out 3/4 + 3/5"). The student's own answer decides, not the LLM.

**Measured** (`backend/scripts/ai_hypothesis_eval.py`, live Gemini, 10 wrong steps the library doesn't know):

| Wrong step | Rule kept |
|---|---|
| `x/2 + x/3 = 5` → `2x/5 = 5` | a/b + a/c = (a + a)/(b + c) |
| `3x = 12` → `x = 12 − 3` | ax = b → x = b − a |
| `x/3 + 2 = 5` → `x + 2 = 15` | x/a + b = c → x + b = ac |
| `−3x = 12` → `x = 4` | −ax = b → x = b/a |
| `x/4 = 3` → `x = 3/4` | x/a = b → x = b/a |
| `x/5 = 2` → `x = 7` | x/a = b → x = b + a |
| `4x + 2x = 18` → `8x = 18` | ax + bx = abx |
| `3(2x) + 4 = 22` → `5x + 4 = 22` | none (no proposal rebuilt the step) |
| `6x = 18` → `x = 108` | none (Gemini returned 503 "high demand") |
| `3(x + 4) = 2(x + 4)` → `3 = 2` | none, correctly (not a rewrite rule) |

**7 of the 9** steps that have a rule were explained, each matching the misconception I'd written down. **No wrong
rule was ever kept.** It costs one Gemini call, only when no known rule fits.

### 3.4 Bad handwriting

A misread digit looks exactly like a student's mistake, and teaching a misconception the student doesn't have is
the worst thing this tutor can do. So:

1. **In the browser**, the photo is straightened, shrunk and contrast-stretched; a dark or blurry photo gets a
   warning while the student can still retake it.
2. **Two Gemini readings** run in parallel, one of them character by character with commonly confused pairs (3/8,
   1/7, + / −). Lines they disagree on are marked unsure.
3. **The student confirms** each line beside a crop of their own photo.
4. **Before diagnosing**, if one misread character would make a photo line correct, the tutor asks *"Is line 3
   exactly '2x = 3'?"* first.

### 3.5 Safety

- **Answers stay on the server** until the student earns them. Every tutor message passes a **leak guard**.
- **No `eval`** on student or LLM text; our own parser has limits on length, powers and nesting, and a test scans the
  code for banned calls.
- **Photos are never stored.** On Vercel the session is an encrypted token the browser can neither read nor change
  (expires after 6 hours).

## 4. Architecture

```
React + TypeScript (Vite) ──/api──► FastAPI (one Vercel serverless function)
  photo preprocessing                 verify/   own parser → SymPy
  no maths in the browser             bugs/ probes/ tutor/ transfer/   the tutor engine
                                      domains/  the six other topics
                                      vision/   Gemini (two readings)
                                      store.py  in memory locally, encrypted token on Vercel
```

The app has a small animated tutor character (an SVG of a few KB rather than a 3D model, for low-end phones on
mobile data), and the Lab shows each probe as an **experiment**: what each explanation predicted, and which one the
student's answer matched.

## 5. The demo students

Both start from the same photo: `2(x+3)=14 → 2x+3=14 → 2x=11 → x=5.5`. Line 2 is the first change.
They are **simulated**: rule-based students that use the same wrong-rule functions as the tutor, so the tutor
really reacts to their answers. Press **Play next** to advance a turn.

**Quick student** (knew the rule, made a slip), 4 turns:

| Student | What happens |
|---|---|
| Answers the probe with `9` | Slip *leaning*, wrong rule weakened → "rewrite line 2" |
| `2x + 6 = 14`, then `2x = 8`, `x = 4` | Own solution finished, every line checked |
| Solves `3(x+4)=21` line by line | **Mastery** |
| "because both x and 4 get multiplied by 3" | Summary + 3-problem practice mission |

**Confused student** (believes a(b + c) = ab + c), 11 turns:

| Student | What happens |
|---|---|
| Answers the probe with `5` | Wrong rule *leaning* → sandbox: `2(3+4)=14` but `2·3+4=10` |
| Keeps using the rule | Wrong rule *supported* → number table and blocks |
| Times tables pass, grouping fails | Warm-up drills show the gap |
| Still stuck | **Honest handoff** with a teacher note: *"multiplication is secure but the student does not yet read brackets as grouping"* |

Every other topic has the same pair of students; pick the topic on the home page. The interest topic shows a
**logic error**: the confused student uses simple interest for compound, and is taught from a year-by-year bank
table instead of the sandbox.

**No photo?** "Type it instead" takes the question and working as text. That path is a real student, not simulated.

## 6. Tests and results

### 6.1 Automated tests: 330 passed

| File | Checks | Tests |
|---|---|---|
| `test_parse.py` | unsafe input rejected; no `eval` in the code | 34 |
| `test_verify.py` | first wrong line found; reordering not flagged; right answer from wrong steps flagged | 10 |
| `test_bugs.py` | each linear wrong rule detected; unknown mistakes get only the baseline explanations | 26 |
| `test_probes.py`, `test_sandbox.py` | probes separate explanations; sandbox counterexamples are real | 20 + 14 |
| `test_policy.py`, `test_repair.py` | quick and confused paths; approaches never repeated; finishing the own solution; second mistakes | 11 + 10 |
| `test_guard.py`, `test_transfer.py` | answer never leaks; mastery is strict | 5 + 8 |
| `test_api.py`, `test_stateless.py` | full API flow; no hidden field in responses; Vercel encrypted-token mode; tampered tokens rejected | 12 + 13 |
| `test_domains.py` | the four extra maths topics: recognition, line checks, every wrong rule, both students | 129 |
| `test_interest.py`, `test_word.py` | logic vs calculation errors; word-problem equations checked against the question | 16 + 8 |
| `test_photo.py` | two readings merged; a likely misread is asked about before diagnosis | 9 |
| `test_hypothesize.py` | AI-proposed rules: good ones kept; wrong, trivial or injected ones rejected | 5 |

A synthetic evaluation (`eval_synthetic.py`) finds the first wrong line in 30/30 generated cases. These are built
from the matcher's own rules, so they say nothing about real students.

### 6.2 End-to-end checks

| Check | Result |
|---|---|
| Both students, turn by turn, in all 7 topics, in Edge at phone and desktop widths | **Passed**: expected endings, no layout or console errors |
| All 10 simulated journeys on the **live site** | **Passed**: about 0.3 s per turn, no answer in any response |
| Live Gemini reading of sample photos (a handwriting-style *font*, not real handwriting) | **Passed**: lines read exactly. An early trig photo failed (Gemini wrote "deg" and LaTeX); fixed, then 4/4 |
| The misread question on a photo (an 8 written as 3) | **Passed** up to the question; the retype step couldn't finish because Gemini was overloaded (covered by unit tests) |
| A mistake no rule knows, typed on the live site | **Passed**: ledger shows the AI-proposed, maths-checked rule |
| Two mistakes in one attempt, both fixed, own solution finished | **Passed** |
| Photos of **real handwriting** (my own: a linear equation, a quadratic and a word problem) | **Passed**: all 3 read correctly and checked, shown in the demo video. Accuracy is not yet measured on a larger set |
| A **real Class 10 student** | **Not run** |

## 7. Where it still fails

- **Real handwriting is only lightly tested, and real students are untested.** Three of my own handwritten
  photos read correctly; that is not a measured accuracy. Messy writing and crossed-out work will misread; the confirm
  step relies on the student noticing. There is no evidence of learning gains.
- **The misread check catches one swapped character per line.**
- **Logic errors are modelled only for interest and three word-problem families.** Train, boat or mixture problems
  aren't recognised, and unusual wording can be missed (topics are found by patterns).
- **The library has 34 rules, one mistake per line.** AI proposals cover one rewrite or solving step, in linear
  equations only. Otherwise the tutor falls back to asking about the step.
- **Gemini availability.** On test day it returned 503/504 errors for long stretches. Everything falls back safely,
  but the AI features are then missing. Two readings also use the free-tier limit twice as fast.
- **Live LLM wording was repetitive**, so the demo uses templates (`DEMO_MODE=true`).
- **Narrow scope:** limited angles in trig, only n-th term and sum in AP, only distance, midpoint and section
  formula in coordinates.
- **Unlabelled values are judged generously** (`= 25` passes if it equals any checked quantity).

## 8. What I would do next

1. Measure transcription on 50 real photos (`scripts/photo_eval.py` is ready).
2. Build the wrong-rule library from real student work, not textbooks.
3. AI-proposed rules for every topic; rules confirmed often by students join the fixed library after teacher review.
4. More word-problem families (speed–distance–time, two-digit numbers).
5. A teacher view that groups a class by misconception and kind of mistake.
6. Hindi and other regional languages.
7. A small study: does verified transfer today predict success a week later?

## 9. Setup and run

**Needs:** Python 3.11+ (tested 3.12.7), Node 20.12+.

```powershell
# backend
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1            # macOS/Linux: source .venv/bin/activate
$env:PYTHONUTF8 = '1'
pip install -r requirements.txt
Copy-Item ..\.env.example .env        # add GEMINI_API_KEY to use photo upload
python -m pytest -q                   # 330 passed
uvicorn main:app --port 8000

# frontend (second terminal)
cd frontend
npm install
npm run dev                           # http://localhost:5173
```

The demo students need **no API key**. Photo upload needs `GEMINI_API_KEY` and `GEMINI_MODEL` in `backend/.env`,
which is git-ignored.

| `.env` setting | Meaning |
|---|---|
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Gemini access; the key never reaches the browser |
| `DEMO_MODE` | `true` (default): template messages, repeatable runs |
| `SESSION_SECRET` | Empty locally. On Vercel, a long random string (encrypted sessions) |
| `VISION_DOUBLE_READ`, `AI_HYPOTHESES` | Turn the second photo reading and AI-proposed rules on or off (both on by default) |
| `ALLOWED_ORIGINS` | CORS origins, default `http://localhost:5173` |

**Deploy on Vercel:** `vercel.json` builds the frontend and serves `/api/*` from `api/index.py`. Add the settings
above with `npx vercel env add …`, then run `npx vercel --prod`.

Browser checks live in `scripts/` (need Playwright and Microsoft Edge; set `MANAN_URL` to test a deployment).

**Not in the repository:** API keys, virtual environments, `node_modules`, build output and screenshots.

## 10. Changes from the original specification

The original backend and frontend contracts were followed; the main additions since:

| Change | Why |
|---|---|
| Six more topics in `backend/domains/` (the linear path unchanged) | More of Class 10 maths, plus logic errors and word problems |
| `repair` phase and `POST /api/solution` (only after the session) | The student finishes their own problem |
| `error_type` on rules: calculation, rule or logic | To tell these mistakes apart |
| `hypothesize.py`, hypothesis source `ai_proposed` | AI-proposed, maths-checked rules |
| Two photo readings, photo crops, `reread` phase | Bad handwriting |
| Encrypted-token sessions; `backend/api/` renamed `backend/web/` | Vercel keeps no memory; the root `api/` folder is the serverless function |
| Vite 5, not the latest | Installed Node is 20.12 |
| "Start again" instead of "Back" after confirming | The server can't un-confirm a graded transcription |
