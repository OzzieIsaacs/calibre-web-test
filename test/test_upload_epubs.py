# -*- coding: utf-8 -*-

from base_test import ParallelTestCase
import os
import time
import zipfile
from diffimg import diff
from io import BytesIO
from PIL import Image
from shutil import copyfile

from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from config_test import base_path
from helper_func import startup, change_epub_meta, change_epub_cover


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
        except Exception as e:
            cls._handle_setup_failure(e)
            raise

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

    def test_upload_epub_title_and_creator_order(self):
        epub_file = os.path.join(base_path, 'files', 'title_creator_order.epub')
        refinements = [
            {'property': 'title-type', 'refines': '#title-1', 'string': 'subtitle'},
            {'property': 'title-type', 'refines': '#title-2', 'string': 'main'},
            {'property': 'display-seq', 'refines': '#title-1', 'string': '2'},
            {'property': 'display-seq', 'refines': '#title-2', 'string': '1'},
            {'property': 'display-seq', 'refines': '#creator-1', 'string': '2'},
            {'property': 'display-seq', 'refines': '#creator-2', 'string': '1'},
            {'property': 'role', 'refines': '#creator-1', 'scheme': 'marc:relators', 'string': 'ill'},
            {'property': 'role', 'refines': '#creator-2', 'scheme': 'marc:relators', 'string': 'aut'},
            {'property': 'file-as', 'refines': '#creator-1', 'string': 'Unrelated Sort Name'},
        ]
        cases = [
            ('2.0', [], ['Jane Smith', 'John Poe']),
            ('3.0', [], ['Smith, Jane', 'John Poe']),
            ('3.0', refinements, ['Smith, Jane', 'John Poe']),
        ]
        try:
            for version, properties, authors in cases:
                with self.subTest(version=version, refinements=bool(properties)):
                    change_epub_meta(
                        epub_file, meta={'title': 'First Title', 'creator': 'Smith, Jane'},
                        meta_change={
                            'change': [{'find_title': 'dc:title', 'id': 'title-1'},
                                       {'find_title': 'dc:creator', 'id': 'creator-1'}],
                            'create_title': {'id': 'title-2', 'string': 'Second Title'},
                            'create_creator': {'id': 'creator-2', 'string': 'John Poe'},
                            'create': properties,
                        }, package_version=version)
                    details = self.verify_upload(epub_file)
                    try:
                        self.assertEqual('First Title', details['title'])
                        self.assertEqual(authors, details['author'])
                    finally:
                        self.delete_book(details['id'])
        finally:
            if os.path.exists(epub_file):
                os.remove(epub_file)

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
        change_epub_cover(epub_png, epub_file, {'cover.png': data})

        ci = self.verify_upload(epub_png)
        cover_image = self.check_element_on_page((By.ID, "detailcover")).screenshot_as_png
        self.delete_book(ci['id'])
        self.assertAlmostEqual(diff(BytesIO(original), BytesIO(cover_image), delete_diff_file=True), 0.0,
                               delta=0.009)

        os.remove(epub_file)
        os.remove(epub_png)

    def test_upload_epub_cover_urls_and_formats(self):
        source = os.path.join(base_path, 'files', 'cover_url_source.epub')
        epub_file = os.path.join(base_path, 'files', 'cover_url.epub')
        with zipfile.ZipFile(os.path.join(base_path, 'files', 'book.epub')) as archive:
            jpeg = archive.read('cover.jpeg')
        with Image.open(BytesIO(jpeg)) as image:
            gif_buffer = BytesIO()
            second_frame = Image.new('RGB', image.size, 'red')
            image.save(gif_buffer, format='GIF', save_all=True, append_images=[second_frame])
        gif = gif_buffer.getvalue()
        svg = (b'<svg xmlns="http://www.w3.org/2000/svg" '
               b'xmlns:xlink="http://www.w3.org/1999/xlink">'
               b'<image xlink:href="../../images/Cover%20Foto.jpg#cover"/></svg>')
        external_svg = (b'<svg xmlns="http://www.w3.org/2000/svg">'
                        b'<image href="http://127.0.0.1:1/cover.jpg"/></svg>')
        html = (b'<html xmlns="http://www.w3.org/1999/xhtml"><body>'
                b'<img src="../../images/Cover%20Foto.jpg?size=1"/></body></html>')
        cases = [
            ('3.0', '../images/Cover%20Foto.jpg?size=1#cover', 'image/jpeg', None, False),
            ('3.0', 'img/cover', 'image/jpeg', None, False),
            ('3.0', 'img/Cover%20Foto.gif', 'image/gif', None, False),
            ('3.0', 'graphics/cover.svg', 'image/svg+xml', None, False),
            ('2.0', None, None, 'pages/cover%20page.xhtml?view=1', False),
            ('3.0', 'http://127.0.0.1:1/cover.jpg', 'image/jpeg', None, True),
            ('3.0', 'graphics/external.svg', 'image/svg+xml', None, True),
            ('3.0', 'missing.jpg', 'image/jpeg', None, True),
            ('3.0', 'img%2Fcover', 'image/jpeg', None, True),
        ]
        reference = self.verify_upload(os.path.join(base_path, 'files', 'book.epub'))
        original = self.check_element_on_page((By.ID, 'detailcover')).screenshot_as_png
        self.delete_book(reference['id'])
        try:
            for version, href, media_type, guide_href, fallback in cases:
                with self.subTest(version=version, href=href, guide=guide_href):
                    item = {'delete': {'id': 'cover'}}
                    guide = {'delete': {'title': 'Cover'}}
                    if href:
                        item['create'] = {'id': 'cover-custom', 'href': href, 'media-type': media_type,
                                          'properties': 'cover-image'}
                    if fallback:
                        item = {'change': {'find_id': 'cover', 'id': 'cover-custom', 'href': href,
                                           'media-type': media_type, 'properties': 'cover-image'},
                                'create': {'id': 'backup', 'href': 'img/cover', 'media-type': 'image/jpeg'}}
                    if guide_href:
                        guide = {'change': {'find_title': 'Cover', 'href': guide_href}}
                    change_epub_meta(source, meta={'title': 'URL Cover', 'creator': 'Testo'},
                                     meta_change={'create': {'name': 'cover', 'content': 'backup'}} if fallback else {},
                                     item=item, guide=guide, package_version=version)
                    change_epub_cover(epub_file, source, {
                        'images/Cover Foto.jpg': jpeg,
                        'OPS/img/cover': jpeg,
                        'OPS/img/Cover Foto.gif': gif,
                        'OPS/graphics/cover.svg': svg,
                        'OPS/graphics/external.svg': external_svg,
                        'OPS/pages/cover page.xhtml': html,
                    }, package_path='OPS/content.opf')
                    details = self.verify_upload(epub_file)
                    try:
                        actual = self.check_element_on_page((By.ID, 'detailcover')).screenshot_as_png
                        self.assertAlmostEqual(diff(BytesIO(original), BytesIO(actual), delete_diff_file=True),
                                               0.0, delta=0.03 if media_type == 'image/gif' else 0.0001)
                    finally:
                        self.delete_book(details['id'])
        finally:
            for filename in (source, epub_file):
                if os.path.exists(filename):
                    os.remove(filename)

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
        epub_file = os.path.join(base_path, 'files', 'identifier.epub')
        cases = [
            ('2.0', 'ISBN', '', None, []),
            ('2.0', 'ISBN', '9780101010101', None, [{'ISBN': 'https://www.worldcat.org/isbn/9780101010101'}]),
            ('2.0', 'ISBN', '9780101010101', ('#uuid_id', 'onix:codelist5', '06'),
             [{'ISBN': 'https://www.worldcat.org/isbn/9780101010101'}]),
            ('3.0', None, 'urn:isbn:9780101010101', None,
             [{'ISBN': 'https://www.worldcat.org/isbn/9780101010101'}]),
            ('3.0', None, 'urn:isbn:9780101010101', ('#uuid_id', 'onix:codelist5', '15'),
             [{'ISBN': 'https://www.worldcat.org/isbn/9780101010101'}]),
            ('3.0', None, '9780101010101', None, []),
            ('3.0', None, 'urn:uuid:12345678-1234-1234-1234-123456789abc', None, []),
            ('3.0', None, '9780101010101', ('#uuid_id', 'onix:codelist5', '15'),
             [{'ISBN': 'https://www.worldcat.org/isbn/9780101010101'}]),
            ('3.0', None, '9780101010101', ('#uuid_id', 'alt:codelist5', '15'),
             [{'ISBN': 'https://www.worldcat.org/isbn/9780101010101'}]),
            ('3.0', None, '0741014556', ('#uuid_id', 'onix:codelist5', '02'),
             [{'ISBN': 'https://www.worldcat.org/isbn/0741014556'}]),
            ('3.0', None, '10.1000/example', ('#uuid_id', 'onix:codelist5', '06'),
             [{'DOI': 'https://dx.doi.org/10.1000/example'}]),
            ('3.0', None, '10.1000/example:part', ('#uuid_id', 'onix:codelist5', '06'),
             [{'DOI': 'https://dx.doi.org/10.1000/example:part'}]),
            ('3.0', None, 'https://doi.org/10.1000/example', ('#uuid_id', 'onix:codelist5', '06'),
             [{'DOI': 'https://dx.doi.org/10.1000/example'}]),
            ('3.0', None, '9780101010101', ('#uuid_id', 'onix:codelist5', '03'),
             [{'gtin': '9780101010101'}]),
            ('3.0', None, '9780101010101', ('#other', 'onix:codelist5', '15'), []),
            ('3.0', None, '9780101010101', ('#uuid_id', 'other:codelist5', '15'), []),
            ('3.0', None, '9780101010101', ('#uuid_id', 'onix:codelist5', '99'), []),
        ]
        try:
            for version, scheme, value, refinement, expected in cases:
                meta_change = {'change': {'find_title': 'dc:identifier', 'opf:scheme': scheme}}
                if refinement:
                    refines, type_scheme, code = refinement
                    meta_change['create'] = {'refines': refines, 'property': 'identifier-type',
                                             'scheme': type_scheme, 'string': code}
                change_epub_meta(epub_file, meta={'title': "Identifier", 'creator': "Testo", 'identifier': value},
                                 meta_change=meta_change,
                                 package_version=version,
                                 package_prefix='alt: http://www.editeur.org/ONIX/book/codelists/current.html#')
                ci = self.verify_upload(epub_file)
                try:
                    self.assertListEqual(expected, ci['identifier'])
                finally:
                    self.delete_book(ci['id'])
            change_epub_meta(
                epub_file, meta={'title': 'Identifier', 'creator': 'Testo', 'identifier': '9780101010101'},
                meta_change={
                    'change': {'find_title': 'dc:identifier', 'opf:scheme': None},
                    'create_identifier': {'id': 'doi-id', 'string': '10.1000/example'},
                    'create': {'refines': '#doi-id', 'property': 'identifier-type',
                               'scheme': 'onix:codelist5', 'string': '06'},
                }, package_version='3.0')
            ci = self.verify_upload(epub_file)
            try:
                self.assertListEqual([{'DOI': 'https://dx.doi.org/10.1000/example'}], ci['identifier'])
            finally:
                self.delete_book(ci['id'])
        finally:
            if os.path.exists(epub_file):
                os.remove(epub_file)

    def test_upload_epub_series(self):
        epub_file = os.path.join(base_path, 'files', 'series.epub')
        collection = {'property': 'belongs-to-collection', 'id': 'series-id', 'string': 'EPUB Series'}
        series_type = {'property': 'collection-type', 'refines': '#series-id', 'string': 'series'}
        position = {'property': 'group-position', 'refines': '#series-id', 'string': '2.5'}
        cases = [
            ('2.0', [{'name': 'calibre:series', 'content': 'Calibre Series'},
                     {'name': 'calibre:series_index', 'content': '3'}], 'Calibre Series', '3'),
            ('2.0', [{'name': 'calibre:series', 'content': 'Calibre Series'}], 'Calibre Series', '1'),
            ('3.0', [collection, series_type, position], 'EPUB Series', '2.50'),
            ('3.0', [collection, series_type], 'EPUB Series', '1'),
            ('3.0', [collection, position], None, None),
            ('3.0', [collection, {'property': 'collection-type', 'refines': '#series-id', 'string': 'set'}],
             None, None),
            ('3.0', [{'property': 'belongs-to-collection', 'id': 'set-id', 'string': 'A Set'},
                     {'property': 'collection-type', 'refines': '#set-id', 'string': 'set'},
                     {'property': 'group-position', 'refines': '#set-id', 'string': '9'},
                     collection, series_type, position], 'EPUB Series', '2.50'),
            ('3.0', [collection, series_type, position,
                     {'name': 'calibre:series', 'content': 'Calibre Series'},
                     {'name': 'calibre:series_index', 'content': '3'}], 'Calibre Series', '3'),
            ('3.0', [collection, series_type,
                     {'property': 'group-position', 'refines': '#series-id', 'string': '2.2.1'}],
             'EPUB Series', '1'),
        ]
        try:
            for version, elements, expected_series, expected_index in cases:
                with self.subTest(version=version, elements=elements):
                    change_epub_meta(epub_file, meta={'title': 'Series', 'creator': 'Testo'},
                                     meta_change={'create': elements}, package_version=version)
                    details = self.verify_upload(epub_file)
                    try:
                        if expected_series is None:
                            self.assertNotIn('series', details)
                        else:
                            self.assertEqual(expected_series, details['series'])
                            self.assertEqual(expected_index, details['series_index'])
                    finally:
                        self.delete_book(details['id'])
        finally:
            if os.path.exists(epub_file):
                os.remove(epub_file)
