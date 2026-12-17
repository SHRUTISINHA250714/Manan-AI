"""HTTP layer only: validation, locking, error mapping. All logic lives in tutor/policy.py."""
from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, UploadFile

import store
from config import settings
from demo.personas import Persona, load_cache
from models import (SERVER_ONLY_FIELDS, ConfirmReq, DemoStartReq, DemoStepResponse, SandboxReq,
                    SandboxResponse, Session, SessionReq, StartResponse, TransferReq, TurnReq, TypedStartReq,
                    Update)
from tutor import policy
from tutor.report import build_summary
from tutor.sandbox import evaluate
from verify.parse import Unsupported
from vision.extract import ALLOWED_MIME, VisionUnavailable, transcribe

router = APIRouter(prefix='/api')


def _session(session_id: str) -> Session:
    s = store.get(session_id)
    if s is None:
        raise HTTPException(404, 'session not found')
    return s


def _run(fn, *args):
    try:
        return fn(*args)
    except policy.PhaseError as e:
        raise HTTPException(409, str(e))


@router.get('/health')
def health():
    return {'status': 'ok', 'demo_mode': settings.demo_mode, 'llm_configured': settings.llm_configured}


@router.get('/topics')
def topics():
    """Supported topics, each with a sample question and attempt for the 'type it in' path."""
    from domains import TOPIC_TITLES, TOPICS
    from domains.demos import DEMOS
    out = [{'id': 'linear', 'title': TOPIC_TITLES['linear'], 'question': '2(x + 3) = 14',
            'sample': ['2x + 3 = 14', '2x = 11', 'x = 5.5']}]
    for t in TOPICS[1:]:
        out.append({'id': t, 'title': TOPIC_TITLES[t], 'question': DEMOS[t]['question'],
                    'sample': DEMOS[t]['confused']})
    return out


def _start(s: Session, simulated: bool = False) -> StartResponse:
    return StartResponse(session_id=s.id, question=s.question, steps=s.steps, simulated=simulated, domain=s.domain)


@router.post('/demo/start', response_model=StartResponse)
def demo_start(req: DemoStartReq):
    if req.topic == 'linear':
        cache = load_cache(req.persona)
    else:
        from domains.demos import demo_lines
        cache = demo_lines(req.topic, req.persona)
    s = policy.new_session(store.new_id(), cache['question'], cache['lines'], persona=req.persona)
    store.put(s)
    return _start(s, simulated=True)


@router.post('/start', response_model=StartResponse)
def start_typed(req: TypedStartReq):
    """Typed question and working (no photo). The student is real: nothing is simulated."""
    lines = [{'text': t.strip()[:120], 'confidence': 1.0} for t in req.steps if t.strip()]
    if not lines:
        raise HTTPException(422, 'type at least one line of working')
    s = policy.new_session(store.new_id(), req.question.strip(), lines)
    store.put(s)
    return _start(s)


@router.post('/analyze', response_model=StartResponse)
async def analyze(question_image: UploadFile = File(...), attempt_image: UploadFile = File(...)):
    imgs = []
    for f in (question_image, attempt_image):
        if f.content_type not in ALLOWED_MIME:
            raise HTTPException(415, 'upload a JPEG, PNG, WebP or HEIC photo')
        data = await f.read(settings.max_upload_bytes + 1)
        if len(data) > settings.max_upload_bytes:
            raise HTTPException(413, 'photo is larger than 8 MB')
        imgs.append((data, f.content_type))
    try:
        t = transcribe(imgs[0][0], imgs[0][1], imgs[1][0], imgs[1][1])
    except VisionUnavailable as e:
        raise HTTPException(503, str(e))
    # A photo line is never fully trusted (1.0 means typed), so the 'did I read it right?' check can still run.
    lines = [{'text': l.text, 'confidence': min(l.confidence, 0.99), 'box': l.box, 'alt': l.alt}
             for l in t.lines if not l.crossed_out]
    if t.needs_retake or not lines:
        return StartResponse(session_id='', question=t.question, steps=[], needs_retake=True,
                             retake_reason=t.retake_reason or ('' if lines else 'not_maths'))
    s = policy.new_session(store.new_id(), t.question or lines[0]['text'], lines)
    store.put(s)
    return _start(s)


@router.post('/confirm', response_model=Update)
def confirm(req: ConfirmReq):
    with store.lock:
        s = _session(req.session_id)
        out = _run(policy.confirm, s, req.steps, req.question)
        store.put(s)
        return out


@router.post('/turn', response_model=Update)
def turn(req: TurnReq):
    with store.lock:
        s = _session(req.session_id)
        out = _run(policy.handle_turn, s, req.text, req.confidence)
        store.put(s)
        return out


@router.post('/demo/step', response_model=DemoStepResponse)
def demo_step(req: SessionReq):
    with store.lock:
        s = _session(req.session_id)
        if not s.persona:
            raise HTTPException(409, 'not a simulated session')
        if s.domain != 'linear':
            from domains.demos import DomainPersona
            p = DomainPersona(s.persona, s)
        else:
            p = Persona(s.persona)
        if s.phase == 'confirm':
            reply = '(confirms the transcription)'
            out = _run(policy.confirm, s, [st.text for st in s.steps], None)
        elif s.phase == 'transfer':
            steps = p.transfer_steps(s.twin if s.domain != 'linear' else s.twin['text'])
            reply = '\n'.join(steps)
            out = _run(policy.submit_transfer, s, steps, p.confidence())
        elif s.phase in ('mastered', 'handoff'):
            raise HTTPException(409, 'this session has ended; see the summary')
        else:
            reply = p.reply(s.pending_move)
            out = _run(policy.handle_turn, s, reply, None)
        store.put(s)
        return DemoStepResponse(student_reply=reply, simulated=True, update=out)


@router.post('/sandbox', response_model=SandboxResponse)
def sandbox(req: SandboxReq):
    _session(req.session_id)                       # sandbox is stateless but scoped to a session
    try:
        return evaluate(req.claim, req.values)
    except Unsupported as e:
        raise HTTPException(422, str(e))


@router.post('/transfer/submit', response_model=Update)
def transfer_submit(req: TransferReq):
    with store.lock:
        s = _session(req.session_id)
        out = _run(policy.submit_transfer, s, req.steps, req.confidence)
        store.put(s)
        return out


@router.post('/solution')
def solution(req: SessionReq):
    """The full worked solution of the ORIGINAL problem, only once the session has ended. It is logged
    as shown and never counts as mastery."""
    from tutor.repair import worked_solution
    with store.lock:
        s = _session(req.session_id)
        if s.phase not in ('handoff', 'mastered'):
            raise HTTPException(409, 'the worked solution is available when the session has ended')
        steps = worked_solution(s)
        s.solution_shown = True
        s.answer_revealed = True
        store.put(s)
        return {'steps': steps, 'note': 'Shown to you, so it does not count as mastery.'}


@router.get('/summary/{session_id}')
def summary(session_id: str):
    return build_summary(_session(session_id))


@router.get('/session/{session_id}')
def session_view(session_id: str):
    s = _session(session_id)
    data = s.model_dump(exclude=SERVER_ONLY_FIELDS)
    pm = s.pending_move
    data['pending_move'] = {'type': pm.type, 'payload': pm.payload} if pm else None
    return data
