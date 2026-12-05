# -*- coding: utf-8 -*-

import unittest
from base_test import ParallelTestCase
import time
import re
import requests

from selenium.webdriver.common.by import By
from selenium.common.exceptions import UnexpectedAlertPresentException
from helper_func import startup, wait_for_reboot


class TestShelf(ParallelTestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        try:
            # Upload needed for generating csrf token for edit shelf
            startup(cls, cls.py_version,{'config_calibre_dir':cls.temp_dir, 'config_uploading': 1},
                    port=cls.worker_port,
                    app_dir=cls.app_dir,
                    env={"APP_MODE": "test", "CALIBRE_PORT": cls.worker_port},
                    lib_dest=cls.temp_dir)
            cls.create_user('shelf', {'edit_shelf_role':1, "upload_role": 1,
                                      'password':'123AbC*!', 'email':'a@b.com'})
            cls.edit_user('admin',{'edit_shelf_role':1, 'email':'e@fe.de'})
        except Exception as e:
            cls._handle_setup_failure(e)
            raise

    def tearDown(self):
        super().tearDown()
        if not self.check_user_logged_in('admin'):
            self.logout()
            self.login('admin','admin123')
        shelfs = self.list_shelfs()
        if not len(shelfs):
            return
        try:
            for shelf in shelfs:
                self.delete_shelf(shelf['name'])
        except Exception:
            pass

    def test_private_shelf(self):
        self.goto_page('create_shelf')
        self.create_shelf('Pü 执', False)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.logout()
        self.login('shelf','123AbC*!')
        # other user can't see shelf
        self.assertFalse(len(self.list_shelfs()))
        # other user is not able to add books
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'shelf', 'password': '123AbC*!', 'submit':"", 'next':"/", "remember_me":"on",
                   "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        shelf_page = r.get('http://127.0.0.1:{}/shelf/create'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', shelf_page.text)
        payload = {"csrf_token": token.group(1)}
        request = r.post("http://127.0.0.1:{}/shelf/add/1/1".format(self.worker_port), data=payload)
        self.assertTrue("flash_danger" in request.text)
        # self.driver.get("http://127.0.0.1:{}/shelf/add/1/1".format(self.worker_port))
        # self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))
        r.get('http://127.0.0.1:{}/logout'.format(self.worker_port))
        self.logout()
        self.login('admin','admin123')
        books = self.get_books_displayed()
        details = self.get_book_details(int(books[1][0]['id']))
        self.assertFalse(details['del_shelf'])
        self.assertTrue(details['add_shelf'])
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'P')]")).click()
        self.assertTrue(self.check_element_on_page((By.XPATH, "//*[@id='remove-from-shelves']//a")))

        # check shelf still invisible
        self.logout()
        self.login('shelf','123AbC*!')
        # other user can't see shelf
        self.assertFalse(len(self.list_shelfs()))
        # other user is not able to add books
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'shelf', 'password': '123AbC*!', 'submit':"", 'next':"/", "remember_me":"on",
                   "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        shelf_page = r.get('http://127.0.0.1:{}/shelf/create'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', shelf_page.text)
        payload = {"csrf_token": token.group(1)}
        request = r.post("http://127.0.0.1:{}/shelf/add/1/1".format(self.worker_port), data=payload)
        self.assertTrue("flash_danger" in request.text)
        r.get('http://127.0.0.1:{}/logout'.format(self.worker_port))
        r.close()

        self.create_shelf('Pü 执', False)
        self.assertTrue(len(self.list_shelfs()))
        self.logout()
        self.login('admin','admin123')
        # go to shelf page and delete shelf
        self.delete_shelf('Pü 执')
        # shelf is gone
        self.assertFalse(len(self.list_shelfs()))

    def test_public_shelf(self):
        self.goto_page('create_shelf')
        self.create_shelf('Gü 执',True)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.logout()
        self.login('shelf','123AbC*!')
        # other user can see shelf
        shelfs = self.list_shelfs(u'Gü 执 (Public)')
        self.assertTrue(shelfs)
        # other user is able to add books
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'shelf', 'password': '123AbC*!', 'submit':"", 'next':"/", "remember_me":"on",
                   "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        shelf_page = r.get('http://127.0.0.1:{}/shelf/create'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', shelf_page.text)
        payload = {"csrf_token": token.group(1)}
        request = r.post("http://127.0.0.1:{}/shelf/add/".format(self.worker_port) + shelfs['id'] + '/1', data=payload)
        self.assertTrue("flash_success" in request.text)
        r.get('http://127.0.0.1:{}/logout'.format(self.worker_port))
        r.close()
        # self.driver.get("http://127.0.0.1:{}/shelf/add/.format(self.worker_port)" + shelfs['id'] + '/1')
        # self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        time.sleep(2)
        # 2nd way to add book
        books = self.get_books_displayed()
        details = self.get_book_details(int(books[1][0]['id']))
        self.assertFalse(details['del_shelf'])
        self.assertTrue(details['add_shelf'])
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'G')]")).click()
        self.assertTrue(self.check_element_on_page((By.XPATH, "//*[@id='remove-from-shelves']//a")))
        # goto shelf
        self.list_shelfs(u'Gü 执 (Public)')['ele'].click()
        self.check_element_on_page((By.ID, "delete_shelf"))
        shelf_books = self.get_shelf_books_displayed()
        # No random books displayed, 2 books in shelf
        self.assertTrue(len(shelf_books) == 2)
        self.create_shelf('Gü 执', True)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))
        self.create_shelf('Gü 执', False)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        shelfs=self.list_shelfs()
        self.assertEqual(shelfs[0]['name'],'Gü 执 (Public)') # Public shelf of admin
        self.assertEqual(shelfs[0]['public'], True)
        self.assertEqual(shelfs[1]['name'], 'Gü 执')         # Private shelf of shelf123
        self.assertEqual(shelfs[1]['public'], False)
        self.logout()
        self.login('admin','admin123')
        books = self.get_books_displayed()
        details = self.get_book_details(int(books[1][1]['id']))
        self.assertFalse(details['del_shelf'])
        self.assertTrue(details['add_shelf'])
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'G')]")).click()
        self.assertTrue(self.check_element_on_page((By.XPATH, "//*[@id='remove-from-shelves']//a")))
        # go to shelf page
        self.list_shelfs(u'Gü 执 (Public)')['ele'].click()
        self.check_element_on_page((By.ID, "delete_shelf"))
        shelf_books = self.get_shelf_books_displayed()
        # No random books displayed, 3 books in shelf
        self.assertTrue(len(shelf_books) == 3)
        self.delete_shelf('Gü 执 (Public)')

    def test_create_public_shelf(self):
        self.create_user('invalid', {'edit_shelf_role': 0, 'password': '123AbC*!', 'email': 'bac@b.com'})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'invalid', 'password': '123AbC*!', 'submit':"", 'next':"/",
                   "remember_me":"on", "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        shelf_page = r.get('http://127.0.0.1:{}/shelf/create'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', shelf_page.text)
        payload = {'title': 'test', "is_public": "on", "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/shelf/create'.format(self.worker_port), data=payload)
        r.close()
        self.goto_page('nav_new')
        shelfs = self.list_shelfs()
        self.assertEqual(len(shelfs), 0)
        self.edit_user('invalid', {'delete': 1})


    # rename shelfs, duplicate shelfs are prevented and books can be added and deleted to shelf
    # capital letters and lowercase letters
    def test_rename_shelf(self):
        self.create_shelf('Lolo', False)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # add book to shelf
        self.goto_page('nav_new')
        books = self.get_books_displayed()
        self.get_book_details(int(books[1][0]['id']))
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'Lolo')]")).click()
        # goto shelf and edit name of shelf
        self.list_shelfs('Lolo')['ele'].click()
        edit=self.check_element_on_page((By.ID, "edit_shelf"))
        self.assertTrue(edit)
        edit.click()
        title=self.check_element_on_page((By.ID, "title"))
        self.assertTrue(title)
        title.clear()
        title.send_keys('Lolu')
        submit = self.check_element_on_page((By.ID, "submit"))
        submit.click()
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # create 2nd shelf
        self.create_shelf('Lolo', False)
        # goto 2nd shelf and try to rename to name of shelf one
        shelf_lolo = self.list_shelfs('Lolo')
        shelf_lolo['ele'].click()
        edit=self.check_element_on_page((By.ID, "edit_shelf"))
        self.assertTrue(edit)
        edit.click()
        title=self.check_element_on_page((By.ID, "title"))
        self.assertTrue(title)
        title.clear()
        title.send_keys('Lolu')
        submit = self.check_element_on_page((By.ID, "submit"))
        submit.click()
        # can't rename shelf to same name of other shelf
        self.assertTrue(self.check_element_on_page((By.ID, "flash_danger")))
        self.logout()
        # logout and try to create another shelf with same name, even if user can't see shelfs name
        self.login('shelf','123AbC*!')
        self.create_shelf('Lolu', True)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.create_shelf('Lolo', False)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.logout()
        # Try to rename non public shelf form other user
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'shelf', 'password': '123AbC*!', 'submit':"", 'next':"/",
                   "remember_me":"on", "csrf_token": token.group(1)}
        book_page = r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)

        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', book_page.text)
        resp = r.post('http://127.0.0.1:{}/shelf/edit/'.format(self.worker_port) + shelf_lolo['id'],
                      data={"title": "tuto", "csrf_token": token.group(1)})
        self.assertTrue("flash_danger" in resp.text)
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', book_page.text)
        resp = r.post('http://127.0.0.1:{}/shelf/edit/'.format(self.worker_port) + shelf_lolo['id'],
                      data={"is_public": "on", "csrf_token": token.group(1)})
        self.assertTrue("flash_danger" in resp.text)

        self.login('admin','admin123')
        shelf_lolo = self.list_shelfs('Lolo')
        self.assertTrue(shelf_lolo)
        shelf_lolo['ele'].click()
        edit=self.check_element_on_page((By.ID, "edit_shelf"))
        self.assertTrue(edit)
        edit.click()
        title=self.check_element_on_page((By.ID, "title"))
        self.assertTrue(title)
        title.clear()
        title.send_keys('admin')
        submit = self.check_element_on_page((By.ID, "submit"))
        submit.click()

    # delete book of shelf in database, shelf can still be accesssed
    def test_delete_book_of_shelf(self):
        self.create_shelf('Delete', False)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # add book to shelf
        self.goto_page('nav_new')
        books = self.get_books_displayed()
        self.get_book_details(int(books[1][7]['id']))
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'Delete')]")).click()
        # ToDo: Delete Book
        self.list_shelfs('Delete')['ele'].click()
        self.get_books_displayed()
        self.delete_shelf('Delete')

    # Add muliple books to shelf and arrange the order
    def test_arrange_shelf(self):
        # coding = utf-8
        self.create_shelf('order', True)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.goto_page('nav_new')
        books = self.get_books_displayed()
        self.get_book_details(int(books[1][0]['id']))
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'order')]")).click()
        self.goto_page('nav_new')
        books = self.get_books_displayed()
        self.get_book_details(int(books[1][2]['id']))
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'order')]")).click()
        self.goto_page('nav_new')
        books = self.get_books_displayed()
        self.get_book_details(int(books[1][4]['id']))
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'order')]")).click()
        self.goto_page('nav_new')
        self.list_shelfs('order (Public)')['ele'].click()
        shelf_books = self.get_shelf_books_displayed()
        self.assertEqual(shelf_books[0]['id'], '13')
        self.assertEqual(shelf_books[1]['id'], '11')
        self.assertEqual(shelf_books[2]['id'], '9')
        self.check_element_on_page((By.ID, "order_shelf")).click()
        self.get_order_shelf_list()
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit':"", 'next':"/", "remember_me":"on", "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        books_page = r.get('http://127.0.0.1:{}/shelf/order/1'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', books_page.text)
        r.post('http://127.0.0.1:{}/shelf/order/1'.format(self.worker_port), data={"9": "1","11": "2","13": "3", "csrf_token": token.group(1)})
        self.driver.refresh() # reload page
        self.check_element_on_page((By.ID, "shelf_back")).click()
        shelf_books = self.get_shelf_books_displayed()
        self.assertEqual(shelf_books[0]['id'], '9')
        self.assertEqual(shelf_books[1]['id'], '11')
        self.assertEqual(shelf_books[2]['id'], '13')
        r.close()
        self.delete_shelf("order (Public)")

    def test_shelf_order(self):
        self.create_shelf('button_order', False)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        for i in [1, 8, 5, 10]:
            self.get_book_details(i)
            self.check_element_on_page((By.ID, "add-to-shelf")).click()
            shelf_list = self.driver.find_elements(By.XPATH, "//ul[@id='add-to-shelves']/li")
            self.assertEqual(1, len(shelf_list))
            self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'button_order')]")).click()
        self.list_shelfs('button_order')['ele'].click()

        order = {'new': (10, 8, 5, 1),
                 'old': (1, 5, 8, 10),
                 'asc': (10, 8, 1, 5),
                 'desc': (5, 1, 8, 10),
                 'auth_az': (8, 1, 5, 10),
                 'auth_za': (10, 5, 1, 8),
                 'pub_new': (5, 1, 8, 10),
                 # 'pub_old': (10, 8, 1, 5),    # all book dates are equal, so result is a bit random
                 'shelf_new': (10, 5, 8, 1),
                 'shelf_old': (1, 8, 5, 10)
                 }
        self.verify_order("shelf", order=order)
        self.delete_shelf("button_order")

    def test_public_shelf_sort_requires_edit_permission(self):
        self.create_shelf('sort_guard', True)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        for book_id in [1, 8, 5]:
            self.get_book_details(book_id)
            self.check_element_on_page((By.ID, "add-to-shelf")).click()
            self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'sort_guard')]")).click()

        shelf = self.list_shelfs('sort_guard (Public)')
        self.assertTrue(shelf)
        shelf_id = shelf['id']

        admin_session = requests.session()
        login_page = admin_session.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit': "", 'next': "/", "remember_me": "on",
                   "csrf_token": token.group(1)}
        admin_session.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload, timeout=5)
        response = admin_session.get('http://127.0.0.1:{}/shelf/{}/abc'.format(self.worker_port, shelf_id), timeout=5)
        self.assertEqual(200, response.status_code)

        self.list_shelfs('sort_guard (Public)')['ele'].click()
        order_after_admin_sort = [book['id'] for book in self.get_shelf_books_displayed()]

        self.create_user('shelf_viewer', {'password': '123AbC*!', 'email': 'shelf_viewer@a.b', 'edit_shelf_role': 0})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        viewer_session = requests.session()
        login_page = viewer_session.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'shelf_viewer', 'password': '123AbC*!', 'submit': "", 'next': "/", "remember_me": "on",
                   "csrf_token": token.group(1)}
        viewer_session.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload, timeout=5)
        response = viewer_session.get('http://127.0.0.1:{}/shelf/{}/zyx'.format(self.worker_port, shelf_id),
                                      allow_redirects=False, timeout=5)
        self.assertEqual(302, response.status_code)
        self.assertTrue(response.headers.get("Location", "").endswith('/shelf/{}'.format(shelf_id)))

        self.driver.get('http://127.0.0.1:{}/shelf/{}'.format(self.worker_port, shelf_id))
        order_after_viewer_sort = [book['id'] for book in self.get_shelf_books_displayed()]
        self.assertEqual(order_after_admin_sort, order_after_viewer_sort)

        response = admin_session.get('http://127.0.0.1:{}/shelf/{}/zyx'.format(self.worker_port, shelf_id), timeout=5)
        self.assertEqual(200, response.status_code)
        self.driver.get('http://127.0.0.1:{}/shelf/{}'.format(self.worker_port, shelf_id))
        order_after_admin_reverse = [book['id'] for book in self.get_shelf_books_displayed()]
        self.assertNotEqual(order_after_admin_sort, order_after_admin_reverse)

        viewer_session.close()
        admin_session.close()
        self.edit_user('shelf_viewer', {'delete': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.delete_shelf('sort_guard (Public)')

    # change shelf from public to private type
    def test_public_private_shelf(self):
        self.create_shelf('shelf_public', True)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.create_shelf('shelf_private', False)
        # change private to public
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.list_shelfs('shelf_private')['ele'].click()
        edit_shelf = self.check_element_on_page((By.ID, "edit_shelf"))
        edit_shelf.click()
        public=self.check_element_on_page((By.NAME, "is_public"))
        self.assertFalse(public.is_selected())
        public.click()
        self.check_element_on_page((By.ID, "submit")).click()
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.goto_page('nav_new')
        # change public to private
        self.list_shelfs('shelf_public (Public)')['ele'].click()
        edit_shelf = self.check_element_on_page((By.ID, "edit_shelf"))
        edit_shelf.click()
        public=self.check_element_on_page((By.NAME, "is_public"))
        self.assertTrue(public.is_selected())
        public.click()
        self.check_element_on_page((By.ID, "submit")).click()
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.logout()
        # logout and try to create another shelf with same name, even if user can't see shelfs name
        self.login('shelf','123AbC*!')
        self.delete_shelf('shelf_private (Public)')
        self.logout()
        self.login('admin','admin123')
        self.assertTrue(self.list_shelfs('shelf_public'))
        self.delete_shelf("shelf_public")

    # Add shelf with extra long name
    def test_shelf_long_name(self):
        self.create_shelf('Halllalalalal1l1ll2332434llsfllsdfglsdflglfdglfdlgldfsglsdlgrtfgsdfvxccbbsgtsvxv', False)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.assertTrue(self.list_shelfs('Halllalalalal1l1ll2332434llsfllsdfgls[..]'))
        self.delete_shelf("Halllalalalal1l1ll2332434llsfllsdfgls[..]")

    def test_shelf_action_non_shelf_edit_role(self):
        # remove edit role from admin account
        self.edit_user('admin', {'edit_shelf_role': 0, 'email': 'e@fe.de'})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # create user with edit_shlefs role
        self.create_user('user0', {'edit_shelf_role': 1, 'password': '123AbC*!', 'email': 'a1@b.com'})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.logout()
        self.login('user0','123AbC*!')
        self.create_shelf('noright', True)
        self.goto_page('nav_new')
        books = self.get_books_displayed()
        self.get_book_details(int(books[1][2]['id']))
        # Add book to shelf
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        shelf_list = self.driver.find_elements(By.XPATH, "//ul[@id='add-to-shelves']/li")
        self.assertEqual(1, len(shelf_list))
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'noright')]")).click()
        self.assertFalse(self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'noright')]")))
        # Remove book from shelf
        remove = self.check_element_on_page((By.XPATH, "//*[@id='remove-from-shelves']//a"))
        self.assertTrue(remove)
        remove.click()
        # Add book to shelf again
        self.assertFalse(self.check_element_on_page((By.XPATH, "//*[@id='remove-from-shelves']//a")))
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'noright')]")).click()
        #logout and login admin again
        self.logout()
        self.login('admin', 'admin123')
        books = self.get_books_displayed()
        self.get_book_details(int(books[1][2]['id']))
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        self.assertFalse(self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'noright')]")))
        remove = self.check_element_on_page((By.XPATH, "//*[@id='remove-from-shelves']//a"))
        self.assertTrue(remove)
        remove.click()
        self.assertTrue(self.check_element_on_page((By.XPATH, "//*[@id='remove-from-shelves']//a")))
        self.edit_user('user0', {'delete': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.edit_user('admin', {'edit_shelf_role': 1})
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))

    def test_add_shelf_from_search(self):
        self.create_shelf('search', False)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.search('Döe')
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        shelf_list = self.driver.find_elements(By.XPATH, "//ul[@id='add-to-shelves']/li")
        self.assertEqual(1, len(shelf_list))
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'search')]")).click()
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # self.assertFalse(self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'search')]")))
        self.list_shelfs('search')['ele'].click()
        shelf_books = self.get_shelf_books_displayed()
        self.assertEqual(len(shelf_books), 2)
        self.delete_shelf()
        self.fill_basic_config({'config_uploading': 0})
        time.sleep(3)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.create_shelf('book_search', False)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.search('book')
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        shelf_list = self.driver.find_elements(By.XPATH, "//ul[@id='add-to-shelves']/li")
        self.assertEqual(1, len(shelf_list))
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'book_search')]")).click()
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.list_shelfs('book_search')['ele'].click()
        shelf_books = self.get_shelf_books_displayed()
        self.assertEqual(len(shelf_books), 7)
        self.delete_shelf()

        self.fill_basic_config({'config_uploading': 1})
        time.sleep(3)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))



    def test_shelf_anonymous(self):
        # Enable Anonymous browsing and create shelf
        self.fill_basic_config({'config_anonbrowse': 1})
        wait_for_reboot(f"http://127.0.0.1:{self.worker_port}")
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.create_shelf('anon', True)

        # Add Book to shelf
        self.goto_page('nav_new')
        books = self.get_books_displayed()
        self.get_book_details(int(books[1][2]['id']))
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        shelf_list = self.driver.find_elements(By.XPATH, "//ul[@id='add-to-shelves']/li")
        self.assertEqual(1, len(shelf_list))
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'anon')]")).click()
        # Check if book is in shelf
        self.list_shelfs('anon (Public)')['ele'].click()
        shelf_books = self.get_shelf_books_displayed()
        self.assertEqual(len(shelf_books), 1)
        # Logout and check anonymous user can see book in shelf
        self.logout()
        all_shelfs = self.list_shelfs()
        anon_shelf = [el for el in all_shelfs if 'anon' in el['name']]
        self.assertEqual(1, len(anon_shelf))
        anon_shelf[0]['ele'].click()
        self.assertFalse(self.check_element_on_page((By.ID, "edit_shelf")))
        shelf_books = self.get_shelf_books_displayed()
        self.assertEqual(len(shelf_books), 1)

        self.goto_page('nav_new')
        self.get_book_details(int(books[1][1]['id']))
        self.assertFalse(self.check_element_on_page((By.ID, "add-to-shelf")))

        self.check_element_on_page((By.ID, "top_user")).click()
        self.login('admin', 'admin123')
        # make shelf private
        self.list_shelfs(u'anon (Public)')['ele'].click()
        edit_shelf = self.check_element_on_page((By.ID, "edit_shelf"))
        edit_shelf.click()
        public=self.check_element_on_page((By.NAME, "is_public"))
        self.assertTrue(public.is_selected())
        public.click()
        self.check_element_on_page((By.ID, "submit")).click()
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # logout and check if anonymous user can see still see shelf (should not)
        self.logout()
        self.assertFalse(self.list_shelfs('anon'))
        # login delete shelf and remove anonbrowser setting
        self.check_element_on_page((By.ID, "top_user")).click()
        self.login('admin', 'admin123')
        self.fill_basic_config({'config_anonbrowse': 0})
        self.logout()
        # Check with deactivated anonymous browsing access to private shelfs not possible
        self.driver.get('http://127.0.0.1:{}/shelf/{}'.format(self.worker_port, anon_shelf[0]['id']))
        self.assertEqual(self.driver.title, u'Calibre-Web | Login')
        self.login('admin', 'admin123')

    # Change database
    @unittest.skip("Change Database Not Implemented")
    def test_shelf_database_change(self):
        self.create_shelf('order', False)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.delete_shelf('order')

    def test_adv_search_shelf(self):
        self.create_shelf('Search', False)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        # add books to shelf
        self.goto_page('nav_new')
        self.get_book_details(3)
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'Search')]")).click()
        self.get_book_details(11)
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'Search')]")).click()
        self.get_book_details(12)
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'Search')]")).click()
        self.assertEqual(len(self.adv_search({u'include_shelf': u'Search', 'title': 'book'})), 2)
        self.assertEqual(len(self.adv_search({u'exclude_shelf': u'Search', 'title': 'book'})), 5)
        self.assertEqual(len(self.adv_search({u'include_shelf': u'Search', 'include_serie': 'Djüngel'})), 1)
        self.assertEqual(len(self.adv_search({u'include_shelf': u'Search', 'include_tag': 'Gênot'})), 2)

        books = self.get_shelf_books_displayed()
        self.assertEqual(books[0]['id'], '12')
        self.check_element_on_page((By.ID, "old")).click()
        books = self.get_shelf_books_displayed()
        self.assertEqual(books[0]['id'], '11')
        self.check_element_on_page((By.ID, "new")).click()

        self.create_shelf('Exclude', False)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.get_book_details(8)
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'Exclude')]")).click()
        self.get_book_details(11)
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'Exclude')]")).click()
        self.assertEqual(len(self.adv_search({u'include_shelf': u'Search', 'exclude_shelf': 'Exclude'})), 2)
        self.assertEqual(len(self.adv_search({'exclude_shelf': 'Exclude'})), 9)
        self.delete_shelf("Exclude")
        self.delete_shelf("Search")

    def test_xss_shelf(self):
        self.create_shelf('<p>calibre Quick Start Guide</p><img src=x onerror=alert("ji")>', False)
        self.assertTrue(self.check_element_on_page((By.ID, "flash_success")))
        self.goto_page('nav_new')
        self.get_book_details(3)
        self.check_element_on_page((By.ID, "add-to-shelf")).click()
        try:
            self.check_element_on_page((By.XPATH, "//ul[@id='add-to-shelves']/li/a[contains(.,'calibre Quick Start')]")).click()
        except UnexpectedAlertPresentException:
            self.assertFalse(True,"XSS in custom comments")
        try:
            self.assertTrue(self.check_element_on_page((By.XPATH, "//*[@id='remove-from-shelves']//a")))
            self.check_element_on_page(
                (By.XPATH, "//div[@id='remove-from-shelves']/a[contains(.,'calibre Quick Start')]")).click()
        except UnexpectedAlertPresentException:
            self.assertFalse(True, "XSS in custom comments")
        self.delete_shelf('<p>calibre Quick Start Guide</p><img src=x onerror=alert("ji")>')


    def test_create_public_shelf_no_permission(self):
        self.create_user("test1", {'password': '123AbC*!', 'email': 'a11@bc.com'})
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'test1', 'password': '123AbC*!', 'submit':"", 'next':"/",
                   "remember_me":"on", "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        shelf_page = r.get('http://127.0.0.1:{}/shelf/create'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', shelf_page.text)
        payload = {'title': 'no_permission', "is_public": "off", "csrf_token": token.group(1)}
        test = r.post('http://127.0.0.1:{}/shelf/create'.format(self.worker_port), data=payload)
        self.assertNotIn('no_permission (Public)'.lower(), test.text)
        r.close()
        self.edit_user("test1", {"delete":1})

    def test_access_shelf(self):
        self.create_user("tester", {'password': '123A4bC*!', 'email': 'a12@bc.com'})
        self.create_shelf("access", False)
        shelf = self.list_shelfs("access")
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'tester', 'password': '123A4bC*!', 'submit':"", 'next':"/",
                   "remember_me":"on", "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        shelf_page = r.get('http://127.0.0.1:{}/shelf/create'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', shelf_page.text)
        payload = {"csrf_token": token.group(1)}
        result = r.post('http://127.0.0.1:{}/shelf/delete/'.format(self.worker_port) + shelf['id'], data=payload)
        self.assertIn('flash_danger'.lower(), result.text)
        result = r.post('http://127.0.0.1:{}/shelf/delete/'.format(self.worker_port) + str(int(shelf['id'])+1), data=payload)
        self.assertIn('flash_danger'.lower(), result.text)
        result = r.post('http://127.0.0.1:{}/shelf/add/'.format(self.worker_port) + shelf['id'] + '/10', data=payload)
        self.assertIn('flash_danger'.lower(), result.text)
        shelf_page = r.get('http://127.0.0.1:{}/shelf/create'.format(self.worker_port))
        result = r.post('http://127.0.0.1:{}/shelf/massadd/'.format(self.worker_port) + shelf['id'], data=payload)
        self.assertIn('flash_danger'.lower(), result.text)
        result = r.post('http://127.0.0.1:{}/shelf/remove/'.format(self.worker_port) + shelf['id'] + '/10', data=payload)
        self.assertIn('flash_danger'.lower(), result.text)
        result = r.get('http://127.0.0.1:{}/simpleshelf/'.format(self.worker_port) + shelf['id'])
        self.assertIn('flash_danger'.lower(), result.text)
        result = r.get('http://127.0.0.1:{}/shelf/'.format(self.worker_port) + shelf['id'])
        self.assertIn('flash_danger'.lower(), result.text)
        r.close()
        self.edit_user("tester", {"delete": 1})
        self.delete_shelf("access")
