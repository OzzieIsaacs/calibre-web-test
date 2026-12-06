# -*- coding: utf-8 -*-

from base_test import ParallelTestCase
import time
import requests
import re

from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
from helper_func import startup



class TestEditBooksList(ParallelTestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        try:
            startup(cls, cls.py_version, {'config_calibre_dir': cls.temp_dir},
                    port=cls.worker_port,
                    app_dir=cls.app_dir,
                    env={"APP_MODE": "test", "CALIBRE_PORT": cls.worker_port},
                    lib_dest=cls.temp_dir
                    )
            time.sleep(3)
        except Exception as e:
            cls._handle_setup_failure(e)
            raise

    def check_search(self, bl, term, count, column, value):
        bl['search'].clear()
        bl['search'].send_keys(term)
        bl['search'].send_keys(Keys.RETURN)
        time.sleep(1)
        bl = self.get_books_list(-1)
        self.assertEqual(count, len(bl['table']))
        self.assertEqual(value, bl['table'][0][column]['text'])
        return bl

    def check_edit_cancel(self):
        self.assertTrue(self.check_element_on_page((By.XPATH,
                                                          "//button[contains(@class,'editable-submit')]")))
        self.check_element_on_page((By.XPATH, "//button[contains(@class,'editable-cancel')]")).click()
        bl = self.get_books_list(-1)
        self.assertEqual("2", bl['table'][5]['Series Index']['text'])
        return bl

    @staticmethod
    def click_elements(bl):
        bl['column_elements'][0].click()
        bl['column_elements'][1].click()
        bl['column_elements'][2].click()
        bl['column_elements'][3].click()
        bl['column_elements'][4].click()
        bl['column_elements'][5].click()
        bl['column_elements'][6].click()

    def check_selected(self, bl):
        self.assertFalse(bl['column_elements'][0].is_selected())
        self.assertFalse(bl['column_elements'][1].is_selected())
        self.assertFalse(bl['column_elements'][2].is_selected())
        self.assertFalse(bl['column_elements'][3].is_selected())
        self.assertFalse(bl['column_elements'][4].is_selected())
        self.assertFalse(bl['column_elements'][5].is_selected())
        self.assertFalse(bl['column_elements'][6].is_selected())

    def test_search_books_list(self):
        bl = self.get_books_list(1)
        self.assertEqual(10, len(bl['table']))
        self.assertEqual(4, len(bl['pagination']))
        bl = self.check_search(bl, "genot", 4, "Categories", "Gênot")
        bl = self.check_search(bl, "buch", 1, "Title", "Der Buchtitel")
        bl = self.check_search(bl, "HaLaG", 2, "Author Sort", "Halagal, Norbert")
        bl = self.check_search(bl, "", 10, "Languages", "Norwegian Bokmål")
        bl = self.check_search(bl, " Loko ", 1, "Series", "Loko")
        self.check_search(bl, "Random", 1, "Publishers", "Randomhäus")
        self.get_book_details(5)
        # tick archive book in book details
        self.check_element_on_page((By.XPATH, "//*[@id='archived_cb']")).click()
        self.get_book_details(10)
        self.check_element_on_page((By.XPATH, "//*[@id='archived_cb']")).click()
        bl = self.get_books_list(1)
        self.assertEqual(10, len(bl['table']))  # ToDo: Improve test, archived books are now always visible
        # remove books from archive
        self.get_book_details(5)
        self.check_element_on_page((By.XPATH, "//*[@id='archived_cb']")).click()
        self.get_book_details(10)
        self.check_element_on_page((By.XPATH, "//*[@id='archived_cb']")).click()

    def test_bookslist_edit_title(self):
        bl = self.get_books_list(1)
        self.edit_table_element(bl['table'][3]['Title']['element'], "Die Buc\"t'itel")
        bl = self.get_books_list(-1)
        self.assertEqual("Die Buc\"t'itel", bl['table'][3]['Title']['text'])
        self.assertEqual("Buc\"t'itel, Die", bl['table'][3]['Title Sort']['text'])
        self.edit_table_element(bl['table'][3]['Title']['element'], "Die Buctitel")
        bl = self.get_books_list(-1)
        self.assertEqual("Die Buctitel", bl['table'][3]['Title']['text'])
        self.assertEqual("Buctitel, Die", bl['table'][3]['Title Sort']['text'])
        self.assertTrue(bl['title_sort'].is_selected())
        bl['title_sort'].click()
        self.edit_table_element(bl['table'][3]['Title']['element'], "Das Buctitel")
        bl = self.get_books_list()
        self.assertEqual("Das Buctitel", bl['table'][3]['Title']['text'])
        self.assertEqual("Buctitel, Die", bl['table'][3]['Title Sort']['text'])
        self.goto_page('nav_new')
        bl = self.get_books_list()
        self.assertTrue(bl['title_sort'].is_selected()) # is not stored
        self.edit_table_element(bl['table'][3]['Title Sort']['element'], "Buchtitel, Der")
        bl = self.get_books_list()
        self.assertEqual("Das Buctitel", bl['table'][3]['Title']['text'])
        self.assertEqual("Buchtitel, Der", bl['table'][3]['Title Sort']['text'])
        # Restore default
        self.edit_table_element(bl['table'][3]['Title']['element'], "testbook")

    def test_bookslist_edit_author(self):
        bl = self.get_books_list(1)
        self.edit_table_element(bl['table'][3]['Authors']['element'], "Jane Dä")
        bl = self.get_books_list(-1)
        self.assertEqual("Jane Dä", bl['table'][3]['Authors']['text'])
        self.assertEqual("Dä, Jane", bl['table'][3]['Author Sort']['text'])
        self.assertTrue(bl['author_sort'].is_selected())
        bl['author_sort'].click()
        self.edit_table_element(bl['table'][3]['Authors']['element'], "Jane dÜ")
        bl = self.get_books_list()
        self.assertEqual("Jane dÜ", bl['table'][3]['Authors']['text'])
        self.assertEqual("Dä, Jane", bl['table'][3]['Author Sort']['text'])
        self.goto_page('nav_new')
        bl = self.get_books_list()
        self.assertTrue(bl['author_sort'].is_selected())
        self.edit_table_element(bl['table'][3]['Author Sort']['element'], "De, Janette")
        bl = self.get_books_list()
        self.assertEqual("De, Janette", bl['table'][3]['Author Sort']['text'])
        self.edit_table_element(bl['table'][3]['Authors']['element'], "John  D, James Költ")
        bl = self.get_books_list(-1)
        self.assertEqual("John D, James Költ", bl['table'][3]['Authors']['text'])
        self.assertEqual("John D, James Költ", bl['table'][3]['Author Sort']['text'])
        self.edit_table_element(bl['table'][3]['Authors']['element'], " John  D& James Költ ")
        bl = self.get_books_list(-1)
        self.assertEqual("D, John & Költ, James", bl['table'][3]['Author Sort']['text'])
        self.edit_table_element(bl['table'][3]['Authors']['element'], "James Költ & John Döe")
        bl = self.get_books_list(-1)
        self.assertEqual("James Költ & John Döe", bl['table'][3]['Authors']['text'])
        self.assertEqual("Költ, James & Döe, John", bl['table'][3]['Author Sort']['text'])
        self.edit_table_element(bl['table'][3]['Authors']['element'], "../admin")
        bl = self.get_books_list(-1)
        self.assertEqual("../admin", bl['table'][3]['Authors']['text'])
        self.assertEqual("../admin", bl['table'][3]['Author Sort']['text'])
        self.edit_table_element(bl['table'][3]['Authors']['element'], "admin | Name, Kurt")
        bl = self.get_books_list(-1)
        self.assertEqual("admin , Name, Kurt", bl['table'][3]['Authors']['text'])
        self.assertEqual("admin , Name, Kurt", bl['table'][3]['Author Sort']['text'])
        # Restore default
        self.edit_table_element(bl['table'][3]['Authors']['element'], "John Döe")

    def test_bookslist_edit_categories(self):
        bl = self.get_books_list(2)
        self.assertEqual("+", bl['table'][0]['Categories']['text'])
        self.edit_table_element(bl['table'][0]['Categories']['element'], "执 Huki")
        bl = self.get_books_list(-1)
        bl['table'][0]['Categories']['sort'].click()
        bl = self.get_books_list(-1)        # we are now back on page 1 again
        self.assertEqual("+", bl['table'][0]['Categories']['text'])
        bl['table'][0]['Categories']['sort'].click()
        bl = self.get_books_list(-1)
        self.assertEqual("执 Huki", bl['table'][0]['Categories']['text'])
        bl = self.get_books_list(2)
        self.edit_table_element(bl['table'][0]['Categories']['element'], "+")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][0]['Categories']['text'])
        self.edit_table_element(bl['table'][0]['Categories']['element'], " Gênot,Test ")
        bl = self.get_books_list(-1)
        self.assertEqual("Gênot, Test", bl['table'][0]['Categories']['text'])
        elements = self.goto_page("nav_cat")
        self.assertEqual(3, len(elements))
        self.assertEqual("Test", elements[2].text)
        bl = self.get_books_list(2)
        self.edit_table_element(bl['table'][0]['Categories']['element'], "Gênot| Test")
        bl = self.get_books_list(-1)
        self.assertEqual("Gênot| Test", bl['table'][0]['Categories']['text'])
        elements = self.goto_page("nav_cat")
        self.assertEqual(3, len(elements))
        self.assertEqual("Gênot| Test", elements[1].text)
        # Restore default
        bl = self.get_books_list(2)
        self.edit_table_element(bl['table'][0]['Categories']['element'], "")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][0]['Categories']['text'])

    def test_bookslist_edit_series(self):
        bl = self.get_books_list(1)
        self.assertEqual("+", bl['table'][3]['Series']['text'])
        self.edit_table_element(bl['table'][3]['Series']['element'], "执 Hukes")
        bl = self.get_books_list(-1)
        self.assertEqual("执 Hukes", bl['table'][3]['Series']['text'])
        self.edit_table_element(bl['table'][3]['Series']['element'], "+")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][3]['Series']['text'])
        self.edit_table_element(bl['table'][3]['Series']['element'], " Djüngel,Te|s@t ")
        bl = self.get_books_list(-1)
        self.assertEqual("Djüngel,Te|s@t", bl['table'][3]['Series']['text'])
        self.goto_page("nav_serie")
        elements = self.get_list_books_displayed()
        self.assertEqual(3, len(elements))
        self.assertEqual("Djüngel,Te|s@t", elements[1]['title'])
        bl = self.get_books_list(1)
        # Restore default
        self.edit_table_element(bl['table'][3]['Series']['element'], "")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][3]['Series']['text'])

    def test_bookslist_edit_publisher(self):
        bl = self.get_books_list(1)
        self.assertEqual("+", bl['table'][4]['Publishers']['text'])
        self.edit_table_element(bl['table'][4]['Publishers']['element'], "执 Huks")
        bl = self.get_books_list(-1)
        self.assertEqual("执 Huks", bl['table'][4]['Publishers']['text'])
        self.edit_table_element(bl['table'][4]['Publishers']['element'], "+")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][4]['Publishers']['text'])
        self.edit_table_element(bl['table'][4]['Publishers']['element'], " Pandöm,Ti|s@d ")
        bl = self.get_books_list(-1)
        self.assertEqual("Pandöm,Ti|s@d", bl['table'][4]['Publishers']['text'])
        elements = self.goto_page("nav_publisher")
        self.assertEqual(3, len(elements))
        self.assertEqual("Pandöm,Ti|s@d", elements[1].text)
        bl = self.get_books_list(1)
        # Restore default
        self.edit_table_element(bl['table'][4]['Publishers']['element'], "")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][4]['Publishers']['text'])

    def test_bookslist_edit_languages(self):
        bl = self.get_books_list(1)
        bl['table'][0]['Languages']['sort'].click()
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][3]['Languages']['text'])
        self.edit_table_element(bl['table'][3]['Languages']['element'], "German")
        bl = self.get_books_list(-1)
        self.assertEqual("German", bl['table'][3]['Languages']['text'])
        self.edit_table_element(bl['table'][3]['Languages']['element'], "+")
        time.sleep(1)
        self.assertTrue("+" in self.check_element_on_page((By.XPATH,
                                                          "//div[contains(@class,'editable-error-block')]")).text)
        self.check_element_on_page((By.XPATH,"//button[contains(@class,'editable-cancel')]")).click()
        bl = self.get_books_list(-1)
        self.assertEqual("German", bl['table'][3]['Languages']['text'])
        self.edit_table_element(bl['table'][3]['Languages']['element'], " English,  German   , fReNcH  ")
        bl = self.get_books_list(-1)
        self.assertEqual("German, English, French", bl['table'][3]['Languages']['text'])
        elements = self.goto_page("nav_lang")
        self.assertEqual(5, len(elements))
        self.assertEqual("French", elements[1].text)
        self.assertEqual("German", elements[2].text)
        bl = self.get_books_list(1)
        self.edit_table_element(bl['table'][2]['Languages']['element'], "German, ")
        bl = self.get_books_list(1)
        self.assertEqual("German", bl['table'][2]['Languages']['text'])
        # Restore default
        self.edit_table_element(bl['table'][2]['Languages']['element'], "")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][2]['Languages']['text'])

    def test_bookslist_edit_seriesindex(self):
        bl = self.get_books_list(1)
        self.assertEqual("+", bl['table'][4]['Series Index']['text'])
        self.edit_table_element(bl['table'][5]['Series Index']['element'], "2")
        bl = self.get_books_list(-1)
        self.assertEqual("2", bl['table'][5]['Series Index']['text'])
        self.edit_table_element(bl['table'][5]['Series Index']['element'], "+")
        time.sleep(1)
        bl = self.check_edit_cancel()
        self.edit_table_element(bl['table'][5]['Series Index']['element'], "-2")
        bl = self.check_edit_cancel()
        self.edit_table_element(bl['table'][5]['Series Index']['element'], "2.009")
        bl = self.check_edit_cancel()
        # ToDo check why "," is not working anymore
        self.edit_table_element(bl['table'][5]['Series Index']['element'], "2,01")
        bl = self.check_edit_cancel()
        self.edit_table_element(bl['table'][5]['Series Index']['element'], "1.99")
        bl = self.get_books_list(-1)
        self.assertEqual("1.99", bl['table'][5]['Series Index']['text'])

        # Restore default
        bl = self.get_books_list(-1)
        self.edit_table_element(bl['table'][5]['Series Index']['element'], "1")
        bl = self.get_books_list(-1)
        self.assertEqual("1", bl['table'][5]['Series Index']['text'])

    # change visibility of some columns
    # goto other page, return to books list, check if visibility is same
    def test_list_visibility(self):
        bl = self.get_books_list(1)
        self.assertTrue(bl['column'])
        bl['column'].click()
        self.assertEqual(20, len(bl['column_elements']))
        self.assertEqual(22, len(bl['table'][0]))
        for indx, element in enumerate(bl['column_elements']):
            if element.is_selected():
                self.assertTrue(bl['column_texts'][indx].text in bl['table'][0])
        self.click_elements(bl)
        bl = self.get_books_list(2)
        self.assertTrue(bl['column'])
        bl['column'].click()
        self.assertEqual(20, len(bl['column_elements']))
        self.assertEqual(15, len(bl['table'][0]))
        self.check_selected(bl)
        self.click_elements(bl)
        bl = self.get_books_list(1)
        self.assertEqual(22, len(bl['table'][0]))

    def test_restricted_rights(self):
        bl = self.get_books_list(1)
        self.assertTrue('Delete' in bl['table'][0])
        self.edit_user('admin', {'delete_role': 0})
        bl = self.get_books_list(1)
        self.assertFalse('Delete' in bl['table'][0])
        self.edit_user('admin', {'edit_role': 0})
        bl = self.get_books_list(1)
        self.assertEqual(10, len(bl['table']))
        self.assertFalse('Delete' in bl['table'][0])
        for el in bl['table'][0]:
            self.assertTrue('td', bl['table'][0][el]['element'].tag_name)
        self.edit_user('admin', {'edit_role': 1, 'delete_role': 1})

    def test_restricted_user_cannot_access_hidden_books_via_list_ajax(self):
        self.goto_page("nav_cat")
        categories = self.get_list_books_displayed()
        hidden_category = next((entry for entry in categories if entry['title'] == "Gênot"), None)
        self.assertIsNotNone(hidden_category)
        hidden_category['ele'].click()
        hidden_book = self.get_books_displayed()[1][0]
        hidden_book_id = int(hidden_book['id'])
        hidden_title = hidden_book['title']

        self.goto_page("nav_new")
        visible_book_id = None
        visible_title = None
        for book in self.get_books_displayed()[1]:
            book_id = int(book['id'])
            if book_id == hidden_book_id:
                continue
            details = self.get_book_details(book_id)
            if "Gênot" not in details.get('tag', []):
                visible_book_id = book_id
                visible_title = details['title']
                break
        self.assertIsNotNone(visible_book_id)

        username = "restricted_editor"
        password = "123AbC*!"
        self.create_user(username, {'password': password, 'email': 'restricted_editor@b.com', 'edit_role': 1})

        ul = self.get_user_table(1)
        ul['search'].clear()
        ul['search'].send_keys(username)
        ul['search'].send_keys(Keys.RETURN)
        ul = self.get_user_table(-1)
        self.assertEqual(username, ul['table'][0]['Username']['text'])
        self.edit_table_element(ul['table'][0]['Denied Tags']['element'], "Gênot")
        ul = self.get_user_table(-1)
        self.assertEqual("Gênot", ul['table'][0]['Denied Tags']['text'])

        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': username, 'password': password, 'submit': "", 'next': "/", "remember_me": "on",
                   "csrf_token": token.group(1)}
        login_response = r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload, timeout=5)
        self.assertEqual(200, login_response.status_code)

        table = r.get('http://127.0.0.1:{}/table?data=list&sort_param=stored'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', table.text)
        headers = {"X-CSRFToken": token.group(1)}

        hidden_page = r.get('http://127.0.0.1:{}/book/{}'.format(self.worker_port, hidden_book_id), allow_redirects=False)
        self.assertEqual(302, hidden_page.status_code)

        display_response = r.post('http://127.0.0.1:{}/ajax/displayselectedbooks'.format(self.worker_port),
                                  json={"selections": [hidden_book_id]}, headers=headers, timeout=5)
        self.assertEqual(200, display_response.status_code)
        self.assertEqual([], display_response.json()['books'])

        simulate_response = r.post('http://127.0.0.1:{}/ajax/simulatemerge'.format(self.worker_port),
                                   json={"Merge_books": [visible_book_id, hidden_book_id]},
                                   headers=headers, timeout=5)
        self.assertEqual(200, simulate_response.status_code)
        self.assertEqual(visible_title, simulate_response.json()['to'])
        self.assertEqual([], simulate_response.json()['from'])

        new_title = "MUST_NOT_BE_APPLIED"
        edit_response = r.post('http://127.0.0.1:{}/ajax/editbooks/title'.format(self.worker_port),
                               json={"name": "title", "value": new_title, "pk": [hidden_book_id],
                                     "checkA": "true", "checkT": "true"},
                               headers=headers, timeout=5)
        self.assertEqual(200, edit_response.status_code)
        self.assertFalse(edit_response.json()['success'])
        self.assertIn("Selected book is unavailable", edit_response.json()['msg'])
        r.close()

        details_after = self.get_book_details(hidden_book_id)
        self.assertEqual(hidden_title, details_after['title'])

    def test_bookslist_edit_cust_int(self):
        bl = self.get_books_list(1)
        self.assertEqual("+", bl['table'][4]['Custom Integer 人物']['text'])
        self.edit_table_element(bl['table'][4]['Custom Integer 人物']['element'], "3")
        bl = self.get_books_list(-1)
        self.assertEqual("3", bl['table'][4]['Custom Integer 人物']['text'])
        values = self.get_book_details(9)
        self.assertEqual("3", values['cust_columns'][0]['value'])
        bl = self.get_books_list(1)
        self.edit_table_element(bl['table'][4]['Custom Integer 人物']['element'], "")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][4]['Custom Integer 人物']['text'])
        values = self.get_book_details(9)
        self.assertEqual(0, len(values["cust_columns"]))

    def test_bookslist_edit_cust_float(self):
        bl = self.get_books_list(1)
        self.assertEqual("+", bl['table'][4]['Custom Float 人物']['text'])
        self.edit_table_element(bl['table'][4]['Custom Float 人物']['element'], "3.55")
        bl = self.get_books_list(-1)
        self.assertEqual("3.55", bl['table'][4]['Custom Float 人物']['text'])
        values = self.get_book_details(9)
        self.assertEqual("3.55", values['cust_columns'][0]['value'])
        bl = self.get_books_list(1)
        self.edit_table_element(bl['table'][4]['Custom Float 人物']['element'], "")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][4]['Custom Float 人物']['text'])
        values = self.get_book_details(9)
        self.assertEqual(0, len(values["cust_columns"]))

    def test_bookslist_edit_cust_category(self):
        bl = self.get_books_list(1)
        self.assertEqual("+", bl['table'][4][r'Custom categories\|, 人物']['text'])
        self.edit_table_element(bl['table'][4][r'Custom categories\|, 人物']['element'], "执 Huks")
        bl = self.get_books_list(-1)
        self.assertEqual("执 Huks", bl['table'][4][r'Custom categories\|, 人物']['text'])
        values = self.get_book_details(9)
        self.assertEqual("执 Huks", values['cust_columns'][0]['value'])
        bl = self.get_books_list(1)
        self.edit_table_element(bl['table'][4][r'Custom categories\|, 人物']['element'], "+")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][4][r'Custom categories\|, 人物']['text'])
        values = self.get_book_details(9)
        self.assertEqual("+", values['cust_columns'][0]['value'])
        bl = self.get_books_list(1)
        self.edit_table_element(bl['table'][4][r'Custom categories\|, 人物']['element'], " Pandöm,Ti|s@d ")
        bl = self.get_books_list(-1)
        self.assertEqual("Pandöm,Ti|s@d", bl['table'][4][r'Custom categories\|, 人物']['text'])
        values = self.get_book_details(9)
        self.assertEqual("Pandöm, Ti|s@d", values['cust_columns'][0]['value'])  # 2 categories created
        bl = self.get_books_list(1)
        # Restore default
        self.edit_table_element(bl['table'][4][r'Custom categories\|, 人物']['element'], "")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][4][r'Custom categories\|, 人物']['text'])
        values = self.get_book_details(9)
        self.assertEqual(0, len(values["cust_columns"]))

    def test_bookslist_edit_cust_enum(self):
        bl = self.get_books_list(1)
        self.assertEqual("+", bl['table'][3]['Custom 人物 Enum']['text'])
        self.edit_table_select(bl['table'][3]['Custom 人物 Enum']['element'], "Alfa")
        values = self.get_book_details(10)
        self.assertEqual("Alfa", values['cust_columns'][0]['value'])
        bl = self.get_books_list(1)
        self.assertEqual("Alfa", bl['table'][3]['Custom 人物 Enum']['text'])
        self.edit_table_select(bl['table'][3]['Custom 人物 Enum']['element'], "")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][4][r'Custom categories\|, 人物']['text'])
        values = self.get_book_details(10)
        self.assertEqual(0, len(values["cust_columns"]))

    def test_bookslist_edit_cust_ratings(self):
        bl = self.get_books_list(1)
        self.assertEqual("+", bl['table'][4]['Custom Rating 人物']['text'])
        self.edit_table_element(bl['table'][4]['Custom Rating 人物']['element'], "3.5")
        bl = self.get_books_list(-1)
        self.assertEqual("3.5", bl['table'][4]['Custom Rating 人物']['text'])
        values = self.get_book_details(9)
        self.assertEqual("3.5", values['cust_columns'][0]['value'])
        bl = self.get_books_list(1)
        self.edit_table_element(bl['table'][4]['Custom Rating 人物']['element'], "")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][4]['Custom Rating 人物']['text'])
        values = self.get_book_details(9)
        self.assertEqual(0, len(values["cust_columns"]))

    def test_bookslist_edit_cust_text(self):
        bl = self.get_books_list(1)
        self.assertEqual("+", bl['table'][4]["Custom Text 人物 *'()&"]['text'])
        self.edit_table_element(bl['table'][4]["Custom Text 人物 *'()&"]['element'], "执 Huks")
        bl = self.get_books_list(-1)
        self.assertEqual("执 Huks", bl['table'][4]["Custom Text 人物 *'()&"]['text'])
        values = self.get_book_details(9)
        self.assertEqual("执 Huks", values['cust_columns'][0]['value'])
        bl = self.get_books_list(1)
        self.edit_table_element(bl['table'][4]["Custom Text 人物 *'()&"]['element'], "+")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][4]["Custom Text 人物 *'()&"]['text'])
        values = self.get_book_details(9)
        self.assertEqual("+", values['cust_columns'][0]['value'])
        bl = self.get_books_list(1)
        self.edit_table_element(bl['table'][4]["Custom Text 人物 *'()&"]['element'], " Pandöm,Ti|s@d ")
        bl = self.get_books_list(-1)
        self.assertEqual("Pandöm,Ti|s@d", bl['table'][4]["Custom Text 人物 *'()&"]['text'])
        values = self.get_book_details(9)
        self.assertEqual("Pandöm,Ti|s@d", values['cust_columns'][0]['value'])
        bl = self.get_books_list(1)
        # Restore default
        self.edit_table_element(bl['table'][4]["Custom Text 人物 *'()&"]['element'], "")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][4]["Custom Text 人物 *'()&"]['text'])
        values = self.get_book_details(9)
        self.assertEqual(0, len(values["cust_columns"]))

    def test_bookslist_edit_cust_comment(self):
        bl = self.get_books_list(1)
        self.assertEqual("+", bl['table'][4]["Custom Comment 人物"]['text'])
        self.edit_table_html(bl['table'][4]["Custom Comment 人物"]['element'], "Test1234")
        bl = self.get_books_list(-1)
        self.assertEqual("[...]", bl['table'][4]["Custom Comment 人物"]['text'])
        values = self.get_book_details(9)
        self.assertEqual("Test1234", values['cust_columns'][0]['value'])
        bl = self.get_books_list(1)
        self.edit_table_html(bl['table'][4]["Custom Comment 人物"]['element'], "Cancelled", cancel=True)
        values = self.get_book_details(9)
        self.assertEqual("Test1234", values['cust_columns'][0]['value'])
        bl = self.get_books_list(1)
        self.edit_table_html(bl['table'][4]["Custom Comment 人物"]['element'], "")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][4]["Custom Comment 人物"]['text'])
        values = self.get_book_details(9)
        self.assertEqual(0, len(values["cust_columns"]))

    def test_bookslist_edit_comment(self):
        bl = self.get_books_list(1)
        self.assertEqual("+", bl['table'][4]["Comments"]['text'])
        self.edit_table_html(bl['table'][4]["Comments"]['element'], "Test1234")
        bl = self.get_books_list(-1)
        self.assertEqual("[...]", bl['table'][4]["Comments"]['text'])
        values = self.get_book_details(9)
        self.assertEqual("Test1234", values['comment'])
        bl = self.get_books_list(1)
        self.edit_table_html(bl['table'][4]["Comments"]['element'], "Cancelled", cancel=True)
        values = self.get_book_details(9)
        self.assertEqual("Test1234", values['comment'])
        bl = self.get_books_list(1)
        self.edit_table_html(bl['table'][4]["Comments"]['element'], "")
        bl = self.get_books_list(-1)
        self.assertEqual("+", bl['table'][4]["Comments"]['text'])
        values = self.get_book_details(9)
        self.assertEqual("", values["comment"])

    def test_booklist_xss(self):
        r = requests.session()
        login_page = r.get('http://127.0.0.1:{}/login'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', login_page.text)
        payload = {'username': 'admin', 'password': 'admin123', 'submit': "", 'next': "/", "remember_me": "on", "csrf_token": token.group(1)}
        r.post('http://127.0.0.1:{}/login'.format(self.worker_port), data=payload)
        table = r.get('http://127.0.0.1:{}/table?data=list&sort_param=stored'.format(self.worker_port))
        token = re.search('<input type="hidden" name="csrf_token" value="(.*)">', table.text)
        data = {"name": "comments", "value": "<a href=javascr\x1bipt:alert()>Hello</a>", "pk": ["10"], "checkA": "true", "checkT": "true"}
        headers = {"X-CSRFToken": token.group(1)}
        response = r.post('http://127.0.0.1:{}/ajax/editbooks/comments'.format(self.worker_port), json=data, headers=headers, timeout=5)
        self.assertEqual(200, response.status_code)
        self.assertEqual("<a>Hello</a>", response.json()['newValue'])
        data = {"name": "comments", "value": "", "pk": ["10"], "checkA": "true", "checkT": "true"}
        response = r.post('http://127.0.0.1:{}/ajax/editbooks/comments'.format(self.worker_port), json=data, headers=headers, timeout=5)
        self.assertEqual(200, response.status_code)
        self.assertEqual("", response.json()['newValue'])
        r.close()

    def test_booklist_archive_read(self):
        self.get_book_details(13)
        # tick archive book in book details
        self.check_element_on_page((By.XPATH, "//*[@id='archived_cb']")).click()
        details = self.get_book_details(13)
        # self.assertIsNotNone(details['archived'])
        self.assertTrue(details['archived'])

        # check book is archived
        bl = self.get_books_list(1)
        self.assertTrue(bl['table'][0]['Archive Status']['element'].is_selected())
        # unarchive book
        bl['table'][0]['Archive Status']['element'].click()
        bl = self.get_books_list(1)
        self.assertFalse(bl['table'][0]['Archive Status']['element'].is_selected())

        # archive book
        bl['table'][0]['Archive Status']['element'].click()
        bl = self.get_books_list(1)
        self.assertTrue(bl['table'][0]['Archive Status']['element'].is_selected())

        # mark book as read
        bl['table'][0]['Read Status']['element'].click()
        bl = self.get_books_list(1)
        self.assertTrue(bl['table'][0]['Read Status']['element'].is_selected())
        self.assertTrue(bl['table'][0]['Archive Status']['element'].is_selected())

        # mark book as unread
        bl['table'][0]['Read Status']['element'].click()
        bl = self.get_books_list(1)
        self.assertFalse(bl['table'][0]['Read Status']['element'].is_selected())

        # link read column to custom column
        self.fill_view_config({'config_read_column': "Custom Bool 1 Ä"})
        bl = self.get_books_list(1)
        self.assertFalse(bl['table'][0]['Read Status']['element'].is_selected())
        self.assertTrue(bl['table'][0]['Archive Status']['element'].is_selected())

        # Mark book as read
        bl['table'][0]['Read Status']['element'].click()
        bl = self.get_books_list(1)
        self.assertTrue(bl['table'][0]['Read Status']['element'].is_selected())
        self.assertTrue(bl['table'][0]['Archive Status']['element'].is_selected())

        # revert changes
        bl['table'][0]['Read Status']['element'].click()
        bl = self.get_books_list(1)
        bl['table'][0]['Archive Status']['element'].click()
        bl = self.get_books_list(1)
        self.assertFalse(bl['table'][0]['Read Status']['element'].is_selected())
        self.assertFalse(bl['table'][0]['Archive Status']['element'].is_selected())
        self.fill_view_config({'config_read_column': ""})
        bl = self.get_books_list(1)
        self.assertFalse(bl['table'][0]['Read Status']['element'].is_selected())
        self.assertFalse(bl['table'][0]['Archive Status']['element'].is_selected())
