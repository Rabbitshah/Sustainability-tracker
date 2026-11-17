import csv
import io

from django.db import transaction

from .conversions import calculate_co2e
from .models import EmissionRecord
from .serializers import EmissionRecordSerializer

MAX_ROWS = 5000  # about 13 years of one entry a day; keeps one import to one short transaction
MAX_ERRORS_SHOWN = 10
REQUIRED_COLUMNS = ("date", "category", "value")  # "unit" is optional; it is filled from the category


class UploadError(Exception):
    """The file is bad. The message is safe to show to the user."""


def import_csv(file_path, company):
    """All-or-nothing CSV import. Returns the number of rows created or raises UploadError."""
    with open(file_path, "rb") as fh:
        raw = fh.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise UploadError("File is not valid UTF-8 text.")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise UploadError("File is empty.")
    reader.fieldnames = [(h or "").strip().lower() for h in reader.fieldnames]
    missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
    if missing:
        raise UploadError(f"Missing required column(s): {', '.join(missing)}. Header must include date, category, value.")

    records, errors, total = [], [], 0
    for line_no, row in enumerate(reader, start=2):  # line 1 is the header
        total += 1
        if total > MAX_ROWS:
            raise UploadError(f"Too many rows (max {MAX_ROWS:,}).")
        data = {k: (row.get(k) or "").strip() for k in ("date", "category", "value", "unit")}
        if not data["unit"]:
            del data["unit"]
        # Same rules as the API: one place for validation.
        ser = EmissionRecordSerializer(data=data)
        if not ser.is_valid():
            if len(errors) < MAX_ERRORS_SHOWN:
                detail = "; ".join(f"{f}: {' '.join(map(str, m))}" for f, m in ser.errors.items())
                errors.append(f"Row {line_no}: {detail}")
            else:
                errors.append(None)  # counted, not shown
            continue
        v = ser.validated_data
        records.append(EmissionRecord(
            company=company, date=v["date"], category=v["category"], value=v["value"],
            unit=v["unit"], co2e_impact=calculate_co2e(v["category"], v["value"]),
        ))

    if total == 0:
        raise UploadError("File has a header but no data rows.")
    if errors:
        shown = [e for e in errors if e]
        extra = len(errors) - len(shown)
        msg = "\n".join(shown) + (f"\n...and {extra} more invalid row(s)." if extra else "")
        raise UploadError(f"{len(errors)} invalid row(s); nothing was imported.\n{msg}")

    with transaction.atomic():
        EmissionRecord.objects.bulk_create(records)
    return len(records)
