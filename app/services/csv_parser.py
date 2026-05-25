import csv
import io
from app.config import settings
from app.models import HospitalRow

REQUIRED_COLUMNS = {"name", "address"}


def validate_csv(content: bytes) -> list[str]:
    if not content.strip():
        return ["CSV file is empty"]

    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        return ["File must be UTF-8 encoded"]

    reader = csv.DictReader(io.StringIO(text))

    if not reader.fieldnames:
        return ["CSV has no headers"]

    columns = {f.strip().lower() for f in reader.fieldnames}
    missing = REQUIRED_COLUMNS - columns
    if missing:
        return [f"Missing required columns: {', '.join(sorted(missing))}"]

    rows = list(reader)

    if not rows:
        return ["CSV has headers but no data rows"]

    errors = []

    if len(rows) > settings.max_csv_rows:
        errors.append(f"CSV exceeds maximum of {settings.max_csv_rows} hospitals (got {len(rows)})")

    for i, row in enumerate(rows, start=1):
        if not row.get("name", "").strip():
            errors.append(f"Row {i}: name is required")
        if not row.get("address", "").strip():
            errors.append(f"Row {i}: address is required")

    return errors


def parse_csv(content: bytes) -> list[HospitalRow]:
    text = content.decode("utf-8")
    reader = csv.DictReader(io.StringIO(text))

    hospitals = []
    for i, row in enumerate(reader, start=1):
        hospitals.append(HospitalRow(
            row=i,
            name=row["name"].strip(),
            address=row["address"].strip(),
            phone=row.get("phone", "").strip() or None,
        ))

    return hospitals
