"""Pydantic v2 schemas for CSV import responses."""

from pydantic import BaseModel, Field


class CsvRowError(BaseModel):
    """Validation or constraint error for a single CSV row."""

    row_number: int = Field(ge=2)
    reason: str
    raw_data: dict[str, str | None] = Field(default_factory=dict)


class CsvImportSummary(BaseModel):
    """Summary returned after processing a startup/founder CSV upload."""

    total_rows_processed: int = Field(ge=0)
    startups_created: int = Field(ge=0)
    startups_reused: int = Field(ge=0)
    founders_created: int = Field(ge=0)
    founders_reused: int = Field(ge=0)
    emails_created: int = Field(ge=0)
    duplicate_emails_skipped: int = Field(ge=0)
    failed_rows: list[CsvRowError] = Field(default_factory=list)
    transaction_mode: str = "row_level_savepoints"
