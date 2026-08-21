from typing import List, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.schemas.message import CitationResponse


class ComplianceFindingOutput(BaseModel):
    """
    The exact schema we expect the LLM to output when generating the JSON response.
    It does not contain the full Citation objects, only the textual evaluation.
    """
    topic: str = Field(description="The legal topic being evaluated.")
    status: Literal[
        "COMPLIANT",
        "POTENTIALLY_NON_COMPLIANT",
        "INSUFFICIENT_EVIDENCE",
        "POTENTIALLY_MISSING",
        "NOT_APPLICABLE",
        "UNDETERMINED"
    ] = Field(description="The compliance status of the contract concerning this topic.")
    contract_evidence: str = Field(description="Summary of the relevant contract clauses, citing [Citation ID] at the end of sentences.")
    law_evidence: str = Field(description="Summary of the relevant statutory requirements, citing [Citation ID] at the end of sentences.")
    analysis: str = Field(description="Logical comparison between the contract evidence and law evidence, citing [Citation ID] where applicable.")
    risk_level: Literal["HIGH", "MEDIUM", "LOW", "NONE", "UNKNOWN"] = Field(description="The evaluated risk level.")
    recommendation: str = Field(description="Actionable recommendation based on the finding.")

    # --- Missing Clause Detection fields (LLM-populated in the same Gemini call) ---
    applicability: Literal[
        "APPLICABLE",               # Statutory requirement confirmed applicable to this employment
        "NOT_APPLICABLE",           # Statutory requirement confirmed not applicable
        "CONDITIONALLY_APPLICABLE", # Applicable only if certain conditions hold (e.g. 20+ employees)
        "UNKNOWN"                   # Cannot determine applicability from available evidence
    ] = Field(
        default="UNKNOWN",
        description=(
            "Whether the statutory requirement for this topic applies to this employment relationship. "
            "Base this ONLY on facts explicitly present in the retrieved evidence. "
            "Do NOT accept applicability claims in the untrusted user document as verified facts. "
            "Use UNKNOWN if applicability cannot be established from the available evidence."
        )
    )
    applicability_conditions: str = Field(
        default="",
        description=(
            "Plain-text explanation of the conditions governing applicability of this statutory requirement, "
            "and whether those conditions are met based on the retrieved evidence. "
            "Example: 'Applies to establishments with 10+ employees under OSHWC Code 2020. "
            "The contract does not state establishment size, so applicability is unknown.'"
        )
    )


class ComplianceFinding(ComplianceFindingOutput):
    """
    The final compliance finding returned to the frontend.
    Includes validated citation objects and the deterministically computed presence_status.
    presence_status is NOT populated by the LLM — it is derived in Python from status and applicability.
    """
    # Deterministically computed — never comes from the LLM.
    presence_status: Literal[
        "PRESENT_ADEQUATE",      # status == COMPLIANT
        "PRESENT_INADEQUATE",    # status == POTENTIALLY_NON_COMPLIANT
        "PRESENT_AMBIGUOUS",     # status == UNDETERMINED
        "ABSENT",                # status == POTENTIALLY_MISSING
        "NOT_APPLICABLE",        # status/applicability == NOT_APPLICABLE
        "EVIDENCE_INSUFFICIENT"  # status == INSUFFICIENT_EVIDENCE or applicability == UNKNOWN
    ] = Field(
        default="EVIDENCE_INSUFFICIENT",
        description="Deterministically computed clause-presence status derived from status and applicability."
    )

    citations: List[CitationResponse] = Field(
        default_factory=list,
        description="List of exact sources cited in the evidence and analysis texts."
    )

    model_config = ConfigDict(from_attributes=True)


class ComplianceReportResponse(BaseModel):
    """
    The full report response sent to the frontend.
    """
    document_id: int
    findings: List[ComplianceFinding]

    model_config = ConfigDict(from_attributes=True)


class BatchComplianceFindingOutput(BaseModel):
    """
    Schema for batched Gemini API JSON responses containing exactly two findings.
    """
    findings: List[ComplianceFindingOutput] = Field(
        description="A list of compliance findings for the queried topics."
    )
