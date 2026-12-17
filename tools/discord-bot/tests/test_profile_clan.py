"""Bot 1.6.2: /profile shows the player's clan from their public account profile (accounts 1.7.4)."""

import asyncio

from tcpbot import embeds
from tcpbot.sources import AccountsAPI, AccountsRefused

SITE = "https://hardcovergame.com"


def test_clan_line_shapes():
    c = {"tag": "OWL", "showTag": True, "name": "Night Owls", "role": "officer"}
    assert embeds.clan_line(SITE, c) == "Clan · [OWL Night Owls](https://hardcovergame.com/clans?tag=OWL) · Officer"
    hidden = dict(c, showTag=False, name="Clan under review", role="recruit")
    assert embeds.clan_line(SITE, hidden) == "Clan · [Clan under review](https://hardcovergame.com/clans?tag=OWL) · Recruit"
    tricky = dict(c, name="Owls](https://evil.example) *x*", role="boss")
    line = embeds.clan_line(SITE, tricky)
    assert "evil.example)" not in line.split("](")[0] and line.count("](") == 1 and line.endswith("?tag=OWL)")
    assert embeds.clan_line(SITE, None) == "" and embeds.clan_line(SITE, {"tag": "!!", "name": "X"}) == ""
    assert embeds.clan_line(SITE, {"tag": "OWL", "name": ""}) == ""


class FakeAccounts(AccountsAPI):
    def __init__(self, answers):
        super().__init__(None, "http://x", "token")
        self.answers, self.calls = answers, []

    async def _call(self, method, path, body=None):
        self.calls.append(path)
        a = self.answers.get(path.split("?")[0])
        if isinstance(a, Exception):
            raise a
        return a(path) if callable(a) else a


def test_clan_of_player_lookup_and_cache():
    clan = {"tag": "OWL", "showTag": True, "name": "Night Owls", "role": "member"}
    api = FakeAccounts({"/api/account/names.json": {"pid1": "Al ice"},
                        "/api/account/profile": lambda path: {"name": "Al ice", "clan": clan if "Al%20ice" in path else None}})
    assert asyncio.run(api.clan_of_player("pid1")) == clan
    assert asyncio.run(api.clan_of_player("nobody")) is None
    assert api.calls.count("/api/account/names.json") == 1          # names are cached
    api.answers["/api/account/profile"] = AccountsRefused("No public profile with that name.", 404)
    assert asyncio.run(api.clan_of_player("pid1")) is None
    api.answers["/api/account/profile"] = {"name": "Al ice", "clan": None}
    assert asyncio.run(api.clan_of_player("pid1")) is None
