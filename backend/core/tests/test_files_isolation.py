import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from core.models import Company, UploadedFile
from .helpers import client_for, make_user

_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=_MEDIA)
class FileOwnershipTests(TestCase):
    """Ownership only. Upload endpoint and CSV processing are D13."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(_MEDIA, ignore_errors=True)

    def setUp(self):
        self.a_user, self.b_user = make_user("fa@example.com"), make_user("fb@example.com")
        self.a, self.b = client_for(self.a_user), client_for(self.b_user)
        self.f = UploadedFile.objects.create(
            company=Company.objects.get(owner=self.a_user),
            file=SimpleUploadedFile("a.csv", b"date,category,value,unit\n"),
        )
        self.url = f"/api/files/{self.f.id}/"

    def test_owner_sees_the_file_and_b_list_is_empty(self):
        self.assertEqual([x["id"] for x in self.a.get("/api/files/").data], [self.f.id])
        self.assertEqual(self.b.get("/api/files/").data, [])

    def test_b_cannot_retrieve_or_delete_a_file(self):
        self.assertEqual(self.b.get(self.url).status_code, 404)
        self.assertEqual(self.b.delete(self.url).status_code, 404)
        self.assertTrue(UploadedFile.objects.filter(pk=self.f.id).exists())

    def test_client_cannot_set_company_on_a_file(self):
        b_company = Company.objects.get(owner=self.b_user).id
        self.a.patch(self.url, {"company": b_company}, format="multipart")
        self.assertEqual(UploadedFile.objects.get(pk=self.f.id).company.owner, self.a_user)
        self.assertEqual(self.b.get("/api/files/").data, [])
