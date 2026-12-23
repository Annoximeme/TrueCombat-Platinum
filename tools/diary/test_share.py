#!/usr/bin/env python3
"""Tests for share.py: python test_share.py"""
import unittest

import share

PAGE = '''
<article class="entry" id="002">
  <p class="meta"><span class="no">002</span><time datetime="2026-12-18">18 December 2026</time></p>
  <div class="body"><h2>Making a <em>rifle</em> kick</h2>
  <p class="first">I&rsquo;ve got one. It says &quot;hi&quot; &amp; kicks.</p>
  <figure><a href="img/hc/a.webp"><img src="img/hc/a.webp" width="1" height="1" alt="A &amp; B" loading="lazy"></a></figure></div>
</article>
<article class="entry" id="001">
  <p class="meta"><time datetime="2026-12-17">17 December 2026</time></p>
  <div class="body"><h2>Grey boxes</h2><p class="first">No picture here.</p></div>
</article>
'''


class ShareTest(unittest.TestCase):
    def test_entries(self):
        a, b = share.entries(PAGE)
        self.assertEqual(a, {"number": "002", "iso": "2026-12-18", "date": "18 December 2026", "title": "Making a rifle kick",
                             "summary": "I\u2019ve got one. It says \"hi\" & kicks.", "image": "img/hc/a.webp", "alt": "A & B", "cover": "img/hc/a.webp"})
        self.assertEqual((b["number"], b["image"], b["title"]), ("001", "", "Grey boxes"))

    def test_cover(self):
        entry = share.entries(PAGE.replace('id="002">', 'id="002" data-cover="img/hc/b.webp">'))[0]
        self.assertEqual((entry["image"], entry["cover"]), ("img/hc/a.webp", "img/hc/b.webp"))

    def test_opening(self):
        newest = share.entries(PAGE)[0]
        page = '<source media="(max-width:600px)" srcset="img/hc/open-diary-%s.webp" width="760" height="900">\n' \
               '<img class="shot" src="img/hc/a.webp" alt="">' \
               '<a class="latest" id="latest" href="#%s"><span>Making a rifle kick</span> <span>Read entry %s</span></a>'
        self.assertTrue(share.opening_is_current(page % ("002", "002", "002"), newest))
        self.assertFalse(share.opening_is_current(page % ("001", "002", "002"), newest))
        self.assertFalse(share.opening_is_current(page % ("002", "001", "002"), newest))
        self.assertFalse(share.opening_is_current(page % ("002", "002", "001"), newest))
        self.assertFalse(share.opening_is_current("", newest))

    def test_front_page(self):
        items = share.entries(PAGE)
        card = '<a class="card" href="updates#%s"><span>%s</span><b>%s</b></a>'
        new = card % ("002", "18 December 2026", "Making a rifle kick")
        old = card % ("001", "17 December 2026", "Grey boxes")
        self.assertTrue(share.front_is_current(new + old, items))
        self.assertFalse(share.front_is_current(old + new, items))
        self.assertFalse(share.front_is_current(new, items))
        self.assertFalse(share.front_is_current(new + old.replace("Grey", "Gray"), items))

    def test_page_escapes_and_links(self):
        page = share.page_for(share.entries(PAGE)[0])
        self.assertIn('<meta property="og:description" content="I\u2019ve got one. It says &quot;hi&quot; &amp; kicks.">', page)
        self.assertIn('<meta property="og:url" content="https://hardcovergame.com/diary/002">', page)
        self.assertIn('content="https://hardcovergame.com/img/hc/og-diary-002.jpg"', page)
        self.assertIn("location.replace('/updates#002')", page)
        self.assertIn('<a href="/updates#002">', page)
        self.assertNotIn("{", page.split("<style>")[0].replace("location.replace", ""))

    def test_summary(self):
        self.assertEqual(share.summary("Short one."), "Short one.")
        long = "First sentence is here and it runs on for a good while. " * 5
        cut = share.summary(long.strip())
        self.assertLessEqual(len(cut), 200)
        self.assertTrue(cut.endswith("while."))
        words = share.summary("word " * 80)
        self.assertLessEqual(len(words), 201)
        self.assertTrue(words.endswith("\u2026"))

    def test_incomplete_entry_stops(self):
        with self.assertRaises(SystemExit):
            share.entries('<article class="entry" id="003"><h2>x</h2></article>')


if __name__ == "__main__":
    unittest.main()
