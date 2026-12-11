/* TrueCombat: Platinum website: shared script for every page (English and Dutch).
   Sections opt in with data attributes:
     [data-download]              download buttons, pointed at the newest release's installer or, from 0.42.2 on, its launcher
     [data-releases="5"|"all"]    patch notes from GitHub Releases (static HTML stays as fallback)
     [data-servers="5"|"all"]     live server list from the bridge (tools/server-bridge)
     [data-leaderboard]           leaderboards from the bridge (rows link to player?id=)
     [data-player]                player profile page (player?id=<player id>)
     [data-gallery]               screenshot grid with filter tabs and a lightbox (media page)
     [data-yt]                    click-to-play YouTube embed (privacy-enhanced, nothing loads before a click)
     [data-trailer-open]          plays the trailer in a lightbox over the page, same privacy-enhanced embed
     [data-compare] [data-post-filter] [data-rail] [data-toc] [data-copy-link]   devlog sliders, archive filter and search, updates rail, contents list, reading bar, picture zoom, copy link
     [data-post] [data-rate] [data-post-stat]             devlog reads and star ratings (tools/server-bridge/tcp_devlog.py, no cookies)
     [data-cmt] [data-post-cmts]                          devlog comments and comment counts (tools/accounts/tcp_comments.py)
     [data-clans] [data-acct-clan]                       clan directory and pages, the account page's clan card (tools/accounts/tcp_clans.py)
     [data-search-open]           opens the site search (also Ctrl+K and /), index in js/search-<lang>.json
   Every page also sends one cookie-free page view, and download clicks, to tools/server-bridge/tcp_insights.py
   (no cookies, nothing stored in the browser; skipped for Global Privacy Control and Do Not Track).
   Set TCP_API to the bridge's public https URL once it is hosted. Empty means "offline". */
var TCP_API = 'https://api.truecombat.eu';

(function () {
  var lang = (document.documentElement.lang || 'en').slice(0, 2);
  var DICT = {
    en: {
      months: ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],
      latest: 'Latest', kindSetupLong: 'Windows installer', kindSetup: 'Installer', kindLauncherLong: 'Windows launcher', kindLauncher: 'Launcher', kindZip: 'Full game, zip', offline: 'Master server offline', online: 'Online', loading: 'Checking…',
      noServersOffline: 'The live server list is unreachable right now. The Servers tab in the launcher shows the same list.',
      wkEye: 'Weekly highlights', wkTitle7: 'This week on the servers', wkTitle30: 'This month on the servers', wkSub7: 'Last 7 days. Verified matches against real players.', wkSub30: 'Last 30 days. Verified matches against real players.', wkMatches: 'Matches', wkPlayers: 'Players', wkNew: 'New players', wkKills: 'Kills', wkHs: 'Headshots', wkHours: 'Hours played', wkPotw: 'Player of the week', wkPotm: 'Player of the month', wkXp: '{n} XP from {m} matches', wkProfile: 'View profile', wkBest: 'Top performance', wkBestV: '{k} kills on {map}', wkReport: 'Match report', wkMostKills: 'Most kills', wkClimb: 'Biggest climb', wkClimbV: '+{n} rating', wkWins: 'Most wins', wkWinsV: '{n} wins', wkKillsV: '{n} kills', wkKd: 'Best K/D', wkActive: 'Most active', wkWeapon: 'Weapon of the week', wkWeaponM: 'Weapon of the month', wkWeaponV: '{k} kills · {h} headshots', wkMap: 'Busiest map', wkMatchesN: '{n} matches', wkBoards: 'Full leaderboards',
      moreNotes: 'Show the full notes', topAll: 'All time', top30: 'Last 30 days', cmpAdd: 'Compare', cmpOn: 'Comparing', cmpTitle: 'Compare weapons', cmpHint: 'Pick up to three weapons to compare.', cmpClear: 'Clear', cmpDmg: 'Damage per hit', cmpRpm: 'Fire rate', cmpDps: 'Damage per second', cmpMag: 'Magazine', cmpEmpty: 'Time to empty', cmpReload: 'Full reload', cmpPellets: 'pellets', cmpNote: 'Body hits before range and armour. Shotguns count every pellet.', lessNotes: 'Show less', relMajor: 'Major update', relPatch: 'Patch', chg1: '{n} change', chgN: '{n} changes', rnTools: 'Search and filter the patch notes', rnSearch: 'Search the patch notes', rnClear: 'Clear the search', rnShow: 'Show', rnAll: 'All', rnFixes: 'Fixes', rnKnown: 'Known issues', rnMatch1: '1 match', rnMatchN: '{n} matches', rnIn1: 'in 1 release', rnInN: 'in {r} releases', rnNone: 'Nothing in the patch notes matches that.', rnJump: 'Jump to a version', rnVersions: 'Versions', rnExpand: 'Expand all', rnCollapse: 'Collapse all', relCopyLink: 'Copy link to this release', liveNow: '{p} playing on {s} servers right now', liveIdle: '{s} servers online right now',
      noServers: 'Nobody is hosting a public server right now. Host one from the launcher with List publicly switched on.',
      players: 'players', servers: 'servers', password: 'Password', ranked: 'Ranked', unranked: 'Unranked', rankedTip: 'Matches count toward the leaderboards', need1: 'Needs 1 player', needN: 'Needs {n} players', needTip: 'A player left mid-match. Fill in now and you cannot lose rating this match.', unrankedTip: 'Matches do not count toward the leaderboards', bot: 'bot', bots: 'bots', copy: 'Copy address', copied: 'Copied', verified: 'Verified', verifiedTip: 'Checked by the TrueCombat: Platinum team', eac: 'Anti-cheat', eacTip: 'Protected by Easy Anti-Cheat', eacReqTip: 'Protected by Easy Anti-Cheat. Required to join.', joinBtn: 'Join',
      updated: 'Updated', join: 'In the launcher: Servers → Join by address',
      lbEmpty: 'No ranked matches yet. Leaderboards fill in once public servers report their matches.',
      lbOffline: 'The leaderboards are temporarily unavailable. Please check back in a few minutes.',
      soon: 'Coming soon', matches: 'matches', rating: 'Rating', peak: 'Peak', kd: 'K/D', headshots: 'Headshots', wins: 'Wins', played: 'Played', accuracy: 'Accuracy',
      xpTo: 'XP to', topRank: 'Highest rank reached', weapons: 'Weapons', recent: 'Recent matches', close: 'Close', notRanked: 'Not ranked yet: finish a match to get ranked.',
      position: 'Position', noPlayer: 'No player found with that name.', unknownPlayer: 'This player has no recorded matches yet.', won: 'Win', lost: 'Loss', hours: 'h', minutes: 'min',
      play: 'Play the trailer', notesFailed: 'GitHub could not be reached. Showing the notes built into this page.',
      kills: 'Kills', deaths: 'Deaths', winRate: 'Win rate', damage: 'Damage', objectives: 'Objectives', roundsWon: 'Rounds won', teamKills: 'Team kills',
      profile: 'Player profile', firstSeen: 'First seen', lastSeen: 'Last seen', copyLink: 'Copy profile link', linkCopied: 'Link copied',
      trendShort: 'Rating history appears after two rated matches.', lastN: 'Last {n} matches', found: '{n} found',
      apiOffline: 'Player stats are offline right now. Please try again in a few minutes.', screenshots: 'screenshots',
      specops: 'SpecOps', terrorists: 'Terrorists', draw: 'Draw', wins_: '{t} win', mvp: 'MVP', score: 'Score', ping: 'Ping', player: 'Player',
      emptyBoard: 'Only bots on the server right now. Join in and take their place.', justNow: 'just now', minAgo: '{n} min ago', hAgo: '{n} h ago', dAgo: '{n} d ago',
      rounds: 'rounds', noResults: 'No completed matches yet. Results appear here the moment a ranked match ends.', resultsOffline: 'Match results are unavailable right now.',
      matchReport: 'Match report', matchOn: '{mode} on {map}', matchCopy: 'Copy match link', topWeapon: 'Top weapon', map: 'Map', mode: 'Mode', length: 'Length', server: 'Server', unknownMatch: 'This match could not be found.', viewMatch: 'Match report', noTeam: 'Players', version: 'Version',
      reads: '{n} reads', read1: '1 read', ratingOf: '{avg} from {n} ratings', topRated: 'Top rated',
      statLeaders: 'Stat leaders', statNote: 'Verified matches with anti-cheat on, against real players only.', scopeAll: 'All verified', scopeRanked: 'Ranked only',
      allMaps: 'All maps', allModes: 'All modes', allWeapons: 'All weapons', p7: '7 days', p30: '30 days', pAll: 'All time', statPick: 'Stat',
      minSample: 'Shows players with at least {n} {what}.', boardEmpty: 'No verified matches for this selection yet.', value: 'Value',
      secCombat: 'Combat', secPlay: 'Playstyle', secObj: 'Objectives and rounds', secHits: 'Where the hits land', secMaps: 'Maps', secModes: 'Modes',
      secRivals: 'Rivals', secActivity: 'Activity', nemesis: 'Nemesis', nemesisTip: 'Killed this player the most', victim: 'Favourite target',
      victimTip: 'This player killed them the most', h2h: 'Head to head', compareWith: 'Compare with another player', h2hKills: 'Kills on each other',
      h2hAgainst: 'Matches as opponents', h2hTogether: 'Matches as teammates', h2hWins: 'Wins against each other', head: 'Head', body: 'Body', legs: 'Legs',
      accNote: 'Accuracy counts matches without bots only. Hit locations count every hit on a real player.', detailEmpty: 'Detailed stats start with version 0.35.0.',
      detailNote: 'Counted from verified matches with anti-cheat on, against real players only. Bots, warm-up and idle time never count.',
      kills_on: '{n} kills', perDay: '{n} matches', less: 'Less', more: 'More', matchesN: '{n} matches', m: 'm',
      s_kills: 'Kills', s_deaths: 'Deaths', s_assists: 'Assists', s_headshots: 'Headshot kills', s_damage: 'Damage dealt', s_damageTaken: 'Damage taken',
      s_kd: 'K/D', s_headshotRate: 'Headshot rate', s_accuracy: 'Accuracy', s_headHitRate: 'Head hits', s_adr: 'Damage per round', s_winRate: 'Win rate',
      s_kpm: 'Kills per minute', s_avgKillDistance: 'Average kill distance', s_longestKill: 'Longest kill', s_bestStreak: 'Best streak',
      s_doubleKills: 'Double kills', s_tripleKills: 'Triple kills', s_quadKills: 'Quad kills', s_openingKills: 'Opening kills', s_openingDeaths: 'Opening deaths',
      s_clutches: 'Clutches won', s_bestClutch: 'Best clutch', s_trades: 'Trade kills', s_revenges: 'Revenge kills', s_knifeKills: 'Knife kills',
      s_grenadeKills: 'Grenade kills', s_aimedKills: 'Aimed kills', s_hipKills: 'Hip-fire kills', s_standKills: 'Standing kills', s_crouchKills: 'Crouching kills',
      s_proneKills: 'Prone kills', s_leanKills: 'Leaning kills', s_airKills: 'Airborne kills', s_objectives: 'Objectives', s_captures: 'Flag captures',
      s_plants: 'Bomb plants', s_defuses: 'Bomb defuses', s_returns: 'Flag returns', s_roundsWon: 'Rounds won', s_roundMvps: 'Round MVPs', s_wins: 'Match wins',
      s_matches: 'Matches', s_timePlayed: 'Time played', s_xp: 'Experience', s_shots: 'Shots', s_hitsAll: 'Hits',
      verified: 'Verified account', noProfile: 'There is no public profile with that name.',
      acctLedeIn: 'Signed in. Link every PC you play on and your record follows you.', acctFree: 'Available.', acctChecking: 'Checking…',
      acctRenameIn: 'You can change your name again in {n} days.', acctRenameNow: 'You can change your name once every 30 days. Your old name stays held for you for 30 days.', acctNameFree: 'Your name was released after a year away and someone else has taken it. Pick a new one below.',
      acctPcs: '{n} of 8', acctLinkedOn: 'linked {d}', acctUnlink: 'Unlink', acctSure: 'Unlink this PC?', acctNoPcs: 'No PC linked yet. Open this page on the PC you play on and press Link this PC.',
      acctLinkOpen: 'Waiting for the launcher. Approve the link there. Nothing happened? Update the launcher, then try again.',
      acctLinkDone: 'This PC is linked. Your record now follows you.', acctLinkExpired: 'The link code expired. Press Link this PC to try again.',
      acctSigninFailed: 'Sign-in did not finish. Please try again.', acctSigninDiscord: 'Discord did not answer. Please try again in a minute.',
      acctSigninSlow: 'Too many sign-ins from here. Please wait a few minutes.', acctOnDiscord: 'on Discord',
      acctPairSignin: 'Sign in to link the PC that showed you this code.', acctPairDone: 'Linked. Go back to your PC: the launcher picks it up within a few seconds.',
      acctPairRefused: 'Refused. That PC was not linked.', acctPairGone: 'This code has expired or was already used. Show the code on your PC again.',
      acctPasskeyNone: 'No passkey yet.', acctPasskeyAdded: 'added {d}', acctPasskeyUsed: 'last used {d}', acctRemove: 'Remove', acctRemoveSure: 'Remove this passkey?',
      acctPasskeyUnsupported: 'This browser does not support passkeys.', acctPasskeyCancelled: 'Cancelled. Nothing was changed.', acctPasskeyName: 'Passkey',
      acctLfsOn: 'Until {t}', acctLfsOff: 'Off', acctPanicSure: 'Press again to unlink every PC', acctPanicDone: 'Every PC is unlinked, your passkeys are removed and you are signed out everywhere.',
      acctBanned: 'Your account is suspended {until}. While it is, your profile is hidden and you cannot link PCs.', acctBannedUntil: 'until {d}', acctBannedForever: 'until further notice',
      acctBannedWhy: 'Reason: {r}', teamTip: 'Member of Team Terminus, the studio behind TrueCombat: Platinum', badgeClean: 'Clean record', badgeTrusted: 'Trusted', badgeCleanTip: 'A month on the servers, 20 matches, no sanction in 90 days',
      badgeTrustedTip: 'Two months and 50 matches with a clean record. Can take a reserved slot on official servers', acctFormerly: 'Formerly {names}',
      lfsLooking: 'Looking for a squad', lfsUntil: 'until {t}', medalsOf: '{n} of {of}', medalEarned: 'earned {d}', medalMatch: 'in this match',
      rivalRecord: '{w} won, {l} lost', shareCard: 'Save share card', shareSaved: 'Saved', shareFor: 'Match report on truecombat.eu',
      cmTitle: 'Comments', cm_new: 'Newest', cm_old: 'Oldest', cm_top: 'Top', cmSort: 'Sort comments', cmAs: 'Commenting as {name}',
      cmPh: 'Add to the conversation', cmReplyPh: 'Write a reply', cmPost: 'Post comment', cmReplyBtn: 'Post reply', cmCancel: 'Cancel', cmSave: 'Save',
      cmHint: 'Plain text, up to 1,000 characters. Keep it civil.', cmFirst: 'Your first comment is checked by our team before it shows. Link a game PC on your account page to skip this.',
      cmGateH: 'Join the conversation', cmGateP: 'Anyone can read the comments. To post, sign in with your free TrueCombat account.', cmSignin: 'Sign in to comment', cmSigninSub: 'With Discord, no email needed',
      cmSignupH: 'One step left', cmSignupP: 'Pick your player name and you can start commenting.', cmSignup: 'Pick a name',
      cmClosed: 'Comments on this post are closed.', cmPaused: 'Your comments are paused until {d}.', cmPausedForever: 'Your comments are paused until further notice.', cmBanned: 'Your account is suspended, so you cannot comment right now.',
      cmRules: 'Comment rules', cmRuleList: ['Be respectful. No insults, harassment or hate.', 'Stay on topic. No spam, advertising or self-promotion.', 'No cheats, exploits or links to them.', 'No personal details, yours or anyone else\u2019s.', 'Moderators hide or remove comments that break these rules and can pause commenting for repeat offenders.'],
      cmEmpty: 'No comments yet. Start the conversation.', cmReply: 'Reply', cmEdit: 'Edit', cmDelete: 'Delete', cmSure: 'Press again to delete', cmReport: 'Report', cmReported: 'Reported',
      cmReportH: 'Report this comment', cm_spam: 'Spam or advertising', cm_abuse: 'Abuse or harassment', cm_cheats: 'Cheats or exploits', cm_other: 'Something else', cmSend: 'Send report',
      cmYou: 'You', cmPinned: 'Pinned', cmEdited: 'edited', cmWait: 'In review', cmHeld: 'Waiting for a moderator. Only you can see it for now.',
      cm_removed: 'This comment was removed by a moderator.', cm_hidden: 'This comment is hidden while our team takes a look.', cm_deleted: 'The author deleted this comment.',
      cmMore: 'Show {n} more comments', cmMore1: 'Show 1 more comment', cmLike: 'Like', cmCount: '{n} comments', cmCount1: '1 comment',
      cmThanksHeld: 'Thanks. Your comment shows once our team has checked it.', cmErr: 'That did not work. Please try again.'
    },
    nl: {
      months: ['jan','feb','mrt','apr','mei','jun','jul','aug','sep','okt','nov','dec'],
      latest: 'Nieuwste', kindSetupLong: 'Windows-installatieprogramma', kindSetup: 'Installatieprogramma', kindLauncherLong: 'Windows-launcher', kindLauncher: 'Launcher', kindZip: 'Volledig spel, zip', offline: 'Masterserver offline', online: 'Online', loading: 'Bezig…',
      noServersOffline: 'De live serverlijst is nu niet bereikbaar. Het tabblad Servers in de launcher toont dezelfde lijst.',
      wkEye: 'Hoogtepunten van de week', wkTitle7: 'Deze week op de servers', wkTitle30: 'Deze maand op de servers', wkSub7: 'Laatste 7 dagen. Geverifieerde potjes tegen echte spelers.', wkSub30: 'Laatste 30 dagen. Geverifieerde potjes tegen echte spelers.', wkMatches: 'Potjes', wkPlayers: 'Spelers', wkNew: 'Nieuwe spelers', wkKills: 'Kills', wkHs: 'Headshots', wkHours: 'Uren gespeeld', wkPotw: 'Speler van de week', wkPotm: 'Speler van de maand', wkXp: '{n} XP uit {m} potjes', wkProfile: 'Bekijk profiel', wkBest: 'Topprestatie', wkBestV: '{k} kills op {map}', wkReport: 'Matchverslag', wkMostKills: 'Meeste kills', wkClimb: 'Grootste stijger', wkClimbV: '+{n} rating', wkWins: 'Meeste overwinningen', wkWinsV: '{n} overwinningen', wkKillsV: '{n} kills', wkKd: 'Beste K/D', wkActive: 'Meest actief', wkWeapon: 'Wapen van de week', wkWeaponM: 'Wapen van de maand', wkWeaponV: '{k} kills · {h} headshots', wkMap: 'Drukste map', wkMatchesN: '{n} potjes', wkBoards: 'Alle ranglijsten',
      moreNotes: 'Toon alle notities', topAll: 'Altijd', top30: 'Laatste 30 dagen', cmpAdd: 'Vergelijk', cmpOn: 'Vergeleken', cmpTitle: 'Wapens vergelijken', cmpHint: 'Kies tot drie wapens om te vergelijken.', cmpClear: 'Wissen', cmpDmg: 'Schade per treffer', cmpRpm: 'Vuursnelheid', cmpDps: 'Schade per seconde', cmpMag: 'Magazijn', cmpEmpty: 'Tijd tot leeg', cmpReload: 'Volledig herladen', cmpPellets: 'hagels', cmpNote: 'Rompschoten, voor afstand en bepantsering. Bij hagelgeweren telt elke hagel mee.', lessNotes: 'Minder tonen', relMajor: 'Grote update', relPatch: 'Patch', chg1: '{n} wijziging', chgN: '{n} wijzigingen', rnTools: 'Patchnotes doorzoeken en filteren', rnSearch: 'Zoek in de patchnotes', rnClear: 'Zoekopdracht wissen', rnShow: 'Toon', rnAll: 'Alles', rnFixes: 'Oplossingen', rnKnown: 'Bekende problemen', rnMatch1: '1 resultaat', rnMatchN: '{n} resultaten', rnIn1: 'in 1 release', rnInN: 'in {r} releases', rnNone: 'Niets in de patchnotes komt overeen.', rnJump: 'Ga naar een versie', rnVersions: 'Versies', rnExpand: 'Alles openen', rnCollapse: 'Alles sluiten', relCopyLink: 'Link naar deze release kopiëren', liveNow: '{p} spelers op {s} servers op dit moment', liveIdle: '{s} servers nu online',
      noServers: 'Er host nu niemand een publieke server. Host er zelf een vanuit de launcher met Openbaar tonen aan.',
      players: 'spelers', servers: 'servers', password: 'Wachtwoord', ranked: 'Ranked', unranked: 'Unranked', rankedTip: 'Potjes tellen mee voor de ranglijsten', need1: 'Zoekt 1 speler', needN: 'Zoekt {n} spelers', needTip: 'Er is iemand vertrokken tijdens het potje. Val nu in en je kunt deze match geen rating verliezen.', unrankedTip: 'Potjes tellen niet mee voor de ranglijsten', bot: 'bot', bots: 'bots', copy: 'Adres kopiëren', copied: 'Gekopieerd', verified: 'Geverifieerd', verifiedTip: 'Gecontroleerd door het TrueCombat: Platinum-team', eac: 'Anti-cheat', eacTip: 'Beschermd door Easy Anti-Cheat', eacReqTip: 'Beschermd door Easy Anti-Cheat. Verplicht om te joinen.', joinBtn: 'Joinen',
      updated: 'Bijgewerkt', join: 'In de launcher: Servers → Verbinden met adres',
      lbEmpty: 'Nog geen gerankte potjes. De ranglijsten vullen zich zodra publieke servers hun potjes doorgeven.',
      lbOffline: 'De ranglijsten zijn tijdelijk niet beschikbaar. Probeer het over een paar minuten opnieuw.',
      soon: 'Binnenkort', matches: 'potjes', rating: 'Rating', peak: 'Hoogste', kd: 'K/D', headshots: 'Headshots', wins: 'Winst', played: 'Gespeeld', accuracy: 'Trefzekerheid',
      xpTo: 'XP tot', topRank: 'Hoogste rang bereikt', weapons: 'Wapens', recent: 'Laatste potjes', close: 'Sluiten', notRanked: 'Nog niet gerankt: speel een potje uit.',
      position: 'Positie', noPlayer: 'Geen speler met die naam gevonden.', unknownPlayer: 'Van deze speler zijn nog geen potjes bekend.', won: 'Winst', lost: 'Verlies', hours: 'u', minutes: 'min',
      play: 'Speel de trailer af', notesFailed: 'GitHub was niet bereikbaar. Je ziet de notities die in deze pagina zitten.',
      kills: 'Kills', deaths: 'Doden', winRate: 'Winstpercentage', damage: 'Schade', objectives: 'Doelen', roundsWon: 'Rondes gewonnen', teamKills: 'Teamkills',
      profile: 'Spelersprofiel', firstSeen: 'Eerst gezien', lastSeen: 'Laatst gezien', copyLink: 'Profiellink kopiëren', linkCopied: 'Link gekopieerd',
      trendShort: 'Het ratingverloop verschijnt na twee gerankte potjes.', lastN: 'Laatste {n} potjes', found: '{n} gevonden',
      apiOffline: 'De spelersstatistieken zijn nu offline. Probeer het over een paar minuten opnieuw.', screenshots: 'screenshots',
      specops: 'SpecOps', terrorists: 'Terroristen', draw: 'Gelijkspel', wins_: '{t} winnen', mvp: 'MVP', score: 'Score', ping: 'Ping', player: 'Speler',
      emptyBoard: 'Alleen bots op de server. Doe mee en neem hun plek in.', justNow: 'zojuist', minAgo: '{n} min geleden', hAgo: '{n} u geleden', dAgo: '{n} d geleden',
      rounds: 'rondes', noResults: 'Nog geen voltooide potjes. Uitslagen verschijnen hier zodra een gerankt potje eindigt.', resultsOffline: 'Uitslagen zijn nu niet beschikbaar.',
      matchReport: 'Wedstrijdverslag', matchOn: '{mode} op {map}', matchCopy: 'Link naar dit potje kopiëren', topWeapon: 'Beste wapen', map: 'Map', mode: 'Modus', length: 'Duur', server: 'Server', unknownMatch: 'Dit potje is niet gevonden.', viewMatch: 'Wedstrijdverslag', noTeam: 'Spelers', version: 'Versie',
      reads: '{n} keer gelezen', read1: '1 keer gelezen', ratingOf: '{avg} uit {n} beoordelingen', topRated: 'Best beoordeeld',
      statLeaders: 'Toppers per stat', statNote: 'Geverifieerde potjes met anti-cheat aan, alleen tegen echte spelers.', scopeAll: 'Alle geverifieerde', scopeRanked: 'Alleen ranked',
      allMaps: 'Alle maps', allModes: 'Alle modi', allWeapons: 'Alle wapens', p7: '7 dagen', p30: '30 dagen', pAll: 'Altijd', statPick: 'Stat',
      minSample: 'Toont spelers met minstens {n} {what}.', boardEmpty: 'Nog geen geverifieerde potjes voor deze keuze.', value: 'Waarde',
      secCombat: 'Gevecht', secPlay: 'Speelstijl', secObj: 'Doelen en rondes', secHits: 'Waar de treffers landen', secMaps: 'Maps', secModes: 'Modi',
      secRivals: 'Rivalen', secActivity: 'Activiteit', nemesis: 'Aartsvijand', nemesisTip: 'Schakelde deze speler het vaakst uit', victim: 'Favoriete doelwit',
      victimTip: 'Werd het vaakst door deze speler uitgeschakeld', h2h: 'Onderling', compareWith: 'Vergelijk met een andere speler', h2hKills: 'Kills op elkaar',
      h2hAgainst: 'Potjes als tegenstanders', h2hTogether: 'Potjes als teamgenoten', h2hWins: 'Winst tegen elkaar', head: 'Hoofd', body: 'Romp', legs: 'Benen',
      accNote: 'Trefzekerheid telt alleen potjes zonder bots. Trefferzones tellen elke treffer op een echte speler.', detailEmpty: 'Gedetailleerde statistieken starten met versie 0.35.0.',
      detailNote: 'Geteld uit geverifieerde potjes met anti-cheat aan, alleen tegen echte spelers. Bots, opwarmen en stilstaan tellen nooit mee.',
      kills_on: '{n} kills', perDay: '{n} potjes', less: 'Minder', more: 'Meer', matchesN: '{n} potjes', m: 'm',
      s_kills: 'Kills', s_deaths: 'Doden', s_assists: 'Assists', s_headshots: 'Headshotkills', s_damage: 'Schade gedaan', s_damageTaken: 'Schade opgelopen',
      s_kd: 'K/D', s_headshotRate: 'Headshotpercentage', s_accuracy: 'Trefzekerheid', s_headHitRate: 'Hoofdtreffers', s_adr: 'Schade per ronde', s_winRate: 'Winstpercentage',
      s_kpm: 'Kills per minuut', s_avgKillDistance: 'Gemiddelde killafstand', s_longestKill: 'Langste kill', s_bestStreak: 'Beste reeks',
      s_doubleKills: 'Dubbele kills', s_tripleKills: 'Driedubbele kills', s_quadKills: 'Viervoudige kills', s_openingKills: 'Openingskills', s_openingDeaths: 'Eerste gesneuveld',
      s_clutches: 'Clutches gewonnen', s_bestClutch: 'Beste clutch', s_trades: 'Tradekills', s_revenges: 'Wraakkills', s_knifeKills: 'Meskills',
      s_grenadeKills: 'Granaatkills', s_aimedKills: 'Kills met richten', s_hipKills: 'Kills vanuit de heup', s_standKills: 'Staand', s_crouchKills: 'Gehurkt',
      s_proneKills: 'Liggend', s_leanKills: 'Leunend', s_airKills: 'In de lucht', s_objectives: 'Doelen', s_captures: 'Vlaggen veroverd',
      s_plants: 'Bommen geplaatst', s_defuses: 'Bommen ontmanteld', s_returns: 'Vlaggen teruggebracht', s_roundsWon: 'Rondes gewonnen', s_roundMvps: 'Ronde-MVP', s_wins: 'Potjes gewonnen',
      s_matches: 'Potjes', s_timePlayed: 'Speeltijd', s_xp: 'Ervaring', s_shots: 'Schoten', s_hitsAll: 'Treffers',
      verified: 'Geverifieerd account', noProfile: 'Er is geen openbaar profiel met die naam.',
      acctLedeIn: 'Je bent aangemeld. Koppel elke pc waarop je speelt en je record gaat overal mee.', acctFree: 'Beschikbaar.', acctChecking: 'Bezig met controleren…',
      acctRenameIn: 'Je kunt je naam over {n} dagen opnieuw wijzigen.', acctRenameNow: 'Je kunt je naam één keer per 30 dagen wijzigen. Je oude naam blijft 30 dagen voor je vastgehouden.', acctNameFree: 'Je naam is na een jaar afwezigheid vrijgegeven en iemand anders heeft hem genomen. Kies hieronder een nieuwe.',
      acctPcs: '{n} van 8', acctLinkedOn: 'gekoppeld op {d}', acctUnlink: 'Ontkoppelen', acctSure: 'Deze pc ontkoppelen?', acctNoPcs: 'Nog geen pc gekoppeld. Open deze pagina op de pc waarop je speelt en kies Deze pc koppelen.',
      acctLinkOpen: 'Wachten op de launcher. Keur de koppeling daar goed. Gebeurt er niets? Werk de launcher bij en probeer opnieuw.',
      acctLinkDone: 'Deze pc is gekoppeld. Je record gaat nu overal mee.', acctLinkExpired: 'De koppelcode is verlopen. Kies Deze pc koppelen om opnieuw te proberen.',
      acctSigninFailed: 'Aanmelden is niet gelukt. Probeer het opnieuw.', acctSigninDiscord: 'Discord gaf geen antwoord. Probeer het over een minuut opnieuw.',
      acctSigninSlow: 'Te veel aanmeldingen vanaf hier. Wacht een paar minuten.', acctOnDiscord: 'op Discord',
      acctPairSignin: 'Meld je aan om de pc te koppelen die je deze code toonde.', acctPairDone: 'Gekoppeld. Ga terug naar je pc: de launcher pikt het binnen een paar seconden op.',
      acctPairRefused: 'Geweigerd. Die pc is niet gekoppeld.', acctPairGone: 'Deze code is verlopen of al gebruikt. Toon de code op je pc opnieuw.',
      acctPasskeyNone: 'Nog geen passkey.', acctPasskeyAdded: 'toegevoegd op {d}', acctPasskeyUsed: 'laatst gebruikt op {d}', acctRemove: 'Verwijderen', acctRemoveSure: 'Deze passkey verwijderen?',
      acctPasskeyUnsupported: 'Deze browser ondersteunt geen passkeys.', acctPasskeyCancelled: 'Geannuleerd. Er is niets gewijzigd.', acctPasskeyName: 'Passkey',
      acctLfsOn: 'Tot {t}', acctLfsOff: 'Uit', acctPanicSure: 'Druk nogmaals om elke pc te ontkoppelen', acctPanicDone: 'Elke pc is ontkoppeld, je passkeys zijn verwijderd en je bent overal afgemeld.',
      acctBanned: 'Je account is geschorst {until}. Zolang dat duurt is je profiel verborgen en kun je geen pc koppelen.', acctBannedUntil: 'tot {d}', acctBannedForever: 'tot nader bericht',
      acctBannedWhy: 'Reden: {r}', teamTip: 'Lid van Team Terminus, de studio achter TrueCombat: Platinum', badgeClean: 'Schoon blazoen', badgeTrusted: 'Vertrouwd', badgeCleanTip: 'Een maand op de servers, 20 potjes, geen sanctie in 90 dagen',
      badgeTrustedTip: 'Twee maanden en 50 potjes met een schoon blazoen. Mag een gereserveerde plek innemen op officiële servers', acctFormerly: 'Voorheen {names}',
      lfsLooking: 'Op zoek naar een squad', lfsUntil: 'tot {t}', medalsOf: '{n} van {of}', medalEarned: 'behaald op {d}', medalMatch: 'in dit potje',
      rivalRecord: '{w} gewonnen, {l} verloren', shareCard: 'Deelkaart opslaan', shareSaved: 'Opgeslagen', shareFor: 'Wedstrijdverslag op truecombat.eu',
      cmTitle: 'Reacties', cm_new: 'Nieuwste', cm_old: 'Oudste', cm_top: 'Populair', cmSort: 'Reacties sorteren', cmAs: 'Je reageert als {name}',
      cmPh: 'Praat mee', cmReplyPh: 'Schrijf een antwoord', cmPost: 'Plaats reactie', cmReplyBtn: 'Plaats antwoord', cmCancel: 'Annuleren', cmSave: 'Opslaan',
      cmHint: 'Platte tekst, tot 1.000 tekens. Hou het netjes.', cmFirst: 'Je eerste reactie wordt door ons team nagekeken voor ze verschijnt. Koppel een game-pc op je accountpagina om dat over te slaan.',
      cmGateH: 'Praat mee', cmGateP: 'Iedereen kan de reacties lezen. Om zelf te reageren meld je je aan met je gratis TrueCombat-account.', cmSignin: 'Aanmelden om te reageren', cmSigninSub: 'Met Discord, geen e-mail nodig',
      cmSignupH: 'Nog één stap', cmSignupP: 'Kies je spelersnaam en je kunt meteen reageren.', cmSignup: 'Kies een naam',
      cmClosed: 'Reageren op dit artikel is gesloten.', cmPaused: 'Je kunt weer reageren vanaf {d}.', cmPausedForever: 'Je kunt tot nader bericht niet reageren.', cmBanned: 'Je account is geschorst, dus je kunt nu niet reageren.',
      cmRules: 'Regels voor reacties', cmRuleList: ['Wees respectvol. Geen beledigingen, intimidatie of haat.', 'Blijf bij het onderwerp. Geen spam, reclame of zelfpromotie.', 'Geen cheats, exploits of links ernaar.', 'Geen persoonlijke gegevens, niet van jezelf en niet van anderen.', 'Moderators verbergen of verwijderen reacties die deze regels breken en kunnen wie dat blijft doen een reactiepauze geven.'],
      cmEmpty: 'Nog geen reacties. Begin jij het gesprek?', cmReply: 'Antwoorden', cmEdit: 'Bewerken', cmDelete: 'Verwijderen', cmSure: 'Druk nogmaals om te verwijderen', cmReport: 'Melden', cmReported: 'Gemeld',
      cmReportH: 'Deze reactie melden', cm_spam: 'Spam of reclame', cm_abuse: 'Belediging of intimidatie', cm_cheats: 'Cheats of exploits', cm_other: 'Iets anders', cmSend: 'Melding versturen',
      cmYou: 'Jij', cmPinned: 'Vastgezet', cmEdited: 'bewerkt', cmWait: 'In controle', cmHeld: 'Wacht op een moderator. Voorlopig zie alleen jij deze reactie.',
      cm_removed: 'Deze reactie is verwijderd door een moderator.', cm_hidden: 'Deze reactie is verborgen terwijl ons team ze bekijkt.', cm_deleted: 'De schrijver heeft deze reactie verwijderd.',
      cmMore: 'Toon nog {n} reacties', cmMore1: 'Toon nog 1 reactie', cmLike: 'Leuk', cmCount: '{n} reacties', cmCount1: '1 reactie',
      cmThanksHeld: 'Bedankt. Je reactie verschijnt zodra ons team ze heeft nagekeken.', cmErr: 'Dat lukte niet. Probeer het opnieuw.',
      cmErr400: 'Controleer je reactie: minstens 2 en hoogstens 1.000 tekens.', cmErr403: 'Dat kan nu niet met jouw account.', cmErr409: 'Dat kan niet meer. Vernieuw de pagina en probeer opnieuw.', cmErr429: 'Even rustig aan. Probeer het zo meteen opnieuw.'
    }
  };
  /* clan pages (clans.html, the clan card on the account page) */
  Object.assign(DICT.en, {
    clAccept: 'Accept', clDecline: 'Decline', clBlock: 'Block clan', clBlockAsk: 'Block this clan? Its invites will no longer reach you.',
    clWithdraw: 'Withdraw', clApply: 'Apply', clApplied: 'Application sent. The clan officers will see it on their clan page.',
    clJoin: 'Join the clan', clLeave: 'Leave the clan', clLeaveAsk: 'Leave this clan? You can join another one, but clan matches stay locked for 7 days.',
    clSignIn: 'Sign in to join', clReport: 'Report', clReported: 'Thanks. Our team will take a look.',
    clMembersN: '{n} members', clMembers1: '1 member', clInvitesN: 'You have {n} clan invites waiting.', clInvites1: 'You have a clan invite waiting.', clReadyInD: 'Ready in {n} days', clNone: 'You are not in a clan yet.', clFind: 'Find a clan',
    clPvLabel: 'See this page as', clPvMember: 'Member', clPvVisitor: 'Visitor', clPvBanner: 'You are seeing this page as a visitor sees it. Members-only details, invites and settings are hidden.',
    clPvBack: 'Back to member view', clPvAs: 'Visitor', clPvIn: 'Signed in, not a member', clPvOut: 'Signed out', clPvBtnTip: 'Visitors see this button',
    clPvReview: 'Parts of your clan are under review and stay hidden from visitors until our team approves them.',
    clPvPrivate: 'Members with a private profile show as Private member. Each player can change that under Account, Profile visibility.',
    clPvError: 'The visitor view could not load. You are seeing the member view.',
    clCreateReady: 'Ready', clCreateLocked: 'Not yet', clFrozen: 'This clan is under review by our team. Its roster and settings are locked for now.',
    clNoDesc: 'This clan has not written a description yet.', clPrivate: 'Private member', clReady: 'Ready', clReadyIn: 'Ready in {n} h',
    clMakeMember: 'Make member', clMakeOfficer: 'Make officer', clDemote: 'Demote', clHandover: 'Make leader',
    clHandoverAsk: 'Make {name} the clan leader? You become an officer.', clKick: 'Remove', clKickAsk: 'Remove {name} from the clan?',
    clNoApps: 'No open applications.', clNoInvites: 'No open invites.', clExpires: 'until {d}',
    clNameIn: 'The name can change again in {n} days.', clNameNow: 'The name can change now.', clTagIn: 'The tag can change again in {n} days.', clTagNow: 'The tag can change now.',
    clColourN: 'Colour {n}', clShapeN: 'Shape {n}', clIconN: 'Icon {n}',
    clRole_leader: 'Leader', clRole_officer: 'Officer', clRole_member: 'Member', clRole_recruit: 'Recruit', pfClanTip: 'Open the clan page', pfClan: 'Clan', pfClanGo: 'View clan',
    clRecruit_open: 'Open to join', clRecruit_apply: 'Taking applications', clRecruit_invite: 'Invite only',
    clRegion_EU: 'Europe', clRegion_NA: 'North America', clRegion_SA: 'South America', clRegion_AS: 'Asia', clRegion_OC: 'Oceania', clRegion_AF: 'Africa',
    lfTitle: 'Looking for a clan', lfIntro: 'List yourself and recruiting clans see you on their Recruit tab. A listing lasts 30 days and ends when you join a clan.',
    lfRegion: 'Region', lfLangs: 'Languages (up to 3)', lfTimes: 'When you usually play (your time)', lfModes: 'What you like to play',
    lfNote: 'Note for clans', lfNotePh: 'What you bring and what you look for', lfList: 'List me', lfUpdate: 'Save changes',
    lfRenew: 'Renew for 30 days', lfEnd: 'End listing', lfUntil: 'Listed until {d}.', lfExpired: 'Your listing ran out on {d}. Renew it to show up again.',
    lfNoteHidden: 'Your note is hidden while our team looks at reports about it.', lfSaved: 'Saved.', lfSave: 'Save', lfEnded: 'Listing ended.',
    lfListedPill: 'Listed', lfExpiredPill: 'Expired', lfListMe: 'List yourself', lfSeeClans: 'See clans for you',
    lfNeedMatches: 'Play {n} verified matches to list yourself. You have {m} so far.', lfNeedPublic: 'Make your profile public to list yourself.',
    lfInClan: 'You are already in a clan.', lfBanned: 'Clans are not available for this account.',
    lfSlot_wd_afternoon: 'Weekday afternoons', lfSlot_wd_evening: 'Weekday evenings', lfSlot_wd_late: 'Weekday late nights',
    lfSlot_we_morning: 'Weekend mornings', lfSlot_we_afternoon: 'Weekend afternoons', lfSlot_we_evening: 'Weekend evenings',
    lfMode_ranked: 'Ranked', lfMode_casual: 'Casual', lfMode_objective: 'Objective', lfMode_elimination: 'Elimination', lfMode_clanmatch: 'Clan matches',
    lfBoardListed: 'Recruiting clans, best fit for your listing first.', lfBoardPick: 'Pick a region and a language, or list yourself on your account page so clans can find you too.',
    lfBoardEmpty: 'No recruiting clan fits yet. Check back soon.', lfFit: '{n}% fit', lfSkip: 'Not for me',
    lfSugHint: 'Players looking for a clan, best fit first. Your clan can invite {n} more of them today.', lfInvite: 'Invite', lfInvited: 'Invited',
    lfNone: 'Nobody who fits is looking right now.', lfReport: 'Report note', lfReportAsk: 'Report this note to our team?',
    lfRatingN: 'Rating {n}', lfMatchesN: '{n} matches', pfLfc: 'Looking for a clan',
    clKMonth: '{n} in the last 30 days', clMonthN: '{n} matches together in the last 30 days', clMonth1: '1 match together in the last 30 days', clWinsOf: '{w} wins in {n} matches',
    clTop5: 'Top 5: {n}', clRatedN: '{n} rated members', clNoRating: 'No member has 10 Ranked matches yet',
    clW: 'W', clL: 'L', clRanked: 'Ranked', clPrivate1: '1 private member', clPrivateN: '{n} private members',
    clTopKills: 'Most kills', clTopKd: 'Best K/D', clTopObj: 'Most objectives', clTopNone: 'Nobody yet',
    clWeeksLabel: '{n} matches together over the last 12 weeks', clThisWeek: 'This week', clWeeksAgo: '{n} weeks ago',
    clOnlineN: '{n} online', clOnlineOn: 'Playing on {s}',
    clLang_en: 'English', clLang_nl: 'Dutch', clLang_de: 'German', clLang_fr: 'French', clLang_pl: 'Polish', clLang_es: 'Spanish', clLang_it: 'Italian', clLang_pt: 'Portuguese', clLang_other: 'Other'
  });
  Object.assign(DICT.nl, {
    clAccept: 'Accepteren', clDecline: 'Weigeren', clBlock: 'Clan blokkeren', clBlockAsk: 'Deze clan blokkeren? Zijn uitnodigingen bereiken je dan niet meer.',
    clWithdraw: 'Intrekken', clApply: 'Aanmelden', clApplied: 'Aanmelding verstuurd. De officieren van de clan zien ze op hun clanpagina.',
    clJoin: 'Word lid', clLeave: 'Clan verlaten', clLeaveAsk: 'Deze clan verlaten? Je kunt bij een andere clan, maar clanwedstrijden blijven 7 dagen op slot.',
    clSignIn: 'Meld je aan om mee te doen', clReport: 'Melden', clReported: 'Bedankt. Ons team kijkt ernaar.',
    clMembersN: '{n} leden', clMembers1: '1 lid', clInvitesN: 'Er wachten {n} clanuitnodigingen op je.', clInvites1: 'Er wacht een clanuitnodiging op je.', clReadyInD: 'Klaar over {n} dagen', clNone: 'Je zit nog niet in een clan.', clFind: 'Zoek een clan',
    clPvLabel: 'Bekijk deze pagina als', clPvMember: 'Lid', clPvVisitor: 'Bezoeker', clPvBanner: 'Je ziet deze pagina zoals een bezoeker hem ziet. Details voor leden, uitnodigingen en instellingen zijn verborgen.',
    clPvBack: 'Terug naar ledenweergave', clPvAs: 'Bezoeker', clPvIn: 'Aangemeld, geen lid', clPvOut: 'Afgemeld', clPvBtnTip: 'Bezoekers zien deze knop',
    clPvReview: 'Delen van je clan worden beoordeeld en blijven verborgen voor bezoekers tot ons team ze goedkeurt.',
    clPvPrivate: 'Leden met een privéprofiel staan er als Privélid. Elke speler kan dat wijzigen onder Account, Zichtbaarheid van je profiel.',
    clPvError: 'De bezoekersweergave kon niet laden. Je ziet de ledenweergave.',
    clCreateReady: 'Klaar', clCreateLocked: 'Nog niet', clFrozen: 'Ons team bekijkt deze clan. De ledenlijst en instellingen liggen voorlopig vast.',
    clNoDesc: 'Deze clan heeft nog geen beschrijving.', clPrivate: 'Besloten lid', clReady: 'Klaar', clReadyIn: 'Klaar over {n} u',
    clMakeMember: 'Maak lid', clMakeOfficer: 'Maak officier', clDemote: 'Degraderen', clHandover: 'Maak leider',
    clHandoverAsk: '{name} clanleider maken? Jij wordt officier.', clKick: 'Verwijderen', clKickAsk: '{name} uit de clan verwijderen?',
    clNoApps: 'Geen open aanmeldingen.', clNoInvites: 'Geen open uitnodigingen.', clExpires: 'tot {d}',
    clNameIn: 'De naam kan over {n} dagen weer veranderen.', clNameNow: 'De naam kan nu veranderen.', clTagIn: 'De tag kan over {n} dagen weer veranderen.', clTagNow: 'De tag kan nu veranderen.',
    clColourN: 'Kleur {n}', clShapeN: 'Vorm {n}', clIconN: 'Symbool {n}',
    clRole_leader: 'Leider', clRole_officer: 'Officier', clRole_member: 'Lid', clRole_recruit: 'Rekruut', pfClanTip: 'Open de clanpagina', pfClan: 'Clan', pfClanGo: 'Bekijk clan',
    clRecruit_open: 'Vrij toegankelijk', clRecruit_apply: 'Aanmelden mogelijk', clRecruit_invite: 'Alleen op uitnodiging',
    clRegion_EU: 'Europa', clRegion_NA: 'Noord-Amerika', clRegion_SA: 'Zuid-Amerika', clRegion_AS: 'Azië', clRegion_OC: 'Oceanië', clRegion_AF: 'Afrika',
    lfTitle: 'Op zoek naar een clan', lfIntro: 'Zet jezelf op de lijst en clans die werven zien je op hun wervingstab. Een vermelding loopt 30 dagen en stopt zodra je bij een clan gaat.',
    lfRegion: 'Regio', lfLangs: 'Talen (maximaal 3)', lfTimes: 'Wanneer je meestal speelt (jouw tijd)', lfModes: 'Wat je graag speelt',
    lfNote: 'Bericht voor clans', lfNotePh: 'Wat je meebrengt en wat je zoekt', lfList: 'Zet me op de lijst', lfUpdate: 'Wijzigingen opslaan',
    lfRenew: 'Verlengen met 30 dagen', lfEnd: 'Vermelding stoppen', lfUntil: 'Op de lijst tot {d}.', lfExpired: 'Je vermelding liep af op {d}. Verleng ze om weer zichtbaar te zijn.',
    lfNoteHidden: 'Je bericht is verborgen terwijl ons team meldingen erover bekijkt.', lfSaved: 'Opgeslagen.', lfSave: 'Opslaan', lfEnded: 'Vermelding gestopt.',
    lfListedPill: 'Op de lijst', lfExpiredPill: 'Verlopen', lfListMe: 'Zet jezelf op de lijst', lfSeeClans: 'Bekijk clans voor jou',
    lfNeedMatches: 'Speel {n} geverifieerde wedstrijden om jezelf op de lijst te zetten. Je hebt er nu {m}.', lfNeedPublic: 'Maak je profiel openbaar om jezelf op de lijst te zetten.',
    lfInClan: 'Je zit al in een clan.', lfBanned: 'Clans zijn niet beschikbaar voor dit account.',
    lfSlot_wd_afternoon: 'Doordeweekse middagen', lfSlot_wd_evening: 'Doordeweekse avonden', lfSlot_wd_late: 'Doordeweekse late avonden',
    lfSlot_we_morning: 'Weekendochtenden', lfSlot_we_afternoon: 'Weekendmiddagen', lfSlot_we_evening: 'Weekendavonden',
    lfMode_ranked: 'Ranked', lfMode_casual: 'Casual', lfMode_objective: 'Objective', lfMode_elimination: 'Elimination', lfMode_clanmatch: 'Clanwedstrijden',
    lfBoardListed: 'Clans die werven, best passend bij je vermelding eerst.', lfBoardPick: 'Kies een regio en een taal, of zet jezelf op de lijst op je accountpagina zodat clans jou ook vinden.',
    lfBoardEmpty: 'Nog geen wervende clan die past. Kijk binnenkort opnieuw.', lfFit: '{n}% match', lfSkip: 'Niet voor mij',
    lfSugHint: 'Spelers die een clan zoeken, best passend eerst. Jullie clan kan er vandaag nog {n} uitnodigen.', lfInvite: 'Uitnodigen', lfInvited: 'Uitgenodigd',
    lfNone: 'Er zoekt nu niemand die past.', lfReport: 'Bericht melden', lfReportAsk: 'Dit bericht melden bij ons team?',
    lfRatingN: 'Rating {n}', lfMatchesN: '{n} wedstrijden', pfLfc: 'Op zoek naar een clan',
    clKMonth: '{n} in de laatste 30 dagen', clMonthN: '{n} wedstrijden samen in de laatste 30 dagen', clMonth1: '1 wedstrijd samen in de laatste 30 dagen', clWinsOf: '{w} gewonnen van {n}',
    clTop5: 'Top 5: {n}', clRatedN: '{n} leden met rating', clNoRating: 'Nog geen lid met 10 Ranked-wedstrijden',
    clW: 'W', clL: 'V', clRanked: 'Ranked', clPrivate1: '1 besloten lid', clPrivateN: '{n} besloten leden',
    clTopKills: 'Meeste kills', clTopKd: 'Beste K/D', clTopObj: 'Meeste doelen', clTopNone: 'Nog niemand',
    clWeeksLabel: '{n} wedstrijden samen in de laatste 12 weken', clThisWeek: 'Deze week', clWeeksAgo: '{n} weken geleden',
    clOnlineN: '{n} online', clOnlineOn: 'Speelt op {s}',
    clLang_en: 'Engels', clLang_nl: 'Nederlands', clLang_de: 'Duits', clLang_fr: 'Frans', clLang_pl: 'Pools', clLang_es: 'Spaans', clLang_it: 'Italiaans', clLang_pt: 'Portugees', clLang_other: 'Anders'
  });
  /* clan notifications (accounts 1.8.0): the bell on every page, the switches on the account page */
  Object.assign(DICT.en, {
    nbTitle: 'Clan notifications', nbUnread: '{n} unread', nbEmpty: 'Nothing yet. Clan invites, applications and clan news show up here.',
    nbSettings: 'Notification settings', nbSomeone: 'A former member', nbFailed: 'Notifications could not load. Try again in a moment.',
    nb_invite: '{clan} invited you to join.', nb_invite_accepted: '{who} accepted the invite to {clan}.', nb_invite_declined: '{who} declined the invite to {clan}.',
    nb_application: '{who} applied to join {clan}.', nb_app_accepted: '{clan} accepted your application. Welcome aboard.', nb_app_declined: '{clan} declined your application.',
    nb_joined: '{who} joined {clan}.', nb_left: '{who} left {clan}.', nb_removed_other: '{who} was removed from {clan}.',
    nb_officer: 'You\'re now an officer of {clan}.', nb_member: 'Your recruit week in {clan} ended early. You\'re now a full member.',
    nb_demoted: 'You\'re no longer an officer of {clan}.', nb_removed: 'You were removed from {clan}.',
    nb_leader: '{who} is now the leader of {clan}.', nb_leader_you: 'You\'re now the leader of {clan}.', nb_disbanded: '{clan} was disbanded.',
    nb_logo_approved: 'The logo of {clan} was approved and is now live.', nb_logo_rejected: 'The logo of {clan} wasn\'t approved. The logo page says why.',
    nb_logo_removed: 'The logo of {clan} was taken down. The logo page says why.',
    nb_hidden: 'Reports hid the {field} of {clan} until our team reviews it.', nb_shown: 'Our team reviewed {clan}. Its {field} shows again.',
    nb_recruit_done: 'Your recruit week in {clan} is over. You\'re now a full member.',
    nbField_name: 'name', nbField_tag: 'tag', nbField_description: 'description', nbField_emblem: 'emblem', nbField_logo: 'logo',
    nfTitle: 'Clan notifications', nfDm: 'Also send clan news to me as a Discord message',
    nfHint: 'The bell at the top of every page always lists everything. These switches only decide what our bot also sends you on Discord.',
    nfClosed: 'Discord didn\'t let our bot message you, so Discord messages are paused until {d}. Allow direct messages from server members, then switch this on again.',
    nfSaved: 'Saved.',
    nfKind_invite: 'Invites to a clan', nfKind_invite_answer: 'Answers to invites your clan sent', nfKind_application: 'New applications to your clan',
    nfKind_application_answer: 'Answers to your applications', nfKind_role: 'Changes to your role', nfKind_leader: 'A new clan leader',
    nfKind_disbanded: 'Your clan disbanding', nfKind_logo: 'Decisions on your clan logo', nfKind_hidden: 'Clan details hidden by reports'
  });
  Object.assign(DICT.nl, {
    nbTitle: 'Clanmeldingen', nbUnread: '{n} ongelezen', nbEmpty: 'Nog niets. Clanuitnodigingen, aanmeldingen en clannieuws verschijnen hier.',
    nbSettings: 'Instellingen voor meldingen', nbSomeone: 'Een oud-lid', nbFailed: 'De meldingen konden niet laden. Probeer het zo opnieuw.',
    nb_invite: '{clan} nodigt je uit om lid te worden.', nb_invite_accepted: '{who} heeft de uitnodiging van {clan} aangenomen.', nb_invite_declined: '{who} heeft de uitnodiging van {clan} afgeslagen.',
    nb_application: '{who} wil lid worden van {clan}.', nb_app_accepted: '{clan} heeft je aanmelding aangenomen. Welkom!', nb_app_declined: '{clan} heeft je aanmelding afgewezen.',
    nb_joined: '{who} is lid geworden van {clan}.', nb_left: '{who} heeft {clan} verlaten.', nb_removed_other: '{who} is uit {clan} verwijderd.',
    nb_officer: 'Je bent nu officier van {clan}.', nb_member: 'Je rekrutenweek bij {clan} is eerder afgelopen. Je bent nu volwaardig lid.',
    nb_demoted: 'Je bent geen officier van {clan} meer.', nb_removed: 'Je bent uit {clan} verwijderd.',
    nb_leader: '{who} is nu de leider van {clan}.', nb_leader_you: 'Je bent nu de leider van {clan}.', nb_disbanded: '{clan} is opgeheven.',
    nb_logo_approved: 'Het logo van {clan} is goedgekeurd en staat nu online.', nb_logo_rejected: 'Het logo van {clan} is niet goedgekeurd. Op de logopagina staat waarom.',
    nb_logo_removed: 'Het logo van {clan} is offline gehaald. Op de logopagina staat waarom.',
    nb_hidden: 'Door meldingen is de {field} van {clan} verborgen tot ons team ernaar kijkt.', nb_shown: 'Ons team heeft {clan} bekeken. De {field} is weer zichtbaar.',
    nb_recruit_done: 'Je rekrutenweek bij {clan} zit erop. Je bent nu volwaardig lid.',
    nbField_name: 'naam', nbField_tag: 'tag', nbField_description: 'beschrijving', nbField_emblem: 'embleem', nbField_logo: 'logo',
    nfTitle: 'Clanmeldingen', nfDm: 'Stuur clannieuws ook als Discord-bericht',
    nfHint: 'De bel bovenaan elke pagina toont altijd alles. Met deze schakelaars kies je wat onze bot je daarnaast op Discord stuurt.',
    nfClosed: 'Discord liet onze bot je geen bericht sturen, dus Discord-berichten staan stil tot {d}. Sta directe berichten van serverleden toe en zet dit daarna weer aan.',
    nfSaved: 'Opgeslagen.',
    nfKind_invite: 'Uitnodigingen van een clan', nfKind_invite_answer: 'Antwoorden op uitnodigingen van je clan', nfKind_application: 'Nieuwe aanmeldingen bij je clan',
    nfKind_application_answer: 'Antwoorden op je aanmeldingen', nfKind_role: 'Wijzigingen in je rol', nfKind_leader: 'Een nieuwe clanleider',
    nfKind_disbanded: 'Je clan wordt opgeheven', nfKind_logo: 'Beslissingen over je clanlogo', nfKind_hidden: 'Clangegevens verborgen door meldingen'
  });
  /* German, French and Polish strings arrive in js/lang-<code>.js (window.TCP_L); English fills any gap */
  var L = Object.assign({}, DICT.en, DICT[lang] || window.TCP_L || {});

  function esc(t) { return String(t == null ? '' : t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function fmtDate(iso) { var d = new Date(iso); return d.getUTCDate() + ' ' + L.months[d.getUTCMonth()] + ' ' + d.getUTCFullYear(); }
  function inline(t) { return esc(t).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`([^`]+)`/g, '<code>$1</code>'); }
  function $all(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  var CHEV = ' <svg class="chev" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>';

  /* ---------- top bar: section panels, live servers, phone menu (markup from tools/website/build.py nav()) ---------- */
  (function () {
    var bar = document.querySelector('.nav.tb');
    if (!bar) return;
    var root = document.documentElement, groups = $all('.tg', bar), scrim = bar.querySelector('.tb-scrim');
    var live = bar.querySelector('.tl'), liveBtn = live && live.querySelector('.tl-btn');
    var burger = bar.querySelector('.tb-burger'), sheet = document.getElementById('ms');
    var langs = bar.querySelector('.nav-langs');
    var fine = window.matchMedia && matchMedia('(hover: hover) and (pointer: fine)').matches;
    var timer = 0, openedAt = 0;
    function btn(g) { return g.querySelector('button'); }
    function setGroup(g) {
      groups.forEach(function (x) { var on = x === g; x.classList.toggle('open', on); btn(x).setAttribute('aria-expanded', on ? 'true' : 'false'); });
      if (g) { setLive(false); if (langs) langs.open = false; openedAt = Date.now(); }
      bar.classList.toggle('has-open', !!g); if (scrim) scrim.hidden = !g;
    }
    function current() { return groups.filter(function (x) { return x.classList.contains('open'); })[0] || null; }
    function setLive(on) {
      if (!live) return;
      live.classList.toggle('open', on); liveBtn.setAttribute('aria-expanded', on ? 'true' : 'false');
      if (on) setGroup(null);
    }
    groups.forEach(function (g) {
      btn(g).addEventListener('click', function () {
        /* a panel that just opened on hover stays open when the same pointer then clicks its button */
        if (g.classList.contains('open') && Date.now() - openedAt < 450) return;
        setGroup(g.classList.contains('open') ? null : g);
      });
      if (fine) {
        g.addEventListener('mouseenter', function () { clearTimeout(timer); timer = setTimeout(function () { setGroup(g); }, current() ? 0 : 120); });
        g.addEventListener('mouseleave', function () { clearTimeout(timer); timer = setTimeout(function () { if (current() === g) setGroup(null); }, 240); });
      }
      g.addEventListener('focusout', function (e) { if (current() === g && e.relatedTarget && !g.contains(e.relatedTarget)) setGroup(null); });
      /* arrow keys move through the open panel's links */
      g.addEventListener('keydown', function (e) {
        if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
        var links = $all('.tp a', g), i = links.indexOf(document.activeElement);
        if (!g.classList.contains('open')) { if (e.key === 'ArrowDown') { e.preventDefault(); setGroup(g); links[0].focus(); } return; }
        e.preventDefault();
        var n = e.key === 'ArrowDown' ? i + 1 : i - 1;
        if (n < 0) { btn(g).focus(); return; }
        if (links[n]) links[n].focus();
      });
    });
    if (liveBtn) liveBtn.addEventListener('click', function () { setLive(!live.classList.contains('open')); });
    if (scrim) scrim.addEventListener('click', function () { setGroup(null); });
    document.addEventListener('click', function (e) {
      if (current() && !current().contains(e.target)) setGroup(null);
      if (live && live.classList.contains('open') && !live.contains(e.target)) setLive(false);
      if (langs && langs.open && !langs.contains(e.target)) langs.open = false;
    });
    if (langs) langs.addEventListener('toggle', function () { if (langs.open) { setGroup(null); setLive(false); } });

    /* phone menu: a full-screen sheet */
    function setSheet(on, quiet) {
      if (!sheet) return;
      sheet.hidden = !on; root.classList.toggle('ms-open', on); burger.setAttribute('aria-expanded', on ? 'true' : 'false');
      if (on) { var x = sheet.querySelector('.ms-x'); if (x) x.focus(); } else if (!quiet) burger.focus();
    }
    if (burger) burger.addEventListener('click', function () { setSheet(sheet.hidden); });
    if (sheet) {
      sheet.querySelector('.ms-x').addEventListener('click', function () { setSheet(false); });
      sheet.addEventListener('click', function (e) { if (e.target.closest('a')) setSheet(false, true); });
      /* Tab stays inside the open sheet */
      sheet.addEventListener('keydown', function (e) {
        if (e.key !== 'Tab') return;
        var f = $all('a[href], button, summary', sheet).filter(function (x) { return x.offsetParent !== null; });
        if (!f.length) return;
        if (e.shiftKey && document.activeElement === f[0]) { e.preventDefault(); f[f.length - 1].focus(); }
        else if (!e.shiftKey && document.activeElement === f[f.length - 1]) { e.preventDefault(); f[0].focus(); }
      });
      window.addEventListener('resize', function () { if (!sheet.hidden && innerWidth > 1179) setSheet(false, true); });
    }
    window.tcpNavClose = function () { setGroup(null); setLive(false); if (sheet && !sheet.hidden) setSheet(false, true); };

    document.addEventListener('keydown', function (e) {
      if (e.key !== 'Escape') return;
      var g = current();
      if (g) { setGroup(null); btn(g).focus(); }
      else if (live && live.classList.contains('open')) { setLive(false); liveBtn.focus(); }
      else if (sheet && !sheet.hidden) setSheet(false);
      else if (langs && langs.open) { langs.open = false; langs.querySelector('summary').focus(); }
    });

    /* the bar slims down once the page scrolls */
    var ticking = false;
    function onScroll() { bar.classList.toggle('scrolled', (window.scrollY || 0) > 8); ticking = false; }
    window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(onScroll); } }, { passive: true });
    onScroll();

    /* live servers: the pill counts players, its panel lists the busiest servers (official ones first) */
    if (live) api('/servers.json').then(function (d) {
      var list = (d.servers || []).slice();
      if (!list.length) return;
      var p = list.reduce(function (n, x) { return n + (x.players || 0); }, 0);
      var text = (p ? liveBtn.dataset.tplLive : liveBtn.dataset.tplIdle).replace('{p}', p).replace('{s}', list.length);
      liveBtn.querySelector('b').textContent = text; liveBtn.setAttribute('aria-label', text); live.classList.add('on');
      var ms = sheet && sheet.querySelector('.ms-live'); if (ms) { ms.querySelector('b').textContent = text; ms.classList.add('on'); }
      var maps = (live.dataset.maps || '').split(' '), img = live.dataset.img || 'img/';
      list.sort(function (a, b) { return (b.verified ? 1 : 0) - (a.verified ? 1 : 0) || (b.players || 0) - (a.players || 0); });
      live.querySelector('.tl-list').innerHTML = list.slice(0, 3).map(function (s) {
        var m = String(s.map || '').toLowerCase(), slug = maps.filter(function (x) { return m.indexOf(x) >= 0; })[0];
        var thumb = slug ? '<img src="' + img + 'map-' + slug + '-640.webp" alt="" width="64" height="40" loading="lazy">' : '<i class="tl-ph"></i>';
        return '<a class="tl-s" href="' + esc(live.querySelector('.tl-all').getAttribute('href')) + '">' + thumb + '<span><strong>' + esc(s.name) + '</strong><small>' +
          esc([slug ? slug.charAt(0).toUpperCase() + slug.slice(1) : s.map, s.mode].filter(Boolean).join(' · ')) + '</small></span><em>' + (s.players || 0) + '/' + (s.maxPlayers || '?') + '</em></a>';
      }).join('');
    }, function () {});
  })();

  /* ---------- GitHub releases (copied to truecombat.eu by tools/website/release_sync.py) ---------- */
  var RELEASES = '/releases.json';
  function getReleases(cb) {
    var cached = null;
    try { cached = JSON.parse(sessionStorage.getItem('tcp-releases2') || 'null'); } catch (e) {}
    if (cached && Date.now() - cached.t < 30 * 60 * 1000) { cb(cached.data); return; }
    fetch(RELEASES, { cache: 'no-cache' })
      .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
      .then(function (list) {
        var slim = list.filter(function (r) { return !r.draft && !r.prerelease; }).map(function (r) {
          return { tag_name: r.tag_name, name: r.name, html_url: r.html_url, published_at: r.published_at, body: r.body,
            assets: (r.assets || []).map(function (a) { return { name: a.name, size: a.size, browser_download_url: a.browser_download_url }; }) };
        });
        try { sessionStorage.setItem('tcp-releases2', JSON.stringify({ t: Date.now(), data: slim })); } catch (e) {}
        cb(slim);
      })
      .catch(function () { cb(null); });
  }
  /* same headings as tools/website/release_sync.py */
  var TITLES = { 'HUD': 'HUD', 'UI': 'UI', 'DX12': 'DirectX 12', 'DIRECTX 12': 'DirectX 12', 'STATUS': 'Known issues', 'KNOWN ISSUES': 'Known issues', 'FIXES': 'Fixes', 'BUG FIXES': 'Fixes' };
  function sectionTitle(t) { var u = t.toUpperCase(); return TITLES[u] || (t === u ? t.charAt(0) + t.slice(1).toLowerCase() : t); } /* all-caps headings become sentence case; mixed case ("New map: Lockgate", "CQB joins the core game") stays as written */
  function noteLabel(l) { return l.length < 80 && /:$/.test(l) && !/^[<#*_>|\[!]/.test(l); } /* "Being worked on:" names the list below it */
  function summaryText(t) { var sm = t.replace(/^New download for the native 64-bit sandbox[.,]?\s*(with\s+)?/i, ''); return sm.charAt(0).toUpperCase() + sm.slice(1); }
  /* Discord bold headings ("**Fixes**") or Markdown headings ("# TrueCombat: Platinum 0.42.0", "## Fixes"), like parse() in release_sync.py */
  function parseNotes(body) {
    var lines = (body || '').replace(/\r/g, '').split('\n');
    var out = { num: '', build: '', summary: '', sections: [] }, sec = null;
    lines.forEach(function (raw) {
      var l = raw.trim(); if (!l) return;
      var md = /^(#{1,6})\s+(.*?)\s*#*$/.exec(l);
      if (md) {   /* "# Title" names the release; "## Area" opens an area */
        if (md[1].length > 1 && md[2]) {
          sec = { title: sectionTitle(md[2]), groups: [{ label: null, items: [] }] };
          if (!/^development$/i.test(md[2])) out.sections.push(sec);
        }
        return;
      }
      var h = /^\*\*([^*]+)\*\*\s*(.*)$/.exec(l);
      if (h && !h[2]) {
        var t = h[1].trim();
        var num = /Patch Notes\s*#(\d+)/i.exec(t);
        if (num) { out.num = num[1]; return; }
        if (/^TRUECOMBAT/i.test(t)) return;
        if (!sec && !out.summary && /[.!?]$/.test(t)) { out.summary = summaryText(t); return; }   /* a bold sentence before the first area is the summary line */
        sec = { title: sectionTitle(t), groups: [{ label: null, items: [] }] };
        if (!/^development$/i.test(t)) out.sections.push(sec);
        return;
      }
      if (h && /Packaged Native Sandbox/i.test(h[1])) { out.build = h[2].trim(); return; }
      if (h) return;
      if (/^[-*]\s+/.test(l)) { if (sec) sec.groups[sec.groups.length - 1].items.push(l.replace(/^[-*]\s+/, '')); return; }
      if (sec && noteLabel(l)) {
        var g = sec.groups[sec.groups.length - 1];
        if (g.items.length || g.label) { g = { label: null, items: [] }; sec.groups.push(g); }
        g.label = l.slice(0, -1).trim();
        return;
      }
      if (!sec && !out.summary) out.summary = summaryText(l);
    });
    /* an area heading with nothing under it (a divider such as "### Platinum Engine: Phase 2") is not an area */
    out.sections = out.sections.filter(function (s) { return s.groups.some(function (g) { return g.items.length; }); });
    return out;
  }
  function verOf(rel) { var m = /^v?(\d+\.\d+\.\d+)/.exec(rel.tag_name || ''); return m ? 'v' + m[1] : rel.tag_name; }
  /* same markup as render_block() in tools/website/releases.py */
  function relKind(ver) { var m = /^v?\d+\.\d+\.(\d+)/.exec(ver || ''); return m && +m[1] ? 'patch' : 'major'; }
  function relCat(title) {
    var t = title.trim().toLowerCase();
    if (t.indexOf('known issue') === 0) return 'known';
    return /^(fixes|bug fixes|hotfix|hotfixes)$/.test(t) || / fixes$/.test(t) ? 'fixes' : '';
  }
  function relCount(n) {
    var few = L.chgFew && n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14);   /* Polish 2-4 form */
    return (n === 1 ? L.chg1 : few ? L.chgFew : L.chgN).replace('{n}', '<b>' + n + '</b>');
  }
  function releaseHTML(rel, first, withLink) {
    var n = parseNotes(rel.body);
    if (!n.sections.length) return '';
    var ver = esc(verOf(rel)), kind = relKind(verOf(rel)), total = 0;
    var secs = n.sections.map(function (sec) {
      var cat = relCat(sec.title), count = 0;
      var lists = sec.groups.filter(function (g) { return g.items.length || !g.label; }).map(function (g) {
        count += g.items.length;
        return (g.label ? '<h4>' + inline(g.label) + '</h4>' : '') + '<ul>' + g.items.map(function (it) { return '<li>' + inline(it) + '</li>'; }).join('') + '</ul>';
      }).join('') || '<ul></ul>';
      if (cat !== 'known') total += count;
      return '<section' + (cat ? ' data-cat="' + cat + '"' : '') + '><h3>' + esc(sec.title) + '<span class="n" aria-hidden="true">' + count + '</span></h3>' + lists + '</section>';
    }).join('');
    var bid = /^\d+$/.test(n.num) ? '#' + n.num : '';   /* the notes number only: the build name is internal */
    var when = rel.published_at ? '<time datetime="' + esc(rel.published_at.slice(0, 10)) + '">' + fmtDate(rel.published_at) + '</time>' : '';
    var link = withLink && rel.html_url ? '<p class="rel-link"><a href="' + esc(rel.html_url) + '">GitHub ↗</a></p>' : '';
    return '<details class="release" id="' + ver + '" data-ver="' + ver + '" data-type="' + kind + '"' + (first ? ' open' : '') + '><summary><span class="ver">' + ver +
      '<span class="kind">' + (kind === 'patch' ? L.relPatch : L.relMajor) + '</span>' +
      (first ? '<span class="latest">' + L.latest + '</span>' : '') + '</span><span class="sum">' + inline(n.summary) +
      '</span><span class="meta">' + when + '<span class="cnt">' + relCount(total) + '</span><span class="bid">' + bid + '</span>' + CHEV + '</span></summary><div class="body">' + secs + link + '</div></details>';
  }
  /* the home page shows the latest notes folded to a preview, with a toggle for the rest */
  function clampNotes(box) {
    if (box.dataset.releases === 'all') return;
    var rel = box.querySelector('.release[open]'), body = rel && rel.querySelector('.body');
    if (!body || body.dataset.clamped || body.scrollHeight < 760) return;
    body.dataset.clamped = '1'; body.classList.add('clamp');
    var b = document.createElement('button');
    b.type = 'button'; b.className = 'btn btn-ghost notes-more'; b.setAttribute('aria-expanded', 'false'); b.textContent = L.moreNotes;
    b.addEventListener('click', function () {
      var open = body.classList.toggle('clamp') === false;
      b.setAttribute('aria-expanded', String(open)); b.textContent = open ? L.lessNotes : L.moreNotes;
      if (!open) rel.scrollIntoView({ block: 'start' });
    });
    rel.appendChild(b);
  }
  function renderNotes(box, rels) {
    var limit = box.dataset.releases === 'all' ? 999 : parseInt(box.dataset.releases, 10) || 5;
    var seen = {};
    var html = rels.slice(0, limit).map(function (rel, i) { seen[verOf(rel)] = true; return releaseHTML(rel, i === 0, limit > 5); }).join('');
    if (!html) return;
    /* keep hand-written entries for versions the API does not return */
    /* release pages exist only once the site has been rebuilt for that version: keep the links the static HTML has */
    var pages = {};
    $all('.rel-page', box).forEach(function (p) { var d = p.closest('.release'); if (d) pages[d.dataset.ver] = p.outerHTML; });
    var older = $all('.release[data-ver]', box).filter(function (d) { return !seen[d.dataset.ver]; });
    older.forEach(function (d) { d.open = false; var b = d.querySelector('.latest'); if (b) b.remove(); });
    box.innerHTML = html;
    $all('.release[data-ver]', box).forEach(function (d) { var b = d.querySelector('.body'); if (b && pages[d.dataset.ver] && !b.querySelector('.rel-page')) b.insertAdjacentHTML('beforeend', pages[d.dataset.ver]); });
    older.slice(0, Math.max(0, limit - Object.keys(seen).length)).forEach(function (d) { box.appendChild(d); });
    clampNotes(box);
    newsTools(box);
    if (location.hash) { var t = document.getElementById(location.hash.slice(1)); if (t && t.tagName === 'DETAILS') { t.open = true; t.scrollIntoView(); } }
  }
  /* news page: version rail, search, Fixes / Known issues filters and Expand all, built from the blocks on the page
     after every render, so it always matches what is shown. Without JavaScript the page is the plain list. */
  function newsTools(box) {
    var layout = box.closest('.rn-layout');
    if (!layout || box.dataset.releases !== 'all') return;
    var st = layout._rn;
    if (!st) {
      st = layout._rn = { q: '', f: '' };
      var rail = document.createElement('aside');
      rail.className = 'rn-rail';
      rail.setAttribute('aria-label', L.rnTools);
      rail.innerHTML =
        '<div class="rn-bar">' +
          '<label class="rn-search"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>' +
            '<span class="sr-only">' + esc(L.rnSearch) + '</span><input type="search" placeholder="' + esc(L.rnSearch) + '" autocomplete="off" spellcheck="false" enterkeyhint="search">' +
            '<button type="button" class="rn-clear" aria-label="' + esc(L.rnClear) + '" hidden><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg></button></label>' +
          '<label class="rn-jump"><span class="sr-only">' + esc(L.rnJump) + '</span><select></select></label>' +
        '</div>' +
        '<div class="rn-opts">' +
          '<div class="rn-filter" role="group" aria-label="' + esc(L.rnShow) + '">' +
            '<button type="button" data-f="" aria-pressed="true">' + esc(L.rnAll) + '</button>' +
            '<button type="button" data-f="fixes" aria-pressed="false">' + esc(L.rnFixes) + '</button>' +
            '<button type="button" data-f="known" aria-pressed="false">' + esc(L.rnKnown) + '</button></div>' +
          '<button type="button" class="rn-all" aria-expanded="false">' + esc(L.rnExpand) + '</button>' +
          '<p class="rn-count" aria-live="polite"></p>' +
        '</div>' +
        '<nav class="rn-vers" aria-label="' + esc(L.rnVersions) + '"></nav>';
      layout.insertBefore(rail, layout.firstChild);
      layout.classList.add('rn-on');
      /* on narrow screens the search bar sticks just under the site's top bar */
      var bar = document.querySelector('.nav.tb');
      var top = function () { if (bar) layout.style.setProperty('--rn-top', Math.round(bar.getBoundingClientRect().height) + 'px'); };
      top();
      window.addEventListener('resize', top, { passive: true });
      st.rail = rail;
      st.input = rail.querySelector('input');
      var timer;
      st.input.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(function () { st.q = st.input.value.trim(); rnApply(box, st); }, 90); });
      st.input.addEventListener('keydown', function (e) { if (e.key === 'Escape' && st.input.value) { e.preventDefault(); st.input.value = ''; st.q = ''; rnApply(box, st); } });
      rail.querySelector('.rn-clear').addEventListener('click', function () { st.input.value = ''; st.q = ''; rnApply(box, st); st.input.focus(); });
      $all('.rn-filter button', rail).forEach(function (b) {
        b.addEventListener('click', function () {
          st.f = b.dataset.f;
          $all('.rn-filter button', rail).forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
          rnApply(box, st);
        });
      });
      rail.querySelector('.rn-all').addEventListener('click', function () {
        var open = this.getAttribute('aria-expanded') !== 'true';
        $all('.release', box).forEach(function (d) { if (!d.hidden) d.open = open; });
        rnAllLabel(st, open);
      });
      rail.querySelector('select').addEventListener('change', function () { rnGo(this.value, st); this.value = ''; });
      rail.querySelector('.rn-vers').addEventListener('click', function (e) {
        var a = e.target.closest('a[data-ver]');
        if (!a) return;
        e.preventDefault();
        rnGo(a.dataset.ver, st);
      });
      box.addEventListener('toggle', function () { rnAllLabel(st); }, true);
    }
    /* versions, grouped by series (0.41, 0.40 ...) */
    var groups = [], last = null;
    $all('.release[data-ver]', box).forEach(function (d) {
      var ver = d.dataset.ver, series = ver.replace(/^v?(\d+\.\d+).*$/, '$1');
      var t = d.querySelector('summary time');
      if (!last || last.s !== series) { last = { s: series, items: [] }; groups.push(last); }
      last.items.push({ id: d.id, ver: ver, date: t ? t.textContent : '', latest: !!d.querySelector('.latest'), kind: d.dataset.type || '' });
    });
    st.rail.querySelector('.rn-vers').innerHTML = groups.map(function (g) {
      return '<div class="rn-ser"><p>' + esc(g.s) + '</p><ul>' + g.items.map(function (it) {
        return '<li><a href="#' + esc(it.id || it.ver) + '" data-ver="' + esc(it.ver) + '"' + (it.kind === 'patch' ? ' class="is-patch"' : '') + '><b>' + esc(it.ver) + '</b>' +
          (it.latest ? '<i>' + esc(L.latest) + '</i>' : '') + '<time>' + esc(it.date) + '</time></a></li>';
      }).join('') + '</ul></div>';
    }).join('');
    st.rail.querySelector('select').innerHTML = '<option value="">' + esc(L.rnVersions) + '</option>' + groups.map(function (g) {
      return g.items.map(function (it) { return '<option value="' + esc(it.ver) + '">' + esc(it.ver) + (it.date ? ' · ' + esc(it.date) : '') + '</option>'; }).join('');
    }).join('');
    rnSpy(box, st);
    rnApply(box, st);
  }
  function rnRel(ver) { return $all('.release[data-ver]').filter(function (d) { return d.dataset.ver === ver; })[0]; }
  function rnGo(ver, st) {
    var d = ver && rnRel(ver);
    if (!d) return;
    if (d.hidden && st) {   /* hidden by the search or a filter: show everything again first */
      st.q = st.f = ''; st.input.value = '';
      $all('.rn-filter button', st.rail).forEach(function (x) { x.setAttribute('aria-pressed', String(!x.dataset.f)); });
      rnApply(d.parentNode, st);
    }
    d.open = true;
    d.scrollIntoView({ block: 'start', behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
    if (d.id && history.replaceState) history.replaceState(null, '', '#' + d.id);
    var s = d.querySelector('summary');
    if (s) s.focus({ preventScroll: true });
  }
  function rnAllLabel(st, open) {
    var b = st.rail && st.rail.querySelector('.rn-all');
    if (!b) return;
    if (open === undefined) {
      var shown = $all('.release', st.rail.parentNode).filter(function (d) { return !d.hidden; });
      open = shown.length > 0 && shown.every(function (d) { return d.open; });
    }
    b.setAttribute('aria-expanded', String(open));
    b.textContent = open ? L.rnCollapse : L.rnExpand;
  }
  /* highlights the version being read: the last card whose top has passed the line under the sticky bars */
  function rnSpy(box, st) {
    if (st.spy) return;
    var ticking = false;
    st.spy = function () {
      ticking = false;
      var line = (parseFloat(getComputedStyle(st.rail.parentNode).getPropertyValue('--rn-top')) || 70) + 90, cur = null;
      $all('.release', box).some(function (d) {
        if (d.hidden) return false;
        if (d.getBoundingClientRect().top <= line || !cur) cur = d;
        return d.getBoundingClientRect().top > line;
      });
      $all('.rn-vers a', st.rail).forEach(function (a) {
        var on = !!cur && a.dataset.ver === cur.dataset.ver;
        a.classList.toggle('is-on', on);
        if (on) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
      });
    };
    window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(st.spy); } }, { passive: true });
  }
  /* ---------- release pages: contents rail that follows the reader, section links, Copy link ---------- */
  (function () {
    var toc = document.querySelector('.rp-toc');
    if (!toc) return;
    var layout = toc.closest('.rp-layout'), links = $all('a', toc), live = document.createElement('p');
    var secs = links.map(function (a) { return document.getElementById(a.getAttribute('href').slice(1)); });
    live.className = 'sr-only'; live.setAttribute('aria-live', 'polite'); layout.appendChild(live);
    /* the chip row sticks just under the site's top bar on narrow screens */
    var bar = document.querySelector('.nav.tb');
    var top = function () { if (bar) layout.style.setProperty('--rp-top', Math.round(bar.getBoundingClientRect().height) + 'px'); };
    top();
    window.addEventListener('resize', top, { passive: true });
    var narrow = window.matchMedia('(max-width: 1000px)'), current = null, ticking = false;
    function spy() {
      ticking = false;
      var line = narrow.matches ? (parseFloat(getComputedStyle(layout).getPropertyValue('--rp-top')) || 60) + 120 : 140, cur = null;
      secs.forEach(function (s, i) { if (s && (s.getBoundingClientRect().top <= line || cur === null)) cur = i; });
      if (cur === current) return;
      current = cur;
      links.forEach(function (a, i) {
        var on = i === cur;
        a.classList.toggle('is-on', on);
        if (on) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current');
      });
      /* keep the active chip in view in the sideways row, without moving the page */
      var a = links[cur];
      if (a && narrow.matches) {
        var l = a.offsetLeft - 16, r = a.offsetLeft + a.offsetWidth + 16;
        if (l < toc.scrollLeft) toc.scrollLeft = l; else if (r > toc.scrollLeft + toc.clientWidth) toc.scrollLeft = r - toc.clientWidth;
      }
    }
    spy();
    window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(spy); } }, { passive: true });
    function copy(url, b, label) {
      (navigator.clipboard ? navigator.clipboard.writeText(url) : Promise.reject()).then(function () {
        live.textContent = L.linkCopied;
        if (b && label) { b.textContent = L.linkCopied; setTimeout(function () { b.textContent = label; }, 1600); }
      }).catch(function () { location.hash = url.split('#')[1] || ''; });
    }
    $all('.rp-anchor').forEach(function (a) {
      a.addEventListener('click', function (e) {
        e.preventDefault();
        var id = a.getAttribute('href').slice(1);
        history.replaceState(null, '', '#' + id);
        copy(location.href.split('#')[0] + '#' + id);
      });
    });
    var share = document.querySelector('[data-share]');
    if (share && navigator.clipboard) {
      share.hidden = false;
      share.textContent = L.relCopyLink;
      share.addEventListener('click', function () { copy(location.href.split('#')[0], share, L.relCopyLink); });
    }
  })();
  /* search and filters: hide what does not match, open releases that do, mark the words found */
  function rnApply(box, st) {
    var q = st.q.toLowerCase(), f = st.f, active = !!(q || f), hits = 0, rels = 0;
    st.rail.querySelector('.rn-clear').hidden = !st.q;
    box.classList.toggle('rn-filtering', active);
    $all('.release', box).forEach(function (d) {
      if (active && d.dataset.wasOpen === undefined) d.dataset.wasOpen = d.open ? '1' : '';
      var found = 0;
      $all('.body section', d).forEach(function (sec) {
        var okSec = !f || sec.dataset.cat === f, inSec = 0;
        $all('li', sec).forEach(function (li) {
          if (li._rnMarked) { li.innerHTML = li._rn; li._rnMarked = false; }
          var ok = okSec && (!q || li.textContent.toLowerCase().indexOf(q) !== -1);
          li.hidden = !ok;
          if (ok) { inSec++; if (q) { li._rn = li.innerHTML; rnMark(li, q); } }
        });
        $all('h4', sec).forEach(function (h) {
          var ul = h.nextElementSibling;
          h.hidden = !!ul && !$all('li', ul).some(function (li) { return !li.hidden; });
        });
        sec.hidden = active && !inSec;
        found += inSec;
      });
      d.hidden = active && !found;
      if (active && found) { d.open = true; hits += found; rels++; }
      if (!active && d.dataset.wasOpen !== undefined) { d.open = d.dataset.wasOpen === '1'; delete d.dataset.wasOpen; }
    });
    $all('.rn-vers li', st.rail).forEach(function (li) {
      var d = rnRel(li.firstChild.dataset.ver);
      li.hidden = !!(d && d.hidden);
    });
    $all('.rn-ser', st.rail).forEach(function (g) { g.hidden = !$all('li', g).some(function (li) { return !li.hidden; }); });
    var c = st.rail.querySelector('.rn-count');
    c.textContent = !active ? '' : hits ? (hits === 1 ? L.rnMatch1 : L.rnMatchN.replace('{n}', hits)) + ' ' + (rels === 1 ? L.rnIn1 : L.rnInN.replace('{r}', rels)) : L.rnNone;
    rnAllLabel(st);
    st.spy();
  }
  function rnMark(el, q) {
    var walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT), nodes = [], n;
    while ((n = walk.nextNode())) nodes.push(n);
    nodes.forEach(function (node) {
      var text = node.nodeValue, low = text.toLowerCase(), at = low.indexOf(q);
      if (at === -1) return;
      var frag = document.createDocumentFragment(), from = 0;
      while (at !== -1) {
        if (at > from) frag.appendChild(document.createTextNode(text.slice(from, at)));
        var m = document.createElement('mark');
        m.className = 'rn-hit';
        m.textContent = text.slice(at, at + q.length);
        frag.appendChild(m);
        from = at + q.length;
        at = low.indexOf(q, from);
      }
      if (from < text.length) frag.appendChild(document.createTextNode(text.slice(from)));
      node.parentNode.replaceChild(frag, node);
      el._rnMarked = true;
    });
  }
  function applyDownload(rels) {
    $all('[data-version]').forEach(function (el) { el.textContent = verOf(rels[0]); });
    /* The download is small and the launcher fetches the game itself: the newest release's installer or,
       from 0.42.2 on, its launcher. Older releases without either fall back to their full zip. */
    var pick = function (re) {
      for (var i = 0; i < rels.length; i++) {
        var a = (rels[i].assets || []).filter(function (x) { return re.test(x.name); })[0];
        if (a) return { rel: rels[i], asset: a };
      }
      return null;
    };
    var found = pick(/^(TrueCombat-Platinum-Setup|TrueCombatPlatinum-Launcher)\.exe$/i) || pick(/Windows-x64\.zip$/i);
    if (found && !/Setup\.exe$/i.test(found.asset.name)) {   /* a release carrying both keeps the installer */
      var both = (found.rel.assets || []).filter(function (x) { return /^TrueCombat-Platinum-Setup\.exe$/i.test(x.name); })[0];
      if (both) found = { rel: found.rel, asset: both };
    }
    if (found) {
      var zip = found.asset, i = rels.indexOf(found.rel);
      var mb = Math.max(1, Math.round(zip.size / 1048576)).toLocaleString(lang) + ' MB';
      $all('[data-size]').forEach(function (el) { el.textContent = mb; });
      $all('[data-date]').forEach(function (el) { el.textContent = fmtDate(rels[i].published_at); });
      $all('[data-download]').forEach(function (el) { el.href = zip.browser_download_url; });
      /* the scan badge and checksum belong to the release the page was built for: hide them
         if a newer installer went out before the site was rebuilt (the scan follows within the hour) */
      $all('.scan-chip[data-scan], .scan-panel[data-scan]').forEach(function (el) {
        if (!el.closest('.rel-scan')) el.hidden = el.dataset.scan !== found.rel.tag_name;
      });
      var launcher = /^TrueCombatPlatinum-Launcher\.exe$/i.test(zip.name), setup = !launcher && /\.exe$/i.test(zip.name);
      $all('[data-kind]').forEach(function (el) {
        var long = el.dataset.kind === 'long';
        el.textContent = launcher ? (long ? L.kindLauncherLong : L.kindLauncher) : setup ? (long ? L.kindSetupLong : L.kindSetup) : L.kindZip;
      });
      return;
    }
  }
  var noteBoxes = $all('[data-releases]');
  noteBoxes.forEach(clampNotes);
  noteBoxes.forEach(newsTools);
  if (noteBoxes.length || document.querySelector('[data-download]')) {
    getReleases(function (rels) {
      if (!rels || !rels.length) {
        $all('[data-releases-status]').forEach(function (el) { el.textContent = L.notesFailed; el.hidden = false; });
        return;
      }
      noteBoxes.forEach(function (box) { renderNotes(box, rels); });
      applyDownload(rels);
    });
  }

  /* ---------- live servers (bridge JSON, see tools/server-bridge) ---------- */
  var MAPS = { obj_delta: 'Delta', obj_northport: 'Northport', obj_railhouse: 'Railhouse', obj_snow: 'Snow', obj_stadtrand: 'Stadtrand', obj_village: 'Village' };
  function mapLabel(m) {
    var key = String(m || '').toLowerCase();
    var name = MAPS[key];
    return name ? '<a href="maps#' + name.toLowerCase() + '">' + name + '</a>' : esc(m);
  }
  function api(path) {
    if (!TCP_API) return Promise.reject(new Error('offline'));
    return fetch(TCP_API.replace(/\/$/, '') + path, { cache: 'no-store' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); });
  }
  function setPill(root, ok, text) {
    var pill = root.querySelector('.pill');
    if (pill) { pill.textContent = text; pill.classList.toggle('ok', ok); }
  }
  /* ---------- support: live donation report (tools/server-bridge/tcp_kofi.py) ---------- */
  (function () {
    var rep = document.querySelector('[data-fund]');
    if (!rep) return;
    var nl = document.documentElement.lang === 'nl';
    var T = nl
      ? { month: 'Maand', in: 'Ontvangen', out: 'Uitgegeven', reserve: 'Reserve', open: 'loopt nog', anon: 'Anoniem', monthly: 'maandelijks',
          now: 'Deze maand', of: 'van', sup: 'Supporters deze maand', none: 'Nog geen bijdragen deze maand. Jij kunt de eerste zijn.',
          months: 'januari februari maart april mei juni juli augustus september oktober november december'.split(' ') }
      : { month: 'Month', in: 'Received', out: 'Spent', reserve: 'Reserve', open: 'in progress', anon: 'Anonymous', monthly: 'monthly',
          now: 'This month', of: 'of', sup: 'Supporters this month', none: 'No contributions yet this month. You could be the first.',
          months: 'January February March April May June July August September October November December'.split(' ') };
    var spent = {};
    try { spent = JSON.parse(rep.getAttribute('data-fund') || '{}'); } catch (e) { spent = {}; }
    function eur(n) { var a = Math.abs(n); return (n < 0 ? '−' : '') + '€' + (Math.round(a * 100) / 100).toLocaleString(nl ? 'nl-BE' : 'en-GB', { minimumFractionDigits: a % 1 ? 2 : 0, maximumFractionDigits: 2 }); }
    function label(key) { var p = key.split('-'); var m = T.months[+p[1] - 1]; return (nl ? m : m) + ' ' + p[0]; }
    api('/funding.json').then(function (d) {
      if (!d || d.schema !== 'tcp-funding/1') return;
      var goal = d.goal || +rep.getAttribute('data-goal') || 150;
      var byMonth = {};
      (d.months || []).forEach(function (m) { byMonth[m.month] = m; });
      var now = new Date(), cur = now.getUTCFullYear() + '-' + ('0' + (now.getUTCMonth() + 1)).slice(-2);
      var keys = Object.keys(byMonth).concat(Object.keys(spent)).filter(function (k, i, a) { return a.indexOf(k) === i; }).sort();
      if (keys.indexOf(cur) < 0) keys.push(cur);
      var reserve = 0, rows = [];
      keys.forEach(function (k) {
        var got = byMonth[k] ? (byMonth[k].received.EUR || 0) : 0;
        var out = spent[k];
        if (out != null) reserve += got - out;
        rows.push('<tr><td>' + esc(label(k)) + '</td><td>' + eur(got) + '</td><td>' + (out != null ? eur(out) : '<span class="dim">' + T.open + '</span>') + '</td><td>' + (out != null ? eur(reserve) : '') + '</td></tr>');
      });
      var m = byMonth[cur], got = m ? (m.received.EUR || 0) : 0, pct = Math.min(100, Math.round(got / goal * 100));
      var sup = m && m.supporters.length
        ? '<ul class="fund-sup">' + m.supporters.map(function (s) { return '<li><b>' + esc(s.name || T.anon) + '</b><span>' + eur(s.amount) + (s.monthly ? ' · ' + T.monthly : '') + '</span></li>'; }).join('') + '</ul>'
        : '<p class="fund-empty">' + T.none + '</p>';
      rep.innerHTML =
        '<div class="fund-now"><div class="fund-now-h"><span>' + T.now + '</span><b>' + eur(got) + '</b> <small>' + T.of + ' ' + eur(goal) + '</small></div>' +
        '<div class="fund-bar" role="progressbar" aria-valuemin="0" aria-valuemax="' + goal + '" aria-valuenow="' + got + '"><i style="width:' + pct + '%"></i></div></div>' +
        '<div class="table-scroll"><table class="fund-table"><thead><tr><th>' + T.month + '</th><th>' + T.in + '</th><th>' + T.out + '</th><th>' + T.reserve + '</th></tr></thead><tbody>' + rows.reverse().join('') + '</tbody></table></div>' +
        '<h4 class="fund-sup-h">' + T.sup + '</h4>' + sup;
    }).catch(function () { /* keep the static report */ });
  })();
  /* Easy Anti-Cheat badge: the bridge reports eac 0 (off), 1 (on) or 2 (required); nothing is shown while it is off */
  function eacTag(s) { return s && s.eac > 0 ? ' <span class="srv-tag eac" title="' + (s.eac > 1 ? L.eacReqTip : L.eacTip) + '">' + L.eac + '</span>' : ''; }
  function renderServers(root, data) {
    var limit = root.dataset.servers === 'all' ? 999 : parseInt(root.dataset.servers, 10) || 5;
    var list = (data.servers || []).slice().sort(function (a, b) { return ((b.need || 0) > 0) - ((a.need || 0) > 0) || (b.players || 0) - (a.players || 0); });
    var tbody = root.querySelector('tbody');
    var empty = root.querySelector('.srv-empty');
    var total = list.reduce(function (s, x) { return s + (x.players || 0); }, 0);
    setPill(root, true, list.length + ' ' + L.servers + ' · ' + total + ' ' + L.players);
    if (!list.length) { if (empty) empty.textContent = L.noServers; return; }
    if (empty) empty.hidden = true;
    tbody.innerHTML = list.slice(0, limit).map(function (s) {
      return '<tr><td><b>' + esc(String(s.name || '').replace(/^TrueCombat:\s*Platinum\s*\|\s*/i, '')) + '</b>' + (s.password ? ' <span class="lock" title="' + L.password + '">🔒</span>' : '') +
        (s.ranked === true ? ' <span class="srv-tag ranked" title="' + L.rankedTip + '">' + L.ranked + '</span>' :
         s.ranked === false ? ' <span class="srv-tag" title="' + L.unrankedTip + '">' + L.unranked + '</span>' : '') +
        (s.need > 0 ? ' <span class="srv-tag need" title="' + L.needTip + '">' + (s.need === 1 ? L.need1 : L.needN.replace('{n}', s.need)) + '</span>' : '') +
        (s.verified ? ' <span class="srv-tag verified" title="' + L.verifiedTip + '">' + L.verified + '</span>' : '') +
        eacTag(s) +
        '<button type="button" class="addr" data-addr="' + esc(s.address) + '" title="' + L.copy + '">' + esc(s.address) + '</button>' +
        ' <a class="srv-join" href="' + (lang === 'en' ? '' : '../') + 'join#' + esc(s.address) + '">' + L.joinBtn + '</a></td>' +
        '<td>' + mapLabel(s.map) + '</td><td>' + (s.players || 0) + ' / ' + (s.maxPlayers || '?') + (s.bots ? ' <span class="srv-bots">+' + s.bots + ' ' + (s.bots === 1 ? L.bot : L.bots) + '</span>' : '') + '</td><td>' + esc(s.mode || '') + '</td></tr>';
    }).join('');
    renderBoards(list);
    var upd = root.querySelector('.srv-updated');
    if (upd && data.updated) { upd.textContent = L.updated + ' ' + new Date(data.updated).toLocaleTimeString(lang, { hour: '2-digit', minute: '2-digit' }); upd.hidden = false; }
  }
  /* live scoreboards for every server with someone on it (servers page) */
  var IMG = (lang === 'en' ? '' : '../') + 'img/';
  function mapArt(m) { var n = MAPS[String(m || '').toLowerCase()]; return IMG + (n ? 'map-' + n.toLowerCase() : 'hero-village-rooftop') + '-640.webp'; }
  function shortName(s) { return String(s || '').replace(/^TrueCombat:\s*Platinum\s*\|\s*/i, ''); }
  function renderBoards(list) {
    var box = document.querySelector('[data-boards]');
    if (!box) return;
    var busy = list.filter(function (s) { return (s.players || 0) + (s.bots || 0) > 0; });
    box.hidden = !busy.length;
    box.querySelector('.boards').innerHTML = busy.map(function (s) {
      var art = mapArt(s.map);
      var rows = (s.playerList || []).map(function (p, i) {
        return '<tr><td class="pos">' + (i + 1) + '</td><td class="who">' + esc(p.name) + '</td><td>' + num(p.score) + '</td><td class="ping">' + (p.ping || 0) + '</td></tr>';
      }).join('');
      return '<article class="board"><header style="background-image:linear-gradient(90deg,rgba(13,16,22,.94) 35%,rgba(13,16,22,.55)),url(' + art + ')">' +
        '<div><h3>' + esc(shortName(s.name)) + eacTag(s) + '</h3><p>' + mapLabel(s.map) + ' · ' + esc(s.mode || '') + '</p></div>' +
        '<span class="board-count"><b>' + (s.players || 0) + '</b>/' + (s.maxPlayers || '?') + (s.bots ? '<small>+' + s.bots + ' ' + (s.bots === 1 ? L.bot : L.bots) + '</small>' : '') + '</span></header>' +
        (rows ? '<table class="board-table"><thead><tr><th>#</th><th>' + L.player + '</th><th>' + L.score + '</th><th>' + L.ping + '</th></tr></thead><tbody>' + rows + '</tbody></table>'
              : '<p class="board-empty">' + L.emptyBoard + '</p>') +
        '<button type="button" class="addr" data-addr="' + esc(s.address) + '" title="' + L.copy + '">' + esc(s.address) + '</button></article>';
    }).join('');
  }
  /* checksum copy buttons (download page, release pages) */
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-copy]'); if (!b) return;
    var label = b.textContent;
    (navigator.clipboard ? navigator.clipboard.writeText(b.dataset.copy) : Promise.reject()).then(function () {
      b.textContent = L.copied; setTimeout(function () { b.textContent = label; }, 1400);
    }, function () {});
  });
  var boards = document.querySelector('[data-boards]');
  if (boards) boards.addEventListener('click', function (e) {
    var b = e.target.closest('.addr'); if (!b) return;
    var a = b.dataset.addr;
    (navigator.clipboard ? navigator.clipboard.writeText(a) : Promise.reject()).then(function () {
      b.textContent = L.copied; setTimeout(function () { b.textContent = a; }, 1400);
    }, function () {});
  });

  $all('[data-servers]').forEach(function (root) {
    root.addEventListener('click', function (e) {
      var b = e.target.closest('.addr'); if (!b) return;
      var a = b.dataset.addr;
      (navigator.clipboard ? navigator.clipboard.writeText(a) : Promise.reject()).then(function () {
        b.textContent = L.copied; setTimeout(function () { b.textContent = a; }, 1400);
      }, function () {});
    });
    function load() {
      api('/servers.json').then(function (d) { renderServers(root, d); }, function () {
        setPill(root, false, L.offline);
        var empty = root.querySelector('.srv-empty'); if (empty) empty.textContent = L.noServersOffline;
      });
    }
    load();
    if (TCP_API) setInterval(function () { if (!document.hidden) load(); }, boards ? 30000 : 60000);
  });

  var MID = /^[0-9a-f]{16}$/;
  function matchHref(id) { return 'match?id=' + encodeURIComponent(id); }

  /* latest match results (servers page) */
  function ago(iso) {
    var s = (Date.now() - new Date(iso).getTime()) / 1000;
    if (!(s >= 0)) return '';
    if (s < 90) return L.justNow;
    if (s < 3600) return L.minAgo.replace('{n}', Math.round(s / 60));
    if (s < 86400) return L.hAgo.replace('{n}', Math.round(s / 3600));
    return s < 7 * 86400 ? L.dAgo.replace('{n}', Math.round(s / 86400)) : fmtDate(iso);
  }
  $all('[data-recent]').forEach(function (root) {
    var list = root.querySelector('ol'), empty = root.querySelector('.srv-empty');
    function load() {
      api('/recent.json').then(function (d) {
        var ms = (d.matches || []).slice(0, parseInt(root.dataset.recent, 10) || 8);
        if (!ms.length) { empty.textContent = L.noResults; empty.hidden = false; return; }
        empty.hidden = true;
        list.innerHTML = ms.map(function (m) {
          var art = mapArt(m.map);
          var w = String(m.winner || '').toLowerCase();
          var res = w === 'specops' || w === 'terrorists' ? '<span class="res ' + w + '">' + L.wins_.replace('{t}', L[w]) + '</span>' :
                    (!w && m.rounds > 1 ? '<span class="res">' + L.draw + '</span>' : '');
          var mins = Math.max(1, Math.round((m.duration || 0) / 60));
          var bits = [esc(m.mode || ''), (m.rounds > 1 ? m.rounds + ' ' + L.rounds : ''), mins + ' ' + L.minutes, (m.players || 0) + ' ' + L.players].filter(Boolean).join(' · ');
          var mvp = m.mvp ? '<span class="mvp"><b>' + L.mvp + '</b> <a href="' + esc(profileHref(m.mvp.id)) + '">' + esc(m.mvp.name) + '</a> · ' + num(m.mvp.kills) + ' ' + L.kills.toLowerCase() + '</span>' : '';
          return '<li><img src="' + art + '" alt="" width="120" height="68" loading="lazy"><div class="r-main"><p class="r-top">' + (MID.test(m.id || '') ? '<a href="' + matchHref(m.id) + '"><b>' + mapLabel(m.map) + '</b></a>' : '<b>' + mapLabel(m.map) + '</b>') + res + '</p><p class="r-sub">' + bits + '</p></div>' +
            '<div class="r-side">' + mvp + '<span class="r-when"><time datetime="' + esc(m.ended) + '">' + ago(m.ended) + '</time>' + (m.server ? ' · ' + esc(shortName(m.server)) : '') + '</span></div></li>';
        }).join('');
      }, function () { empty.textContent = L.resultsOffline; empty.hidden = false; });
    }
    load();
    if (TCP_API) setInterval(function () { if (!document.hidden) load(); }, 60000);
  });

  $all('.official .addr').forEach(function (b) {
    b.addEventListener('click', function () {
      var a = b.dataset.addr;
      (navigator.clipboard ? navigator.clipboard.writeText(a) : Promise.reject()).then(function () {
        b.textContent = L.copied; setTimeout(function () { b.textContent = a; }, 1400);
      }, function () {});
    });
  });
  /* official server cards are static HTML; they get the anti-cheat badge once the live list reports it on */
  if (document.querySelector('.official .addr')) api('/servers.json').then(function (d) {
    var list = d.servers || [];
    $all('.official article').forEach(function (card) {
      var b = card.querySelector('.addr'), port = b && b.dataset.addr.split(':').pop();
      var s = list.filter(function (x) { return String(x.address).split(':').pop() === port && (x.verified || /official/i.test(x.name || '')); })[0];
      var tag = eacTag(s), first = card.querySelector('.srv-tag');
      if (!tag || !first || card.querySelector('.srv-tag.eac')) return;
      var row = document.createElement('span'); row.className = 'srv-tags';
      first.parentNode.insertBefore(row, first); row.appendChild(first); row.insertAdjacentHTML('beforeend', tag);
    });
  }, function () {});
  $all('[data-live]').forEach(function (el) {
    api('/servers.json').then(function (d) {
      var list = d.servers || [], p = list.reduce(function (n, x) { return n + (x.players || 0); }, 0);
      if (!list.length) return;
      el.textContent = (p ? L.liveNow : L.liveIdle).replace('{p}', p).replace('{s}', list.length);
      el.hidden = false;
    }, function () {});
  });

  /* top five on the home page: last 30 days, or all time while the month is still quiet */
  $all('[data-top]').forEach(function (root) {
    function show(d, period) {
      var rows = (d.players || []).slice().sort(function (a, b) { return (b.rating || 0) - (a.rating || 0); }).slice(0, 5);
      if (!rows.length) return false;
      root.querySelector('[data-top-period]').textContent = period === '30d' ? L.top30 : L.topAll;
      root.querySelector('ol').innerHTML = rows.map(function (p, i) {
        return '<li><span class="pos">' + (i + 1) + '</span><a class="who" href="' + esc(profileHref(p.id)) + '">' + esc(p.name) + '</a>' + badge(p.rank) +
          '<span class="stat"><b>' + num(p.rating) + '</b> ' + L.rating + '</span><span class="stat"><b>' + kdOf(p).toFixed(2) + '</b> ' + L.kd + '</span></li>';
      }).join('');
      root.hidden = false; return true;
    }
    api('/leaderboard.json?limit=50&period=30d').then(function (d) {
      if (!show(d, '30d')) return api('/leaderboard.json?limit=50&period=all').then(function (a) { show(a, 'all'); });
    }).catch(function () {});
  });

  /* weekly highlights on the home page (bridge /recap.json): the last 7 days, or 30 while the week is quiet */
  var WPAGES = 'ak-47 ak-74m-spetsnaz akimbo-beretta akimbo-glock aks-74u-sd aks-74u beretta desert-eagle dynamite glock knife m16 m3-super-90 m4-sopmod m4 m590-compact m76 m83-smoke mac-10-sd mac-10 mk3a2-m26 mp5-10 mp5sd psg-1 r93 sig-550-sd sig-552 spas-12 spr-sd sr-8 ump45 xm84-stun'.split(' ');
  $all('[data-week]').forEach(function (root) {
    function fill(t, o) { return String(t).replace(/\{(\w+)\}/g, function (m, k) { return o[k] != null ? o[k] : m; }); }
    function who(p) { return '<a class="wk-name" href="' + esc(profileHref(p.id)) + '">' + esc(p.name) + '</a>'; }
    function mapName(m) { return MAPS[String(m || '').toLowerCase()] || esc(String(m || '').replace(/^obj_/, '')); }
    function card(cls, label, body, sub) {
      return '<article class="wk-card ' + cls + '"><span class="wk-label">' + label + '</span>' + body + (sub ? '<span class="wk-sub">' + sub + '</span>' : '') + '</article>';
    }
    function show(d) {
      var month = d.days > 7, cards = [];
      if (!d.matches) return false;
      var stats = [[L.wkMatches, d.matches], [L.wkPlayers, d.players], [L.wkNew, d.newPlayers], [L.wkKills, d.kills], [L.wkHs, d.headshots],
                   [L.wkHours, Math.round((d.timePlayed || 0) / 3600)]];
      var hero = d.mostXp || d.mostKills, busy = (d.maps || [])[0];
      var bg = mapArt(busy ? busy.map : (d.bestMatch || {}).map).replace('-640.webp', '.webp');
      var feature = hero ? '<article class="wk-hero" style="--wk-art: url(' + bg + ')"><span class="wk-label">' + (month ? L.wkPotm : L.wkPotw) + '</span>' +
        '<p class="wk-big">' + who(hero) + '</p><p class="wk-sub">' + (d.mostXp ? fill(L.wkXp, { n: num(d.mostXp.value), m: num(d.mostXp.matches) }) : fill(L.wkKillsV, { n: num(hero.value) })) + '</p>' +
        '<a class="wk-more" href="' + esc(profileHref(hero.id)) + '">' + L.wkProfile + '</a></article>' : '';
      if (d.bestMatch) cards.push(card('best', L.wkBest, '<p class="wk-val">' + who(d.bestMatch) + '</p>',
        fill(L.wkBestV, { k: num(d.bestMatch.kills), map: mapName(d.bestMatch.map) }) + (MID.test(d.bestMatch.match || '') ? ' · <a href="' + matchHref(d.bestMatch.match) + '">' + L.wkReport + '</a>' : '')));
      if (d.mostKills) cards.push(card('kills', L.wkMostKills, '<p class="wk-val">' + who(d.mostKills) + '</p>', fill(L.wkKillsV, { n: num(d.mostKills.value) })));
      if (d.mostWins) cards.push(card('wins', L.wkWins, '<p class="wk-val">' + who(d.mostWins) + '</p>', fill(L.wkWinsV, { n: num(d.mostWins.value) })));
      if (d.biggestClimb && d.biggestClimb.value > 0) cards.push(card('climb', L.wkClimb, '<p class="wk-val">' + who(d.biggestClimb) + '</p>', fill(L.wkClimbV, { n: num(Math.round(d.biggestClimb.value)) })));
      if (d.bestKd) cards.push(card('kd', L.wkKd, '<p class="wk-val">' + who(d.bestKd) + '</p>', Number(d.bestKd.value).toLocaleString(lang, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' ' + L.kd));
      if (d.mostActive) cards.push(card('active', L.wkActive, '<p class="wk-val">' + who(d.mostActive) + '</p>', fill(L.wkMatchesN, { n: num(d.mostActive.value) })));
      if (d.topWeapon) {
        var slug = String(d.topWeapon.weapon).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
        var wn = WPAGES.indexOf(slug) >= 0 ? '<a class="wk-name" href="weapon-' + slug + '">' + esc(d.topWeapon.weapon) + '</a>' : '<span class="wk-name">' + esc(d.topWeapon.weapon) + '</span>';
        cards.push(card('weapon', month ? L.wkWeaponM : L.wkWeapon, '<p class="wk-val">' + wn + '</p>', fill(L.wkWeaponV, { k: num(d.topWeapon.kills), h: num(d.topWeapon.headshots) })));
      }
      if (busy) {
        var mn = MAPS[String(busy.map).toLowerCase()];
        cards.push(card('map', L.wkMap, '<p class="wk-val">' + (mn ? '<a class="wk-name" href="map-' + mn.toLowerCase() + '">' + mn + '</a>' : '<span class="wk-name">' + mapName(busy.map) + '</span>') + '</p>',
          fill(L.wkMatchesN, { n: num(busy.matches) })));
      }
      root.innerHTML = '<header class="wk-head"><div><span class="eyebrow">' + L.wkEye + '</span><h3>' + (month ? L.wkTitle30 : L.wkTitle7) + '</h3>' +
        '<p class="muted">' + (month ? L.wkSub30 : L.wkSub7) + '</p></div><a class="wk-all" href="leaderboards">' + L.wkBoards + '</a></header>' +
        '<dl class="wk-stats">' + stats.map(function (x) { return '<div><dt>' + x[0] + '</dt><dd>' + num(x[1]) + '</dd></div>'; }).join('') + '</dl>' +
        '<div class="wk-grid">' + feature + '<div class="wk-cards">' + cards.join('') + '</div></div>';
      root.hidden = false;
      return true;
    }
    api('/recap.json?days=7').then(function (d) {
      if ((d.matches || 0) >= 3 && show(d)) return;
      return api('/recap.json?days=30').then(function (m) { if (!show(m)) show(d); });
    }).catch(function () {});
  });

  /* weapon comparison (weapons page): cards carry their stats in data-w */
  (function () {
    var cards = $all('.wcard[data-w]');
    if (!cards.length) return;
    var picked = [];
    var panel = document.createElement('aside');
    panel.className = 'wcompare'; panel.hidden = true; panel.setAttribute('aria-live', 'polite');
    document.body.appendChild(panel);
    function nameOf(c) { return c.querySelector('h3').textContent; }
    function stats(c) {
      var w = JSON.parse(c.dataset.w);
      var full = w.shell ? w.rl * w.mag : w.rl;
      return { dmg: w.dmg, pel: w.pel, rpm: w.rpm, dps: Math.round(w.dmg * w.rpm / 60), mag: w.mag, res: w.res, empty: w.mag / w.rpm * 60, reload: full / 1000 };
    }
    var ROWS = [
      ['cmpDmg', 'dmg', 1, function (s) { return s.dmg + (s.pel ? ' <small>(' + s.pel + ' ' + L.cmpPellets + ')</small>' : ''); }],
      ['cmpRpm', 'rpm', 1, function (s) { return s.rpm + ' <small>rpm</small>'; }],
      ['cmpDps', 'dps', 1, function (s) { return num(s.dps); }],
      ['cmpMag', 'mag', 1, function (s) { return s.mag + ' <small>/ ' + s.res + '</small>'; }],
      ['cmpEmpty', 'empty', 0, function (s) { return s.empty.toFixed(1) + ' s'; }],
      ['cmpReload', 'reload', -1, function (s) { return s.reload.toFixed(1) + ' s'; }]
    ];
    function draw() {
      cards.forEach(function (c) {
        var on = picked.indexOf(c) >= 0, b = c.querySelector('.wc-add');
        c.classList.toggle('picked', on); b.setAttribute('aria-pressed', String(on)); b.textContent = on ? L.cmpOn : L.cmpAdd;
      });
      if (!picked.length) { panel.hidden = true; document.body.classList.remove('has-compare'); return; }
      var ss = picked.map(stats);
      var head = '<tr><th scope="col"><span class="sr-only">' + L.cmpTitle + '</span></th>' + picked.map(function (c, i) {
        return '<th scope="col">' + esc(nameOf(c)) + '<button type="button" class="wc-x" data-i="' + i + '" aria-label="' + L.close + ': ' + esc(nameOf(c)) + '">×</button></th>';
      }).join('') + '</tr>';
      var body = ROWS.map(function (r) {
        var vals = ss.map(function (s) { return s[r[1]]; });
        var best = r[2] > 0 ? Math.max.apply(null, vals) : r[2] < 0 ? Math.min.apply(null, vals) : null;
        return '<tr><th scope="row">' + L[r[0]] + '</th>' + ss.map(function (s, i) {
          var win = best !== null && ss.length > 1 && vals[i] === best;
          return '<td' + (win ? ' class="best"' : '') + '>' + r[3](s) + '</td>';
        }).join('') + '</tr>';
      }).join('');
      panel.innerHTML = '<div class="wrap"><header><h2>' + L.cmpTitle + '</h2><span class="muted">' + (picked.length < 3 ? L.cmpHint : '') + '</span>' +
        '<button type="button" class="btn btn-ghost wc-clear">' + L.cmpClear + '</button><button type="button" class="wc-min" aria-expanded="' + !panel.classList.contains('min') + '" aria-label="' + L.cmpTitle + '">' + CHEV + '</button></header>' +
        '<div class="table-scroll"><table>' + head + body + '</table></div><p class="wnote">' + L.cmpNote + '</p></div>';
      panel.hidden = false; document.body.classList.add('has-compare');
    }
    panel.addEventListener('click', function (e) {
      if (e.target.closest('.wc-clear')) { picked = []; panel.classList.remove('min'); draw(); return; }
      var m = e.target.closest('.wc-min'); if (m) { m.setAttribute('aria-expanded', String(!panel.classList.toggle('min'))); return; }
      var x = e.target.closest('.wc-x'); if (x) { picked.splice(+x.dataset.i, 1); draw(); }
    });
    cards.forEach(function (c) {
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'wc-add'; b.textContent = L.cmpAdd; b.setAttribute('aria-pressed', 'false');
      c.querySelector('header').appendChild(b);
      b.addEventListener('click', function () {
        var i = picked.indexOf(c);
        if (i >= 0) picked.splice(i, 1); else { if (picked.length >= 3) picked.shift(); picked.push(c); }
        draw();
      });
    });
  })();

  /* ---------- leaderboards and player profiles (stats service JSON, tools/server-bridge/tcp_stats.py) ---------- */
  function num(n) { return (Number(n) || 0).toLocaleString(lang); }
  function pct(n) { return Math.round((n || 0) * 100) + '%'; }
  function badge(r) { return r ? '<span class="badge" title="' + esc(r.title) + '">' + esc(r.short) + '</span>' : ''; }
  function dur(s) { var h = Math.floor((s || 0) / 3600), m = Math.round(((s || 0) % 3600) / 60); return h ? h + ' ' + L.hours + ' ' + m + ' ' + L.minutes : m + ' ' + L.minutes; }
  function kdOf(p) { return p.deaths ? p.kills / p.deaths : (p.kills || 0); }
  function profileHref(id) { return 'player?id=' + encodeURIComponent(id); }
  var PID = /^[0-9a-f]{16}$/;

  $all('[data-leaderboard]').forEach(function (root) {
    var tbody = root.querySelector('tbody');
    var empty = root.querySelector('.lb-empty');
    var search = root.querySelector('[data-lb-search]');
    var state = { period: 'all', sort: 'rating', data: {}, found: null };
    function prep(p) { p.kd = kdOf(p); p.hs = p.kills ? p.headshots / p.kills : 0; p.xp = p.rank ? p.rank.xp : 0; return p; }
    function row(p, i) {
      return '<tr><td class="rank">' + (i + 1) + '</td><td><a class="who" href="' + esc(profileHref(p.id)) + '">' + esc(p.name) + '</a></td>' +
        '<td>' + badge(p.rank) + '</td><td>' + num(p.rating) + '</td><td>' + num(p.matches) + '</td><td>' + num(p.kills) +
        '</td><td>' + p.kd.toFixed(2) + '</td><td>' + pct(p.hs) + '</td><td>' + num(p.wins) + '</td><td>' + esc(p.topWeapon || '–') + '</td></tr>';
    }
    function draw() {
      var d = state.data[state.period];
      if (!d) return;
      var rows = (state.found || d.players || []).slice().map(prep);
      rows.sort(function (a, b) { return (b[state.sort] || 0) - (a[state.sort] || 0) || (b.kills || 0) - (a.kills || 0); });
      setPill(root, true, num(d.matches) + ' ' + L.matches);
      if (!rows.length) { empty.textContent = state.found ? L.noPlayer : L.lbEmpty; empty.hidden = false; tbody.innerHTML = ''; return; }
      empty.hidden = true;
      tbody.innerHTML = rows.slice(0, 100).map(row).join('');
    }
    function load() {
      if (state.data[state.period]) { draw(); return; }
      api('/leaderboard.json?limit=500&period=' + state.period).then(function (d) { state.data[state.period] = d; draw(); }, function () {
        setPill(root, false, TCP_API ? L.offline : L.soon); empty.textContent = L.lbOffline; empty.hidden = false;
      });
    }
    /* old links: leaderboards.html#player=<id> now open the profile page */
    var old = /player=([0-9a-f]{16})/.exec(location.hash);
    if (old) location.replace(profileHref(old[1]));
    if (search && !TCP_API) search.hidden = true;
    if (search && TCP_API) {
      var timer = null;
      function find() {
        var q = search.q.value.trim();
        if (q.length < 2) { state.found = null; draw(); return; }
        api('/search.json?q=' + encodeURIComponent(q)).then(function (d) { state.found = d.players || []; draw(); }, function () {});
      }
      search.addEventListener('submit', function (e) { e.preventDefault(); find(); });
      search.q.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(find, 300); });
    }
    $all('[data-period]', root).forEach(function (b) {
      b.addEventListener('click', function () {
        $all('[data-period]', root).forEach(function (o) { o.setAttribute('aria-pressed', String(o === b)); });
        state.period = b.dataset.period; load();
      });
    });
    $all('[data-sort]', root).forEach(function (b) {
      b.addEventListener('click', function () {
        $all('[data-sort]', root).forEach(function (o) { o.setAttribute('aria-pressed', String(o === b)); });
        state.sort = b.dataset.sort; draw();
      });
    });
    load();
  });

  /* ---------- optional player accounts (same origin: truecombat.eu/api/account) ----------
     Everything here stays quiet while the account service is not running: the profile and leaderboards
     look exactly as before, and the account page says accounts open with the next update. */
  var ACCT = '/api/account';
  function acctFetch(path, opts) {
    return fetch(ACCT + path, Object.assign({ credentials: 'same-origin', cache: 'no-store' }, opts || {})).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (d) {
        if (!r.ok) { var e = new Error(d.error || ('HTTP ' + r.status)); e.status = r.status; throw e; }
        return d;
      });
    });
  }
  var TICK = '<svg class="acct-tick" width="14" height="14" viewBox="0 0 24 24" role="img" aria-label="' + esc(L.verified) + '"><title>' + esc(L.verified) +
    '</title><circle cx="12" cy="12" r="11" fill="currentColor"/><path d="M7 12.5l3.2 3.2L17 9" fill="none" stroke="#0d1016" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  function profileUrl(name) { return 'player?u=' + encodeURIComponent(name); }
  var acctNamesP = null;
  function acctNames() {   // stats id -> account name of every public account
    if (!acctNamesP) acctNamesP = fetch(ACCT + '/names.json').then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).catch(function () { return {}; });
    return acctNamesP;
  }
  /* links to a profile by id show the account name with a tick, and lead to the short profile address */
  if (document.querySelector('[data-leaderboard],[data-top],[data-week],[data-recent],[data-servers],[data-player],[data-match],[data-statboard],[data-pf-detail]')) {
    acctNames().then(function (names) {
      if (!Object.keys(names).length) return;
      var busy = false;
      function decorate() {
        busy = false;
        $all('a[href^="player?id="]:not([data-acct-done])').forEach(function (a) {
          a.setAttribute('data-acct-done', '');
          var id = (a.getAttribute('href').split('id=')[1] || '').split('&')[0];
          var name = names[id];
          if (!name) return;
          a.textContent = name;
          a.setAttribute('href', profileUrl(name));
          a.insertAdjacentHTML('beforeend', ' ' + TICK);
        });
      }
      decorate();
      if (window.MutationObserver) new MutationObserver(function () { if (!busy) { busy = true; requestAnimationFrame(decorate); } }).observe(document.body, { childList: true, subtree: true });
    });
  }
  /* the player page: player?u=<account name> or player?id=<stats id> */
  var PROFILE = new Promise(function (done) {
    var sp = new URLSearchParams(location.search), id = (sp.get('id') || '').toLowerCase(), u = sp.get('u') || '';
    if (!u) return done({ id: id, acct: null });
    acctFetch('/profile?u=' + encodeURIComponent(u)).then(function (a) { done({ id: a.statsId, acct: a }); },
      function () { done({ id: '', acct: null, missing: true }); });
  });

  /* Team Terminus: the Twin T mark and the ribbon on a team member's profile (membership is set on the server) */
  var TWIN_T = '<svg class="tt-mark" width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M0 3H7V14L5 11V6H2Z M16 3H9V14L11 11V6H14Z"/></svg>';
  function teamHTML(t) {
    if (!t || !t.role) return '';
    var studio = /^(de|fr|pl)$/.test(lang) ? '../studio#roster' : 'studio#roster';   // the studio page is English and Dutch only
    return '<a class="tt-ribbon" href="' + studio + '" title="' + esc(L.teamTip) + '">' + TWIN_T + '<span class="tt-name">Team Terminus</span><span class="tt-role">' + esc(t.role) + '</span></a>';
  }
  function badgesHTML(list) {
    list = list || [];
    var b = list.indexOf('trusted') >= 0 ? 'trusted' : list.indexOf('clean') >= 0 ? 'clean' : '';
    if (!b) return '';
    return '<span class="acct-badge ' + b + '" title="' + esc(b === 'trusted' ? L.badgeTrustedTip : L.badgeCleanTip) + '">' + esc(b === 'trusted' ? L.badgeTrusted : L.badgeClean) + '</span>';
  }
  function clock(unix) { var d = new Date(unix * 1000); return ('0' + d.getHours()).slice(-2) + ':' + ('0' + d.getMinutes()).slice(-2); }
  /* passkeys (WebAuthn): the browser speaks ArrayBuffers, our API speaks base64url */
  function unb64u(t) {
    t = String(t || '').replace(/-/g, '+').replace(/_/g, '/');
    while (t.length % 4) t += '=';
    var b = atob(t), u = new Uint8Array(b.length);
    for (var i = 0; i < b.length; i++) u[i] = b.charCodeAt(i);
    return u.buffer;
  }
  function b64u(buf) {
    var u = new Uint8Array(buf), t = '';
    for (var i = 0; i < u.length; i++) t += String.fromCharCode(u[i]);
    return btoa(t).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }
  function passkeysWork() { return !!(window.PublicKeyCredential && navigator.credentials && navigator.credentials.create); }
  function passkeyError(x) { return x && (x.name === 'NotAllowedError' || x.name === 'AbortError') ? L.acctPasskeyCancelled : (x && x.message) || String(x); }
  function deviceLabel() {
    var u = navigator.userAgent;
    return /iPhone|iPad/.test(u) ? 'iPhone' : /Android/.test(u) ? 'Android' : /Mac OS X/.test(u) ? 'Mac' : /Windows/.test(u) ? 'Windows' : L.acctPasskeyName;
  }

  $all('[data-account]').forEach(function (root) {
    function q(sel) { return root.querySelector(sel); }
    var me = null, poll = null;
    /* ?pair=<code> comes from the QR code the launcher shows; it survives the Discord sign-in in this tab */
    var PAIR_KEY = 'tcp-pair', pair = '', pairAsked = false;
    try {
      var fromUrl = new URLSearchParams(location.search).get('pair') || '';
      if (/^[0-9a-f]{32}$/.test(fromUrl)) { sessionStorage.setItem(PAIR_KEY, fromUrl); history.replaceState(null, '', location.pathname); }
      pair = sessionStorage.getItem(PAIR_KEY) || '';
    } catch (e) { pair = ''; }
    function pairDone() { pair = ''; try { sessionStorage.removeItem(PAIR_KEY); } catch (e) {} }
    function pairCard(a) {
      if (!pair || pairAsked || a.banned) return;
      pairAsked = true;
      var card = q('[data-acct-pair]'), state = q('[data-acct-pair-state]');
      function say(t) { state.textContent = t; state.hidden = false; $all('[data-acct-pair-yes],[data-acct-pair-no]', card).forEach(function (b) { b.hidden = true; }); }
      acctFetch('/pair/info?id=' + pair).then(function (r) {
        card.hidden = false;
        q('[data-acct-pair-label]').textContent = r.label || 'PC';
        q('[data-acct-pair-key]').textContent = r.key || '';
        if (r.state !== 'waiting') { pairDone(); say(r.state === 'linked' && r.linkedHere ? L.acctPairDone : L.acctPairGone); }
        card.scrollIntoView({ block: 'center' });
      }, function () { card.hidden = false; pairDone(); say(L.acctPairGone); });
      function answer(yes) {
        post(yes ? '/pair/approve' : '/pair/refuse', { id: pair }).then(function () { pairDone(); say(yes ? L.acctPairDone : L.acctPairRefused); if (yes) refresh(); },
          function (x) { pairDone(); say(x.status === 410 ? L.acctPairGone : x.message); });
      }
      q('[data-acct-pair-yes]').onclick = function () { answer(true); };
      q('[data-acct-pair-no]').onclick = function () { answer(false); };
    }
    function show(which) { ['out', 'signup', 'in', 'off'].forEach(function (k) { q('[data-acct-' + k + ']').hidden = k !== which; }); }
    function post(path, body) {
      return acctFetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF': (me && me.csrf) || '' }, body: JSON.stringify(body || {}) });
    }
    function err(sel, e) { var el = q(sel); el.textContent = e ? (e.message || String(e)) : ''; el.hidden = !e; }
    function render(d) {
      me = d;
      if (!d.signedIn) {
        show('out');
        var why = { failed: L.acctSigninFailed, discord: L.acctSigninDiscord, slow: L.acctSigninSlow }[new URLSearchParams(location.search).get('signin') || ''];
        if (why) q('[data-acct-lede]').textContent = why;
        else if (pair) q('[data-acct-lede]').textContent = L.acctPairSignin;
        q('[data-acct-passkey-login]').hidden = !passkeysWork();
        return;
      }
      if (d.needsSignup) { show('signup'); q('[data-acct-as]').textContent = (d.discord && d.discord.name) || ''; return; }
      try { sessionStorage.removeItem('tcp-nb-off'); } catch (x) { /* fine */ }       // signed in: the bell may ask again
      var a = d.account;
      show('in');
      q('[data-acct-title]').innerHTML = esc(a.name) + ' ' + TICK;
      q('[data-acct-lede]').textContent = L.acctLedeIn;
      q('[data-acct-name]').textContent = a.name;
      var prof = q('[data-acct-profile]');
      prof.href = profileUrl(a.name);
      prof.hidden = a.visibility !== 'public';
      q('[data-acct-rename] input').placeholder = a.name;
      q('[data-acct-rename-note]').textContent = a.nameReserved === false ? L.acctNameFree : a.nameChangeIn > 0 ? L.acctRenameIn.replace('{n}', Math.ceil(a.nameChangeIn / 86400)) : L.acctRenameNow;
      q('[data-acct-public]').checked = a.visibility === 'public';
      q('[data-acct-discord]').checked = !!a.showDiscord;
      var keys = (a.keys || []).filter(function (k) { return !k.retired; });
      q('[data-acct-pcs]').textContent = L.acctPcs.replace('{n}', keys.length);
      q('[data-acct-keys]').innerHTML = keys.length ? keys.map(function (k) {
        return '<li><b>' + esc(k.label || 'PC') + '</b> <span class="muted">' + L.acctLinkedOn.replace('{d}', fmtDate(new Date(k.linked * 1000).toISOString())) +
          ' · ' + esc(k.id.slice(0, 8)) + '</span><button type="button" class="btn" data-unlink="' + esc(k.id) + '">' + L.acctUnlink + '</button></li>';
      }).join('') : '<li class="muted">' + L.acctNoPcs + '</li>';

      var banned = q('[data-acct-banned]');
      banned.hidden = !a.banned;
      if (a.banned) {
        q('[data-acct-banned-text]').textContent = L.acctBanned.replace('{until}', a.banned.until ? L.acctBannedUntil.replace('{d}', fmtDate(new Date(a.banned.until * 1000).toISOString())) : L.acctBannedForever) +
          (a.banned.reason ? ' ' + L.acctBannedWhy.replace('{r}', a.banned.reason) : '');
      }
      var bl = q('[data-acct-badges]'), former = (a.formerly || []).length ? '<span class="acct-formerly">' + esc(L.acctFormerly.replace('{names}', a.formerly.join(', '))) + '</span>' : '';
      bl.innerHTML = teamHTML(a.team) + badgesHTML(a.badges) + former;
      bl.hidden = !bl.innerHTML;
      q('[data-acct-weekly]').checked = !!a.weekly;

      var lfs = a.lookingForSquad, lf = q('[data-acct-lfs]');
      q('[data-acct-lfs-state]').textContent = lfs ? L.acctLfsOn.replace('{t}', clock(lfs.until)) : L.acctLfsOff;
      q('[data-acct-lfs-state]').classList.toggle('ok', !!lfs);
      if (lfs && document.activeElement !== lf.note) lf.note.value = lfs.note || '';
      q('[data-acct-lfs-off]').hidden = !lfs;

      var pks = a.passkeys || [];
      q('[data-acct-passkeys]').innerHTML = pks.length ? pks.map(function (k) {
        return '<li><b>' + esc(k.label || L.acctPasskeyName) + '</b> <span class="muted">' + L.acctPasskeyAdded.replace('{d}', fmtDate(new Date(k.created * 1000).toISOString())) +
          (k.used ? ' · ' + L.acctPasskeyUsed.replace('{d}', fmtDate(new Date(k.used * 1000).toISOString())) : '') +
          '</span><button type="button" class="btn" data-passkey-remove="' + esc(k.id) + '">' + L.acctRemove + '</button></li>';
      }).join('') : '<li class="muted">' + L.acctPasskeyNone + '</li>';
      q('[data-acct-passkey-add]').hidden = !passkeysWork();
      if (!passkeysWork()) err('[data-acct-passkey-error]', new Error(L.acctPasskeyUnsupported));
      pairCard(a);
    }
    function refresh() { return acctFetch('/me').then(render, function () { show('off'); }); }
    refresh();

    var form = q('[data-acct-signup-form]'), timer = null;
    form.name.addEventListener('input', function () {
      clearTimeout(timer);
      var v = form.name.value.trim(), hint = q('[data-acct-check]');
      if (v.length < 3) return;
      hint.textContent = L.acctChecking;
      timer = setTimeout(function () {
        acctFetch('/check?name=' + encodeURIComponent(v)).then(function (r) { hint.textContent = r.ok ? L.acctFree : r.reason; hint.classList.toggle('bad', !r.ok); }, function () {});
      }, 350);
    });
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      err('[data-acct-error]', null);
      post('/signup', { name: form.name.value, visibility: form.visibility.value, age13: form.age13.checked }).then(function (d) {
        // came here from a devlog post's comment section: go back to it
        var nx = new URLSearchParams(location.search).get('next') || '';
        if (d && d.account && /^\/(?:(?:nl|de|fr|pl)\/)?devlog-[a-z0-9][a-z0-9-]{0,79}(?:\.html)?$/.test(nx)) { location.href = nx + '#comments'; return; }
        render(d);
      }, function (x) { err('[data-acct-error]', x); });
    });
    q('[data-acct-rename]').addEventListener('submit', function (e) {
      e.preventDefault();
      err('[data-acct-rename-error]', null);
      post('/name', { name: e.target.name.value }).then(function (d) { e.target.reset(); render(d); }, function (x) { err('[data-acct-rename-error]', x); });
    });
    q('[data-acct-public]').addEventListener('change', function (e) { post('/settings', { visibility: e.target.checked ? 'public' : 'hidden' }).then(render, refresh); });
    q('[data-acct-discord]').addEventListener('change', function (e) { post('/settings', { showDiscord: e.target.checked }).then(render, refresh); });
    q('[data-acct-link]').addEventListener('click', function () {
      var state = q('[data-acct-link-state]');
      clearInterval(poll);
      post('/link/start').then(function (r) {
        state.textContent = L.acctLinkOpen; state.hidden = false;
        location.href = r.url;
        var until = Date.now() + r.expires_in * 1000;
        poll = setInterval(function () {
          if (document.hidden) return;
          acctFetch('/link/status?code=' + r.code).then(function (s) {
            if (s.state === 'linked') { clearInterval(poll); state.textContent = L.acctLinkDone; refresh(); }
            else if (s.state === 'expired' || Date.now() > until) { clearInterval(poll); state.textContent = L.acctLinkExpired; }
          }, function () {});
        }, 2000);
      }, function (x) { state.textContent = x.message; state.hidden = false; });
    });
    q('[data-acct-keys]').addEventListener('click', function (e) {
      var b = e.target.closest('[data-unlink]');
      if (!b) return;
      if (!b.classList.contains('sure')) { b.classList.add('sure'); b.textContent = L.acctSure; return; }
      post('/unlink', { key: b.dataset.unlink }).then(render, refresh);
    });
    q('[data-acct-signout]').addEventListener('click', function () { post('/logout').then(function () { location.replace('account'); }, function () {}); });
    q('[data-acct-weekly]').addEventListener('change', function (e) { post('/settings', { weekly: e.target.checked }).then(render, refresh); });
    q('[data-acct-lfs]').addEventListener('submit', function (e) {
      e.preventDefault();
      err('[data-acct-lfs-error]', null);
      post('/lfs', { on: true, note: e.target.note.value, hours: parseInt(e.target.hours.value, 10) || 2 }).then(render, function (x) { err('[data-acct-lfs-error]', x); });
    });
    q('[data-acct-lfs-off]').addEventListener('click', function () {
      err('[data-acct-lfs-error]', null);
      post('/lfs', { on: false }).then(function (d) { q('[data-acct-lfs]').note.value = ''; render(d); }, function (x) { err('[data-acct-lfs-error]', x); });
    });
    q('[data-acct-passkey-add]').addEventListener('click', function () {
      err('[data-acct-passkey-error]', null);
      post('/passkey/register/begin').then(function (r) {
        var o = r.options;
        o.challenge = unb64u(o.challenge);
        o.user.id = unb64u(o.user.id);
        o.excludeCredentials = (o.excludeCredentials || []).map(function (c) { return { type: c.type, id: unb64u(c.id) }; });
        return navigator.credentials.create({ publicKey: o }).then(function (c) {
          return post('/passkey/register/finish', { ticket: r.ticket, id: b64u(c.rawId), label: deviceLabel(),
            clientDataJSON: b64u(c.response.clientDataJSON), attestationObject: b64u(c.response.attestationObject) });
        });
      }).then(render, function (x) { err('[data-acct-passkey-error]', new Error(passkeyError(x))); });
    });
    q('[data-acct-passkeys]').addEventListener('click', function (e) {
      var b = e.target.closest('[data-passkey-remove]');
      if (!b) return;
      if (!b.classList.contains('sure')) { b.classList.add('sure'); b.textContent = L.acctRemoveSure; return; }
      post('/passkey/remove', { id: b.dataset.passkeyRemove }).then(render, refresh);
    });
    q('[data-acct-passkey-login]').addEventListener('click', function () {
      err('[data-acct-passkey-login-error]', null);
      post('/passkey/login/begin').then(function (r) {
        var o = r.options;
        o.challenge = unb64u(o.challenge);
        o.allowCredentials = [];
        return navigator.credentials.get({ publicKey: o }).then(function (c) {
          return post('/passkey/login/finish', { ticket: r.ticket, id: b64u(c.rawId), clientDataJSON: b64u(c.response.clientDataJSON),
            authenticatorData: b64u(c.response.authenticatorData), signature: b64u(c.response.signature),
            userHandle: c.response.userHandle ? b64u(c.response.userHandle) : '' });
        });
      }).then(render, function (x) { err('[data-acct-passkey-login-error]', new Error(passkeyError(x))); });
    });
    q('[data-acct-panic]').addEventListener('click', function (e) {
      var b = e.currentTarget;
      if (!b.classList.contains('sure')) { b.classList.add('sure'); b.textContent = L.acctPanicSure; return; }
      post('/panic', { confirm: true }).then(function () {
        me = null;
        return refresh().then(function () { q('[data-acct-lede]').textContent = L.acctPanicDone; });
      }, function () {});
    });
    q('[data-acct-delete]').addEventListener('submit', function (e) {
      e.preventDefault();
      err('[data-acct-delete-error]', null);
      post('/delete', { confirm: e.target.confirm.value }).then(function () { location.replace('./'); }, function (x) { err('[data-acct-delete-error]', x); });
    });
  });

  /* ---------- clans: directory, clan pages, your clan (tools/accounts/tcp_clans.py) ---------- */
  /* The clan palette and emblem parts. The game (tcp_clans.h) and the launcher draw the same 22 colours by index. */
  var CLAN_COLOURS = ['#e8ecf1', '#f05f5f', '#7bd680', '#f4d05c', '#73a3fa', '#61d1f2', '#db80eb', '#b9c0ca', '#ff9e2e', '#9aa3ad', '#59c08f',
    '#c9a76a', '#4f8ad8', '#e0607e', '#9b7be8', '#3fb8b0', '#d9e36a', '#ff7aa8', '#8fd1ff', '#c47b4f', '#5fd6c3', '#ffd9a0'];
  var EMB_SHAPES = ['M8 4H56L60 8V40Q60 58 32 66Q4 58 4 40V8Z', 'M32 3A31 31 0 1 1 31.9 3Z', 'M32 2L60 18V50L32 66L4 50V18Z', 'M32 2L62 34L32 66L2 34Z',
    'M6 6H58V62H6Z', 'M4 6H60V44L32 66L4 44Z', 'M32 2L41 12H56V27L62 34L56 41V56H41L32 66L23 56H8V41L2 34L8 27V12H23Z', 'M20 3H44L61 20V48L44 65H20L3 48V20Z'];
  var EMB_ICONS = [
    'M36 14L22 36H31L27 54L43 30H34L38 14Z', 'M32 16L37 29H51L40 38L44 51L32 43L20 51L24 38L13 29H27Z',
    'M32 18L48 50H16Z', 'M32 16A18 18 0 1 0 32.1 16ZM32 25A9 9 0 1 1 31.9 25Z', 'M28 16H36V30H50V38H36V52H28V38H14V30H28Z',
    'M18 18L32 30L46 18V28L32 40L18 28ZM18 32L32 44L46 32V42L32 54L18 42Z', 'M32 14L50 34L32 54L14 34Z', 'M20 18H44V26H36V50H28V26H20Z',
    'M32 14C42 24 48 30 48 38A16 16 0 0 1 16 38C16 30 22 24 32 14Z', 'M18 46L32 16L46 46L32 38Z', 'M16 30H48V38H16ZM28 18H36V50H28Z',
    'M24 16H40L46 30L32 54L18 30Z', 'M32 15L35 31L50 34L35 37L32 53L29 37L14 34L29 31Z', 'M16 20H48L40 34L48 48H16L24 34Z',
    'M40 18A18 18 0 1 0 40 50A14 14 0 0 1 40 18Z', 'M18 50L30 18H34L46 50H38L32 32L26 50Z', 'M20 16H44V24L28 44H44V52H20V44L36 24H20Z',
    'M32 16L36 26H46L38 33L41 44L32 37L23 44L26 33L18 26H28ZM24 48H40V54H24Z', 'M17 24L32 14L47 24V44L32 54L17 44Z',
    'M22 16H42V22H35V46H42V52H22V46H29V22H22Z', 'M18 34A14 14 0 0 1 46 34H40A8 8 0 0 0 24 34ZM29 34H35V52H29Z',
    'M16 40L26 18L32 30L38 18L48 40Z', 'M32 16L46 30H38V52H26V30H18Z', 'M20 20L44 44M44 20L20 44'];
  function clanColour(i) { return CLAN_COLOURS[i] || CLAN_COLOURS[0]; }
  function emblemSVG(e, size) {
    if (!e) return '<span class="cl-emb cl-emb-none" aria-hidden="true"></span>';
    var shape = EMB_SHAPES[e.shape] || EMB_SHAPES[0], icon = EMB_ICONS[e.icon] || EMB_ICONS[0], c2 = clanColour(e.c2);
    var stroke = e.icon === 23 ? ' fill="none" stroke="' + c2 + '" stroke-width="6" stroke-linecap="square"' : ' fill="' + c2 + '" fill-rule="evenodd"';
    return '<svg class="cl-emb" width="' + size + '" height="' + Math.round(size * 68 / 64) + '" viewBox="0 0 64 68" aria-hidden="true">' +
      '<path d="' + shape + '" fill="' + clanColour(e.c1) + '" stroke="rgba(255,255,255,.28)" stroke-width="1.5"/><path d="' + icon + '"' + stroke + '/></svg>';
  }
  /* an approved clan logo (accounts 1.7.0) where the clan has one, else its emblem */
  var CLAN_MEDIA = 'https://media.truecombat.eu/clan/';
  function clanMark(c, size) {
    if (c && typeof c.logo === 'string' && /^[0-9a-f]{64}$/.test(c.logo)) {
      return '<img class="cl-logo" src="' + CLAN_MEDIA + c.logo + '-' + (size <= 32 ? 64 : size <= 64 ? 128 : 256) + '.png" width="' + size + '" height="' + size +
        '" alt="" loading="lazy" decoding="async">';
    }
    return emblemSVG(c && c.emblem, size);
  }
  function tagHTML(c) { return c.showTag === false ? '' : '<span class="cl-tag" style="color:' + clanColour(c.colour) + '">[' + esc(c.tag) + ']</span>'; }
  function clanUrl(tag) { return 'clans?tag=' + encodeURIComponent(tag); }
  /* the clan line on a player profile (accounts profile "clan": tag, showTag, name, colour, emblem, logo, role);
     the clan pages are English and Dutch only, like the studio page */
  function clanLineHTML(c) {
    if (!c || typeof c.tag !== 'string' || !c.name) return '';
    var href = (/^(de|fr|pl)$/.test(lang) ? '../' : '') + clanUrl(c.tag), role = L['clRole_' + c.role] || '';
    return '<p class="pf-clan"><a class="pf-clan-link" href="' + esc(href) + '" title="' + esc(c.name + ' · ' + L.pfClanTip) + '" style="--cl:' + clanColour(c.colour) + '">' +
      '<span class="pf-clan-mark">' + clanMark(c, 48) + '</span><span class="pf-clan-txt"><small class="pf-clan-k">' +
      '<svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 2 4 5.2v6.3c0 5.1 3.4 8.9 8 10.5 4.6-1.6 8-5.4 8-10.5V5.2z"/></svg>' + esc(L.pfClan) +
      (role ? '<span class="cl-role cl-role-' + esc(c.role) + '">' + esc(role) + '</span>' : '') + '</small>' +
      '<span class="pf-clan-n">' + (c.showTag === false ? '' : tagHTML(c) + ' ') + '<b>' + esc(c.name) + '</b></span>' +
      '<small class="pf-clan-meta" data-pf-clan-meta hidden></small></span>' +
      '<span class="pf-clan-go" aria-hidden="true"><span>' + esc(L.pfClanGo) + '</span><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><path d="M5 12h14M13 6l6 6-6 6"/></svg></span></a></p>';
  }
  /* the clan card's second line (region, members, recruiting) from the public clan page; the card stands without it */
  function clanLineMeta(c) {
    if (!c || typeof c.tag !== 'string') return;
    acctFetch('/clan.json?tag=' + encodeURIComponent(c.tag)).then(function (p) {
      var el = document.querySelector('[data-pf-clan-meta]');
      if (!el || !p || String(p.tag).toUpperCase() !== String(c.tag).toUpperCase()) return;
      var bits = [[L['clRegion_' + p.region], ''], [typeof p.members === 'number' ? membersN(p.members) : '', ''],
                  [L['clRecruit_' + p.recruit], 'pf-clan-rec pf-clan-rec-' + p.recruit]].filter(function (b) { return b[0]; });
      if (!bits.length) return;
      el.innerHTML = bits.map(function (b) { return '<span' + (b[1] ? ' class="' + esc(b[1]) + '"' : '') + '>' + esc(b[0]) + '</span>'; }).join('');
      el.hidden = false;
    }, function () {});
  }
  function membersN(n) { return (n === 1 ? L.clMembers1 : L.clMembersN).replace('{n}', n); }
  function days(sec) { return Math.max(1, Math.ceil(sec / 86400)); }
  function clanAct(action, args) {
    return acctFetch('/me').then(function (me) {
      return acctFetch('/clan/act', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF': me.csrf || '' },
        body: JSON.stringify({ action: action, args: args || {} }) });
    });
  }

  /* looking for a clan (accounts 1.8.0) */
  var LF_REGIONS = ['EU', 'NA', 'SA', 'AS', 'OC', 'AF'], LF_LANGS = ['en', 'nl', 'de', 'fr', 'pl', 'es', 'it', 'pt', 'other'];
  function lfPost(path, body) {
    return acctCsrf().then(function (csrf) {
      return acctFetch(path, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf }, body: JSON.stringify(body) });
    });
  }
  function lfTz() { return -new Date().getTimezoneOffset(); }
  function lfWhy(d) {
    return { matches: L.lfNeedMatches.replace('{n}', d.minMatches).replace('{m}', d.matches), 'private': L.lfNeedPublic,
             clan: L.lfInClan, banned: L.lfBanned }[d.problemCode] || '';
  }
  function lfChecks(name, keys, on, label, max) {
    return keys.map(function (k) {
      return '<label class="acct-check lf-check"><input type="checkbox" name="' + name + '" value="' + esc(k) + '"' + (on.indexOf(k) >= 0 ? ' checked' : '') +
        (max ? ' data-lf-max="' + max + '"' : '') + '> <span>' + esc(label(k)) + '</span></label>';
    }).join('');
  }
  function lfPicked(form, name) { return [].filter.call(form.querySelectorAll('input[name="' + name + '"]'), function (i) { return i.checked; }).map(function (i) { return i.value; }); }
  function lfList(keys, prefix) { return keys.map(function (k) { return L[prefix + k] || k; }).join(', '); }
  /* at most N boxes of a group: the rest are disabled once N are ticked */
  document.addEventListener('change', function (e) {
    var t = e.target, max = t && t.getAttribute && +t.getAttribute('data-lf-max');
    if (!max) return;
    var all = t.form.querySelectorAll('input[name="' + t.name + '"]'), n = [].filter.call(all, function (i) { return i.checked; }).length;
    [].forEach.call(all, function (i) { i.disabled = !i.checked && n >= max; });
  });

  $all('[data-clans]').forEach(function (root) {
    function q(sel) { return root.querySelector(sel); }
    function err(sel, e) { var el = q(sel); if (!el) return; el.textContent = e ? (e.message || String(e)) : ''; el.hidden = !e; }
    var params = new URLSearchParams(location.search), tag = (params.get('tag') || '').toUpperCase();
    var view = null, signedIn = false, dirOffset = 0;
    /* view your clan as a visitor (accounts 1.9.1): the page is drawn from the server's signed-out answer (as=public),
       never by hiding parts of the member page. CL_PREVIEW turns the switch off without a deploy of the service. */
    var CL_PREVIEW = true, pv = params.get('view') === 'public', pvWho = 'in', pvOff = false, mineBoxHidden = true, pageSeq = 0;

    function off() { ['[data-cl-dir]', '[data-cl-page]', '[data-cl-mine]', '[data-cl-search]', '[data-cl-missing]'].forEach(function (s) { q(s).hidden = true; }); q('[data-cl-off]').hidden = false; }

    /* the signed-in player's own clan, invites, applications and the create form */
    function mine() {
      return acctFetch('/clan/me').then(function (v) {
        view = v; signedIn = true;
        var box = q('[data-cl-mine]');
        box.hidden = !!tag && !v.invites.length && !(v.clan && v.clan.tag !== tag);
        mineBoxHidden = box.hidden;
        var c = v.clan;
        q('[data-cl-my-clan]').hidden = !c;
        if (c) {
          q('[data-cl-my-role]').textContent = L['clRole_' + c.role];
          q('[data-cl-my-emblem]').innerHTML = clanMark(c, 36);
          q('[data-cl-my-name]').innerHTML = tagHTML(c) + ' ' + esc(c.name);
          q('[data-cl-my-open]').href = clanUrl(c.tag);
        }
        q('[data-cl-invites]').hidden = !v.invites.length;
        q('[data-cl-invite-list]').innerHTML = v.invites.map(function (i) {
          return '<li>' + clanMark(i, 28) + ' <a href="' + clanUrl(i.tag) + '">' + tagHTML(i) + ' ' + esc(i.name) + '</a> <span class="muted">' + membersN(i.members) + '</span>' +
            '<span class="cl-btns"><button type="button" class="btn btn-play" data-cl-do="accept_invite" data-cl-clan="' + esc(i.tag) + '">' + L.clAccept + '</button>' +
            '<button type="button" class="btn" data-cl-do="decline_invite" data-cl-clan="' + esc(i.tag) + '">' + L.clDecline + '</button>' +
            '<button type="button" class="btn" data-cl-do="block" data-cl-clan="' + esc(i.tag) + '" data-cl-confirm="' + esc(L.clBlockAsk) + '">' + L.clBlock + '</button></span></li>';
        }).join('');
        q('[data-cl-applied]').hidden = !v.applications.length;
        q('[data-cl-applied-list]').innerHTML = v.applications.map(function (i) {
          return '<li>' + clanMark(i, 28) + ' <a href="' + clanUrl(i.tag) + '">' + tagHTML(i) + ' ' + esc(i.name) + '</a>' +
            '<span class="cl-btns"><button type="button" class="btn" data-cl-do="withdraw" data-cl-clan="' + esc(i.tag) + '">' + L.clWithdraw + '</button></span></li>';
        }).join('');
        var create = q('[data-cl-create]'), why = v.canCreate === true ? '' : (v.canCreate || '');
        create.hidden = !!c || !!tag;
        q('[data-cl-create-state]').textContent = why ? L.clCreateLocked : L.clCreateReady;
        q('[data-cl-create-why]').textContent = why;
        q('[data-cl-create-why]').hidden = !why;
        q('[data-cl-create-form] button[type=submit]').disabled = !!why;
        if (!tag && !c) lfBoard(); else q('[data-lf-board]').hidden = true;
        return v;
      }, function (e) {
        if (e.status === 404) throw e;                       /* clans are not open yet */
        signedIn = false; view = null;                       /* signed out, or no account: the directory still works */
        return null;
      });
    }

    /* "Clans for you": from the player's listing, or from a region and language picked here */
    function lfBoard() {
      var pick = q('[data-lf-pick]');
      var qs = pick.hidden ? '' : '?region=' + pick.region.value + '&lang=' + pick.lang.value;
      return acctFetch('/lfc' + qs).then(function (d) {
        var box = q('[data-lf-board]'), listed = d.listing && d.listing.active;
        if (d.problemCode && d.problemCode !== 'matches' && d.problemCode !== 'private') { box.hidden = true; return; }
        box.hidden = false;
        var st = q('[data-lf-board-state]');
        st.textContent = listed ? L.lfListedPill : L.lfListMe;
        st.classList.toggle('ok', !!listed);
        if (!pick.region.options.length) {
          pick.region.innerHTML = LF_REGIONS.map(function (r) { return '<option value="' + r + '">' + esc(L['clRegion_' + r]) + '</option>'; }).join('');
          pick.lang.innerHTML = LF_LANGS.map(function (k) { return '<option value="' + k + '"' + (k === lang ? ' selected' : '') + '>' + esc(L['clLang_' + k]) + '</option>'; }).join('');
        }
        var blocked = d.problemCode === 'matches' || d.problemCode === 'private';
        pick.hidden = listed || blocked;
        q('[data-lf-board-hint]').textContent = blocked ? lfWhy(d) : listed ? L.lfBoardListed : L.lfBoardPick;
        if (!listed && !blocked && !qs) return lfBoard();       /* first visit: rank by the picked defaults */
        q('[data-lf-grid]').innerHTML = (d.clans || []).map(function (c) {
          return '<div class="cl-card lf-card" style="--cl:' + clanColour(c.colour) + '">' + clanMark(c, 48) +
            '<span class="cl-card-txt"><a href="' + clanUrl(c.tag) + '"><b>' + tagHTML(c) + ' ' + esc(c.name) + '</b></a><small>' + esc(L['clRegion_' + c.region] || c.region) + ' · ' +
            esc(L['clLang_' + c.lang] || c.lang) + ' · ' + membersN(c.members) + '</small><em class="cl-rec cl-rec-' + c.recruit + '">' + L['clRecruit_' + c.recruit] + '</em></span>' +
            '<span class="lf-fit"><b>' + L.lfFit.replace('{n}', c.score) + '</b>' + (listed ? '<button type="button" class="btn lf-skip" data-lf-skip="' + esc(c.tag) + '">' + L.lfSkip + '</button>' : '') + '</span></div>';
        }).join('') || (blocked ? '' : '<p class="srv-empty">' + L.lfBoardEmpty + '</p>');
      }, function () { q('[data-lf-board]').hidden = true; });
    }
    q('[data-lf-pick]').addEventListener('change', function () { lfBoard(); });
    q('[data-lf-board]').addEventListener('click', function (e) {
      var b = e.target.closest('[data-lf-skip]');
      if (!b) return;
      b.disabled = true;
      lfPost('/lfc', { action: 'skip', clan: b.getAttribute('data-lf-skip') }).then(function () { lfBoard(); }, function (x) { b.disabled = false; err('[data-cl-mine-error]', x); });
    });

    /* the Recruit tab: suggested players and what the clan plays */
    function lfRecruit(on) {
      var box = q('[data-lf-recruit]');
      if (!on) { box.hidden = true; return; }
      acctFetch('/lfc').then(function (d) {
        var fc = d.forClan;
        if (!fc || fc.tag !== tag) { box.hidden = true; return; }
        box.hidden = false;
        q('[data-lf-sug-hint]').textContent = L.lfSugHint.replace('{n}', fc.invitesLeft);
        q('[data-lf-sug]').innerHTML = fc.players.map(function (p) {
          var bits = [esc(L['clRegion_' + p.region] || p.region), esc(lfList(p.langs, 'clLang_'))];
          if (p.rating != null) bits.push(L.lfRatingN.replace('{n}', num(p.rating)));
          bits.push(L.lfMatchesN.replace('{n}', num(p.matches)));
          return '<li class="lf-player"><span class="lf-player-txt"><span><a href="' + esc(profileUrl(p.name)) + '">' + esc(p.name) + '</a> <span class="pill ok">' + L.lfFit.replace('{n}', p.score) + '</span></span>' +
            '<small>' + bits.join(' · ') + '</small><small>' + esc(lfList(p.slots, 'lfSlot_')) + (p.modes.length ? ' · ' + esc(lfList(p.modes, 'lfMode_')) : '') + '</small>' +
            (p.note ? '<q>' + esc(p.note) + '</q>' : '') + '</span><span class="cl-btns">' +
            (p.invited ? '<span class="muted">' + L.lfInvited + '</span>' : '<button type="button" class="btn btn-play" data-cl-do="invite" data-cl-who="' + esc(p.pid) + '"' + (fc.invitesLeft ? '' : ' disabled') + '>' + L.lfInvite + '</button>') +
            (p.note ? '<button type="button" class="btn" data-lf-report="' + esc(p.pid) + '">' + L.lfReport + '</button>' : '') + '</span></li>';
        }).join('') || '<li class="muted">' + L.lfNone + '</li>';
        var f = q('[data-lf-prefs-form]'), pr = fc.prefs;
        if (!f.dataset.loaded) {
          f.dataset.loaded = '1';
          /* the clan's blocks were saved in the setter's time zone: shown as saved, the hint says so */
          q('[data-lf-prefs-slots]').insertAdjacentHTML('beforeend', lfChecks('slots', d.slots, pr.slots, function (k) { return L['lfSlot_' + k]; }));
          q('[data-lf-prefs-modes]').insertAdjacentHTML('beforeend', lfChecks('modes', d.modes, pr.modes, function (k) { return L['lfMode_' + k]; }));
        }
      }, function () { box.hidden = true; });
    }
    q('[data-lf-prefs-form]').addEventListener('submit', function (e) {
      e.preventDefault();
      var f = e.target, btn = f.querySelector('button[type=submit]');
      btn.disabled = true;
      lfPost('/lfc', { action: 'clan_prefs', slots: lfPicked(f, 'slots'), modes: lfPicked(f, 'modes'), tz: lfTz() }).then(function () {
        btn.disabled = false; err('[data-cl-manage-error]', null); btn.textContent = L.lfSaved; setTimeout(function () { btn.textContent = L.lfSave; }, 1600); lfRecruit(true);
      }, function (x) { btn.disabled = false; err('[data-cl-manage-error]', x); });
    });
    q('[data-lf-sug]').addEventListener('click', function (e) {
      var b = e.target.closest('[data-lf-report]');
      if (!b || !window.confirm(L.lfReportAsk)) return;
      b.disabled = true;
      lfPost('/lfc/report', { player: b.getAttribute('data-lf-report'), reason: 'other' }).then(function () { b.textContent = L.clReported; }, function (x) { b.disabled = false; err('[data-cl-manage-error]', x); });
    });

    /* the directory's match counts and online counts: fetched once per visit, and never in the way of the list */
    var actP = null;
    function activity() {
      if (!actP) actP = Promise.all([api('/clans-activity.json').then(null, function () { return { clans: {} }; }),
                                     api('/servers.json').then(null, function () { return { servers: [] }; })]).then(function (r) {
        var on = {};
        (r[1].servers || []).forEach(function (s) { (s.playerList || []).forEach(function (p) { on[plainName(p.name)] = 1; }); });
        return { clans: r[0].clans || {}, on: on };
      });
      return actP;
    }

    /* the directory */
    function directory(more) {
      var f = q('[data-cl-search]');
      if (!more) dirOffset = 0;
      var qs = '?q=' + encodeURIComponent(f.q.value.trim()) + '&region=' + f.region.value + '&recruit=' + f.recruit.value + '&offset=' + dirOffset;
      return Promise.all([acctFetch('/clans.json' + qs), activity()]).then(function (both) {
        var d = both[0], act = both[1];
        q('[data-cl-dir]').hidden = false;
        var html = d.clans.map(function (c) {
          var a = act.clans[String(c.tag).toUpperCase()], live = a ? (a.names || []).filter(function (n) { return act.on[n.toLowerCase()]; }).length : 0;
          return '<a class="cl-card" href="' + clanUrl(c.tag) + '" style="--cl:' + clanColour(c.colour) + '">' + clanMark(c, 56) +
            '<span class="cl-card-txt"><b>' + tagHTML(c) + ' ' + esc(c.name) + '</b><small>' + esc(L['clRegion_' + c.region] || c.region) + ' · ' +
            membersN(c.members) + '</small>' +
            (a && a.d30 ? '<small class="cl-card-act">' + (a.d30 === 1 ? L.clMonth1 : L.clMonthN.replace('{n}', num(a.d30))) + (live ? ' · <span class="cl-live">' + L.clOnlineN.replace('{n}', live) + '</span>' : '') + '</small>'
              : live ? '<small class="cl-card-act"><span class="cl-live">' + L.clOnlineN.replace('{n}', live) + '</span></small>' : '') +
            '<em class="cl-rec cl-rec-' + c.recruit + '">' + L['clRecruit_' + c.recruit] + '</em></span></a>';
        }).join('');
        var grid = q('[data-cl-grid]');
        grid.innerHTML = more ? grid.innerHTML + html : html;
        q('[data-cl-empty]').hidden = !!grid.innerHTML;
        q('[data-cl-more]').hidden = !d.more;
        dirOffset += d.clans.length;
      });
    }

    /* one clan's page */
    /* the Member | Visitor switch under the title, and the banner while previewing */
    function preview(show, on, failed, c) {
      var head = q('[data-cl-title]').parentNode, sw = q('[data-cl-pv]'), bar = q('[data-cl-pv-bar]');
      if (!show) { if (sw) sw.hidden = true; if (bar) bar.hidden = true; if (failed) err('[data-cl-error]', new Error(L.clPvError)); return; }
      if (!sw) {
        q('[data-cl-lede]').insertAdjacentHTML('afterend',
          '<div class="cl-pv" data-cl-pv role="radiogroup" aria-label="' + esc(L.clPvLabel) + '"><span class="cl-pv-k" aria-hidden="true">' + esc(L.clPvLabel) + '</span>' +
          '<span class="cl-pv-seg"><button type="button" role="radio" data-cl-pv-to="member">' + esc(L.clPvMember) + '</button>' +
          '<button type="button" role="radio" data-cl-pv-to="public">' + esc(L.clPvVisitor) + '</button></span></div>' +
          '<div class="cl-pv-bar" data-cl-pv-bar role="status" aria-live="polite" tabindex="-1" hidden><div class="cl-pv-main"><p class="cl-pv-txt"></p>' +
          '<div class="cl-pv-who" role="radiogroup" aria-label="' + esc(L.clPvAs) + '">' +
          '<button type="button" role="radio" data-cl-pv-who="in">' + esc(L.clPvIn) + '</button>' +
          '<button type="button" role="radio" data-cl-pv-who="out">' + esc(L.clPvOut) + '</button></div></div>' +
          '<ul class="cl-pv-notes"></ul><button type="button" class="btn" data-cl-pv-to="member">' + esc(L.clPvBack) + '</button></div>');
        sw = q('[data-cl-pv]'); bar = q('[data-cl-pv-bar]');
        keys(sw); keys(bar.querySelector('.cl-pv-who'));
      }
      head.style.setProperty('--cl', clanColour(c.colour));
      sw.hidden = false;
      [].forEach.call(sw.querySelectorAll('[role=radio]'), function (b) {
        var sel = (b.getAttribute('data-cl-pv-to') === 'public') === on;
        b.setAttribute('aria-checked', String(sel)); b.tabIndex = sel ? 0 : -1;
      });
      bar.hidden = !on;
      q('[data-cl-mine]').hidden = on || mineBoxHidden;      /* your invites and applications are about you, not the clan */
      if (!on) { if (failed) err('[data-cl-error]', new Error(L.clPvError)); return; }
      bar.querySelector('.cl-pv-txt').textContent = L.clPvBanner;
      [].forEach.call(bar.querySelectorAll('[data-cl-pv-who]'), function (b) {
        var sel = b.getAttribute('data-cl-pv-who') === pvWho;
        b.setAttribute('aria-checked', String(sel)); b.tabIndex = sel ? 0 : -1;
      });
      var notes = [], review = view && view.clan && view.clan.underReview;
      if (review && review.length) notes.push(L.clPvReview);
      if ((c.roster || []).some(function (m) { return !m.pid; })) notes.push(L.clPvPrivate);
      bar.querySelector('.cl-pv-notes').innerHTML = notes.map(function (n) { return '<li>' + esc(n) + '</li>'; }).join('');
      bar.querySelector('.cl-pv-notes').hidden = !notes.length;
    }
    /* arrow keys move between the options of a radio group, as in any radio group */
    function keys(group) {
      group.addEventListener('keydown', function (e) {
        if (!/^Arrow(Left|Right|Up|Down)$/.test(e.key)) return;
        var opts = [].slice.call(group.querySelectorAll('[role=radio]')), i = opts.indexOf(document.activeElement);
        if (i < 0) return;
        e.preventDefault();
        var next = opts[(i + (/Left|Up/.test(e.key) ? opts.length - 1 : 1)) % opts.length];
        next.focus(); next.click();
      });
    }
    root.addEventListener('click', function (e) {
      var to = e.target.closest('[data-cl-pv-to]'), who = e.target.closest('[data-cl-pv-who]');
      if (!to && !who) return;
      if (who) { if (who.getAttribute('data-cl-pv-who') === pvWho) return; pvWho = who.getAttribute('data-cl-pv-who'); }
      else {
        var want = to.getAttribute('data-cl-pv-to') === 'public';
        if (want === pv) return;
        pv = want;
        try { var u = new URL(location.href); if (pv) u.searchParams.set('view', 'public'); else u.searchParams.delete('view'); history.replaceState(null, '', u); } catch (x) {}
      }
      err('[data-cl-error]', null);
      page().then(function () {
        var bar = q('[data-cl-pv-bar]');
        if (to && bar) (pv && !bar.hidden ? bar : q('[data-cl-pv] [aria-checked=true]')).focus();
      });
    });

    function page() {
      /* the clan's record comes from the stats service; the page still works without it */
      var stats = api('/clan.json?tag=' + encodeURIComponent(tag)).then(null, function () { return null; });
      var seq = ++pageSeq;                                 /* a quick second switch: only the newest answer is drawn */
      var member = CL_PREVIEW && !pvOff && view && view.clan && String(view.clan.tag).toUpperCase() === tag;
      var previewing = member && pv, pvFail = false;
      var clanP = acctFetch('/clan.json?tag=' + encodeURIComponent(tag) + (previewing ? '&as=public&t=' + Date.now() : ''));   /* t: a change a member just made shows at once, not after the edge cache */
      if (previewing) {
        clanP = clanP.then(function (c) {
          if (c.as !== 'public') throw new Error('not the visitor answer');
          return c;
        }).then(null, function (e) {                     /* an older service (400) or a wrong answer: never show a guess */
          if (e && e.status === 404) throw e;
          if (e && e.status === 400) pvOff = true;
          previewing = false; pv = false; pvFail = !pvOff;
          try { var u = new URL(location.href); u.searchParams.delete('view'); history.replaceState(null, '', u); } catch (x) {}
          return acctFetch('/clan.json?tag=' + encodeURIComponent(tag));
        });
      }
      return Promise.all([clanP, stats]).then(function (both) {
        if (seq !== pageSeq) return;
        var c = both[0], st = both[1] && both[1].tag === String(c.tag).toUpperCase() ? both[1] : null;
        var mineC = !previewing && view && view.clan && view.clan.tag === c.tag ? view.clan : null, me = mineC ? mineC.role : '';
        preview(member && !pvOff, previewing, pvFail, c);
        var rank = { leader: 3, officer: 2, member: 1, recruit: 0 }[me];
        document.title = (c.showTag === false ? '' : '[' + c.tag + '] ') + c.name + ' · TrueCombat: Platinum';   /* a tag under review stays out of the title */
        q('[data-cl-back]').hidden = false;
        q('[data-cl-eyebrow]').innerHTML = clanMark(c, 64) + ' ' + tagHTML(c);
        q('[data-cl-title]').textContent = c.name;
        q('[data-cl-lede]').textContent = c.frozen ? L.clFrozen : '';
        q('[data-cl-lede]').hidden = !c.frozen;
        q('[data-cl-search]').hidden = true;
        q('[data-cl-page]').hidden = false;
        q('[data-cl-recruit]').textContent = L['clRecruit_' + c.recruit];
        q('[data-cl-desc]').textContent = c.description || L.clNoDesc;
        q('[data-cl-region]').textContent = L['clRegion_' + c.region] || c.region;
        q('[data-cl-lang]').textContent = L['clLang_' + c.lang] || c.lang;
        q('[data-cl-count]').textContent = String(c.members);
        q('[data-cl-founded]').textContent = fmtDate(new Date(c.created * 1000).toISOString());
        q('[data-cl-roster-count]').textContent = membersN(c.members);

        /* visitor and member actions */
        var acts = [];
        if (previewing) {                                   /* the buttons that visitor gets, shown but inert */
          var dis = function (label, play) { return '<button type="button" class="btn' + (play ? ' btn-play' : '') + ' cl-pv-off" aria-disabled="true" title="' + esc(L.clPvBtnTip) + '">' + label + '</button>'; };
          if (pvWho === 'out') acts.push(dis(L.clSignIn, true));
          else {
            if (c.recruit === 'open') acts.push(dis(L.clJoin, true));
            if (c.recruit === 'apply') acts.push(dis(L.clApply, true));
            acts.push(dis(L.clReport), dis(L.clBlock));
          }
        } else if (mineC) acts.push('<button type="button" class="btn" data-cl-do="leave">' + L.clLeave + '</button>');
        else if (signedIn && !view.clan) {
          if (c.recruit === 'open') acts.push('<button type="button" class="btn btn-play" data-cl-do="join">' + L.clJoin + '</button>');
          if (c.recruit === 'apply' && !view.applications.some(function (a) { return a.tag === c.tag; })) acts.push('<button type="button" class="btn btn-play" data-cl-apply>' + L.clApply + '</button>');
        } else if (!signedIn) acts.push('<a class="btn btn-play" href="account">' + L.clSignIn + '</a>');
        if (signedIn && !mineC && !previewing) acts.push('<button type="button" class="btn" data-cl-report>' + L.clReport + '</button>');
        if (signedIn && !mineC && !previewing) acts.push('<button type="button" class="btn" data-cl-do="block" data-cl-clan="' + esc(c.tag) + '" data-cl-confirm="' + esc(L.clBlockAsk) + '">' + L.clBlock + '</button>');
        q('[data-cl-actions]').innerHTML = acts.join(' ');

        /* roster: members see clan-match eligibility; officers and the leader get tools */
        q('[data-cl-elig-h]').hidden = !mineC;
        q('[data-cl-tools-h]').hidden = !(rank >= 2);
        var roster = mineC ? mineC.roster : c.roster;
        /* the header words label each cell when a phone stacks the rows */
        var heads = [].map.call(document.querySelectorAll('.cl-roster thead th'), function (th) { return esc(th.textContent.trim()); });
        var by = st ? st.byMember || {} : null;
        [].forEach.call(document.querySelectorAll('[data-cl-stat-h]'), function (th) { th.hidden = !by; });
        q('[data-cl-roster]').innerHTML = roster.map(function (m) {
          var who = m.pid ? '<span class="cl-dot" data-cl-on="' + esc(String(m.name).toLowerCase()) + '" hidden></span><a href="player?id=' + esc(m.pid) + '">' + esc(m.name) + '</a>' : '<span class="muted">' + esc(L.clPrivate) + '</span>';
          var mb = by && m.pid ? by[m.pid] : null;
          var tools = '';
          if (rank >= 2 && m.pid && m.pid !== mineC.you) {
            var r = { leader: 3, officer: 2, member: 1, recruit: 0 }[m.role];
            if (m.role === 'recruit') tools += '<button type="button" class="btn" data-cl-do="promote" data-cl-member="' + esc(m.pid) + '">' + L.clMakeMember + '</button>';
            if (rank === 3 && m.role === 'member') tools += '<button type="button" class="btn" data-cl-do="promote" data-cl-member="' + esc(m.pid) + '">' + L.clMakeOfficer + '</button>';
            if (rank === 3 && m.role === 'officer') tools += '<button type="button" class="btn" data-cl-do="demote" data-cl-member="' + esc(m.pid) + '">' + L.clDemote + '</button>';
            if (rank === 3 && m.role !== 'leader') tools += '<button type="button" class="btn" data-cl-do="handover" data-cl-member="' + esc(m.pid) + '" data-cl-confirm="' + esc(L.clHandoverAsk.replace('{name}', m.name)) + '">' + L.clHandover + '</button>';
            if (r < rank) tools += '<button type="button" class="btn" data-cl-do="kick" data-cl-member="' + esc(m.pid) + '" data-cl-confirm="' + esc(L.clKickAsk.replace('{name}', m.name)) + '">' + L.clKick + '</button>';
          }
          return '<tr><td>' + who + '</td><td><span class="cl-role cl-role-' + m.role + '">' + L['clRole_' + m.role] + '</span></td><td data-l="' + heads[2] + '">' + fmtDate(new Date(m.joined * 1000).toISOString()) + '</td>' +
            (by ? '<td data-l="' + heads[3] + '">' + (mb && mb.rating != null ? badge(mb.rank) + ' ' + num(mb.rating) : '<span class="muted">–</span>') + '</td>' +
                  '<td data-l="' + heads[4] + '">' + (mb ? num(mb.matches30) : '<span class="muted">–</span>') + '</td>' : '') +
            (mineC ? '<td data-l="' + heads[5] + '">' + (m.eligible ? '<span class="pill ok">' + L.clReady + '</span>' : '<span class="muted">' + (m.eligibleIn > 172800 ? L.clReadyInD.replace('{n}', days(m.eligibleIn)) : L.clReadyIn.replace('{n}', Math.ceil(m.eligibleIn / 3600))) + '</span>') + '</td>' : '') +
            (rank >= 2 ? '<td class="cl-tools">' + tools + '</td>' : '') + '</tr>';
        }).join('');

        clanStats(st);

        /* officers: recruiting and settings; the leader: name, tag, disband */
        q('[data-cl-manage]').hidden = !(rank >= 2);
        q('[data-cl-settings]').hidden = !(rank >= 2);
        q('[data-cl-leader]').hidden = rank !== 3;
        if (rank >= 2) {
          q('[data-cl-apps]').innerHTML = (mineC.applications || []).map(function (a) {
            return '<li><a href="player?id=' + esc(a.pid) + '">' + esc(a.name) + '</a> <span class="muted">' + esc(a.note || '') + '</span><span class="cl-btns">' +
              '<button type="button" class="btn btn-play" data-cl-do="accept_app" data-cl-member="' + esc(a.pid) + '">' + L.clAccept + '</button>' +
              '<button type="button" class="btn" data-cl-do="decline_app" data-cl-member="' + esc(a.pid) + '">' + L.clDecline + '</button></span></li>';
          }).join('') || '<li class="muted">' + L.clNoApps + '</li>';
          q('[data-cl-out]').innerHTML = (mineC.invitesOut || []).map(function (i) {
            return '<li>' + esc(i.name) + ' <span class="muted">' + L.clExpires.replace('{d}', fmtDate(new Date(i.expires * 1000).toISOString())) + '</span><span class="cl-btns">' +
              '<button type="button" class="btn" data-cl-do="uninvite" data-cl-who="' + esc(i.pid) + '">' + L.clWithdraw + '</button></span></li>';
          }).join('') || '<li class="muted">' + L.clNoInvites + '</li>';
          var ef = q('[data-cl-edit-form]');
          if (!ef.dataset.loaded) {
            ef.dataset.loaded = '1';
            ef.description.value = mineC.description || '';
            ef.recruit.value = mineC.recruit; ef.region.value = mineC.region; ef.lang.value = mineC.lang;
            pick.colour = mineC.colour; pick.emb = Object.assign({ shape: 0, icon: 0, c1: 0, c2: 1 }, mineC.emblem || {});
            pickers();
          }
        }
        lfRecruit(rank >= 2);
        if (rank === 3) {
          var n = mineC.nameChangeIn, t = mineC.tagChangeIn;
          q('[data-cl-change-note]').textContent = (n > 0 ? L.clNameIn.replace('{n}', days(n)) : L.clNameNow) + ' ' + (t > 0 ? L.clTagIn.replace('{n}', days(t)) : L.clTagNow);
          q('[data-cl-rename-form] input').placeholder = mineC.name;
          q('[data-cl-retag-form] input').placeholder = mineC.tag;
        }
      }, function (e) {
        if (e.status === 404 && /open/i.test(e.message)) throw e;
        q('[data-cl-missing]').hidden = false;
        q('[data-cl-search]').hidden = true;
      });
    }

    /* the clan's record (stats service, verified matches only) and who is on a server right now */
    function clanStats(st) {
      q('[data-cl-stats]').hidden = !st;
      if (!st) return;
      var t = st.together, enough = t.all >= 3;
      q('[data-cl-stats-none]').hidden = enough;
      q('[data-cl-stats-body]').hidden = !enough;
      if (enough) {
        q('[data-cl-k-matches]').textContent = num(t.all);
        q('[data-cl-k-month]').textContent = L.clKMonth.replace('{n}', num(t.d30));
        q('[data-cl-k-win]').textContent = Math.round(100 * t.wins / t.all) + '%';
        q('[data-cl-k-wins]').textContent = L.clWinsOf.replace('{w}', num(t.wins)).replace('{n}', num(t.all));
        var r = st.rating || {};
        q('[data-cl-k-rating]').textContent = r.mean != null ? num(r.mean) : '–';
        q('[data-cl-k-top5]').textContent = r.mean != null ? (r.rated > 5 ? L.clTop5.replace('{n}', num(r.top5)) + ' · ' : '') + L.clRatedN.replace('{n}', r.rated) : L.clNoRating;
        q('[data-cl-k-spark]').innerHTML = sparkSVG(r.spark);
        q('[data-cl-results]').innerHTML = (st.recent || []).map(function (m) {
          var named = m.members.filter(function (w) { return w.name; }), hidden = m.members.length - named.length;
          var who = named.map(function (w) { return esc(w.name); }).join(', ') + (hidden ? (named.length ? ' + ' : '') + (hidden === 1 ? L.clPrivate1 : L.clPrivateN.replace('{n}', hidden)) : '');
          return '<li><span class="cl-wl ' + (m.won ? 'w' : 'l') + '" title="' + (m.won ? L.won : L.lost) + '">' + (m.won ? L.clW : L.clL) + '</span>' +
            '<span class="cl-res-txt"><span><a href="' + matchHref(m.id) + '">' + esc(MAPS[String(m.map || '').toLowerCase()] || m.map) + '</a> · ' + esc(m.mode || '') +
            (m.ranked ? ' · ' + L.clRanked : '') + '</span><small>' + esc(fmtDate(m.ended)) + ' · ' + who + '</small></span></li>';
        }).join('');
        var tops = [['kills', L.clTopKills], ['kd', L.clTopKd], ['objectives', L.clTopObj]];
        q('[data-cl-tops]').innerHTML = tops.map(function (k) {
          var b = (st.top || {})[k[0]];
          var v = !b ? '–' : k[0] === 'kd' ? Number(b.value).toFixed(2) : num(b.value);
          var who = !b ? '<span class="muted">' + L.clTopNone + '</span>' : b.id ? '<a href="' + profileHref(b.id) + '">' + esc(b.name) + '</a>' : '<span class="muted">' + esc(L.clPrivate) + '</span>';
          return '<div class="cl-top"><span class="cl-top-l">' + k[1] + '</span><b>' + v + '</b>' + who + '</div>';
        }).join('');
        var w = st.weeks || [], top = Math.max.apply(null, w.concat([1]));
        q('[data-cl-weeks]').innerHTML = '<div class="cl-bars" role="img" aria-label="' + esc(L.clWeeksLabel.replace('{n}', w.reduce(function (a, b) { return a + b; }, 0))) + '">' +
          w.map(function (n, i) {
            return '<span title="' + esc((i === w.length - 1 ? L.clThisWeek : L.clWeeksAgo.replace('{n}', w.length - 1 - i)) + ': ' + n) + '"><i style="height:' + Math.max(n ? 6 : 2, Math.round(100 * n / top)) + '%"' + (n ? '' : ' class="z"') + '></i></span>';
          }).join('') + '</div><div class="cl-bars-x"><span>' + L.clWeeksAgo.replace('{n}', 11) + '</span><span>' + L.clThisWeek + '</span></div>';
      }
      online();
    }
    function sparkSVG(v) {
      if (!v || v.length < 2) return '';
      var lo = Math.min.apply(null, v), hi = Math.max.apply(null, v), span = Math.max(hi - lo, 10);
      var pts = v.map(function (y, i) { return (i * 120 / (v.length - 1)).toFixed(1) + ',' + (26 - 22 * (y - lo) / span).toFixed(1); }).join(' ');
      return '<svg viewBox="0 0 120 28" preserveAspectRatio="none"><polyline points="' + pts + '"/></svg>';
    }
    /* public members on an official server right now: a dot in the roster and a count in the header */
    function plainName(n) { return String(n || '').replace(/\^./g, '').replace(/^\s*\[[^\]]{1,8}\]\s*/, '').trim().toLowerCase(); }
    function online() {
      var dots = document.querySelectorAll('[data-cl-on]');
      if (!dots.length) return;
      api('/servers.json').then(function (d) {
        var on = {};
        ((d && d.servers) || []).forEach(function (s) {
          (s.playerList || []).forEach(function (p) { on[plainName(p.name)] = shortName(s.name); });
        });
        var n = 0;
        [].forEach.call(dots, function (dot) {
          var where = on[dot.getAttribute('data-cl-on')];
          dot.hidden = !where;
          if (where) { n++; dot.title = L.clOnlineOn.replace('{s}', where); dot.setAttribute('aria-label', dot.title); dot.setAttribute('role', 'img'); }
        });
        var pill = q('[data-cl-online]');
        pill.hidden = !n;
        pill.textContent = L.clOnlineN.replace('{n}', n);
      }, function () {});
    }

    /* tag colour and emblem pickers (settings) */
    var pick = { colour: 0, emb: { shape: 0, icon: 0, c1: 0, c2: 1 } };
    function swatches(key, sel) {
      q(sel).innerHTML = CLAN_COLOURS.map(function (hex, i) {
        var on = key === 'colour' ? pick.colour === i : pick.emb[key] === i;
        return '<button type="button" class="cl-sw' + (on ? ' on' : '') + '" style="background:' + hex + '" data-cl-pick="' + key + '" data-cl-val="' + i + '" aria-label="' + L.clColourN.replace('{n}', i + 1) + '" aria-pressed="' + on + '"></button>';
      }).join('');
    }
    function pickers() {
      swatches('colour', '[data-cl-colours]'); swatches('c1', '[data-cl-c1]'); swatches('c2', '[data-cl-c2]');
      q('[data-cl-shapes]').innerHTML = EMB_SHAPES.map(function (_, i) {
        return '<button type="button" class="cl-opt' + (pick.emb.shape === i ? ' on' : '') + '" data-cl-pick="shape" data-cl-val="' + i + '" aria-pressed="' + (pick.emb.shape === i) + '" aria-label="' + L.clShapeN.replace('{n}', i + 1) + '">' +
          emblemSVG({ shape: i, icon: pick.emb.icon, c1: pick.emb.c1, c2: pick.emb.c2 }, 30) + '</button>';
      }).join('');
      q('[data-cl-icons]').innerHTML = EMB_ICONS.map(function (_, i) {
        return '<button type="button" class="cl-opt' + (pick.emb.icon === i ? ' on' : '') + '" data-cl-pick="icon" data-cl-val="' + i + '" aria-pressed="' + (pick.emb.icon === i) + '" aria-label="' + L.clIconN.replace('{n}', i + 1) + '">' +
          emblemSVG({ shape: pick.emb.shape, icon: i, c1: pick.emb.c1, c2: pick.emb.c2 }, 30) + '</button>';
      }).join('');
      q('[data-cl-emb-preview]').innerHTML = emblemSVG(pick.emb, 72) + '<span class="cl-tag cl-tag-big" style="color:' + clanColour(pick.colour) + '">[' + esc(view && view.clan ? view.clan.tag : 'TAG') + ']</span>';
    }
    root.addEventListener('click', function (e) {
      var p = e.target.closest('[data-cl-pick]');
      if (p) {
        var k = p.dataset.clPick, v = +p.dataset.clVal;
        if (k === 'colour') pick.colour = v; else pick.emb[k] = v;
        pickers();
        return;
      }
      var b = e.target.closest('[data-cl-do]');
      if (b) {
        if (b.dataset.clConfirm && !window.confirm(b.dataset.clConfirm)) return;
        var a = b.dataset.clDo, args = {};
        if (b.dataset.clClan) args.clan = b.dataset.clClan;
        else if (a === 'join' || a === 'apply') args.clan = tag;
        if (b.dataset.clMember) args.member = b.dataset.clMember;
        if (b.dataset.clWho) args.who = b.dataset.clWho;
        if (a === 'leave' && !window.confirm(L.clLeaveAsk)) return;
        b.disabled = true;
        clanAct(a, args).then(function () { if (a === 'leave' || a === 'handover') location.reload(); else refresh(); },
          function (x) { b.disabled = false; err(b.closest('[data-cl-mine]') || !tag ? '[data-cl-mine-error]' : '[data-cl-error]', x); });
        return;
      }
      if (e.target.closest('[data-cl-apply]')) { q('[data-cl-apply-form]').hidden = false; q('[data-cl-apply-form] input').focus(); return; }
      if (e.target.closest('[data-cl-report]')) { q('[data-cl-report-form]').hidden = false; }
    });
    function form(sel, action, args, errSel, after) {
      q(sel).addEventListener('submit', function (e) {
        e.preventDefault();
        var btn = e.target.querySelector('button[type=submit]');
        btn.disabled = true;
        err(errSel, null);
        clanAct(action, args(e.target)).then(function (v) { btn.disabled = false; if (after) after(v, e.target); else refresh(); },
          function (x) { btn.disabled = false; err(errSel, x); });
      });
    }
    form('[data-cl-create-form]', 'create', function (f) { return { name: f.name.value.trim(), tag: f.tag.value.trim().toUpperCase(), recruit: f.recruit.value, region: f.region.value }; },
      '[data-cl-create-error]', function (v) { location.href = clanUrl(v.clan.tag); });
    form('[data-cl-apply-form]', 'apply', function (f) { return { clan: tag, note: f.note.value.trim() }; }, '[data-cl-error]',
      function () { q('[data-cl-apply-form]').hidden = true; var n = q('[data-cl-note]'); n.textContent = L.clApplied; n.hidden = false; refresh(); });
    form('[data-cl-report-form]', 'report', function (f) { return { clan: tag, field: f.field.value, reason: f.reason.value }; }, '[data-cl-error]',
      function () { q('[data-cl-report-form]').hidden = true; var n = q('[data-cl-note]'); n.textContent = L.clReported; n.hidden = false; });
    form('[data-cl-invite-form]', 'invite', function (f) { return { who: f.who.value.trim() }; }, '[data-cl-manage-error]',
      function (v, f) { f.reset(); refresh(); });
    form('[data-cl-edit-form]', 'edit', function (f) {
      return { description: f.description.value, recruit: f.recruit.value, region: f.region.value, lang: f.lang.value, colour: pick.colour, emblem: pick.emb };
    }, '[data-cl-edit-error]', function () { q('[data-cl-edit-form]').dataset.loaded = ''; refresh(); });
    form('[data-cl-rename-form]', 'rename', function (f) { return { name: f.name.value.trim() }; }, '[data-cl-leader-error]', function (v) { location.href = clanUrl(v.clan.tag); });
    form('[data-cl-retag-form]', 'retag', function (f) { return { tag: f.tag.value.trim().toUpperCase() }; }, '[data-cl-leader-error]', function (v) { location.href = clanUrl(v.clan.tag); });
    form('[data-cl-disband-form]', 'disband', function (f) { return { confirm: f.confirm.value }; }, '[data-cl-leader-error]', function () { location.href = 'clans'; });

    var sf = q('[data-cl-search]'), timer = null;
    sf.addEventListener('submit', function (e) { e.preventDefault(); directory(false); });
    sf.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(function () { directory(false); }, 300); });
    q('[data-cl-more] button').addEventListener('click', function () { directory(true); });

    function refresh() {
      return mine().then(function () { return tag ? page() : directory(false); }).catch(function (e) {
        if (e && e.status === 404) off();
      });
    }
    refresh();
  });

  /* the account page: a short clan card (hidden while clans are closed) */
  $all('[data-acct-clan]').forEach(function (card) {
    acctFetch('/clan/me').then(function (v) {
      var body = card.querySelector('[data-acct-clan-body]');
      if (v.clan) body.innerHTML = '<p class="cl-mine-row">' + clanMark(v.clan, 36) + ' <a href="' + clanUrl(v.clan.tag) + '">' + tagHTML(v.clan) + ' ' + esc(v.clan.name) + '</a> <span class="pill">' + L['clRole_' + v.clan.role] + '</span></p>';
      else body.innerHTML = '<p class="acct-hint">' + (v.invites.length ? (v.invites.length === 1 ? L.clInvites1 : L.clInvitesN.replace('{n}', v.invites.length)) : L.clNone) + '</p><p><a class="btn" href="clans">' + L.clFind + '</a></p>';
      card.hidden = false;
    }, function () { card.hidden = true; });
  });

  /* ---------- clan notifications (accounts 1.8.0) ----------
     The bell sits in the top bar of every page for a signed-in player with an account. It asks once per page view and
     then every minute while the page is in view. A visitor who is not signed in is asked once per browser session. */
  var NB_OFF = 'tcp-nb-off';
  var ROOT_CL = /^(de|fr|pl)$/.test(lang) ? '../' : '';          // the clan pages are English and Dutch only
  var csrfP = null;
  function acctCsrf() {
    if (!csrfP) csrfP = acctFetch('/me').then(function (d) { return d.csrf || ''; }, function (e) { csrfP = null; throw e; });
    return csrfP;
  }
  function nbClan(c) { return c ? (c.showTag === false ? '' : '[' + c.tag + '] ') + c.name : ''; }
  function nbText(e) {
    var d = e.data || {}, k = e.kind, key = 'nb_' + k;
    if (k === 'invite_answer') key = d.answer === 'accepted' ? 'nb_invite_accepted' : 'nb_invite_declined';
    else if (k === 'application_answer') key = d.answer === 'accepted' ? 'nb_app_accepted' : 'nb_app_declined';
    else if (k === 'member_joined') key = 'nb_joined';
    else if (k === 'member_left') key = d.why === 'removed' ? 'nb_removed_other' : 'nb_left';
    else if (k === 'role') key = d.change === 'removed' ? 'nb_removed' : d.change === 'demoted' ? 'nb_demoted' : d.role === 'officer' ? 'nb_officer' : 'nb_member';
    else if (k === 'leader' && e.who && e.who.you) key = 'nb_leader_you';
    else if (k === 'logo') key = 'nb_logo_' + (d.decision === 'approved' ? 'approved' : d.decision === 'removed' ? 'removed' : 'rejected');
    else if (k === 'hidden') key = d.hidden ? 'nb_hidden' : 'nb_shown';
    var t = L[key];
    if (!t) return '';
    var who = e.who ? e.who.name : L.nbSomeone;
    return esc(t).replace('{clan}', '<b>' + esc(nbClan(e.clan)) + '</b>').replace('{who}', '<b>' + esc(who) + '</b>')
      .replace('{field}', esc(L['nbField_' + d.field] || d.field || ''));
  }
  function nbLink(e) {
    var c = e.clan;
    if (e.kind === 'logo') return 'clan-logo';                   // the logo page exists in every language
    if (e.kind === 'invite' || e.kind === 'disbanded' || !c || c.gone) return ROOT_CL + 'clans';   // invites wait on the clans page
    return ROOT_CL + clanUrl(c.tag);
  }
  function nbAgo(t) {
    var s = Math.max(0, Math.floor(Date.now() / 1000) - t);
    try {
      var rtf = new Intl.RelativeTimeFormat(document.documentElement.lang || 'en', { numeric: 'auto' });
      if (s < 60) return rtf.format(0, 'second');
      if (s < 3600) return rtf.format(-Math.floor(s / 60), 'minute');
      if (s < 86400) return rtf.format(-Math.floor(s / 3600), 'hour');
      return rtf.format(-Math.floor(s / 86400), 'day');
    } catch (x) { return new Date(t * 1000).toLocaleDateString(); }
  }
  (function bell() {
    var bar = document.querySelector('.nav.tb > .wrap'), dl = bar && bar.querySelector('.tb-dl');
    if (!bar || !dl || !window.fetch) return;
    try { if (sessionStorage.getItem(NB_OFF)) return; } catch (x) { /* storage blocked: ask anyway */ }
    var box = null, feed = null, timer = null;
    function build() {
      box = document.createElement('div');
      box.className = 'nb';
      box.innerHTML = '<button class="nb-btn" type="button" aria-expanded="false" aria-controls="nb-pop" aria-label="' + esc(L.nbTitle) + '" title="' + esc(L.nbTitle) + '">' +
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="square" aria-hidden="true"><path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/></svg>' +
        '<b class="nb-n" hidden></b></button>' +
        '<div class="nb-pop" id="nb-pop" role="region" aria-label="' + esc(L.nbTitle) + '"><b class="nb-h">' + esc(L.nbTitle) + '</b><ul class="nb-list"></ul>' +
        '<a class="nb-all" href="' + ROOT_CL + 'account#notify">' + esc(L.nbSettings) + '</a></div>';
      bar.insertBefore(box, dl);
      var btn = box.querySelector('.nb-btn');
      btn.addEventListener('click', function () { box.classList.contains('open') ? close() : open(); });
      document.addEventListener('click', function (ev) { if (box.classList.contains('open') && !box.contains(ev.target)) close(); });
      document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape' && box.classList.contains('open')) { close(); btn.focus(); } });
    }
    function badge() {
      var n = feed.unread, b = box.querySelector('.nb-n');
      b.textContent = n > 9 ? '9+' : String(n);
      b.hidden = !n;
      box.querySelector('.nb-btn').setAttribute('aria-label', L.nbTitle + (n ? ' · ' + L.nbUnread.replace('{n}', n) : ''));
    }
    function draw() {
      badge();
      box.querySelector('.nb-list').innerHTML = feed.events.length ? feed.events.map(function (e) {
        var text = nbText(e);
        if (!text) return '';
        return '<li' + (e.read ? '' : ' class="new"') + '><a href="' + esc(nbLink(e)) + '">' + (e.clan ? clanMark(e.clan, 28) : '<i></i>') +
          '<span><span class="nb-t">' + text + '</span><small>' + esc(nbAgo(e.at)) + '</small></span></a></li>';
      }).join('') : '<li class="nb-empty">' + esc(L.nbEmpty) + '</li>';
    }
    function load() {
      return acctFetch('/clan/events').then(function (d) {
        feed = d;
        if (!box) build();
        box.hidden = false;
        draw();
      }, function (e) {
        if (e.status === 401 || e.status === 404 || e.status === 409) {
          try { sessionStorage.setItem(NB_OFF, '1'); } catch (x) { /* fine */ }
          if (box) box.hidden = true;
          clearInterval(timer);
        }
      });
    }
    function open() {
      box.classList.add('open');
      box.querySelector('.nb-btn').setAttribute('aria-expanded', 'true');
      var top = feed && feed.events[0];
      if (!top || !feed.unread) return;
      acctCsrf().then(function (csrf) {
        return acctFetch('/clan/events/read', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf }, body: JSON.stringify({ upto: top.id }) });
      }).then(function (r) {
        feed.unread = r.unread;
        feed.events.forEach(function (e) { if (e.id <= top.id) e.read = true; });
        badge();                                                  // the list keeps its highlights until it closes
      }, function () {});
    }
    function close() {
      box.classList.remove('open');
      box.querySelector('.nb-btn').setAttribute('aria-expanded', 'false');
      draw();
    }
    load();
    timer = setInterval(function () { if (!document.hidden && !(box && box.classList.contains('open'))) load(); }, 60000);
  })();

  /* the account page: which clan notifications also arrive on Discord */
  $all('[data-acct-clan]').forEach(function (card) {
    var holder = document.createElement('div');
    holder.className = 'server-card full acct-card';
    holder.id = 'notify';
    holder.hidden = true;
    card.parentNode.insertBefore(holder, card.nextSibling);
    var prefs = null;
    function draw(msg) {
      var closed = prefs.closedUntil ? '<p class="acct-error">' + esc(L.nfClosed.replace('{d}', fmtDate(new Date(prefs.closedUntil * 1000).toISOString()))) + '</p>' : '';
      holder.innerHTML = '<header><h2>' + esc(L.nfTitle) + '</h2></header><div class="acct-body">' +
        '<label class="acct-check nf-check"><input type="checkbox" data-nf-dm' + (prefs.dm ? ' checked' : '') + '> <span>' + esc(L.nfDm) + '</span></label>' + closed +
        '<fieldset class="nf-kinds"' + (prefs.dm ? '' : ' disabled') + '><legend class="sr-only">' + esc(L.nfTitle) + '</legend>' +
        Object.keys(prefs.kinds).map(function (k) {
          return '<label class="acct-check nf-check"><input type="checkbox" data-nf-kind="' + esc(k) + '"' + (prefs.kinds[k] ? ' checked' : '') + '> <span>' + esc(L['nfKind_' + k] || k) + '</span></label>';
        }).join('') + '</fieldset><p class="acct-hint">' + esc(L.nfHint) + '</p><p class="acct-hint" data-nf-msg role="status">' + esc(msg || '') + '</p></div>';
    }
    function save(body) {
      return acctCsrf().then(function (csrf) {
        return acctFetch('/clan/notify', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF': csrf }, body: JSON.stringify(body) });
      }).then(function (p) { prefs = p; draw(L.nfSaved); }, function (e) { draw(e.message || String(e)); });
    }
    holder.addEventListener('change', function (ev) {
      var t = ev.target;
      if (t.hasAttribute('data-nf-dm')) save({ dm: t.checked });
      else if (t.hasAttribute('data-nf-kind')) { var k = {}; k[t.getAttribute('data-nf-kind')] = t.checked; save({ kinds: k }); }
    });
    acctFetch('/clan/notify').then(function (p) {
      prefs = p; draw(); holder.hidden = false;
      if (location.hash === '#notify') holder.scrollIntoView();
    }, function () {});
  });

  /* the account page: the looking-for-clan listing (after the clan card, before the notification switches) */
  $all('[data-acct-clan]').forEach(function (card) {
    var holder = document.createElement('div');
    holder.className = 'server-card full acct-card lf-card-acct';
    holder.id = 'lfc';
    holder.hidden = true;
    card.parentNode.insertBefore(holder, card.nextSibling);
    var st = null;
    function draw(msg, bad) {
      var li = st.listing, why = lfWhy(st), on = li && li.active;
      var pill = on ? '<span class="pill ok">' + L.lfListedPill + '</span>' : li ? '<span class="pill">' + L.lfExpiredPill + '</span>' : '';
      var regionSel = '<select name="region">' + LF_REGIONS.map(function (r) {
        return '<option value="' + r + '"' + ((li ? li.region : 'EU') === r ? ' selected' : '') + '>' + esc(L['clRegion_' + r]) + '</option>';
      }).join('') + '</select>';
      holder.innerHTML = '<header><h2>' + esc(L.lfTitle) + '</h2>' + pill + '</header><div class="acct-body">' +
        '<p class="acct-hint">' + esc(L.lfIntro) + '</p>' +
        (why ? '<p class="acct-hint">' + esc(why) + '</p>' :
        (li ? '<p class="' + (on ? 'acct-hint' : 'acct-error') + '">' + esc((on ? L.lfUntil : L.lfExpired).replace('{d}', fmtDate(new Date(li.expires * 1000).toISOString()))) + '</p>' : '') +
        (li && li.noteHidden ? '<p class="acct-error">' + esc(L.lfNoteHidden) + '</p>' : '') +
        '<form class="lf-form" data-lf-form>' +
        '<label class="acct-field"><span>' + esc(L.lfRegion) + '</span>' + regionSel + '</label>' +
        '<fieldset class="lf-checks"><legend>' + esc(L.lfLangs) + '</legend>' + lfChecks('langs', LF_LANGS, li ? li.langs : [LF_LANGS.indexOf(lang) >= 0 ? lang : 'en'], function (k) { return L['clLang_' + k]; }, 3) + '</fieldset>' +
        '<fieldset class="lf-checks"><legend>' + esc(L.lfTimes) + '</legend>' + lfChecks('slots', st.slots, li ? li.slots : [], function (k) { return L['lfSlot_' + k]; }) + '</fieldset>' +
        '<fieldset class="lf-checks"><legend>' + esc(L.lfModes) + '</legend>' + lfChecks('modes', st.modes, li ? li.modes : [], function (k) { return L['lfMode_' + k]; }) + '</fieldset>' +
        '<label class="acct-field"><span>' + esc(L.lfNote) + '</span><input name="note" maxlength="140" value="' + esc(li ? li.note : '') + '" placeholder="' + esc(L.lfNotePh) + '"></label>' +
        '<p class="acct-row cl-actions"><button class="btn btn-play" type="submit">' + esc(li ? L.lfUpdate : L.lfList) + '</button>' +
        (li ? '<button class="btn" type="button" data-lf-act="renew">' + esc(L.lfRenew) + '</button><button class="btn" type="button" data-lf-act="end">' + esc(L.lfEnd) + '</button>' : '') +
        '</p></form>') +
        '<p class="' + (bad ? 'acct-error' : 'acct-hint') + '" role="status">' + esc(msg || '') + '</p>' +
        (st.clans && st.clans.length ? '<p><a class="btn" href="' + (/^(de|fr|pl)$/.test(lang) ? '../' : '') + 'clans">' + esc(L.lfSeeClans) + '</a></p>' : '') + '</div>';
      /* the 3-language cap holds for the boxes already ticked */
      var langs = holder.querySelectorAll('input[name="langs"]'), n = [].filter.call(langs, function (i) { return i.checked; }).length;
      [].forEach.call(langs, function (i) { i.disabled = !i.checked && n >= 3; });
    }
    function send(body, ok) {
      [].forEach.call(holder.querySelectorAll('button'), function (b) { b.disabled = true; });
      lfPost('/lfc', body).then(function (d) { st = d; draw(ok); }, function (x) {
        /* keep what the player typed: only the message and the buttons change */
        var m = holder.querySelector('[role=status]');
        m.className = 'acct-error'; m.textContent = x.message || String(x);
        [].forEach.call(holder.querySelectorAll('button'), function (b) { b.disabled = false; });
      });
    }
    holder.addEventListener('submit', function (e) {
      e.preventDefault();
      var f = e.target;
      send({ action: 'list', region: f.region.value, langs: lfPicked(f, 'langs'), slots: lfPicked(f, 'slots'), modes: lfPicked(f, 'modes'),
             tz: lfTz(), note: f.note.value.trim() }, L.lfSaved);
    });
    holder.addEventListener('click', function (e) {
      var b = e.target.closest('[data-lf-act]');
      if (!b) return;
      var a = b.getAttribute('data-lf-act');
      send({ action: a }, a === 'end' ? L.lfEnded : L.lfSaved);
    });
    acctFetch('/lfc').then(function (d) {
      st = d;
      if (d.problemCode === 'clan' || d.problemCode === 'banned') return;      /* in a clan already: nothing to list */
      draw(); holder.hidden = false;
      if (location.hash === '#lfc') holder.scrollIntoView();
    }, function () {});
  });

  /* ---------- servers page: who is looking for a squad right now ---------- */
  $all('[data-lfs]').forEach(function (box) {
    acctFetch('/lfs.json').then(function (d) {
      var list = (d.players || []).slice(0, 24);
      if (!list.length) return;
      box.querySelector('.lfs-list').innerHTML = list.map(function (p) {
        return '<li><a href="' + esc(profileUrl(p.name)) + '">' + esc(p.name) + '</a>' + (p.note ? '<span>' + esc(p.note) + '</span>' : '') +
          '<span>' + L.lfsUntil.replace('{t}', clock(p.until)) + (p.discord ? ' · ' + esc(p.discord) + ' ' + L.acctOnDiscord : '') + '</span></li>';
      }).join('');
      box.hidden = false;
    }, function () {});
  });

  /* ---------- player profile page ---------- */
  $all('[data-player]').forEach(function (root) {
    function q(sel) { return root.querySelector(sel); }
    var search = q('[data-pf-search]');
    var results = q('[data-pf-results]');

    function showSearch(players) {
      var tb = results.querySelector('tbody'), empty = results.querySelector('.srv-empty');
      q('[data-pf-count]').textContent = L.found.replace('{n}', players.length);
      tb.innerHTML = players.map(function (p) {
        return '<tr><td><a class="who" href="' + esc(profileHref(p.id)) + '">' + esc(p.name) + '</a></td><td>' + badge(p.rank) + '</td><td>' + num(p.rating) +
          '</td><td>' + num(p.matches) + '</td><td>' + num(p.kills) + '</td><td>' + kdOf(p).toFixed(2) + '</td></tr>';
      }).join('');
      empty.hidden = players.length > 0;
      results.hidden = false;
    }
    if (search) {
      if (!TCP_API) search.hidden = true;
      var timer = null;
      var find = function () {
        var term = search.q.value.trim();
        if (term.length < 2) { results.hidden = true; return; }
        api('/search.json?q=' + encodeURIComponent(term)).then(function (d) { showSearch(d.players || []); }, function () {});
      };
      search.addEventListener('submit', function (e) { e.preventDefault(); find(); });
      search.q.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(find, 300); });
    }

    function missing(text) { var m = q('[data-pf-missing]'); q('[data-pf-missing-text]').textContent = text; m.hidden = false; }
    PROFILE.then(function (pr) {
    var id = pr.id, acct = pr.acct;
    if (pr.missing) { missing(L.noProfile); return; }
    if (!id) return;
    if (!PID.test(id)) { missing(L.unknownPlayer); return; }
    if (!TCP_API) { missing(L.apiOffline); return; }

    function chart(p) {
      var rec = (p.recent || []).slice().reverse();
      var box = q('[data-pf-chart]');
      if (rec.length < 2) { box.innerHTML = '<p class="muted">' + L.trendShort + '</p>'; q('[data-pf-trend-note]').hidden = true; return; }
      q('[data-pf-trend-note]').textContent = L.lastN.replace('{n}', rec.length);
      var total = rec.reduce(function (s, m) { return s + (m.ratingChange || 0); }, 0);
      var r = p.rating - total, pts = [r];
      rec.forEach(function (m) { r += m.ratingChange || 0; pts.push(r); });
      var lo = Math.min.apply(null, pts), hi = Math.max.apply(null, pts);
      if (hi - lo < 20) { var mid = (hi + lo) / 2; lo = mid - 10; hi = mid + 10; }
      var W = 640, H = 180, P = 14;
      function x(i) { return P + i * (W - 2 * P) / (pts.length - 1); }
      function y(v) { return P + (hi - v) * (H - 2 * P) / (hi - lo); }
      var line = pts.map(function (v, i) { return x(i).toFixed(1) + ',' + y(v).toFixed(1); }).join(' ');
      var area = 'M' + x(0).toFixed(1) + ',' + (H - P) + ' L' + line.replace(/ /g, ' L') + ' L' + x(pts.length - 1).toFixed(1) + ',' + (H - P) + ' Z';
      var dots = rec.map(function (m, i) {
        return '<circle cx="' + x(i + 1).toFixed(1) + '" cy="' + y(pts[i + 1]).toFixed(1) + '" r="3.5" class="' + (m.won ? 'w' : 'l') + '"><title>' +
          esc(fmtDate(m.ended)) + ' · ' + esc(MAPS[String(m.map || '').toLowerCase()] || m.map) + ' · ' + (m.won ? L.won : L.lost) + ' · ' + Math.round(pts[i + 1]) + '</title></circle>';
      }).join('');
      box.innerHTML = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(L.rating) + ': ' + Math.round(pts[0]) + ' → ' + Math.round(+p.rating || 0) + '">' +
        '<path d="' + area + '" class="area"/><polyline points="' + line + '" class="line"/>' + dots + '</svg>' +
        '<div class="pf-scale"><span>' + Math.round(hi) + '</span><span>' + Math.round(lo) + '</span></div>';
    }

    api('/player.json?id=' + id).then(function (p) {
      var r = p.rank || {};
      document.title = (acct ? acct.name : p.name) + ' · ' + L.profile + ' · TrueCombat: Platinum';
      q('[data-pf-name]').textContent = p.name;
      function extras(a) {      // badge, former names and "looking for a squad" under the name
        var html = teamHTML(a.team) ? '<p class="pf-team">' + teamHTML(a.team) + '</p>' : '';
        html += clanLineHTML(a.clan);
        if (a.lookingForClan && !a.clan) html += '<p class="pf-lfc"><a href="' + (/^(de|fr|pl)$/.test(lang) ? '../' : '') + 'clans">' + esc(L.pfLfc) + '</a></p>';
        var b = badgesHTML(a.badges);
        if (b) html += '<p class="pf-badges">' + b + '</p>';
        if ((a.formerly || []).length) html += '<p class="acct-formerly">' + esc(L.acctFormerly.replace('{names}', a.formerly.join(', '))) + '</p>';
        if (a.lookingForSquad) html += '<p class="acct-lfs-line"><b>' + L.lfsLooking + '</b> <span class="muted">' + L.lfsUntil.replace('{t}', clock(a.lookingForSquad.until)) +
          (a.lookingForSquad.note ? ' · ' + esc(a.lookingForSquad.note) : '') + '</span></p>';
        if (html) q('[data-pf-name]').insertAdjacentHTML('afterend', html);
        clanLineMeta(a.clan);
      }
      if (acct) {
        q('[data-pf-name]').innerHTML = esc(acct.name) + ' ' + TICK;
        if (acct.discord && acct.discord.name) {
          q('[data-pf-name]').insertAdjacentHTML('afterend', '<p class="acct-discord-line">' + (acct.discord.avatar ? '<img src="' + esc(acct.discord.avatar) +
            '" alt="" width="22" height="22" loading="lazy">' : '') + '<span>' + esc(acct.discord.name) + '</span> <span class="muted">' + L.acctOnDiscord + '</span></p>');
        }
        extras(acct);      // after the Discord line, so the team ribbon sits right under the name
      } else {
        acctNames().then(function (names) {      // an account's own id: show its name and move to the short address
          if (!names[id]) return;
          q('[data-pf-name]').innerHTML = esc(names[id]) + ' ' + TICK;
          try { history.replaceState(null, '', profileUrl(names[id])); } catch (e) {}
          acctFetch('/profile?u=' + encodeURIComponent(names[id])).then(extras, function () {});
        });
      }
      q('[data-pf-lede]').hidden = true;
      if (search) search.hidden = true;
      var span = r.xpNext ? (r.xp - r.xpThis) / (r.xpNext - r.xpThis) : 1;
      var rank = q('[data-pf-rank]');
      rank.innerHTML = '<div class="pf-rank-top">' + badge(r) + '<b>' + esc(r.title || '') + '</b><span class="muted">' + num(r.xp) + ' XP' +
        (r.xpNext ? ' · ' + num(r.xpNext - r.xp) + ' ' + L.xpTo + ' <span data-next-title></span>' : ' · ' + L.topRank) + '</span></div>' +
        '<div class="xpbar"><i style="width:' + Math.max(0, Math.min(100, span * 100)).toFixed(1) + '%"></i></div>' +
        (p.ranked ? '' : '<p class="muted">' + L.notRanked + '</p>');
      rank.hidden = false;
      if (r.xpNext) api('/ranks.json').then(function (d) {
        var next = (d.ranks || [])[r.level]; var el = rank.querySelector('[data-next-title]'); if (next && el) el.textContent = next.title;
      }, function () {});

      var tiles = [
        [L.rating, num(p.rating), L.peak + ' ' + num(p.peakRating)],
        [L.position, p.position ? '#' + num(p.position) : '–', ''],
        [L.matches, num(p.matches), dur(p.timePlayed)],
        [L.winRate, p.matches ? pct(p.wins / p.matches) : '–', num(p.wins) + ' ' + L.wins.toLowerCase()],
        [L.kills, num(p.kills), num(p.deaths) + ' ' + L.deaths.toLowerCase()],
        [L.kd, kdOf(p).toFixed(2), ''],
        [L.headshots, pct(p.kills ? p.headshots / p.kills : 0), num(p.headshots)],
        [L.damage, num(p.damage), ''],
        [L.roundsWon, num(p.roundsWon), ''],
        [L.objectives, num(p.objectives), ''],
        [L.teamKills, num(p.teamKills), '']
      ];
      q('[data-pf-stats]').innerHTML = tiles.map(function (t) {
        return '<div><span>' + t[0] + '</span><b>' + t[1] + '</b>' + (t[2] ? '<small>' + t[2] + '</small>' : '') + '</div>';
      }).join('');

      var best = Math.max.apply(null, (p.weapons || []).map(function (w) { return w.kills || 0; }).concat([1]));
      q('[data-pf-weapons]').innerHTML = (p.weapons || []).map(function (w) {
        return '<tr><td><b>' + esc(w.name) + '</b><span class="pf-bar"><i style="width:' + ((w.kills || 0) / best * 100).toFixed(1) + '%"></i></span></td><td>' +
          num(w.kills) + '</td><td>' + num(w.headshots) + '</td><td>' + num(w.shots) + '</td><td>' + (w.accuracy == null ? '–' : pct(w.accuracy)) + '</td></tr>';
      }).join('') || '<tr><td colspan="5">–</td></tr>';

      q('[data-pf-matches]').innerHTML = (p.recent || []).map(function (m) {
        var c = m.ratingChange || 0;
        return '<tr><td>' + (MID.test(m.id || '') ? '<a href="' + matchHref(m.id) + '">' + fmtDate(m.ended) + '</a>' : fmtDate(m.ended)) + '</td><td>' + mapLabel(m.map) + '</td><td>' + esc(m.mode || '') + '</td><td class="' + (m.won ? 'up' : 'down') + '">' +
          (m.won ? L.won : L.lost) + '</td><td>' + num(m.kills) + ' / ' + num(m.deaths) + '</td><td>' + num(m.headshots) + '</td><td>+' + num(m.xp) +
          '</td><td class="' + (c > 0 ? 'up' : c < 0 ? 'down' : '') + '">' + (c > 0 ? '+' : '') + c + '</td></tr>';
      }).join('') || '<tr><td colspan="8">–</td></tr>';

      chart(p);

      /* service record, career and rivals arrive from the stats service; a card stays hidden until it has something to show */
      api('/medals.json?id=' + id).then(function (d) {
        var list = d.medals || [];
        if (!list.length) return;
        q('[data-pf-medals-count]').textContent = L.medalsOf.replace('{n}', d.count).replace('{of}', d.of);
        q('[data-pf-medals]').innerHTML = list.map(function (m) {
          var when = m.at ? L.medalEarned.replace('{d}', fmtDate(m.at)) : '';
          if (m.at && m.match && MID.test(m.match)) when = '<a href="' + matchHref(m.match) + '">' + when + '</a>';
          return '<li class="t' + (m.tier || 1) + '"><span class="medal" aria-hidden="true">' + ['I', 'II', 'III'][(m.tier || 1) - 1] + '</span><b>' + esc(m.name) +
            '</b><small>' + esc(m.how) + (when ? ' · ' + when : '') + '</small></li>';
        }).join('');
        q('[data-pf-medals-card]').hidden = false;
      }, function () {});
      api('/career.json?id=' + id).then(function (d) {
        var months = (d.months || []).slice(-12).reverse();
        if (months.length < 1) return;
        q('[data-pf-career]').innerHTML = months.map(function (mo) {
          var ym = String(mo.month || '').split('-');
          return '<tr><td>' + esc(L.months[(parseInt(ym[1], 10) || 1) - 1] + ' ' + ym[0]) + '</td><td>' + num(mo.matches) + '</td><td>' + num(mo.wins) + '</td><td>' +
            (Number(mo.kd) || 0).toFixed(2) + '</td><td>' + (mo.rating == null ? '–' : num(mo.rating)) + '</td><td>' + esc(mo.topWeapon || '–') + '</td></tr>';
        }).join('');
        q('[data-pf-career-card]').hidden = false;
      }, function () {});
      api('/rivals.json?id=' + id).then(function (d) {
        var list = d.rivals || [];
        if (!list.length) return;
        q('[data-pf-rivals]').innerHTML = list.map(function (r) {
          return '<tr><td><a href="' + esc(profileHref(r.id)) + '">' + esc(r.name) + '</a></td><td>' + num(r.matches) + '</td><td>' +
            L.rivalRecord.replace('{w}', num(r.wins)).replace('{l}', num(r.losses)) + '</td><td>' + num(r.killsFor) + ' / ' + num(r.killsAgainst) + '</td></tr>';
        }).join('');
        q('[data-pf-rivals-card]').hidden = false;
      }, function () {});

      var foot = q('[data-pf-foot]');
      foot.innerHTML = (p.firstSeen ? L.firstSeen + ' ' + fmtDate(p.firstSeen) : '') + (p.lastSeen ? ' · ' + L.lastSeen + ' ' + fmtDate(p.lastSeen) : '') +
        ' · <button type="button" class="pf-copy">' + L.copyLink + '</button>';
      foot.querySelector('.pf-copy').addEventListener('click', function (e) {
        var b = e.currentTarget;
        (navigator.clipboard ? navigator.clipboard.writeText(location.href) : Promise.reject()).then(function () {
          b.textContent = L.linkCopied; setTimeout(function () { b.textContent = L.copyLink; }, 1600);
        }, function () {});
      });
      q('[data-pf-body]').hidden = false;
    }, function () { missing(L.unknownPlayer); });
    });
  });

  /* ---------- detailed stats (tcp-match/2): stat leaders and the full profile ---------- */
  var STAT_ORDER = ['kills', 'kd', 'headshotRate', 'accuracy', 'adr', 'assists', 'damage', 'wins', 'winRate', 'kpm', 'longestKill', 'avgKillDistance',
    'bestStreak', 'openingKills', 'clutches', 'trades', 'revenges', 'doubleKills', 'tripleKills', 'quadKills', 'knifeKills', 'grenadeKills', 'aimedKills',
    'hipKills', 'crouchKills', 'proneKills', 'leanKills', 'airKills', 'objectives', 'plants', 'defuses', 'captures', 'returns', 'roundMvps', 'roundsWon',
    'headshots', 'matches', 'timePlayed', 'xp'];
  var PCT = { headshotRate: 1, accuracy: 1, headHitRate: 1, winRate: 1 };
  var DIST = { longestKill: 1, avgKillDistance: 1 };
  function sLabel(k) { return L['s_' + k] || k; }
  function sVal(k, v) {
    if (v == null) return '–';
    if (PCT[k]) return (Math.round(v * 10) / 10).toLocaleString(lang) + '%';
    if (DIST[k]) return Math.round(v).toLocaleString(lang) + ' ' + L.m;
    if (k === 'timePlayed') return dur(v);
    if (k === 'kd' || k === 'kpm') return (+v).toFixed(2);
    if (k === 'adr') return Math.round(v).toLocaleString(lang);
    if (k === 'bestClutch') return '1v' + num(v);
    return num(v);
  }
  function seg(name, opts, cur) {
    return '<div class="tabs" role="group" aria-label="' + esc(name) + '">' + opts.map(function (o) {
      return '<button type="button" data-v="' + esc(o[0]) + '" aria-pressed="' + (o[0] === cur) + '">' + esc(o[1]) + '</button>';
    }).join('') + '</div>';
  }

  $all('[data-statboard]').forEach(function (root) {
    var st = { stat: 'kills', period: 'all', scope: 'all', map: '', mode: '', weapon: '' };
    function sel(key, first, list, label) {
      return '<label class="sb-sel"><span class="sr-only">' + esc(label) + '</span><select data-k="' + key + '"><option value="">' + esc(first) + '</option>' +
        list.map(function (o) { return '<option value="' + esc(o[0]) + '"' + (st[key] === o[0] ? ' selected' : '') + '>' + esc(o[1]) + '</option>'; }).join('') + '</select></label>';
    }
    root.innerHTML = '<header><h2>' + L.statLeaders + '</h2><span class="pill">' + L.loading + '</span></header>' +
      '<div class="lb-tools sb-tools">' +
      sel('stat', sLabel('kills'), STAT_ORDER.slice(1).map(function (k) { return [k, sLabel(k)]; }), L.statPick) +
      '<div data-seg="scope">' + seg(L.scopeAll, [['all', L.scopeAll], ['ranked', L.scopeRanked]], 'all') + '</div>' +
      '<div data-seg="period">' + seg(L.played, [['all', L.pAll], ['30d', L.p30], ['7d', L.p7]], 'all') + '</div>' +
      '<span class="sb-meta"></span></div><div class="table-scroll"><table class="srv-table lb-table"><thead><tr><th>#</th><th>' + L.player + '</th><th data-sb-head>' + sLabel('kills') +
      '</th></tr></thead><tbody></tbody></table></div><p class="srv-empty" hidden></p><p class="yt-note sb-note"></p>';
    var tbody = root.querySelector('tbody'), empty = root.querySelector('.srv-empty'), note = root.querySelector('.sb-note');
    root.querySelector('select[data-k="stat"] option').value = 'kills';
    api('/statmeta.json').then(function (m) {
      root.querySelector('.sb-meta').outerHTML =
        ((m.maps || []).length > 1 ? sel('map', L.allMaps, m.maps.map(function (x) { return [x, MAPS[String(x).toLowerCase()] || x]; }), L.map) : '') +
        ((m.modes || []).length > 1 ? sel('mode', L.allModes, m.modes.map(function (x) { return [x, x]; }), L.mode) : '') +
        ((m.weapons || []).length ? sel('weapon', L.allWeapons, m.weapons.map(function (x) { return [x, x]; }), L.weapons) : '');
    }, function () {});
    function load() {
      var qs = '/statboard.json?limit=100&stat=' + st.stat + '&period=' + st.period + '&scope=' + st.scope +
        (st.map ? '&map=' + encodeURIComponent(st.map) : '') + (st.mode ? '&mode=' + encodeURIComponent(st.mode) : '') + (st.weapon ? '&weapon=' + encodeURIComponent(st.weapon) : '');
      root.querySelector('[data-sb-head]').textContent = sLabel(st.stat);
      api(qs).then(function (d) {
        setPill(root, true, L.statNote);
        root.querySelector('[data-sb-head]').textContent = sLabel(d.stat || st.stat);
        var rows = d.players || [];
        note.textContent = d.minimum ? L.minSample.replace('{n}', num(d.minimum.value)).replace('{what}', (d.minimum.stat === 'timePlayed' ? L.minutes : sLabel(d.minimum.stat)).toLowerCase()) : '';
        if (d.minimum && d.minimum.stat === 'timePlayed') note.textContent = L.minSample.replace('{n}', num(d.minimum.value / 60)).replace('{what}', L.minutes);
        empty.textContent = L.boardEmpty; empty.hidden = rows.length > 0;
        tbody.innerHTML = rows.map(function (p) {
          return '<tr><td class="rank">' + num(p.position) + '</td><td><a class="who" href="' + esc(profileHref(p.id)) + '">' + esc(p.name) + '</a></td><td>' + sVal(d.stat || st.stat, p.value) + '</td></tr>';
        }).join('');
      }, function () { setPill(root, false, TCP_API ? L.offline : L.soon); empty.textContent = L.lbOffline; empty.hidden = false; tbody.innerHTML = ''; });
    }
    root.addEventListener('change', function (e) { var k = e.target.dataset && e.target.dataset.k; if (k) { st[k] = e.target.value || (k === 'stat' ? 'kills' : ''); load(); } });
    root.addEventListener('click', function (e) {
      var b = e.target.closest('[data-seg] button'); if (!b) return;
      var g = b.closest('[data-seg]'); $all('button', g).forEach(function (o) { o.setAttribute('aria-pressed', String(o === b)); });
      st[g.dataset.seg] = b.dataset.v; load();
    });
    load();
  });

  $all('[data-pf-detail]').forEach(function (box) {
    PROFILE.then(function (pr) {
    var id = pr.id;
    if (!PID.test(id) || !TCP_API) return;
    var scope = 'all';
    function tiles(t, keys) {
      return '<div class="pf-stats sd-tiles">' + keys.map(function (k) {
        var sub = k === 'kd' ? num(t.kills) + ' / ' + num(t.deaths) : k === 'accuracy' ? num(t.hits) + ' / ' + num(t.shots) : k === 'bestClutch' && t.clutches ? sVal('clutches', t.clutches) + ' ' + sLabel('clutches').toLowerCase() : '';
        return '<div><span>' + sLabel(k) + '</span><b>' + sVal(k, t[k]) + '</b>' + (sub ? '<small>' + sub + '</small>' : '') + '</div>';
      }).join('') + '</div>';
    }
    function card(title, inner, cls) { return '<div class="server-card full sd-card ' + (cls || '') + '"><header><h2>' + title + '</h2></header>' + inner + '</div>'; }
    function bars(t, keys) {
      var total = keys.reduce(function (s, k) { return s + (t[k] || 0); }, 0) || 1;
      return '<ul class="sd-bars">' + keys.map(function (k) {
        var v = t[k] || 0;
        return '<li><span>' + (L[k] || sLabel(k)) + '</span><b>' + num(v) + '</b><i style="--w:' + (v / total * 100).toFixed(1) + '%"></i><em>' + Math.round(v / total * 100) + '%</em></li>';
      }).join('') + '</ul>';
    }
    function table(rows, head) {
      return '<div class="table-scroll"><table class="srv-table"><thead><tr><th>' + head + '</th><th>' + L.matches.charAt(0).toUpperCase() + L.matches.slice(1) + '</th><th>' + L.winRate +
        '</th><th>' + L.kd + '</th><th>' + L.played + '</th></tr></thead><tbody>' + (rows.map(function (r) {
          return '<tr><td><b>' + (head === L.map ? mapLabel(r.name) : esc(r.name || '–')) + '</b></td><td>' + num(r.matches) + '</td><td>' + sVal('winRate', r.winRate) + '</td><td>' +
            (+r.kd).toFixed(2) + '</td><td>' + dur(r.timePlayed) + '</td></tr>';
        }).join('') || '<tr><td colspan="5">–</td></tr>') + '</tbody></table></div>';
    }
    function rival(r, label, tip) {
      if (!r) return '<div class="sd-rival"><span>' + label + '</span><b>–</b></div>';
      return '<div class="sd-rival" title="' + esc(tip) + '"><span>' + label + '</span><b><a href="' + esc(profileHref(r.id)) + '">' + esc(r.name) + '</a></b><small>' +
        L.kills_on.replace('{n}', num(r.kills)) + ' · <a href="#h2h" data-h2h="' + esc(r.id) + '">' + L.h2h + '</a></small></div>';
    }
    function calendar(days) {
      var map = {}; (days || []).forEach(function (d) { map[d.day] = d.matches; });
      var today = new Date(), start = new Date(Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate() - 364));
      start.setUTCDate(start.getUTCDate() - ((start.getUTCDay() + 6) % 7));
      var cells = '';
      for (var d = new Date(start); d <= today; d.setUTCDate(d.getUTCDate() + 1)) {
        var k = d.toISOString().slice(0, 10), n = map[k] || 0, lvl = n ? Math.min(4, Math.ceil(n / 2)) : 0;
        cells += '<i class="l' + lvl + '" title="' + esc(fmtDate(k) + ' · ' + L.perDay.replace('{n}', n)) + '"></i>';
      }
      return '<div class="table-scroll"><div class="sd-cal" role="img" aria-label="' + esc(L.secActivity) + '">' + cells + '</div></div>' +
        '<p class="sd-legend"><span>' + L.less + '</span><i class="l0"></i><i class="l1"></i><i class="l2"></i><i class="l3"></i><i class="l4"></i><span>' + L.more + '</span></p>';
    }
    function h2hPanel() {
      return '<div class="server-card full sd-card" id="h2h"><header><h2>' + L.h2h + '</h2></header><form class="lb-search sd-h2h-find" role="search"><input type="search" name="q" minlength="2" maxlength="36" placeholder="' +
        esc(L.compareWith) + '" aria-label="' + esc(L.compareWith) + '"></form><ul class="sd-h2h-list"></ul><div class="sd-h2h-out"></div></div>';
    }
    function showH2h(other) {
      var out = box.querySelector('.sd-h2h-out');
      api('/h2h.json?a=' + id + '&b=' + other + '&scope=' + scope).then(function (h) {
        function side(p) { return '<div><a href="' + esc(profileHref(p.id)) + '">' + esc(p.name) + '</a><b>' + num(p.kills) + '</b><small>' + num(p.wins) + ' ' + L.wins.toLowerCase() + '</small></div>'; }
        out.innerHTML = '<div class="sd-vs">' + side(h.a) + '<span>' + L.h2hKills + '</span>' + side(h.b) + '</div><p class="muted">' + L.h2hAgainst + ': ' + num(h.matchesAgainst) +
          ' · ' + L.h2hTogether + ': ' + num(h.matchesTogether) + '</p>' + (h.recent || []).map(function (m) {
            return '<a class="sd-h2h-m" href="' + matchHref(m.id) + '">' + fmtDate(m.ended) + ' · ' + mapLabel(m.map) + ' · ' + esc(m.mode || '') + '</a>';
          }).join('');
      }, function () { out.innerHTML = '<p class="muted">' + L.unknownPlayer + '</p>'; });
    }
    function draw(d) {
      var t = d.totals || {};
      if (d.removed) { box.innerHTML = ''; return; }
      if (!t.matches) { box.innerHTML = '<p class="yt-note">' + L.detailEmpty + '</p>'; return; }
      box.innerHTML =
        '<div class="sd-top"><div data-seg="scope">' + seg(L.scopeAll, [['all', L.scopeAll], ['ranked', L.scopeRanked]], scope) + '</div><p class="yt-note">' + L.detailNote + '</p></div>' +
        card(L.secCombat, tiles(t, ['kd', 'adr', 'headshotRate', 'accuracy', 'assists', 'kpm', 'longestKill', 'avgKillDistance', 'bestStreak', 'openingKills', 'clutches', 'bestClutch',
          'trades', 'revenges', 'doubleKills', 'tripleKills', 'quadKills', 'damageTaken'])) +
        card(L.secHits, bars({ head: t.hitsHead, body: t.hitsBody, legs: t.hitsLegs }, ['head', 'body', 'legs']) + '<p class="yt-note">' + L.accNote + '</p>', 'sd-half') +
        card(L.secPlay, bars(t, ['aimedKills', 'hipKills']) + bars(t, ['standKills', 'crouchKills', 'proneKills']) +
          tiles(t, ['leanKills', 'airKills', 'knifeKills', 'grenadeKills']), 'sd-half') +
        card(L.secObj, tiles(t, ['objectives', 'plants', 'defuses', 'captures', 'returns', 'roundsWon', 'roundMvps', 'openingDeaths'])) +
        card(L.secMaps, table(d.maps || [], L.map), 'sd-half') + card(L.secModes, table(d.modes || [], L.mode), 'sd-half') +
        card(L.secRivals, '<div class="sd-rivals">' + rival(d.nemesis, L.nemesis, L.nemesisTip) + rival(d.favouriteVictim, L.victim, L.victimTip) + '</div>', 'sd-half') +
        card(L.secActivity, calendar(d.activity), 'sd-half') + h2hPanel();
      var form = box.querySelector('.sd-h2h-find'), list = box.querySelector('.sd-h2h-list'), timer = null;
      function find() {
        var term = form.q.value.trim(); if (term.length < 2) { list.innerHTML = ''; return; }
        api('/search.json?q=' + encodeURIComponent(term)).then(function (r) {
          list.innerHTML = (r.players || []).filter(function (p) { return p.id !== id; }).slice(0, 6).map(function (p) {
            return '<li><button type="button" data-h2h="' + esc(p.id) + '">' + esc(p.name) + '</button></li>'; }).join('');
        }, function () {});
      }
      form.addEventListener('submit', function (e) { e.preventDefault(); find(); });
      form.q.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(find, 300); });
    }
    function load() { api('/stats.json?id=' + id + '&scope=' + scope).then(draw, function () { box.innerHTML = ''; }); }
    box.addEventListener('click', function (e) {
      var h = e.target.closest('[data-h2h]');
      if (h) { e.preventDefault(); box.querySelector('.sd-h2h-list').innerHTML = ''; showH2h(h.dataset.h2h); box.querySelector('#h2h').scrollIntoView({ behavior: 'smooth', block: 'start' }); return; }
      var b = e.target.closest('[data-seg] button'); if (b && b.dataset.v !== scope) { scope = b.dataset.v; load(); }
    });
    load();
    });
  });

  /* ---------- devlog: a dot on the nav link while the newest post is recent and unread ---------- */
  $all('a[data-devlog-new]').forEach(function (a) {
    var newest = a.dataset.devlogNew, seen = '';
    try {
      if (/(^|\/)devlog(-[^/]*)?\.html$|\/devlog(-[^/]*)?$/.test(location.pathname)) localStorage.setItem('tcp-devlog-seen', newest);
      seen = localStorage.getItem('tcp-devlog-seen') || '';
    } catch (e) {}
    var age = (Date.now() - new Date(newest + 'T00:00:00Z').getTime()) / 86400000;
    if (age < 14 && seen < newest) {
      a.classList.add('fresh');
      /* the menu group holding the link, and the phone menu button, get a dot too */
      var g = a.closest('.tg'), b = document.querySelector('.tb-burger');
      if (g) g.classList.add('has-new');
      if (b) b.classList.add('has-new');
    }
  });

  /* ---------- match report (match?id=<match id>) ---------- */
  /* a 1200 x 630 image of a match result: the right size for Discord, X and most chat apps */
  function shareCard(m, title, art) {
    var W = 1200, H = 630, c = document.createElement('canvas');
    c.width = W; c.height = H;
    var g = c.getContext('2d');
    var css = getComputedStyle(document.documentElement);
    function tok(n, d) { return (css.getPropertyValue(n) || '').trim() || d; }
    var BG = tok('--bg', '#0d1016'), FG = tok('--fg', '#e8eaef'), MUTED = tok('--muted', '#9aa3b3'), RED = tok('--red', '#d63b3b'), AMBER = tok('--amber', '#e7a73c');
    var SO = tok('--t-team-specops', '#3f7fe0'), TE = tok('--t-team-terrorists', '#e04848');
    var DISP = '"Saira Condensed", "Arial Narrow", sans-serif', BODY = '"IBM Plex Sans", "Segoe UI", sans-serif';
    function bgImage() {
      return new Promise(function (ok) {
        if (!art) return ok(null);
        var im = new Image();
        im.onload = function () { ok(im); }; im.onerror = function () { ok(null); };
        im.src = IMG + 'map-' + art.toLowerCase() + '.webp';
      });
    }
    return (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(bgImage).then(function (im) {
      g.fillStyle = BG; g.fillRect(0, 0, W, H);
      if (im) {
        var sc = Math.max(W / im.width, H / im.height);
        g.globalAlpha = 0.35; g.drawImage(im, (W - im.width * sc) / 2, (H - im.height * sc) / 2, im.width * sc, im.height * sc); g.globalAlpha = 1;
      }
      var fade = g.createLinearGradient(0, 0, 0, H);
      fade.addColorStop(0, 'rgba(13,16,22,.55)'); fade.addColorStop(1, 'rgba(13,16,22,.95)');
      g.fillStyle = fade; g.fillRect(0, 0, W, H);
      g.fillStyle = RED; g.fillRect(0, 0, W, 6);
      g.textBaseline = 'alphabetic';
      g.fillStyle = MUTED; g.font = '600 24px ' + DISP;
      g.fillText('TRUECOMBAT: PLATINUM', 60, 70);
      g.textAlign = 'right'; g.fillText(fmtDate(m.ended).toUpperCase(), W - 60, 70); g.textAlign = 'left';
      g.fillStyle = FG; g.font = '700 64px ' + DISP;
      g.fillText(title.toUpperCase(), 60, 150, W - 120);
      var sc2 = m.score || {}, w = String(m.winner || '').toLowerCase();
      var teams = ['specops', 'terrorists'].filter(function (t) { return (m.players || []).some(function (p) { return p.team === t; }); });
      var y = 270;
      if (teams.length === 2) {
        g.font = '700 120px ' + DISP;
        g.fillStyle = SO; g.fillText(String(sc2.specops || 0), 60, y);
        var wl = g.measureText(String(sc2.specops || 0)).width;
        g.fillStyle = MUTED; g.font = '600 28px ' + DISP; g.fillText(L.specops.toUpperCase(), 60 + wl + 20, y - 12);
        g.textAlign = 'right';
        g.font = '700 120px ' + DISP; g.fillStyle = TE; g.fillText(String(sc2.terrorists || 0), W - 60, y);
        var wr = g.measureText(String(sc2.terrorists || 0)).width;
        g.fillStyle = MUTED; g.font = '600 28px ' + DISP; g.fillText(L.terrorists.toUpperCase(), W - 60 - wr - 20, y - 12);
        g.textAlign = 'center'; g.fillStyle = AMBER; g.font = '700 34px ' + DISP;
        g.fillText((w ? L.wins_.replace('{t}', L[w] || w) : L.draw).toUpperCase(), W / 2, y - 30);
        g.textAlign = 'left';
      }
      var top = (m.players || []).slice().sort(function (a, b) { return (b.kills || 0) - (a.kills || 0) || (b.xp || 0) - (a.xp || 0); }).slice(0, 5);
      y = 340;
      g.font = '600 20px ' + DISP; g.fillStyle = MUTED;
      g.fillText(L.player.toUpperCase(), 60, y);
      g.textAlign = 'right';
      g.fillText(L.kills.toUpperCase(), 820, y); g.fillText(L.deaths.toUpperCase(), 960, y); g.fillText('XP', W - 60, y);
      g.textAlign = 'left';
      top.forEach(function (p, i) {
        var yy = y + 46 + i * 44;
        g.fillStyle = p.team === 'specops' ? SO : p.team === 'terrorists' ? TE : MUTED;
        g.fillRect(60, yy - 24, 4, 30);
        g.fillStyle = FG; g.font = '500 28px ' + BODY;
        g.fillText(String(p.name || '') + (m.mvp && m.mvp.id === p.id ? '  \u2605' : ''), 78, yy, 600);
        g.textAlign = 'right';
        g.fillText(String(p.kills || 0), 820, yy); g.fillText(String(p.deaths || 0), 960, yy); g.fillText('+' + (p.xp || 0), W - 60, yy);
        g.textAlign = 'left';
      });
      g.fillStyle = MUTED; g.font = '500 20px ' + BODY;
      g.fillText(L.shareFor + ' · truecombat.eu/match?id=' + (new URLSearchParams(location.search).get('id') || ''), 60, H - 34, W - 120);
      return new Promise(function (ok, no) { c.toBlob(function (b) { if (b) ok(b); else no(new Error('canvas')); }, 'image/png'); });
    });
  }

  $all('[data-match]').forEach(function (root) {
    function q(sel) { return root.querySelector(sel); }
    var id = (new URLSearchParams(location.search).get('id') || '').toLowerCase();
    function missing(text) { q('[data-m-missing-text]').textContent = text; q('[data-m-missing]').hidden = false; q('[data-m-lede]').hidden = true; }
    if (!id) return;
    $all('a[hreflang]').forEach(function (a) { a.href = a.getAttribute('href').split('?')[0] + '?id=' + id; });
    if (!MID.test(id)) { missing(L.unknownMatch); return; }
    if (!TCP_API) { missing(L.apiOffline); return; }
    api('/match.json?id=' + id).then(function (m) {
      var name = MAPS[String(m.map || '').toLowerCase()] || m.map || '';
      var w = String(m.winner || '').toLowerCase();
      var title = L.matchOn.replace('{mode}', m.mode || L.matchReport).replace('{map}', name);
      document.title = title + ' · ' + fmtDate(m.ended) + ' · TrueCombat: Platinum';
      q('[data-m-title]').textContent = title;
      var art = MAPS[String(m.map || '').toLowerCase()];
      if (art) { var a = q('[data-m-art]'); a.style.setProperty('--art', 'url(' + IMG + 'map-' + art.toLowerCase() + '.webp)'); a.style.setProperty('--art-s', 'url(' + IMG + 'map-' + art.toLowerCase() + '-640.webp)'); }
      var mins = Math.max(1, Math.round((m.duration || 0) / 60));
      q('[data-m-lede]').innerHTML = '<time datetime="' + esc(m.ended) + '">' + fmtDate(m.ended) + '</time>' + (m.server ? ' · ' + esc(shortName(m.server)) : '');

      var teams = ['specops', 'terrorists'].filter(function (t) { return (m.players || []).some(function (p) { return p.team === t; }); });
      var sc = m.score || {};
      var score = '';
      if (teams.length === 2) {
        score = '<div class="m-side specops' + (w === 'specops' ? ' won' : '') + '"><span>' + L.specops + '</span><b>' + num(sc.specops) + '</b></div>' +
          '<div class="m-mid">' + (w ? '<span class="res ' + esc(w) + '">' + L.wins_.replace('{t}', L[w] || esc(w)) + '</span>' : '<span class="res">' + L.draw + '</span>') + '</div>' +
          '<div class="m-side terrorists' + (w === 'terrorists' ? ' won' : '') + '"><b>' + num(sc.terrorists) + '</b><span>' + L.terrorists + '</span></div>';
      }
      var mvp = m.mvp ? '<p class="m-mvp"><b>' + L.mvp + '</b> <a href="' + esc(profileHref(m.mvp.id)) + '">' + esc(m.mvp.name) + '</a> · ' + num(m.mvp.kills) + ' ' + L.kills.toLowerCase() + '</p>' : '';
      q('[data-m-score]').innerHTML = (score ? '<div class="m-line">' + score + '</div>' : '') + mvp;

      var tiles = [[L.map, esc(name)], [L.mode, esc(m.mode || '–')], [L.length, mins + ' ' + L.minutes], [L.rounds, num(m.rounds)], [L.players, num((m.players || []).length)]];
      q('[data-m-facts]').innerHTML = tiles.map(function (t) { return '<div><span>' + t[0].charAt(0).toUpperCase() + t[0].slice(1) + '</span><b>' + t[1] + '</b></div>'; }).join('');

      function table(label, cls, list) {
        var rows = list.map(function (p) {
          var c = p.ratingChange || 0;
          return '<tr><td><a href="' + esc(profileHref(p.id)) + '">' + esc(p.name) + '</a>' + (m.mvp && m.mvp.id === p.id ? ' <span class="res">' + L.mvp + '</span>' : '') + '</td><td>' + num(p.kills) + '</td><td>' + num(p.deaths) +
            '</td><td>' + num(p.headshots) + '</td><td>' + num(p.damage) + '</td><td>' + num(p.objectives) + '</td><td>' + esc(p.topWeapon || '–') + '</td><td>+' + num(p.xp) +
            '</td><td class="' + (c > 0 ? 'up' : c < 0 ? 'down' : '') + '">' + (c > 0 ? '+' : '') + c + '</td></tr>';
        }).join('');
        return '<div class="server-card full m-team ' + cls + '"><header><h2>' + label + '</h2><span class="pill">' + list.length + ' ' + L.players + '</span></header><div class="table-scroll"><table class="srv-table">' +
          '<thead><tr><th>' + L.player + '</th><th>' + L.kills + '</th><th>' + L.deaths + '</th><th>HS</th><th>' + L.damage + '</th><th>' + L.objectives + '</th><th>' + L.topWeapon + '</th><th>XP</th><th>' + L.rating + '</th></tr></thead><tbody>' +
          rows + '</tbody></table></div></div>';
      }
      var html = teams.map(function (t) { return table(L[t], t, m.players.filter(function (p) { return p.team === t; })); }).join('');
      var rest = (m.players || []).filter(function (p) { return teams.indexOf(p.team) < 0; });
      if (rest.length) html += table(L.noTeam, '', rest);
      q('[data-m-teams]').innerHTML = html;

      var foot = q('[data-m-foot]');
      foot.innerHTML = (m.version ? L.version + ' ' + esc(m.version) + ' · ' : '') + '<button type="button" class="pf-copy">' + L.matchCopy + '</button>' +
        (document.createElement('canvas').toBlob ? ' · <button type="button" class="pf-copy" data-m-share>' + L.shareCard + '</button>' : '');
      var shareBtn = foot.querySelector('[data-m-share]');
      if (shareBtn) shareBtn.addEventListener('click', function () {
        shareCard(m, title, art).then(function (blob) {
          var file = 'truecombat-match-' + id + '.png';
          try {
            if (navigator.canShare && window.File && navigator.canShare({ files: [new File([blob], file, { type: 'image/png' })] })) {
              return navigator.share({ files: [new File([blob], file, { type: 'image/png' })], title: title, url: location.href });
            }
          } catch (e) {}
          var a = document.createElement('a');
          a.href = URL.createObjectURL(blob); a.download = file;
          document.body.appendChild(a); a.click(); a.remove();
          setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
        }).then(function () { shareBtn.textContent = L.shareSaved; setTimeout(function () { shareBtn.textContent = L.shareCard; }, 1600); }, function () {});
      });
      foot.querySelector('.pf-copy').addEventListener('click', function (e) {
        var b = e.currentTarget;
        (navigator.clipboard ? navigator.clipboard.writeText(location.href) : Promise.reject()).then(function () {
          b.textContent = L.linkCopied; setTimeout(function () { b.textContent = L.matchCopy; }, 1600);
        }, function () {});
      });
      q('[data-m-body]').hidden = false;
    }, function () { missing(L.unknownMatch); });
  });

  /* ---------- media page: filter tabs and lightbox ---------- */
  $all('[data-gallery]').forEach(function (grid) {
    var shots = $all('.shot', grid);
    var count = document.querySelector('[data-media-count]');
    var filter = document.querySelector('[data-media-filter]');
    function visible() { return shots.filter(function (s) { return !s.hidden; }); }
    if (filter) $all('button[data-cat]', filter).forEach(function (b) {
      b.addEventListener('click', function () {
        $all('button[data-cat]', filter).forEach(function (o) { o.setAttribute('aria-pressed', String(o === b)); });
        var c = b.dataset.cat;
        shots.forEach(function (s) { s.hidden = !(c === 'all' || s.dataset.cat === c); });
        if (count) count.textContent = visible().length + ' ' + L.screenshots;
      });
    });
    var lb = document.querySelector('[data-lightbox]');
    if (!lb) return;
    var img = lb.querySelector('img'), cap = lb.querySelector('figcaption');
    var list = [], at = 0, opener = null;
    function open(i) {
      at = (i + list.length) % list.length;
      var s = list[at], im = s.querySelector('img');
      img.src = im.dataset.full || im.src; img.alt = im.alt;
      cap.textContent = s.querySelector('b').textContent + ' · ' + s.querySelector('figcaption span').textContent;
      lb.hidden = false;
      lb.querySelector('.lb-close').focus();
    }
    function close() { lb.hidden = true; img.removeAttribute('src'); if (opener) opener.focus(); }
    shots.forEach(function (s) {
      s.querySelector('button').addEventListener('click', function (e) { opener = e.currentTarget; list = visible(); open(list.indexOf(s)); });
    });
    lb.querySelector('.lb-close').addEventListener('click', close);
    lb.querySelector('.lb-prev').addEventListener('click', function () { open(at - 1); });
    lb.querySelector('.lb-next').addEventListener('click', function () { open(at + 1); });
    lb.addEventListener('click', function (e) { if (e.target === lb) close(); });
    document.addEventListener('keydown', function (e) {
      if (lb.hidden) return;
      if (e.key === 'Tab') {  /* keep focus inside the viewer while it is open */
        var f = $all('button', lb).filter(function (b) { return !b.hidden && b.offsetParent; }), i = f.indexOf(document.activeElement);
        if (f.length) { e.preventDefault(); f[(i + (e.shiftKey ? -1 : 1) + f.length) % f.length].focus(); }
      }
      if (e.key === 'Escape') close();
      if (e.key === 'ArrowLeft') open(at - 1);
      if (e.key === 'ArrowRight') open(at + 1);
    });
  });

  /* ---------- click-to-play YouTube (youtube-nocookie, loads only after a click) ---------- */
  $all('[data-yt]').forEach(function (box) {
    var btn = box.querySelector('button');
    if (!btn) return;
    btn.addEventListener('click', function () {
      var f = document.createElement('iframe');
      f.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(box.dataset.yt) + '?autoplay=1&rel=0&start=' + (parseInt(box.dataset.start, 10) || 0);
      f.title = box.dataset.title || 'YouTube video';
      f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
      f.allowFullscreen = true;
      box.innerHTML = ''; box.appendChild(f); box.classList.add('playing');
    });
  });

  /* ---------- trailer lightbox: [data-trailer-open="<video id>"] plays the video over the page (youtube-nocookie, loads on the click) ---------- */
  var tlb = null, tlbFrom = null;
  function trailerClose() { if (tlb && tlb.open) tlb.close(); }
  $all('[data-trailer-open]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      if (typeof HTMLDialogElement !== 'function' || e.ctrlKey || e.metaKey || e.shiftKey) return;  /* no dialog support: the link scrolls to the trailer section */
      e.preventDefault();
      if (!tlb) {
        tlb = document.createElement('dialog');
        tlb.className = 'trailer-lb';
        tlb.setAttribute('aria-label', L.play);
        tlb.innerHTML = '<div class="tl-bar"><span>TrueCombat: Platinum</span><button type="button" class="tl-close" aria-label="' + L.close + '">×</button></div><div class="tl-frame"></div>';
        document.body.appendChild(tlb);
        tlb.querySelector('.tl-close').addEventListener('click', trailerClose);
        tlb.addEventListener('click', function (ev) { if (ev.target === tlb) trailerClose(); });
        tlb.addEventListener('close', function () {
          tlb.querySelector('.tl-frame').innerHTML = '';  /* removing the player stops the sound */
          document.documentElement.style.overflow = '';
          if (tlbFrom) tlbFrom.focus();
        });
      }
      tlbFrom = a;
      var f = document.createElement('iframe');
      f.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(a.dataset.trailerOpen) + '?autoplay=1&rel=0&playsinline=1';
      f.title = L.play;
      f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
      f.allowFullscreen = true;
      tlb.querySelector('.tl-frame').appendChild(f);
      document.documentElement.style.overflow = 'hidden';
      tlb.showModal();
      tlb.querySelector('.tl-close').focus();
    });
  });

  /* ---------- filter chips (weapons page) ---------- */
  $all('[data-filter-group]').forEach(function (group) {
    var target = document.querySelector(group.dataset.filterGroup);
    $all('button[data-filter]', group).forEach(function (b) {
      b.addEventListener('click', function () {
        $all('button[data-filter]', group).forEach(function (o) { o.setAttribute('aria-pressed', String(o === b)); });
        var f = b.dataset.filter;
        $all('[data-team]', target).forEach(function (card) {
          card.hidden = !(f === 'all' || card.dataset.team === f || card.dataset.team === 'both');
        });
      });
    });
  });

  /* ---------- map layouts: bomb or flag objectives, location names, routes and the who-gets-there-first overlay ---------- */
  $all('[data-layout]').forEach(function (lo) {
    lo.addEventListener('click', function (e) {
      var m = e.target.closest('[data-lo-mode]'), c = e.target.closest('[data-lo-call]'), o = e.target.closest('[data-lo-opt]');
      if (o) {
        var opt = o.getAttribute('aria-pressed') !== 'true';
        o.setAttribute('aria-pressed', String(opt));
        lo.classList.toggle('opt-' + o.dataset.loOpt, opt);
      }
      if (m) {
        lo.dataset.mode = m.dataset.loMode;
        $all('[data-lo-mode]', lo).forEach(function (b) { b.setAttribute('aria-pressed', String(b === m)); });
      }
      if (c) {
        var on = c.getAttribute('aria-pressed') !== 'true';
        c.setAttribute('aria-pressed', String(on));
        lo.classList.toggle('no-call', !on);
      }
    });
  });

  /* ---------- server banners page: format and size switches, copy the embed code ---------- */
  $all('[data-bn]').forEach(function (bn) {
    bn.addEventListener('click', function (e) {
      var f = e.target.closest('[data-bn-fmt]'), z = e.target.closest('[data-bn-size]'), c = e.target.closest('.bn-copy');
      if (f || z) {
        var b = f || z, attr = f ? 'bnFmt' : 'bnSize';
        bn.dataset[f ? 'fmt' : 'size'] = b.dataset[attr];
        $all(f ? '[data-bn-fmt]' : '[data-bn-size]', bn).forEach(function (o) { o.setAttribute('aria-pressed', String(o === b)); });
      }
      if (c) {
        var pre = bn.querySelector('[data-fmt-for="' + bn.dataset.fmt + '"][data-size-for="' + bn.dataset.size + '"]');
        var label = c.textContent;
        (navigator.clipboard ? navigator.clipboard.writeText(pre.textContent) : Promise.reject()).then(function () {
          c.textContent = c.dataset.copied; setTimeout(function () { c.textContent = label; }, 1400);
        }, function () {
          var r = document.createRange(); r.selectNodeContents(pre); var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(r);
        });
      }
    });
  });

  /* ---------- devlog: before/after sliders, topic filter, copy link ---------- */
  $all('[data-compare]').forEach(function (cmp) {
    var r = cmp.querySelector('input[type=range]');
    if (r) r.addEventListener('input', function () { cmp.style.setProperty('--pos', r.value + '%'); });
  });
  // archive: the topic buttons and the search box work together
  $all('[data-post-filter]').forEach(function (bar) {
    var list = document.querySelector('[data-post-list]');
    if (!list) return;
    var input = bar.querySelector('[data-post-search]'), empty = document.querySelector('[data-post-empty]'), tag = '';
    function apply() {
      var words = input ? input.value.toLowerCase().split(/\s+/).filter(Boolean) : [], shown = 0;
      $all('.arc-card', list).forEach(function (c) {
        var q = c.dataset.q || '';
        var on = (!tag || c.dataset.tag === tag) && words.every(function (w) { return q.indexOf(w) !== -1; });
        c.hidden = !on;
        if (on) shown++;
      });
      if (empty) empty.hidden = shown > 0;
    }
    bar.hidden = false;
    bar.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-tag]');
      if (!b) return;
      tag = b.dataset.tag;
      $all('button[data-tag]', bar).forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
      apply();
    });
    if (input) input.addEventListener('input', apply);
  });

  // major updates rail: arrow buttons page through it, the track itself scrolls by touch, wheel or keyboard
  $all('[data-rail]').forEach(function (track) {
    var nav = track.parentNode.querySelector('[data-rail-nav]');
    if (!nav) return;
    var btns = $all('[data-rail-step]', nav);
    function sync() {
      var max = track.scrollWidth - track.clientWidth - 2;
      nav.hidden = max <= 0;
      btns[0].disabled = track.scrollLeft <= 2;
      btns[1].disabled = track.scrollLeft >= max;
    }
    btns.forEach(function (b) {
      b.addEventListener('click', function () { track.scrollBy({ left: +b.dataset.railStep * track.clientWidth * 0.85, behavior: 'smooth' }); });
    });
    track.addEventListener('scroll', sync, { passive: true });
    window.addEventListener('resize', sync);
    sync();
  });

  // post page: contents list open on wide screens, the current section marked, a reading bar under the nav
  (function () {
    var toc = document.querySelector('[data-toc]');
    if (toc) {
      var det = toc.querySelector('details');
      if (det && window.matchMedia && !window.matchMedia('(min-width: 1100px)').matches) det.open = false;
      var links = $all('a[href^="#"]', toc), heads = links.map(function (a) { return document.getElementById(a.getAttribute('href').slice(1)); });
      if ('IntersectionObserver' in window && heads.every(Boolean)) {
        var current = -1;
        var spy = new IntersectionObserver(function () {
          var i = -1;
          heads.forEach(function (h, n) { if (h.getBoundingClientRect().top < window.innerHeight * 0.3) i = n; });
          if (i === current) return;
          current = i;
          links.forEach(function (a, n) { if (n === i) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
          // keep the marked entry in view when the list scrolls (long posts on short screens)
          var on = links[i], box = on && on.closest('ol');
          if (on && box && box.scrollHeight > box.clientHeight) {
            if (on.offsetTop < box.scrollTop) box.scrollTop = on.offsetTop;
            else if (on.offsetTop + on.offsetHeight > box.scrollTop + box.clientHeight) box.scrollTop = on.offsetTop + on.offsetHeight - box.clientHeight;
          }
        }, { rootMargin: '0px 0px -70% 0px' });
        heads.forEach(function (h) { spy.observe(h); });
      }
    }
    var bar = document.querySelector('.read-bar i'), body = document.querySelector('.post .prose');
    if (bar && body) {
      var ticking = false;
      var draw = function () {
        ticking = false;
        var r = body.getBoundingClientRect(), span = r.height - window.innerHeight * 0.6;
        var f = span > 0 ? Math.min(1, Math.max(0, -r.top / span)) : 1;
        bar.style.transform = 'scaleX(' + f.toFixed(4) + ')';
      };
      window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(draw); } }, { passive: true });
      draw();
    }
  })();

  // post page: click a picture to see it full size
  (function () {
    var host = document.querySelector('.post-body[data-zoom]');
    if (!host || typeof HTMLDialogElement !== 'function') return;
    var dlg = document.createElement('dialog'), big = document.createElement('img'), cap = document.createElement('p'), x = document.createElement('button');
    dlg.className = 'zoom';
    x.type = 'button'; x.className = 'zoom-x'; x.setAttribute('aria-label', host.dataset.close); x.textContent = '×';
    dlg.appendChild(x); dlg.appendChild(big); dlg.appendChild(cap);
    document.body.appendChild(dlg);
    x.addEventListener('click', function () { dlg.close(); });
    dlg.addEventListener('click', function (e) { if (e.target === dlg || e.target === big) dlg.close(); });
    dlg.addEventListener('close', function () { big.removeAttribute('src'); });
    $all('.prose figure > img', host).forEach(function (img) {
      var fig = img.parentNode;
      fig.classList.add('zoomable');
      img.tabIndex = 0;
      img.setAttribute('role', 'button');
      img.setAttribute('aria-label', host.dataset.zoom + (img.alt ? ': ' + img.alt : ''));
      function open() {
        var c = fig.querySelector('figcaption');
        big.src = img.currentSrc || img.src;
        big.alt = img.alt;
        cap.textContent = c ? c.textContent : '';
        cap.hidden = !c;
        dlg.showModal();
      }
      img.addEventListener('click', open);
      img.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); } });
    });
  })();
  $all('[data-copy-link]').forEach(function (b) {
    b.addEventListener('click', function () {
      var label = b.textContent, link = location.href.split('#')[0];
      (navigator.clipboard ? navigator.clipboard.writeText(link) : Promise.reject()).then(function () {
        b.textContent = b.dataset.done; setTimeout(function () { b.textContent = label; }, 1600);
      }, function () {});
    });
  });

  /* ---------- devlog reads and ratings: anonymous, no cookies (see tcp_devlog.py) ---------- */
  (function () {
    if (!TCP_API) return;
    var base = TCP_API.replace(/\/$/, '') + '/devlog/';
    function send(path, obj) {
      // text/plain keeps this a simple request (no CORS preflight); the service reads it as JSON
      return fetch(base + path, { method: 'POST', body: JSON.stringify(obj), headers: { 'Content-Type': 'text/plain' }, keepalive: true, credentials: 'omit' })
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); });
    }
    function store(k, v) { try { if (v === undefined) return localStorage.getItem(k); localStorage.setItem(k, v); } catch (e) { return null; } }

    var post = document.querySelector('[data-post]');
    if (post) {
      // a read counts once the post has been on screen for 10 seconds; "read to the end" once the
      // reader reaches the end of the post after spending at least 40% of its read time on it
      var slug = post.dataset.post, shown = 0, last = document.hidden ? 0 : Date.now(), read = false, finished = false, atEnd = false;
      var need = Math.max(20000, (+post.dataset.min || 1) * 60000 * 0.4);
      var end = document.querySelector('.post-end');
      if (end && 'IntersectionObserver' in window) {
        new IntersectionObserver(function (es, io) { if (es.some(function (e) { return e.isIntersecting; })) { atEnd = true; io.disconnect(); } }).observe(end);
      }
      var tick = setInterval(function () {
        var now = Date.now();
        if (!document.hidden && last) shown += now - last;
        last = document.hidden ? 0 : now;
        if (!read && shown >= 10000) { read = true; send('read', { slug: slug }).catch(function () {}); }
        if (read && !finished && atEnd && shown >= need) { finished = true; send('done', { slug: slug }).catch(function () {}); }
        if (finished || (read && !end)) clearInterval(tick);
      }, 1000);
    }

    $all('[data-rate]').forEach(function (box) {
      var slug = box.dataset.rate, group = box.querySelector('.rate-stars'), note = box.querySelector('.rate-note');
      var btns = $all('button', group), key = 'tcp-rate-' + slug;
      function paint(n) { btns.forEach(function (b, i) { b.classList.toggle('on', i < n); b.setAttribute('aria-checked', String(i + 1 === n)); b.tabIndex = (n ? i + 1 === n : i === 0) ? 0 : -1; }); }
      var mine = store(key) || '';
      var m = /^(\d{4}-\d\d-\d\d):([1-5])$/.exec(mine);
      paint(m ? +m[2] : 0);
      function vote(n) {
        group.setAttribute('aria-busy', 'true');
        send('rate', { slug: slug, stars: n }).then(function () {
          paint(n);
          store(key, new Date().toISOString().slice(0, 10) + ':' + n);
          note.textContent = box.dataset.thanks;
        }, function () { note.textContent = box.dataset.fail; }).then(function () { group.removeAttribute('aria-busy'); });
      }
      group.addEventListener('click', function (e) { var b = e.target.closest('button[data-stars]'); if (b) vote(+b.dataset.stars); });
      group.addEventListener('keydown', function (e) {
        var i = btns.indexOf(document.activeElement); if (i < 0) return;
        var j = e.key === 'ArrowRight' || e.key === 'ArrowUp' ? Math.min(4, i + 1) : e.key === 'ArrowLeft' || e.key === 'ArrowDown' ? Math.max(0, i - 1) : -1;
        if (j < 0) return;
        e.preventDefault(); btns[j].focus();
      });
    });

    var slots = $all('[data-post-stat]'), boxes = $all('[data-rate]');
    if (!slots.length && !boxes.length) return;
    fetch(base + 'public.json', { credentials: 'omit' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (d) {
      boxes.forEach(function (box) { box.hidden = false; });  // only offer ratings when the service is up
      var posts = d.posts || {}, best = null;
      // the best-rated post (5+ ratings, 4.0 or higher) gets a "Top rated" mark
      Object.keys(posts).forEach(function (k) { var p = posts[k]; if (p.rating >= 4 && (!best || p.rating > posts[best].rating || (p.rating === posts[best].rating && p.ratings > posts[best].ratings))) best = k; });
      var fmt = function (n) { return Number(n).toLocaleString({ nl: 'nl-BE', de: 'de-DE', fr: 'fr-FR', pl: 'pl-PL' }[lang] || 'en-GB'); };
      function rated(p) { return esc(L.ratingOf).replace('{avg}', '<b>★ ' + esc(p.rating.toFixed(1)) + '</b>').replace('{n}', esc(fmt(p.ratings))); }
      boxes.forEach(function (box) {
        var p = posts[box.dataset.rate], sum = box.querySelector('.rate-sum');
        if (!sum || !p || !p.rating) return;
        sum.innerHTML = rated(p); sum.hidden = false;
      });
      slots.forEach(function (el) {
        var p = posts[el.dataset.postStat]; if (!p) return;
        var bits = [];
        // the average and how many people rated it ("★ 4.3 from 12 ratings")
        if (p.rating) bits.push(rated(p));
        if (p.reads) bits.push(esc(p.reads === 1 ? L.read1 : L.reads.replace('{n}', fmt(p.reads))));
        if (!bits.length) return;
        el.innerHTML = (el.dataset.postStat === best ? '<span class="top">' + esc(L.topRated) + '</span>' : '') + bits.join(' · ');
        if (p.rating) el.title = L.ratingOf.replace('{avg}', p.rating.toFixed(1)).replace('{n}', fmt(p.ratings));
        el.hidden = false;
      });
    }).catch(function () {});
  })();

  /* ---------- devlog comments: [data-cmt] on post pages, [data-post-cmts] counts on cards ----------
     Served by the account service (tools/accounts/tcp_comments.py) under /api/account/comments, same origin,
     signed in with the account cookie. The section stays hidden until the service answers. Comment text is
     only ever put on the page escaped, as plain text. */
  (function () {
    var fmt = function (n) { return Number(n).toLocaleString({ nl: 'nl-BE', de: 'de-DE', fr: 'fr-FR', pl: 'pl-PL' }[lang] || 'en-GB'); };
    var BUBBLE = '<svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M4 4h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H9l-5 4v-4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Z"/></svg>';
    var cslots = $all('[data-post-cmts]');
    if (cslots.length) {
      fetch(ACCT + '/comments/counts.json', { credentials: 'omit' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (d) {
        cslots.forEach(function (el) {
          var n = +d[el.dataset.postCmts] || 0; if (!n) return;
          el.innerHTML = BUBBLE + esc(fmt(n));
          el.title = n === 1 ? L.cmCount1 : L.cmCount.replace('{n}', fmt(n));
          el.hidden = false;
        });
      }).catch(function () {});
    }

    var root = document.querySelector('[data-cmt]');
    if (!root) return;
    var slug = root.dataset.cmt, sort = 'new', data = null, PAGE = 20, shown = PAGE, MAX = 1000, openReply = null, first = true, topKey = '';
    var HEART = '<svg width="13" height="13" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 21s-7.5-4.6-9.6-9.2C.9 8.4 3 4.5 6.8 4.5c2.1 0 3.6 1.1 5.2 3 1.6-1.9 3.1-3 5.2-3 3.8 0 5.9 3.9 4.4 7.3C19.5 16.4 12 21 12 21Z"/></svg>';
    var DISCORD = '<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M19.6 5.3A17 17 0 0 0 15.4 4l-.5 1.1a15.7 15.7 0 0 0-5.8 0L8.6 4a17 17 0 0 0-4.2 1.3C1.7 9.3 1 13.2 1.3 17a17 17 0 0 0 5.2 2.6l1.1-1.8a11 11 0 0 1-1.7-.8l.4-.3a12.2 12.2 0 0 0 10.4 0l.4.3a11 11 0 0 1-1.7.8l1.1 1.8a17 17 0 0 0 5.2-2.6c.4-4.4-.7-8.3-2.1-11.7ZM8.7 14.7c-1 0-1.9-1-1.9-2.1s.8-2.1 1.9-2.1 1.9 1 1.9 2.1-.8 2.1-1.9 2.1Zm6.6 0c-1 0-1.9-1-1.9-2.1s.8-2.1 1.9-2.1 1.9 1 1.9 2.1-.8 2.1-1.9 2.1Z"/></svg>';
    var CLEAN = TICK.split(esc(L.verified)).join(esc(L.badgeClean));
    var COLS = ['#7a3b3b', '#3b5a7a', '#5a3b7a', '#3b7a5c', '#7a663b', '#3b6f7a', '#6e3b5f', '#4d6a3b'];

    root.innerHTML = '<div class="cmt-head"></div><div data-cmt-top></div><p class="cmt-err" data-cmt-status role="status" hidden></p><div data-cmt-list></div>';
    var headEl = root.querySelector('.cmt-head'), topEl = root.querySelector('[data-cmt-top]'), listEl = root.querySelector('[data-cmt-list]'), statusEl = root.querySelector('[data-cmt-status]');

    function say(text, bad) { statusEl.textContent = text || ''; statusEl.hidden = !text; statusEl.style.color = bad ? '' : 'var(--muted)'; }
    function errText(x) { return lang === 'en' && x && x.status && x.message ? x.message : (x && L['cmErr' + x.status]) || L.cmErr; }
    function send(path, body) {
      return acctFetch('/comments/' + path, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF': (data && data.viewer.csrf) || '' }, body: JSON.stringify(body) });
    }
    function colour(name) { var h = 0; for (var i = 0; i < name.length; i++) h = (h * 31 + name.charCodeAt(i)) | 0; return COLS[Math.abs(h) % COLS.length]; }
    function avatar(name, team, sm) {
      if (team) return '<span class="av crest' + (sm ? ' sm' : '') + '" aria-hidden="true"></span>';
      return '<span class="av' + (sm ? ' sm' : '') + '" style="background:' + colour(name) + '" aria-hidden="true">' + esc(Array.from(name)[0] || '?') + '</span>';
    }
    function when(unix) { var iso = new Date(unix * 1000).toISOString(); return '<time datetime="' + iso + '" title="' + esc(fmtDate(iso)) + '">' + esc(ago(iso)) + '</time>'; }
    function signedIn() { var v = data.viewer; return v.signedIn && !v.needsSignup; }
    function counter(form) {
      var t = form.querySelector('textarea'), n = Array.from(t.value).length, c = form.querySelector('.count'), b = form.querySelector('[type=submit]');
      if (c) { c.textContent = fmt(n) + ' / ' + fmt(MAX); c.classList.toggle('over', n > MAX); }
      if (b) b.disabled = t.value.trim().length < 2 || n > MAX;
    }
    function composer(cls, attr, ph, btn, cancel, hint) {
      return '<form class="' + cls + '" ' + attr + '>' +
        '<textarea name="text" rows="4" maxlength="' + MAX + '" placeholder="' + esc(ph) + '" aria-label="' + esc(ph) + '"></textarea>' +
        '<div class="cmt-row"><span class="cmt-hint">' + hint + '</span><span class="cmt-send"><span class="count" aria-hidden="true">0 / ' + fmt(MAX) + '</span>' +
        (cancel ? '<button type="button" class="btn btn-sm btn-ghost" data-act="cancel">' + esc(L.cmCancel) + '</button>' : '') +
        '<button type="submit" class="btn btn-sm btn-post" disabled>' + esc(btn) + '</button></span></div>' +
        '<p class="cmt-err" role="alert" hidden></p></form>';
    }

    function renderHead() {
      var d = data;
      headEl.innerHTML = '<h2 id="cmt-h">' + esc(L.cmTitle) + (d.count ? ' <span class="n">' + esc(fmt(d.count)) + '</span>' : '') + '</h2>' +
        (d.comments.length > 1 ? '<div class="cmt-sort" role="group" aria-label="' + esc(L.cmSort) + '">' + ['new', 'old', 'top'].map(function (k) {
          return '<button type="button" data-cmt-sort="' + k + '" aria-pressed="' + (sort === k) + '">' + esc(L['cm_' + k]) + '</button>';
        }).join('') + '</div>' : '');
    }
    function renderTop() {
      var d = data, v = d.viewer, html = '', key;
      var here = encodeURIComponent(location.pathname.replace(/\.html$/, ''));
      if (!v.signedIn) {
        key = 'out';
        html = '<div class="cmt-gate"><div><h3>' + esc(L.cmGateH) + '</h3><p>' + esc(L.cmGateP) + '</p></div>' +
          '<a class="btn btn-play" href="' + ACCT + '/login?next=' + here + '">' + DISCORD + '<span class="stack"><span class="big">' + esc(L.cmSignin) +
          '</span><span class="small">' + esc(L.cmSigninSub) + '</span></span></a></div>';
      } else if (v.needsSignup) {
        key = 'signup';
        html = '<div class="cmt-gate"><div><h3>' + esc(L.cmSignupH) + '</h3><p>' + esc(L.cmSignupP) + '</p></div>' +
          '<a class="btn btn-play" href="account?next=' + here + '"><span class="stack"><span class="big">' + esc(L.cmSignup) + '</span></span></a></div>';
      } else if (v.banned) {
        key = 'banned'; html = '<p class="cmt-note">' + esc(L.cmBanned) + '</p>';
      } else if (!d.open) {
        key = 'closed'; html = '<p class="cmt-note">' + esc(L.cmClosed) + '</p>';
      } else if (v.pausedUntil) {
        key = 'paused' + v.pausedUntil;
        html = '<p class="cmt-note">' + esc(v.pausedUntil === -1 ? L.cmPausedForever : L.cmPaused.replace('{d}', fmtDate(new Date(v.pausedUntil * 1000).toISOString()))) + '</p>';
      } else {
        key = 'post' + v.name + v.firstHeld;
        html = '<div class="cmt-compose">' + avatar(v.name, v.team) + '<div class="box"><span class="as">' + esc(L.cmAs).replace('{name}', '<b>' + esc(v.name) + '</b>') + '</span>' +
          composer('cmt-reply', 'data-cmt-form', L.cmPh, L.cmPost, false, esc(v.firstHeld ? L.cmFirst : L.cmHint)) + '</div></div>';
      }
      html += '<details class="cmt-rules"><summary>' + esc(L.cmRules) + '</summary><ul>' + L.cmRuleList.map(function (r) { return '<li>' + esc(r) + '</li>'; }).join('') + '</ul></details>';
      if (key === topKey) return;          // keep a half-written comment when the list reloads
      topKey = key;
      topEl.innerHTML = html;
    }
    function item(c, reply, thread) {
      var v = data.viewer, me = signedIn(), kids = c.replies || [];
      var sub = kids.length ? '<ol class="cmt-replies">' + kids.map(function (k) { return item(k, true, c.id); }).join('') + '</ol>' : '';
      if (!reply && openReply === c.id) sub += composer('cmt-reply', 'data-cmt-reply="' + c.id + '"', L.cmReplyPh, L.cmReplyBtn, true, '');
      if (c.gone) {
        return '<li class="cmt-item"><span class="av none" aria-hidden="true">–</span><div class="main"><p class="cmt-gone">' + esc(L['cm_' + c.gone] || L.cm_hidden) + '</p>' + sub + '</div></li>';
      }
      var cls = 'cmt-item' + (c.pinned && !reply ? ' cmt-pinned' : '') + (reply && c.team ? ' team-reply' : '');
      var name = c.profile ? '<a class="name" href="' + esc(profileUrl(c.name)) + '">' + esc(c.name) + '</a>' : '<span class="name">' + esc(c.name) + '</span>';
      var meta = name + (c.clean ? CLEAN : '') + (c.team ? '<span class="cmt-flag staff">Team Terminus</span>' : '') +
        (c.pinned ? '<span class="cmt-flag pin">' + esc(L.cmPinned) + '</span>' : '') + (c.mine ? '<span class="cmt-flag you">' + esc(L.cmYou) + '</span>' : '') +
        (c.held ? '<span class="cmt-flag wait">' + esc(L.cmWait) + '</span>' : '') + '<span>' + when(c.at) + (c.edited ? ' · ' + esc(L.cmEdited) : '') + '</span>';
      var acts = [];
      if (!c.held) {
        var canLike = me && !c.mine && !v.banned;
        acts.push('<button type="button" class="like' + (c.liked ? ' on' : '') + '" data-act="like" aria-pressed="' + !!c.liked + '" aria-label="' + esc(L.cmLike) + (c.likes ? ' (' + c.likes + ')' : '') + '"' +
          (canLike ? '' : ' disabled') + '>' + HEART + (c.likes ? esc(fmt(c.likes)) : '') + '</button>');
        if (v.canPost) acts.push('<button type="button" data-act="reply" data-thread="' + (thread || c.id) + '">' + esc(L.cmReply) + '</button>');
      }
      if (c.mine && c.editable && v.canPost) acts.push('<button type="button" data-act="edit">' + esc(L.cmEdit) + '</button>');
      if (c.mine) acts.push('<button type="button" data-act="delete">' + esc(L.cmDelete) + '</button>');
      if (me && !c.mine && !c.held && !v.banned) acts.push('<span class="cmt-menu"><button type="button" data-act="report" aria-expanded="false">' + esc(L.cmReport) + '</button></span>');
      return '<li class="' + cls + '" data-id="' + c.id + '">' + avatar(c.name, c.team, reply) + '<div class="main"><div class="cmt-meta">' + meta + '</div>' +
        '<p class="cmt-body">' + esc(c.text) + '</p>' + (c.held ? '<p class="cmt-held">' + esc(L.cmHeld) + '</p>' : '') +
        '<div class="cmt-actions">' + acts.join('') + '</div>' + sub + '</div></li>';
    }
    function renderList() {
      var all = data.comments, rest = all.length - shown;
      listEl.innerHTML = all.length ? '<ol class="cmt-list">' + all.slice(0, shown).map(function (c) { return item(c, false, null); }).join('') + '</ol>' +
        (rest > 0 ? '<div class="cmt-more"><button type="button" class="btn btn-ghost" data-act="more">' + esc(rest === 1 ? L.cmMore1 : L.cmMore.replace('{n}', fmt(Math.min(rest, PAGE)))) + '</button></div>' : '')
        : '<p class="cmt-empty">' + esc(L.cmEmpty) + '</p>';
      var rf = listEl.querySelector('[data-cmt-reply] textarea');
      if (rf) rf.focus();
    }
    function load() {
      return acctFetch('/comments?post=' + encodeURIComponent(slug) + '&sort=' + sort).then(function (d) {
        if (!d || !d.viewer || !d.comments) throw new Error('bad answer');
        data = d; root.hidden = false;
        renderHead(); renderTop(); renderList();
        if (first && location.hash === '#comments') root.scrollIntoView();
        first = false;
      }, function () { if (!data) root.hidden = true; });
    }
    function find(id) {
      var hit = null;
      data.comments.forEach(function (c) { if (c.id === id) hit = c; (c.replies || []).forEach(function (k) { if (k.id === id) hit = k; }); });
      return hit;
    }
    function closePops() { $all('.cmt-pop', root).forEach(function (p) { var b = p.parentNode.querySelector('[data-act=report]'); if (b) b.setAttribute('aria-expanded', 'false'); p.remove(); }); }

    root.addEventListener('input', function (e) { var f = e.target.closest('form'); if (f && e.target.tagName === 'TEXTAREA') counter(f); });
    root.addEventListener('submit', function (e) {
      var f = e.target; e.preventDefault();
      var t = f.querySelector('textarea'), b = f.querySelector('[type=submit]'), er = f.querySelector('.cmt-err');
      var body, path;
      if (f.hasAttribute('data-cmt-form')) { path = 'post'; body = { post: slug, text: t.value }; }
      else if (f.hasAttribute('data-cmt-reply')) { path = 'post'; body = { post: slug, text: t.value, parent: +f.dataset.cmtReply }; }
      else if (f.hasAttribute('data-cmt-edit')) { path = 'edit'; body = { id: +f.dataset.cmtEdit, text: t.value }; }
      else return;
      b.disabled = true; er.hidden = true; say('');
      send(path, body).then(function (r) {
        if (path === 'post') { t.value = ''; counter(f); if (body.parent) openReply = null; }
        if (r && r.held) say(L.cmThanksHeld);
        if (path === 'post' && !body.parent && sort !== 'new') { sort = 'new'; }
        return load();
      }, function (x) { er.textContent = errText(x); er.hidden = false; b.disabled = false; });
    });
    root.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && root.querySelector('.cmt-pop')) { var b = root.querySelector('.cmt-pop').parentNode.querySelector('button'); closePops(); b.focus(); }
      if (e.key === 'Enter' && (e.ctrlKey || e.metaKey) && e.target.tagName === 'TEXTAREA') { var f = e.target.closest('form'), s = f && f.querySelector('[type=submit]'); if (s && !s.disabled) f.requestSubmit ? f.requestSubmit() : s.click(); }
    });
    document.addEventListener('click', function (e) { if (!e.target.closest('.cmt-menu')) closePops(); });
    root.addEventListener('click', function (e) {
      var s = e.target.closest('[data-cmt-sort]');
      if (s) { if (s.dataset.cmtSort !== sort) { sort = s.dataset.cmtSort; shown = PAGE; load(); } return; }
      var b = e.target.closest('[data-act]'); if (!b || b.disabled) return;
      var act = b.dataset.act, li = b.closest('.cmt-item'), id = li ? +li.dataset.id : 0, c = id ? find(id) : null;
      if (act === 'more') { shown += PAGE; renderList(); return; }
      if (act === 'cancel') {
        var f = b.closest('form');
        if (f.hasAttribute('data-cmt-reply')) { openReply = null; renderList(); } else renderList();
        return;
      }
      if (act === 'reply') { openReply = +b.dataset.thread; renderList(); return; }
      if (act === 'edit' && c) {
        var body = li.querySelector('.cmt-body');
        if (li.querySelector('[data-cmt-edit]')) return;
        body.insertAdjacentHTML('afterend', composer('cmt-reply', 'data-cmt-edit="' + id + '"', L.cmPh, L.cmSave, true, ''));
        body.hidden = true;
        var ef = li.querySelector('[data-cmt-edit]'), ta = ef.querySelector('textarea');
        ta.value = c.text; counter(ef); ta.focus();
        return;
      }
      if (act === 'delete') {
        if (!b.classList.contains('sure')) {
          b.classList.add('sure'); b.textContent = L.cmSure;
          setTimeout(function () { if (b.isConnected) { b.classList.remove('sure'); b.textContent = L.cmDelete; } }, 4000);
          return;
        }
        b.disabled = true;
        send('delete', { id: id }).then(load, function (x) { b.disabled = false; say(errText(x), true); });
        return;
      }
      if (act === 'like' && c) {
        var on = !c.liked;
        b.disabled = true;
        send('like', { id: id, on: on }).then(function (r) { c.liked = r.liked; c.likes = r.likes; renderList(); }, function (x) { b.disabled = false; say(errText(x), true); });
        return;
      }
      if (act === 'report') {
        var open = b.getAttribute('aria-expanded') === 'true';
        closePops();
        if (open) return;
        b.setAttribute('aria-expanded', 'true');
        var nm = 'cmt-why-' + id;
        b.insertAdjacentHTML('afterend', '<fieldset class="cmt-pop"><legend>' + esc(L.cmReportH) + '</legend>' +
          ['spam', 'abuse', 'cheats', 'other'].map(function (k, i) { return '<label><input type="radio" name="' + nm + '" value="' + k + '"' + (i ? '' : ' checked') + '> ' + esc(L['cm_' + k]) + '</label>'; }).join('') +
          '<div class="acts"><button type="button" class="btn btn-sm" data-act="pop-cancel">' + esc(L.cmCancel) + '</button><button type="button" class="btn btn-sm btn-post" data-act="pop-send">' + esc(L.cmSend) + '</button></div></fieldset>');
        b.parentNode.querySelector('input').focus();
        return;
      }
      if (act === 'pop-cancel') { var rb = b.closest('.cmt-menu').querySelector('[data-act=report]'); closePops(); rb.focus(); return; }
      if (act === 'pop-send') {
        var menu = b.closest('.cmt-menu'), pick = menu.querySelector('input:checked'), rep = menu.querySelector('[data-act=report]');
        b.disabled = true;
        send('report', { id: id, reason: pick ? pick.value : 'other' }).then(function () {
          closePops(); rep.textContent = L.cmReported; rep.disabled = true;
        }, function (x) { closePops(); say(errText(x), true); });
      }
    });
    load();
  })();

  /* ---------- scroll reveal (progressive: without IntersectionObserver everything is simply shown) ---------- */
  (function () {
    if (!('IntersectionObserver' in window)) return;
    if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    var els = $all('.band .section-head, .feature, .map-card, .trio figure, .clan, .member, .tip, .release, .weapon, .post-card');
    if (!els.length) return;
    var vh = window.innerHeight || 800;
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        /* reveal on entry, and also anything already scrolled past (fast scrolls, anchor jumps) */
        if (!en.isIntersecting && en.boundingClientRect.top > 0) return;
        var el = en.target, sib = el.parentNode ? Array.prototype.indexOf.call(el.parentNode.children, el) : 0;
        el.style.transitionDelay = Math.min(sib, 5) * 60 + 'ms';
        el.classList.add('in'); io.unobserve(el);
      });
    }, { rootMargin: '0px 0px -8% 0px' });
    els.forEach(function (el) {
      if (el.getBoundingClientRect().top < vh) return; /* already on screen: never hide it */
      el.classList.add('rv'); io.observe(el);
    });
    document.documentElement.classList.add('js-reveal');
  })();

  /* ---------- site search (Ctrl+K, / or the magnifier in the top bar) ----------
     The index (js/search-<lang>.json, written by tools/website/build.py) is only fetched the first time search opens. */
  (function () {
    var T = L.search ? L.search : lang === 'nl'
      ? { ph: 'Zoek maps, wapens, gidsen en posts', none: 'Niets gevonden voor', hint: '↑ ↓ kiezen · Enter openen · Esc sluiten', label: 'Zoeken op de site', quick: 'Snel naar', fail: 'Zoeken is nu niet beschikbaar.' }
      : { ph: 'Search maps, weapons, guides and posts', none: 'Nothing found for', hint: '↑ ↓ to move · Enter to open · Esc to close', label: 'Search the site', quick: 'Jump to', fail: 'Search is unavailable right now.' };
    var script = document.querySelector('script[src*="js/site.js"]');
    if (!script || !window.HTMLDialogElement) { $all('[data-search-open]').forEach(function (b) { b.hidden = true; }); return; }
    var jsBase = new URL('.', script.src), root = new URL(lang === 'en' ? '../' : '../' + lang + '/', jsBase);
    var QUICK = ['download', 'servers', 'guide', 'maps', 'weapons', 'faq'];
    var dlg, input, list, rows = null, shown = [], sel = 0;

    function norm(t) { return (t || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); }
    function find(q) {
      var words = norm(q).split(/\s+/).filter(Boolean);
      if (!words.length) return QUICK.map(function (u) { return rows.filter(function (r) { return r.u === u; })[0]; }).filter(Boolean);
      var out = [];
      rows.forEach(function (r, i) {
        var score = 0;
        for (var w = 0; w < words.length; w++) {
          var x = words[w], at = r.nt.indexOf(x), s = 0;
          if (at === 0) s = 100; else if (at > 0 && /[^a-z0-9]/.test(r.nt.charAt(at - 1))) s = 70; else if (at > 0) s = 45;
          else if (r.nk.indexOf(x) === 0) s = 25; else if (r.nd.indexOf(x) >= 0) s = 12;
          if (!s) return;
          score += s;
        }
        if (r.nt === words.join(' ')) score += 60;
        out.push({ r: r, s: score - i / 1000 });
      });
      out.sort(function (a, b) { return b.s - a.s; });
      return out.slice(0, 8).map(function (o) { return o.r; });
    }
    function draw() {
      var q = input.value.trim();
      if (!rows) { list.innerHTML = ''; return; }
      shown = find(q); sel = 0;
      if (!shown.length) { list.innerHTML = '<li class="sr-empty">' + esc(T.none) + ' “' + esc(q) + '”</li>'; return; }
      list.innerHTML = (q ? '' : '<li class="sr-head">' + esc(T.quick) + '</li>') + shown.map(function (r, i) {
        return '<li role="option" id="sr-' + i + '" aria-selected="' + (i === 0) + '"><a href="' + esc(new URL(r.u, root).href) + '" tabindex="-1"><span class="sr-k">' + esc(r.k) + '</span><span class="sr-t">' + esc(r.t) + '</span>' + (r.d ? '<span class="sr-d">' + esc(r.d) + '</span>' : '') + '</a></li>';
      }).join('');
      input.setAttribute('aria-activedescendant', 'sr-0');
    }
    function move(d) {
      if (!shown.length) return;
      sel = (sel + d + shown.length) % shown.length;
      $all('[role=option]', list).forEach(function (li, i) { li.setAttribute('aria-selected', i === sel); if (i === sel) li.scrollIntoView({ block: 'nearest' }); });
      input.setAttribute('aria-activedescendant', 'sr-' + sel);
    }
    function build() {
      dlg = document.createElement('dialog');
      dlg.className = 'search';
      dlg.setAttribute('aria-label', T.label);
      dlg.innerHTML = '<form method="dialog" class="sr-box"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.6-3.6"/></svg>' +
        '<input type="search" autocomplete="off" spellcheck="false" enterkeyhint="go" role="combobox" aria-expanded="true" aria-controls="sr-list" aria-label="' + esc(T.label) + '" placeholder="' + esc(T.ph) + '"><kbd>Esc</kbd></form>' +
        '<ul id="sr-list" role="listbox" aria-label="' + esc(T.label) + '"></ul><p class="sr-hint">' + esc(T.hint) + '</p>';
      document.body.appendChild(dlg);
      input = dlg.querySelector('input'); list = dlg.querySelector('ul');
      input.addEventListener('input', draw);
      input.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowDown') { e.preventDefault(); move(1); }
        else if (e.key === 'ArrowUp') { e.preventDefault(); move(-1); }
        else if (e.key === 'Escape') { e.preventDefault(); dlg.close(); }  /* a search field would only clear itself first */
        else if (e.key === 'Enter') { e.preventDefault(); var a = list.querySelector('[aria-selected=true] a'); if (a) { dlg.close(); location.href = a.href; } }
      });
      dlg.addEventListener('click', function (e) { if (e.target === dlg || e.target.closest('a')) dlg.close(); });
      dlg.querySelector('kbd').addEventListener('click', function () { dlg.close(); });
    }
    function open() {
      if (!dlg) build();
      if (dlg.open) return;
      if (window.tcpNavClose) window.tcpNavClose();
      input.value = ''; dlg.showModal(); input.focus();
      if (rows) { draw(); return; }
      fetch(new URL('search-' + lang + '.json', jsBase), { credentials: 'omit' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (d) {
        rows = d.map(function (r) { r.nt = norm(r.t); r.nd = norm(r.d); r.nk = norm(r.k); return r; });
        draw();
      }).catch(function () { list.innerHTML = '<li class="sr-empty">' + esc(T.fail) + '</li>'; });
    }
    $all('[data-search-open]').forEach(function (b) { b.addEventListener('click', open); });
    document.addEventListener('keydown', function (e) {
      var typing = /^(INPUT|TEXTAREA|SELECT)$/.test((e.target.tagName || '')) || e.target.isContentEditable;
      if ((e.key === 'k' || e.key === 'K') && (e.ctrlKey || e.metaKey) && !e.altKey) { e.preventDefault(); open(); }
      else if (e.key === '/' && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); open(); }
    });
  })();

  /* ---------- back to top, and the section rail on the home page ---------- */
  (function () {
    var label = L.top || (lang === 'nl' ? 'Terug naar boven' : 'Back to top');
    var top = document.createElement('button');
    top.type = 'button'; top.className = 'to-top'; top.setAttribute('aria-label', label); top.title = label; top.hidden = true;
    top.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 14l6-6 6 6"/></svg>';
    top.addEventListener('click', function () {
      var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      window.scrollTo({ top: 0, behavior: calm ? 'auto' : 'smooth' });
    });
    document.body.appendChild(top);
    var ticking = false;
    function check() { ticking = false; top.hidden = window.scrollY < 1400; }
    window.addEventListener('scroll', function () { if (!ticking) { ticking = true; requestAnimationFrame(check); } }, { passive: true });
    check();

    /* the home page is long: a rail of section markers shows where you are and jumps between sections */
    var hero = document.querySelector('.hero');
    if (!hero || !('IntersectionObserver' in window)) return;
    var secs = $all('main > section[id]').filter(function (s) { return s.querySelector('.eyebrow') && s.querySelector('h2'); });
    if (secs.length < 4) return;
    var rail = document.createElement('nav');
    rail.className = 'rail'; rail.setAttribute('aria-label', L.onPage || (lang === 'nl' ? 'Op deze pagina' : 'On this page'));
    rail.innerHTML = secs.map(function (s) { return '<a href="#' + esc(s.id) + '"><span>' + esc(s.querySelector('.eyebrow').textContent.trim()) + '</span></a>'; }).join('');
    document.body.appendChild(rail);
    var links = $all('a', rail);
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (!en.isIntersecting) return;
        var i = secs.indexOf(en.target);
        links.forEach(function (a, j) { if (j === i) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
      });
    }, { rootMargin: '-45% 0px -50% 0px' });
    secs.forEach(function (s) { io.observe(s); });
    new IntersectionObserver(function (e) { rail.classList.toggle('on', !e[0].isIntersecting); }).observe(hero);
  })();

  /* ---------- cards catch the light under the cursor (mouse only) ---------- */
  (function () {
    if (!window.matchMedia || !window.matchMedia('(hover: hover) and (pointer: fine)').matches) return;
    var cards = $all('.feature, .wcard, .reqs, .post-card, .member, .steps-flow li, .faq > div');
    cards.forEach(function (el) {
      if (getComputedStyle(el, '::after').content !== 'none') return;  /* keep cards that already use ::after */
      el.classList.add('lit');
      el.addEventListener('pointermove', function (e) {
        var r = el.getBoundingClientRect();
        el.style.setProperty('--mx', (e.clientX - r.left) + 'px');
        el.style.setProperty('--my', (e.clientY - r.top) + 'px');
      });
    });
  })();

  /* ---------- cinematic layer: hero depth and compass, count-up numbers, ghost lettering, map theatre, tilt ---------- */
  (function () {
    var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var mouse = window.matchMedia && window.matchMedia('(hover: hover) and (pointer: fine)').matches;
    var hasIO = 'IntersectionObserver' in window;

    /* hero: the backdrop, fog and copy shift a few pixels against the cursor, and the compass tape turns with it */
    var hero = document.querySelector('.hero'), tape = document.getElementById('tape');
    var heroSlides = hero && hero.querySelector('.slides'), heroWrap = hero && hero.querySelector('.wrap');
    if (hero) {
      if (tape) {
        var marks = ['N', '15', '30', 'NE', '60', '75', 'E', '105', '120', 'SE', '150', '165', 'S', '195', '210', 'SW', '240', '255', 'W', '285', '300', 'NW', '330', '345'], html = '';
        for (var r = 0; r < 3; r++) marks.forEach(function (m) { html += '<span' + (/^[NESW]+$/.test(m) ? ' class="c"' : '') + '>' + m + '</span>'; });
        tape.innerHTML = html;
      }
      var tx = 0, ty = 0, cx = 0, cy = 0, heading = 0, seen = true, raf = 0, last = 0, lastPx = '', lastPy = '', LOOP = 24 * 60;
      function frame(now) {
        raf = 0;
        var dt = Math.min(50, now - (last || now)); last = now;
        cx += (tx - cx) * 0.06; cy += (ty - cy) * 0.06;
        heading = (heading + dt * 0.006 + cx * dt * 0.05 + LOOP) % LOOP;   /* a slow turn, faster when the cursor leans */
        /* written only when the value moves, so a resting cursor costs no style work */
        var px = cx.toFixed(3), py = cy.toFixed(3);
        if (px !== lastPx || py !== lastPy) {
          lastPx = px; lastPy = py;
          if (heroSlides) heroSlides.style.transform = 'translate3d(' + (cx * -16).toFixed(2) + 'px,' + (cy * -12).toFixed(2) + 'px,0)';
          if (heroWrap) heroWrap.style.transform = 'translate3d(' + (cx * 6).toFixed(2) + 'px,' + (cy * 4).toFixed(2) + 'px,0)';
        }
        if (tape) tape.style.transform = 'translate3d(' + (-(LOOP + heading)).toFixed(1) + 'px,0,0)';
        if (seen && !document.hidden) raf = requestAnimationFrame(frame);
      }
      function kick() { if (!raf && seen && !calm) { last = 0; raf = requestAnimationFrame(frame); } }
      if (tape) tape.style.transform = 'translate3d(' + (-LOOP) + 'px,0,0)';
      if (!calm) {
        if (mouse) hero.addEventListener('pointermove', function (e) {
          var b = hero.getBoundingClientRect();
          tx = ((e.clientX - b.left) / b.width - 0.5) * 2; ty = ((e.clientY - b.top) / b.height - 0.5) * 2;
        });
        hero.addEventListener('pointerleave', function () { tx = 0; ty = 0; });
        if (hasIO) new IntersectionObserver(function (e) { seen = e[0].isIntersecting; hero.classList.toggle('offscreen', !seen); kick(); }).observe(hero);
        document.addEventListener('visibilitychange', kick);
        kick();
      }
    }

    /* numbers count up the first time they scroll into view */
    var counts = $all('[data-count], .stats-row dd').filter(function (el) { return /^\d+$/.test(el.textContent.trim()); });
    if (counts.length && hasIO && !calm) {
      var cio = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (!en.isIntersecting) return;
          var el = en.target, end = +el.dataset.to, t0 = 0;
          cio.unobserve(el);
          (function step(now) {
            if (!t0) t0 = now;
            var k = Math.min(1, (now - t0) / 1100), e = 1 - Math.pow(1 - k, 3);
            el.textContent = Math.round(end * e);
            if (k < 1) requestAnimationFrame(step);
          })(performance.now());
        });
      }, { threshold: 0.6 });
      counts.forEach(function (el) { el.dataset.to = el.textContent.trim(); el.style.minWidth = el.offsetWidth + 'px'; el.style.display = 'inline-block'; cio.observe(el); });
    }

    /* ghost lettering: each section's label, outlined and oversized, behind its heading */
    /* added once the display font is in, so the lettering never jumps when the font swaps */
    if (window.innerWidth > 1100) (document.fonts && document.fonts.load ? document.fonts.load('800 1em "Saira Condensed"').catch(function () {}) : Promise.resolve()).then(function () {
    $all('.band .section-head, .page-head .wrap').forEach(function (head) {
      if (head.closest('.post-head, .studio-hero, #maps')) return;
      var eb = head.querySelector('.eyebrow'); if (!eb) return;
      var word = eb.textContent.trim(); if (!word || /^\d+$/.test(word)) return;
      if (word.length > 13) word = word.split(/\s+/).sort(function (a, b) { return b.length - a.length; })[0];
      var g = document.createElement('span');
      g.className = 'ghost'; g.setAttribute('aria-hidden', 'true'); g.textContent = word;
      head.appendChild(g);
    });
    });

    /* map theatre on the home page */
    var maps = document.getElementById('maps'), cards = maps ? $all('.map-card', maps) : [];
    if (hero && cards.length > 2 && mouse && window.innerWidth >= 1000) {
      var bg = document.createElement('div'), word = document.createElement('div'), bar = document.createElement('div');
      bg.className = 'th-bg'; word.className = 'th-word'; bar.className = 'th-bar'; bar.innerHTML = '<i></i>';
      [bg, word, bar].forEach(function (el) { el.setAttribute('aria-hidden', 'true'); });
      var imgs = cards.map(function (c, i) {
        var small = c.querySelector('img'), im = document.createElement('img');
        im.alt = ''; im.decoding = 'async'; im.dataset.src = small.getAttribute('src').replace('-640.webp', '.webp');
        c.dataset.n = '0' + (i + 1);
        bg.appendChild(im); return im;
      });
      maps.classList.add('theatre');
      maps.insertBefore(bg, maps.firstChild); maps.appendChild(word); maps.appendChild(bar);
      var at = -1, timer = 0, hold = false, live = false, MS = 5200, fill = bar.firstChild;
      maps.style.setProperty('--th-ms', MS + 'ms');
      function load(i) { var im = imgs[i]; if (im && im.dataset.src) { im.src = im.dataset.src; delete im.dataset.src; } }
      function show(i, auto) {
        i = (i + cards.length) % cards.length;
        if (i !== at) {
          at = i; load(i); load((i + 1) % cards.length);
          cards.forEach(function (c, k) { c.classList.toggle('on', k === i); });
          imgs.forEach(function (im, k) { im.classList.toggle('on', k === i); });
          word.textContent = cards[i].querySelector('b').textContent;
          word.classList.remove('swap'); void word.offsetWidth; word.classList.add('swap');
        }
        clearTimeout(timer); fill.classList.remove('run');
        if (live && !hold && !calm) { void fill.offsetWidth; fill.classList.add('run'); timer = setTimeout(function () { show(at + 1, true); }, MS); }
      }
      cards.forEach(function (c, i) {
        c.addEventListener('pointerenter', function () { hold = true; show(i); });
        c.addEventListener('focus', function () { hold = true; show(i); });
        c.addEventListener('blur', function () { hold = false; show(at); });
      });
      maps.addEventListener('pointerleave', function () { hold = false; show(at); });
      if (hasIO) new IntersectionObserver(function (e) { live = e[0].isIntersecting; if (live) show(at < 0 ? 0 : at); else { clearTimeout(timer); fill.classList.remove('run'); } }, { rootMargin: '200px 0px' }).observe(maps);
      else { live = true; show(0); }
    }

    /* shots and promo cards lean towards the cursor */
    if (mouse && !calm) {
      $all('.shot, .trio figure, .promo-card, .vf').forEach(function (el) {
        if (el.closest('.lightbox') || el.querySelector('input, iframe, [data-yt], video')) return;
        var g = document.createElement('i'); g.className = 'glare'; g.setAttribute('aria-hidden', 'true');
        if (getComputedStyle(el).position === 'static') el.style.position = 'relative';
        el.appendChild(g); el.classList.add('tilt');
        el.addEventListener('pointermove', function (e) {
          var b = el.getBoundingClientRect(), x = (e.clientX - b.left) / b.width, y = (e.clientY - b.top) / b.height;
          el.classList.add('live');
          el.style.setProperty('--ry', ((x - 0.5) * 5).toFixed(2) + 'deg'); el.style.setProperty('--rx', ((0.5 - y) * 4).toFixed(2) + 'deg');
          el.style.setProperty('--gx', (x * 100).toFixed(1) + '%'); el.style.setProperty('--gy', (y * 100).toFixed(1) + '%');
        });
        el.addEventListener('pointerleave', function () { el.classList.remove('live'); el.style.setProperty('--rx', '0deg'); el.style.setProperty('--ry', '0deg'); });
      });
    }

    /* framed images wipe open on scroll */
    if (hasIO && !calm && document.documentElement.classList.contains('js-reveal')) {
      var wio = new IntersectionObserver(function (entries) { entries.forEach(function (en) { if (en.isIntersecting || en.boundingClientRect.top < 0) { en.target.classList.add('in'); wio.unobserve(en.target); } }); }, { rootMargin: '0px 0px -12% 0px' });
      $all('.vf img, .shot-wide img').forEach(function (im) { if (im.closest('.compare')) return; /* sliders clip their own images */ if (im.getBoundingClientRect().top < (window.innerHeight || 800)) return; im.classList.add('wipe'); wio.observe(im); });
    }
  })();

  /* cookie-free insights: one page view per page load and one event per download click (tools/server-bridge/tcp_insights.py).
     Nothing is stored in the browser. Campaign tags (utm_*) are read once and then removed from the address bar,
     so a copied link does not carry them on. Global Privacy Control and Do Not Track switch it off entirely. */
  (function () {
    var host = location.hostname;
    if (!TCP_API || !/(^|\.)truecombat\.eu$/.test(host)) return;
    if (navigator.globalPrivacyControl === true || navigator.doNotTrack === '1' || window.doNotTrack === '1') return;
    var base = TCP_API.replace(/\/$/, '') + '/insights/';
    function send(path, obj) {
      try { fetch(base + path, { method: 'POST', body: JSON.stringify(obj), headers: { 'Content-Type': 'text/plain' }, keepalive: true, credentials: 'omit' }).catch(function () {}); } catch (e) { /* never break the page */ }
    }
    var q = {}, keep = [];
    location.search.replace(/^\?/, '').split('&').forEach(function (kv) {
      if (!kv) return;
      var i = kv.indexOf('='), k = decodeURIComponent(i < 0 ? kv : kv.slice(0, i)), v = i < 0 ? '' : kv.slice(i + 1);
      if (/^utm_(source|medium|campaign|content)$/.test(k)) { try { q[k] = decodeURIComponent(v.replace(/\+/g, ' ')); } catch (e) { q[k] = ''; } }
      else keep.push(kv);
    });
    // only the name of the referring site and a screen size class leave the browser
    var ref = ''; try { ref = document.referrer ? new URL(document.referrer).hostname : ''; } catch (e) { ref = ''; }
    var sw = window.screen ? screen.width : 0;
    var hit = { p: location.pathname, r: ref, l: lang, d: !sw ? '' : sw < 700 ? 'phone' : sw < 1100 ? 'tablet' : 'desktop' };
    if (q.utm_source) { hit.s = q.utm_source; hit.m = q.utm_medium || ''; hit.c = q.utm_campaign || ''; hit.t = q.utm_content || ''; }
    send('hit', hit);
    if (Object.keys(q).length && window.history && history.replaceState) {
      try { history.replaceState(history.state, '', location.pathname + (keep.length ? '?' + keep.join('&') : '') + location.hash); } catch (e) { /* ignore */ }
    }
    document.addEventListener('click', function (e) {
      var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
      if (!a) return;
      var href = a.getAttribute('href') || '';
      if (!a.hasAttribute('data-download') && !/\/releases\/download\//.test(href)) return;
      var kind = /Launcher\.exe(\?|$)/i.test(href) ? 'launcher' : /\.exe(\?|$)/i.test(href) ? 'installer' : /\.zip(\?|$)/i.test(href) ? 'zip' : 'other';
      send('event', { e: 'download', k: kind, p: location.pathname });
    }, true);
  })();

  /* regions that scroll sideways on small screens (tables, the screenshot strip) must be reachable with the keyboard */
  (function () {
    var pending = false;
    function mark() { pending = false; $all('.table-scroll:not([tabindex]), .trio:not([tabindex])').forEach(function (el) { el.tabIndex = 0; }); }
    mark();
    if ('MutationObserver' in window) new MutationObserver(function () { if (!pending) { pending = true; requestAnimationFrame(mark); } }).observe(document.body, { childList: true, subtree: true });
  })();
})();
