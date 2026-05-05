from fastapi import APIRouter, HTTPException
from models.schemas import ThesaurusEntry, ThesaurusUpdateRequest
from services.thesaurus_service import thesaurus_service

router = APIRouter()


@router.get("/", response_model=list[ThesaurusEntry])
def get_all_categories():
    """Get all canonical categories and their synonyms."""
    return thesaurus_service.get_all()


@router.post("/", response_model=ThesaurusEntry)
def add_category(entry: ThesaurusEntry):
    """Add or merge a new category entry."""
    thesaurus_service.add_entry(entry)
    return entry


@router.put("/", response_model=list[ThesaurusEntry])
def replace_all_categories(request: ThesaurusUpdateRequest):
    """Replace the entire thesaurus with a new set of entries."""
    thesaurus_service.update(request.entries)
    return thesaurus_service.get_all()


@router.get("/{canonical}", response_model=ThesaurusEntry)
def get_category(canonical: str):
    """Get a single category by its canonical name."""
    entry = next(
        (e for e in thesaurus_service.get_all() if e.canonical.lower() == canonical.lower()),
        None
    )
    if not entry:
        raise HTTPException(status_code=404, detail=f"Category '{canonical}' not found")
    return entry


@router.delete("/{canonical}")
def delete_category(canonical: str):
    """Delete a category entry by canonical name."""
    entries = thesaurus_service.get_all()
    new_entries = [e for e in entries if e.canonical.lower() != canonical.lower()]
    if len(new_entries) == len(entries):
        raise HTTPException(status_code=404, detail=f"Category '{canonical}' not found")
    thesaurus_service.update(new_entries)
    return {"deleted": canonical}
