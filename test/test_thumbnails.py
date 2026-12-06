# -*- coding: utf-8 -*-

import unittest
from base_test import ParallelTestCase
import os
import shutil
import time
import requests
from diffimg import diff
from io import BytesIO

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from config_test import base_path, NUM_THUMBNAILS
from helper_func import startup
from helper_func import count_files, create_2nd_database
from helper_settings_db import get_thumbnail_files
from helper_db import add_books, remove_book, change_book_cover


class TestThumbnails(ParallelTestCase):

    def wait_for_thumbnail_count(self, expected):
        cache_path = os.path.join(self.app_dir, 'cps', 'cache', 'thumbnails')
        WebDriverWait(self.driver, 120, poll_frequency=0.25).until(
            lambda _: count_files(cache_path) == expected,
            message=f"Expected {expected} thumbnail files in {cache_path}")
        self.assertEqual(expected, count_files(cache_path))

    def wait_for_thumbnail_tasks(self):
        # Failed individual images do not stop the scan; wait for its final status.
        def finished(_):
            tasks = self.driver.execute_script(
                "return fetch('/ajax/emailstat').then(response => {"
                "if (!response.ok) { throw new Error('Task request failed: HTTP ' + response.status); }"
                "return response.json(); });")
            covers = [task for task in tasks if task['taskMessage'].startswith('Cover Thumbnails')]
            return covers and all(task['stat'] in (3, 4, 5) for task in covers)

        WebDriverWait(self.driver, 120, poll_frequency=0.25).until(finished)

    def get_cover_bytes(self, image):
        self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", image)
        image_url = WebDriverWait(self.driver, 10).until(
            lambda _: image.get_property("currentSrc")
            if image.get_property("complete") and image.get_property("naturalWidth") > 0 else False
        )
        response = requests.get(
            image_url,
            cookies={cookie["name"]: cookie["value"] for cookie in self.driver.get_cookies()},
            headers={"User-Agent": self.driver.execute_script("return navigator.userAgent")},
            allow_redirects=False,
            timeout=10,
        )
        response.raise_for_status()
        self.assertEqual(200, response.status_code)
        self.assertTrue(response.headers["Content-Type"].startswith("image/"))
        return response.content

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        try:
            startup(cls, cls.py_version, {'config_calibre_dir': cls.temp_dir},
                    port=cls.worker_port,
                    app_dir=cls.app_dir,
                    env={"APP_MODE": "test", "CALIBRE_PORT": cls.worker_port},
                    lib_dest=cls.temp_dir)
            time.sleep(3)
            WebDriverWait(cls.driver, 5).until(EC.presence_of_element_located((By.ID, "flash_success")))
            # generate new id for database to make calibre-web aware of database change
            add_books(os.path.join(cls.temp_dir, "metadata.db"), 100, cover=True, set_id=True)
            thumbnail_cache_path = os.path.join(cls.app_dir, 'cps', 'cache', 'thumbnails')
            shutil.rmtree(thumbnail_cache_path, ignore_errors=True)
        except Exception as e:
            cls._handle_setup_failure(e)
            raise

    @classmethod
    def tearDownClass(cls, **kwargs):
        shutil.rmtree(cls.temp_dir + '_2', ignore_errors=True)
        super().tearDownClass()

    def tearDown(self):
        super().tearDown()
        thumbnail_cache_path = os.path.join(self.app_dir, 'cps', 'cache', 'thumbnails')
        shutil.rmtree(thumbnail_cache_path, ignore_errors=True)

    @unittest.skip
    def test_cover_for_series(self):
        # ToDo: difficult finish test several cases -> deactivated
        # what to do if number of books changes since last cover cache update
        # what to do if cover of one or all books were changed after series cache was generated
        # how to handle case: some books are hidden from several users and should not be visible by then,
        # what if this status changes after cover cache generation
        # self.fill_thumbnail_config({'schedule_generate_book_covers': 1, 'schedule_generate_series_covers': 1})
        # Add 2 books to "djüngel" series
        # check cover for "djüngel", and the other
        self.fill_thumbnail_config({'schedule_generate_series_covers': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.goto_page('nav_new')
        # check series cover changed for djüngel but not for the other one
        # what_happens_if_series_has_less_than_four_books_after_thumbnail_generated(self) -> should get deleted

    def test_cover_cache_on_database_change(self):
        self.fill_thumbnail_config({'schedule_generate_book_covers': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.restart_calibre_web()
        res = self.check_tasks()
        self.assertLessEqual(len(res), 1, res)
        # check cover folder is filled
        thumbnail_cache_path = os.path.join(self.app_dir, 'cps', 'cache', 'thumbnails')
        self.assertTrue(os.path.exists(thumbnail_cache_path))
        self.wait_for_thumbnail_count(110 * NUM_THUMBNAILS)
        # change database
        new_path = self.temp_dir + '_2'
        create_2nd_database(new_path)
        self.fill_db_config(dict(config_calibre_dir=new_path))
        time.sleep(1)
        self.check_element_on_page((By.ID, "btnConfirmYes-GeneralChangeModal")).click()
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.wait_for_thumbnail_count(0)
        res2 = self.check_tasks()
        self.assertEqual(len(res2), len(res) + 1)
        #self.assertEqual(res[0]['user'], "System")
        #self.assertTrue(res[0]['task'].startswith, "Cover Thumbnails")
        self.assertEqual(res2[-1]['user'], "System")
        self.assertTrue(res2[-1]['task'].startswith, "Cover Thumbnails")
        self.restart_calibre_web()
        # check cover folder is filled with new covers
        self.wait_for_thumbnail_count(10 * NUM_THUMBNAILS)
        # deactivate cache
        self.fill_thumbnail_config({'schedule_generate_book_covers': 0})
        # change database
        self.fill_db_config(dict(config_calibre_dir=self.temp_dir))
        time.sleep(1)
        self.check_element_on_page((By.ID, "btnConfirmYes-GeneralChangeModal")).click()
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        time.sleep(1)
        # check cover folder is still full
        self.assertEqual(count_files(thumbnail_cache_path), 0)

    def test_cover_change_on_upload_new_cover(self):
        self.fill_thumbnail_config({'schedule_generate_book_covers': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.restart_calibre_web()
        self.fill_basic_config({'config_uploading': 1})
        time.sleep(3)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        res = self.check_tasks()
        self.assertLessEqual(len(res), 1)
        thumbnail_cache_path = os.path.join(self.app_dir, 'cps', 'cache', 'thumbnails')
        self.assertTrue(os.path.exists(thumbnail_cache_path))
        self.wait_for_thumbnail_count(110 * NUM_THUMBNAILS)
        self.get_book_details(104)
        original_cover = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        new_cover = os.path.join(base_path, 'files', 'cover.jpg')
        self.edit_book(104, content={'local_cover': new_cover})
        time.sleep(5)
        self.get_book_details(104)
        time.sleep(5)
        updated_cover = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.assertGreaterEqual(diff(BytesIO(updated_cover), BytesIO(original_cover), delete_diff_file=True), 0.03)
        # number of covers unchanged
        self.wait_for_thumbnail_count(110 * NUM_THUMBNAILS)
        # ToDo: do the same with cover from url
        self.fill_basic_config({'config_uploading': 0})
        time.sleep(3)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.fill_thumbnail_config({'schedule_generate_book_covers': 0})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        res2 = self.check_tasks()
        self.assertLessEqual(len(res2), 1)

    # check what happens if a cover is deleted from cache while the cache is used
    def test_remove_cover_from_cache(self):
        self.get_book_details(5)
        original_cover = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.fill_thumbnail_config({'schedule_generate_book_covers': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.restart_calibre_web()
        self.wait_for_thumbnail_count(110 * NUM_THUMBNAILS)
        thumbnail_cache_path = os.path.join(self.app_dir, 'cps', 'cache', 'thumbnails')
        book_thumbnail_reference = count_files(thumbnail_cache_path)
        # open app.db file -> thumbnails table -> find entries for book5
        # delete covers of book 5
        books = get_thumbnail_files(os.path.join(self.app_dir, "app.db"), 5)
        for book in books:
            os.remove(os.path.join(thumbnail_cache_path, book.uuid[:2], book.filename))
        self.get_book_details(5)
        cover = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.assertEqual(book_thumbnail_reference - NUM_THUMBNAILS, count_files(thumbnail_cache_path))
        self.assertAlmostEqual(diff(BytesIO(cover), BytesIO(original_cover), delete_diff_file=True), 0.0, delta=0.0001)
        self.restart_calibre_web()
        # cover should get regenerated
        self.wait_for_thumbnail_count(book_thumbnail_reference)
        self.fill_thumbnail_config({'schedule_generate_book_covers': 0})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))

    def test_cache_of_deleted_book(self):
        self.fill_basic_config({'config_uploading': 1})
        time.sleep(3)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.fill_thumbnail_config({'schedule_generate_book_covers': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        upload_file = os.path.join(base_path, 'files', 'book.epub')
        self.goto_page('nav_new')
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(upload_file)
        thumbnail_cache_path = os.path.join(self.app_dir, 'cps', 'cache', 'thumbnails')
        self.wait_for_thumbnail_count(NUM_THUMBNAILS)
        book_thumbnail_reference = count_files(thumbnail_cache_path)
        # covers for new books are generated directly after upload
        self.assertEqual(book_thumbnail_reference, 3)
        self.check_element_on_page((By.ID, 'edit_cancel')).click()
        details = self.get_book_details()
        # ToDo: check cover is displayed properly
        # Check only upload message in task list present
        res = self.check_tasks()
        self.assertEqual(len(res), 1)
        # All other covers are created
        self.restart_calibre_web()
        self.wait_for_thumbnail_count(111 * NUM_THUMBNAILS)
        self.delete_book(details['id'])
        self.wait_for_thumbnail_count(110 * NUM_THUMBNAILS)
        self.fill_thumbnail_config({'schedule_generate_book_covers': 0})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))

    def test_cache_non_writable(self):
        # makedir cache
        cache_dir = os.path.join(self.app_dir, 'cps', 'cache')
        os.makedirs(cache_dir)
        # change to readonly
        os.chmod(cache_dir, 0o400)
        self.fill_thumbnail_config({'schedule_generate_book_covers': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.restart_calibre_web()
        self.wait_for_thumbnail_tasks()
        thumbnail_cache_path = os.path.join(self.app_dir, 'cps', 'cache', 'thumbnails')
        book_thumbnail_reference = count_files(thumbnail_cache_path)
        self.assertEqual(book_thumbnail_reference, 0)
        # ToDo: check covers are still displayed properly
        self.fill_thumbnail_config({'schedule_generate_book_covers': 0})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        os.chmod(cache_dir, 0o764)
        os.rmdir(cache_dir)

    # check that cover is generated after upload
    # usecase: Upload book to calibre-web and sync your kobo reader right after
    def test_cover_on_upload_book(self):
        self.fill_thumbnail_config({'schedule_generate_book_covers': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.fill_basic_config({'config_uploading': 1})
        time.sleep(3)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.restart_calibre_web()
        self.wait_for_thumbnail_count(110 * NUM_THUMBNAILS)
        res = self.check_tasks()
        self.assertLessEqual(len(res), 1)
        if len(res):
            self.assertEqual(res[0]['user'], "System")
            self.assertTrue(res[0]['task'].startswith, "Cover Thumbnails")
        thumbnail_cache_path = os.path.join(self.app_dir, 'cps', 'cache', 'thumbnails')
        book_thumbnail_reference = count_files(thumbnail_cache_path)
        upload_file = os.path.join(base_path, 'files', 'book.epub')
        self.goto_page('nav_new')
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(upload_file)
        time.sleep(2)
        # covers for new books are generated according to schedule
        self.check_element_on_page((By.ID, 'edit_cancel')).click()
        details = self.get_book_details()
        # ToDo: check cover is displayed properly
        res2 = self.check_tasks()
        self.assertEqual(len(res2), len(res) + 1)
        self.wait_for_thumbnail_count(book_thumbnail_reference + NUM_THUMBNAILS)
        self.fill_thumbnail_config({'schedule_generate_book_covers': 0})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.delete_book(details['id'])
        time.sleep(2)
        # Check normal user isn't seeing System task
        self.create_user('thumb', {'password': '123AbC*!', 'email': 'a@b.com'})
        self.logout()
        self.login("thumb", "123AbC*!")
        res = self.check_tasks()
        self.assertEqual(len(res), 0)
        self.logout()
        self.login("admin", "admin123")

    def test_sideloaded_book(self):
        self.fill_thumbnail_config({'schedule_generate_book_covers': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.restart_calibre_web()
        self.wait_for_thumbnail_count(110 * NUM_THUMBNAILS)
        thumbnail_cache_path = os.path.join(self.app_dir, 'cps', 'cache', 'thumbnails')
        book_thumbnail_reference = count_files(thumbnail_cache_path)

        # sideload a book
        add_books(os.path.join(self.temp_dir, "metadata.db"), 1, cover=True)

        # check cover is shown correct in calibre-web
        # check cover is in cover cache
        self.goto_page("nav_new")
        books = self.get_books_displayed()
        self.assertEqual(book_thumbnail_reference, count_files(thumbnail_cache_path))
        # check cover
        self.get_book_details(int(books[1][0]['id']))
        # ToDO: Check cover
        # restart calibre-web to update cover cache
        self.restart_calibre_web()
        self.wait_for_thumbnail_count(book_thumbnail_reference + NUM_THUMBNAILS)

        # delete book "sideways"
        remove_book(os.path.join(self.temp_dir, "metadata.db"), books[1][0]['id'])
        self.goto_page("nav_new")
        del_books = self.get_books_displayed()
        self.assertNotEqual(int(books[1][0]['id']), int(del_books[1][0]['id']))
        old_list_cover = self.get_cover_bytes(next(book['ele'] for book in del_books[1] if book['id'] == '112'))
        # cache unchanged
        self.assertEqual(book_thumbnail_reference + NUM_THUMBNAILS, count_files(thumbnail_cache_path))
        # restart calibre-web to update cover cache
        self.restart_calibre_web()
        # check cover is removed from cover cache
        self.wait_for_thumbnail_count(book_thumbnail_reference)

        self.get_book_details(112)
        old_cover = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        # update cover "sideways"
        cover_file = os.path.join(base_path, 'files', 'cover.jpg')
        change_book_cover(os.path.join(self.temp_dir, "metadata.db"), 112, cover_file)
        # check if new cover used
        time.sleep(2)
        self.goto_page("nav_new")
        cover_books = self.get_books_displayed()
        list_cover = self.get_cover_bytes(next(book['ele'] for book in cover_books[1] if book['id'] == '112'))
        self.get_book_details(112)
        cover = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.assertGreaterEqual(diff(BytesIO(cover), BytesIO(old_cover), delete_diff_file=True), 0.025)
        # Problem: Cover cache is not updated
        self.assertAlmostEqual(diff(BytesIO(list_cover), BytesIO(old_list_cover), delete_diff_file=True), 0.0,
                               delta=0.0001)
        # restart calibre-web to update cover cache and check cover still the new one
        self.restart_calibre_web()
        self.wait_for_thumbnail_tasks()
        self.get_book_details(112)
        new_cover = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.goto_page("nav_new")
        cached_cover_books = self.get_books_displayed()
        new_list_cover = self.get_cover_bytes(next(book['ele'] for book in cached_cover_books[1] if book['id'] == '112'))

        self.assertGreaterEqual(diff(BytesIO(list_cover), BytesIO(new_list_cover), delete_diff_file=True), 0.035)
        self.assertAlmostEqual(diff(BytesIO(cover), BytesIO(new_cover), delete_diff_file=True), 0.0, delta=0.009)
        self.assertEqual(book_thumbnail_reference, count_files(thumbnail_cache_path))


        self.fill_thumbnail_config({'schedule_generate_book_covers': 0})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
