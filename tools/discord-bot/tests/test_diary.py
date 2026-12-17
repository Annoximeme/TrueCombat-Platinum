"""The dev diary: entries are read from the updates page and posted once each."""

import json

from tcpbot import diary
from tcpbot.cogs import news
from test_flows import FakeBot, FakeChannel, make_cfg, run

SITE = "https://hardcovergame.com"


def article(key, title, extras=True):
    more = '''
      <figure><a href="img/hc/diary-%s.webp"><img src="img/hc/diary-%s.webp" width="16" height="9" alt="A grey &amp; empty room"></a>
        <figcaption><b>Fig. 1</b><span>Caption.</span></figcaption></figure>
      <ul class="nums" aria-label="This week in numbers"><li><b>554</b>Grey boxes</li><li><b>15<i>s</i></b>Attackers to site</li></ul>
      <blockquote>Great feature if you&rsquo;re a ghost.</blockquote>
      <p class="next"><span class="dot" aria-hidden="true"></span><span>Next entry: <b>making a rifle kick</b></span></p>
      <p class="sig"><img src="img/hc/team-gianni.webp" width="640" height="640" alt=""><span><b>Gianni</b>Lead Developer</span></p>''' % (key, key)
    return '''<article class="entry rv" id="%s">
      <p class="meta"><span class="no">%s</span><time datetime="2026-12-17">17 December 2026</time><span class="len">2 min read</span></p>
      <div class="body"><ul class="tags" aria-label="Topics"><li>Map</li><li>Bugs</li></ul>
      <h2>%s</h2>
      <p class="first">First line, with an <em>accent</em> &amp; an @everyone.</p>
      <p>Second paragraph.</p>%s</div></article>''' % (key, key, title, more if extras else "")


def page(*articles):
    return "<html><body><main>%s</main></body></html>" % "\n".join(articles)


def test_entries_are_read_from_the_page():
    entries = diary.parse(page(article("002", "Making a rifle kick"), article("001", "Grey boxes", extras=False)), SITE)
    assert [e["id"] for e in entries] == ["002", "001"]
    e = entries[0]
    assert e["title"] == "Making a rifle kick" and e["date"] == "2026-12-17" and e["minutes"] == 2
    assert e["tags"] == ["Map", "Bugs"] and e["lead"] == "First line, with an accent & an @everyone."
    assert e["nums"] == [("554", "Grey boxes"), ("15s", "Attackers to site")]
    assert e["quote"] == "Great feature if you\u2019re a ghost." and e["next"] == "Next entry: making a rifle kick"
    assert (e["author"], e["role"]) == ("Gianni", "Lead Developer")
    assert e["portrait"] == SITE + "/img/hc/team-gianni.webp"
    assert e["images"] == [(SITE + "/img/hc/diary-002.webp", "A grey & empty room")]
    assert e["url"] == SITE + "/updates#002"
    assert e["excerpt"] == ["First line, with an *accent* & an @everyone.", "Second paragraph."]
    assert e["nums_title"] == "This week in numbers" and e["next_md"] == "Next entry: **making a rifle kick**"
    bare = entries[1]
    assert bare["nums"] == [] and bare["quote"] == "" and bare["images"] == [] and bare["portrait"] == ""
    assert diary.parse('<article id="9" class="rv entry"><h2>T</h2></article>', SITE)[0]["id"] == "9"
    assert diary.parse('<article class="entry"><h2>No id</h2></article>', SITE) == [] and diary.parse("", SITE) == []
    assert diary.load("/nonexistent", SITE) == [] and diary.load("/tmp", SITE, "../etc/passwd") == []


def test_markdown_from_the_page_is_kept_or_escaped():
    assert diary._md("<b>a</b> <b>b</b> x_y *z* <i>it</i>") == "**a b** x\\_y \\*z\\* *it*"
    assert diary._md("# no heading") == "\\# no heading" and diary._md("3. no list") == "3\\. no list"
    assert diary._md("<img src=x><br>plain") == "plain"
    body = '<pre>code</pre><p class="first rv">One.</p><p class="meta">skip</p><p>Two.</p><p>%s</p>' % ("x " * 400)
    assert diary._excerpt(body) == ["One.", "Two."]                    # a paragraph that would overflow is left out
    ex = diary._excerpt("<p>%s</p><p>Two.</p>" % ("<b>w</b> x " * 400))
    assert len(ex) == 1 and len(ex[0]) == 750 and ex[0].endswith("\u2026") and "**" not in ex[0]
    assert diary._excerpt("<p>%s</p><p>Two.</p>" % ("x" * 120), want=100) == ["x" * 120]


def test_the_card_for_the_first_entry():
    e = diary.parse(page(article("001", "Grey *boxes*")), SITE)[0]
    texts = [c["content"] for c in walk(diary.layout(e).to_components()) if c.get("type") == 10]
    assert texts[0].startswith("-# DEV DIARY  \u00b7  ENTRY 001\n# Grey \\*boxes\\*\n-# 17 December 2026")
    assert texts[1] == "First line, with an *accent* & an @everyone.\n\nSecond paragraph."
    assert texts[2] == "> ### \u201cGreat feature if you\u2019re a ghost.\u201d"
    assert texts[3] == "-# THIS WEEK IN NUMBERS\n**554** grey boxes\u2003\u00b7\u2003**15s** attackers to site"
    assert texts[4].endswith("\u25b8 Next entry: **making a rifle kick**")


def test_card_stays_inside_discords_limits():
    for extras in (True, False):
        e = diary.parse(page(article("001", "T" * 400, extras)), SITE)[0]
        e["lead"] = "x" * 5000
        e["excerpt"] = ["y" * 5000]
        e["quote"] = "q" * 5000
        comps = diary.layout(e, "<@&5>").to_components()
        text = json.dumps(comps)
        assert comps[0]["content"] == "<@&5>" and comps[1]["type"] == 17
        assert sum(len(c.get("content", "")) for c in walk(comps)) < 4000
        assert "DEV DIARY" in text and SITE + "/updates#001" in text
        assert len(list(walk(comps))) <= 40
    assert diary.layout(e).to_components()[0]["type"] == 17           # no ping, no line above the card


def walk(comps):
    for c in comps:
        yield c
        yield from walk(c.get("components") or [])
        if c.get("accessory"):
            yield c["accessory"]


def make(tmp_path, *articles):
    (tmp_path / "updates.html").write_text(page(*articles), encoding="utf-8")
    cfg = make_cfg(channels={"status": 10, "devlog": 60}, devlog={"site_root": str(tmp_path)})
    ch = FakeChannel(60)
    bot = FakeBot(cfg, {60: ch})
    cog = news.News.__new__(news.News)
    cog.bot, cog.cfg = bot, cfg
    return cog, bot, ch


def test_first_run_posts_only_the_newest_then_each_new_entry_once(tmp_path):
    cog, bot, ch = make(tmp_path, article("002", "Two"), article("001", "One"))
    run(cog.check_diary())
    assert len(ch.sent) == 1 and "# Two" in json.dumps(ch.sent[0].kwargs["view"].to_components())
    assert sorted(bot.store.get("diary_seen")) == ["001", "002"]
    run(cog.check_diary())
    assert len(ch.sent) == 1                                          # nothing new, nothing posted
    (tmp_path / "updates.html").write_text(page(article("004", "Four"), article("003", "Three"), article("002", "Two"),
                                                article("001", "One")), encoding="utf-8")
    run(cog.check_diary())
    titles = [json.dumps(m.kwargs["view"].to_components()) for m in ch.sent]
    assert len(ch.sent) == 3 and "# Three" in titles[1] and "# Four" in titles[2]      # oldest first
    assert ch.sent[0].kwargs["allowed_mentions"].everyone is False


def test_no_channel_means_it_waits(tmp_path):
    cog, bot, ch = make(tmp_path, article("001", "One"))
    bot.channels.clear()
    run(cog.check_diary())
    assert bot.store.get("diary_seen") is None                        # still unposted, tried again next time
    bot.channels[60] = ch
    run(cog.check_diary())
    assert len(ch.sent) == 1
