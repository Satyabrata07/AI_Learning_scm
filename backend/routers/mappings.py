
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pathlib import Path
from tempfile import NamedTemporaryFile
from fastapi import UploadFile, File
from services.ingestion.mapping_service import generate_upload_mapping_suggestions
from database import get_db
from models import MappingApprovalDB
from schemas.mapping import MappingApprovalRequest, MappingResponse


router = APIRouter(
    prefix="/mappings",
    tags=["Data Mapping"]
)


# Get all saved mappings
@router.get("/", response_model=list[MappingResponse])
def get_mappings(db: Session = Depends(get_db)):

    return db.query(MappingApprovalDB).order_by(
        MappingApprovalDB.id.desc()
    ).all()


# Save or update a mapping suggestion
@router.post("/", response_model=MappingResponse)
def save_mapping(
    request: MappingApprovalRequest,
    db: Session = Depends(get_db)
):

    existing = db.query(MappingApprovalDB).filter(
        MappingApprovalDB.source_sheet == request.source_sheet,
        MappingApprovalDB.source_column == request.source_column,
        MappingApprovalDB.target_sheet == request.target_sheet
    ).first()

    if existing:
        mapping = existing
    else:
        mapping = MappingApprovalDB(
            source_sheet=request.source_sheet,
            source_column=request.source_column,
            target_sheet=request.target_sheet,
            target_column=request.target_column,
            confidence_score=request.confidence_score,
            confidence_level=request.confidence_level,
            status=request.status,
            reasons=request.reasons
        )

        db.add(mapping)

    mapping.target_column = request.target_column
    mapping.confidence_score = request.confidence_score
    mapping.confidence_level = request.confidence_level
    mapping.status = request.status
    mapping.reasons = request.reasons

    db.commit()
    db.refresh(mapping)

    return mapping


# Approve, reject or manually correct a mapping
@router.patch("/{mapping_id}", response_model=MappingResponse)
def update_mapping(
    mapping_id: int,
    request: MappingApprovalRequest,
    db: Session = Depends(get_db)
):

    mapping = db.query(MappingApprovalDB).filter(
        MappingApprovalDB.id == mapping_id
    ).first()

    if not mapping:
        raise HTTPException(
            status_code=404,
            detail="Mapping not found"
        )

    allowed_statuses = {
        "suggested",
        "approved",
        "rejected",
        "manual",
        "unmapped"
    }

    if request.status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid mapping status"
        )

    if request.status in {"approved", "manual"}:

        if not request.target_column:
            raise HTTPException(
                status_code=400,
                detail="A target column is required for approval"
            )

        duplicate = db.query(MappingApprovalDB).filter(
            MappingApprovalDB.id != mapping_id,
            MappingApprovalDB.target_sheet == request.target_sheet,
            MappingApprovalDB.target_column == request.target_column,
            MappingApprovalDB.status.in_(["approved", "manual"])
        ).first()

        if duplicate:
            raise HTTPException(
                status_code=409,
                detail="This target field is already assigned"
            )

    mapping.target_column = request.target_column
    mapping.target_sheet = request.target_sheet
    mapping.confidence_score = request.confidence_score
    mapping.confidence_level = request.confidence_level
    mapping.status = request.status
    mapping.reasons = request.reasons

    db.commit()
    db.refresh(mapping)

    return mapping
@router.post("/upload")
async def upload_mapping_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(
            status_code=400,
            detail="Only .xlsx Excel files are supported."
        )

    temp_path = None

    try:
        with NamedTemporaryFile(suffix=".xlsx", delete=False) as temp_file:
            temp_file.write(await file.read())
            temp_path = Path(temp_file.name)

        results = generate_upload_mapping_suggestions(temp_path)

        saved_count = 0

        for worksheet in results["worksheets"]:
            target_sheet = worksheet.get("target_sheet")

            if not target_sheet:
                continue

            for source_column, suggestion in worksheet["suggestions"].items():
                existing = db.query(MappingApprovalDB).filter(
                    MappingApprovalDB.source_sheet == worksheet["source_sheet"],
                    MappingApprovalDB.source_column == source_column,
                    MappingApprovalDB.target_sheet == target_sheet
                ).first()

                if existing:
                    continue

                mapping = MappingApprovalDB(
                    source_sheet=worksheet["source_sheet"],
                    source_column=source_column,
                    target_sheet=target_sheet,
                    target_column=suggestion["target_column"],
                    confidence_score=suggestion["confidence_score"],
                    confidence_level=suggestion["confidence_level"],
                    status=suggestion["status"],
                    reasons=suggestion["reasons"]
                )

                db.add(mapping)
                saved_count += 1

        db.commit()

        return {
            "message": "File processed successfully.",
            "file_name": results["file_name"],
            "worksheets_processed": results["total_worksheets_processed"],
            "mappings_saved": saved_count,
            "results": results["worksheets"]
        }

    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(error))

    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink()

@router.post("/bulk-approve")
def bulk_approve_mappings(db: Session = Depends(get_db)):

    # Find all high-confidence suggestions
    suggestions = db.query(MappingApprovalDB).filter(
        MappingApprovalDB.status == "suggested",
        MappingApprovalDB.confidence_level == "High",
        MappingApprovalDB.confidence_score >= 0.85,
        MappingApprovalDB.target_column.isnot(None)
    ).all()

    approved_count = 0
    skipped_count = 0
    skipped_mappings = []

    for mapping in suggestions:

        # Check whether another approved mapping uses this target
        duplicate = db.query(MappingApprovalDB).filter(
            MappingApprovalDB.id != mapping.id,
            MappingApprovalDB.target_sheet == mapping.target_sheet,
            MappingApprovalDB.target_column == mapping.target_column,
            MappingApprovalDB.status.in_(["approved", "manual"])
        ).first()

        if duplicate:
            skipped_count += 1
            skipped_mappings.append({
                "source_column": mapping.source_column,
                "target_column": mapping.target_column,
                "reason": "Target column already assigned."
            })
            continue

        mapping.status = "approved"
        approved_count += 1

    db.commit()

    return {
        "message": "Bulk approval completed.",
        "approved": approved_count,
        "skipped": skipped_count,
        "details": skipped_mappings
    }
