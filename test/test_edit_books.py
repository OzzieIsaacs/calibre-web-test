#!/usr/bin/env python
# -*- coding: utf-8 -*-

from unittest import skip
from base_test import ParallelTestCase
import os
import re
import sqlite3
import time
import requests
from diffimg import diff
from shutil import copyfile
from io import BytesIO

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import UnexpectedAlertPresentException
from config_test import base_path, BOOT_TIME
from helper_func import startup, createcbz, change_epub_meta


class TestEditBooks(ParallelTestCase):


    dependency = ['limit|py7zr']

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

    # goto Book 1
    # Change Title with unicode chars
    # save title, go to show books page
    # check title
    # edit title with spaces on beginning
    # save title, stay on page
    # check title correct, check folder name correct, old folder deleted
    # edit title remove title
    # save title
    # check title correct (Unknown)
    # change title to something where the title regex matches
    # check title correct, check if book correct in order of a-z books
    # add files to folder of book
    # change title of book,
    # check folder moves completely with all files
    # delete complete folder
    # change title of book
    # error metadata should occour
    # delete cover file
    # change title of book
    # metadata error does not occour
    # Test Capital letters and lowercase characters
    # booktitle with ,;|
    def test_edit_title(self):
        self.fill_basic_config({"config_unicode_filename": 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.get_book_details(4)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'title': u'O0ü 执'})
        values = self.get_book_details()
        self.assertEqual(u'O0ü 执', values['title'])
        self.assertTrue(os.path.isdir(os.path.join(self.temp_dir, values['author'][0], 'O0u Zhi (4)')))
        self.assertFalse(os.path.isdir(os.path.join(self.temp_dir, values['author'][0],
                                                    'Very long extra super turbo cool tit (4)')))
        self.check_element_on_page((By.ID, "edit_book")).click()
        with open(os.path.join(self.temp_dir, values['author'][0], 'O0u Zhi (4)', 'test.dum'), 'wb') as fout:
            fout.write(os.urandom(124))
        self.edit_book(content={'title': u' O0ü 执'}, detail_v=True)
        title = self.check_element_on_page((By.ID, "title"))
        # calibre strips spaces in beginning
        self.assertEqual(u'O0ü 执', title.get_attribute('value'))
        self.assertTrue(os.path.isdir(os.path.join(self.temp_dir, values['author'][0], 'O0u Zhi (4)')))
        self.edit_book(content={'title': u'O0ü name'}, detail_v=True)
        title = self.check_element_on_page((By.ID, "title"))
        # calibre strips spaces in the end
        self.assertEqual(u'O0ü name', title.get_attribute('value'))
        self.assertTrue(os.path.isdir(os.path.join(self.temp_dir, values['author'][0], 'O0u name (4)')))
        self.assertFalse(os.path.isdir(os.path.join(self.temp_dir, values['author'][0], 'O0u Zhi (4)')))
        self.edit_book(content={'title': ''})
        values = self.get_book_details()
        os.path.join(self.temp_dir, values['author'][0], 'Unknown')
        self.assertEqual('Unknown', values['title'])
        self.assertTrue(os.path.isdir(os.path.join(self.temp_dir, values['author'][0], 'Unknown (4)')))
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'title': 'The camicdemo'})
        values = self.get_book_details()
        os.path.join(self.temp_dir, values['author'][0], 'The camicdemo')
        self.assertEqual('The camicdemo', values['title'])
        self.goto_page('nav_new')
        books = self.get_books_displayed()
        self.assertEqual('The camicdemo', books[1][8]['title'])
        file_path = os.path.join(self.temp_dir, values['author'][0], 'The camicdemo (4)')
        not_file_path = os.path.join(self.temp_dir, values['author'][0], 'camicdemo')
        os.renames(file_path, not_file_path)
        self.get_book_details(4)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'title': u'Not found'})
        self.check_element_on_page((By.ID, 'flash_danger'))
        details = self.get_book_details()
        # calibre strips spaces in the end
        self.assertEqual('The camicdemo', details['title'])
        os.renames(not_file_path, file_path)
        # missing cover file is not detected, and cover file is moved
        cover_file = os.path.join(self.temp_dir, values['author'][0], 'The camicdemo (4)', 'cover.jpg')
        not_cover_file = os.path.join(self.temp_dir, values['author'][0], 'The camicdemo (4)', 'no_cover.jpg')
        os.renames(cover_file, not_cover_file)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'title': u'No Cover'}, detail_v=True)
        title = self.check_element_on_page((By.ID, "title"))
        self.assertEqual('No Cover', title.get_attribute('value'))
        cover_file = os.path.join(self.temp_dir, values['author'][0], 'No Cover (4)', 'cover.jpg')
        not_cover_file = os.path.join(self.temp_dir, values['author'][0], 'No Cover (4)', 'no_cover.jpg')
        os.renames(not_cover_file, cover_file)
        self.edit_book(content={'title': u'Pipo|;.:'}, detail_v=True)
        title = self.check_element_on_page((By.ID, "title"))
        self.assertEqual(u'Pipo|;.:', title.get_attribute('value'))
        self.edit_book(content={'title': u'Very long extra super turbo cool title without any issue of displaying including ö utf-8 characters'})
        ele = self.check_element_on_page((By.ID, "title"))
        self.assertEqual(ele.text, u'Very long extra super turbo cool title without any issue of displaying including ö utf-8 characters')
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'title': u'book6'})
        self.fill_basic_config({"config_unicode_filename": 0})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))


    # goto Book 2
    # Change Author with unicode chars
    # save book, go to show books page
    # check Author
    # edit Author with spaces on beginning (Single name)
    # save book, stay on page
    # check Author correct, check folder name correct, old folder deleted (last book of author)
    # edit Author of book 7, book 2 and 7 have same author now
    # check authorfolder has 2 subfolders
    # change author of book 2
    # save book, stay on page
    # check Author correct, check folder name correct, old folder still existing (not last book of author)
    # edit Author remove Author
    # save book, stay on page
    # check Author correct (Unknown)
    # edit Author, add 2nd not existing author
    # save book, stay on page
    # check Authors correct
    # Author Alfa Alfa & Beta Beta (where is book saved?) -> Alfa Alfa
    # Author Beta Beta & Alfa Alfa (where is book saved?) -> Beta Beta
    # change author to something with ',' in it
    # save book, stay on page
    # check author correct, check if author correct in order authors (author sort should be 2nd 1st)
    # change author to something with '|' in it
    # save book, stay on page
    # check author correct (what is correct)???
    # add files to folder of author
    # change author of book,
    # check folder moves completly with all files
    # remove folder permissions
    # change author of book
    # error should occour
    # remove folder of author
    # change author of book
    # error should occour
    # Test Capital letters and lowercase characters
    def test_edit_author(self):
        self.fill_basic_config({"config_unicode_filename":1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success"), timeout=BOOT_TIME))
        self.get_book_details(8)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'authors':u'O0ü 执'})
        values = self.get_book_details()
        self.assertEqual(u'O0ü 执', values['author'][0])
        self.assertTrue(os.path.isdir(os.path.join(self.temp_dir, 'O0u Zhi', 'book8 (8)')))
        self.assertFalse(os.path.isdir(os.path.join(self.temp_dir, 'Leo Baskerville',
                                                    'book8 (8)')))
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'authors':u' O0ü name '}, detail_v=True)
        author = self.check_element_on_page((By.ID, "authors"))
        # calibre strips spaces in the end
        self.assertEqual(u'O0ü name', author.get_attribute('value'))
        self.assertTrue(os.path.isdir(os.path.join(self.temp_dir, 'O0u name', 'book8 (8)')))
        self.edit_book(content={'authors':''})
        values = self.get_book_details()
        os.path.join(self.temp_dir, 'Unknown', 'book8 (8)')
        self.assertEqual('Unknown', values['author'][0])
        self.assertTrue(os.path.isdir(os.path.join(self.temp_dir, values['author'][0], 'book8 (8)')))
        self.check_element_on_page((By.ID, "edit_book")).click()
        # Check authorsort
        self.edit_book(content={'authors':'Marco, Lulu de'})
        values = self.get_book_details()
        os.path.join(self.temp_dir, values['author'][0], 'book8 (8)')
        self.assertEqual(values['author'][0], 'Marco, Lulu de')
        list_element = self.goto_page('nav_author')
        # ToDo check names of List elements
        self.assertEqual("Lulu de Marco", list_element[6].text)
        self.assertEqual("Marco, Lulu de", list_element[7].text)
        self.get_book_details(8)
        self.check_element_on_page((By.ID, "edit_book")).click()

        self.edit_book(content={'authors': 'Sigurd Lindgren'}, detail_v=True)
        author = self.check_element_on_page((By.ID, "authors")).get_attribute('value')
        self.assertEqual(u'Sigurd Lindgren', author)
        self.assertTrue(os.path.isdir(os.path.join(self.temp_dir, author, 'book8 (8)')))
        self.edit_book(content={'authors': 'Sigurd Lindgren&Leo Baskerville'}, detail_v=True)
        self.assertTrue(os.path.isdir(os.path.join(self.temp_dir, 'Sigurd Lindgren', 'book8 (8)')))
        self.assertFalse(os.path.isdir(os.path.join(self.temp_dir, 'Leo Baskerville', 'book8 (8)')))
        author = self.check_element_on_page((By.ID, "authors"))
        self.assertEqual(u'Sigurd Lindgren & Leo Baskerville', author.get_attribute('value'))
        self.edit_book(content={'authors': ' Leo Baskerville & Sigurd Lindgren '}, detail_v=True)
        self.assertFalse(os.path.isdir(os.path.join(self.temp_dir, 'Sigurd Lindgren', 'book8 (8)')))
        self.assertTrue(os.path.isdir(os.path.join(self.temp_dir, 'Leo Baskerville', 'book8 (8)')))
        self.edit_book(content={'authors': 'Pipo| Pipe'}, detail_v=True)
        author = self.check_element_on_page((By.ID, "authors"))
        self.assertEqual(u'Pipo, Pipe', author.get_attribute('value'))
        self.goto_page('nav_author')

        file_path = os.path.join(self.temp_dir, 'Pipo, Pipe', 'book8 (8)')
        not_file_path = os.path.join(self.temp_dir, 'Pipo, Pipe', 'nofolder')
        os.renames(file_path, not_file_path)
        self.get_book_details(8)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'authors': u'Not found'})
        self.check_element_on_page((By.ID, 'flash_danger'))
        details = self.get_book_details()
        # author = self.check_element_on_page((By.ID, "authors"))
        self.assertEqual('Pipo, Pipe', details['author'][0])
        os.renames(not_file_path, file_path)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'authors': 'Leo Baskerville'}, detail_v=True)
        self.fill_basic_config({"config_unicode_filename": 0})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))

    # series with unicode spaces, ,|,
    def test_edit_series(self):
        self.get_book_details(9)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'series':u'O0ü 执'})
        values = self.get_book_details()
        self.assertEqual(u'O0ü 执', values['series'])
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'series':u'Alf|alfa, Kuko'})
        values = self.get_book_details()
        self.assertEqual(u'Alf|alfa, Kuko', values['series'])
        self.goto_page('nav_serie')
        list_element = self.get_list_books_displayed()
        self.assertEqual(list_element[0]['title'], u'Alf|alfa, Kuko')

        self.get_book_details(9)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'series':''})
        values = self.get_book_details()
        self.assertFalse('series' in values)

        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'series':'Loko'}, detail_v=True)
        series = self.check_element_on_page((By.ID, "series"))
        self.assertEqual(u'Loko', series.get_attribute('value'))

        self.get_book_details(4)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'series':u'loko'})
        values = self.get_book_details()
        self.assertEqual(u'loko', values['series'])
        self.goto_page('nav_serie')
        list_element = self.get_list_books_displayed()
        self.assertEqual(list_element[1]['title'], u'loko')

        self.get_book_details(4)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'series':u'Loko', 'series_index':'1.0'})
        values = self.get_book_details()
        self.assertEqual(u'Loko', values['series'])
        self.check_element_on_page((By.XPATH, "//*[contains(@href,'series')]/ancestor::p/a")).click()
        books = self.get_books_displayed()
        self.assertEqual(len(books[1]), 2)
        books[1][0]['ele'].click()
        time.sleep(2)
        ele = self.check_element_on_page((By.ID, "title"))
        self.assertEqual(u'book6', ele.text)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'series': u''})

        self.get_book_details(4)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'series':u'<p>calibre Quick Start Guide</p><img src=x onerror=alert("hiHo")>'})
        try:
            self.get_book_details(4)
        except UnexpectedAlertPresentException:
            self.assertFalse(True,"XSS in series")
        self.goto_page('nav_serie')
        list_element = self.get_list_books_displayed()
        self.assertTrue(list_element[0]['title'].startswith('<p>calibre Quick Start Guide</p><img src=x onerror'))
        list_element[0]['ele'].click()
        try:
            self.get_books_displayed()
        except UnexpectedAlertPresentException:
            self.assertFalse(True,"XSS in series")
        self.edit_book(4, content={'series':u''})
        values = self.get_book_details(4)
        self.assertFalse('series' in values)
        # check rename Upper-Lowercase
        self.edit_book(7,content={'series': u'djüngel'})
        values = self.get_book_details()
        self.assertEqual(u'djüngel', values['series'])
        values = self.get_book_details(3)
        self.assertEqual(u'djüngel', values['series'])
        self.edit_book(3, content={'series': u'Djüngel'})
        values = self.get_book_details()
        self.assertEqual(u'Djüngel', values['series'])

    def test_edit_category(self):
        self.get_book_details(12)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'tags':u'O0ü 执'})
        values = self.get_book_details()
        self.assertEqual(len(values['tag']), 1)
        self.assertEqual(u'O0ü 执', values['tag'][0])
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'tags':u'Gênot, gênot'})
        values = self.get_book_details()
        self.assertEqual(len(values['tag']), 1)
        self.assertEqual(u'Gênot', values['tag'][0])
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'tags':u'Alf|alfa'})
        values = self.get_book_details()
        self.assertEqual(u'Alf|alfa', values['tag'][0])
        list_element = self.goto_page('nav_cat')
        self.assertEqual(list_element[0].text, u'Alf|alfa')

        self.get_book_details(12)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'tags':''})
        values = self.get_book_details()
        self.assertEqual(len(values['tag']), 0)

        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'tags':u' Gênot & Peter '}, detail_v=True)
        tags = self.check_element_on_page((By.ID, "tags"))
        self.assertEqual(u'Gênot & Peter', tags.get_attribute('value'))

        self.edit_book(content={'tags':u' Gênot , Peter '})
        values = self.get_book_details()
        self.assertEqual(u'Gênot', values['tag'][0])
        self.assertEqual(u'Peter', values['tag'][1])

        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'tags':u'gênot'})
        values = self.get_book_details()
        self.assertEqual(u'gênot', values['tag'][0])
        self.get_book_details(12)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'tags':'Gênot'})

    @skip("For some reason it works, but during test it fails, only if executed in debugger it works")
    def test_rename_upper_lowercase(self):
        self.edit_book(12, content={'tags': 'GênДt'})
        values = self.get_book_details()
        self.assertEqual('GênДt', values['tag'][0])
        self.assertEqual(1, len(values['tag']))
        values = self.get_book_details(11)
        self.assertEqual('Gênot', values['tag'][0])
        self.edit_book(11, content={'tags': 'Gênдt'})
        values = self.get_book_details()
        self.assertEqual('Gênдt', values['tag'][0])
        values = self.get_book_details(12)
        self.assertEqual('Gênдt', values['tag'][0])
        self.edit_book(11, content={'tags': 'GênДt'})
        values = self.get_book_details(12)
        self.assertEqual('GênДt', values['tag'][0])
        self.edit_book(12, content={'tags': 'Gênot'})
        self.edit_book(11, content={'tags': 'Gênot'})

    def test_edit_publisher(self):
        self.get_book_details(7)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'publisher':u'O0ü 执'})
        values = self.get_book_details()
        self.assertEqual(len(values['publisher']), 1)
        self.assertEqual(u'O0ü 执', values['publisher'][0])
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'publisher':u'Beta|,Bet'})
        values = self.get_book_details()
        self.assertEqual(u'Beta|,Bet', values['publisher'][0])
        list_element = self.goto_page('nav_publisher')
        self.assertEqual(list_element[0].text, u'Beta|,Bet', "Publisher Sorted according to name, B before R")

        self.get_book_details(7)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'publisher':''})
        values = self.get_book_details()
        self.assertEqual(len(values['publisher']), 0)

        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'publisher':u' Gênot & Peter '}, detail_v=True)
        publisher = self.check_element_on_page((By.ID, "publisher"))
        self.assertEqual(u'Gênot & Peter', publisher.get_attribute('value'))

        self.edit_book(content={'publisher':u' Gênot , Peter '})
        values = self.get_book_details()
        self.assertEqual(u'Gênot , Peter', values['publisher'][0])

        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'publisher':u'gênot'})
        values = self.get_book_details()
        self.assertEqual(u'gênot', values['publisher'][0])
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'publisher':u'Gênot'})
        values = self.get_book_details()
        self.assertEqual(u'Gênot', values['publisher'][0])
        #Check rename upper/lowrcase
        self.edit_book(7, content={'publisher':u'randomhäus'})
        values = self.get_book_details()
        self.assertEqual(u'randomhäus', values['publisher'][0])
        values = self.get_book_details(5)
        self.assertEqual(u'randomhäus', values['publisher'][0])
        self.edit_book(5, content={'publisher': u'Randomhäus'})
        self.edit_book(7, content={'publisher': u''})
        values = self.get_book_details()
        self.assertEqual(0, len(values['publisher']))
        values = self.get_book_details(5)
        self.assertEqual(u'Randomhäus', values['publisher'][0])

    # choose language not part ob lib
    def test_edit_language(self):
        self.get_book_details(3)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'languages':u'english'})
        values = self.get_book_details()
        self.assertEqual(len(values['languages']), 1)
        self.assertEqual('English', values['languages'][0])
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'languages':u'German'})
        values = self.get_book_details()
        self.assertEqual('German', values['languages'][0])
        list_element = self.goto_page('nav_lang')
        self.assertEqual(list_element[1].text, u'German')
        self.get_book_details(3)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'languages':'German & English'}, detail_v=True)
        self.check_element_on_page((By.ID, 'flash_danger'))
        # self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'languages': 'German, English'})
        self.get_book_details(3)
        values = self.get_book_details()
        self.assertEqual(len(values['languages']), 2)
        self.assertEqual('German', values['languages'][1])
        self.assertEqual('English', values['languages'][0])

    # change rating, delete rating
    # check if book with rating of 4 stars appears in list of hot books
    def test_edit_rating(self):
        self.goto_page('nav_rated')
        books = self.get_books_displayed()
        self.assertEqual(1, len(books[1]))
        self.get_book_details(3)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'rating':4})
        values = self.get_book_details()
        self.assertEqual(4, values['rating'])
        self.goto_page('nav_rated')
        books = self.get_books_displayed()
        self.assertEqual(1, len(books[1]))
        self.get_book_details(3)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'rating':5})
        values = self.get_book_details()
        self.assertEqual(5, values['rating'])
        self.goto_page('nav_rated')
        books = self.get_books_displayed()
        self.assertEqual(2, len(books[1]))
        self.get_book_details(3)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'rating':0})
        values = self.get_book_details()
        self.assertEqual(0, values['rating'])

    # change comments, add comments, delete comments
    def test_edit_comments(self):
        self.get_book_details(12)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'comments':u'bogomirä 人物'})
        values = self.get_book_details()
        self.assertEqual(u'bogomirä 人物', values['comment'])
        self.assertEqual(len(self.adv_search({'comments': u'mirä 人'})), 1)
        self.get_book_details(12)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'comments':''})
        values = self.get_book_details()
        self.assertEqual('', values['comment'])

    # change state, delete state
    def test_edit_custom_bool(self):
        self.assertEqual(len(self.adv_search({u'custom_column_3': u'Yes'})), 0)
        self.edit_book(5, custom_content={u'Custom Bool 1 Ä': u'Yes'})
        vals = self.get_book_details(5)
        self.assertEqual(u'ok', vals['cust_columns'][0]['value'])
        self.assertEqual(len(self.adv_search({'custom_column_3': u'No'})), 0)
        self.assertEqual(len(self.adv_search({'custom_column_3': u'Yes'})), 1)
        self.edit_book(8, custom_content={'Custom Bool 1 Ä': 'No'})
        vals = self.get_book_details(8)
        self.assertEqual("remove", vals['cust_columns'][0]['value']) #ToDo: Check
        self.assertEqual(len(self.adv_search({"title": "book", 'custom_column_3': 'No'})), 1)
        self.assertEqual(len(self.adv_search({"title": "book", 'custom_column_3': 'Yes'})), 1)
        self.assertEqual(len(self.adv_search({"title": "book", })), 7)
        self.assertEqual(len(self.adv_search({"title": "book", 'custom_column_3': 'Empty'})), 5)
        self.edit_book(5, custom_content={'Custom Bool 1 Ä': ""})
        self.edit_book(8, custom_content={'Custom Bool 1 Ä': ""})
        vals = self.get_book_details(5)
        self.assertEqual(0, len(vals['cust_columns']))

    def test_edit_custom_rating(self):
        self.assertEqual(len(self.adv_search({u'custom_column_1': u'3'})), 0)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={u'Custom Rating 人物':'3'})
        vals = self.get_book_details(5)
        self.assertEqual('3', vals['cust_columns'][0]['value'])
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={u'Custom Rating 人物': '6'})
        vals = self.get_book_details(5)
        self.assertEqual('3', vals['cust_columns'][0]['value'])
        self.assertEqual(len(self.adv_search({u'custom_column_1': u'4'})), 0)
        self.assertEqual(len(self.adv_search({u'custom_column_1': u'3'})), 1)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={u'Custom Rating 人物':'3.5'})
        vals = self.get_book_details(5)
        self.assertEqual('3.5', vals['cust_columns'][0]['value'])
        self.assertEqual(len(self.adv_search({u'custom_column_1': u'3'})), 0)
        self.assertEqual(len(self.adv_search({u'custom_column_1': u'3.5'})), 1)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={u'Custom Rating 人物': ''})
        vals = self.get_book_details(5)
        self.assertEqual(0, len(vals['cust_columns']))

    def test_edit_custom_single_select(self):
        self.assertEqual(len(self.adv_search({u'custom_column_9': u'人物'})), 0)
        self.assertEqual(len(self.search(u'人物')), 0)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={u'Custom 人物 Enum':u'人物'})
        vals = self.get_book_details(5)
        self.assertEqual(u'人物', vals['cust_columns'][0]['value'])
        self.assertEqual(len(self.adv_search({u'custom_column_9': u'Alfa'})), 0)
        self.assertEqual(len(self.adv_search({u'custom_column_9': u'人物'})), 1)
        self.assertEqual(len(self.search(u'人物')), 1)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={u'Custom 人物 Enum': ''})
        vals = self.get_book_details(5)
        self.assertEqual(0, len(vals['cust_columns']))

    def test_delete_book_preserves_shared_custom_values(self):
        enum_name = 'Custom 人物 Enum'
        enum_value = 'Alfa'
        existing_book = 5

        self.assertTrue(self.goto_page('basic_config'))
        upload_enabled = self.check_element_on_page((By.ID, 'config_uploading')).is_selected()
        self.addCleanup(self.fill_basic_config, {'config_uploading': int(upload_enabled)})
        self.fill_basic_config({'config_uploading': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success'), timeout=BOOT_TIME))
        self.assertTrue(self.navigate_to_user('admin'))
        upload_role = self.check_element_on_page((By.ID, 'upload_role')).is_selected()
        self.addCleanup(self.edit_user, 'admin', {'upload_role': int(upload_role)})
        self.edit_user('admin', {'upload_role': 1})

        self.assertEqual(0, len(self.adv_search({'custom_column_9': enum_value})))
        details = self.get_book_details(existing_book)
        self.assertNotIn(enum_name, [column['Text'] for column in details['cust_columns']])
        self.addCleanup(self.edit_book, existing_book, custom_content={enum_name: ''})

        self.goto_page('nav_new')
        self.check_element_on_page((By.ID, 'btn-upload')).send_keys(
            os.path.join(base_path, 'files', 'book.pdf'))
        WebDriverWait(self.driver, BOOT_TIME).until(EC.url_matches(r'/admin/book/\d+$'))
        new_book = int(self.driver.current_url.rsplit('/', 1)[1])
        self.assertNotEqual(existing_book, new_book)
        deleted = False
        try:
            self.edit_book(custom_content={enum_name: enum_value})
            self.edit_book(existing_book, custom_content={enum_name: enum_value})
            self.assertEqual(2, len(self.adv_search({'custom_column_9': enum_value})))

            self.delete_book(new_book)
            deleted = True
            self.assertEqual(1, len(self.adv_search({'custom_column_9': enum_value})))
            details = self.get_book_details(existing_book)
            values = {column['Text']: column['value'] for column in details['cust_columns']}
            self.assertEqual(enum_value, values[enum_name])
        finally:
            if not deleted:
                self.delete_book(new_book)

        self.edit_book(existing_book, custom_content={enum_name: ''})
        self.assertEqual(0, len(self.adv_search({'custom_column_9': enum_value})))

    # change text, add text, delete text
    def test_edit_custom_text(self):
        self.assertEqual(len(self.adv_search({u'custom_column_10': u'人 Ä'})), 0)
        self.assertEqual(len(self.search(u'人 Ä')), 0)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={u'Custom Text 人物 *\'()&': u'Lulu 人 Ä'})
        vals = self.get_book_details(5)
        self.assertEqual(u'Lulu 人 Ä', vals['cust_columns'][0]['value'])
        self.assertEqual(len(self.adv_search({u'custom_column_10': u'Koko'})), 0)
        self.assertEqual(len(self.adv_search({u'custom_column_10': u'lu'})), 1)
        self.assertEqual(len(self.adv_search({u'custom_column_10': u'人 Ä'})), 1)
        self.assertEqual(len(self.search(u'人 Ä')), 1)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={u'Custom Text 人物 *\'()&': ''})
        vals = self.get_book_details(5)
        self.assertEqual(0, len(vals['cust_columns']))

    # change comments, add comments, delete comments
    def test_edit_custom_comment(self):
        self.assertEqual(len(self.adv_search({u'custom_column_5': u'人1 Ä'})), 0)
        self.assertEqual(len(self.search(u'人1 Ä')), 0)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={u'Custom Comment 人物': u'Lulu 人1 Ä'})
        vals = self.get_book_details(5)
        self.assertEqual(u'Lulu 人1 Ä', vals['cust_columns'][0]['value'])
        self.assertEqual(len(self.adv_search({u'custom_column_5': u'Koko'})), 0)
        self.assertEqual(len(self.adv_search({u'custom_column_5': u'lu'})), 1)
        self.assertEqual(len(self.adv_search({u'custom_column_5': u'人1 Ä'})), 1)
        self.assertEqual(len(self.search(u'人1 Ä')), 1)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={u'Custom Comment 人物': ''})
        vals = self.get_book_details(5)
        self.assertEqual(0, len(vals['cust_columns']))

    # change categories, add categories, delete categories
    def test_edit_custom_categories(self):
        self.assertEqual(len(self.adv_search({u'custom_column_6': u'人 Ü'})), 0)
        self.assertEqual(len(self.search(u'人 Ü')), 0)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={r'Custom categories\|, 人物': u'KuKu 人 Ü'})
        vals = self.get_book_details(5)
        self.assertEqual(u'KuKu 人 Ü', vals['cust_columns'][0]['value'])
        self.assertEqual(len(self.adv_search({u'custom_column_6': u'Koko'})), 0)
        self.assertEqual(len(self.adv_search({u'custom_column_6': u'Ku'})), 1)
        self.assertEqual(len(self.adv_search({u'custom_column_6': u'人 Ü'})), 1)
        self.assertEqual(len(self.search(u'人 Ü')), 1)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={r'Custom categories\|, 人物': u'Gênot, gênot'})
        vals = self.get_book_details(5)
        self.assertEqual(1, len(vals['cust_columns']))
        self.assertEqual(u'Gênot', vals['cust_columns'][0]['value'])
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={r'Custom categories\|, 人物': ''})
        vals = self.get_book_details(5)
        self.assertEqual(0, len(vals['cust_columns']))

    # change comments, add comments, delete comments
    def test_edit_custom_float(self):
        self.assertEqual(len(self.adv_search({'custom_column_8_low': '-2.5'})), 0)
        self.assertEqual(len(self.adv_search({'custom_column_8_high': '-2.5'})), 0)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={u'Custom Float 人物': u'-2.5'})
        vals = self.get_book_details(5)
        self.assertEqual(u'-2.50', vals['cust_columns'][0]['value'])
        self.assertEqual(len(self.adv_search({u'custom_column_8_low': '-2.3'})), 0)
        self.assertEqual(len(self.adv_search({u'custom_column_8_low': '-2.5'})), 1)
        self.assertEqual(len(self.adv_search({'custom_column_8_low': '-2.7', 'custom_column_8_high': '-2.6' })), 0)
        self.assertEqual(len(self.adv_search({'custom_column_8_low': '-2.5', 'custom_column_8_high': '-2.5'})), 1)
        self.assertEqual(len(self.adv_search({'custom_column_8_high': '0'})), 1)
        self.assertEqual(len(self.adv_search({'custom_column_8_high': '-2.5'})), 1)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={u'Custom Float 人物': ''})
        vals = self.get_book_details(5)
        self.assertEqual(0, len(vals['cust_columns']))

    # change comments, add comments, delete comments
    def test_edit_custom_int(self):
        self.assertEqual(len(self.adv_search({u'custom_column_4_low': u'0'})), 0)
        self.assertEqual(len(self.adv_search({u'custom_column_4_high': u'0'})), 0)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={u'Custom Integer 人物': u'0'})
        vals = self.get_book_details(5)
        self.assertEqual(u'0', vals['cust_columns'][0]['value'])
        self.assertEqual(len(self.adv_search({'custom_column_4_low': '5'})), 0)
        self.assertEqual(len(self.adv_search({'custom_column_4_low': '0'})), 1)
        self.assertEqual(len(self.adv_search({'custom_column_4_low': '0', 'custom_column_4_high': '-1' })), 0)
        self.assertEqual(len(self.adv_search({'custom_column_4_low': '0', 'custom_column_4_high': '1'})), 1)
        self.assertEqual(len(self.adv_search({'custom_column_4_high': '0'})), 1)
        self.assertEqual(len(self.adv_search({'custom_column_4_high': '5'})), 1)
        self.assertEqual(len(self.adv_search({'custom_column_4_high': '-1'})), 0)
        self.assertEqual(len(self.adv_search({'custom_column_4_low': '0', 'custom_column_4_high': '0'})), 1)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={u'Custom Integer 人物': ''})
        vals = self.get_book_details(5)
        self.assertEqual(0, len(vals['cust_columns']))

    # change dates, add dates, delete dates
    def test_edit_custom_date(self):
        self.assertEqual(len(self.adv_search({u'custom_column_2_start': u'16/7/2015'})), 0)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={u'Custom Date Column 人物': '15/07/2015'})
        vals = self.get_book_details(5)
        self.assertEqual('Jul 15, 2015', vals['cust_columns'][0]['value'])
        self.assertEqual(len(self.adv_search({u'custom_column_2_start': u'15/7/2015'})), 1)
        self.assertEqual(len(self.adv_search({u'custom_column_2_start': u'16/7/2015'})), 0)
        self.assertEqual(len(self.adv_search({u'custom_column_2_end': u'16/7/2015'})), 1)
        self.assertEqual(len(self.adv_search({u'custom_column_2_end': u'15/7/2015'})), 1)
        self.assertEqual(len(self.adv_search({u'custom_column_2_end': u'14/7/2015'})), 0)
        self.assertEqual(len(self.adv_search({u'custom_column_2_end': u'15/7/2015',
                                              u'custom_column_2_start': u'15/7/2015'})), 1)
        self.assertEqual(len(self.adv_search({u'custom_column_2_end': u'16/7/2015',
                                              u'custom_column_2_start': u'14/7/2015'})), 1)
        self.assertEqual(len(self.adv_search({u'custom_column_2_end': u'14/7/2015',
                                              u'custom_column_2_start': u'16/7/2015'})), 0)
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(custom_content={u'Custom Date Column 人物': ''})
        vals = self.get_book_details(5)
        self.assertEqual(0, len(vals['cust_columns']))

    def test_edit_publishing_date(self):
        self.get_book_details(10)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'pubdate': '15/07/2015'})
        vals = self.get_book_details(10)
        self.assertEqual('Jul 15, 2015', vals['pubdate'])
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={'pubdate': ''})
        vals = self.get_book_details(10)
        self.assertFalse('pubdate' in vals)

    def test_typeahead_functions(self):
        req = requests.session()
        payload = {'username': 'admin', 'password': 'admin123', 'submit':"", 'next':"/", "remember_me":"on"}
        req.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        resp = req.get('http://127.0.0.1:{}/get_languages_json'.format(self.worker_port))
        self.assertEqual(200, resp.status_code)
        resp = req.get('http://127.0.0.1:{}/get_matching_tags'.format(self.worker_port))
        self.assertEqual(200, resp.status_code)
        resp = req.get('http://127.0.0.1:{}/get_series_json'.format(self.worker_port))
        self.assertEqual(200, resp.status_code)
        resp = req.get('http://127.0.0.1:{}/get_tags_json'.format(self.worker_port))
        self.assertEqual(200, resp.status_code)
        resp = req.get('http://127.0.0.1:{}/get_publishers_json'.format(self.worker_port))
        self.assertEqual(200, resp.status_code)
        resp = req.get('http://127.0.0.1:{}/get_authors_json'.format(self.worker_port))
        self.assertEqual(200, resp.status_code)
        req.close()

    # change comments, add comments, delete comments
    def test_typeahead_language(self):
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        lang = self.check_element_on_page((By.ID, "languages"))
        lang.send_keys(Keys.CONTROL, "a")
        lang.send_keys(Keys.DELETE)
        lang.send_keys('G')
        time.sleep(1)
        typeahead = self.check_element_on_page((By.CLASS_NAME, "tt-dataset-languages"))
        typeahead_set = set(typeahead.text.split("\n"))
        result = {"German", "Greek; Modern (1453-)", "Ga", "Gayo", "Gbaya (Central African Republic)"}
        self.assertEqual(typeahead_set, result)
        lang.send_keys('a')
        time.sleep(1)
        typeahead_set = set(typeahead.text.split("\n"))
        result = {"Ga", "Gayo", "Gaelic; Scottish", "Galician", "Ganda"}
        self.assertEqual(typeahead_set, result)
        lang.send_keys('y')
        time.sleep(1)
        typeahead_set = set(typeahead.text.split("\n"))
        result = {"Gayo", "Hiligaynon"}
        self.assertEqual(typeahead_set, result)
        lang.send_keys('o')
        time.sleep(1)
        lang.send_keys(Keys.DOWN)
        lang.send_keys(Keys.RETURN)
        self.check_element_on_page((By.ID, "submit")).click()
        details = self.get_book_details(5)
        self.assertEqual(details['languages'][0], 'Gayo')
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={u'languages':u'English'})

    def test_typeahead_series(self):
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        lang = self.check_element_on_page((By.ID, "series"))
        lang.send_keys(Keys.CONTROL, "a")
        lang.send_keys(Keys.DELETE)
        lang.send_keys('D')
        time.sleep(1)
        typeahead = self.check_element_on_page((By.CLASS_NAME, "tt-dataset-series"))
        self.assertEqual('Djüngel', typeahead.text)
        lang.send_keys('j')
        time.sleep(1)
        typeahead = self.check_element_on_page((By.CLASS_NAME, "tt-dataset-series"))
        self.assertEqual('Djüngel', typeahead.text)
        lang.send_keys(Keys.DOWN)
        lang.send_keys(Keys.RETURN)
        self.check_element_on_page((By.ID, "submit")).click()
        details = self.get_book_details(5)
        self.assertEqual(details['series'], 'Djüngel')
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={u'series': u''})

    def test_typeahead_author(self):
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        lang = self.check_element_on_page((By.ID, "authors"))
        lang.send_keys('&')
        time.sleep(2.5)
        typeahead = self.check_element_on_page((By.CLASS_NAME, "tt-dataset-authors"))
        typeahead_set = set(typeahead.text.split("\n"))
        result = {"John Döe & John Döe", "John Döe & Peter Parker", "John Döe & Asterix Lionherd",
                  "John Döe & Frodo Beutlin", "John Döe & Norbert Halagal"}
        self.assertEqual(typeahead_set, result)
        lang.send_keys('ro')
        time.sleep(1)
        typeahead = self.check_element_on_page((By.CLASS_NAME, "tt-dataset-authors"))
        self.assertEqual('John Döe & Frodo Beutlin', typeahead.text)
        lang.send_keys(Keys.DOWN)
        lang.send_keys(Keys.RETURN)
        self.check_element_on_page((By.ID, "submit")).click()
        details = self.get_book_details(5)
        self.assertEqual(details['author'][1], 'Frodo Beutlin')
        self.assertEqual(details['author'][0], 'John Döe')
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={u'authors':u'John Döe'})

    def test_typeahead_tag(self):
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        lang = self.check_element_on_page((By.ID, "tags"))
        lang.send_keys(Keys.CONTROL, "a")
        lang.send_keys(Keys.DELETE)
        lang.send_keys('g')
        time.sleep(1)
        typeahead = self.check_element_on_page((By.CLASS_NAME, "tt-dataset-tags"))
        self.assertEqual('Gênot', typeahead.text)
        lang.send_keys('e')
        time.sleep(1)
        typeahead = self.check_element_on_page((By.CLASS_NAME, "tt-dataset-tags"))
        self.assertEqual('Gênot', typeahead.text)
        lang.send_keys(Keys.DOWN)
        lang.send_keys(Keys.RETURN)
        self.check_element_on_page((By.ID, "submit")).click()
        details = self.get_book_details(5)
        self.assertEqual(details['tag'][0], 'Gênot')
        self.get_book_details(5)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={u'tags':u''})

    def test_typeahead_publisher(self):
        self.get_book_details(10)
        self.check_element_on_page((By.ID, "edit_book")).click()
        lang = self.check_element_on_page((By.ID, "publisher"))
        lang.send_keys(Keys.CONTROL, "a")
        lang.send_keys(Keys.DELETE)
        lang.send_keys('a')
        time.sleep(1)
        typeahead = self.check_element_on_page((By.CLASS_NAME, "tt-dataset-publishers"))
        self.assertEqual('Randomhäus', typeahead.text)
        lang.send_keys(Keys.DOWN)
        lang.send_keys(Keys.RETURN)
        self.check_element_on_page((By.ID, "submit")).click()
        details = self.get_book_details(10)
        self.assertEqual(details['publisher'][0], 'Randomhäus')
        self.get_book_details(10)
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.edit_book(content={u'publisher':u''})

    def test_upload_cover_hdd(self):
        self.fill_basic_config({'config_uploading': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success"), timeout=BOOT_TIME))
        self.edit_user('admin', {'upload_role': 1})
        self.get_book_details(5)
        original = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.check_element_on_page((By.ID, "edit_book")).click()
        jpegcover = os.path.join(base_path, 'files', 'cover.jpg')
        self.edit_book(content={'local_cover': jpegcover})
        time.sleep(5)
        self.get_book_details(5)
        jpeg = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.assertGreater(diff(BytesIO(original), BytesIO(jpeg), delete_diff_file=True), 0.02)

        self.check_element_on_page((By.ID, "edit_book")).click()
        bmpcover = os.path.join(base_path, 'files', 'cover.bmp')
        self.edit_book(content={'local_cover': bmpcover})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        time.sleep(5)
        self.get_book_details(5)
        bmp = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.assertGreater(diff(BytesIO(bmp), BytesIO(jpeg), delete_diff_file=True), 0.003)

        self.check_element_on_page((By.ID, "edit_book")).click()
        pngcover = os.path.join(base_path, 'files', 'cover.png')
        self.edit_book(content={'local_cover': pngcover})
        time.sleep(5)
        self.get_book_details(5)
        png = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.assertGreater(diff(BytesIO(bmp), BytesIO(png), delete_diff_file=True), 0.005)

        self.check_element_on_page((By.ID, "edit_book")).click()
        pngcover = os.path.join(base_path, 'files', 'cover.webp')
        self.edit_book(content={'local_cover': pngcover})
        time.sleep(5)
        details = self.get_book_details(5)
        webp = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.assertGreater(diff(BytesIO(webp), BytesIO(png), delete_diff_file=True), 0.005)
        self.fill_basic_config({'config_uploading': 0})
        time.sleep(5)
        self.delete_book(details['id'])

    # check metadata recognition
    def test_upload_book_pdf(self):
        self.fill_basic_config({'config_uploading':1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success"), timeout=BOOT_TIME))
        self.edit_user('admin', {'upload_role': 1})
        self.goto_page('nav_new')
        upload_file = os.path.join(base_path, 'files', 'book.pdf')
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(upload_file)
        time.sleep(3)
        self.check_element_on_page((By.ID, 'edit_cancel')).click()
        time.sleep(2)
        details = self.get_book_details()
        self.assertEqual('book', details['title'])
        self.assertEqual('Unknown', details['author'][0])
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit':"", 'next':"/", "remember_me":"on",
                   "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        resp = r.get('http://127.0.0.1:{}'.format(self.worker_port) + details['cover'])
        self.assertLess('20832', resp.headers['Content-Length'])
        self.fill_basic_config({'config_uploading': 0})
        r.close()
        self.delete_book(details['id'])

    # check metadata recognition
    def test_upload_book_fb2(self):
        self.fill_basic_config({'config_uploading':1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success"), timeout=BOOT_TIME))
        self.edit_user('admin', {'upload_role': 1})
        self.goto_page('nav_new')
        upload_file = os.path.join(base_path, 'files', 'book.fb2')
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(upload_file)
        # ToDo: check file contents
        time.sleep(3)
        self.check_element_on_page((By.ID, 'edit_cancel')).click()
        time.sleep(2)
        details = self.get_book_details()
        self.assertEqual('book55 - Lul执 de Marco', details['title'])
        self.assertEqual('Oli Köli', details['author'][0])
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit':"", 'next':"/", "remember_me":"on", "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        resp = r.get('http://127.0.0.1:{}'.format(self.worker_port) + details['cover'])
        self.assertEqual('19501', resp.headers['Content-Length'])
        self.fill_basic_config({'config_uploading': 0})
        r.close()
        self.delete_book(details['id'])

    def test_upload_book_lit(self):
        self.fill_basic_config({'config_uploading':1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success"), timeout=BOOT_TIME))
        self.edit_user('admin', {'upload_role': 1})
        self.goto_page('nav_new')
        upload_file = os.path.join(base_path, 'files', 'book.lit')
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(upload_file)
        # ToDo: check file contents
        time.sleep(3)
        self.check_element_on_page((By.ID, 'edit_cancel')).click()
        time.sleep(2)
        details = self.get_book_details()
        self.assertEqual('book', details['title'])
        self.assertEqual('Unknown', details['author'][0])
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit':"", 'next':"/", "remember_me":"on", "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        resp = r.get('http://127.0.0.1:{}'.format(self.worker_port) + details['cover'])
        self.assertEqual('19501', resp.headers['Content-Length'])
        self.fill_basic_config({'config_uploading': 0})
        r.close()
        self.delete_book(details['id'])

    def test_upload_book_mobi(self):
        self.fill_basic_config({'config_uploading':1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success"), timeout=BOOT_TIME))
        self.edit_user('admin', {'upload_role': 1})
        self.goto_page('nav_new')
        upload_file = os.path.join(base_path, 'files', 'book.mobi')
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(upload_file)
        time.sleep(3)
        self.check_element_on_page((By.ID, 'edit_cancel')).click()
        time.sleep(2)
        details = self.get_book_details()
        self.assertEqual('book10 - Lulu de Marco', details['title'])
        self.assertEqual('Mol Kuko', details['author'][0])
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit':"", 'next':"/", "remember_me":"on", "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        resp = r.get('http://127.0.0.1:{}'.format(self.worker_port) + details['cover'])
        self.assertEqual('8936', resp.headers['Content-Length'])
        self.fill_basic_config({'config_uploading': 0})
        r.close()
        self.delete_book(details['id'])


    def test_upload_book_epub(self):
        self.fill_basic_config({'config_uploading':1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success"), timeout=BOOT_TIME))
        self.edit_user('admin', {'upload_role': 1})
        self.goto_page('nav_new')
        upload_file = os.path.join(base_path, 'files', 'book.epub')
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(upload_file)
        time.sleep(3)
        self.check_element_on_page((By.ID, 'edit_cancel')).click()
        time.sleep(2)
        details = self.get_book_details()
        self.assertEqual('book9', details['title'])
        self.assertEqual('Noname 23', details['author'][0])
        new_file = os.path.join(base_path, 'files', 'big.EPUB')
        copyfile(upload_file, new_file)
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(new_file)
        time.sleep(3)
        self.assertFalse(self.check_element_on_page((By.ID, 'flash_danger'), (By.ID, 'flash_warning')))
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_warning')))
        self.check_element_on_page((By.ID, 'edit_cancel')).click()
        time.sleep(2)
        details = self.get_book_details()
        self.assertEqual('book9', details['title'])
        self.assertEqual('Noname 23', details['author'][0])
        os.unlink(new_file)

        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit':"", 'next':"/", "remember_me":"on", "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        resp = r.get('http://127.0.0.1:{}'.format(self.worker_port) + details['cover'])
        self.assertEqual('8936', resp.headers['Content-Length'])
        self.fill_basic_config({'config_uploading': 0})
        r.close()
        self.delete_book(details['id'])

    def test_upload_book_cbz(self):
        self.fill_basic_config({'config_uploading':1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success"), timeout=BOOT_TIME))
        self.edit_user('admin', {'upload_role': 1})
        self.goto_page('nav_new')
        upload_file = os.path.join(base_path, 'files', 'book.cbz')
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(upload_file)

        time.sleep(3)
        self.check_element_on_page((By.ID, 'edit_cancel')).click()
        time.sleep(2)
        details = self.get_book_details()
        self.assertEqual('book', details['title'])
        self.assertEqual('Unknown', details['author'][0])
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit':"", 'next':"/", "remember_me":"on", "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        resp = r.get('http://127.0.0.1:{}'.format(self.worker_port) + details['cover'])
        self.assertEqual('8936', resp.headers['Content-Length'])
        self.fill_basic_config({'config_uploading': 0})
        r.close()
        self.delete_book(details['id'])

    def test_upload_book_cbt(self):
        self.fill_basic_config({'config_uploading':1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success"), timeout=BOOT_TIME))
        self.edit_user('admin', {'upload_role': 1})
        self.goto_page('nav_new')
        upload_file = os.path.join(base_path, 'files', 'book.cbt')
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(upload_file)
        time.sleep(3)
        self.check_element_on_page((By.ID, 'edit_cancel')).click()
        time.sleep(2)
        details = self.get_book_details()
        self.assertEqual('book', details['title'])
        self.assertEqual('Unknown', details['author'][0])
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit':"", 'next':"/", "remember_me":"on", "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        resp = r.get('http://127.0.0.1:{}'.format(self.worker_port) + details['cover'])
        self.assertEqual('8936', resp.headers['Content-Length'])
        self.fill_basic_config({'config_uploading': 0})
        r.close()
        self.delete_book(details['id'])

    def test_upload_cbz_coverformats(self):
        self.get_book_details(1)
        original_cover = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.fill_basic_config({'config_uploading': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success"), timeout=BOOT_TIME))
        upload_file = os.path.join(base_path, 'files', 'book1.cbz')
        # upload webp book
        zipdata = [os.path.join(base_path, 'files', 'cover.webp')]
        names = ['cover1.weBp']
        createcbz(upload_file, zipdata, names)
        self.goto_page('nav_new')
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(upload_file)
        time.sleep(2)
        cover = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.assertGreaterEqual(diff(BytesIO(cover), BytesIO(original_cover), delete_diff_file=True), 0.05)
        self.delete_book(-1)
        time.sleep(2)

        # upload png book
        zipdata = [os.path.join(base_path, 'files', 'cover.png')]
        names = ['cover10.png']
        createcbz(upload_file, zipdata, names)
        self.goto_page('nav_new')
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(upload_file)
        time.sleep(2)
        cover = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.assertGreaterEqual(diff(BytesIO(cover), BytesIO(original_cover), delete_diff_file=True), 0.05)
        self.delete_book(-1)
        time.sleep(2)

        # upload bmp book
        zipdata = [os.path.join(base_path, 'files', 'cover.bmp')]
        names = ['cover-0.bmp']
        createcbz(upload_file, zipdata, names)
        self.goto_page('nav_new')
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(upload_file)
        time.sleep(3)
        cover = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.assertGreaterEqual(diff(BytesIO(cover), BytesIO(original_cover), delete_diff_file=True), 0.049)
        self.delete_book(-1)
        time.sleep(2)

        self.fill_basic_config({'config_uploading': 0})
        time.sleep(2)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        os.remove(upload_file)

    def test_upload_book_cbr(self):
        self.fill_basic_config({'config_uploading':1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success"), timeout=BOOT_TIME))
        self.edit_user('admin', {'upload_role': 1})
        self.goto_page('nav_new')
        upload_file = os.path.join(base_path, 'files', 'book.cbr')
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(upload_file)
        time.sleep(3)
        self.check_element_on_page((By.ID, 'edit_cancel')).click()
        time.sleep(2)
        details = self.get_book_details()
        self.assertEqual('book', details['title'])
        self.assertEqual('Unknown', details['author'][0])
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit':"", 'next':"/", "remember_me":"on", "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        resp = r.get('http://127.0.0.1:{}'.format(self.worker_port) + details['cover'])
        self.assertEqual('19501', resp.headers['Content-Length'])
        self.fill_basic_config({'config_uploading': 0})
        r.close()
        self.delete_book(details['id'])

    def test_upload_book_cb7(self):
        self.fill_basic_config({'config_uploading':1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success"), timeout=BOOT_TIME))
        self.edit_user('admin', {'upload_role': 1})
        self.goto_page('nav_new')
        upload_file = os.path.join(base_path, 'files', 'book.cb7')
        upload = self.check_element_on_page((By.ID, 'btn-upload'))
        upload.send_keys(upload_file)
        time.sleep(3)
        self.check_element_on_page((By.ID, 'edit_cancel')).click()
        time.sleep(2)
        details = self.get_book_details()
        self.assertEqual('book', details['title'])
        self.assertEqual('Unknown', details['author'][0])
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit':"", 'next':"/", "remember_me":"on", "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        resp = r.get('http://127.0.0.1:{}'.format(self.worker_port) + details['cover'])
        self.assertEqual('8936', resp.headers['Content-Length'])
        self.fill_basic_config({'config_uploading': 0})
        r.close()
        self.delete_book(details['id'])

    # download of books
    def test_download_book(self):
        list_element = self.goto_page('nav_download')
        self.assertEqual(len(list_element), 0)
        self.get_book_details(5)
        element = self.check_element_on_page((By.XPATH, "//*[starts-with(@id,'btnGroupDrop')]"))
        download_link = element.get_attribute("href")
        self.assertTrue(download_link.endswith('/5.epub'),
                        'Download Link has invalid format for kobo browser, has to end with filename')
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit':"", 'next':"/", "remember_me":"on",
                   "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        resp = r.get(download_link, timeout=5)
        self.assertEqual(resp.headers['Content-Type'], 'application/epub+zip')
        self.assertEqual(resp.status_code, 200)
        self.edit_user('admin', {'download_role': 0})
        resp = r.get(download_link, timeout=5)
        self.assertEqual(resp.status_code, 403)
        book = self.get_book_details(5)
        self.assertNotIn('download', book)
        self.edit_user('admin', {'download_role': 1})
        r.close()
        list_element = self.goto_page('nav_download')
        self.assertEqual(len(list_element),1)
        list_element[0].click()
        number_books = self.get_books_displayed()
        self.assertEqual(1, len(number_books[1]))

    def test_download_book_without_user_agent(self):
        self.get_book_details(5)
        element = self.check_element_on_page((By.XPATH, "//*[starts-with(@id,'btnGroupDrop')]"))
        download_link = element.get_attribute("href")
        r = requests.session()
        # Regression: download_link must tolerate requests without a User-Agent header.
        r.headers.pop('User-Agent', None)
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit':"", 'next':"/", "remember_me":"on",
                   "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        resp = r.get(download_link, timeout=5)
        self.assertEqual(resp.headers['Content-Type'], 'application/epub+zip')
        self.assertEqual(resp.status_code, 200)
        r.close()

    """
    Test the functionality of the book title author exchange operation
    This test performs the following actions:
    1. Retrieve and verify the initial book details.
    2. Perform the first book exchange operation:
        - Click on the "Edit Book" button.
        - Click on the "Exchange" button.
        - Submit the exchange.
        - Verify that a success message is displayed.
    3. Validate that the book details are updated correctly after the first exchange.
    4. Perform the second book exchange operation:
    5. Validate that the book details revert to the original state after the second exchange.
    """
    def test_xchange(self):
        details = self.get_book_details(13)
        self.assertEqual("book11", details['title'])
        self.assertEqual(["Norbert Halagal"], details['author'])
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.check_element_on_page((By.ID, "xchange")).click()
        self.check_element_on_page((By.ID, "submit")).click()
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        details = self.get_book_details()
        self.assertEqual("Norbert Halagal", details['title'])
        self.assertEqual(["book11"], details['author'])
        self.check_element_on_page((By.ID, "edit_book")).click()
        self.check_element_on_page((By.ID, "xchange")).click()
        self.check_element_on_page((By.ID, "submit")).click()
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        details = self.get_book_details()
        self.assertEqual("book11", details['title'])
        self.assertEqual(["Norbert Halagal"], details['author'])

    def test_z_upload_format_regression_3445(self):
        self.fill_basic_config({'config_uploading': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success"), timeout=BOOT_TIME))
        base_url = 'http://127.0.0.1:{}'.format(self.worker_port)
        db_path = os.path.join(self.temp_dir, "metadata.db")

        def db_connection():
            con = sqlite3.connect(db_path)
            con.create_function("title_sort", 1, lambda title: title.strip() if isinstance(title, str) else title)
            return con

        def db_fetchall(query, args=()):
            with db_connection() as con:
                cur = con.cursor()
                cur.execute(query, args)
                return cur.fetchall()

        def db_execute(query, args=()):
            with db_connection() as con:
                cur = con.cursor()
                cur.execute(query, args)
                con.commit()

        def get_book_path(book_id):
            return db_fetchall("SELECT path FROM books WHERE id = ?", (book_id,))[0][0]

        def get_book_folder(book_id):
            return os.path.join(self.temp_dir, get_book_path(book_id))

        def list_book_files(book_id):
            return sorted(os.listdir(get_book_folder(book_id)))

        def get_book_formats(book_id):
            rows = db_fetchall("SELECT format, name, uncompressed_size FROM data WHERE book = ? ORDER BY id", (book_id,))
            return {row[0].upper(): {'name': row[1], 'size': row[2]} for row in rows}

        def get_last_modified(book_id):
            return db_fetchall("SELECT last_modified FROM books WHERE id = ?", (book_id,))[0][0]

        def remove_format(book_id, fmt):
            fmt = fmt.upper()
            rows = db_fetchall("SELECT id, name FROM data WHERE book = ? AND UPPER(format) = ?", (book_id, fmt))
            for row in rows:
                file_path = os.path.join(get_book_folder(book_id), "{}.{}".format(row[1], fmt.lower()))
                if os.path.exists(file_path):
                    os.remove(file_path)
                db_execute("DELETE FROM data WHERE id = ?", (row[0],))

        def set_book_state(book_id, comment, identifiers, has_cover):
            db_execute("UPDATE books SET has_cover = ? WHERE id = ?", (1 if has_cover else 0, book_id))
            db_execute("DELETE FROM comments WHERE book = ?", (book_id,))
            if comment:
                db_execute("INSERT INTO comments (book, text) VALUES (?, ?)", (book_id, comment))
            db_execute("DELETE FROM identifiers WHERE book = ?", (book_id,))
            for identifier_type, identifier_value in identifiers:
                db_execute("INSERT INTO identifiers (book, type, val) VALUES (?, ?, ?)",
                           (book_id, identifier_type, identifier_value))
            cover_path = os.path.join(get_book_folder(book_id), "cover.jpg")
            if has_cover:
                if not os.path.exists(cover_path):
                    copyfile(os.path.join(base_path, 'files', 'cover.jpg'), cover_path)
            elif os.path.exists(cover_path):
                os.remove(cover_path)

        def identifier_snapshot(details):
            result = []
            for element in details.get('identifier', []):
                key = list(element.keys())[0]
                result.append((key, element[key]))
            return sorted(result)

        def upload_format_http(session, book_id, file_paths):
            book_page = session.get('{}/admin/book/{}'.format(base_url, book_id))
            self.assertEqual(200, book_page.status_code)
            token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', book_page.text)
            self.assertIsNotNone(token)
            handles = [open(path, 'rb') for path in file_paths]
            files = [('btn-upload-format', (os.path.basename(path), handle)) for path, handle in zip(file_paths, handles)]
            try:
                response = session.post('{}/upload'.format(base_url),
                                        data={'book_id': str(book_id), 'csrf_token': token.group(1)},
                                        files=files)
            finally:
                for handle in handles:
                    handle.close()
            self.assertEqual(200, response.status_code)
            try:
                location = response.json().get("location")
            except ValueError:
                location = None
            if location:
                location_url = location if location.startswith("http") else "{}{}".format(base_url, location)
                page = session.get(location_url)
                self.assertEqual(200, page.status_code)
                return page.text
            return response.text

        upload_epub_with_description = os.path.join(base_path, 'files', 'regression_upload_with_description.epub')
        upload_epub_without_description = os.path.join(base_path, 'files', 'regression_upload_without_description.epub')
        upload_epub_small = os.path.join(base_path, 'files', 'regression_upload_small.epub')
        upload_epub_large = os.path.join(base_path, 'files', 'regression_upload_large.epub')
        upload_kepub = os.path.join(base_path, 'files', 'regression_upload.kepub')
        upload_txt = os.path.join(base_path, 'files', 'regression_upload.txt')

        try:
            change_epub_meta(upload_epub_with_description, meta={'title': "Format Regression 1",
                                                                 'creator': "Regression Tester",
                                                                 'description': "Description from uploaded file"})
            change_epub_meta(upload_epub_without_description, meta={'title': "Format Regression 2",
                                                                    'creator': "Regression Tester",
                                                                    'description': ""})
            change_epub_meta(upload_epub_small, meta={'title': "Format Regression 3",
                                                      'creator': "Regression Tester",
                                                      'description': "small"})
            change_epub_meta(upload_epub_large, meta={'title': "Format Regression 4",
                                                      'creator': "Regression Tester",
                                                      'description': "large " * 400})
            copyfile(upload_epub_with_description, upload_kepub)
            with open(upload_txt, "w", encoding="utf-8") as txt_file:
                txt_file.write("Plain text format upload regression test.")

            for book_id in (1, 7, 11, 12, 13):
                remove_format(book_id, "EPUB")
            remove_format(7, "KEPUB")

            set_book_state(12, "Original description", [('isbn', '9780101010101'), ('doi', '10.1000/original')], False)
            set_book_state(1, "", [], False)
            set_book_state(7, "", [], False)
            set_book_state(9, "Keep this description", [('isbn', '9780101010101'), ('doi', '10.1000/keep')], True)
            set_book_state(11, "", [], True)
            set_book_state(13, "", [], True)

            session = requests.session()
            login_page = session.get('{}/login'.format(base_url))
            token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
            payload = {'username': 'admin', 'password': 'admin123', 'submit': "", 'next': "/", "remember_me": "on",
                       "csrf_token": token.group(1)}
            session.post('{}/login'.format(base_url), data=payload)

            before_formats_12 = get_book_formats(12)
            self.assertIn("PDF", before_formats_12)
            upload_format_http(session, 12, [upload_epub_with_description])
            details = self.get_book_details(12)
            self.assertEqual("Original description", details['comment'])
            self.assertIn("ISBN", str(details['identifier']))
            self.assertIn("DOI", str(details['identifier']))
            self.assertNotIn("/static/generic_cover.jpg", details['cover'])
            after_formats_12 = get_book_formats(12)
            self.assertEqual(before_formats_12["PDF"]['name'], after_formats_12["EPUB"]['name'])
            self.assertTrue(os.path.exists(os.path.join(get_book_folder(12), "{}.epub".format(after_formats_12["EPUB"]['name']))))
            self.assertFalse(any(file_name.endswith(".epub.jpg") for file_name in list_book_files(12)))

            upload_format_http(session, 1, [upload_epub_without_description])
            details = self.get_book_details(1)
            self.assertEqual("", details['comment'])
            self.assertNotIn("/static/generic_cover.jpg", details['cover'])
            self.assertFalse(any(file_name.endswith(".epub.jpg") for file_name in list_book_files(1)))

            identifiers_before_txt = identifier_snapshot(self.get_book_details(12))
            upload_format_http(session, 12, [upload_txt])
            details_after_txt = self.get_book_details(12)
            self.assertEqual("Original description", details_after_txt['comment'])
            self.assertEqual(identifiers_before_txt, identifier_snapshot(details_after_txt))

            formats_before_duplicate = get_book_formats(9)
            files_before_duplicate = list_book_files(9)
            last_modified_before_duplicate = get_last_modified(9)
            response_text = upload_format_http(session, 9, [upload_epub_with_description])
            self.assertIn("already exists for this book", response_text)
            self.assertEqual(formats_before_duplicate, get_book_formats(9))
            self.assertEqual(files_before_duplicate, list_book_files(9))
            self.assertEqual(last_modified_before_duplicate, get_last_modified(9))
            details = self.get_book_details(9)
            self.assertEqual("Keep this description", details['comment'])
            self.assertIn("ISBN", str(details['identifier']))
            self.assertIn("DOI", str(details['identifier']))

            upload_format_http(session, 11, [upload_epub_small])
            first_epub = get_book_formats(11)["EPUB"]
            first_epub_file = os.path.join(get_book_folder(11), "{}.epub".format(first_epub['name']))
            with open(first_epub_file, "rb") as epub_file:
                first_epub_bytes = epub_file.read()
            last_modified_after_first_epub = get_last_modified(11)
            response_text = upload_format_http(session, 11, [upload_epub_large])
            self.assertIn("already exists for this book", response_text)
            self.assertEqual(last_modified_after_first_epub, get_last_modified(11))
            self.assertEqual(first_epub['size'], get_book_formats(11)["EPUB"]['size'])
            with open(first_epub_file, "rb") as epub_file:
                self.assertEqual(first_epub_bytes, epub_file.read())

            response_text = upload_format_http(session, 13, [upload_epub_small, upload_epub_large])
            self.assertIn("already exists for this book", response_text)
            formats_13 = get_book_formats(13)
            self.assertIn("EPUB", formats_13)
            self.assertEqual(1, len([fmt for fmt in formats_13 if fmt == "EPUB"]))
            self.assertFalse(any(file_name.endswith(".epub.jpg") for file_name in list_book_files(13)))

            upload_format_http(session, 7, [upload_epub_with_description, upload_kepub])
            self.assertIn("EPUB", get_book_formats(7))
            details = self.get_book_details(7)
            self.assertNotIn("/static/generic_cover.jpg", details['cover'])
            self.assertFalse(any(file_name.endswith(".epub.jpg") or file_name.endswith(".kepub.jpg")
                                 for file_name in list_book_files(7)))
        finally:
            if 'session' in locals():
                session.close()
            for file_name in [upload_epub_with_description, upload_epub_without_description, upload_epub_small,
                              upload_epub_large, upload_kepub, upload_txt]:
                if os.path.exists(file_name):
                    os.remove(file_name)
