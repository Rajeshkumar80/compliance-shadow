"""Document screening endpoint: upload a file, get possible rule breaches."""

from __future__ import annotations

from datetime import datetime
import hashlib
from pathlib import PurePosixPath
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.compliance.document_check import check_document
from app.core.auth import get_current_org
from app.repository.factory import get_repository
from app.repository.repository import Repository
from app.ingestion.upload_extract import (
    FileTooLarge,
    UnsupportedFileType,
    extract_upload,
)
from app.schemas.document_check import DocumentCheckResponse

router = APIRouter(prefix="/document-checks", tags=["document-checks"])


@router.post("", response_model=DocumentCheckResponse)
async def screen_document(
    file: UploadFile = File(...),
    jurisdiction: Optional[str] = Form(None),
    organisation_id: str = Depends(get_current_org),
    repository: Repository = Depends(get_repository),
) -> DocumentCheckResponse:
    """Extract text from an upload and screen it against the rule library.

    Supported: PDF, DOCX, TXT, MD, CSV. Every finding requires human review.
    Persists the document and findings into the SQLite database so they appear
    in Dashboard, Findings, and Evidence & Approvals.
    """
    content = await file.read()
    filename = PurePosixPath((file.filename or "upload").replace("\\", "/")).name
    try:
        extraction = extract_upload(filename, content)
    except FileTooLarge as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except UnsupportedFileType as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    text = extraction["text"]
    if not text.strip():
        raise HTTPException(
            status_code=422,
            detail="no text could be extracted from the file",
        )

    result = check_document(
        text=text,
        filename=filename,
        source_format=extraction["source_format"],
        repository=repository,
        organisation_id=organisation_id,
        jurisdiction=jurisdiction,
        uncertainty=extraction.get("uncertainty"),
    )

    # Persist the uploaded document in SQLite
    content_hash = hashlib.sha256(content).hexdigest()
    doc = repository.create_source_document(
        organisation_id,
        {
            "source_url": filename,
            "authority": "Company Policy Document",
            "title": filename,
            "publication_date": datetime.utcnow().strftime("%Y-%m-%d"),
            "content_hash": content_hash,
            "duckduckgo_query": "uploaded_policy_check",
        },
    )
    repository.create_document_version(
        organisation_id,
        doc.source_id,
        {
            "version_label": "v1",
            "retrieval_timestamp": datetime.utcnow(),
            "extraction_status": "complete",
        },
    )

    # Persist findings into SQLite so they appear in Findings and Evidence & Approvals
    for finding in result.get("findings", []):
        confidence = 0.90 if finding.get("finding_type") == "limit_breach" else 0.75
        rule_title = finding.get("rule_title") or finding.get("rule_id", "")
        row = repository.create_repository_finding(
            organisation_id,
            None,
            {
                "check_id": f"policy.{finding.get('finding_type', 'rule')}",
                "rule_id": finding.get("rule_id"),
                "severity": finding.get("severity", "medium"),
                "confidence": confidence,
                "status": "candidate",
                "file_path": filename,
                "line_range": None,
                "summary": f"{rule_title}: {finding.get('explanation', '')}",
                "recommended_action": (
                    f"Review company policy statement in {filename} against "
                    f"{finding.get('rule_id')} statutory requirements and update documentation."
                ),
                "requires_human_review": True,
            },
        )
        repository.create_finding_evidence(
            organisation_id,
            row.finding_id,
            {
                "excerpt": finding.get("document_excerpt") or finding.get("rule_excerpt"),
                "source_reference": filename,
                "source_url": finding.get("source_url"),
                "clause_reference": finding.get("clause_reference"),
                "document_version": "v1",
                "explanation": finding.get("explanation"),
                "rule_version": "v1",
            },
        )

    return DocumentCheckResponse(**result)
