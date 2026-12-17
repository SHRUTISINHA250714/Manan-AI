# MANAN AI: a maths tutor that finds where a student's thinking broke

**Live app:** https://manan-ai-eight.vercel.app (no sign-up; the demo students need no photo)  
**Slides:** [docs/MANAN_AI_Seekho.pptx](docs/MANAN_AI_Seekho.pptx) (10 editable slides; the speaker notes carry the demo-video script)

## What it does, in one minute

A Class 10 student uploads **two photos**: the maths question, and their own handwritten attempt. MANAN AI:

1. **Reads** every line of the working (Google Gemini, **twice**, with two different prompts). Lines the two
   readings disagree on are flagged, and each line is shown next to a **crop of the student's own photo**. The
   student **confirms or corrects** the transcription before anything is graded, and if a line would be right with
   one commonly misread character (a 3 read for an 8), the tutor asks "is that what you wrote?" before calling it a
   mistake.
2. **Checks every line against the one before it**, with exact maths (SymPy), and marks the first line where the
   solution changed: *"Check this step"*, never "wrong".
3. **Works out why.** It matches that line against a library of **34 known wrong rules**. When none fits,
   **Gemini proposes new wrong rules and SymPy keeps only the ones that reproduce the student's step exactly**
   (Section 3.7). It also keeps
   "it was a slip" and "a gap in the basics" as possible explanations. Each mistake is typed as a **calculation
   slip**, a **rule error**, or a **logic error** (the numbers are right, but the method does not fit the
   situation).
4. **Asks one question that tells the explanations apart**, e.g. "Work out 3(x + 2) when x = 1": a student holding
   the wrong rule says 5, a student who slipped says 9. The answer updates an **evidence ledger** the student can see.
5. **Teaches with up to four approaches**: test the rule with numbers in a sandbox → another view (a table,
   blocks, or for a logic error the situation year by year) → warm-up drills → worked examples.
6. **Sends the student back to finish their own solution.** Lines that still hold are kept; each new line is
   checked; a second mistake is diagnosed the same way.
7. **Counts it as learned only when** the student solves a **new problem** of the same kind with every step
   checked. If nothing works, it says so plainly and writes a **note for the teacher**.

Topics (each narrow on purpose, so every step can be checked exactly): **linear equations, quadratic
equations, arithmetic progressions, coordinate geometry, trigonometric values** (NCERT Class 10), plus **simple
and compound interest**, added to show logic errors, and **word problems** (rectangle area, consecutive
integers, ages), where the tutor checks the **equation the student set up** against each sentence of the question.

## Technology

| Layer | What is used | Why |
|---|---|---|
| Frontend | **React 18 + TypeScript**, **Tailwind CSS v4**, Vite 5, KaTeX (maths typesetting), lucide-react (icons) | Fast on low-end phones; no maths runs in the browser, so answers cannot be read from it |
| Tutor character | **Manan**, an original animated SVG (a few KB) that reacts to what the tutor is doing | A 3D model would add megabytes on mobile data; see Section 3.3 |
| Backend | **Python 3.12, FastAPI**, Pydantic | One small API: `/analyze`, `/confirm`, `/turn`, `/transfer/submit`, `/summary`, `/solution` |
| Correctness | **SymPy**, behind the project's own whitelist parser | Every grade is exact maths. Student text never reaches `eval` or `sympify` |
| AI (LLM) | **Google Gemini** (`gemini-3.5-flash-lite`) | Reading photos (twice), classifying a reply ("I don't know", off-topic), optional rewording, and **proposing new wrong rules** that SymPy then checks. **Never the judge of correctness** (Section 3.7) |
| Hosting | **Vercel**: static frontend + one Python serverless function | Sessions travel with the browser, **encrypted** (Fernet), because serverless functions keep no memory |
| Tests | pytest (328 backend tests), Playwright + Edge for browser checks | See Section 6 |

## Where to find what the brief asks for

| The brief asks for | Section |
|---|---|
| How I approached the problem, and why this approach over the obvious one | [1](#1-the-problem-and-the-assumptions-i-made), [2](#2-why-not-the-obvious-approach), [3](#3-how-it-works) |
| The test cases I tried | [4](#4-the-demo-students), [6](#6-test-cases-and-actual-results) |
| Where the AI still fails, and what I would do next | [7](#7-where-it-still-fails), [8](#8-what-i-would-do-next) |
| How to run it | [9](#9-setup-and-run) |
| Presentation for the demo video | [docs/MANAN_AI_Seekho.pptx](docs/MANAN_AI_Seekho.pptx): problem, competitors, flow, Misconception Lab, both students, architecture, AI decisions, tests and limits. Every number in it comes from this README |

---

## 1. The problem, and the assumptions I made

The brief asks for an AI that helps a student understand **where their thinking broke down** and **reach the
correct solution**. I read that as two separate jobs. Finding the wrong line is easy for a computer. Finding the
*wrong belief* behind it, and changing it, is the hard part.

Where the brief was open, I chose:

| Question | Assumption |
|---|---|
| Which maths? | Class 10 (NCERT): **linear equations** in x; **quadratic equations** ax² + bx + c = 0; **arithmetic progressions** (n-th term, sum of n terms); **coordinate geometry** (distance, midpoint, section formula); **trigonometric values** at 0°, 30°, 45°, 60°, 90°. Plus **simple and compound interest** (Class 8 in CBSE, Class 9 in ICSE), the one word-problem topic, added because it is where logic errors are most common. Each is narrow on purpose: every step can be checked exactly. Other word problems, proofs and identities are out of scope. |
| Which language? | English only. |
| How much per session? | One question per session. |
| Accounts, storage? | None. Photos are read once and never stored. Locally, sessions live in memory. On Vercel (no memory between requests) the session travels with the browser, **encrypted**, so the browser cannot read the answers inside it (Section 3). |
| Which topic is it? | Recognised from the question text by deterministic code, never by the LLM. The student can fix the question on the confirm screen, and the topic is recognised again. |
| The two students in the demo? | **Simulated.** They are rule-based policies (Section 4), labelled "simulated" everywhere in the app, the summary and the teacher note. |
| "Reach the correct solution" | The student fixes the broken line, then **finishes their own solution** line by line (every line checked), then proves it on a new problem. A full worked solution is shown only after the session ends, and never counts as mastery. |
| "Where their thinking broke down" | Not only *which line*, but *what kind* of mistake: a slip in a sum, a misremembered rule, or a **logic error** (a method that does not fit the situation). Each needs different help (Section 3.2). |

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

**What MANAN AI does differently is narrow:**

1. **Competing hypotheses, tested, not guessed.** The first wrong line is matched against a deterministic library
   of **34 known wrong rules** ("bugs") across the seven topics, plus two baseline explanations: *a slip* and *a gap
   in arithmetic or signs*. These sit in an **evidence ledger** the student can see.
2. **A probe chosen because the hypotheses disagree.** The system asks the one question where the explanations
   predict *different* answers. For `2(x+3)=14 → 2x+3=14`: "Work out 3(x + 2) when x = 1". The wrong rule predicts
   5; a slip predicts 9. The answer moves the ledger. One answer only ever makes a hypothesis *leaning*; it takes a
   second observation to call it *supported*.
3. **Mastery is gated on a verified transfer.** The student must solve a new problem of the same kind with **every
   step checked**. A right answer reached through a wrong step does not count.
4. **A logic error is not treated like a calculation error.** A photo-solver or a chat tutor re-explains the
   arithmetic. But if a student used simple interest where the money compounds, every number they wrote is
   right; re-checking sums cannot find it. MANAN AI says so ("Your arithmetic may well be right. The question is
   whether the method fits this situation"), skips the algebra sandbox, and starts from the situation: a table
   following ₹1000 through the bank year by year.
5. **The student finishes their own solution.** After the fix, the tutor goes back to the student's own problem
   instead of showing a model answer, so a second mistake further down is caught and worked on too.
6. **An honest handoff.** After three failed teaching approaches the tutor says *"I have not found a way that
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

### 3.1 Seven topics, one loop

Linear equations use the original engine (each line has the same solution set as the line before it). The five
other topics share one engine (`backend/domains/`). The question is read into a **problem** (kind and numbers), and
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
| Word problems | "The length of a rectangle is 3 m more than its breadth. Its area is 40 m²." | an **equation** is right when the real values of the unknowns make it true (`x(x + 3) = 40` with x = 5 or x = 8, whatever the letter stands for); a value line by its role (`length = 8`, `son = 5`); "The integers are 7 and 8" as an answer | **logic:** perimeter written for area · years added for one person only · "n times" on the wrong person · consecutive odd numbers as x, x + 1 · negative root kept |
| Interest | compound interest on ₹8000, 2 years, 10% | value of `A`, `CI`/`SI`, `P`, `R`, `n`, or a year-by-year balance (`A1 = 8800`); `₹`, `Rs`, `8,000` and `10%` are read | **logic:** simple interest used for compound · amount given for interest (or the reverse) · half-yearly ignored · months used as years; **rule:** R not divided by 100 |

Trig wrong rules are **transformations of the expression tree** (swap sin and cos, invert tan), so their
predictions are computed, not typed in by hand. The parser gained `sqrt`, `sin`, `cos`, `tan` (degrees), switched
**off** by default: the linear path parses exactly as before.

### 3.2 Three kinds of mistake, three kinds of help

"Where the thinking broke down" has more than one answer. The tutor labels every explanation in the ledger, in
the summary and in the teacher note:

| Kind | What it looks like | How it is detected | How the tutor helps |
|---|---|---|---|
| **Calculation slip** | The method fits; one number is wrong: `8000 × 1.21 = 9860` | The line does not follow, and matches **no** wrong rule; the probe answer is right | "What should line 3 say?" The student rewrites only that line |
| **Rule error** | A misremembered rule or formula: `2(x + 3) → 2x + 3`, `aₙ = a + nd`, `SI = P × R × T` | The line is exactly what a known wrong rule produces, and the probe answer matches that rule | Test the rule with numbers in the sandbox, then another view, drills, worked examples |
| **Logic error** | Every number is right for a method that **does not fit the situation**: simple interest where money compounds; `A = 9680` when the question asks for the interest | The line (or the **last** line, even when it is correct arithmetic) matches a *method* rule | "Your arithmetic may well be right. The question is whether the method fits this situation." No algebra sandbox: it starts with the situation (the bank balance year by year), then situation questions ("In year 2, how much is in the account?") |

The last row is why a correct-looking solution can still be flagged: for *"Find the compound interest…"*,
working that ends `A = 9680` has no wrong arithmetic, but it answers a different question.

### 3.3 Making it feel like a tutor (without slowing it down)

The tutor is a character, **Manan**: an original animated SVG drawn for this project. It floats and blinks,
**thinks** (maths symbols orbit its head, the antenna glows) while a line is being checked, tilts its head when it
asks a diagnostic question, smiles and hops when a line checks out, and looks encouraging while teaching. Maths
symbols drift behind the home page, and each step and topic has an icon.

Every page shares one look, in the same indigo-to-violet colours: a sticky see-through header with a
journey bar (an icon for each of the five steps, a shimmer as it fills), pages that fade up when they open,
sections that appear as you scroll, cards that lift on hover, and a site footer. The home page is a full landing
page (a live-looking preview of the tutor at work, how it works, the three kinds of mistake, the seven topics, a
comparison with answer apps). Upload has drag-and-drop zones and photo tips; typing has a live preview of each
line; confirming shows how sure the reader was about each line; the Lab has a connected step timeline and
evidence meters; the summary opens with a banner (maths-symbol confetti on mastery) and four stat tiles.

I chose this over a downloaded 3D model on purpose: a three.js scene plus a glTF model adds roughly 0.5–3 MB, and
the students this is for often use low-end Android phones on mobile data. The character is a few kilobytes, needs
no network, is hidden from screen readers (the words carry the meaning), and stops moving for anyone who has
"reduce motion" switched on.

### 3.4 Word problems: checking the setup, not only the algebra

In a word problem most mistakes happen **before** the algebra: the sentence becomes the wrong equation. The
algebra after it can be perfect, so a checker that only compares line with line would mark every later line as
"follows correctly" and never find the real problem. `backend/domains/word.py` does three things instead:

1. **An equation is checked against the situation.** The question is read (by regular expressions, not by the
   LLM) into one of three families, and SymPy works out the true value of each unknown (breadth 5, length 8). A
   line like `x(x + 3) = 40` is right if *some* unknown makes it true, so it does not matter whether the student's
   x is the breadth or the length. `2(x + x + 3) = 40` is true for neither, so it is the first changed line.
2. **The wrong equation is matched to a wrong rule** by solving the situation the way the rule would: the
   "perimeter for area" rule gives breadth 8.5, and 2(8.5 + 11.5) = 40, so that rule explains the line. The
   following lines (`4x + 6 = 40`, `x = 8.5`, the answer) are marked as *following from* line 2, not as new errors.
3. **The tutor points at the sentence, not the answer.** For a wrong equation: *"Line 2 is the equation you
   built from the question. Your algebra may be fine; the question is whether the equation says what this
   sentence says: 'Its area is 40 m².'"* For a wrong final answer it tests **the student's own numbers** against
   each sentence: *"10 is 6 more than 4: that does NOT fit. 10 × 4 = 40: that fits."* Neither gives away the
   right equation or the right numbers. The teaching table uses a different rectangle (area and perimeter side by
   side), never this problem's numbers.

### 3.5 Bad handwriting

A misread digit looks exactly like a student's mistake, and teaching a misconception the student does not have
is the worst thing this tutor can do. So the photo path has four layers:

| Layer | What happens | Where |
|---|---|---|
| Before sending | The photo is turned upright (EXIF), shrunk to 1800 px, made grey and contrast-stretched in the browser. A dark or blurry photo gets a warning while the student can still retake it (mean brightness, and the variance of the Laplacian as a sharpness measure) | `frontend/src/lib/photo.ts` |
| Two readings | Gemini reads the page twice in parallel: once normally, once character by character with a list of easily confused pairs (1/7, 4/9, 3/8, 5/6, + / −, x / ×). A line the two readings disagree on gets low confidence and keeps the other reading | `backend/vision/extract.py` (`merge_readings`) |
| The student confirms | Each line is shown beside a **crop of their own photo** (Gemini returns where each line is), with "I also read it as … · Use this" when the readings differ. A retake message says *why* (too dark, cut off, sideways, several questions) | `TranscriptConfirm.tsx`, `PhotoCrop.tsx`, `UploadPanel.tsx` |
| Before diagnosing | If the first changed line came from a photo and either the reader was unsure or **one** confusable character would make it follow, the tutor asks *"Is line 3 exactly '2x = 3'? Reply yes, or type the line as you wrote it."* It never says which character. "Yes" starts the diagnosis; a retyped line is checked again | `backend/tutor/misread.py`, new phase `reread` |

Typed lines, demo lines and lines the student edited are trusted, and never asked about. The photo stays in the
browser's memory for the crops; it is never stored.

### 3.6 The Misconception Lab as an experiment bench

The Lab already ran experiments (a probe is an experiment whose possible results are the explanations'
predictions), so the screen now shows them that way, with CSS and SVG only (no extra libraries) and no motion for
anyone with "reduce motion" on:

- **Experiment result card.** After the student answers a probe, never before, a card shows what each
  explanation predicted, ticks the one their answer matched, and says which way the evidence moved.
- **Beakers in the evidence ledger.** Each explanation's liquid level shows its state (ruled out → supported), and
  bubbles rise when new evidence arrives.
- **A pipeline of steps.** Reasoning flows down the step timeline and stops at a pulsing valve on the first line
  that changed the solution.
- **A balance in the sandbox.** The two sides of the student's rule are weighed: level when equal, tipped when not.
- **Four stations.** The four teaching approaches are shown as stations on a bench: done, current, still to come.

### 3.7 Where AI is used, and why it is used there

The design is **neuro-symbolic**: the LLM does what it is good at (reading handwriting, understanding a
student's words, imagining *how* someone could have gone wrong), and exact maths decides everything that has a
right answer. An LLM that grades maths is usually right and sometimes confidently wrong, and a tutor that is
confidently wrong about a 15-year-old's work does real harm; it can also give the answer away.

| Job | Who does it | Why |
|---|---|---|
| Read the photo: every line, where it is on the page, why a retake is needed | **Gemini vision, twice** (two prompts in parallel, merged) | Handwriting is perception: only a vision model can do it. Two readings expose the lines it is unsure of |
| **Propose a wrong rule when none of the 34 known ones fits** | **Gemini** proposes up to 3; **SymPy** keeps one only if it reproduces the student's step exactly | The library can never be complete; an LLM can imagine misconceptions, but it can also invent plausible nonsense, so every proposal is checked |
| Understand the student's reply ("idk", an answer, an explanation, off-topic) | **Gemini**, with a rule-based fallback | Students write freely |
| Word every tutor message warmly | **Gemini** (templates in demo mode), every message passed through the answer-leak guard | Tone matters; the guard means the LLM can never reveal the answer |
| Is this line correct? What is the answer? | **SymPy only** | Must be exact |
| Which question tells the explanations apart, and what does each predict? | **Code**: probes on fresh numbers where the explanations disagree | Must be computed, not guessed |
| Is the student finished, has the student mastered it? | **Code** (a new problem, every step checked) | Mastery must be earned, not judged by a model |

**The AI-proposed rules, step by step** (`backend/tutor/hypothesize.py`). A student writes `x/2 + x/3 = 5` and then
`2x/5 = 5`. No known rule fits. Gemini is asked for up to three wrong rules, each in a form the code can run:
either a rewrite (`a/b + a/c = 2a/(b + c)`, with a = x, b = 2, c = 3) or a solving step (`ax = b  →  x = b − a`). A
proposal is kept only if **all** of these hold, checked by code:

1. it parses with the whitelist parser (the LLM's text is never `eval`ed or `sympify`ed);
2. it is **false in general** (a true law is not a mistake), and it is not a trivial "a = a − c" that could explain
   any slip;
3. its left side, with the binding, really appears in the student's line;
4. applying it turns the line into **exactly** the student's next line (up to a constant factor).

A kept rule enters the evidence ledger as an *open* hypothesis, marked "AI-proposed · maths-checked". It is then
tested like every other rule: a probe on **fresh numbers** where the rule and the right method disagree ("Work out
3/4 + 3/5"). So the LLM never decides what the student believes; the student's own answer does. A rewrite rule
also gets the sandbox (test the rule with your own numbers); a solving-step rule starts from another view.

**Measured** (`backend/scripts/ai_hypothesis_eval.py`, live Gemini, 10 wrong steps the library does not know):

| Wrong step | Rule kept (as checked by SymPy) |
|---|---|
| `x/2 + x/3 = 5` → `2x/5 = 5` | a/b + a/c = (a + a)/(b + c): "Adds both numerators and denominators" |
| `3x = 12` → `x = 12 − 3` | ax = b → x = b − a |
| `x/3 + 2 = 5` → `x + 2 = 15` | x/a + b = c → x + b = ac: multiplies only one term |
| `−3x = 12` → `x = 4` | −ax = b → x = b/a: "Ignores the negative sign when dividing" |
| `x/4 = 3` → `x = 3/4` | x/a = b → x = b/a: "Divides instead of multiplies" |
| `x/5 = 2` → `x = 7` | x/a = b → x = b + a |
| `4x + 2x = 18` → `8x = 18` | ax + bx = abx: "Multiplies coefficients when adding like terms" |
| `3(2x) + 4 = 22` → `5x + 4 = 22` | none kept (the proposals did not reproduce the step) |
| `6x = 18` → `x = 108` | none (no proposal came back: Gemini was returning 503 "high demand") |
| `3(x + 4) = 2(x + 4)` → `3 = 2` | none, correctly: dividing by a factor that could be zero is not a rewrite rule |

Over two runs, **7 of the 9** steps that have a rule were explained, and **every kept rule was the misconception I
had written down for the case**, compared by code (same predicted answers on three fresh probes). No wrong rule
was ever kept. The first run kept only 1 of 10. That run showed Gemini writing most slips as *solving steps* and
using a fourth letter, so the checker gained the equation form and letter merging. The cost is one Gemini call,
and only when no known rule fits.

### Architecture

No database:

```
React 18 + TypeScript + Tailwind v4 (Vite) ──/api──► FastAPI
  useReducer state, no maths in the browser    verify/ (own parser → SymPy), domains/ (5 more topics)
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

## 4. The demo students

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

**A logic error: Simple and compound interest.** Question: *Find the compound interest on ₹8000 for 2 years at
10% per annum compounded annually* (answer ₹1680).

| Student (simulated) | Attempt | What the tutor does |
|---|---|---|
| Quick | `A = 8000 × 1.21`, `A = 9860` ✗, `CI = 1860` | **Calculation slip** (no rule matches): "What should line 3 say?" → `A = 9680`, finishes `CI = 1680` → new problem → mastery |
| Confused | `SI = 8000 × 10 × 2 / 100 = 1600`, `CI = 1600` | **Logic error**: "Your arithmetic in line 1 may well be right. The question is whether the method fits this situation." Probe: CI on ₹2000 at 10% for 1 year, half-yearly (simple interest predicts ₹200, the truth is ₹205) → ledger *supported* → the year-by-year bank table (no sandbox) → situation drills → worked examples → handoff. The teacher note says "Type of error: Logic error (wrong method) … start from the situation" and suggests a passbook role-play |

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
| RQ1 | Can the photo be transcribed reliably enough to grade? | Live Gemini on sample photos read twice; disagreements flagged; each line confirmed beside its photo crop; a one-character misread asked about before diagnosis (`test_photo.py`) | Synthetic images only (see 6.3). **Real handwriting not yet measured.** |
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
328 passed in 11.7s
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
| `test_interest.py` | **logic vs calculation errors**: four phrasings recognised (₹ / Rs, `5,000`, months, half-yearly); the right method written three ways (formula, year by year, with ₹ and commas) all check out; each logic error found and typed `method` (simple for compound, amount for interest even when unlabelled, half-yearly ignored, months as years); a slip matches no rule and is typed `calculation`; R not divided by 100 is a `rule` error; a logic error starts with "Your arithmetic may well be right…" and is taught from the situation table, not the sandbox; both students end as expected, the answer never leaks, the teacher note names the type | new examples | 16 passed |
| `test_photo.py` | **bad handwriting**: two readings that disagree lower the confidence and keep the other reading (spacing is not a disagreement); a line only one reading saw is marked unsure; a failed second reading changes nothing; `2x = 3` (an 8 read as 3) is asked about before any diagnosis, without naming the fix, and retyping `2x = 8` makes the attempt check out; "no" re-asks, "yes" starts the diagnosis; typed lines are never questioned; photo positions, second readings and the retake reason reach the browser; the experiment result appears only after the probe is answered | new | 8 passed |
| `test_word.py` | **word-problem setup**: three families recognised, a question with no whole-number answer is not; any correct equation accepted whatever the letter stands for (`x(x + 3) = 40`, `y(y − 3) = 40`, `l × b = 40`); perimeter-for-area found, typed as a logic error and explained by naming the area sentence without the answer; ages with years added to one person, and a kept negative root, found; a wrong answer tested against each sentence with the student's own numbers; both demo students reach a diagnosis without the answer leaking | new | 6 passed |
| `test_hypothesize.py` | **AI-proposed rules (LLM mocked)**: a rule that reproduces the step is kept and gets probes on fresh numbers; a wrong binding, a true law, a trivial "explains any slip" claim, a rule for a different step and injected code are all rejected; a kept rule enters the ledger as `ai_proposed`, the student's probe answer moves it to "leaning" and the sandbox then tests the AI's rule; no proposal or no LLM leaves the old behaviour; the rule never reaches the browser | new | 5 passed |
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
| Every page at 390 and 1440 px: home, upload, type, confirm, Lab, summary after mastery and after a hand-off (`scripts/ui_tour.py`) | simulated + typed | **Passed.** 16 views, no overflow, no console errors |
| Livelier UI and the interest topic in Edge at 390 and 1440 px (`scripts/ui_lively.py`): home with the tutor character, the confused interest student through to the summary | simulated | **Passed.** "Logic error" chip and situation table shown; no overflow, no console errors |
| A real (non-simulated) student: upload two photos, type every answer incl. an off-topic reply and a copied line (`scripts/ui_typed.py`) | real flow, my input | **Passed.** Reached mastery; no "simulated" badge |
| Live Gemini transcription of a sample photo (`scripts/photo_check.py`) | real API, **synthetic image** | **Passed.** Question + 4/4 lines read exactly, confidence 0.98–0.99. The image uses a handwriting-style *font*, not real handwriting |
| Live Gemini phrasing for both students, `DEMO_MODE=false` (`scripts/live_phrase_check.py`) | real API, simulated students | **Passed safety.** 13 LLM messages + 2 template fallbacks (free-tier rate limit hit); 0 leaks, 0 messages with ≠ 1 question. Wording was repetitive |
| Both students for **interest and word problems** (and quadratics as a control) in Edge at 390 and 1440 px (`scripts/ui_domains.py`) | simulated | **Passed.** All reach the expected ending; the experiment result card appears in every confused run; no overflow, console or KaTeX errors. This run found a bug: the "picture the situation" message talked about money for a rectangle question. It now uses each topic's own example |
| **Two readings** of a handwriting-font photo through `/api/analyze` (live Gemini) | real API, **synthetic image** | **Passed.** 4/4 lines read exactly, each with its position on the page. Gemini reported confidence 1.0, which the app treats as "typed, never question it", so photo lines are now capped at 0.99 |
| The photo path in Edge: upload, crops beside each line, then the "did I read line 3 right?" question for an 8 written as a 3 (`scripts/ui_photo.py`) | real API, synthetic image | **Partly passed.** The photo was read exactly, the confirm screen showed 4/4 crops, and the tutor asked "Is line 3 exactly '2x = 3'?" before any diagnosis. Retyping the line in the browser could not be finished: Gemini returned "high demand" (503) and timeouts (504) for the rest of the session (the retype path is covered by `test_photo.py`). The first run found a real bug: on a clean page with little ink, the contrast stretch turned the paper black and Gemini asked for a retake ("dark"). The stretch now takes white from the paper. Since then, if one of the two readings fails, the other one is used |
| AI-proposed rules, live (`scripts/ai_hypothesis_eval.py`) | real API, my cases | **7 of 9** unknown mistakes explained, all correctly (Section 3.7) |
| A mistake no rule knows, typed in Edge (`scripts/ui_ai_rule.py`) | real API, my input | **Passed.** The ledger shows "Adds both the numerators and the denominators", marked AI-proposed · maths-checked; the diagnostic question uses fresh fractions (3/4 + 3/5). The first try got 503 from Gemini, so the app now retries once when the model is overloaded |
| A photo of real handwriting | real | **Not run yet** |
| A real Class 10 student | real | **Not run** |

### 6.4 Not built

TC20 knowledge-graph traversal beyond one prerequisite level · TC21 reducing help after success ·
TC27 pass/fail on the explanation (logged as supporting evidence only) · TC28 failure handling in the practice
mission.

## 7. Where it still fails

- **Real handwriting is unmeasured.** Messy writing, fractions and crossed-out work will misread. The confirm
  step is the safety net, and it relies on the student noticing.
- **Logic errors are modelled for interest and three word-problem families only** (rectangle area, consecutive
  integers, ages). A train, a boat, a mixture or a two-digit-number problem is not recognised and falls back to the
  linear checker. The families are found by regular expressions, so an unusual wording ("the breadth is 3 m less
  than the length") is missed too.
- **Word-problem equations with three or more letters are not checked**, and an equation that is *true* but not
  enough to solve the problem (`x + 3 = 8`) is accepted as a correct line.
- **The misread check catches one swapped character only.** Two misread characters in one line, or a misread
  that turns a right line into a *different* right-looking wrong line, still reach the diagnosis. The student
  confirming each line beside its photo crop is the main safety net.
- **Photo quality warnings are rough.** Brightness and sharpness are measured on the whole page, so a sharp page
  with one blurred corner passes, and very faint pencil can be called blurry. The student can always go on.
- **Two readings double the Gemini calls**, so the free tier's rate limit is reached twice as fast. During testing
  Gemini also timed out (504) for a few minutes; the app then says "please try again". `VISION_DOUBLE_READ=false`
  turns the second reading off.
- **Some logic errors give the same number as the right method.** For 1 year compounded annually, simple and
  compound interest are equal, so a student who used the wrong method cannot be caught on that question. The
  probe uses a different question to tell them apart, but the original attempt is graded as correct.
- **Scope:** seven narrow topics. Word problems only in the three families above, no proofs or
  trigonometric identities, no angles other than 0°, 30°, 45°, 60°, 90°. AP covers only the n-th term and the sum
  of n terms; coordinate geometry only distance, midpoint and section formula; quadratics need a real equation
  in x (the product of two consecutive numbers is handled by the word-problem topic, not by quadratics).
- **Unlabelled values are judged generously.** In the new topics a line with no label (`= 25`) counts as right if
  it equals *any* checked quantity (e.g. d² as well as d). A wrong value that happens to equal another quantity
  would pass. Labels (`d =`, `a10 =`) remove the doubt.
- **Topic recognition is by keywords and patterns.** An unusual wording ("the term after 17 in …") is not
  recognised and falls back to the linear checker, which then cannot read the lines. The student sees "I could
  not read line 1" rather than a wrong grade.
- **34 wrong rules, one per line.** A line with two combined mistakes, or a rule not in the library, first goes to
  Gemini for proposals (linear equations only so far). If none passes the checks, or Gemini is unavailable, it
  falls to "no known pattern" and the tutor asks about the step itself.
- **AI-proposed rules cover one rewrite or one solving step.** Two mistakes in one line, a rule needing more than
  three letters, or a step that changes the equation's shape (cancelling a factor) cannot be expressed, so nothing
  is kept. The rule's wording comes from the LLM: it is shown as written, not checked.
- **Gemini availability.** During testing on 17 December the model returned "high demand" (503) and timeouts (504)
  for long stretches. Every LLM job falls back safely (templates, the rule-based classifier, "no known pattern",
  "please try again" for photos), but the AI features are then simply missing.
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
2. **AI-proposed rules for every topic, not only linear equations**, and a growing library: a rule that is
   proposed, verified and then confirmed by students' probe answers again and again is a candidate for the fixed
   library (reviewed by a teacher first).
3. **More word-problem families** (speed–distance–time, boats and streams, two-digit numbers, AP savings
   problems), and a Gemini reader for unusual wordings that only proposes a family and its numbers: two
   independent readings must agree, and every number must appear in the question, before SymPy takes over.
4. **Measure the misread check on real photos**: how often does it ask, and how often was the line really
   misread? Then tune the confidence threshold from that, not from a guess.
5. Measure transcription on 50 real photos, line by line (`scripts/photo_eval.py` is ready for it).
6. A small study: does verified transfer today predict success a week later?
7. A teacher view that groups students by the rule they hold, and by kind of mistake (a class full of logic
   errors needs a different lesson from a class full of slips).
8. Hindi and other regional languages (the tutor character already carries no English text).
9. Track confidence over sessions (confident-but-wrong is the most useful flag a teacher can get).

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
python -m pytest -q                   # 328 passed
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

The checks in `scripts/` need the app running. The `ui_*.py` browser checks also need `pip install playwright`
and Microsoft Edge; set `MANAN_URL` to check a deployment instead of `http://localhost:5173/`.

**What is not in the repository:** `backend/.env` (the API key), virtual environments, `node_modules`, build
output and screenshots are all git-ignored. `.env.example` lists every setting with empty values.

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
| New topic `backend/domains/interest.py`; `error_type` on each rule and hypothesis; a "finished, but answers a different quantity" check in `domains/engine.py` | To tell logic errors from calculation errors, as asked |
| New `backend/tutor/hypothesize.py`; hypothesis source `ai_proposed`; `ai_rule` on the session (server only); `AI_HYPOTHESES` setting; one retry when Gemini is overloaded | AI-proposed, maths-checked rules (Section 3.7) |
| Two Gemini readings merged (`VISION_DOUBLE_READ`), `box` and `alt` on each step, `retake_reason` on the start response; new phase `reread` and move type `misread` (`backend/tutor/misread.py`) | Bad handwriting (Section 3.5) |
| New topic `backend/domains/word.py`, with optional hooks `show_check` and `diagnosis_lead` used by `domains/engine.py` | Word problems: checking the setup (Section 3.4) |
| `last_experiment` on each update and an `experiment` field in the reducer; new `ExperimentCard`, `LabVisuals`, `PhotoCrop` and `lib/photo.ts` | The Lab as an experiment bench (Section 3.6); the experiment is only sent after the probe is answered |
| `lucide-react` icons; new `TutorAvatar.tsx` and `MathBackdrop.tsx` | A livelier tutor, at a few KB (Section 3.3) |
| `backend/api/` renamed to `backend/web/` | On Vercel the root `api/` folder holds the serverless function; the same package name would clash |
| `store.py` encrypted-token mode, `api.ts` sends the token back, a header middleware in `main.py` | Serverless hosting keeps no memory between requests |
| New endpoints `POST /api/start` (typed working) and `GET /api/topics`; `topic` on `/api/demo/start`; `domain` on start responses | Typed path and topic picker |
| `Maths` shows sentences as text and typesets √, sin/cos/tan, ± and subscripts | Questions such as "Find the 10th term of the AP …" are not one formula |
| New presentational files: `AppHeader`, `JourneyProgress`, `Toast`, `Spinner`, `Maths`, `HomeView`, `Workspace`, `ui.ts`, `status.ts`, `app.css` | UI polish only; no application state outside the reducer |
