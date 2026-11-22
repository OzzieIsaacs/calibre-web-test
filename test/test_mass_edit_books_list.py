# -*- coding: utf-8 -*-

from base_test import ParallelTestCase
import time
import os
import shutil
import requests
import re

from selenium.webdriver.common.by import By
from helper_func import startup


class TestMassEditBooksList(ParallelTestCase):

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
        except Exception as e:
            cls._handle_setup_failure(e)
            raise

    def test_wrong_parameter_single(self):
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit': "", 'next': "/", "remember_me": "on", "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        table = r.get('http://127.0.0.1:{}/table?data=list&sort_param=stored'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', table.text)
        data = {"name": "lurgi", "value": "test", "pk": ["10"]}
        headers = {"X-CSRFToken": token.group(1)}
        response = r.post('http://127.0.0.1:{}/ajax/editbooks/lurgi'.format(self.worker_port), json=data, headers=headers, timeout=5)
        self.assertEqual(400, response.status_code)
        self.assertTrue("Parameter" in response.text)
        data = {"value": "test", "pk": ["22"]}
        response = r.post('http://127.0.0.1:{}/ajax/editbooks/series'.format(self.worker_port), json=data, headers=headers,
                          timeout=5)
        self.assertEqual(200, response.status_code)
        self.assertNotEqual(None, response.json().get('msg', None))
        data = {"value": "fdt", "pk": [10]}
        response = r.post('http://127.0.0.1:{}/ajax/editbooks/languages'.format(self.worker_port), json=data, headers=headers,
                          timeout=5)
        self.assertEqual(200, response.status_code)
        self.assertNotEqual(None, response.json().get('msg', None))
        data = {"pk": [10]}
        response = r.post('http://127.0.0.1:{}/ajax/editbooks/languages'.format(self.worker_port), json=data, headers=headers,
                          timeout=5)
        self.assertEqual(200, response.status_code)
        self.assertNotEqual(None, response.json().get('msg', None))
        data = {"value": "fdt"}
        response = r.post('http://127.0.0.1:{}/ajax/editbooks/languages'.format(self.worker_port), json=data, headers=headers,
                          timeout=5)
        self.assertEqual(200, response.status_code)
        self.assertNotEqual(None, response.json().get('msg', None))
        data = {"value": "fdt", "pk": "hurtz"}
        response = r.post('http://127.0.0.1:{}/ajax/editbooks/title'.format(self.worker_port), json=data, headers=headers,
                          timeout=5)
        self.assertEqual(200, response.status_code)
        self.assertNotEqual(None, response.json().get('msg', None))
        r.close()

    def test_wrong_parameter_multi(self):
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit': "", 'next': "/", "remember_me": "on", "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        table = r.get('http://127.0.0.1:{}/table?data=list&sort_param=stored'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', table.text)
        data = {"name": "lurgi", "value": "test", "selections": ["10", 7]}
        headers = {"X-CSRFToken": token.group(1)}
        response = r.post('http://127.0.0.1:{}/ajax/editselectedbooks'.format(self.worker_port), json=data, headers=headers, timeout=5)
        self.assertEqual(400, response.status_code)
        self.assertTrue("Parameter" in response.text)
        data = {"series": "test", "selections": ["22", 10]}
        response = r.post('http://127.0.0.1:{}/ajax/editselectedbooks'.format(self.worker_port), json=data, headers=headers,
                          timeout=5)
        self.assertEqual(200, response.status_code)
        self.assertNotEqual(None, response.json()[0].get('msg', None))
        data = {"languages": "fdt", "selections": [10, 11]}
        response = r.post('http://127.0.0.1:{}/ajax/editselectedbooks'.format(self.worker_port), json=data, headers=headers,
                          timeout=5)
        self.assertEqual(200, response.status_code)
        self.assertNotEqual(None, response.json()[0].get('msg', None))
        data = {"selections": [10, 11]}
        response = r.post('http://127.0.0.1:{}/ajax/editselectedbooks'.format(self.worker_port), json=data, headers=headers,
                          timeout=5)
        self.assertEqual(400, response.status_code)
        self.assertTrue("Parameter" in response.text)
        data = {"title": "fdt", "selections": [10, "hurtz"]}
        response = r.post('http://127.0.0.1:{}/ajax/editselectedbooks'.format(self.worker_port), json=data, headers=headers,
                          timeout=5)
        self.assertEqual(200, response.status_code)
        self.assertNotEqual(None, response.json()[0].get('msg', None))
        r.close()

    def test_author_title_combi(self):
        bl = self.get_books_list(1)
        # select book 1 and 2
        bl['table'][0]['selector']['element'].click()
        bl['table'][1]['selector']['element'].click()
        # open mass edit dialog
        self.check_element_on_page((By.ID, "edit_selected_books")).click()
        time.sleep(1)
        # check title_sort and author_sort are greyed out
        self.assertFalse(self.check_element_on_page((By.ID, "title_sort_input")).is_enabled())
        self.assertFalse(self.check_element_on_page((By.ID, "author_sort_input")).is_enabled())
        # close dialog
        self.check_element_on_page((By.ID, "edit_selected_abort")).click()
        time.sleep(1)
        # untick title_sort and author_sort are greyed out
        self.check_element_on_page((By.ID, "autoupdate_titlesort")).click()
        self.check_element_on_page((By.ID, "autoupdate_authorsort")).click()
        # open mass edit dialog
        self.check_element_on_page((By.ID, "edit_selected_books")).click()
        time.sleep(1)
        # check title_sort and author_sort are editable
        self.assertTrue(self.check_element_on_page((By.ID, "title_sort_input")).is_enabled())
        self.assertTrue(self.check_element_on_page((By.ID, "author_sort_input")).is_enabled())
        # edit author, author_sort, title, title_sort
        self.check_element_on_page((By.ID, "title_input")).send_keys("Test")
        self.check_element_on_page((By.ID, "title_sort_input")).send_keys("Sort Test")
        self.check_element_on_page((By.ID, "authors_input")).send_keys("Kurt Saart & Schurt Kölv")
        self.check_element_on_page((By.ID, "author_sort_input")).send_keys("Aäthor sorto")
        # submit
        self.check_element_on_page((By.ID, "edit_selected_confirm")).click()
        time.sleep(1)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # check table content
        bl = self.get_books_list()
        self.assertFalse(bl['table'][0]['selector']['element'].is_selected())
        self.assertFalse(bl['table'][1]['selector']['element'].is_selected())
        self.assertEqual(bl['table'][0]['Title']['text'], "Test")
        self.assertEqual(bl['table'][1]['Title']['text'], "Test")
        self.assertEqual(bl['table'][0]['Title Sort']['text'], "Sort Test")
        self.assertEqual(bl['table'][1]['Title Sort']['text'], "Sort Test")
        self.assertEqual(bl['table'][0]['Authors']['text'], "Kurt Saart & Schurt Kölv")
        self.assertEqual(bl['table'][1]['Authors']['text'], "Kurt Saart & Schurt Kölv")
        self.assertEqual(bl['table'][0]['Author Sort']['text'], "Aäthor sorto")
        self.assertEqual(bl['table'][1]['Author Sort']['text'], "Aäthor sorto")
        self.assertTrue(self.check_element_on_page((By.ID, "autoupdate_titlesort")).is_enabled())
        self.assertTrue(self.check_element_on_page((By.ID, "autoupdate_authorsort")).is_enabled())
        self.assertTrue(os.path.isfile(os.path.join(self.temp_dir, 'Kurt Saart/Test (12)',
                                                    'Test - Kurt Saart.pdf')))
        self.assertTrue(os.path.isfile(os.path.join(self.temp_dir, 'Kurt Saart/Test (13)',
                                                    'Test - Kurt Saart.pdf')))

        # revert changes
        self.edit_table_element(bl['table'][0]['Title']['element'], "book11")
        bl = self.get_books_list()
        self.edit_table_element(bl['table'][1]['Title']['element'], "book10")
        bl = self.get_books_list()
        self.edit_table_element(bl['table'][0]['Authors']['element'], "Norbert Halagal")
        bl = self.get_books_list()
        self.edit_table_element(bl['table'][1]['Authors']['element'], "Lulu de Marco")
        bl = self.get_books_list()
        self.assertEqual(bl['table'][0]['Title']['text'], "book11")
        self.assertEqual(bl['table'][1]['Title']['text'], "book10")
        self.assertEqual(bl['table'][0]['Title Sort']['text'], "book11")
        self.assertEqual(bl['table'][1]['Title Sort']['text'], "book10")
        self.assertEqual(bl['table'][0]['Authors']['text'], "Norbert Halagal")
        self.assertEqual(bl['table'][1]['Authors']['text'], "Lulu de Marco")
        self.assertEqual(bl['table'][0]['Author Sort']['text'], "Halagal, Norbert")
        self.assertEqual(bl['table'][1]['Author Sort']['text'], "Marco, Lulu de")
        self.assertTrue(os.path.isfile(os.path.join(self.temp_dir, 'Norbert Halagal/book11 (13)',
                                                    'book11 - Norbert Halagal.pdf')))
        self.assertTrue(os.path.isfile(os.path.join(self.temp_dir, 'Lulu de Marco/book10 (12)',
                                                    'book10 - Lulu de Marco.pdf')))

    # Title, autor not exist multi edit
    def test_invalid_author_title(self):
        # goto book table
        bl = self.get_books_list(1)
        # select book 3 and 4, 5
        bl['table'][2]['selector']['element'].click()
        bl['table'][3]['selector']['element'].click()
        bl['table'][4]['selector']['element'].click()
        # move author-book 3
        author_book = os.path.join(self.temp_dir, 'Peter Parker', 'book7 (10)', 'book7 - Peter Parker.epub')
        new_author_book = os.path.join(self.temp_dir, 'Peter Parker', 'book7 (10)', 'book7 - Nos Parker.epub')
        shutil.move(author_book, new_author_book)
        # open mass edit dialog
        self.check_element_on_page((By.ID, "edit_selected_books")).click()
        time.sleep(1)
        # edit author
        self.check_element_on_page((By.ID, "authors_input")).send_keys("Kurt Jilo")
        # submit
        self.check_element_on_page((By.ID, "edit_selected_confirm")).click()
        time.sleep(1)
        # check response
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))
        bl = self.get_books_list()
        self.assertEqual(bl['table'][2]['Authors']['text'], "Kurt Jilo")
        self.assertEqual(bl['table'][3]['Authors']['text'], "Peter Parker")
        self.assertEqual(bl['table'][4]['Authors']['text'], "Kurt Jilo")
        self.assertEqual(bl['table'][2]['Author Sort']['text'], "Jilo, Kurt")
        self.assertEqual(bl['table'][3]['Author Sort']['text'], "Parker, Peter")
        self.assertEqual(bl['table'][4]['Author Sort']['text'], "Jilo, Kurt")

        # move title-book 4
        title_book = os.path.join(self.temp_dir, 'Kurt Jilo','book6 (9)')
        new_title_book = os.path.join(self.temp_dir, 'Kurt Jilo', 'book (91)')
        shutil.move(title_book, new_title_book)

        # open mass edit dialog
        bl['table'][2]['selector']['element'].click()
        bl['table'][3]['selector']['element'].click()
        bl['table'][4]['selector']['element'].click()
        self.check_element_on_page((By.ID, "edit_selected_books")).click()
        time.sleep(1)
        # edit title
        self.check_element_on_page((By.ID, "title_input")).send_keys("Test")
        # submit
        self.check_element_on_page((By.ID, "edit_selected_confirm")).click()
        time.sleep(1)
        # check response
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))
        bl = self.get_books_list()
        self.assertEqual(bl['table'][2]['Title']['text'], "Test")
        self.assertEqual(bl['table'][3]['Title']['text'], "book7")
        self.assertEqual(bl['table'][4]['Title']['text'], "book6")
        self.assertEqual(bl['table'][2]['Title Sort']['text'], "Test")
        self.assertEqual(bl['table'][3]['Title Sort']['text'], "book7")
        self.assertEqual(bl['table'][4]['Title Sort']['text'], "book6")

        # revert changes
        self.edit_table_element(bl['table'][2]['Title']['element'], "book9")
        bl = self.get_books_list()
        self.edit_table_element(bl['table'][3]['Title']['element'], "book7")
        bl = self.get_books_list()
        self.edit_table_element(bl['table'][4]['Title']['element'], "book6")
        bl = self.get_books_list()

        self.edit_table_element(bl['table'][2]['Authors']['element'], "Hector Gonçalves & Unbekannt")
        bl = self.get_books_list()
        self.edit_table_element(bl['table'][3]['Authors']['element'], "Peter Parker")
        bl = self.get_books_list()
        self.edit_table_element(bl['table'][4]['Authors']['element'], "Sigurd Lindgren")
        bl = self.get_books_list()
        shutil.move(os.path.join(self.temp_dir, 'Kurt Jilo', 'book7 (10)', 'book7 - Nos Parker.epub'),
                    os.path.join(self.temp_dir, 'Kurt Jilo', 'book7 (10)', 'book7 - Peter Parker.epub'))
        # shutil.move(os.path.join(self.temp_dir, 'Kurt Jilo', 'book7 (10)'), author_book)
        #old_title = os.path.join(self.temp_dir, 'Kurt Jilo', 'book6 (9)')
        #shutil.rmtree(old_title)
        shutil.move(os.path.join(self.temp_dir, 'Kurt Jilo', 'book7 (10)'), os.path.join(self.temp_dir, 'Peter Parker', 'book7 (10)'))
        # shutil.rmtree(os.path.join(self.temp_dir, 'Kurt Jilo'))
        shutil.move(os.path.join(self.temp_dir, 'Kurt Jilo', 'book (91)'),
                    os.path.join(self.temp_dir, 'Kurt Jilo', 'book6 (9)'))
        self.edit_table_element(bl['table'][4]['Authors']['element'], "Sigurd Lindgren")
        bl = self.get_books_list()
        self.assertEqual(bl['table'][2]['Title']['text'], "book9")
        self.assertEqual(bl['table'][3]['Title']['text'], "book7")
        self.assertEqual(bl['table'][4]['Title']['text'], "book6")

        self.assertEqual(bl['table'][2]['Title Sort']['text'], "book9")
        self.assertEqual(bl['table'][3]['Title Sort']['text'], "book7")
        self.assertEqual(bl['table'][4]['Title Sort']['text'], "book6")


        self.assertEqual(bl['table'][2]['Authors']['text'], "Hector Gonçalves & Unbekannt")
        self.assertEqual(bl['table'][3]['Authors']['text'], "Peter Parker")
        self.assertEqual(bl['table'][4]['Authors']['text'], "Sigurd Lindgren")
        self.assertEqual(bl['table'][2]['Author Sort']['text'], "Gonçalves, Hector & Unbekannt")
        self.assertEqual(bl['table'][3]['Author Sort']['text'], "Parker, Peter")
        self.assertEqual(bl['table'][4]['Author Sort']['text'], "Lindgren, Sigurd")
        self.assertTrue(os.path.isfile(os.path.join(self.temp_dir, 'Hector Gonçalves','book9 (11)',
                                                    'book9 - Hector Gonçalves.pdf')))
        self.assertTrue(os.path.isfile(os.path.join(self.temp_dir, 'Peter Parker','book7 (10)',
                                                    'book7 - Peter Parker.epub')))
        self.assertTrue(os.path.isfile(os.path.join(self.temp_dir, 'Sigurd Lindgren','book6 (9)',
                                                    'book6 - Sigurd Lindgren.epub')))

    # Title, autor write write protect  multi edit
    # ToDo:
    def test_protected_author_title(self):
        # goto book table
        bl = self.get_books_list(1)
        # select book 3 and 4, 5
        bl['table'][3]['selector']['element'].click()
        bl['table'][4]['selector']['element'].click()
        bl['table'][5]['selector']['element'].click()
        # write protect author-book 3
        author_path = os.path.join(self.temp_dir, "Leo Baskerville")
        rights_author = os.stat(author_path).st_mode & 0o777
        os.chmod(author_path, 0o400)
        # open mass edit dialog
        self.check_element_on_page((By.ID, "edit_selected_books")).click()
        time.sleep(1)
        # edit author
        self.check_element_on_page((By.ID, "authors_input")).send_keys("Kurt Jilo")
        # submit
        self.check_element_on_page((By.ID, "edit_selected_confirm")).click()
        time.sleep(1)
        # check response
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))
        bl = self.get_books_list()
        self.assertEqual(bl['table'][3]['Authors']['text'], "Kurt Jilo")
        self.assertEqual(bl['table'][4]['Authors']['text'], "Kurt Jilo")
        self.assertEqual(bl['table'][5]['Authors']['text'], "Leo Baskerville")
        self.assertEqual(bl['table'][3]['Author Sort']['text'], "Jilo, Kurt")
        self.assertEqual(bl['table'][4]['Author Sort']['text'], "Jilo, Kurt")
        self.assertEqual(bl['table'][5]['Author Sort']['text'], "Baskerville, Leo")

        bl['table'][3]['selector']['element'].click()
        bl['table'][4]['selector']['element'].click()
        bl['table'][5]['selector']['element'].click()

        # open mass edit dialog
        self.check_element_on_page((By.ID, "edit_selected_books")).click()
        time.sleep(1)
        # edit title
        self.check_element_on_page((By.ID, "title_input")).send_keys("Test")
        # submit
        self.check_element_on_page((By.ID, "edit_selected_confirm")).click()
        time.sleep(1)
        # check response
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))
        bl = self.get_books_list()
        self.assertEqual(bl['table'][3]['Title']['text'], "Test")
        self.assertEqual(bl['table'][4]['Title']['text'], "Test")
        self.assertEqual(bl['table'][5]['Title']['text'], "book8")

        self.assertEqual(bl['table'][3]['Title Sort']['text'], "Test")
        self.assertEqual(bl['table'][4]['Title Sort']['text'], "Test")
        self.assertEqual(bl['table'][5]['Title Sort']['text'], "book8")

        # revert changes
        os.chmod(author_path, rights_author)

        self.edit_table_element(bl['table'][3]['Title']['element'], "book7")
        bl = self.get_books_list()
        self.edit_table_element(bl['table'][4]['Title']['element'], "book6")
        bl = self.get_books_list()

        self.edit_table_element(bl['table'][3]['Authors']['element'], "Peter Parker")
        bl = self.get_books_list()
        self.edit_table_element(bl['table'][4]['Authors']['element'], "Sigurd Lindgren")
        bl = self.get_books_list()
        self.assertEqual(bl['table'][3]['Authors']['text'], "Peter Parker")
        self.assertEqual(bl['table'][4]['Authors']['text'], "Sigurd Lindgren")
        self.assertEqual(bl['table'][3]['Author Sort']['text'], "Parker, Peter")
        self.assertEqual(bl['table'][4]['Author Sort']['text'], "Lindgren, Sigurd")
        self.assertEqual(bl['table'][3]['Title']['text'], "book7")
        self.assertEqual(bl['table'][4]['Title']['text'], "book6")
        self.assertEqual(bl['table'][3]['Title Sort']['text'], "book7")
        self.assertEqual(bl['table'][4]['Title Sort']['text'], "book6")

    def test_mass_edit_publisher(self):
        bl = self.get_books_list(1)
        # select book 1 and 2
        bl['table'][0]['selector']['element'].click()
        bl['table'][7]['selector']['element'].click()
        # open mass edit dialog
        self.check_element_on_page((By.ID, "edit_selected_books")).click()
        time.sleep(1)
        # edit author
        self.check_element_on_page((By.ID, "publishers_input")).send_keys("Tuto")
        # submit
        self.check_element_on_page((By.ID, "edit_selected_confirm")).click()
        time.sleep(1)
        # check response
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        bl = self.get_books_list()
        self.assertEqual(bl['table'][0]['Publishers']['text'], "Tuto")
        self.assertEqual(bl['table'][1]['Publishers']['text'], "+")
        self.assertEqual(bl['table'][6]['Publishers']['text'], "+")
        self.assertEqual(bl['table'][7]['Publishers']['text'], "Tuto")
        # revert changes
        self.edit_table_element(bl['table'][0]['Publishers']['element'], "")
        bl = self.get_books_list()
        self.edit_table_element(bl['table'][7]['Publishers']['element'], "Randomhäus")
        bl = self.get_books_list()

        self.assertEqual(bl['table'][0]['Publishers']['text'], "+")
        self.assertEqual(bl['table'][7]['Publishers']['text'], "Randomhäus")

    def test_mass_edit_categories(self):
        bl = self.get_books_list(1)
        # select book 0 and 1
        bl['table'][0]['selector']['element'].click()
        bl['table'][1]['selector']['element'].click()
        # open mass edit dialog
        self.check_element_on_page((By.ID, "edit_selected_books")).click()
        time.sleep(1)
        # edit series
        self.check_element_on_page((By.ID, "categories_input")).send_keys("Tuto")
        # submit
        self.check_element_on_page((By.ID, "edit_selected_confirm")).click()
        time.sleep(1)
        # check response
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        bl = self.get_books_list()
        self.assertEqual(bl['table'][0]['Categories']['text'], "Tuto")
        self.assertEqual(bl['table'][1]['Categories']['text'], "Tuto")
        self.assertEqual(bl['table'][4]['Categories']['text'], "+")
        # change upper Lower Case
        bl['table'][0]['selector']['element'].click()
        # open mass edit dialog
        self.check_element_on_page((By.ID, "edit_selected_books")).click()
        time.sleep(1)
        # edit series
        self.check_element_on_page((By.ID, "categories_input")).send_keys("tuto")
        # submit
        self.check_element_on_page((By.ID, "edit_selected_confirm")).click()
        time.sleep(1)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        bl = self.get_books_list()
        self.assertEqual(bl['table'][0]['Categories']['text'], "tuto")
        self.assertEqual(bl['table'][1]['Categories']['text'], "tuto")
        # revert changes
        self.edit_table_element(bl['table'][1]['Categories']['element'], "Gênot")
        bl = self.get_books_list()
        self.edit_table_element(bl['table'][0]['Categories']['element'], "")
        bl = self.get_books_list()

        self.assertEqual(bl['table'][1]['Categories']['text'], "Gênot")
        self.assertEqual(bl['table'][0]['Categories']['text'], "+")


    def test_mass_edit_series(self):
        bl = self.get_books_list(1)
        # select book 5 and 6
        bl['table'][4]['selector']['element'].click()
        bl['table'][5]['selector']['element'].click()
        # open mass edit dialog
        self.check_element_on_page((By.ID, "edit_selected_books")).click()
        time.sleep(1)
        # edit series
        self.check_element_on_page((By.ID, "series_input")).send_keys("Tuto")
        # submit
        self.check_element_on_page((By.ID, "edit_selected_confirm")).click()
        time.sleep(1)
        # check response
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        bl = self.get_books_list()
        self.assertEqual(bl['table'][4]['Series']['text'], "Tuto")
        self.assertEqual(bl['table'][5]['Series']['text'], "Tuto")
        self.assertEqual(bl['table'][3]['Series']['text'], "+")
        # change upper Lower Case
        bl['table'][4]['selector']['element'].click()
        # open mass edit dialog
        self.check_element_on_page((By.ID, "edit_selected_books")).click()
        time.sleep(1)
        # edit series
        self.check_element_on_page((By.ID, "series_input")).send_keys("tuto")
        # submit
        self.check_element_on_page((By.ID, "edit_selected_confirm")).click()
        time.sleep(1)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        bl = self.get_books_list()
        self.assertEqual(bl['table'][4]['Series']['text'], "tuto")
        self.assertEqual(bl['table'][5]['Series']['text'], "tuto")
        # revert changes
        self.edit_table_element(bl['table'][4]['Series']['element'], "Loko")
        bl = self.get_books_list()
        self.edit_table_element(bl['table'][5]['Series']['element'], "")
        bl = self.get_books_list()

        self.assertEqual(bl['table'][4]['Series']['text'], "Loko")
        self.assertEqual(bl['table'][5]['Series']['text'], "+")

    def test_mass_edit_languages(self):
        bl = self.get_books_list(1)
        # select book 5 and 6
        bl['table'][1]['selector']['element'].click()
        bl['table'][2]['selector']['element'].click()
        # open mass edit dialog
        self.check_element_on_page((By.ID, "edit_selected_books")).click()
        time.sleep(1)
        # edit series
        self.check_element_on_page((By.ID, "languages_input")).send_keys("Italian")
        # submit
        self.check_element_on_page((By.ID, "edit_selected_confirm")).click()
        time.sleep(1)
        # check response
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        bl = self.get_books_list()
        self.assertEqual(bl['table'][1]['Languages']['text'], "Italian")
        self.assertEqual(bl['table'][2]['Languages']['text'], "Italian")
        self.assertEqual(bl['table'][0]['Languages']['text'], "Norwegian Bokmål")
        # Edit invalid Language
        bl['table'][4]['selector']['element'].click()
        # open mass edit dialog
        self.check_element_on_page((By.ID, "edit_selected_books")).click()
        time.sleep(1)
        # edit series
        self.check_element_on_page((By.ID, "languages_input")).send_keys("tuto")
        # submit
        self.check_element_on_page((By.ID, "edit_selected_confirm")).click()
        time.sleep(1)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))
        bl = self.get_books_list()
        self.assertEqual(bl['table'][1]['Languages']['text'], "Italian")
        self.assertEqual(bl['table'][2]['Languages']['text'], "Italian")
        # revert changes
        self.edit_table_element(bl['table'][1]['Languages']['element'], "Norwegian Bokmål")
        bl = self.get_books_list()
        self.edit_table_element(bl['table'][2]['Languages']['element'], "")
        bl = self.get_books_list()

        self.assertEqual(bl['table'][1]['Languages']['text'], "Norwegian Bokmål")
        self.assertEqual(bl['table'][2]['Languages']['text'], "+")

    def test_mass_remove_metadata(self):
        bl = self.get_books_list(1)
        fields = {
            'categories': ('Categories', 'Mass remove orphan', 'Mass remove shared', 'nav_cat'),
            'series': ('Series', 'Mass remove orphan', 'Mass remove shared', 'nav_serie'),
            'languages': ('Languages', 'French', 'Italian', 'nav_lang'),
            'publishers': ('Publishers', 'Mass remove orphan', 'Mass remove shared', 'nav_publisher'),
        }
        original = {
            field: ["" if row[column]['text'] == "+" else row[column]['text'] for row in bl['table'][:3]]
            for field, (column, _, _, _) in fields.items()
        }
        indices = [row['Series Index']['text'] for row in bl['table'][:3]]

        for column, orphan, shared, _ in fields.values():
            for row, value in enumerate((orphan, shared, shared)):
                self.edit_table_element(bl['table'][row][column]['element'], value)
                bl = self.get_books_list(-1)
                self.assertEqual(value, bl['table'][row][column]['text'], column)

        for field, (_, orphan, shared, page) in fields.items():
            elements = self.goto_page(page)
            self.assertIsNot(elements, False, page)
            if field == 'series':
                self.check_element_on_page((By.ID, 'list-button')).click()
                elements = self.get_list_books_displayed()
                names = [element['title'] for element in elements]
            else:
                names = [element.text for element in elements]
            self.assertIn(orphan, names, page)
            self.assertIn(shared, names, page)

        bl = self.get_books_list(1)
        bl['table'][0]['selector']['element'].click()
        bl['table'][1]['selector']['element'].click()
        self.check_element_on_page((By.ID, 'edit_selected_books')).click()
        time.sleep(1)
        self.check_element_on_page((By.ID, 'categories_remove')).click()
        self.check_element_on_page((By.ID, 'edit_selected_confirm')).click()
        time.sleep(1)
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        bl = self.get_books_list(-1)
        self.assertEqual('+', bl['table'][0]['Categories']['text'])
        self.assertEqual('+', bl['table'][1]['Categories']['text'])
        self.assertEqual('Mass remove shared', bl['table'][2]['Categories']['text'])
        for column, orphan, shared, _ in list(fields.values())[1:]:
            self.assertEqual([orphan, shared, shared],
                             [row[column]['text'] for row in bl['table'][:3]], column)

        for row, value in enumerate(('Mass remove orphan', 'Mass remove shared')):
            self.edit_table_element(bl['table'][row]['Categories']['element'], value)
            bl = self.get_books_list(-1)

        bl['table'][0]['selector']['element'].click()
        bl['table'][1]['selector']['element'].click()
        self.check_element_on_page((By.ID, 'edit_selected_books')).click()
        time.sleep(1)
        for field in fields:
            checkbox = self.check_element_on_page((By.ID, field + '_remove'))
            input_field = self.check_element_on_page((By.ID, field + '_input'))
            self.assertFalse(checkbox.is_selected(), field)
            checkbox.click()
            self.assertFalse(input_field.is_enabled(), field)
            checkbox.click()
            self.assertTrue(input_field.is_enabled(), field)
            checkbox.click()
        self.check_element_on_page((By.ID, 'edit_selected_confirm')).click()
        time.sleep(1)
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        bl = self.get_books_list(-1)
        for column, _, shared, _ in fields.values():
            self.assertEqual(['+', '+', shared],
                             [row[column]['text'] for row in bl['table'][:3]], column)
        self.assertEqual(indices, [row['Series Index']['text'] for row in bl['table'][:3]])

        for field, (_, orphan, shared, page) in fields.items():
            elements = self.goto_page(page)
            self.assertIsNot(elements, False, page)
            if field == 'series':
                elements = self.get_list_books_displayed()
                names = [element['title'] for element in elements]
            else:
                names = [element.text for element in elements]
            self.assertNotIn(orphan, names, page)
            self.assertIn(shared, names, page)

        bl = self.get_books_list(1)
        for field, (column, _, _, _) in fields.items():
            for row, value in enumerate(original[field]):
                self.edit_table_element(bl['table'][row][column]['element'], value)
                bl = self.get_books_list(-1)

    def test_mass_edit_read(self):
        self.get_book_details(13)
        # tick archive book in book details
        self.check_element_on_page((By.XPATH, "//*[@id='have_read_cb']")).click()
        details = self.get_book_details(13)
        # self.assertIsNotNone(details['archived'])
        self.assertTrue(details['read'])

        self.get_book_details(12)
        # tick archive book in book details
        self.check_element_on_page((By.XPATH, "//*[@id='have_read_cb']")).click()
        self.get_book_details(12)
        self.check_element_on_page((By.XPATH, "//*[@id='have_read_cb']")).click()
        details = self.get_book_details(12)
        # self.assertIsNotNone(details['archived'])
        self.assertFalse(details['read'])

        bl = self.get_books_list(1)
        # select book 5 and 6
        bl['table'][0]['selector']['element'].click()
        bl['table'][2]['selector']['element'].click()
        # edit read status
        self.check_element_on_page((By.ID, "false_read_selected_books")).click()
        time.sleep(1)
        # check response
        self.check_element_on_page((By.ID, "btnConfirmYes-GeneralChangeModal")).click()
        time.sleep(1)
        bl = self.get_books_list()
        self.assertTrue(bl['table'][0]['Read Status']['element'].is_selected())
        self.assertTrue(bl['table'][2]['Read Status']['element'].is_selected())
        self.assertFalse(bl['table'][1]['Read Status']['element'].is_selected())

        # unread books
        bl['table'][1]['selector']['element'].click()
        bl['table'][2]['selector']['element'].click()
        # edit read status
        self.check_element_on_page((By.ID, "true_read_selected_books")).click()
        time.sleep(1)
        # check response
        self.check_element_on_page((By.ID, "btnConfirmYes-GeneralChangeModal")).click()
        time.sleep(1)
        bl = self.get_books_list()
        self.assertTrue(bl['table'][0]['Read Status']['element'].is_selected())
        self.assertFalse(bl['table'][2]['Read Status']['element'].is_selected())
        self.assertFalse(bl['table'][1]['Read Status']['element'].is_selected())

        # revert changes
        bl['table'][0]['Read Status']['element'].click()
        bl = self.get_books_list()
        self.assertFalse(bl['table'][0]['Read Status']['element'].is_selected())
        self.assertFalse(bl['table'][2]['Read Status']['element'].is_selected())
        self.assertFalse(bl['table'][1]['Read Status']['element'].is_selected())

    def test_mass_edit_archive(self):
        self.get_book_details(13)
        # tick archive book in book details
        self.check_element_on_page((By.XPATH, "//*[@id='archived_cb']")).click()
        details = self.get_book_details(13)
        # self.assertIsNotNone(details['archived'])
        self.assertTrue(details['archived'])

        bl = self.get_books_list(1)
        # select book 5 and 6
        bl['table'][0]['selector']['element'].click()
        bl['table'][2]['selector']['element'].click()
        # edit read status
        self.check_element_on_page((By.ID, "false_archive_selected_books")).click()
        time.sleep(1)
        # check response
        self.check_element_on_page((By.ID, "btnConfirmYes-GeneralChangeModal")).click()
        time.sleep(1)
        bl = self.get_books_list()
        self.assertTrue(bl['table'][0]['Archive Status']['element'].is_selected())
        self.assertTrue(bl['table'][2]['Archive Status']['element'].is_selected())
        self.assertFalse(bl['table'][1]['Archive Status']['element'].is_selected())

        # unread books
        bl['table'][1]['selector']['element'].click()
        bl['table'][2]['selector']['element'].click()
        # edit read status
        self.check_element_on_page((By.ID, "true_archive_selected_books")).click()
        time.sleep(1)
        # check response
        self.check_element_on_page((By.ID, "btnConfirmYes-GeneralChangeModal")).click()
        time.sleep(1)
        bl = self.get_books_list()
        self.assertTrue(bl['table'][0]['Archive Status']['element'].is_selected())
        self.assertFalse(bl['table'][2]['Archive Status']['element'].is_selected())
        self.assertFalse(bl['table'][1]['Archive Status']['element'].is_selected())

        # revert changes
        bl['table'][0]['Archive Status']['element'].click()
        bl = self.get_books_list()
        self.assertFalse(bl['table'][0]['Archive Status']['element'].is_selected())
        self.assertFalse(bl['table'][2]['Archive Status']['element'].is_selected())
        self.assertFalse(bl['table'][1]['Archive Status']['element'].is_selected())
