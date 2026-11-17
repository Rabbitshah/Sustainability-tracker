import logging

from celery import shared_task
from django.db import transaction

from .models import UploadedFile
from .services import UploadError, import_csv

log = logging.getLogger(__name__)


@shared_task
def process_uploaded_file(file_id):
    """Import one uploaded CSV. Safe to run twice: only a 'pending' upload is processed."""
    try:
        with transaction.atomic():
            upload = UploadedFile.objects.select_for_update().filter(id=file_id).first()
            if upload is None:
                log.warning("Upload %s no longer exists", file_id)
                return None
            if upload.status != UploadedFile.PENDING:
                return upload.status
            try:
                upload.rows_imported = import_csv(upload.file.path, upload.company)
                upload.status = UploadedFile.PROCESSED
            except UploadError as e:
                upload.status, upload.error = UploadedFile.FAILED, str(e)
            upload.save(update_fields=["status", "error", "rows_imported"])
            return upload.status
    except Exception:
        log.exception("Processing upload %s crashed", file_id)
        UploadedFile.objects.filter(id=file_id, status=UploadedFile.PENDING).update(
            status=UploadedFile.FAILED, error="Unexpected error while processing the file."
        )
        return UploadedFile.FAILED
