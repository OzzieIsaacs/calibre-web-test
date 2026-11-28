# -*- coding: utf-8 -*-

from base_test import ParallelTestCase
import os
import time
from diffimg import diff
from io import BytesIO
from shutil import copyfile

from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from config_test import base_path
from helper_func import startup, change_epub_meta, updateZip


class TestUploadEPubs(ParallelTestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        try:
            startup(cls, cls.py_version, {'config_calibre_dir': cls.temp_dir, 'config_uploading': 1},
                    port=cls.worker_port,
                    app_dir=cls.app_dir,
                    env={"APP_MODE": "test", "CALIBRE_PORT": cls.worker_port},
                    lib_dest=cls.temp_dir)
            time.sleep(3)
            WebDriverWait(cls.driver, 5).until(EC.presence_of_element_located((By.ID, "flash_success")))
        except Exception:
            cls.driver.quit()
            cls.p.kill()

    def test_upload_epub_duplicate(self):
        epub_file = os.path.join(base_path, 'files', 'title.epub')
        change_epub_meta(epub_file, meta={'title': "Der titel", 'creator': "Kurt Hugo"})
        self.goto_page('nav_new')
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(epub_file)
        time.sleep(3)
        self.check_element_on_page((By.ID, 'edit_cancel')).click()
        time.sleep(2)
        details = self.get_book_details()
        self.assertEqual('Der titel', details['title'])
        self.assertEqual('Kurt Hugo', details['author'][0])
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(epub_file)
        time.sleep(3)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        self.check_element_on_page((By.ID, 'edit_cancel')).click()
        time.sleep(2)
        details2 = self.get_book_details()
        self.delete_book(details['id'])
        self.delete_book(details2['id'])
        os.remove(epub_file)

    def test_upload_epub_author_accent_sequence(self):
        self.fill_basic_config({"config_unicode_filename": 0})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        epub_file = os.path.join(base_path, 'files', 'jose_luis_corral_sequence.epub')
        copyfile(os.path.join(base_path, 'files', 'book.epub'), epub_file)

        book_ids = []
        try:
            change_epub_meta(epub_file, meta={'title': 'Corral Accent 1', 'creator': 'José Luis Corral'})
            details1 = self.verify_upload(epub_file)
            book_ids.append(details1['id'])
            self.assertEqual('Corral Accent 1', details1['title'])
            self.assertEqual(['José Luis Corral'], details1['author'])

            change_epub_meta(epub_file, meta={'title': 'Corral Accent 2', 'creator': 'Jose Luis Corral'})
            details2 = self.verify_upload(epub_file)
            book_ids.append(details2['id'])
            self.assertEqual('Corral Accent 2', details2['title'])

            change_epub_meta(epub_file, meta={'title': 'Corral Accent 3', 'creator': 'José Luis Corral'})
            details3 = self.verify_upload(epub_file)
            book_ids.append(details3['id'])
            self.assertEqual('Corral Accent 3', details3['title'])
            self.assertEqual(['José Luis Corral'], details3['author'])
        finally:
            for book_id in reversed(book_ids):
                self.delete_book(book_id)
            if os.path.exists(epub_file):
                os.remove(epub_file)
            self.fill_basic_config({"config_unicode_filename": 1})
            self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))

    def verify_upload(self, epub_file, check_warning=False):
        self.goto_page('nav_new')
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(epub_file)
        time.sleep(3)
        if check_warning:
            self.assertTrue(self.check_element_on_page((By.ID, "flash_warning")))
        self.check_element_on_page((By.ID, 'edit_cancel')).click()
        time.sleep(1)
        return self.get_book_details()

    def test_upload_epub_lang(self):
        epub_file = os.path.join(base_path, 'files', 'lang.epub')
        self.change_visibility_me({'locale': "Italiano"})
        change_epub_meta(epub_file, meta={'title': "Langtest", 'creator': "Nobody Perfect", "language": "xx"})
        details = self.verify_upload(epub_file, check_warning=True)
        self.assertEqual('Langtest', details['title'])
        self.assertEqual('Nobody Perfect', details['author'][0])
        self.assertNotIn('languages', details)
        self.delete_book(details['id'])
        change_epub_meta(epub_file, meta={'title': "Langtest", 'creator': "Nobody Perfect", "language": "xyz"})
        details = self.verify_upload(epub_file, check_warning=True)
        self.assertNotIn('languages', details)
        self.delete_book(details['id'])
        change_epub_meta(epub_file, meta={'title': "Langtest", 'creator': "Nobody Perfect", "language": "deu"})
        details = self.verify_upload(epub_file)
        self.assertEqual('Tedesco', details['languages'][0])
        list_element = self.goto_page("nav_lang")
        self.assertEqual('Tedesco', list_element[3].text)
        list_element[3].click()
        self.assertEqual("Lingua: Tedesco", self.driver.find_elements(By.TAG_NAME, "h2")[1].text)
        self.assertEqual(len(self.adv_search({u'include_language': u'Tedesco'})), 1)
        self.delete_book(details['id'])
        change_epub_meta(epub_file, meta={'title': "Langtest", 'creator': "Nobody Perfect", "language": "lat"})
        details = self.verify_upload(epub_file)
        self.assertEqual('Latino', details['languages'][0])
        list_element = self.goto_page("nav_lang")
        self.assertEqual('Latino', list_element[1].text)
        list_element[1].click()
        self.assertEqual("Lingua: Latino", self.driver.find_elements(By.TAG_NAME, "h2")[1].text)
        self.assertEqual(len(self.adv_search({u'include_language': u'Latino'})), 1)
        self.delete_book(details['id'])
        change_epub_meta(epub_file, meta={'title': "Langtest", 'creator': "Nobody Perfect", "language": "und"})
        details = self.verify_upload(epub_file)
        self.assertEqual('Non determinato', details['languages'][0])
        self.delete_book(details['id'])

        change_epub_meta(epub_file, meta={'title': "Langtest", 'creator': "Nobody Perfect", "language": "de"})
        details = self.verify_upload(epub_file)
        self.assertEqual('Tedesco', details['languages'][0])
        self.delete_book(details['id'])
        self.change_visibility_me({'locale': "English", "default_language": "Inglese"})
        # Check uploaded book with applied visibility restriction is visible -> book language is changed
        details = self.verify_upload(epub_file)
        self.assertEqual('English', details['languages'][0])
        self.delete_book(details['id'])
        self.change_visibility_me({'default_language': "Show All"})
        os.remove(epub_file)

    def test_upload_epub_cover(self):
        orig = self.verify_upload(os.path.join(base_path, 'files', 'book.epub'))
        original = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.delete_book(orig['id'])

        # check cover-image is detected
        epub_file = os.path.join(base_path, 'files', 'cover.epub')
        change_epub_meta(epub_file, meta={'title': "Coverimage", 'creator': "Testo"},
                         item={'change': {"find_id": "cover", 'id': 'cover-image'}})
        ci = self.verify_upload(epub_file)
        cover_image = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.delete_book(ci['id'])
        self.assertAlmostEqual(diff(BytesIO(original), BytesIO(cover_image), delete_diff_file=True), 0.0, delta=0.0001)

        # check if multiple cover-image ids are detected correct
        change_epub_meta(epub_file, meta={'title': "Multi Coverimage", 'creator': "Testo"},
                         meta_change={'create': {"name": "cover", 'content': "cover-image"}},
                         item={'change': {"find_id": "cover", 'id': 'cover-image', 'href': 'cover.html'},
                               'create': {"id": "cover-image", 'href': 'cover.jpeg', 'media-type': 'image/jpeg'}})
        ci = self.verify_upload(epub_file)
        cover_image = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.delete_book(ci['id'])
        self.assertAlmostEqual(diff(BytesIO(original), BytesIO(cover_image), delete_diff_file=True), 0.0, delta=0.0001)

        # check if properties as cover selector is detected with reference from meta
        change_epub_meta(epub_file, meta={'title': "Properties Cover", 'creator': "Testo"},
                         meta_change={'create': {"name": "cover", 'content': "cover-imag"}},
                         item={'delete': {"id": "cover"},
                               'create': {"id": "id_Images_jpg", "properties": "cover-imag", 'href': 'cover.jpeg',
                                          'media-type': 'image/jpeg'}})
        ci = self.verify_upload(epub_file)
        cover_image = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.delete_book(ci['id'])
        self.assertAlmostEqual(diff(BytesIO(original), BytesIO(cover_image), delete_diff_file=True), 0.0, delta=0.0001)

        # check if content cover selector is detected with reference from meta
        change_epub_meta(epub_file, meta={'title': "Cover", 'creator': "Testo"},
                         meta_change={'create': {"name": "cover", 'content': "cover-imge"}},
                         item={'delete': {"id": "cover"},
                               'create': {"id": "cover-imge", 'href': 'cover.jpeg', 'media-type': 'image/jpeg'}})
        ci = self.verify_upload(epub_file)
        cover_image = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.delete_book(ci['id'])
        self.assertAlmostEqual(diff(BytesIO(original), BytesIO(cover_image), delete_diff_file=True), 0.0, delta=0.0001)

        # check if guide reference can act as cover with reference from meta
        change_epub_meta(epub_file, meta={'title': "Cover", 'creator': "Testo"},
                         item={'delete': {"id": "cover"}},
                         guide={'change': {"find_title": "Cover", "href": 'cover.jpeg'}})
        ci = self.verify_upload(epub_file)
        cover_image = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.delete_book(ci['id'])
        self.assertAlmostEqual(diff(BytesIO(original), BytesIO(cover_image), delete_diff_file=True), 0.0, delta=0.0001)

        # check if multiple guide reference can act as cover with reference from meta
        change_epub_meta(epub_file, meta={'title': "Cover", 'creator': "Testo"},
                         item={'delete': {"id": "cover"}},
                         guide={'create': {"title": "Cover", "href": 'cover.jpeg'}})
        ci = self.verify_upload(epub_file)
        cover_image = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.delete_book(ci['id'])
        self.assertAlmostEqual(diff(BytesIO(original), BytesIO(cover_image), delete_diff_file=True), 0.0, delta=0.0001)

        # EPUB 3 cover-image properties work without EPUB 2 metadata or a guide.
        epub3_file = os.path.join(base_path, 'files', 'epub3_cover.epub')
        ci = None
        try:
            change_epub_meta(epub3_file, meta={'title': "EPUB 3 Cover", 'creator': "Testo"},
                             item={'change': {"find_id": "cover", 'id': 'cover.jpg',
                                              'properties': 'nav cover-image scripted'}},
                             guide={'delete': {"title": "Cover"}}, package_version='3.0')

            ci = self.verify_upload(epub3_file)
            cover_image = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
            self.assertAlmostEqual(diff(BytesIO(original), BytesIO(cover_image), delete_diff_file=True), 0.0,
                                   delta=0.0001)
        finally:
            if ci:
                self.delete_book(ci['id'])
            if os.path.exists(epub3_file):
                os.remove(epub3_file)
        os.remove(epub_file)

    def test_upload_epub_cover_formats(self):
        cover_path = os.path.join(base_path, 'files', 'cover.png')
        self.edit_book(5, {"local_cover": cover_path}, detail_v=False)

        original = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png

        # check cover-image is detected
        epub_file = os.path.join(base_path, 'files', 'cover.epub')
        change_epub_meta(epub_file, meta={'title': "png Cover", 'creator': "Testo"},
                         item={'change': {"find_id": "cover", 'id': 'cover-image', 'href': 'cover.png'}})
        with open(os.path.join(base_path, 'files', 'cover.png'), "rb") as f:
            data = f.read()
        epub_png = os.path.join(base_path, 'files', 'png.epub')
        updateZip(epub_png, epub_file, 'cover.png', data)

        ci = self.verify_upload(epub_png)
        cover_image = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.delete_book(ci['id'])
        self.assertAlmostEqual(diff(BytesIO(original), BytesIO(cover_image), delete_diff_file=True), 0.0,
                               delta=0.009)

        os.remove(epub_file)
        os.remove(epub_png)

    def test_upload_epub_comments(self):
        epub_file = os.path.join(base_path, 'files', 'comments.epub')
        # self.change_visibility_me({'locale': "Italiano"})
        change_epub_meta(epub_file, meta={'title': "Comments", 'creator': "Nobody Perfect",
                                          "description": "<p>None1</p>"})
        details = self.verify_upload(epub_file)
        self.assertEqual('Comments', details['title'])
        self.assertEqual('Nobody Perfect', details['author'][0])
        self.assertEqual('None1', details['comment'])
        self.delete_book(details['id'])
        change_epub_meta(epub_file, meta={'title': "Comments", 'creator': "Nobody Perfect", "comments": "\n\n"})
        details = self.verify_upload(epub_file)
        self.assertEqual('', details['comment'])
        self.delete_book(details['id'])
        change_epub_meta(epub_file, meta={'title': "Comments", 'creator': "Nobody Perfect", "description": "<p>None1"})
        details = self.verify_upload(epub_file)
        self.assertEqual('None1', details['comment'])
        self.delete_book(details['id'])
        os.remove(epub_file)

    def test_upload_epub_identifier(self):
        # check cover-image is detected
        epub_file = os.path.join(base_path, 'files', 'identifier.epub')
        change_epub_meta(epub_file, meta={'title': "Coverimage", 'creator': "Testo", "identifier": "bookid"})
        self.assertFalse(self.check_element_on_page((By.ID, 'flash_danger')))
        ci = self.verify_upload(epub_file)
        self.assertListEqual([], ci['identifier'])
        self.delete_book(ci['id'])
        change_epub_meta(epub_file, meta={'title': "Coverimage", 'creator': "Testo", "identifier": "bookid"},
                         meta_change={'change': {"find_title": "dc:identifier", 'string': 'test'}})
        ci = self.verify_upload(epub_file)
        self.assertListEqual([{"bookid": "test"}], ci['identifier'])
        self.delete_book(ci['id'])
