"""Image cards and emoji art: they must always draw, whatever the data looks like."""

import io

from PIL import Image

from tcpbot import cards

from test_embeds import stats  # noqa: F401  (fixture)

PNG = b"\x89PNG\r\n\x1a\n"


def size(data):
    return Image.open(io.BytesIO(data)).size


def test_cards_draw_with_real_and_empty_data(stats, tmp_path):
    board = stats.leaderboard()
    p = stats.player(board["players"][0]["id"])
    for data in (cards.profile_card(p, str(tmp_path)), cards.leaderboard_card(board),
                 cards.leaderboard_card({"players": []}, "kd", "30d")):
        assert data[:8] == PNG and size(data)[0] == 1200
    bare = dict(p, weapons=[], recent=[], position=None, name="^1" + "W" * 60)
    assert size(cards.profile_card(bare)) == (1200, 630)
    row = stats.recent()["matches"][0]
    assert cards.match_card(row, stats.match(row["id"]))[:8] == PNG
    assert cards.match_card(row, None)[:8] == PNG
    assert size(cards.banner()) == (1200, 480)


def test_icons_fit_discord_limits():
    icons = cards.icon_set()
    assert {"hc_rank_enlisted", "hc_rank_general", "hc_specops", "hc_insurgents", "hc_live", "hc_medal1",
            "hc_mvp"} <= set(icons)
    assert not any(n.startswith("tcp_") for n in icons)
    for name, img in icons.items():
        assert 2 <= len(name) <= 32 and name.replace("_", "").isalnum()
        assert img.size == (128, 128)
        assert len(cards.png(img)) < 256 * 1024


def test_insignia_follow_the_level_ladder():
    assert cards.insignia_key(1) == "rank_enlisted" and cards.insignia_key(5) == "rank_nco"
    assert cards.insignia_key(14) == "rank_officer" and cards.insignia_key(21) == "rank_general"
    assert cards.insignia_key(99) == "rank_general" and cards.insignia_key(0) == "rank_enlisted"
    assert {"hc_" + cards.insignia_key(n) for n in range(1, 22)} <= set(cards.icon_set())
    assert cards.insignia(7, 64).size == (64, 64)
