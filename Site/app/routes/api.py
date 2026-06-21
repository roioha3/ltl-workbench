from fastapi import APIRouter
from pydantic import BaseModel, field_validator

from ..services import ltl_service

router = APIRouter(tags=["api"])

MAX_EXAMPLES_PER_LABEL = 500
MAX_EXAMPLE_LENGTH = 500


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class ParseFormulaRequest(BaseModel):
    formula: str

    @field_validator("formula")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("formula must not be empty")
        return v.strip()


class SatisfactionRequest(BaseModel):
    formula: str
    word: str

    @field_validator("formula", "word")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("field must not be empty")
        return v.strip()


class HomomorphismRequest(BaseModel):
    source: str
    target: str
    free: bool = False

    @field_validator("source", "target")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("field must not be empty")
        return v.strip()


class FragmentRequest(BaseModel):
    formula: str
    operators: list[str]

    @field_validator("formula")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("formula must not be empty")
        return v.strip()


class AnalyzeFormulaRequest(BaseModel):
    formula: str
    ap: str = ""

    @field_validator("formula")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("formula must not be empty")
        return v.strip()


class UniqueCharacterizationRequest(BaseModel):
    formula: str
    ap: str = ""
    domain: str = "transfinite"
    prune_examples: bool = True
    pruning_mode: str | None = None  # deprecated back-compat override; prefer prune_examples

    @field_validator("formula")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("formula must not be empty")
        return v.strip()


class CheckSampleFitRequest(BaseModel):
    target_formula: str
    candidate_formula: str
    ap: list[str] = []
    domain: str = "transfinite"
    positive_examples: list[str] = []
    negative_examples: list[str] = []

    @field_validator("target_formula", "candidate_formula")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("field must not be empty")
        return v.strip()

    @field_validator("positive_examples", "negative_examples")
    @classmethod
    def limit_examples(cls, v: list[str]) -> list[str]:
        if len(v) > MAX_EXAMPLES_PER_LABEL:
            raise ValueError(f"at most {MAX_EXAMPLES_PER_LABEL} examples per label are supported")
        for ex in v:
            if len(ex) > MAX_EXAMPLE_LENGTH:
                raise ValueError(f"example strings must be at most {MAX_EXAMPLE_LENGTH} characters")
        return v


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/parse-formula")
async def parse_formula(req: ParseFormulaRequest):
    return ltl_service.parse_formula_service(req.formula)


@router.post("/analyze-formula")
async def analyze_formula(req: AnalyzeFormulaRequest):
    return ltl_service.analyze_formula_service(req.formula, req.ap)


@router.post("/satisfaction")
async def satisfaction(req: SatisfactionRequest):
    return ltl_service.check_satisfaction_service(req.formula, req.word)


@router.post("/homomorphism")
async def homomorphism(req: HomomorphismRequest):
    return ltl_service.check_homomorphism_service(req.source, req.target, req.free)


@router.post("/fragment")
async def fragment(req: FragmentRequest):
    return ltl_service.check_fragment_service(req.formula, req.operators)


@router.post("/unique-characterization")
async def unique_characterization(req: UniqueCharacterizationRequest):
    return ltl_service.unique_characterization_service(
        req.formula, req.ap, req.domain,
        pruning_mode=req.pruning_mode, prune_examples=req.prune_examples,
    )


@router.post("/check-sample-fit")
async def check_sample_fit(req: CheckSampleFitRequest):
    return ltl_service.check_sample_fit_service(
        req.target_formula, req.candidate_formula, req.ap, req.domain,
        req.positive_examples, req.negative_examples,
    )
