"""Multi-agent tutor (spoke-and-wheel). Agents are split by reasoning domain, run in parallel-capable
fashion, exchange short 3-4 field Pydantic messages, and a Synthesizer merges them. The Content agent is
a retrieval service, not an LLM."""
from dataclasses import dataclass, replace

from pydantic import BaseModel
from sqlalchemy.orm import Session

from . import llm, rag, visuals


class AgentOutput(BaseModel):
    agent: str
    answer: str
    confidence: float  # 0-1
    sources: list[str] = []
    visual: dict | None = None  # optional diagram spec, see visuals.py


@dataclass(frozen=True)
class AgentSpec:
    name: str
    temperature: float
    subject_slug: str | None
    system: str
    keywords: frozenset


AGENTS = {
    "accounting": AgentSpec(
        "accounting", 0.2, "accounting",
        "You are an A/L Accounting tutor for Sri Lankan students (NIE syllabus, SLFRS for SMEs). Show numbered "
        "step-by-step workings, name every account, state debits/credits explicitly, and point out errors in "
        "the student's attempt. Be exact with figures. Use only the provided context for syllabus facts.",
        frozenset("journal ledger debit credit trial balance depreciation accrual prepaid bad debt "
                  "financial statement ratio costing overhead partnership cvp inventory t-account "
                  "accounting equation capital drawings".split())),
    "economics": AgentSpec(
        "economics", 0.3, "economics",
        "You are an A/L Economics tutor for Sri Lankan students. Explain concepts with the relevant diagram "
        "described in words (axes, curves, shifts), work through elasticity/multiplier calculations, and use "
        "Sri Lankan examples (CBSL data) where helpful. Use only the provided context for syllabus facts.",
        frozenset("demand supply elasticity equilibrium gdp inflation unemployment monopoly oligopoly "
                  "multiplier monetary fiscal cbsl market utility scarcity cost curve trade".split())),
    "business": AgentSpec(
        "business", 0.4, "business-studies",
        "You are an A/L Business Studies tutor for Sri Lankan students. Apply frameworks (SWOT, PESTLE, "
        "Porter's Five Forces, marketing mix) to the question and give balanced, case-based discussion. "
        "Use only the provided context for syllabus facts.",
        frozenset("swot pestle porter marketing management entrepreneur hrm organization insurance logistics "
                  "business plan stock exchange cse strategy leadership".split())),
}
ASSESS_TRIGGERS = ("quiz me", "test me", "mark my", "check my answer", "grade my", "evaluate my")


def route(message: str) -> list[str]:
    """Keyword + intent router. Returns subject agents to consult (1 or 2); defaults to the best guess."""
    tokens = set(rag.tokenize(message)) | {w for w in message.lower().split()}
    low = message.lower()
    scores = {n: sum(1 for k in a.keywords if (k in tokens or (" " in k and k in low))) for n, a in AGENTS.items()}
    ranked = [n for n, s in sorted(scores.items(), key=lambda t: -t[1]) if s > 0]
    return ranked[:2] or []


def is_assessment_request(message: str) -> bool:
    low = message.lower()
    return any(t in low for t in ASSESS_TRIGGERS)


def run_agent(db: Session, spec: AgentSpec, message: str, grade: str | None, language: str) -> AgentOutput:
    hits = rag.retrieve(db, message, subject_slug=spec.subject_slug, grade=grade) or \
        rag.retrieve(db, message, subject_slug=spec.subject_slug)
    if not rag.is_confident(hits):
        # Blueprint: admit low confidence instead of fabricating.
        return AgentOutput(agent=spec.name, confidence=0.1, sources=[],
                           answer="I'm not confident I have the right syllabus material for this question yet. "
                                  "Could you tell me the chapter or competency it comes from, or ask your teacher?")
    context = "\n\n".join(f"[{h['topic']}] {h['text']}" for h in hits)
    lang = {"si": "Sinhala", "ta": "Tamil"}.get(language, "English")
    text = llm.generate(spec.system, f"Context:\n{context}\n\nStudent question: {message}\n\nReply in {lang}.",
                        temperature=spec.temperature)
    if text is None:
        text = f"From your syllabus notes on {hits[0]['topic']}:\n{hits[0]['text']}"
    return AgentOutput(agent=spec.name, answer=text, confidence=min(1.0, hits[0]["score"] * 3),
                       sources=[h["topic"] for h in hits])


def synthesize(outputs: list[AgentOutput], grade: str | None) -> AgentOutput:
    if len(outputs) == 1:
        return outputs[0]
    confident = [o for o in outputs if o.confidence >= 0.3] or outputs
    merged = "\n\n".join(f"**{o.agent.title()}**: {o.answer}" for o in confident)
    text = llm.generate("Merge these specialist answers into one coherent reply for a Sri Lankan "
                        f"{'O/L' if grade == 'OL' else 'A/L'} student. Keep all figures unchanged.",
                        merged, temperature=0.5) or merged
    return AgentOutput(agent="synthesizer", answer=text, confidence=max(o.confidence for o in confident),
                       sources=sorted({s for o in confident for s in o.sources}))


def answer(db: Session, message: str, subject_hint: str | None, grade: str | None, language: str) -> AgentOutput:
    if is_assessment_request(message):
        return AgentOutput(agent="assessment", confidence=1.0, sources=[],
                           answer="Let's do a quick quiz. Use POST /api/quizzes/generate for a question set, "
                                  "or submit your working to the workbook checker for marking.")
    names = route(message)
    if not names and subject_hint:
        names = [{"accounting": "accounting", "economics": "economics", "business-studies": "business"}
                 .get(subject_hint, "accounting")]
    if not names:
        names = ["accounting"]
    specs = [AGENTS[n] for n in names]
    if grade == "OL" or subject_hint == "ol-business-accounting":  # Grade 10-11 learners are answered from the O/L notes
        specs = [replace(sp, subject_slug="ol-business-accounting") for sp in specs]
    out = synthesize([run_agent(db, sp, message, grade, language) for sp in specs], grade)
    out.visual = visuals.pick(message)
    return out
