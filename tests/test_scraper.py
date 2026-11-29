"""Offline tests for the AGRI MONDO scraper (no network access)."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import scraper  # noqa: E402

PROFILE = ('<script>self.__next_f.push([1,"activations":[{"title":"Contabil junior",'
           '"slug":"contabil-junior-1446"},{"title":"Assistant Manager/Specialist '
           'contracte","slug":"assistant-manager-specialist-contracte"}]]")</script>')
ACTIVE = ('<script>self.__next_f.push([1,"job":{"jobId":52076263,"title":'
          '"Contabil junior","slug":"contabil-junior-1446","locations":[{"name":'
          '"Tulcea","slug":"tulcea"}],"employer":{"employerName":"AGRI MONDO SRL",'
          '"employerId":41104764},"state":"active","expired":false}"])</script>')
ARCHIVED = ACTIVE.replace('"state":"active"', '"state":"archived"')
OTHER = ACTIVE.replace("AGRI MONDO SRL", "ALTĂ FIRMĂ SRL")


class TestScraper(unittest.TestCase):
    def test_activations(self):
        self.assertEqual(scraper.activations(PROFILE), [
            ("Contabil junior", "contabil-junior-1446"),
            ("Assistant Manager/Specialist contracte",
             "assistant-manager-specialist-contracte")])

    def test_field(self):
        self.assertEqual(scraper.field(ACTIVE, "employerName"), "AGRI MONDO SRL")
        self.assertEqual(scraper.field(ACTIVE, "state"), "active")
        self.assertEqual(scraper.field(ACTIVE, "title"), "Contabil junior")

    def test_active_job(self):
        job = scraper.job_from_page(ACTIVE, "contabil-junior-1446")
        self.assertEqual(job["url"],
                         "https://www.bestjobs.eu/loc-de-munca/contabil-junior-1446")
        self.assertEqual(job["title"], "Contabil junior")
        self.assertEqual(job["location"], ["Tulcea"])
        self.assertEqual(job["cif"], scraper.CIF)
        self.assertTrue(job["date"].endswith("Z"))

    def test_archived_or_other_employer_excluded(self):
        self.assertIsNone(scraper.job_from_page(ARCHIVED, "contabil-junior-1446"))
        self.assertIsNone(scraper.job_from_page(OTHER, "contabil-junior-1446"))
        expired = ACTIVE.replace('"expired":false', '"expired":true')
        self.assertIsNone(scraper.job_from_page(expired, "contabil-junior-1446"))
        # Traducerile i18n conțin textul „inactiv” pe toate paginile.
        self.assertIsNotNone(scraper.job_from_page(
            ACTIVE + '<script>"job.detail.inactive":"Poziția nu are o recrutare activă"</script>',
            "contabil-junior-1446"))

    def test_build_jobs_from_mocked_pages(self):
        original = scraper.fetch
        scraper.fetch = lambda url: PROFILE if url == scraper.PROFILE else ACTIVE
        try:
            jobs = scraper.build_jobs()
        finally:
            scraper.fetch = original
        self.assertEqual(len(jobs), 2)
        self.assertEqual([j["title"] for j in jobs],
                         ["Contabil junior", "Contabil junior"])
        self.assertEqual(jobs[0], json.loads(json.dumps(jobs[0])))


if __name__ == "__main__":
    unittest.main()
