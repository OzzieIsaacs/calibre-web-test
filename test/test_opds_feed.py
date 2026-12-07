# -*- coding: utf-8 -*-

from base_test import ParallelTestCase
import json
import requests
import time
import re
from urllib.parse import quote_plus

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from helper_ui import RESTRICT_TAG_ME
from helper_func import startup, wait_for_reboot


class TestOPDSFeed(ParallelTestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        startup(cls, cls.py_version, {'config_calibre_dir': cls.temp_dir, 'config_embed_metadata': 0},
                login=False,
                port=cls.worker_port,
                app_dir=cls.app_dir,
                env={"APP_MODE": "test", "CALIBRE_PORT": cls.worker_port},
                lib_dest=cls.temp_dir)

    def tearDown(self):
        super().tearDown()
        try:
            if self.check_user_logged_in('admin'):
                self.logout()
                time.sleep(2)
        except Exception:
            self.driver.get("http://127.0.0.1:" + self.worker_port)
            if self.check_user_logged_in('admin'):
                self.logout()
                time.sleep(2)


    def test_opds(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds')
        self.assertEqual(401, r.status_code)
        r = requests.get(host + '/opds', auth=('admin', '123'))
        self.assertEqual(401, r.status_code)
        r = requests.get(host + '/opds', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        self.assertEqual("/static/favicon.ico", elements['favicon'])
        r = requests.get(host + elements['Authors']['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        entries = self.get_opds_feed(r.text)
        self.assertEqual("/static/favicon.ico", entries['favicon'])
        r = requests.get(host + elements['Top Rated Books']['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Categories']['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Hot Books']['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Recently added Books']['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Shelves']['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Publishers']['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Random Books']['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Series']['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Unread Books']['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Read Books']['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Languages']['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['File formats']['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Ratings']['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)

    def test_opds_guest_user(self):
        host = 'http://127.0.0.1:' + self.worker_port
        self.login("admin", "admin123")
        self.fill_basic_config({'config_anonbrowse': 1})
        wait_for_reboot(f"http://127.0.0.1:{self.worker_port}")
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.edit_user('Guest', {'download_role': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.edit_user('admin', {'download_role': 0})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.edit_user('Guest', {'show_128': 1, 'show_2': 1, 'show_64': 1, 'show_8192': 1,
                                 'show_16384': 1,
                                 'show_16': 1, 'show_4': 1, 'show_4096': 1, 'show_8': 1, 'show_32': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.logout()
        r = requests.get('http://127.0.0.1:{}/opds'.format(self.worker_port))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['Authors']['link'])
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Top Rated Books']['link'])
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Categories']['link'])
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Hot Books']['link'])
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Recently added Books']['link'])
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Shelves']['link'])
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Publishers']['link'])
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Random Books']['link'])
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Series']['link'])
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Languages']['link'])
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['File formats']['link'])
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Ratings']['link'])
        self.assertEqual(200, r.status_code)
        self.assertFalse('Read Books' in elements)
        self.assertFalse('Unread Books' in elements)
        # check download from guest account is possible
        r = requests.get(host + elements['Recently added Books']['link'])
        entries = self.get_opds_feed(r.text)
        r = requests.get(host + entries['elements'][0]['download'])
        self.assertEqual(200, r.status_code)
        self.assertEqual(len(r.content), 28590)
        self.assertEqual(r.headers['Content-Type'], 'application/pdf')
        # create cookies by logging in to admin account and try to download book again
        req_session = requests.session()
        login_page = req_session.get(host + '/login')
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit': "", 'next': "/", "remember_me": "on", "csrf_token": token.group(1)}
        req_session.post(host + '/login', data=payload)
        r = req_session.get(host + entries['elements'][0]['download'])
        # logged in via cookies from admin account, -> admin is not allowed to download, guest is allowed, cookies are
        # irrelevant
        self.assertEqual(200, r.status_code)
        # logout admin account, cookies now invalid,
        # now login is done via basic header, means no login, guest account can download
        req_session.get(host + '/logout')
        r = req_session.get(host + entries['elements'][0]['download'])
        self.assertEqual(200, r.status_code)
        # Close session, delete cookies
        req_session.close()
        # Remove download role from guest account
        self.login("admin", "admin123")
        self.edit_user('Guest', {'download_role': 0})
        time.sleep(3)
        self.logout()
        # try download from guest account, fails
        r = requests.get(host +  entries['elements'][0]['download'])
        self.assertEqual(401, r.status_code)
        # create cookies by logging in to admin account and try to download book again
        req_session = requests.session()
        login_page = req_session.get(host + '/login')
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit': "", 'next': "/", "remember_me": "on", "csrf_token": token.group(1)}
        req_session.post(host + '/login', data=payload)
        # user is logged in via cookies, admin is not allowed to download -> guest also not, guest is used
        r = req_session.get(host + entries['elements'][0]['download'])
        self.assertEqual(401, r.status_code)
        # logout admin account, cookies now invalid,
        # now login is done via not existing basic header, means no login, guest account also not allowed to download
        req_session.get(host + '/logout')
        r = req_session.get(host + entries['elements'][0]['download'])
        self.assertEqual(401, r.status_code)
        # Close session, delete cookies
        req_session.close()
        # reset everything back to default
        self.login("admin", "admin123")
        self.edit_user('Guest', {'download_role': 1})
        self.edit_user('admin', {'download_role': 1})
        time.sleep(3)
        self.logout()
        # try download with invalid credentials, using anonymous browsing
        # as credential are invalid, access is blocked
        r = requests.get(host + '/opds/', auth=('admin', 'admin131'))
        self.assertEqual(401, r.status_code)
        # try download with invalid credentials, using anonymous browsing
        # as credential are invalid, access is blocked
        r = requests.get(host + '/opds/', auth=('hudo', 'admin123'))
        self.assertEqual(401, r.status_code)
        self.login("admin", "admin123")
        self.edit_user('Guest', {'show_128': 0, 'show_2': 0, 'show_64': 0, 'show_8192': 0,
                                 'show_16384': 0,
                                 'show_16': 0, 'show_4': 0, 'show_4096': 0, 'show_8': 0, 'show_32': 0})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.fill_basic_config({'config_anonbrowse': 0})
        wait_for_reboot(f"http://127.0.0.1:{self.worker_port}")
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.logout()
        # try download from guest account, fails
        r = requests.get(host + entries['elements'][0]['download'])
        self.assertEqual(401, r.status_code)
        # try download with invalid credentials
        r = requests.get(host + '/opds/', auth=('admin', 'admin131'))
        self.assertEqual(401, r.status_code)
        # try download with invalid credentials
        r = requests.get(host + '/opds/', auth=('hudo', 'admin123'))
        self.assertEqual(401, r.status_code)

    def test_opds_random(self):
        host = 'http://127.0.0.1:' + self.worker_port
        self.login("admin", "admin123")
        self.fill_view_config({'config_books_per_page': 10})
        self.logout()
        time.sleep(3)
        r = requests.get(host + '/opds/', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['Random Books']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 10)
        self.assertEqual(len(entries['links']), 5)   # no next, prev section
        self.login("admin", "admin123")
        self.fill_view_config({'config_books_per_page': 30})
        self.logout()
        time.sleep(3)

    def test_opds_hot(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds/', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['Hot Books']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 1)
        self.assertEqual(len(entries['links']), 5)   # no next, prev section

    def test_opds_language(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds/', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['Languages']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 2)
        self.assertEqual(len(entries['links']), 5)
        self.assertEqual(entries['elements'][0]['title'], 'English')
        r = requests.get(host + entries['elements'][0]['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 4)
        r = requests.get(host + elements['Languages']['link']+'/3', auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 0)
        self.login("admin", "admin123")
        self.edit_user('admin', {'default_language': 'English'})
        r = requests.get(host + elements['Languages']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 1)
        self.assertEqual(entries['elements'][0]['title'], 'English')
        r = requests.get(host + entries['elements'][0]['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 4)
        self.edit_user('admin', {'default_language': 'Show All'})
        self.logout()
        time.sleep(3)

    def test_opds_books(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds/', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['Alphabetical Books']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 5)
        self.assertEqual(len(entries['links']), 5)
        # Select letter "B"
        r = requests.get(host + entries['elements'][1]['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 8)
        self.assertEqual(len(entries['links']), 5)
        self.assertEqual(entries['elements'][5]['title'], 'book9')
        self.assertEqual(len(entries['elements'][5]['author']), 2)
        self.assertEqual(entries['elements'][5]['author'][1], "Unbekannt")
        self.assertEqual(entries['elements'][0]['content']['TAGS'], "Gênot")
        self.assertEqual(entries['elements'][2]['content']['SERIES'], "Loko []")
        self.assertEqual(entries['elements'][3]['content']['RATING'], "★★★★★")


    def test_opds_series(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds/', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['Series']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 3)
        self.assertEqual(len(entries['links']), 5)
        # Select all series
        r = requests.get(host + entries['elements'][0]['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 2)
        self.assertEqual(len(entries['links']), 5)
        self.assertEqual(entries['elements'][0]['title'], 'Djüngel')
        r = requests.get(host + entries['elements'][1]['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 1)
        r = requests.get(host + elements['Series']['link']+'/3', auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 0)

    def test_opds_publisher(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds/', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['Publishers']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 1)
        self.assertEqual(len(entries['links']), 5)
        self.assertEqual(entries['elements'][0]['title'], 'Randomhäus')
        r = requests.get(host + entries['elements'][0]['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 1)
        r = requests.get(host + elements['Publishers']['link']+'/3', auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 0)

    def test_opds_tags(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds/', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['Categories']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 2)
        self.assertEqual(len(entries['links']), 5)
        # Select All Tags
        r = requests.get(host + entries['elements'][0]['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 1)
        self.assertEqual(len(entries['links']), 5)
        self.assertEqual(entries['elements'][0]['title'], 'Gênot')
        r = requests.get(host + entries['elements'][0]['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 4)
        r = requests.get(host + elements['Categories']['link']+'/3', auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 0)

    def test_opds_formats(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds/', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['File formats']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 5)
        self.assertEqual(len(entries['links']), 5)
        self.assertEqual(entries['elements'][2]['title'], 'MOBI')
        r = requests.get(host + entries['elements'][1]['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 4)
        r = requests.get(host + elements['File formats']['link']+'/8', auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 0)

    def test_opds_author(self):
        host = 'http://127.0.0.1:' + self.worker_port
        self.login("admin", "admin123")
        self.fill_view_config({'config_books_per_page': 6})
        self.logout()
        time.sleep(3)
        r = requests.get(host + '/opds/', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        # Get letter view
        r = requests.get(host + elements['Authors']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 6)
        self.assertEqual(len(entries['links']), 6)
        self.assertEqual(entries['links'][3].attrib['href'], '/opds/author?offset=6')
        self.assertEqual(entries['links'][3].attrib['title'], 'Next')
        # Get all authors section
        r = requests.get(host + entries['elements'][0]['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 6)
        self.assertEqual(len(entries['links']), 6)
        self.assertEqual(entries['links'][3].attrib['href'], '/opds/author/letter/00?offset=6')
        self.assertEqual(entries['links'][3].attrib['title'], 'Next')
        r = requests.get(host + entries['links'][3].attrib['href'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 5)
        self.assertEqual(len(entries['links']), 7)
        self.assertEqual(entries['links'][4].attrib['href'], '/opds/author/letter/00?offset=0')
        self.assertEqual(entries['links'][4].attrib['rel'], 'previous')
        self.assertEqual(entries['links'][3].attrib['rel'], 'first')
        r = requests.get(host +entries['elements'][2]['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 2)
        self.assertEqual(entries['elements'][1]['author'][0], 'Peter Parker')
        r = requests.get(host + elements['Authors']['link']+'/77', auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 0)
        self.login("admin", "admin123")
        self.fill_view_config({'config_books_per_page': 30})
        self.logout()
        time.sleep(3)

    def test_opds_non_admin(self):
        host = 'http://127.0.0.1:' + self.worker_port
        self.login("admin", "admin123")
        self.create_user('opds', {'email': 'a5@b.com', 'password': '123AbC*!'})
        self.logout()
        r = requests.get(host + '/opds', auth=('opds', '122'))
        self.assertEqual(401, r.status_code)
        r = requests.get(host + '/opds', auth=('opds', '123AbC*!'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['Authors']['link'], auth=('opds', '123AbC*!'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Top Rated Books']['link'], auth=('opds', '123AbC*!'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Categories']['link'], auth=('opds', '123AbC*!'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Hot Books']['link'], auth=('opds', '123AbC*!'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Recently added Books']['link'], auth=('opds', '123AbC*!'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Shelves']['link'], auth=('opds', '123AbC*!'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Publishers']['link'], auth=('opds', '123AbC*!'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Random Books']['link'], auth=('opds', '123AbC*!'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Series']['link'], auth=('opds', '123AbC*!'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Languages']['link'], auth=('opds', '123AbC*!'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['File formats']['link'], auth=('opds', '123AbC*!'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + elements['Ratings']['link'], auth=('opds', '123AbC*!'))
        self.assertEqual(200, r.status_code)

    def test_opds_read_unread(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['Read Books']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 0)
        self.assertEqual(len(entries['links']), 5)
        r = requests.get(host + elements['Unread Books']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 11)
        self.assertEqual(len(entries['links']), 5)

    def test_opds_top_rated(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['Top Rated Books']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 1)
        self.assertEqual(len(entries['links']), 5)

    def test_opds_ratings(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['Ratings']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 2)
        self.assertEqual(len(entries['links']), 5)
        r = requests.get(host + entries['elements'][1]['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 1)
        r = requests.get(host + elements['Ratings']['link']+'/22', auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 0)

    def test_recently_added(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['Recently added Books']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 11)
        self.assertEqual(len(entries['links']), 5)
        self.login("admin", "admin123")
        self.fill_view_config({'config_books_per_page': 4})
        self.logout()
        time.sleep(3)
        r = requests.get(host + elements['Recently added Books']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 4)
        self.assertEqual(len(entries['links']), 6)
        self.assertEqual(entries['links'][3].attrib['href'], '/opds/new?offset=4')
        self.assertEqual(entries['links'][3].attrib['rel'], 'next')
        r = requests.get(host + entries['links'][3].attrib['href'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 4)
        self.assertEqual(len(entries['links']), 8)
        self.assertEqual(entries['links'][5].attrib['href'], '/opds/new?offset=0')
        self.assertEqual(entries['links'][5].attrib['rel'], 'previous')
        self.assertEqual(entries['links'][3].attrib['rel'], 'first')
        self.assertEqual(entries['links'][4].attrib['rel'], 'next')
        self.assertEqual(entries['links'][4].attrib['href'], '/opds/new?offset=8')
        r = requests.get(host + entries['links'][4].attrib['href'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 3)
        self.assertEqual(len(entries['links']), 7)
        self.assertEqual(entries['links'][3].attrib['rel'], 'first')
        self.assertEqual(entries['links'][4].attrib['rel'], 'previous')
        self.assertEqual(entries['links'][4].attrib['href'], '/opds/new?offset=4')
        self.login("admin", "admin123")
        self.fill_view_config({'config_books_per_page': 30})

    def test_opds_unicode_user(self):
        host = 'http://127.0.0.1:' + self.worker_port
        self.login("admin", "admin123")
        self.create_user('一执', {'email': 'a8@b.com', 'password': '123AbC*!'})
        self.logout()
        r = requests.get(host + '/opds', auth=('一执'.encode('utf-8'), '123AbC*!'))
        self.assertEqual(200, r.status_code)
        self.login("admin", "admin123")
        self.edit_user('一执', {'delete': 1})
        self.logout()

    def test_opds_colon_password(self):
        host = 'http://127.0.0.1:' + self.worker_port
        self.login("admin", "admin123")
        self.create_user('usi', {'email': 'a8@b.com', 'password': '12:34123AbC*!'})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.create_user('uv:i', {'email': 'a9@b.com', 'password': '1234123AbC*!'})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.logout()
        r = requests.get(host + '/opds', auth=('usi', '12:34123AbC*!'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + '/opds', auth=('uv:i', '1234123AbC*!'))
        # Users with colon are invalid: rfc7617
        # Furthermore, a user-id containing a colon character is invalid, as
        # the first colon in a user-pass string separates user-id and password
        # from one another; text after the first colon is part of the password.
        # User-ids containing colons cannot be encoded in user-pass strings.
        self.assertEqual(401, r.status_code)
        self.login("admin", "admin123")
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.edit_user('usi', {'delete': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.edit_user('uv:i', {'delete': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.logout()

    def test_opds_cover(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['Recently added Books']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        r = requests.get(host + entries['elements'][0]['link'])
        self.assertEqual(401, r.status_code)
        r = requests.get('http://127.0.0.1:{}'.format(self.worker_port) + entries['elements'][0]['link'], auth=('admin', 'admin123'))
        self.assertEqual(len(r.content), 37952)
        self.assertEqual(r.headers['Content-Type'], 'image/jpeg')

    def test_opds_download_book(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['Recently added Books']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        r = requests.get(host + entries['elements'][0]['download'], auth=('admin', 'admin123'))
        self.assertEqual(len(r.content), 28590)
        self.assertEqual(r.headers['Content-Type'], 'application/pdf')
        self.login("admin", "admin123")
        self.create_user('opdsdown', {'email': 'a7@b.com', 'password': '123AbC*!', 'download_role': 0})
        self.logout()
        r = requests.get(host + entries['elements'][0]['download'], auth=('opdsdown', '123AbC*!'))
        self.assertEqual(401, r.status_code)

    def test_opds_calibre_companion(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get('http://127.0.0.1:{}'.format(self.worker_port) + elements['Recently added Books']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        r = requests.get(host + '/ajax/book/' + entries['elements'][1]['id'][9:],
                         auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = r.json()
        self.assertEqual(elements['title'], 'book10')
        self.assertEqual(elements['main_format']['pdf'], '/opds/download/12/pdf/')
        self.assertEqual(elements['formats'][0], 'PDF')
        r = requests.get(host + '/ajax/book/' + entries['elements'][1]['id'][9:] + "/lulu",
                         auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)

    def test_opds_calibre_companion_restricted(self):
        host = 'http://127.0.0.1:' + self.worker_port
        auth = ('admin', 'admin123')

        def new_uuids():
            r = requests.get(host + '/opds/new', auth=auth)
            self.assertEqual(200, r.status_code)
            return [e['id'][9:] for e in self.get_opds_feed(r.text)['elements']]

        def close_restrictions():
            modal = self.driver.find_element(By.ID, 'restrictModal')
            if modal.is_displayed():
                self.driver.find_element(By.ID, 'restrict_close').click()
                try:
                    WebDriverWait(self.driver, 5).until(EC.invisibility_of_element(modal))
                    WebDriverWait(self.driver, 5).until(
                        EC.invisibility_of_element_located((By.CLASS_NAME, 'modal-backdrop')))
                except Exception:
                    self.driver.execute_script(
                        "var m=document.getElementById('restrictModal');"
                        "if(m){m.classList.remove('show');m.style.display='none';}"
                        "document.querySelectorAll('.modal-backdrop').forEach(function(e){e.remove();});"
                        "document.body.classList.remove('modal-open');")
        all_uuids = new_uuids()
        self.login('admin', 'admin123')
        self.assertEqual(len(self.list_restrictions(RESTRICT_TAG_ME)), 0)
        try:
            self.add_restrictions('Gênot', allow=False)
            self.assertTrue(any(r['restriction'] == 'Gênot' for r in self.list_restrictions(RESTRICT_TAG_ME)))
            close_restrictions()

            visible = new_uuids()
            hidden = [u for u in all_uuids if u not in visible]
            self.assertTrue(hidden)
            for u in hidden:
                r = requests.get(host + '/ajax/book/' + u, auth=auth)
                self.assertEqual(200, r.status_code)
                self.assertEqual('', r.text.strip())
            # LIKE wildcards must not match anything
            r = requests.get(host + '/ajax/book/%25', auth=auth)
            self.assertEqual(200, r.status_code)
            self.assertEqual('', r.text.strip())
            # partial uuid must not match
            r = requests.get(host + '/ajax/book/' + hidden[0][:8], auth=auth)
            self.assertEqual(200, r.status_code)
            self.assertEqual('', r.text.strip())
            # visible books are still served
            r = requests.get(host + '/ajax/book/' + visible[0], auth=auth)
            self.assertEqual(200, r.status_code)
            self.assertIn('title', r.json())
        finally:
            close_restrictions()
            WebDriverWait(self.driver, 5).until(
                lambda driver: driver.execute_script('return jQuery.active === 0'))
            entries = self.list_restrictions(RESTRICT_TAG_ME)
            if entries is False:
                entries = []
            for entry in entries:
                if entry['restriction'] == 'Gênot':
                    self.delete_restrictions(entry['id'])
            close_restrictions()
            self.logout()
            time.sleep(2)

    def test_opds_search(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        self.assertEqual(r.headers['Content-Type'], 'application/atom+xml; charset=utf-8')
        elements = self.get_opds_index(r.text)
        self.assertTrue('search_link' in elements)
        r = requests.get(host + elements['osd_link'])
        self.assertEqual(401, r.status_code)
        r = requests.get(host + elements['osd_link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        self.assertEqual(r.headers['Content-Type'], 'application/opensearchdescription+xml; charset=utf-8')
        searches = self.get_opds_search(r.text)
        self.assertEqual(searches['longname'], 'Calibre-Web')
        term = (searches['search'][1].attrib['template']).format(searchTerms='Parker')
        r = requests.get(host + term)
        self.assertEqual(401, r.status_code)
        r = requests.get(host + term.replace("query", "kweri"), auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        r = requests.get(host + term, auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 2)
        self.assertEqual(entries['elements'][0]['author'][0], 'Peter Parker')
        self.assertEqual(entries['elements'][1]['author'][0], 'Peter Parker')
        term = (searches['search'][0].attrib['template']).format(searchTerms='Genot')
        r = requests.get(host + term)
        self.assertEqual(401, r.status_code)
        r = requests.get(host + term, auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 4)
        term = (searches['search'][0].attrib['template']).format(searchTerms='Djüng')
        r = requests.get(host + term, auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        entries = self.get_opds_feed(r.text)
        self.assertTrue('search_link' in entries)
        self.assertEqual(len(entries['elements']), 2)

        r = requests.get(host + '/opds/search/peter parker', auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 2)
        self.assertEqual(entries['elements'][0]['author'][0], 'Peter Parker')
        self.assertEqual(entries['elements'][1]['author'][0], 'Peter Parker')
        r = requests.get(host + '/opds/search/der+buchtitel', auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 1)
        self.assertEqual(entries['elements'][0]['title'], 'Der Buchtitel')
        # with plusencode the plus is encoded to %2B and the search should search for a peter plus parker, therefore not returning anything
        r = requests.get(host + '/opds/search/' + quote_plus('peter+parker'), auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 0)
        self.login("admin", "admin123")
        self.edit_book(11, content={'title':'+'})
        time.sleep(1)
        # with plusencode the plus is encoded to %2B and the search should search for a plus
        r = requests.get(host + '/opds/search/' + quote_plus('+'), auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 1)
        self.assertEqual(entries['elements'][0]['title'], '+')
        # unencoded search for "+" searches for space and finds nothing as it's stripped
        r = requests.get(host + '/opds/search/+', auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 0)

        term = (searches['search'][1].attrib['template']).format(searchTerms=quote_plus('+'))
        r = requests.get(host + term, auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 1)
        term = (searches['search'][0].attrib['template']).format(searchTerms='+')
        r = requests.get(host + term, auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 0)

        self.edit_book(11, content={'title':'book9'})
        self.edit_user('admin', {'default_language': 'English'})
        time.sleep(2)
        term = (searches['search'][0].attrib['template']).format(searchTerms='book')
        r = requests.get(host + term, auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 3)
        self.edit_user('admin', {'default_language': 'Show All'})
        restricts = self.list_restrictions(RESTRICT_TAG_ME)
        self.assertEqual(len(restricts), 0)
        self.add_restrictions('Gênot', allow=False)
        close = self.check_element_on_page((By.ID, "restrict_close"))
        self.assertTrue(close)
        close.click()
        time.sleep(2)
        term = (searches['search'][0].attrib['template']).format(searchTerms='book')
        r = requests.get(host + term, auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 4)
        restricts = self.list_restrictions(RESTRICT_TAG_ME)
        self.assertEqual(len(restricts), 1)
        self.delete_restrictions('d0')
        close = self.check_element_on_page((By.ID, "restrict_close"))
        self.assertTrue(close)
        close.click()
        time.sleep(2)
        self.logout()
        time.sleep(2)


    def test_opds_shelf_access(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        elements = self.get_opds_index(r.text)
        r = requests.get(host + elements['Shelves']['link'], auth=('admin', 'admin123'))
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 0)
        self.login('admin', 'admin123')
        self.goto_page('create_shelf')
        self.create_shelf('Pü 执', False)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        r = requests.get(host + elements['Shelves']['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 1)
        self.assertEqual(entries['elements'][0]['title'], 'Pü 执')
        self.goto_page('nav_new')
        books = self.get_books_displayed()
        self.get_book_details(int(books[1][0]['id']))
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'P')]")).click()
        self.assertTrue(self.check_element_on_page((By.XPATH, "//*[@id='remove-from-shelves']//a")))
        r = requests.get(host + elements['Shelves']['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        entries = self.get_opds_feed(r.text)
        self.assertEqual(len(entries['elements']), 1)
        r = requests.get(host + entries['elements'][0]['link'], auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        entries = self.get_opds_feed(r.text)
        self.assertEqual(entries['elements'][0]['title'], 'book11')
        self.delete_shelf(u'Pü 执')
        self.logout()
        time.sleep(2)

    def test_opds_stats(self):
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds/stats', auth=('admin', 'admin123'))
        self.assertEqual(200, r.status_code)
        fields = json.loads(r.text)
        self.assertEqual(fields['books'], 11)
        self.assertEqual(fields['authors'], 11)
        self.assertEqual(fields['categories'], 1)
        self.assertEqual(fields['series'], 2)
        self.assertEqual(len(fields), 4)

    def test_access_right_user(self):
        self.login("admin","admin123")
        self.edit_user('admin', {'show_128': 0, 'show_2': 0, 'show_64': 0, 'show_8192': 0,
                                 'show_16384': 0, 'show_256': 0, 'show_32768': 0,
                                 'show_16': 0, 'show_4': 0, 'show_4096': 0, 'show_8': 0, 'show_32': 0})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities([], ("admin", "admin123")))
        self.change_user({'show_2': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Languages'], ("admin", "admin123")))
        self.change_user({'show_2': 0, 'show_4': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Series'], ("admin", "admin123")))
        self.change_user({'show_4': 0, 'show_8': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Categories'], ("admin", "admin123")))
        self.change_user({'show_8': 0, 'show_16': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Hot Books'], ("admin", "admin123")))
        self.change_user({'show_16': 0, 'show_32': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Random Books'], ("admin", "admin123")))
        self.change_user({'show_32': 0, 'show_64': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(["Authors"], ("admin", "admin123")))
        self.change_user({'show_64': 0, 'show_128': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Top Rated Books'], ("admin", "admin123")))
        self.change_user({'show_128': 0, 'show_256': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Unread Books', "Read Books"], ("admin", "admin123")))
        self.change_user({'show_256': 0, 'show_4096': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Publishers'], ("admin", "admin123")))
        self.change_user({'show_4096': 0, 'show_8192': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Ratings'], ("admin", "admin123")))
        self.change_user({'show_8192': 0, 'show_16384': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['File formats'], ("admin", "admin123")))
        self.edit_user('admin', {'show_128': 1, 'show_2': 1, 'show_64': 1, 'show_8192': 1,
                                 'show_16384': 1, 'show_256': 1, 'show_32768': 1,
                                 'show_16': 1, 'show_4': 1, 'show_4096': 1, 'show_8': 1, 'show_32': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.logout()
    def test_access_right_guest(self):
        self.login("admin","admin123")
        self.fill_basic_config({'config_anonbrowse': 1})
        wait_for_reboot(f"http://127.0.0.1:{self.worker_port}")
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.edit_user('Guest', {'show_128': 0, 'show_2': 0, 'show_64': 0, 'show_8192': 0,
                                 'show_16384': 0,
                                 'show_16': 0, 'show_4': 0, 'show_4096': 0, 'show_8': 0, 'show_32': 0})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities([]))
        self.change_user({'show_2': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Languages']))
        self.change_user({'show_2': 0, 'show_4': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Series']))
        self.change_user({'show_4': 0, 'show_8': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Categories']))
        self.change_user({'show_8': 0, 'show_16': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Hot Books']))
        self.change_user({'show_16': 0, 'show_32': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Random Books']))
        self.change_user({'show_32': 0, 'show_64': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(["Authors"]))
        self.change_user({'show_64': 0, 'show_128': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Top Rated Books']))
        self.change_user({'show_128': 0, 'show_4096': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Publishers']))
        self.change_user({'show_4096': 0, 'show_8192': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['Ratings']))
        self.change_user({'show_8192': 0, 'show_16384': 1})
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.assertTrue(self.check_visibilities(['File formats']))
        #self.edit_user('Guest', {'show_128': 1, 'show_2': 1, 'show_64': 1, 'show_8192': 1,
        #                         'show_16384': 1,
        #                         'show_16': 1, 'show_4': 1, 'show_4096': 1, 'show_8': 1, 'show_32': 1})
        self.fill_basic_config({'config_anonbrowse': 0})
        wait_for_reboot(f"http://127.0.0.1:{self.worker_port}")
        self.assertTrue(self.check_element_on_page((By.ID, 'flash_success')))
        self.logout()

    def check_visibilities(self, visible=[], auth=None):
        entries = ["Top Rated Books", "Categories", "Hot Books", "Publishers", "Authors",
                   "Random Books", "Series", "Unread Books", "Read Books", "Languages", "File formats", "Ratings"]
        found = 0
        host = 'http://127.0.0.1:' + self.worker_port
        r = requests.get(host + '/opds', auth=auth)
        elements = self.get_opds_index(r.text)
        if r.status_code != 200:
            return False
        for el in entries:
            if elements.get(el, {}).get("link"):
                if el in visible:
                    found += 1
                    continue
                else:
                    self.log("found wrong element visible {}".format(el))
                    return False
        return True if found == len(visible) else False
