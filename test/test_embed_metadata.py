# -*- coding: utf-8 -*-

from base_test import ParallelTestCase, acquire_resource, release_resource
import time
import os
import shutil
import zipfile
from io import BytesIO

import pikepdf

from helper_email_convert import AIOSMTPServer
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select
from helper_func import startup, read_metadata_epub, read_opf_metadata, wait_Email_received
from helper_email_convert import calibre_path, kepubify_path
import datetime

DC = "{http://purl.org/dc/elements/1.1/}"
CALIBRE_XMP = "{http://calibre-ebook.com/xmp-namespace}"


def read_pdf_xmp(pdf_content):
    with pikepdf.open(BytesIO(pdf_content)) as pdf:
        return {key: value for key, value in pdf.open_metadata().items()}


class TestEmbedMetadata(ParallelTestCase):



    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.port = acquire_resource("port")
        try:
            startup(cls, cls.py_version, {'config_calibre_dir': cls.temp_dir},
                    port=cls.worker_port,
                    app_dir=cls.app_dir,
                    env={"APP_MODE": "test", "CALIBRE_PORT": cls.worker_port},
                    lib_dest=cls.temp_dir)
            time.sleep(3)
        except Exception as e:
            cls._handle_setup_failure(e)
            raise

    @classmethod
    def tearDownClass(cls, **kwargs):
        release_resource("port", cls.port)
        super().tearDownClass()

    def assert_pdf_unchanged(self, pdf_content):
        # Without embedding the library file has to be delivered byte by byte (it has no XMP metadata at all)
        pdf_path = os.path.join(self.temp_dir, "Norbert Halagal", "book11 (13)", "book11 - Norbert Halagal.pdf")
        with open(pdf_path, "rb") as f:
            self.assertEqual(f.read(), pdf_content)
        self.assertEqual({}, read_pdf_xmp(pdf_content))

    def test_download_check_metadata(self):
        # no calibre download
        self.fill_basic_config({'config_binariesdir': ''})
        time.sleep(3)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        code, txt_content = self.download_book(1, "admin", "admin123")
        self.assertEqual(200, code)
        self.assertEqual(15608, len(txt_content))
        code, epub_content = self.download_book(10, "admin", "admin123")
        self.assertEqual(200, code)
        self.assertEqual(5954, len(epub_content))
        epub_data = read_metadata_epub(epub_content)
        self.assertEqual("Unknown", epub_data['author'][0])
        self.assertEqual("", epub_data['pub_date'])
        code, pdf_content = self.download_book(13, "admin", "admin123")
        self.assertEqual(200, code)
        self.assertEqual(28590, len(pdf_content))
        self.assert_pdf_unchanged(pdf_content)
        self.fill_basic_config({'config_binariesdir': calibre_path(), 'config_embed_metadata': 0})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        code, txt_content = self.download_book(1, "admin", "admin123")
        self.assertEqual(200, code)
        self.assertEqual(15608, len(txt_content))
        code, epub_content = self.download_book(10, "admin", "admin123")
        self.assertEqual(200, code)
        self.assertEqual(5954, len(epub_content))
        epub_data = read_metadata_epub(epub_content)
        self.assertEqual("Unknown", epub_data['author'][0])
        self.assertEqual("", epub_data['pub_date'])
        code, pdf_content = self.download_book(13, "admin", "admin123")
        self.assertEqual(200, code)
        self.assertEqual(28590, len(pdf_content))
        self.assert_pdf_unchanged(pdf_content)
        self.fill_basic_config({'config_embed_metadata': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        code, txt_content = self.download_book(1, "admin", "admin123")
        self.assertEqual(200, code)
        self.assertEqual(15608, len(txt_content))
        code, epub_content = self.download_book(10, "admin", "admin123")
        self.assertEqual(200, code)
        self.assertEqual(6971, len(epub_content))
        epub_data = read_metadata_epub(epub_content)
        self.assertEqual("book7", epub_data['title'])
        self.assertEqual("Peter Parker", epub_data['author'][0])
        self.assertEqual("en", epub_data['language'][0])
        self.assertEqual("Gênot", epub_data['tags'][0])
        code, pdf_content = self.download_book(13, "admin", "admin123")
        self.assertEqual(200, code)
        # The exact size of the calibre generated file depends on the calibre version, check the embedded metadata
        pdf_data = read_pdf_xmp(pdf_content)
        self.assertIn(DC + "title", pdf_data, "No metadata embedded, original pdf file was delivered")
        self.assertEqual("book11", pdf_data[DC + "title"])
        self.assertEqual(["Norbert Halagal"], list(pdf_data[DC + "creator"]))
        self.assertEqual({"nb"}, set(pdf_data[DC + "language"]))
        self.assertEqual("Halagal, Norbert", pdf_data[CALIBRE_XMP + "author_sort"])

    def test_download_permissions_missing_file(self):
        txt_path = os.path.join(self.temp_dir, "Frodo Beutlin", "Der Buchtitel (1)", "Der Buchtitel - Frodo Beutlin.txt")
        rights = os.stat(txt_path).st_mode & 0o777
        os.chmod(txt_path, 0o400)
        code, txt_content = self.download_book(1, "admin", "admin123")
        self.assertEqual(200, code)
        self.assertEqual(15608, len(txt_content))
        os.chmod(txt_path, rights)
        epub_path = os.path.join(self.temp_dir, "Peter Parker", "book7 (10)", "book7 - Peter Parker.epub")
        epub_target = os.path.join(self.temp_dir, "Peter Parker", "book7 (10)", "backup.xxx")
        rights = os.stat(epub_path).st_mode & 0o777
        os.chmod(epub_path, 0o400)
        code, epub_content = self.download_book(10, "admin", "admin123")
        self.assertEqual(200, code)
        self.assertEqual(6971, len(epub_content))
        epub_data = read_metadata_epub(epub_content)
        self.assertEqual("book7", epub_data['title'])
        self.assertEqual("Peter Parker", epub_data['author'][0])
        self.assertEqual("en", epub_data['language'][0])
        self.assertEqual("Gênot", epub_data['tags'][0])
        os.chmod(epub_path, rights)
        shutil.move(epub_path, epub_target)
        code, epub_content = self.download_book(10, "admin", "admin123")
        self.assertEqual(404, code)
        shutil.move(epub_target, epub_path)

    def test_convert_file_embed_metadata(self):
        tasks = self.check_tasks()
        vals = self.get_convert_book(12)
        select = Select(vals['btn_from'])
        select.select_by_visible_text('PDF')
        select = Select(vals['btn_to'])
        select.select_by_visible_text('EPUB')
        self.check_element_on_page((By.ID, "btn-book-convert")).click()
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        __, ret = self.wait_tasks(tasks, 1)
        epub_path = os.path.join(self.temp_dir, "Lulu de Marco", "book10 (12)", "book10 - Lulu de Marco.epub")
        with zipfile.ZipFile(epub_path) as thezip:
            contentopf = thezip.read("content.opf").decode('utf-8')
        epub_data = read_opf_metadata(contentopf)
        self.assertEqual("book10", epub_data['title'])
        self.assertEqual("Lulu de Marco", epub_data['author'][0])
        self.assertEqual("nb", epub_data['language'][0])
        self.assertEqual("Gênot", epub_data['tags'][0])
        self.delete_book_format(12, "EPUB")

    def test_convert_kepub_embed_metadata(self):
        tasks = self.check_tasks()
        vals = self.get_convert_book(9)
        select = Select(vals['btn_from'])
        select.select_by_visible_text('EPUB')
        select = Select(vals['btn_to'])
        select.select_by_visible_text('KEPUB')
        self.check_element_on_page((By.ID, "btn-book-convert")).click()
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.wait_tasks(tasks, 1)
        #i = 0
        #while i < 20:
        #    time.sleep(2)
        #    task_len, ret = self.check_tasks(tasks)
        #    if task_len == 1:
        #        if ret[-1]['result'] == 'Finished' or ret[-1]['result'] == 'Failed':
        #            break
        #    i += 1
        #self.assertEqual(1, task_len)
        epub_path = os.path.join(self.temp_dir, "Sigurd Lindgren", "book6 (9)", "book6 - Sigurd Lindgren.kepub")
        with zipfile.ZipFile(epub_path) as thezip:
            contentopf = thezip.read("content.opf").decode('utf-8')
        epub_data = read_opf_metadata(contentopf)
        self.assertEqual("book6", epub_data['title'])
        self.assertEqual("Sigurd Lindgren", epub_data['author'][0])
        self.assertEqual("en", epub_data['language'][0])
        self.delete_book_format(12, "KEPUB")

    def test_download_kepub_embed_metadata(self):
        self.fill_basic_config({'config_embed_metadata': 0})
        time.sleep(5)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        tasks = self.check_tasks()

        vals = self.get_convert_book(8)
        select = Select(vals['btn_from'])
        select.select_by_visible_text('EPUB')
        select = Select(vals['btn_to'])
        select.select_by_visible_text('KEPUB')
        self.check_element_on_page((By.ID, "btn-book-convert")).click()
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.wait_tasks(tasks, 1)
        epub_path = os.path.join(self.temp_dir, "Leo Baskerville", "book8 (8)", "book8 - Leo Baskerville.kepub")
        self.assertTrue(os.path.isfile(epub_path))
        code, epub_content = self.download_book(8, "admin", "admin123", format="KEPUB")
        self.assertEqual(200, code)
        epub_data = read_metadata_epub(epub_content)
        self.assertEqual("book8", epub_data['title'])
        self.assertEqual("Unknown", epub_data['author'][0])
        self.assertEqual("en", epub_data['language'][0])
        self.assertEqual([], epub_data['tags'])
        self.fill_basic_config({'config_kepubifypath': "", 'config_embed_metadata': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        code, epub_content = self.download_book(8, "admin", "admin123", format="KEPUB")
        self.assertEqual(200, code)
        epub_data = read_metadata_epub(epub_content)
        self.assertEqual("book8", epub_data['title'])
        self.assertEqual("Unknown", epub_data['author'][0])
        self.assertEqual("en", epub_data['language'][0])
        self.assertEqual([], epub_data['tags'])
        self.fill_basic_config({'config_kepubifypath': kepubify_path(), 'config_embed_metadata': 1})
        code, epub_content = self.download_book(8, "admin", "admin123", format="KEPUB")
        self.assertEqual(200, code)
        # self.assertEqual(5954, len(epub_content))
        epub_data = read_metadata_epub(epub_content)
        self.assertEqual("book8", epub_data['title'])
        self.assertEqual("Leo Baskerville", epub_data['author'][0])
        self.assertEqual("nb", epub_data['language'][0])
        self.assertEqual([], epub_data['tags'])

        self.delete_book_format(8, "KEPUB")

    def test_email_epub_embed_metadata(self):
        self.edit_user('admin', {'email': 'a5@b.com', 'kindle_mail': 'a1@b.com'})
        self.setup_server(False, {'mail_server': '127.0.0.1', 'mail_port': self.port,
                        'mail_use_ssl': 'None', 'mail_login': 'name@host.com', 'mail_password_e': '10234',
                        'mail_from': 'name@host.com'})
        self.fill_basic_config({'config_embed_metadata': 0})
        time.sleep(5)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        tasks = self.check_tasks()
        self.log("starting E-Mail Server")
        self.email_server = AIOSMTPServer(
            hostname='127.0.0.1',
            port=int(self.port),
            only_ssl=False,
            timeout=10
        )
        self.email_server.start()

        details = self.get_book_details(10)
        details['kindlebtn'].click()
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        task_len, ret = self.wait_tasks(tasks, 1)
        self.assertEqual(ret[-1]['result'], 'Finished')
        self.assertTrue(wait_Email_received(self.email_server.handler.check_email_received))
        attachment = self.email_server.handler.get_email_attachment()
        epub_data = read_metadata_epub(attachment)
        self.assertEqual("book7", epub_data['title'])
        self.assertEqual("Unknown", epub_data['author'][0])
        self.assertEqual("en", epub_data['language'][0])
        self.fill_basic_config({'config_embed_metadata': 1})
        self.email_server.handler.reset_email_received()
        details = self.get_book_details(10)
        details['kindlebtn'].click()
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        task_len, tasks = self.wait_tasks(ret, 1)
        self.assertEqual(tasks[-1]['result'], 'Finished')
        self.assertTrue(wait_Email_received(self.email_server.handler.check_email_received))
        attachment = self.email_server.handler.get_email_attachment()
        epub_data = read_metadata_epub(attachment)
        self.assertEqual("book7", epub_data['title'])
        self.assertEqual("Peter Parker", epub_data['author'][0])
        self.assertEqual("en", epub_data['language'][0])
        self.assertEqual("Gênot", epub_data['tags'][0])
        self.email_server.stop()