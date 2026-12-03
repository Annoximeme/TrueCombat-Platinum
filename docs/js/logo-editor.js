/* TrueCombat: Platinum clan logo editor (clan-logo.html). Leaders and officers design a logo from the logo library,
   or upload an image, and send it to staff for review. The picture is drawn by logo-core.js, the same drawing the
   accounts service makes, so the preview is what staff approve. Talks to /api/account/clan/logo*. */
(function () {
  'use strict';
  var root = document.querySelector('[data-logo-editor]');
  if (!root || !window.TCPLogo) return;
  var LD = window.TCPLogo;
  var NL = document.documentElement.lang === 'nl';
  var ACCT = '/api/account';
  var CLAN_COLOURS = ['#e8ecf1', '#f05f5f', '#7bd680', '#f4d05c', '#73a3fa', '#61d1f2', '#db80eb', '#b9c0ca', '#ff9e2e', '#9aa3ad', '#59c08f',
    '#c9a76a', '#4f8ad8', '#e0607e', '#9b7be8', '#3fb8b0', '#d9e36a', '#ff7aa8', '#8fd1ff', '#c47b4f', '#5fd6c3', '#ffd9a0'];
  var NEUTRALS = ['#ffffff', '#d6dae0', '#8a919c', '#4a505a', '#23272e', '#000000', '#0d1016', '#3b4a2a', '#6b5a3a', '#7a1e1e', '#1f3a5f', '#c9a227'];
  var DRAFT_KEY = 'tcp-logo-draft-1';
  var UPLOAD_MAX = 2 * 1024 * 1024, LOCAL_MAX = 20 * 1024 * 1024;

  /* ------------------------------------------------------------------ words */
  var EN = {
    loading: 'Loading the editor…', signIn: 'Sign in with your account to design a clan logo.', signInBtn: 'Sign in',
    noClan: 'You are not in a clan. Join or start one first.', toClans: 'Go to clans', off: 'Clan logos open with the next update.',
    loadFail: 'The editor could not load. Reload the page to try again.',
    tabDesign: 'Design', tabUpload: 'Upload', tabHistory: 'Submissions', tabRules: 'Guidelines',
    current: 'Current logo', noLogo: 'Your clan has no approved logo yet. Until it does, the clan emblem shows.',
    pending: 'Waiting for review', processing: 'Being checked', withdraw: 'Withdraw', withdrawAsk: 'Withdraw the logo that is waiting for review?',
    locked: 'Logo changes are paused for your clan until {d}.', hiddenReports: 'Players reported your current logo. It is hidden until our team has looked at it again.',
    readOnly: 'Only the clan leader and officers can send a logo. You can still design one and save it to a file.',
    addShape: 'Shape', addIcon: 'Icon', addText: 'Text', addLine: 'Line', templates: 'Templates',
    undo: 'Undo', redo: 'Redo', dup: 'Duplicate', del: 'Delete', up: 'Bring forward', down: 'Send backward',
    group: 'Group', ungroup: 'Ungroup', leaveGroup: 'Leave group', importBtn: 'Open file', exportBtn: 'Save to file', clearBtn: 'Start over',
    bg: 'Backdrop', bgDark: 'Dark', bgLight: 'Light', bgChecker: 'Transparent', bgScene: 'In game',
    grid: 'Grid', snap: 'Snap', safe: 'Round crop', zoom: 'Zoom',
    layers: 'Layers', props: 'Properties', noSel: 'Select a layer on the canvas or in the list, or add one from the toolbar.',
    kind_shape: 'Shape', kind_icon: 'Icon', kind_text: 'Text', kind_line: 'Line',
    secLayer: 'Layer', secTransform: 'Position and size', secFill: 'Fill', secStroke: 'Outline', secFx: 'Effects', secRepeat: 'Repeat',
    secLook: 'Blending', secGroup: 'Group',
    name: 'Name', change: 'Change', text: 'Text', font: 'Font', size: 'Size', spacing: 'Letter spacing', arc: 'Arc',
    lineType: 'Type', ln_straight: 'Straight', ln_arc: 'Arc', ln_zigzag: 'Zigzag', len: 'Length', bend: 'Bend', teeth: 'Teeth', amp: 'Height',
    cap: 'Ends', cap_round: 'Round', cap_butt: 'Flat', cap_square: 'Square',
    x: 'X', y: 'Y', scale: 'Scale', w: 'Width', h: 'Height', keepRatio: 'Keep proportions', rot: 'Rotation', skx: 'Skew X', sky: 'Skew Y',
    flipH: 'Flip horizontally', flipV: 'Flip vertically', centreH: 'Centre horizontally', centreV: 'Centre vertically', reset: 'Reset',
    ft_solid: 'Solid', ft_linear: 'Linear', ft_radial: 'Radial', ft_pattern: 'Pattern', ft_none: 'None',
    colour: 'Colour', opacity: 'Opacity', angle: 'Angle', stops: 'Colour stops', addStop: 'Add stop', reverse: 'Reverse', removeStop: 'Remove stop',
    cx: 'Centre X', cy: 'Centre Y', radius: 'Radius', pattern: 'Pattern', c1: 'Base', c2: 'Pattern colour', c3: 'Third colour', prot: 'Rotation', pscale: 'Scale',
    width: 'Width', align: 'Position', al_center: 'Centre', al_inside: 'Inside', al_outside: 'Outside', join: 'Corners',
    jn_round: 'Round', jn_miter: 'Sharp', jn_bevel: 'Bevelled',
    fx_shadow: 'Drop shadow', fx_glow: 'Glow', fx_inner: 'Inner shadow', fx_bevel: 'Bevel', dx: 'Offset X', dy: 'Offset Y', blur: 'Softness', depth: 'Depth',
    rp_none: 'None', rp_mx: 'Mirror left-right', rp_my: 'Mirror top-bottom', rp_radial: 'Around the centre', copies: 'Copies',
    blend: 'Blend', bl_normal: 'Normal', bl_multiply: 'Multiply', bl_screen: 'Screen', bl_overlay: 'Overlay',
    clip: 'Clip to the layer below', groupName: 'Group name', hide: 'Hide', show: 'Show', lock: 'Lock', unlock: 'Unlock',
    hex: 'Hex colour', palette: 'Palette', clanColours: 'Clan colours', basics: 'Basics', used: 'In this logo',
    libTitleShape: 'Choose a shape', libTitleIcon: 'Choose an icon', search: 'Search', all: 'All', close: 'Close', noMatch: 'Nothing matches that search.',
    tplTitle: 'Start from a template', tplAsk: 'Replace your current design with this template? You can undo this.',
    tpl_emblem: 'Your emblem', tpl_crest: 'Crest', tpl_roundel: 'Roundel', tpl_badge: 'Badge', tpl_winged: 'Winged', tpl_laurel: 'Laurel',
    tpl_tactical: 'Tactical', tpl_wordmark: 'Wordmark', tpl_blank: 'Blank',
    previews: 'Previews', pvLarge: 'Clan page', pvMedium: 'Launcher', pvSmall: 'Scoreboard', pvPixel: 'Scoreboard, actual pixels',
    pvCard: 'In the clan list', pvBoard: 'In the scoreboard', kills: 'kills',
    checks: 'Checks', allGood: 'No problems found.',
    wTextSmall: 'The text "{t}" is under 3 pixels tall at scoreboard size and will not be readable there.',
    wOutside: '"{n}" is outside the canvas and will not show.', wCut: '"{n}" is cut off at the edge of the canvas.',
    wSmall: 'The logo fills only a small part of the square, so it will look small in game.',
    wThin: 'The outline of "{n}" is too thin to show at small sizes.', wEmpty: 'Every layer is hidden. Show at least one.',
    wDraft: 'Your last design was restored from this browser.', discardDraft: 'Discard it',
    send: 'Send for review', sendAsk: 'Send this logo to our team for review? It appears in game, in the launcher and on the website once approved.',
    sending: 'Sending…', sent: 'Sent. Our team reviews every logo; the result shows under Submissions.',
    serverNote: 'Our servers draw the final logo from your design, so it looks exactly like the preview.',
    fixFirst: 'Fix the problem above before sending.',
    upDrop: 'Drop an image here, or choose one', upChoose: 'Choose image', upTypes: 'PNG, JPEG or WebP. Square images work best; transparent backgrounds are kept.',
    upTooBig: 'That file is larger than 20 MB.', upType: 'Only PNG, JPEG and WebP images can be used.', upBroken: 'That image could not be opened.',
    upFit: 'Fit', upFill: 'Fill', upRotate: 'Rotate', upZoom: 'Zoom', upBackground: 'Background', upNone: 'Transparent',
    upRights: 'I made this image or have the right to use it, and it follows the logo guidelines.',
    upSend: 'Send image for review', upAsk: 'Send this image to our team for review?', upNote: 'The image is cropped to a square here, then redrawn by our servers into a clean PNG. Nothing else in the file is kept.',
    upNeedRights: 'Confirm that you may use this image first.',
    hNone: 'No logos sent yet.', hEditor: 'Designed in the editor', hUpload: 'Uploaded image', hOpen: 'Open in editor', hOpenAsk: 'Open this design in the editor? Your current design is replaced; you can undo this.',
    st_processing: 'Being checked', st_pending: 'Waiting for review', st_approved: 'Approved', st_replaced: 'Replaced', st_rejected: 'Rejected',
    st_revoked: 'Removed by staff', st_withdrawn: 'Withdrawn', st_failed: 'Could not be used',
    sentOn: 'Sent {d}', decidedOn: 'decided {d}', layersN: '{n} of {m} layers', textsN: '{n} of {m} text layers',
    importBad: 'That file is not a clan logo design: {e}', exportName: 'clan-logo',
    err: 'That did not work. Try again.', keysHelp: 'Arrow keys move the selected layer (Shift for 10). Ctrl+Z undo, Ctrl+Y redo, Ctrl+D duplicate, Delete removes, [ and ] change the order.',
    tooBig: 'The logo is too large to save. Remove a few layers.', newText: 'TEXT', groupN: 'Group {n}', layerFallback: '{k} {n}'
  };
  var NLW = {
    loading: 'De editor wordt geladen…', signIn: 'Meld je aan met je account om een clanlogo te ontwerpen.', signInBtn: 'Aanmelden',
    noClan: 'Je zit niet in een clan. Word eerst lid van een clan of begin er zelf een.', toClans: 'Naar clans', off: 'Clanlogo’s komen er met de volgende update.',
    loadFail: 'De editor kon niet laden. Vernieuw de pagina om het opnieuw te proberen.',
    tabDesign: 'Ontwerpen', tabUpload: 'Uploaden', tabHistory: 'Inzendingen', tabRules: 'Richtlijnen',
    current: 'Huidig logo', noLogo: 'Je clan heeft nog geen goedgekeurd logo. Tot dan zie je het clanembleem.',
    pending: 'Wacht op controle', processing: 'Wordt gecontroleerd', withdraw: 'Intrekken', withdrawAsk: 'Het logo dat op controle wacht intrekken?',
    locked: 'Logowijzigingen staan voor je clan op pauze tot {d}.', hiddenReports: 'Spelers hebben je huidige logo gemeld. Het blijft verborgen tot ons team het opnieuw heeft bekeken.',
    readOnly: 'Alleen de clanleider en officieren kunnen een logo insturen. Je kunt er wel een ontwerpen en als bestand bewaren.',
    addShape: 'Vorm', addIcon: 'Symbool', addText: 'Tekst', addLine: 'Lijn', templates: 'Sjablonen',
    undo: 'Ongedaan maken', redo: 'Opnieuw', dup: 'Dupliceren', del: 'Verwijderen', up: 'Naar voren', down: 'Naar achteren',
    group: 'Groeperen', ungroup: 'Groep opheffen', leaveGroup: 'Uit groep halen', importBtn: 'Bestand openen', exportBtn: 'Als bestand bewaren', clearBtn: 'Opnieuw beginnen',
    bg: 'Achtergrond', bgDark: 'Donker', bgLight: 'Licht', bgChecker: 'Transparant', bgScene: 'In het spel',
    grid: 'Raster', snap: 'Uitlijnen', safe: 'Ronde uitsnede', zoom: 'Zoom',
    layers: 'Lagen', props: 'Eigenschappen', noSel: 'Kies een laag op het canvas of in de lijst, of voeg er een toe via de werkbalk.',
    kind_shape: 'Vorm', kind_icon: 'Symbool', kind_text: 'Tekst', kind_line: 'Lijn',
    secLayer: 'Laag', secTransform: 'Positie en grootte', secFill: 'Vulling', secStroke: 'Omlijning', secFx: 'Effecten', secRepeat: 'Herhalen',
    secLook: 'Overvloeien', secGroup: 'Groep',
    name: 'Naam', change: 'Wijzigen', text: 'Tekst', font: 'Lettertype', size: 'Grootte', spacing: 'Letterafstand', arc: 'Boog',
    lineType: 'Soort', ln_straight: 'Recht', ln_arc: 'Boog', ln_zigzag: 'Zigzag', len: 'Lengte', bend: 'Kromming', teeth: 'Tanden', amp: 'Hoogte',
    cap: 'Uiteinden', cap_round: 'Rond', cap_butt: 'Plat', cap_square: 'Vierkant',
    x: 'X', y: 'Y', scale: 'Schaal', w: 'Breedte', h: 'Hoogte', keepRatio: 'Verhoudingen behouden', rot: 'Draaiing', skx: 'Schuin X', sky: 'Schuin Y',
    flipH: 'Horizontaal spiegelen', flipV: 'Verticaal spiegelen', centreH: 'Horizontaal centreren', centreV: 'Verticaal centreren', reset: 'Herstellen',
    ft_solid: 'Effen', ft_linear: 'Lineair', ft_radial: 'Radiaal', ft_pattern: 'Patroon', ft_none: 'Geen',
    colour: 'Kleur', opacity: 'Dekking', angle: 'Hoek', stops: 'Kleurpunten', addStop: 'Punt toevoegen', reverse: 'Omdraaien', removeStop: 'Punt verwijderen',
    cx: 'Midden X', cy: 'Midden Y', radius: 'Straal', pattern: 'Patroon', c1: 'Basis', c2: 'Patroonkleur', c3: 'Derde kleur', prot: 'Draaiing', pscale: 'Schaal',
    width: 'Dikte', align: 'Positie', al_center: 'Midden', al_inside: 'Binnen', al_outside: 'Buiten', join: 'Hoeken',
    jn_round: 'Rond', jn_miter: 'Scherp', jn_bevel: 'Afgeschuind',
    fx_shadow: 'Slagschaduw', fx_glow: 'Gloed', fx_inner: 'Binnenschaduw', fx_bevel: 'Reliëf', dx: 'Verschuiving X', dy: 'Verschuiving Y', blur: 'Zachtheid', depth: 'Diepte',
    rp_none: 'Geen', rp_mx: 'Spiegelen links-rechts', rp_my: 'Spiegelen boven-onder', rp_radial: 'Rond het midden', copies: 'Kopieën',
    blend: 'Overvloeien', bl_normal: 'Normaal', bl_multiply: 'Vermenigvuldigen', bl_screen: 'Bleken', bl_overlay: 'Bedekken',
    clip: 'Uitknippen met de laag eronder', groupName: 'Groepsnaam', hide: 'Verbergen', show: 'Tonen', lock: 'Vergrendelen', unlock: 'Ontgrendelen',
    hex: 'Hexkleur', palette: 'Palet', clanColours: 'Clankleuren', basics: 'Basis', used: 'In dit logo',
    libTitleShape: 'Kies een vorm', libTitleIcon: 'Kies een symbool', search: 'Zoeken', all: 'Alles', close: 'Sluiten', noMatch: 'Niets gevonden.',
    tplTitle: 'Begin met een sjabloon', tplAsk: 'Je huidige ontwerp vervangen door dit sjabloon? Je kunt dit ongedaan maken.',
    tpl_emblem: 'Je embleem', tpl_crest: 'Wapen', tpl_roundel: 'Rondeel', tpl_badge: 'Badge', tpl_winged: 'Gevleugeld', tpl_laurel: 'Lauwerkrans',
    tpl_tactical: 'Tactisch', tpl_wordmark: 'Woordmerk', tpl_blank: 'Leeg',
    previews: 'Voorbeelden', pvLarge: 'Clanpagina', pvMedium: 'Launcher', pvSmall: 'Scorebord', pvPixel: 'Scorebord, echte pixels',
    pvCard: 'In de clanlijst', pvBoard: 'In het scorebord', kills: 'kills',
    checks: 'Controles', allGood: 'Geen problemen gevonden.',
    wTextSmall: 'De tekst "{t}" is op scorebordformaat minder dan 3 pixels hoog en daar niet leesbaar.',
    wOutside: '"{n}" staat buiten het canvas en is niet zichtbaar.', wCut: '"{n}" wordt aan de rand van het canvas afgesneden.',
    wSmall: 'Het logo vult maar een klein deel van het vierkant en ziet er in het spel dus klein uit.',
    wThin: 'De omlijning van "{n}" is te dun om op kleine formaten te zien.', wEmpty: 'Alle lagen zijn verborgen. Toon er minstens één.',
    wDraft: 'Je laatste ontwerp is teruggezet uit deze browser.', discardDraft: 'Weggooien',
    send: 'Insturen ter controle', sendAsk: 'Dit logo naar ons team sturen ter controle? Na goedkeuring verschijnt het in het spel, in de launcher en op de website.',
    sending: 'Bezig met versturen…', sent: 'Verstuurd. Ons team controleert elk logo; het resultaat zie je bij Inzendingen.',
    serverNote: 'Onze servers tekenen het definitieve logo uit je ontwerp, dus het ziet er precies zo uit als het voorbeeld.',
    fixFirst: 'Los het probleem hierboven op voor je instuurt.',
    upDrop: 'Sleep hier een afbeelding naartoe, of kies er een', upChoose: 'Afbeelding kiezen', upTypes: 'PNG, JPEG of WebP. Vierkante afbeeldingen werken het best; transparante achtergronden blijven behouden.',
    upTooBig: 'Dat bestand is groter dan 20 MB.', upType: 'Alleen PNG-, JPEG- en WebP-afbeeldingen kunnen worden gebruikt.', upBroken: 'Die afbeelding kon niet worden geopend.',
    upFit: 'Passend', upFill: 'Vullend', upRotate: 'Draaien', upZoom: 'Zoom', upBackground: 'Achtergrond', upNone: 'Transparant',
    upRights: 'Ik heb deze afbeelding zelf gemaakt of mag ze gebruiken, en ze volgt de richtlijnen voor logo’s.',
    upSend: 'Afbeelding insturen ter controle', upAsk: 'Deze afbeelding naar ons team sturen ter controle?', upNote: 'De afbeelding wordt hier vierkant bijgesneden en daarna door onze servers opnieuw getekend als een schone PNG. Verder blijft er niets van het bestand over.',
    upNeedRights: 'Bevestig eerst dat je deze afbeelding mag gebruiken.',
    hNone: 'Nog geen logo’s ingestuurd.', hEditor: 'Ontworpen in de editor', hUpload: 'Geüploade afbeelding', hOpen: 'Openen in de editor', hOpenAsk: 'Dit ontwerp openen in de editor? Je huidige ontwerp wordt vervangen; je kunt dit ongedaan maken.',
    st_processing: 'Wordt gecontroleerd', st_pending: 'Wacht op controle', st_approved: 'Goedgekeurd', st_replaced: 'Vervangen', st_rejected: 'Afgewezen',
    st_revoked: 'Verwijderd door het team', st_withdrawn: 'Ingetrokken', st_failed: 'Niet bruikbaar',
    sentOn: 'Ingestuurd op {d}', decidedOn: 'beslist op {d}', layersN: '{n} van {m} lagen', textsN: '{n} van {m} tekstlagen',
    importBad: 'Dat bestand is geen clanlogo-ontwerp: {e}', exportName: 'clanlogo',
    err: 'Dat lukte niet. Probeer het opnieuw.', keysHelp: 'Pijltjestoetsen verplaatsen de gekozen laag (Shift voor 10). Ctrl+Z ongedaan maken, Ctrl+Y opnieuw, Ctrl+D dupliceren, Delete verwijdert, [ en ] veranderen de volgorde.',
    tooBig: 'Het logo is te groot om te bewaren. Verwijder een paar lagen.', newText: 'TEKST', groupN: 'Groep {n}', layerFallback: '{k} {n}'
  };
  var W = NL ? NLW : EN;
  function t(k, vars) {
    var s = W[k] !== undefined ? W[k] : (EN[k] !== undefined ? EN[k] : k);
    if (vars) Object.keys(vars).forEach(function (v) { s = s.split('{' + v + '}').join(String(vars[v])); });
    return s;
  }

  /* ------------------------------------------------------------------ small helpers */
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function q(sel, el) { return (el || root).querySelector(sel); }
  function qa(sel, el) { return Array.prototype.slice.call((el || root).querySelectorAll(sel)); }
  function h(tag, attrs, kids) {
    var el = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) {
      var v = attrs[k];
      if (v === null || v === undefined || v === false) return;
      if (k === 'text') el.textContent = v;
      else if (k === 'html') el.innerHTML = v;              // only ever our own markup (icons, drawn logos)
      else if (k.slice(0, 2) === 'on') el.addEventListener(k.slice(2), v);
      else el.setAttribute(k, v === true ? '' : v);
    });
    (kids || []).forEach(function (c) { if (c) el.appendChild(typeof c === 'string' ? document.createTextNode(c) : c); });
    return el;
  }
  function clone(o) { return JSON.parse(JSON.stringify(o)); }
  function clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); }
  function r3(v) { return Math.round(v * 1000) / 1000; }
  function fmtDate(sec) {
    try { return new Date(sec * 1000).toLocaleDateString(NL ? 'nl-BE' : 'en-GB', { day: 'numeric', month: 'short', year: 'numeric' }); }
    catch (e) { return new Date(sec * 1000).toISOString().slice(0, 10); }
  }
  function store(k, v) { try { if (v === null) localStorage.removeItem(k); else localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode */ } }
  function load(k) { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return null; } }
  function svgURL(svg) { return 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg); }
  var ICON = {
    shape: 'M4 6h16v12H4z', icon: 'M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.6 6.6 19.5l1.2-6L3.3 9.3l6.1-.7z', text: 'M5 5h14M12 5v14M9 19h6',
    line: 'M4 18 20 6', undo: 'M9 7 4 12l5 5M4 12h11a5 5 0 0 1 0 10h-3', redo: 'M15 7l5 5-5 5M20 12H9a5 5 0 0 0 0 10h3',
    dup: 'M8 8h12v12H8zM4 16V4h12', del: 'M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3', up: 'M12 19V5M6 11l6-6 6 6', down: 'M12 5v14M6 13l6 6 6-6',
    eye: 'M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z', eyeOff: 'M3 3l18 18M10.6 6.1A9.7 9.7 0 0 1 12 6c6 0 10 6 10 6a17 17 0 0 1-3 3.6M6.6 6.6C3.9 8.3 2 12 2 12s4 7 10 7a9.5 9.5 0 0 0 4.4-1.1',
    lock: 'M6 11h12v10H6zM8 11V7a4 4 0 0 1 8 0v4', unlock: 'M6 11h12v10H6zM8 11V7a4 4 0 0 1 7.5-2',
    group: 'M3 3h8v8H3zM13 13h8v8h-8zM11 7h6v6', tpl: 'M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z',
    open: 'M4 20h16M12 4v12M7 9l5-5 5 5', save: 'M12 4v12M7 11l5 5 5-5M4 20h16', clear: 'M4 4l16 16M20 4 4 20',
    flipH: 'M12 3v18M8 7 3 12l5 5zM16 7l5 5-5 5z', flipV: 'M3 12h18M7 8l5-5 5 5zM7 16l5 5 5-5z', centreH: 'M12 3v18M7 8h10v8H7z', centreV: 'M3 12h18M8 7h8v10H8z',
    grip: 'M9 6h.01M15 6h.01M9 12h.01M15 12h.01M9 18h.01M15 18h.01', clipped: 'M6 4v10h12M14 10l4 4-4 4'
  };
  function ico(name, label) {
    return '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' +
      ICON[name] + '"/></svg>' + (label ? '<span>' + esc(label) + '</span>' : '');
  }
  function iconBtn(name, label, onclick, extra) {
    var b = h('button', Object.assign({ type: 'button', class: 'le-ib', title: label, 'aria-label': label, html: ico(name), onclick: onclick }, extra || {}));
    return b;
  }

  /* ------------------------------------------------------------------ the account service */
  function api(path, opts) {
    return fetch(ACCT + path, Object.assign({ credentials: 'same-origin', cache: 'no-store' }, opts || {})).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (d) {
        if (!r.ok) { var e = new Error(d.error || ('HTTP ' + r.status)); e.status = r.status; throw e; }
        return d;
      });
    });
  }
  var csrf = '';
  function post(path, body, type) {
    return api('/me').then(function (me) {
      csrf = me.csrf || csrf;
      return api(path, { method: 'POST', headers: { 'Content-Type': type || 'application/json', 'X-CSRF': csrf }, body: body });
    });
  }

  /* ------------------------------------------------------------------ state */
  var S = {
    lib: null, libs: null, doc: null, good: null, error: '', sel: null, hist: [], hi: -1, server: null, clan: null,
    bg: load('tcp-logo-bg') || 'dark', grid: false, snap: true, safe: false, zoom: 1, seq: 1, dirty: false
  };
  function layerOf(id) { for (var i = 0; i < S.doc.layers.length; i++) if (S.doc.layers[i].id === id) return S.doc.layers[i]; return null; }
  function indexOf(id) { for (var i = 0; i < S.doc.layers.length; i++) if (S.doc.layers[i].id === id) return i; return -1; }
  function selLayer() { return S.sel ? layerOf(S.sel) : null; }
  function newId(prefix) {
    var used = {};
    S.doc.layers.forEach(function (l) { used[l.id] = 1; });
    S.doc.groups.forEach(function (g) { used[g.id] = 1; });
    var id;
    do { id = (prefix + (S.seq++).toString(36)).slice(0, 12); } while (used[id]);
    return id;
  }
  function layerName(ly) {
    if (ly.name) return ly.name;
    if (ly.kind === 'text') return ly.text;
    if (ly.kind === 'shape' || ly.kind === 'icon') {
      var e = (ly.kind === 'shape' ? S.lib.shapes : S.lib.icons)[ly.ref];
      if (e) return e.n;
    }
    return t('kind_' + ly.kind);
  }
  function clanColour(i) { return CLAN_COLOURS[i] || CLAN_COLOURS[0]; }
  function accent() { return S.clan ? clanColour(S.clan.colour) : '#e8ecf1'; }

  /* history: whole documents, small enough to keep 100 */
  function commit(silent) {
    var snap = JSON.stringify({ doc: S.doc, sel: S.sel });
    if (S.hi >= 0 && JSON.parse(S.hist[S.hi]).doc && JSON.stringify(JSON.parse(S.hist[S.hi]).doc) === JSON.stringify(S.doc)) {
      S.hist[S.hi] = snap;                    // only the selection changed
      return;
    }
    S.hist = S.hist.slice(0, S.hi + 1);
    S.hist.push(snap);
    if (S.hist.length > 100) S.hist.shift();
    S.hi = S.hist.length - 1;
    if (!silent) {
      S.dirty = true;
      store(DRAFT_KEY, { doc: S.doc, at: Date.now() });
    }
    updateTools();
  }
  var commitTimer = 0;
  function commitSoon() { clearTimeout(commitTimer); commitTimer = setTimeout(commit, 350); }
  function restore(i) {
    if (i < 0 || i >= S.hist.length) return;
    clearTimeout(commitTimer);
    S.hi = i;
    var s = JSON.parse(S.hist[i]);
    S.doc = s.doc; S.sel = s.sel && layerOf(s.sel) ? s.sel : null;
    store(DRAFT_KEY, { doc: S.doc, at: Date.now() });
    refresh(true);
  }
  function undo() { clearTimeout(commitTimer); flushPending(); restore(S.hi - 1); }
  function redo() { restore(S.hi + 1); }
  function flushPending() {
    if (S.hi >= 0 && JSON.stringify(JSON.parse(S.hist[S.hi]).doc) !== JSON.stringify(S.doc)) commit();
  }
  function setDoc(doc, keepSel) {
    S.doc = doc;
    if (!keepSel || !layerOf(S.sel)) S.sel = doc.layers.length ? doc.layers[doc.layers.length - 1].id : null;
    commit();
    refresh(true);
  }

  /* ------------------------------------------------------------------ geometry for the editor */
  function mul(m, n) {
    return [m[0] * n[0] + m[2] * n[1], m[1] * n[0] + m[3] * n[1], m[0] * n[2] + m[2] * n[3], m[1] * n[2] + m[3] * n[3],
      m[0] * n[4] + m[2] * n[5] + m[4], m[1] * n[4] + m[3] * n[5] + m[5]];
  }
  function apply(m, x, y) { return [m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]]; }
  function matrixOf(ly) {
    var m = [1, 0, 0, 1, ly.x, ly.y], a;
    if (ly.rot) { a = ly.rot * LD.DEG; m = mul(m, [Math.cos(a), Math.sin(a), -Math.sin(a), Math.cos(a), 0, 0]); }
    if (ly.skx) m = mul(m, [1, 0, Math.tan(ly.skx * LD.DEG), 1, 0, 0]);
    if (ly.sky) m = mul(m, [1, Math.tan(ly.sky * LD.DEG), 0, 1, 0, 0]);
    return mul(m, [ly.sx, 0, 0, ly.sy, 0, 0]);
  }
  var measure = null, boundsCache = {};
  function pathBox(d) {
    if (!measure) {
      measure = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      measure.setAttribute('width', '0'); measure.setAttribute('height', '0');
      measure.setAttribute('aria-hidden', 'true');
      measure.style.cssText = 'position:absolute;left:-9999px;top:0;overflow:hidden';
      measure.appendChild(document.createElementNS('http://www.w3.org/2000/svg', 'path'));
      document.body.appendChild(measure);
    }
    var p = measure.firstChild;
    p.setAttribute('d', d);
    try { var b = p.getBBox(); return [b.x, b.y, b.x + b.width, b.y + b.height]; } catch (e) { return [-50, -50, 50, 50]; }
  }
  /* the layer's box in its own space: [x0, y0, x1, y1], outline included */
  function localBox(ly) {
    var key, box;
    if (ly.kind === 'shape' || ly.kind === 'icon') {
      key = ly.kind + ':' + ly.ref;
      if (!boundsCache[key]) boundsCache[key] = pathBox(S.lib.localPath(ly.kind, ly.ref)[0]);
      box = boundsCache[key];
    } else {
      var w = new LD.Writer(S.lib);
      box = pathBox(w.geometry(ly)[0][0]);
    }
    var st = ly.stroke, pad = 0;
    if (st && st.w > 0) {
      var scale = Math.sqrt(Math.abs(ly.sx * ly.sy)) || 1;
      pad = (ly.kind === 'line' || st.align === 'center' ? st.w / 2 : st.align === 'outside' ? st.w : 0) / scale;
    }
    if (ly.kind === 'line' && box[3] - box[1] < 1) pad = Math.max(pad, 2);
    return [box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad];
  }
  function corners(ly) {
    var b = localBox(ly), m = matrixOf(ly);
    return [apply(m, b[0], b[1]), apply(m, b[2], b[1]), apply(m, b[2], b[3]), apply(m, b[0], b[3])];
  }
  function canvasBox(ly) {
    var pts = corners(ly);
    if (ly.repeat) {
      var more = [];
      if (ly.repeat.mode === 'mirror') pts.forEach(function (p) { more.push(ly.repeat.axis === 'x' ? [512 - p[0], p[1]] : [p[0], 512 - p[1]]); });
      else for (var k = 1; k < ly.repeat.n; k++) {
        var a = 2 * Math.PI * k / ly.repeat.n, c = Math.cos(a), s = Math.sin(a);
        pts.forEach(function (p) { var dx = p[0] - 256, dy = p[1] - 256; more.push([256 + c * dx - s * dy, 256 + s * dx + c * dy]); });
      }
      pts = pts.concat(more);
    }
    var xs = pts.map(function (p) { return p[0]; }), ys = pts.map(function (p) { return p[1]; });
    return [Math.min.apply(null, xs), Math.min.apply(null, ys), Math.max.apply(null, xs), Math.max.apply(null, ys)];
  }

  /* ------------------------------------------------------------------ layout */
  var els = {};
  function buildApp() {
    var app = q('[data-le-app]');
    var tabs = h('div', { class: 'le-tabs', role: 'tablist' });
    [['design', 'tabDesign'], ['upload', 'tabUpload'], ['history', 'tabHistory'], ['rules', 'tabRules']].forEach(function (p, i) {
      tabs.appendChild(h('button', { type: 'button', role: 'tab', id: 'le-tab-' + p[0], 'aria-controls': 'le-pane-' + p[0], 'aria-selected': i === 0 ? 'true' : 'false',
        tabindex: i === 0 ? '0' : '-1', 'data-tab': p[0], text: t(p[1]), onclick: function () { showTab(p[0]); } }));
    });
    tabs.addEventListener('keydown', function (e) {
      if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
      var bs = qa('[role=tab]', tabs), i = bs.indexOf(document.activeElement);
      if (i < 0) return;
      var n = bs[(i + (e.key === 'ArrowRight' ? 1 : bs.length - 1)) % bs.length];
      n.focus(); showTab(n.getAttribute('data-tab'));
    });
    els.status = q('[data-le-status]');
    app.querySelector('.wrap').insertBefore(tabs, q('[data-le-pane="design"]'));
    qa('[data-le-pane]').forEach(function (p) {
      p.setAttribute('role', 'tabpanel'); p.id = 'le-pane-' + p.getAttribute('data-le-pane');
      p.setAttribute('aria-labelledby', 'le-tab-' + p.getAttribute('data-le-pane'));
    });
    buildDesign(q('[data-le-pane="design"]'));
    buildUpload(q('[data-le-pane="upload"]'));
    els.history = q('[data-le-history]');
    buildCredits();
  }
  function showTab(name) {
    qa('[role=tab]').forEach(function (b) {
      var on = b.getAttribute('data-tab') === name;
      b.setAttribute('aria-selected', on ? 'true' : 'false'); b.tabIndex = on ? 0 : -1;
    });
    qa('[data-le-pane]').forEach(function (p) { p.hidden = p.getAttribute('data-le-pane') !== name; });
    if (name === 'design') render();
    try { history.replaceState(null, '', name === 'design' ? location.pathname + location.search : '#' + name); } catch (e) { /* file:// */ }
  }

  function buildDesign(pane) {
    var bar = h('div', { class: 'le-toolbar', role: 'toolbar', 'aria-label': t('tabDesign') });
    function tb(name, label, fn, attrs) { var b = h('button', Object.assign({ type: 'button', class: 'le-tb', title: label, html: ico(name, label), onclick: fn }, attrs || {})); bar.appendChild(b); return b; }
    function sep() { bar.appendChild(h('span', { class: 'le-sep', 'aria-hidden': 'true' })); }
    tb('shape', t('addShape'), function () { openLibrary('shape', null); });
    tb('icon', t('addIcon'), function () { openLibrary('icon', null); });
    els.addText = tb('text', t('addText'), addText);
    tb('line', t('addLine'), addLine);
    tb('tpl', t('templates'), openTemplates);
    sep();
    els.undo = tb('undo', t('undo'), undo, { 'aria-keyshortcuts': 'Control+Z' });
    els.redo = tb('redo', t('redo'), redo, { 'aria-keyshortcuts': 'Control+Y' });
    sep();
    tb('open', t('importBtn'), importFile);
    tb('save', t('exportBtn'), exportFile);
    tb('clear', t('clearBtn'), function () { if (window.confirm(t('tplAsk'))) setDoc(template('blank')); });
    pane.appendChild(bar);

    var work = h('div', { class: 'le-work' });
    // layers
    var side = h('aside', { class: 'le-panel le-layers', 'aria-label': t('layers') });
    side.appendChild(h('header', {}, [h('h2', { text: t('layers') }), els.count = h('span', { class: 'le-count' })]));
    els.list = h('ol', { class: 'le-list', role: 'listbox', 'aria-label': t('layers'), tabindex: '0' });
    side.appendChild(els.list);
    var lt = h('div', { class: 'le-ltools' });
    els.lUp = iconBtn('up', t('up'), function () { moveSel(1); });
    els.lDown = iconBtn('down', t('down'), function () { moveSel(-1); });
    els.lDup = iconBtn('dup', t('dup'), duplicate);
    els.lDel = iconBtn('del', t('del'), removeSel);
    els.lGroup = iconBtn('group', t('group'), groupSel);
    [els.lUp, els.lDown, els.lDup, els.lGroup, els.lDel].forEach(function (b) { lt.appendChild(b); });
    side.appendChild(lt);
    work.appendChild(side);

    // stage
    var stage = h('div', { class: 'le-stage' });
    var opts = h('div', { class: 'le-stage-opts' });
    var bgSel = h('select', { 'aria-label': t('bg'), onchange: function () { S.bg = bgSel.value; store('tcp-logo-bg', S.bg); paintBackdrop(); } });
    [['dark', 'bgDark'], ['light', 'bgLight'], ['checker', 'bgChecker'], ['scene', 'bgScene']].forEach(function (o) {
      bgSel.appendChild(h('option', { value: o[0], text: t(o[1]), selected: S.bg === o[0] }));
    });
    opts.appendChild(h('label', { class: 'le-mini' }, [h('span', { text: t('bg') }), bgSel]));
    [['grid', 'grid'], ['snap', 'snap'], ['safe', 'safe']].forEach(function (o) {
      var cb = h('input', { type: 'checkbox', checked: S[o[0]], onchange: function () { S[o[0]] = cb.checked; drawOverlay(); } });
      opts.appendChild(h('label', { class: 'le-mini le-check' }, [cb, h('span', { text: t(o[1]) })]));
    });
    var zoom = h('select', { 'aria-label': t('zoom'), onchange: function () { S.zoom = +zoom.value; els.canvas.style.setProperty('--le-zoom', S.zoom); } });
    [1, 1.5, 2].forEach(function (z) { zoom.appendChild(h('option', { value: z, text: Math.round(z * 100) + '%' })); });
    opts.appendChild(h('label', { class: 'le-mini' }, [h('span', { text: t('zoom') }), zoom]));
    stage.appendChild(opts);
    var scroller = h('div', { class: 'le-scroll' });
    els.canvas = h('div', { class: 'le-canvas', tabindex: '0', role: 'group', 'aria-label': t('tabDesign'), 'aria-describedby': 'le-keys' });
    els.art = h('div', { class: 'le-art' });
    els.overlay = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    els.overlay.setAttribute('class', 'le-overlay');
    els.overlay.setAttribute('viewBox', '0 0 512 512');
    els.canvas.appendChild(els.art);
    els.canvas.appendChild(els.overlay);
    scroller.appendChild(els.canvas);
    stage.appendChild(scroller);
    els.err = h('p', { class: 'acct-error le-err', role: 'alert', hidden: true });
    stage.appendChild(els.err);
    stage.appendChild(h('p', { class: 'le-keys', id: 'le-keys', text: t('keysHelp') }));
    work.appendChild(stage);

    // properties
    els.props = h('aside', { class: 'le-panel le-props', 'aria-label': t('props') });
    work.appendChild(els.props);
    pane.appendChild(work);

    // previews, checks, sending
    var below = h('div', { class: 'le-below' });
    var pv = h('section', { class: 'le-panel le-previews' }, [h('h2', { text: t('previews') })]);
    els.pv = h('div', { class: 'le-pv' });
    pv.appendChild(els.pv);
    below.appendChild(pv);
    var side2 = h('div', { class: 'le-side2' });
    var ck = h('section', { class: 'le-panel le-checks' }, [h('h2', { text: t('checks') })]);
    els.checks = h('ul', { class: 'le-warn', 'aria-live': 'polite' });
    ck.appendChild(els.checks);
    side2.appendChild(ck);
    var send = h('section', { class: 'le-panel le-send' });
    els.sendBtn = h('button', { type: 'button', class: 'btn btn-play', onclick: sendDoc, html: '<span class="stack"><span class="big">' + esc(t('send')) + '</span></span>' });
    els.sendWhy = h('p', { class: 'acct-hint', hidden: true });
    els.sendMsg = h('p', { class: 'acct-hint', role: 'status' });
    send.appendChild(els.sendBtn);
    send.appendChild(els.sendWhy);
    send.appendChild(els.sendMsg);
    send.appendChild(h('p', { class: 'le-fine', text: t('serverNote') }));
    side2.appendChild(send);
    below.appendChild(side2);
    pane.appendChild(below);
    buildPreviews();
    wireCanvas();
    paintBackdrop();
  }

  /* ------------------------------------------------------------------ drawing */
  var renderQueued = false, slowTimer = 0;
  function render() {
    renderQueued = false;
    var good = null;
    try {
      good = LD.check(clone(S.doc), S.libs);
      S.error = '';
    } catch (e) {
      S.error = e && e.message ? e.message : String(e);
    }
    els.err.hidden = !S.error;
    els.err.textContent = S.error;
    if (good) {
      S.good = good;
      els.art.innerHTML = LD.svg(good, S.libs, { prefix: 'le', tag: true });
    }
    drawOverlay();
    clearTimeout(slowTimer);
    slowTimer = setTimeout(slowParts, dragging ? 400 : 120);
  }
  function renderSoon() { if (!renderQueued) { renderQueued = true; requestAnimationFrame(render); } }
  /* what can wait for a pause: previews, checks, the layer thumbnails, the send button */
  function slowParts() {
    if (dragging) { slowTimer = setTimeout(slowParts, 300); return; }
    updatePreviews();
    updateChecks();
    updateThumbs();
    updateSend();
  }
  function refresh(rebuildProps) {
    renderList();
    if (rebuildProps) renderProps(); else syncProps();
    updateTools();
    render();
  }
  function paintBackdrop() { els.canvas.setAttribute('data-bg', S.bg); }

  var SVGNS = 'http://www.w3.org/2000/svg';
  function sv(tag, attrs) {
    var el = document.createElementNS(SVGNS, tag);
    Object.keys(attrs || {}).forEach(function (k) { el.setAttribute(k, attrs[k]); });
    return el;
  }
  function drawOverlay() {
    var o = els.overlay;
    while (o.firstChild) o.removeChild(o.firstChild);
    var k = 512 / (els.canvas.clientWidth || 512);        // one screen pixel in canvas units
    if (S.grid) {
      var g = sv('g', { class: 'le-grid' });
      for (var i = 32; i < 512; i += 32) {
        g.appendChild(sv('path', { d: 'M' + i + ' 0V512M0 ' + i + 'H512', 'stroke-width': (i === 256 ? 2 : 1) * k, class: i === 256 ? 'mid' : '' }));
      }
      o.appendChild(g);
    }
    if (S.safe) o.appendChild(sv('path', { class: 'le-safe', d: 'M0 0H512V512H0ZM256 0A256 256 0 1 0 256.01 0Z', 'fill-rule': 'evenodd' }));
    guides.forEach(function (gd) {
      o.appendChild(sv('path', { class: 'le-guide', d: gd[0] === 'x' ? 'M' + gd[1] + ' -20V532' : 'M-20 ' + gd[1] + 'H532', 'stroke-width': k }));
    });
    var ly = selLayer();
    if (!ly || ly.hidden || !S.good) return;
    var pts = corners(ly);
    o.appendChild(sv('polygon', { class: 'le-box', points: pts.map(function (p) { return p.join(','); }).join(' '), 'stroke-width': 1.5 * k }));
    if (ly.locked) return;
    var hs = 9 * k;
    HANDLES.forEach(function (hd) {
      var p = handlePoint(ly, hd);
      o.appendChild(sv('rect', { class: 'le-h', 'data-h': hd.join(','), x: p[0] - hs / 2, y: p[1] - hs / 2, width: hs, height: hs, 'stroke-width': 1.5 * k,
        style: 'cursor:' + handleCursor(ly, hd) }));
    });
    var top = handlePoint(ly, [0, -1]), c = [ly.x, ly.y], dir = [top[0] - c[0], top[1] - c[1]], len = Math.hypot(dir[0], dir[1]) || 1;
    var rp = [top[0] + dir[0] / len * 28 * k, top[1] + dir[1] / len * 28 * k];
    o.appendChild(sv('path', { class: 'le-box', d: 'M' + top.join(' ') + 'L' + rp.join(' '), 'stroke-width': 1.5 * k }));
    o.appendChild(sv('circle', { class: 'le-h le-rot', 'data-h': 'rot', cx: rp[0], cy: rp[1], r: 6 * k, 'stroke-width': 1.5 * k }));
    o.appendChild(sv('circle', { class: 'le-origin', cx: ly.x, cy: ly.y, r: 3 * k }));
  }
  var HANDLES = [[-1, -1], [0, -1], [1, -1], [1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0]];
  function handlePoint(ly, hd) {
    var b = localBox(ly), x = hd[0] < 0 ? b[0] : hd[0] > 0 ? b[2] : (b[0] + b[2]) / 2, y = hd[1] < 0 ? b[1] : hd[1] > 0 ? b[3] : (b[1] + b[3]) / 2;
    return apply(matrixOf(ly), x, y);
  }
  function handleCursor(ly, hd) {
    var a = (Math.atan2(hd[1], hd[0]) * 180 / Math.PI + ly.rot + 360) % 180;
    return ['ew-resize', 'nwse-resize', 'ns-resize', 'nesw-resize'][Math.round(a / 45) % 4];
  }

  /* ------------------------------------------------------------------ canvas interaction */
  var dragging = null, guides = [];
  function toCanvas(e) {
    var m = els.overlay.getScreenCTM();
    if (!m) return [0, 0];
    var p = els.overlay.createSVGPoint();
    p.x = e.clientX; p.y = e.clientY;
    p = p.matrixTransform(m.inverse());
    return [p.x, p.y];
  }
  function layerAt(e) {
    var hits = document.elementsFromPoint ? document.elementsFromPoint(e.clientX, e.clientY) : [e.target];
    for (var i = 0; i < hits.length; i++) {
      var g = hits[i].closest && hits[i].closest('[data-l]');
      if (g && els.art.contains(g)) {
        var ly = S.doc.layers[+g.getAttribute('data-l')];
        if (ly && !ly.locked) return ly;
      }
    }
    return null;
  }
  function wireCanvas() {
    els.canvas.addEventListener('pointerdown', function (e) {
      if (e.button !== 0) return;
      els.canvas.focus({ preventScroll: true });
      var p = toCanvas(e), hd = e.target.getAttribute && e.target.getAttribute('data-h'), ly = selLayer();
      if (hd && ly) {
        dragging = { mode: hd === 'rot' ? 'rot' : 'scale', hd: hd === 'rot' ? null : hd.split(',').map(Number), p0: p, ly0: clone(ly), box: localBox(ly) };
      } else {
        var hit = layerAt(e);
        if (!hit && ly && !ly.locked && insideBox(ly, p)) hit = ly;
        if (!hit) { S.sel = null; refresh(true); return; }
        if (hit.id !== S.sel) { S.sel = hit.id; renderList(); renderProps(); drawOverlay(); }
        dragging = { mode: 'move', p0: p, ly0: clone(hit) };
      }
      els.canvas.setPointerCapture(e.pointerId);
      e.preventDefault();
    });
    els.canvas.addEventListener('pointermove', function (e) {
      if (!dragging) return;
      var ly = selLayer();
      if (!ly) return;
      var p = toCanvas(e), d = dragging, o = d.ly0;
      guides = [];
      if (d.mode === 'move') {
        var dx = p[0] - d.p0[0], dy = p[1] - d.p0[1];
        if (e.shiftKey) { if (Math.abs(dx) > Math.abs(dy)) dy = 0; else dx = 0; }
        var nx = o.x + dx, ny = o.y + dy;
        if (S.snap && !e.altKey) { nx = snapTo(nx, 'x', ly); ny = snapTo(ny, 'y', ly); }
        ly.x = r3(clamp(nx, -512, 1024)); ly.y = r3(clamp(ny, -512, 1024));
      } else if (d.mode === 'rot') {
        var a0 = Math.atan2(d.p0[1] - o.y, d.p0[0] - o.x), a1 = Math.atan2(p[1] - o.y, p[0] - o.x);
        var r = o.rot + (a1 - a0) * 180 / Math.PI;
        if (e.shiftKey) r = Math.round(r / 15) * 15;
        else if (S.snap && Math.abs(r - Math.round(r / 45) * 45) < 3) r = Math.round(r / 45) * 45;
        r = ((r + 180) % 360 + 360) % 360 - 180;
        ly.rot = r3(r);
      } else {
        var hd = d.hd, b = d.box, a = o.rot * LD.DEG, c = Math.cos(a), s = Math.sin(a);
        var vx = p[0] - o.x, vy = p[1] - o.y, lx = c * vx + s * vy, ly2 = -s * vx + c * vy;     // into the layer's turned frame
        var hx = hd[0] < 0 ? b[0] : hd[0] > 0 ? b[2] : 0, hy = hd[1] < 0 ? b[1] : hd[1] > 0 ? b[3] : 0;
        var sx = o.sx, sy = o.sy;
        if (hd[0] && hd[1] && !e.shiftKey) {
          var ux = hx * o.sx, uy = hy * o.sy, k = (lx * ux + ly2 * uy) / (ux * ux + uy * uy || 1);
          sx = o.sx * k; sy = o.sy * k;
        } else {
          if (hd[0] && Math.abs(hx) > 0.5) sx = lx / hx;
          if (hd[1] && Math.abs(hy) > 0.5) sy = ly2 / hy;
        }
        ly.sx = r3(keepSign(sx)); ly.sy = r3(keepSign(sy));
      }
      syncProps();
      renderSoon();
    });
    function end() {
      if (!dragging) return;
      dragging = null; guides = [];
      commit();
      refresh(false);
    }
    els.canvas.addEventListener('pointerup', end);
    els.canvas.addEventListener('pointercancel', end);
    els.canvas.addEventListener('lostpointercapture', end);
    els.canvas.addEventListener('dblclick', function (e) {
      var ly = layerAt(e);
      if (!ly) return;
      if (ly.kind === 'text') { var f = q('[data-field="text"]', els.props); if (f) { f.focus(); f.select(); } }
      else if (ly.kind === 'shape' || ly.kind === 'icon') openLibrary(ly.kind, ly.id);
    });
    window.addEventListener('resize', function () { drawOverlay(); });
    document.addEventListener('keydown', onKey);
  }
  function keepSign(v) { var a = clamp(Math.abs(v), 0.02, 16); return v < 0 ? -a : a; }
  function insideBox(ly, p) {
    var b = localBox(ly), m = matrixOf(ly), det = m[0] * m[3] - m[1] * m[2];
    if (!det) return false;
    var x = p[0] - m[4], y = p[1] - m[5], lx = (m[3] * x - m[2] * y) / det, ly2 = (-m[1] * x + m[0] * y) / det;
    return lx >= b[0] && lx <= b[2] && ly2 >= b[1] && ly2 <= b[3];
  }
  function snapTo(v, axis, self) {
    var k = 512 / (els.canvas.clientWidth || 512), tol = 6 * k, best = null;
    var targets = [256, 128, 384];
    S.doc.layers.forEach(function (l) { if (l !== self && !l.hidden) targets.push(axis === 'x' ? l.x : l.y); });
    targets.forEach(function (tv) { if (Math.abs(v - tv) <= tol && (best === null || Math.abs(v - tv) < Math.abs(v - best))) best = tv; });
    if (best === null) return v;
    guides.push([axis, best]);
    return best;
  }
  function typing(e) {
    var tg = e.target, tn = tg && tg.tagName;
    return tn === 'INPUT' || tn === 'TEXTAREA' || tn === 'SELECT' || (tg && tg.isContentEditable);
  }
  function onKey(e) {
    if (q('[data-le-pane="design"]').hidden || document.querySelector('dialog[open]')) return;
    var mod = e.ctrlKey || e.metaKey;
    if (mod && !typing(e) && (e.key === 'z' || e.key === 'Z')) { e.preventDefault(); if (e.shiftKey) redo(); else undo(); return; }
    if (mod && !typing(e) && (e.key === 'y' || e.key === 'Y')) { e.preventDefault(); redo(); return; }
    if (typing(e)) return;
    var ly = selLayer();
    if (!ly) return;
    if (mod && (e.key === 'd' || e.key === 'D')) { e.preventDefault(); duplicate(); return; }
    if (e.key === 'Delete' || e.key === 'Backspace') { e.preventDefault(); removeSel(); return; }
    if (e.key === ']') { e.preventDefault(); moveSel(1); return; }
    if (e.key === '[') { e.preventDefault(); moveSel(-1); return; }
    if (e.key === 'Escape') { S.sel = null; refresh(true); return; }
    var step = e.shiftKey ? 10 : 1, moved = true;
    if (ly.locked) return;
    if (e.key === 'ArrowLeft') ly.x = r3(clamp(ly.x - step, -512, 1024));
    else if (e.key === 'ArrowRight') ly.x = r3(clamp(ly.x + step, -512, 1024));
    else if (e.key === 'ArrowUp') ly.y = r3(clamp(ly.y - step, -512, 1024));
    else if (e.key === 'ArrowDown') ly.y = r3(clamp(ly.y + step, -512, 1024));
    else moved = false;
    if (moved) { e.preventDefault(); syncProps(); renderSoon(); commitSoon(); }
  }

  /* ------------------------------------------------------------------ layer operations */
  function defaultsFor(kind) {
    var c = accent();
    return {
      shape: { fill: { type: 'solid', c: '#23272e', a: 1 }, stroke: { w: 8, c: c, a: 1, align: 'inside', join: 'round' } },
      icon: { sx: 0.6, sy: 0.6, fill: { type: 'solid', c: c, a: 1 }, stroke: { w: 0, c: '#000000', a: 1, align: 'center', join: 'round' } }
    }[kind];
  }
  function insertLayer(ly) {
    var i = indexOf(S.sel), at = i < 0 ? S.doc.layers.length : i + 1, sel = S.doc.layers[i];
    if (sel && sel.group) ly.group = sel.group;            // added inside the selected layer's group, so groups stay together
    S.doc.layers.splice(at, 0, ly);
    S.sel = ly.id;
    commit();
    refresh(true);
  }
  function addLayer(kind, ref) {
    if (S.doc.layers.length >= LD.LIMITS.MAX_LAYERS) return flash(t('layersN', { n: S.doc.layers.length, m: LD.LIMITS.MAX_LAYERS }));
    var ly = Object.assign({ id: newId(kind[0]), kind: kind, name: '', group: null, hidden: false, locked: false, clip: false, x: 256, y: 256, sx: 1, sy: 1,
      rot: 0, skx: 0, sky: 0, opacity: 1, blend: 'normal', repeat: null, fx: {}, ref: ref }, clone(defaultsFor(kind)));
    insertLayer(ly);
  }
  function addText() {
    if (S.doc.layers.length >= LD.LIMITS.MAX_LAYERS) return flash(t('layersN', { n: S.doc.layers.length, m: LD.LIMITS.MAX_LAYERS }));
    var n = S.doc.layers.filter(function (l) { return l.kind === 'text'; }).length;
    if (n >= LD.LIMITS.MAX_TEXT_LAYERS) return flash(t('textsN', { n: n, m: LD.LIMITS.MAX_TEXT_LAYERS }));
    insertLayer({ id: newId('t'), kind: 'text', name: '', group: null, hidden: false, locked: false, clip: false, x: 256, y: 256, sx: 1, sy: 1, rot: 0, skx: 0, sky: 0,
      opacity: 1, blend: 'normal', repeat: null, fx: {}, text: fitText(S.clan ? S.clan.tag : t('newText'), 'black-ops-one'), font: 'black-ops-one', size: 96, spacing: 4, arc: 0,
      fill: { type: 'solid', c: '#ffffff', a: 1 }, stroke: { w: 0, c: '#000000', a: 1, align: 'outside', join: 'round' } });
  }
  function addLine() {
    if (S.doc.layers.length >= LD.LIMITS.MAX_LAYERS) return flash(t('layersN', { n: S.doc.layers.length, m: LD.LIMITS.MAX_LAYERS }));
    insertLayer({ id: newId('n'), kind: 'line', name: '', group: null, hidden: false, locked: false, clip: false, x: 256, y: 256, sx: 1, sy: 1, rot: 0, skx: 0, sky: 0,
      opacity: 1, blend: 'normal', repeat: null, fx: {}, line: { type: 'straight', len: 256, bend: 90, teeth: 8, amp: 24 },
      stroke: { w: 8, c: accent(), a: 1, align: 'center', join: 'round' }, cap: 'round' });
  }
  function fitText(s, font) {
    var g = S.lib.fonts[font] ? S.lib.fonts[font].g : {};
    var out = Array.from(String(s || '')).filter(function (ch) { return Object.prototype.hasOwnProperty.call(g, ch); }).join('').trim();
    return (out || t('newText')).slice(0, LD.LIMITS.TEXT_MAX);
  }
  function duplicate() {
    var ly = selLayer();
    if (!ly) return;
    if (S.doc.layers.length >= LD.LIMITS.MAX_LAYERS) return flash(t('layersN', { n: S.doc.layers.length, m: LD.LIMITS.MAX_LAYERS }));
    if (ly.kind === 'text' && S.doc.layers.filter(function (l) { return l.kind === 'text'; }).length >= LD.LIMITS.MAX_TEXT_LAYERS) {
      return flash(t('textsN', { n: LD.LIMITS.MAX_TEXT_LAYERS, m: LD.LIMITS.MAX_TEXT_LAYERS }));
    }
    var c = clone(ly);
    c.id = newId(ly.kind[0]);
    c.x = r3(clamp(c.x + 16, -512, 1024)); c.y = r3(clamp(c.y + 16, -512, 1024));
    c.locked = false;
    insertLayer(c);
  }
  function removeSel() {
    var i = indexOf(S.sel);
    if (i < 0 || S.doc.layers.length <= 1) return;
    S.doc.layers.splice(i, 1);
    if (S.doc.layers[i] && S.doc.layers[i].clip && (i === 0 || S.doc.layers[i - 1].kind === 'line')) S.doc.layers[i].clip = false;
    tidyGroups();
    var next = S.doc.layers[Math.max(0, i - 1)];
    S.sel = next ? next.id : null;
    commit();
    refresh(true);
  }
  function tidyGroups() {
    var used = {};
    S.doc.layers.forEach(function (l) { if (l.group) used[l.group] = 1; });
    S.doc.groups = S.doc.groups.filter(function (g) { return used[g.id]; });
  }
  /* one step up (dir 1) or down (-1) the stack. A layer at the edge of its group first leaves the group, and a layer
     next to a group first joins it, so a group's layers always sit together. */
  function stepLayer(i, dir) {
    var L = S.doc.layers, ly = L[i], j = i + dir, nb = L[j];
    if (!nb) {
      if (ly.group) { ly.group = null; return i; }
      return -1;
    }
    if (ly.group !== nb.group) {
      if (ly.group) ly.group = null;
      else ly.group = nb.group;
      return i;
    }
    L[i] = nb; L[j] = ly;
    return j;
  }
  function fixClips() {
    S.doc.layers.forEach(function (l, i) { if (l.clip && (i === 0 || S.doc.layers[i - 1].kind === 'line')) l.clip = false; });
  }
  function moveSel(dir) {
    var i = indexOf(S.sel);
    if (i < 0) return;
    if (stepLayer(i, dir) < 0) return;
    fixClips(); tidyGroups();
    commit(); refresh(false);
  }
  function moveTo(id, target) {
    var i = indexOf(id), guard = 0;
    if (i < 0) return;
    while (i !== target && guard++ < 200) {
      var n = stepLayer(i, target > i ? 1 : -1);
      if (n < 0) break;
      i = n;
    }
    fixClips(); tidyGroups();
    commit(); refresh(false);
  }
  function groupSel() {
    var ly = selLayer();
    if (!ly) return;
    if (ly.group) {                                     // ungroup the whole group
      var g = ly.group;
      S.doc.layers.forEach(function (l) { if (l.group === g) l.group = null; });
      tidyGroups();
    } else {
      if (S.doc.groups.length >= LD.LIMITS.MAX_GROUPS) return;
      var id = newId('g');
      S.doc.groups.push({ id: id, name: t('groupN', { n: S.doc.groups.length + 1 }), hidden: false, opacity: 1 });
      ly.group = id;
    }
    commit(); refresh(true);
  }
  var flashTimer = 0;
  function flash(msg) {
    els.err.hidden = false; els.err.textContent = msg;
    clearTimeout(flashTimer);
    flashTimer = setTimeout(function () { els.err.hidden = !S.error; els.err.textContent = S.error; }, 3500);
  }
  function updateTools() {
    if (!els.undo) return;
    els.undo.disabled = S.hi <= 0; els.redo.disabled = S.hi >= S.hist.length - 1;
    var ly = selLayer(), i = indexOf(S.sel);
    [els.lUp, els.lDown, els.lDup, els.lDel, els.lGroup].forEach(function (b) { b.disabled = !ly; });
    if (ly) {
      els.lDel.disabled = S.doc.layers.length <= 1;
      els.lUp.disabled = i === S.doc.layers.length - 1 && !ly.group;
      els.lDown.disabled = i === 0 && !ly.group;
      els.lGroup.title = els.lGroup.ariaLabel = ly.group ? t('ungroup') : t('group');
      els.lGroup.setAttribute('aria-label', els.lGroup.title);
      els.lGroup.disabled = !ly.group && S.doc.groups.length >= LD.LIMITS.MAX_GROUPS;
    }
    var texts = S.doc.layers.filter(function (l) { return l.kind === 'text'; }).length;
    els.addText.disabled = texts >= LD.LIMITS.MAX_TEXT_LAYERS;
    els.count.textContent = t('layersN', { n: S.doc.layers.length, m: LD.LIMITS.MAX_LAYERS });
  }

  /* ------------------------------------------------------------------ the layer list */
  var dragRow = null;
  function renderList() {
    var list = els.list;
    list.innerHTML = '';
    var L = S.doc.layers, groups = {};
    S.doc.groups.forEach(function (g) { groups[g.id] = g; });
    var lastGroup;
    for (var i = L.length - 1; i >= 0; i--) {
      var ly = L[i];
      if (ly.group && ly.group !== lastGroup) list.appendChild(groupRow(groups[ly.group]));
      lastGroup = ly.group;
      list.appendChild(layerRow(ly, i));
    }
    var cur = q('.le-row.on', list);
    if (cur && cur.scrollIntoView && list.scrollHeight > list.clientHeight) cur.scrollIntoView({ block: 'nearest' });
    updateThumbs();
  }
  function groupRow(g) {
    var li = h('li', { class: 'le-grp' + (g.hidden ? ' off' : ''), role: 'presentation' });
    li.appendChild(iconBtn(g.hidden ? 'eyeOff' : 'eye', g.hidden ? t('show') : t('hide'), function () { g.hidden = !g.hidden; commit(); refresh(false); }));
    li.appendChild(h('span', { class: 'le-grp-name', text: g.name || t('secGroup') }));
    return li;
  }
  function layerRow(ly, i) {
    var on = ly.id === S.sel;
    var li = h('li', { class: 'le-row' + (on ? ' on' : '') + (ly.hidden ? ' off' : '') + (ly.group ? ' in' : '') + (ly.clip ? ' clip' : ''),
      role: 'option', 'aria-selected': on ? 'true' : 'false', draggable: 'true', 'data-id': ly.id });
    li.appendChild(h('span', { class: 'le-grip', html: ico('grip'), 'aria-hidden': 'true' }));
    if (ly.clip) li.appendChild(h('span', { class: 'le-clip', html: ico('clipped'), title: t('clip') }));
    li.appendChild(h('img', { class: 'le-thumb', alt: '', 'data-thumb': ly.id, width: '28', height: '28' }));
    li.appendChild(h('span', { class: 'le-name' }, [h('b', { text: layerName(ly) }), h('small', { text: t('kind_' + ly.kind) })]));
    li.appendChild(iconBtn(ly.hidden ? 'eyeOff' : 'eye', ly.hidden ? t('show') : t('hide'), function (e) {
      e.stopPropagation(); ly.hidden = !ly.hidden; commit(); refresh(false);
    }, { class: 'le-ib' + (ly.hidden ? ' act' : '') }));
    li.appendChild(iconBtn(ly.locked ? 'lock' : 'unlock', ly.locked ? t('unlock') : t('lock'), function (e) {
      e.stopPropagation(); ly.locked = !ly.locked; commit(); refresh(false);
    }, { class: 'le-ib' + (ly.locked ? ' act' : '') }));
    li.addEventListener('click', function () { if (S.sel !== ly.id) { S.sel = ly.id; refresh(true); } });
    li.addEventListener('dragstart', function (e) { dragRow = ly.id; li.classList.add('drag'); try { e.dataTransfer.setData('text/plain', ly.id); e.dataTransfer.effectAllowed = 'move'; } catch (x) { /* old browsers */ } });
    li.addEventListener('dragend', function () { dragRow = null; li.classList.remove('drag'); });
    li.addEventListener('dragover', function (e) { if (dragRow && dragRow !== ly.id) { e.preventDefault(); li.classList.add('over'); } });
    li.addEventListener('dragleave', function () { li.classList.remove('over'); });
    li.addEventListener('drop', function (e) { e.preventDefault(); li.classList.remove('over'); if (dragRow && dragRow !== ly.id) moveTo(dragRow, indexOf(ly.id)); });
    return li;
  }
  var thumbTimer = 0;
  function updateThumbs() {
    clearTimeout(thumbTimer);
    thumbTimer = setTimeout(function () {
      if (!S.good) return;
      qa('[data-thumb]', els.list).forEach(function (img) {
        var ly = null;
        S.good.layers.forEach(function (l) { if (l.id === img.getAttribute('data-thumb')) ly = l; });
        if (!ly) return;
        var one = clone(ly);
        one.hidden = false; one.clip = false; one.group = null;
        var src;
        try { src = svgURL(LD.svg({ v: 1, lib: S.good.lib, groups: [], layers: [one] }, S.libs)); } catch (e) { return; }
        if (img.getAttribute('src') !== src) img.setAttribute('src', src);
      });
    }, 60);
  }

  /* ------------------------------------------------------------------ the properties panel */
  function getPath(o, path) { return path.split('.').reduce(function (v, k) { return v === null || v === undefined ? undefined : v[k]; }, o); }
  function setPath(o, path, v) {
    var ks = path.split('.'), last = ks.pop();
    ks.forEach(function (k) { if (o[k] === null || typeof o[k] !== 'object') o[k] = {}; o = o[k]; });
    o[last] = v;
  }
  function changed(structural) {
    if (structural) { commit(); refresh(true); return; }
    renderSoon(); commitSoon();
    renderListSoon();
  }
  var listTimer = 0;
  function renderListSoon() { clearTimeout(listTimer); listTimer = setTimeout(renderList, 250); }

  function section(title, open, body) {
    var d = h('details', { class: 'le-sec', open: open });
    d.appendChild(h('summary', { text: title }));
    var b = h('div', { class: 'le-sec-body' });
    body.forEach(function (x) { if (x) b.appendChild(x); });
    d.appendChild(b);
    return d;
  }
  function field(label, ctl, cls) { return h('label', { class: 'le-field' + (cls ? ' ' + cls : '') }, [h('span', { text: label }), ctl]); }
  /* a slider with a number box; obj is the layer (or a part of it), path inside it */
  function numCtl(obj, path, lo, hi, step, label, opts) {
    opts = opts || {};
    var k = opts.k || 1;                                      // shown value = stored value * k (percent fields)
    var shown = function () { var v = getPath(obj, path); return (opts.abs ? Math.abs(v) : v) * k; };
    var sync = obj === selLayer() ? path : null;            // kept up to date while the layer is dragged
    var range = h('input', { type: 'range', min: lo * k, max: hi * k, step: step, value: shown(), 'aria-label': label, 'data-sync': sync, 'data-k': k, 'data-abs': opts.abs });
    var box = h('input', { type: 'number', min: lo * k, max: hi * k, step: step, value: +shown().toFixed(2), 'aria-label': label, 'data-sync': sync, 'data-k': k, 'data-abs': opts.abs, class: 'le-num' });
    function set(v, from) {
      v = parseFloat(v);
      if (!isFinite(v)) return;
      v = clamp(v, lo * k, hi * k) / k;
      if (opts.int) v = Math.round(v);
      if (opts.before) v = opts.before(v);
      setPath(obj, path, r3(v));
      if (from !== range) range.value = shown();
      if (from !== box) box.value = +shown().toFixed(2);
      if (opts.after) opts.after(v);
      changed(false);
    }
    range.addEventListener('input', function () { set(range.value, range); });
    box.addEventListener('input', function () { if (box.value !== '' && box.value !== '-') set(box.value, box); });
    box.addEventListener('change', function () { box.value = +shown().toFixed(2); });
    range.addEventListener('dblclick', function () { if (opts.reset !== undefined) set(opts.reset * k); });
    return h('div', { class: 'le-field le-numf' }, [h('span', { text: label }), h('div', { class: 'le-nr' }, [range, box])]);
  }
  function segCtl(obj, path, options, label, after) {
    var wrap = h('div', { class: 'le-seg', role: 'radiogroup', 'aria-label': label });
    var cur = getPath(obj, path);
    options.forEach(function (o) {
      var b = h('button', { type: 'button', role: 'radio', 'aria-checked': cur === o[0] ? 'true' : 'false', class: cur === o[0] ? 'on' : '', text: o[1],
        onclick: function () { setPath(obj, path, o[0]); if (after) after(o[0]); changed(true); } });
      wrap.appendChild(b);
    });
    return h('div', { class: 'le-field' }, [h('span', { text: label }), wrap]);
  }
  function checkCtl(label, checked, onchange, disabled) {
    var cb = h('input', { type: 'checkbox', checked: checked, disabled: disabled, onchange: function () { onchange(cb.checked); } });
    return h('label', { class: 'le-check' }, [cb, h('span', { text: label })]);
  }
  function docColours() {
    var seen = {}, out = [];
    function add(c) { if (c && /^#[0-9a-f]{6}$/i.test(c) && !seen[c.toLowerCase()]) { seen[c.toLowerCase()] = 1; out.push(c.toLowerCase()); } }
    S.doc.layers.forEach(function (l) {
      var f = l.fill;
      if (f) { add(f.c); add(f.c1); add(f.c2); add(f.c3); (f.stops || []).forEach(function (s) { add(s[1]); }); }
      if (l.stroke) add(l.stroke.c);
      Object.keys(l.fx || {}).forEach(function (k) { add(l.fx[k].c); });
    });
    return out.slice(0, 16);
  }
  /* a colour: the system picker, a hex box, and a palette of the clan colours, basics and colours already in use */
  function colourCtl(obj, path, label) {
    var val = getPath(obj, path) || '#ffffff';
    var pick = h('input', { type: 'color', value: val, 'aria-label': label });
    var hex = h('input', { type: 'text', value: val, maxlength: '7', spellcheck: 'false', class: 'le-hex', 'aria-label': label + ' (' + t('hex') + ')' });
    function set(v) {
      if (!/^#[0-9a-fA-F]{6}$/.test(v)) return;
      v = v.toLowerCase();
      setPath(obj, path, v);
      pick.value = v; hex.value = v; sw.style.background = v;
      changed(false);
    }
    pick.addEventListener('input', function () { set(pick.value); });
    hex.addEventListener('input', function () { var v = hex.value.trim(); if (v[0] !== '#') v = '#' + v; set(v); });
    hex.addEventListener('change', function () { hex.value = getPath(obj, path); });
    var det = h('details', { class: 'le-pal' });
    var sw = h('span', { class: 'le-sw', style: 'background:' + val });
    det.appendChild(h('summary', { title: t('palette'), 'aria-label': t('palette') }, [sw]));
    det.addEventListener('toggle', function () {
      if (!det.open) return;
      qa('details.le-pal[open]').forEach(function (o) { if (o !== det) o.open = false; });
      var body = q('.le-pal-body', det);
      if (body) body.remove();
      body = h('div', { class: 'le-pal-body' });
      [[t('clanColours'), CLAN_COLOURS], [t('basics'), NEUTRALS], [t('used'), docColours()]].forEach(function (grp) {
        if (!grp[1].length) return;
        body.appendChild(h('small', { text: grp[0] }));
        var row = h('div', { class: 'le-pal-row' });
        grp[1].forEach(function (c) {
          row.appendChild(h('button', { type: 'button', class: 'le-pal-c', style: 'background:' + c, title: c, 'aria-label': c, onclick: function () { set(c); det.open = false; } }));
        });
        body.appendChild(row);
      });
      det.appendChild(body);
    });
    return h('div', { class: 'le-field le-colour' }, [h('span', { text: label }), h('div', { class: 'le-cr' }, [det, pick, hex])]);
  }
  function syncProps() {
    var ly = selLayer();
    if (!ly || !els.props) return;
    qa('[data-sync]', els.props).forEach(function (el) {
      if (el === document.activeElement) return;
      var v = getPath(ly, el.getAttribute('data-sync'));
      if (typeof v !== 'number') return;
      if (el.hasAttribute('data-abs')) v = Math.abs(v);
      v *= +el.getAttribute('data-k');
      el.value = el.type === 'number' ? +v.toFixed(2) : v;
    });
  }

  function renderProps() {
    var P = els.props;
    var openSecs = {};
    qa('details.le-sec', P).forEach(function (d) { openSecs[d.getAttribute('data-sec')] = d.open; });
    P.innerHTML = '';
    P.appendChild(h('header', {}, [h('h2', { text: t('props') })]));
    var ly = selLayer();
    if (!ly) { P.appendChild(h('p', { class: 'le-empty', text: t('noSel') })); return; }
    function sec(key, title, dflt, body) {
      var d = section(title, openSecs[key] !== undefined ? openSecs[key] : dflt, body);
      d.setAttribute('data-sec', key);
      P.appendChild(d);
    }
    // the layer itself
    var body = [];
    var name = h('input', { type: 'text', maxlength: String(LD.LIMITS.NAME_MAX), value: ly.name, placeholder: layerName(ly), 'aria-label': t('name'),
      oninput: function () { ly.name = name.value.slice(0, LD.LIMITS.NAME_MAX); changed(false); } });
    body.push(field(t('name'), name));
    if (ly.kind === 'shape' || ly.kind === 'icon') {
      var e = (ly.kind === 'shape' ? S.lib.shapes : S.lib.icons)[ly.ref];
      body.push(h('div', { class: 'le-field' }, [h('span', { text: t('kind_' + ly.kind) }),
        h('button', { type: 'button', class: 'le-pickbtn', onclick: function () { openLibrary(ly.kind, ly.id); } }, [
          h('span', { class: 'le-pick-ico', html: tileSVG(e) }), h('b', { text: e ? e.n : ly.ref }), h('small', { text: t('change') })])]));
    } else if (ly.kind === 'text') {
      var tx = h('input', { type: 'text', value: ly.text, maxlength: String(LD.LIMITS.TEXT_MAX), spellcheck: 'false', 'aria-label': t('text'), 'data-field': 'text',
        oninput: function () { ly.text = tx.value; changed(false); } });
      body.push(field(t('text'), tx));
      var fonts = h('div', { class: 'le-fonts', role: 'radiogroup', 'aria-label': t('font') });
      Object.keys(S.lib.fonts).forEach(function (fid) {
        var f = S.lib.fonts[fid];
        fonts.appendChild(h('button', { type: 'button', role: 'radio', class: 'le-font' + (ly.font === fid ? ' on' : ''), 'aria-checked': ly.font === fid ? 'true' : 'false',
          title: f.n, 'aria-label': f.n, html: fontSample(fid), onclick: function () { ly.font = fid; changed(true); } }));
      });
      body.push(h('div', { class: 'le-field' }, [h('span', { text: t('font') }), fonts]));
      body.push(numCtl(ly, 'size', 8, 512, 1, t('size'), { reset: 96 }));
      body.push(numCtl(ly, 'spacing', -20, 100, 0.5, t('spacing'), { reset: 0 }));
      body.push(numCtl(ly, 'arc', -360, 360, 1, t('arc'), { reset: 0 }));
    } else {
      body.push(segCtl(ly, 'line.type', LD.LINE_TYPES.map(function (v) { return [v, t('ln_' + v)]; }), t('lineType')));
      body.push(numCtl(ly, 'line.len', 8, 1024, 1, t('len'), { reset: 256 }));
      if (ly.line.type === 'arc') body.push(numCtl(ly, 'line.bend', -300, 300, 1, t('bend'), { reset: 90 }));
      if (ly.line.type === 'zigzag') {
        body.push(numCtl(ly, 'line.teeth', 2, 40, 1, t('teeth'), { int: true, reset: 8 }));
        body.push(numCtl(ly, 'line.amp', 2, 128, 1, t('amp'), { reset: 24 }));
      }
      body.push(segCtl(ly, 'cap', LD.CAPS.map(function (v) { return [v, t('cap_' + v)]; }), t('cap')));
    }
    sec('layer', t('secLayer') + ': ' + t('kind_' + ly.kind), true, body);

    // position and size
    var ratio = Math.abs(ly.sx) / Math.abs(ly.sy);
    var keep = S.keepRatio !== false;
    var tbody = [
      h('div', { class: 'le-two' }, [numCtl(ly, 'x', -512, 1024, 1, t('x'), { reset: 256 }), numCtl(ly, 'y', -512, 1024, 1, t('y'), { reset: 256 })]),
      numCtl(ly, 'sx', 0.02, 16, 1, t('w') + ' %', { k: 100, reset: 1, abs: true, before: function (v) { return ly.sx < 0 ? -v : v; },
        after: function (v) { if (keep) { ly.sy = r3(keepSign((ly.sy < 0 ? -1 : 1) * Math.abs(v) / ratio)); syncProps(); } } }),
      numCtl(ly, 'sy', 0.02, 16, 1, t('h') + ' %', { k: 100, reset: 1, abs: true, before: function (v) { return ly.sy < 0 ? -v : v; },
        after: function (v) { if (keep) { ly.sx = r3(keepSign((ly.sx < 0 ? -1 : 1) * Math.abs(v) * ratio)); syncProps(); } } }),
      checkCtl(t('keepRatio'), keep, function (v) { S.keepRatio = v; renderProps(); }),
      numCtl(ly, 'rot', -180, 180, 1, t('rot') + ' °', { reset: 0 }),
      h('div', { class: 'le-two' }, [numCtl(ly, 'skx', -60, 60, 1, t('skx') + ' °', { reset: 0 }), numCtl(ly, 'sky', -60, 60, 1, t('sky') + ' °', { reset: 0 })]),
      h('div', { class: 'le-acts' }, [
        iconBtn('flipH', t('flipH'), function () { ly.sx = -ly.sx; changed(true); }),
        iconBtn('flipV', t('flipV'), function () { ly.sy = -ly.sy; changed(true); }),
        iconBtn('centreH', t('centreH'), function () { ly.x = 256; changed(true); }),
        iconBtn('centreV', t('centreV'), function () { ly.y = 256; changed(true); }),
        h('button', { type: 'button', class: 'btn le-small', text: t('reset'), onclick: function () {
          Object.assign(ly, { x: 256, y: 256, sx: ly.kind === 'icon' ? 0.6 : 1, sy: ly.kind === 'icon' ? 0.6 : 1, rot: 0, skx: 0, sky: 0 }); changed(true);
        } })])
    ];
    // the stored sx/sy can be negative (flipped); the sliders show the size and keep the sign
    sec('transform', t('secTransform'), true, tbody);

    if (ly.kind !== 'line') sec('fill', t('secFill'), true, fillEditor(ly));
    sec('stroke', t('secStroke'), ly.kind === 'line', strokeEditor(ly));
    sec('fx', t('secFx'), false, fxEditor(ly));
    sec('repeat', t('secRepeat'), false, repeatEditor(ly));
    var i = indexOf(ly.id), below = S.doc.layers[i - 1];
    sec('look', t('secLook'), false, [
      numCtl(ly, 'opacity', 0, 1, 1, t('opacity') + ' %', { k: 100, reset: 1 }),
      field(t('blend'), selectCtl(ly, 'blend', LD.BLENDS.map(function (b) { return [b, t('bl_' + b)]; }))),
      checkCtl(t('clip'), ly.clip, function (v) { ly.clip = v; changed(true); }, i === 0 || (below && below.kind === 'line'))
    ]);
    if (ly.group) {
      var g = S.doc.groups.filter(function (x) { return x.id === ly.group; })[0];
      if (g) {
        var gn = h('input', { type: 'text', value: g.name, maxlength: String(LD.LIMITS.NAME_MAX), 'aria-label': t('groupName'),
          oninput: function () { g.name = gn.value.slice(0, LD.LIMITS.NAME_MAX); changed(false); } });
        sec('group', t('secGroup'), true, [field(t('groupName'), gn), numCtl(g, 'opacity', 0, 1, 1, t('opacity') + ' %', { k: 100, reset: 1 }),
          checkCtl(t('hide'), g.hidden, function (v) { g.hidden = v; changed(true); }),
          h('button', { type: 'button', class: 'btn le-small', text: t('leaveGroup'), onclick: function () { leaveGroup(ly); } })]);
      }
    }
  }
  function leaveGroup(ly) {
    // step out at the nearer edge of the group so the rest stays together
    var i = indexOf(ly.id), g = ly.group, top = i, bottom = i;
    while (S.doc.layers[top + 1] && S.doc.layers[top + 1].group === g) top++;
    while (S.doc.layers[bottom - 1] && S.doc.layers[bottom - 1].group === g) bottom--;
    var L = S.doc.layers;
    L.splice(i, 1);
    ly.group = null;
    if (top - i <= i - bottom) L.splice(top, 0, ly); else L.splice(bottom, 0, ly);
    fixClips(); tidyGroups();
    commit(); refresh(true);
  }
  function selectCtl(obj, path, options) {
    var s = h('select', { onchange: function () { setPath(obj, path, s.value); changed(true); } });
    options.forEach(function (o) { s.appendChild(h('option', { value: o[0], text: o[1], selected: getPath(obj, path) === o[0] })); });
    return s;
  }

  function darker(c, k) {
    var n = parseInt(c.slice(1), 16), r = n >> 16, g = (n >> 8) & 255, b = n & 255;
    function f(v) { return Math.round(clamp(v * k, 0, 255)); }
    return '#' + ((1 << 24) + (f(r) << 16) + (f(g) << 8) + f(b)).toString(16).slice(1);
  }
  function mainColour(fill) {
    // called after the type has already changed, so look at what the old fill actually holds
    if (!fill) return accent();
    if (fill.c) return fill.c;
    if (fill.stops && fill.stops.length) return fill.stops[0][1];
    if (fill.c1) return fill.c1;
    return accent();
  }
  function fillEditor(ly) {
    var f = ly.fill, out = [];
    out.push(segCtl(ly, 'fill.type', ['solid', 'linear', 'radial', 'pattern', 'none'].map(function (v) { return [v, t('ft_' + v)]; }), t('secFill'), function (type) {
      var c = mainColour(f), c2 = f.stops ? f.stops[f.stops.length - 1][1] : darker(c, 0.45);
      if (type === 'solid') ly.fill = { type: 'solid', c: c, a: 1 };
      else if (type === 'linear') ly.fill = { type: 'linear', angle: 90, stops: f.stops ? clone(f.stops) : [[0, c, 1], [1, c2, 1]] };
      else if (type === 'radial') ly.fill = { type: 'radial', cx: 0.5, cy: 0.4, r: 0.6, stops: f.stops ? clone(f.stops) : [[0, c, 1], [1, c2, 1]] };
      else if (type === 'pattern') ly.fill = { type: 'pattern', ref: 'camo-woodland', scale: 1, rot: 0, c1: '#4f5b3a', c2: '#2b3320', c3: '#a59a6a' };
      else ly.fill = { type: 'none' };
    }));
    if (f.type === 'solid') {
      out.push(colourCtl(ly, 'fill.c', t('colour')));
      out.push(numCtl(ly, 'fill.a', 0, 1, 1, t('opacity') + ' %', { k: 100, reset: 1 }));
    } else if (f.type === 'linear' || f.type === 'radial') {
      if (f.type === 'linear') {
        out.push(numCtl(ly, 'fill.angle', -360, 360, 1, t('angle') + ' °', { reset: 90 }));
      } else {
        out.push(h('div', { class: 'le-two' }, [numCtl(ly, 'fill.cx', 0, 1, 1, t('cx') + ' %', { k: 100, reset: 0.5 }), numCtl(ly, 'fill.cy', 0, 1, 1, t('cy') + ' %', { k: 100, reset: 0.5 })]));
        out.push(numCtl(ly, 'fill.r', 0.05, 1.5, 1, t('radius') + ' %', { k: 100, reset: 0.5 }));
      }
      out.push(gradientBar(f));
      var stops = h('div', { class: 'le-stops', role: 'group', 'aria-label': t('stops') });
      f.stops.forEach(function (s, i) {
        var holder = { s: s };
        var row = h('div', { class: 'le-stop' });
        row.appendChild(numCtl(holder, 's.0', 0, 1, 1, '%', { k: 100, after: function () { sortStops(f); } }));
        row.appendChild(colourCtl(holder, 's.1', t('colour')));
        row.appendChild(numCtl(holder, 's.2', 0, 1, 1, t('opacity') + ' %', { k: 100 }));
        if (f.stops.length > 2) row.appendChild(iconBtn('del', t('removeStop'), function () { f.stops.splice(i, 1); changed(true); }));
        stops.appendChild(row);
      });
      out.push(h('div', { class: 'le-field' }, [h('span', { text: t('stops') }), stops]));
      out.push(h('div', { class: 'le-acts' }, [
        h('button', { type: 'button', class: 'btn le-small', text: t('addStop'), disabled: f.stops.length >= 4, onclick: function () {
          var a = f.stops[f.stops.length - 2], b = f.stops[f.stops.length - 1];
          f.stops.splice(f.stops.length - 1, 0, [r3((a[0] + b[0]) / 2), a[1], r3((a[2] + b[2]) / 2)]);
          changed(true);
        } }),
        h('button', { type: 'button', class: 'btn le-small', text: t('reverse'), onclick: function () {
          f.stops = f.stops.map(function (s) { return [r3(1 - s[0]), s[1], s[2]]; }).reverse();
          changed(true);
        } })]));
    } else if (f.type === 'pattern') {
      var grid = h('div', { class: 'le-patterns', role: 'radiogroup', 'aria-label': t('pattern') });
      Object.keys(S.lib.patterns).forEach(function (pid) {
        var p = S.lib.patterns[pid];
        grid.appendChild(h('button', { type: 'button', role: 'radio', class: 'le-pat' + (f.ref === pid ? ' on' : ''), 'aria-checked': f.ref === pid ? 'true' : 'false',
          title: p.n, 'aria-label': p.n, html: patternSVG(pid, f), onclick: function () { f.ref = pid; changed(true); } }));
      });
      out.push(h('div', { class: 'le-field' }, [h('span', { text: t('pattern') }), grid]));
      out.push(numCtl(ly, 'fill.scale', 0.25, 8, 1, t('pscale') + ' %', { k: 100, reset: 1 }));
      out.push(numCtl(ly, 'fill.rot', -360, 360, 1, t('prot') + ' °', { reset: 0 }));
      out.push(colourCtl(ly, 'fill.c1', t('c1')));
      out.push(colourCtl(ly, 'fill.c2', t('c2')));
      if (S.lib.patterns[f.ref] && S.lib.patterns[f.ref].d3) out.push(colourCtl(ly, 'fill.c3', t('c3')));
    }
    return out;
  }
  function sortStops(f) {
    var before = JSON.stringify(f.stops);
    f.stops.sort(function (a, b) { return a[0] - b[0]; });
    if (JSON.stringify(f.stops) !== before) { clearTimeout(sortTimer); sortTimer = setTimeout(function () { renderProps(); }, 600); }
  }
  var sortTimer = 0;
  function gradientBar(f) {
    var css = f.stops.map(function (s) {
      var n = parseInt(s[1].slice(1), 16);
      return 'rgba(' + (n >> 16) + ',' + ((n >> 8) & 255) + ',' + (n & 255) + ',' + s[2] + ') ' + Math.round(s[0] * 100) + '%';
    }).join(', ');
    return h('div', { class: 'le-gbar', style: 'background-image:linear-gradient(90deg,' + css + '),var(--le-checker)', 'aria-hidden': 'true' });
  }
  function patternSVG(pid, f) {
    var p = S.lib.patterns[pid];
    var body = '<rect width="' + p.w + '" height="' + p.h + '" fill="' + f.c1 + '"/><path d="' + p.d + '" fill="' + f.c2 + '"/>' + (p.d3 ? '<path d="' + p.d3 + '" fill="' + f.c3 + '"/>' : '');
    var id = 'lp' + pid.replace(/[^a-z0-9]/g, '');
    return '<svg width="40" height="40" viewBox="0 0 128 128" aria-hidden="true"><defs><pattern id="' + id + '" patternUnits="userSpaceOnUse" width="' + p.w + '" height="' + p.h +
      '">' + body + '</pattern></defs><rect width="128" height="128" fill="url(#' + id + ')"/></svg>';
  }
  function strokeEditor(ly) {
    var out = [], line = ly.kind === 'line';
    out.push(numCtl(ly, 'stroke.w', line ? 1 : 0, 48, 0.5, t('width'), { reset: line ? 8 : 0 }));
    out.push(colourCtl(ly, 'stroke.c', t('colour')));
    out.push(numCtl(ly, 'stroke.a', 0, 1, 1, t('opacity') + ' %', { k: 100, reset: 1 }));
    if (!line) out.push(segCtl(ly, 'stroke.align', LD.ALIGNS.map(function (v) { return [v, t('al_' + v)]; }), t('align')));
    out.push(segCtl(ly, 'stroke.join', LD.JOINS.map(function (v) { return [v, t('jn_' + v)]; }), t('join')));
    return out;
  }
  var FX = {
    shadow: { dx: 6, dy: 6, blur: 8, c: '#000000', a: 0.6 }, glow: { blur: 12, c: '#ffffff', a: 0.8 },
    inner: { dx: 3, dy: 3, blur: 6, c: '#000000', a: 0.5 }, bevel: { depth: 6, angle: 135, a: 0.6 }
  };
  function fxEditor(ly) {
    var out = [];
    ['shadow', 'glow', 'inner', 'bevel'].forEach(function (k) {
      var on = !!ly.fx[k];
      out.push(checkCtl(t('fx_' + k), on, function (v) { if (v) ly.fx[k] = clone(FX[k]); else delete ly.fx[k]; changed(true); }));
      if (!on) return;
      var box = h('div', { class: 'le-fxbox' });
      if (k === 'shadow' || k === 'inner') {
        box.appendChild(h('div', { class: 'le-two' }, [numCtl(ly, 'fx.' + k + '.dx', -64, 64, 1, t('dx'), { reset: FX[k].dx }), numCtl(ly, 'fx.' + k + '.dy', -64, 64, 1, t('dy'), { reset: FX[k].dy })]));
      }
      if (k === 'bevel') {
        box.appendChild(numCtl(ly, 'fx.bevel.depth', 1, 32, 0.5, t('depth'), { reset: 6 }));
        box.appendChild(numCtl(ly, 'fx.bevel.angle', -360, 360, 1, t('angle') + ' °', { reset: 135 }));
      } else {
        box.appendChild(numCtl(ly, 'fx.' + k + '.blur', k === 'glow' ? 1 : 0, 64, 0.5, t('blur'), { reset: FX[k].blur }));
        box.appendChild(colourCtl(ly, 'fx.' + k + '.c', t('colour')));
      }
      box.appendChild(numCtl(ly, 'fx.' + k + '.a', 0, 1, 1, t('opacity') + ' %', { k: 100, reset: FX[k].a }));
      out.push(box);
    });
    return out;
  }
  function repeatEditor(ly) {
    var mode = !ly.repeat ? 'none' : ly.repeat.mode === 'radial' ? 'radial' : ly.repeat.axis === 'x' ? 'mx' : 'my';
    var holder = { m: mode }, out = [];
    out.push(segCtl(holder, 'm', [['none', t('rp_none')], ['mx', t('rp_mx')], ['my', t('rp_my')], ['radial', t('rp_radial')]], t('secRepeat'), function (v) {
      ly.repeat = v === 'none' ? null : v === 'radial' ? { mode: 'radial', n: ly.repeat && ly.repeat.n ? ly.repeat.n : 6 } : { mode: 'mirror', axis: v === 'mx' ? 'x' : 'y' };
    }));
    if (ly.repeat && ly.repeat.mode === 'radial') out.push(numCtl(ly, 'repeat.n', 2, 12, 1, t('copies'), { int: true, reset: 6 }));
    return out;
  }
  function fontSample(fid) {
    var f = S.lib.fonts[fid], name = Array.from(f.n).filter(function (ch) { return f.g[ch]; }).join('');
    var ly = { kind: 'text', text: name, font: fid, size: 100, spacing: 0, arc: 0 };
    var d = new LD.Writer(S.lib).textGeometry(ly)[0][0];
    var b = pathBox(d), w = b[2] - b[0] || 1, hh = b[3] - b[1] || 1;
    return '<svg viewBox="' + (b[0] - 4) + ' ' + (b[1] - 4) + ' ' + (w + 8) + ' ' + (hh + 8) + '" height="22" aria-hidden="true"><path d="' + d + '" fill="currentColor"/></svg>';
  }
  function tileSVG(e) {
    if (!e) return '';
    return '<svg viewBox="0 0 512 512" width="40" height="40" aria-hidden="true"><path d="' + e.d + '" fill="currentColor"' + (e.rule === 'evenodd' ? ' fill-rule="evenodd"' : '') + '/></svg>';
  }

  /* ------------------------------------------------------------------ the library browser */
  var libDlg = null, libState = { kind: 'icon', target: null, cat: '', q: '' };
  function openLibrary(kind, target) {
    libState.kind = kind; libState.target = target; libState.q = '';
    var cur = target ? layerOf(target) : null;
    var table = kind === 'shape' ? S.lib.shapes : S.lib.icons;
    libState.cat = cur && table[cur.ref] ? table[cur.ref].cat : (libState.cats && libState.cats[kind]) || '';
    if (!libDlg) {
      libDlg = h('dialog', { class: 'le-dlg', 'aria-labelledby': 'le-lib-h' });
      libDlg.innerHTML = '<form method="dialog" class="le-dlg-in"><header><h2 id="le-lib-h"></h2><button class="le-ib le-x" value="close" aria-label="' + esc(t('close')) + '">×</button></header>' +
        '<input type="search" class="le-lib-q" aria-label="' + esc(t('search')) + '" placeholder="' + esc(t('search')) + '"><div class="le-cats" role="tablist"></div>' +
        '<div class="le-lib-grid" role="listbox"></div><p class="le-empty" hidden>' + esc(t('noMatch')) + '</p></form>';
      document.body.appendChild(libDlg);
      q('.le-lib-q', libDlg).addEventListener('input', function (e) { libState.q = e.target.value.trim().toLowerCase(); fillLibrary(); });
      libDlg.addEventListener('click', function (e) { if (e.target === libDlg) libDlg.close(); });
    }
    q('#le-lib-h', libDlg).textContent = kind === 'shape' ? t('libTitleShape') : t('libTitleIcon');
    q('.le-lib-q', libDlg).value = '';
    var cats = {};
    Object.keys(table).forEach(function (id) { cats[table[id].cat] = (cats[table[id].cat] || 0) + 1; });
    var bar = q('.le-cats', libDlg);
    bar.innerHTML = '';
    var order = Object.keys(cats).sort(function (a, b) { return (S.lib.categories[a] || a).localeCompare(S.lib.categories[b] || b); });
    if (!libState.cat || !cats[libState.cat]) libState.cat = kind === 'icon' && cats.tactical ? 'tactical' : order[0];
    order.forEach(function (c) {
      bar.appendChild(h('button', { type: 'button', role: 'tab', 'data-cat': c, 'aria-selected': c === libState.cat ? 'true' : 'false', class: c === libState.cat ? 'on' : '',
        text: (S.lib.categories[c] || c) + ' ' + cats[c], onclick: function () { libState.cat = c; libState.q = ''; q('.le-lib-q', libDlg).value = ''; fillLibrary(); } }));
    });
    fillLibrary();
    if (libDlg.showModal) libDlg.showModal(); else libDlg.setAttribute('open', '');
    q('.le-lib-q', libDlg).focus();
  }
  function fillLibrary() {
    var table = libState.kind === 'shape' ? S.lib.shapes : S.lib.icons, grid = q('.le-lib-grid', libDlg);
    qa('.le-cats button', libDlg).forEach(function (b) {
      var on = !libState.q && b.getAttribute('data-cat') === libState.cat;
      b.classList.toggle('on', on); b.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    var cur = libState.target ? layerOf(libState.target) : null;
    var ids = Object.keys(table).filter(function (id) {
      var e = table[id];
      if (libState.q) return e.n.toLowerCase().indexOf(libState.q) >= 0 || id.indexOf(libState.q) >= 0 || (S.lib.categories[e.cat] || '').toLowerCase().indexOf(libState.q) >= 0;
      return e.cat === libState.cat;
    });
    var html = ids.map(function (id) {
      var e = table[id];
      return '<button type="button" role="option" class="le-tile' + (cur && cur.ref === id ? ' on' : '') + '" data-ref="' + esc(id) + '" title="' + esc(e.n) + '" aria-label="' + esc(e.n) + '">' +
        tileSVG(e) + '<span>' + esc(e.n) + '</span></button>';
    }).join('');
    grid.innerHTML = html;
    q('.le-empty', libDlg).hidden = ids.length > 0;
    qa('.le-tile', grid).forEach(function (b) {
      b.addEventListener('click', function () {
        var ref = b.getAttribute('data-ref');
        libState.cats = libState.cats || {};
        libState.cats[libState.kind] = table[ref].cat;
        libDlg.close();
        var ly = libState.target ? layerOf(libState.target) : null;
        if (ly) { ly.ref = ref; ly.name = ''; changed(true); } else addLayer(libState.kind, ref);
      });
    });
  }

  /* ------------------------------------------------------------------ templates */
  function pickRef(table, ids) { for (var i = 0; i < ids.length; i++) if (S.lib[table][ids[i]]) return ids[i]; return Object.keys(S.lib[table])[0]; }
  function L(kind, props) {
    return Object.assign({ kind: kind, name: '', group: null, hidden: false, locked: false, clip: false, x: 256, y: 256, sx: 1, sy: 1, rot: 0, skx: 0, sky: 0,
      opacity: 1, blend: 'normal', repeat: null, fx: {} }, props);
  }
  function solid(c, a) { return { type: 'solid', c: c, a: a === undefined ? 1 : a }; }
  function line(w, c, align, a) { return { w: w, c: c, a: a === undefined ? 1 : a, align: align || 'center', join: 'round' }; }
  function template(name) {
    var c = accent(), dark = '#1b1f26', tag = fitText(S.clan ? S.clan.tag : 'TAG', 'black-ops-one'), cname = S.clan ? S.clan.name : 'CLAN';
    var shadow = { shadow: { dx: 0, dy: 6, blur: 12, c: '#000000', a: 0.55 } };
    var layers = [];
    if (name === 'emblem') return LD.starter(S.server && S.server.starter || {}, CLAN_COLOURS);
    if (name === 'crest') {
      layers = [
        L('shape', { ref: pickRef('shapes', ['shield-heater']), fill: { type: 'linear', angle: 90, stops: [[0, '#2a313c', 1], [1, '#11151b', 1]] }, stroke: line(10, c, 'inside'), fx: shadow }),
        L('shape', { ref: pickRef('shapes', ['frame-shield', 'shield-heater']), sx: 0.82, sy: 0.82, y: 250, fill: { type: 'none' }, stroke: line(4, c, 'center', 0.5) }),
        L('icon', { ref: pickRef('icons', ['wolf-head', 'wolf-howl', 'bear-head', 'eagle-head']), sx: 0.5, sy: 0.5, y: 226, fill: solid(c), fx: { bevel: { depth: 4, angle: 135, a: 0.5 } } }),
        L('text', { text: tag, font: 'black-ops-one', size: 64, spacing: 6, arc: 0, y: 392, fill: solid('#ffffff'), stroke: line(0, '#000000', 'outside') })];
    } else if (name === 'roundel') {
      layers = [
        L('shape', { ref: 'circle', fill: { type: 'radial', cx: 0.5, cy: 0.4, r: 0.65, stops: [[0, '#2d3440', 1], [1, '#0e1116', 1]] }, stroke: line(12, c, 'inside'), fx: shadow }),
        L('shape', { ref: pickRef('shapes', ['ring-thin', 'ring']), sx: 0.52, sy: 0.52, fill: solid(c, 0.8) }),
        L('icon', { ref: pickRef('icons', ['crossed-swords', 'crossed-sabres', 'ak47', 'skull-crossed-bones']), sx: 0.3, sy: 0.3, fill: solid('#ffffff') }),
        L('text', { text: fitText(cname.toUpperCase(), 'oswald'), font: 'oswald', size: 34, spacing: 10, arc: 120, y: 98, fill: solid('#ffffff') }),
        L('text', { text: tag, font: 'oswald', size: 44, spacing: 14, arc: -40, y: 420, fill: solid(c) })];
    } else if (name === 'badge') {
      layers = [
        L('shape', { ref: pickRef('shapes', ['poly-6']), rot: 30, fill: { type: 'pattern', ref: 'carbon', scale: 1, rot: 0, c1: '#1a1d22', c2: '#2a2f37', c3: '#a59a6a' }, stroke: line(14, c, 'inside'), fx: shadow }),
        L('text', { text: tag, font: 'russo-one', size: 150, spacing: 0, arc: 0, y: 256, fill: { type: 'linear', angle: 90, stops: [[0, '#ffffff', 1], [1, c, 1]] },
          stroke: line(6, '#0d1016', 'outside'), fx: { shadow: { dx: 0, dy: 8, blur: 10, c: '#000000', a: 0.6 } } })];
    } else if (name === 'winged') {
      layers = [
        L('shape', { ref: pickRef('shapes', ['wings']), y: 250, fill: { type: 'linear', angle: 90, stops: [[0, '#f2f4f7', 1], [1, '#8a919c', 1]] }, fx: shadow }),
        L('shape', { ref: pickRef('shapes', ['shield-badge', 'shield-round']), sx: 0.42, sy: 0.42, y: 262, fill: solid(dark), stroke: line(8, c, 'inside') }),
        L('icon', { ref: pickRef('icons', ['allied-star', 'star-formation', 'beveled-star']), sx: 0.22, sy: 0.22, y: 250, fill: solid(c) }),
        L('text', { text: tag, font: 'teko', size: 76, spacing: 8, arc: 0, y: 440, fill: solid('#ffffff'), stroke: line(4, '#0d1016', 'outside') })];
    } else if (name === 'laurel') {
      var initial = fitText(tag.charAt(0) || 'A', 'black-ops-one');
      layers = [
        L('shape', { ref: pickRef('shapes', ['laurel']), fill: solid('#c9a227'), fx: { bevel: { depth: 4, angle: 135, a: 0.5 } } }),
        L('shape', { ref: 'circle', sx: 0.5, sy: 0.5, y: 240, fill: solid(dark), stroke: line(8, '#c9a227', 'inside') }),
        L('text', { text: initial, font: 'black-ops-one', size: 170, spacing: 0, arc: 0, y: 240, fill: solid(c) }),
        L('icon', { ref: pickRef('icons', ['allied-star', 'beveled-star']), sx: 0.12, sy: 0.12, y: 418, fill: solid('#c9a227') })];
    } else if (name === 'tactical') {
      layers = [
        L('shape', { ref: pickRef('shapes', ['shield-tactical', 'shield-notched']), fill: { type: 'pattern', ref: 'camo-digital', scale: 1, rot: 0, c1: '#4f5b3a', c2: '#2b3320', c3: '#a59a6a' },
          stroke: line(10, '#0d1016', 'inside'), fx: shadow }),
        L('icon', { ref: pickRef('icons', ['skull-crossed-bones', 'death-skull', 'crowned-skull']), sx: 0.55, sy: 0.55, y: 230, fill: solid('#e8eaef'), fx: { shadow: { dx: 0, dy: 4, blur: 6, c: '#000000', a: 0.7 } } }),
        L('shape', { ref: pickRef('shapes', ['chevron-double', 'chevron']), sx: 0.3, sy: 0.3, y: 410, fill: solid(c) })];
    } else if (name === 'wordmark') {
      layers = [
        L('text', { text: tag, font: 'black-ops-one', size: 170, spacing: 2, arc: 0, y: 236, fill: { type: 'linear', angle: 90, stops: [[0, '#ffffff', 1], [0.55, '#c9ced6', 1], [1, '#7d8592', 1]] },
          stroke: line(6, '#0d1016', 'outside'), fx: { bevel: { depth: 4, angle: 135, a: 0.5 }, shadow: { dx: 0, dy: 8, blur: 10, c: '#000000', a: 0.6 } } }),
        L('line', { line: { type: 'straight', len: 360, bend: 90, teeth: 8, amp: 24 }, stroke: line(10, c), cap: 'square', y: 340 }),
        L('text', { text: fitText(cname.toUpperCase(), 'oswald'), font: 'oswald', size: 40, spacing: 14, arc: 0, y: 392, fill: solid(c) })];
    } else {
      layers = [L('shape', { ref: 'circle', fill: solid(dark), stroke: line(10, c, 'inside') })];
    }
    var n = 0;
    layers.forEach(function (l) { l.id = l.kind[0] + (++n); });
    return { v: 1, lib: 1, groups: [], layers: layers };
  }
  var TEMPLATES = ['emblem', 'crest', 'roundel', 'badge', 'winged', 'laurel', 'tactical', 'wordmark', 'blank'];
  var tplDlg = null;
  function openTemplates() {
    if (!tplDlg) {
      tplDlg = h('dialog', { class: 'le-dlg', 'aria-labelledby': 'le-tpl-h' });
      tplDlg.innerHTML = '<form method="dialog" class="le-dlg-in"><header><h2 id="le-tpl-h">' + esc(t('tplTitle')) + '</h2><button class="le-ib le-x" value="close" aria-label="' +
        esc(t('close')) + '">×</button></header><div class="le-tpls"></div></form>';
      document.body.appendChild(tplDlg);
      tplDlg.addEventListener('click', function (e) { if (e.target === tplDlg) tplDlg.close(); });
    }
    var grid = q('.le-tpls', tplDlg);
    grid.innerHTML = '';
    TEMPLATES.forEach(function (name) {
      var doc = template(name), src = '';
      try { src = svgURL(LD.svg(LD.check(clone(doc), S.libs), S.libs)); } catch (e) { return; }
      grid.appendChild(h('button', { type: 'button', class: 'le-tpl', onclick: function () {
        if (S.dirty && !window.confirm(t('tplAsk'))) return;
        tplDlg.close();
        setDoc(doc);
      } }, [h('img', { src: src, alt: '', width: '120', height: '120' }), h('span', { text: t('tpl_' + name) })]));
    });
    if (tplDlg.showModal) tplDlg.showModal(); else tplDlg.setAttribute('open', '');
  }

  /* ------------------------------------------------------------------ previews and checks */
  function buildPreviews() {
    var pv = els.pv;
    pv.innerHTML = '';
    var sizes = h('div', { class: 'le-sizes' });
    [[128, 'pvLarge'], [64, 'pvMedium'], [32, 'pvSmall']].forEach(function (s) {
      sizes.appendChild(h('figure', {}, [
        h('div', { class: 'le-tiles' }, [h('img', { 'data-pv': '', width: s[0], height: s[0], alt: '', class: 'dark' }), h('img', { 'data-pv': '', width: s[0], height: s[0], alt: '', class: 'light' })]),
        h('figcaption', { text: t(s[1]) + ' · ' + s[0] + ' px' })]));
    });
    els.pixel = h('canvas', { width: '128', height: '128', class: 'le-pixel', 'aria-hidden': 'true' });
    sizes.appendChild(h('figure', {}, [h('div', { class: 'le-tiles' }, [els.pixel]), h('figcaption', { text: t('pvPixel') })]));
    pv.appendChild(sizes);
    var ctx = h('div', { class: 'le-ctx' });
    var tag = S.clan ? S.clan.tag : 'TAG', col = accent();
    ctx.appendChild(h('figure', {}, [h('div', { class: 'cl-card le-card', style: '--cl:' + col }, [
      h('img', { 'data-pv': '', width: '48', height: '48', alt: '' }),
      h('span', { class: 'cl-card-txt' }, [h('b', {}, [h('span', { class: 'cl-tag', style: 'color:' + col, text: '[' + tag + '] ' }), S.clan ? S.clan.name : 'Clan']),
        h('small', { text: S.clan ? (S.clan.members || 1) + ' · ' + (S.clan.region || 'EU') : '' })])]), h('figcaption', { text: t('pvCard') })]));
    ctx.appendChild(h('figure', {}, [h('div', { class: 'le-board' }, [
      h('div', { class: 'le-board-row me' }, [h('img', { 'data-pv': '', width: '20', height: '20', alt: '' }), h('span', { class: 'cl-tag', style: 'color:' + col, text: '[' + tag + ']' }),
        h('span', { text: 'Ravenshaw' }), h('b', { text: '24' })]),
      h('div', { class: 'le-board-row' }, [h('span', { class: 'le-board-gap' }), h('span', { text: 'Kestrel' }), h('b', { text: '19' })]),
      h('div', { class: 'le-board-row me' }, [h('img', { 'data-pv': '', width: '20', height: '20', alt: '' }), h('span', { class: 'cl-tag', style: 'color:' + col, text: '[' + tag + ']' }),
        h('span', { text: 'Holloway' }), h('b', { text: '17' })])]), h('figcaption', { text: t('pvBoard') })]));
    pv.appendChild(ctx);
  }
  function updatePreviews() {
    if (!S.good) return;
    var src = svgURL(LD.svg(S.good, S.libs));
    qa('[data-pv]').forEach(function (img) { if (img.getAttribute('src') !== src) img.setAttribute('src', src); });
    var img = new Image();
    img.onload = function () {
      var small = document.createElement('canvas');
      small.width = small.height = 32;
      var sc = small.getContext('2d'), pc = els.pixel.getContext('2d');
      sc.drawImage(img, 0, 0, 32, 32);
      pc.imageSmoothingEnabled = false;
      pc.clearRect(0, 0, 128, 128);
      pc.drawImage(small, 0, 0, 128, 128);
    };
    img.src = src;
  }
  function updateChecks() {
    var out = [], d = S.good;
    if (d) {
      var visible = d.layers.filter(function (l) { return !l.hidden && !(l.group && d.groups.some(function (g) { return g.id === l.group && g.hidden; })); });
      if (!visible.length) out.push(['bad', t('wEmpty')]);
      var ux0 = 512, uy0 = 512, ux1 = 0, uy1 = 0;
      visible.forEach(function (l) {
        var b = canvasBox(l), nm = layerName(l);
        if (b[2] < 0 || b[0] > 512 || b[3] < 0 || b[1] > 512) out.push(['bad', t('wOutside', { n: nm })]);
        else if (b[0] < -2 || b[1] < -2 || b[2] > 514 || b[3] > 514) out.push(['warn', t('wCut', { n: nm })]);
        ux0 = Math.min(ux0, Math.max(0, b[0])); uy0 = Math.min(uy0, Math.max(0, b[1])); ux1 = Math.max(ux1, Math.min(512, b[2])); uy1 = Math.max(uy1, Math.min(512, b[3]));
        if (l.kind === 'text') {
          var f = S.lib.fonts[l.font], cap = f.cap * l.size / f.upm * Math.abs(l.sy) * 32 / 512;
          if (cap < 3) out.push(['warn', t('wTextSmall', { t: l.text })]);
        }
        if (l.stroke && l.stroke.w > 0 && l.kind !== 'line' && l.stroke.w * 32 / 512 < 0.35) out.push(['info', t('wThin', { n: nm })]);
      });
      if (visible.length && (ux1 - ux0) * (uy1 - uy0) < 512 * 512 * 0.2) out.push(['warn', t('wSmall')]);
      if (JSON.stringify({ doc: d }).length > LD.LIMITS.DOC_MAX) out.unshift(['bad', t('tooBig')]);
    }
    if (S.error) out.unshift(['bad', S.error]);
    els.checks.innerHTML = '';
    if (!out.length) els.checks.appendChild(h('li', { class: 'ok', text: t('allGood') }));
    out.forEach(function (o) { els.checks.appendChild(h('li', { class: o[0], text: o[1] })); });
  }
  function updateSend() {
    if (!els.sendBtn) return;
    var st = S.server, why = '';
    if (!st) why = t('err');
    else if (!st.canSubmit) why = st.why || t('readOnly');
    else if (S.error) why = t('fixFirst');
    els.sendBtn.disabled = !!why || sending;
    els.sendWhy.hidden = !why;
    els.sendWhy.textContent = why;
    if (els.upSend) {
      var uwhy = !st ? t('err') : !st.canSubmit ? (st.why || t('readOnly')) : '';
      els.upWhy.hidden = !uwhy; els.upWhy.textContent = uwhy;
      els.upSend.disabled = !!uwhy || !up.img || sending;
    }
  }
  var sending = false;
  function sendDoc() {
    if (sending || !S.good || S.error) return;
    if (!window.confirm(t('sendAsk'))) return;
    sending = true; updateSend();
    els.sendMsg.textContent = t('sending');
    var body = JSON.stringify({ doc: S.good });
    post('/clan/logo', body).then(function (st) {
      S.server = st;
      els.sendMsg.textContent = t('sent');
      S.dirty = false;
      store(DRAFT_KEY, null);                   /* sent: nothing left to restore next time */
      polls = 0;
      renderStatus(); renderHistory();
    }).catch(function (e) {
      els.sendMsg.textContent = e.message || t('err');
    }).then(function () { sending = false; updateSend(); });
  }

  /* ------------------------------------------------------------------ files */
  function exportFile() {
    var data = JSON.stringify(S.good || S.doc, null, 1);
    var a = h('a', { href: URL.createObjectURL(new Blob([data], { type: 'application/json' })), download: t('exportName') + (S.clan ? '-' + S.clan.tag.toLowerCase().replace(/[^a-z0-9]+/g, '') : '') + '.tcplogo.json' });
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
  }
  function importFile() {
    var inp = h('input', { type: 'file', accept: '.json,application/json' });
    inp.addEventListener('change', function () {
      var f = inp.files && inp.files[0];
      if (!f) return;
      if (f.size > LD.LIMITS.DOC_MAX) return flash(t('importBad', { e: 'The logo is too large to save.' }));
      var rd = new FileReader();
      rd.onload = function () {
        try {
          var doc = LD.check(JSON.parse(String(rd.result)), S.libs, null, f.size);
          setDoc(doc);
        } catch (e) { flash(t('importBad', { e: e.message || String(e) })); }
      };
      rd.readAsText(f);
    });
    inp.click();
  }

  /* ------------------------------------------------------------------ uploads */
  var up = { img: null, zoom: 1, ox: 0, oy: 0, rot: 0, bg: null };
  function buildUpload(pane) {
    var box = h('div', { class: 'le-up' });
    var input = h('input', { type: 'file', accept: 'image/png,image/jpeg,image/webp', class: 'sr-only', id: 'le-up-file' });
    var drop = h('label', { class: 'le-drop', for: 'le-up-file' }, [h('b', { text: t('upDrop') }), h('span', { class: 'btn le-small', text: t('upChoose') }), h('small', { text: t('upTypes') })]);
    els.upErr = h('p', { class: 'acct-error', role: 'alert', hidden: true });
    box.appendChild(input); box.appendChild(drop); box.appendChild(els.upErr);
    input.addEventListener('change', function () { if (input.files && input.files[0]) readUpload(input.files[0]); input.value = ''; });
    ['dragenter', 'dragover'].forEach(function (ev) { drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.add('over'); }); });
    ['dragleave', 'drop'].forEach(function (ev) { drop.addEventListener(ev, function () { drop.classList.remove('over'); }); });
    drop.addEventListener('drop', function (e) { e.preventDefault(); var f = e.dataTransfer && e.dataTransfer.files[0]; if (f) readUpload(f); });

    var edit = h('div', { class: 'le-crop', hidden: true });
    els.crop = h('canvas', { width: '512', height: '512', class: 'le-cropc', 'aria-label': t('tabUpload') });
    edit.appendChild(h('div', { class: 'le-cropwrap' }, [els.crop]));
    var ctl = h('div', { class: 'le-cropctl' });
    var zoom = h('input', { type: 'range', min: '0.2', max: '4', step: '0.01', value: '1', 'aria-label': t('upZoom'), oninput: function () { up.zoom = +zoom.value; drawCrop(); } });
    els.upZoom = zoom;
    ctl.appendChild(h('label', { class: 'le-field' }, [h('span', { text: t('upZoom') }), zoom]));
    ctl.appendChild(h('div', { class: 'le-acts' }, [
      h('button', { type: 'button', class: 'btn le-small', text: t('upFit'), onclick: function () { fitUpload(false); } }),
      h('button', { type: 'button', class: 'btn le-small', text: t('upFill'), onclick: function () { fitUpload(true); } }),
      h('button', { type: 'button', class: 'btn le-small', text: t('upRotate'), onclick: function () { up.rot = (up.rot + 90) % 360; fitUpload(false); } })]));
    var bgHolder = { c: '#0d1016' };
    var bgOn = checkCtl(t('upBackground'), false, function (v) { up.bg = v ? bgHolder.c : null; drawCrop(); });
    var bgCol = colourCtl(bgHolder, 'c', t('colour'));
    bgCol.addEventListener('input', function () { if (up.bg) { up.bg = bgHolder.c; drawCrop(); } });
    bgCol.addEventListener('click', function () { setTimeout(function () { if (up.bg && up.bg !== bgHolder.c) { up.bg = bgHolder.c; drawCrop(); } }, 50); });
    ctl.appendChild(bgOn); ctl.appendChild(bgCol);
    var pvs = h('div', { class: 'le-sizes le-up-pv' });
    [128, 64, 32].forEach(function (s) {
      pvs.appendChild(h('figure', {}, [h('div', { class: 'le-tiles' }, [h('canvas', { 'data-uppv': s, width: s, height: s, class: 'dark' }), h('canvas', { 'data-uppv': s, width: s, height: s, class: 'light' })]),
        h('figcaption', { text: s + ' px' })]));
    });
    ctl.appendChild(pvs);
    els.upRights = h('input', { type: 'checkbox', onchange: function () { updateSend(); } });
    ctl.appendChild(h('label', { class: 'le-check le-rights' }, [els.upRights, h('span', { text: t('upRights') })]));
    els.upSend = h('button', { type: 'button', class: 'btn btn-play', html: '<span class="stack"><span class="big">' + esc(t('upSend')) + '</span></span>', onclick: sendUpload });
    els.upWhy = h('p', { class: 'acct-hint', hidden: true });
    els.upMsg = h('p', { class: 'acct-hint', role: 'status' });
    ctl.appendChild(els.upSend); ctl.appendChild(els.upWhy); ctl.appendChild(els.upMsg);
    ctl.appendChild(h('p', { class: 'le-fine', text: t('upNote') }));
    edit.appendChild(ctl);
    box.appendChild(edit);
    els.upEdit = edit;
    pane.appendChild(box);
    wireCrop();
  }
  function upError(msg) { els.upErr.hidden = !msg; els.upErr.textContent = msg || ''; }
  function sniff(bytes) {
    if (bytes[0] === 0x89 && bytes[1] === 0x50 && bytes[2] === 0x4e && bytes[3] === 0x47) return 'png';
    if (bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff) return 'jpeg';
    if (bytes[0] === 0x52 && bytes[1] === 0x49 && bytes[2] === 0x46 && bytes[3] === 0x46 && bytes[8] === 0x57 && bytes[9] === 0x45 && bytes[10] === 0x42 && bytes[11] === 0x50) return 'webp';
    return '';
  }
  function readUpload(file) {
    upError('');
    if (file.size > LOCAL_MAX) return upError(t('upTooBig'));
    var head = new FileReader();
    head.onload = function () {
      if (!sniff(new Uint8Array(head.result))) return upError(t('upType'));
      var rd = new FileReader();
      rd.onload = function () {
        var img = new Image();
        img.onload = function () {
          if (!img.naturalWidth || !img.naturalHeight) return upError(t('upBroken'));
          up.img = img; up.rot = 0;
          els.upEdit.hidden = false;
          fitUpload(false);
          updateSend();
        };
        img.onerror = function () { upError(t('upBroken')); };
        img.src = String(rd.result);                 // a data: URL of the file the player chose, shown only to them
      };
      rd.readAsDataURL(file);
    };
    head.readAsArrayBuffer(file.slice(0, 16));
  }
  function upSize() {
    var w = up.img.naturalWidth, hh = up.img.naturalHeight;
    return up.rot % 180 ? [hh, w] : [w, hh];
  }
  function fitUpload(fill) {
    if (!up.img) return;
    var s = upSize(), k = 512 / (fill ? Math.min(s[0], s[1]) : Math.max(s[0], s[1]));
    up.base = k; up.zoom = 1; up.ox = 0; up.oy = 0;
    els.upZoom.value = 1;
    drawCrop();
  }
  function paintUpload(ctx, size) {
    ctx.clearRect(0, 0, size, size);
    if (!up.img) return;
    var k = size / 512;
    if (up.bg) { ctx.fillStyle = up.bg; ctx.fillRect(0, 0, size, size); }
    ctx.save();
    ctx.imageSmoothingQuality = 'high';
    ctx.translate(size / 2 + up.ox * k, size / 2 + up.oy * k);
    ctx.rotate(up.rot * Math.PI / 180);
    var sc = up.base * up.zoom * k;
    ctx.scale(sc, sc);
    ctx.drawImage(up.img, -up.img.naturalWidth / 2, -up.img.naturalHeight / 2);
    ctx.restore();
  }
  function drawCrop() {
    paintUpload(els.crop.getContext('2d'), 512);
    qa('[data-uppv]').forEach(function (c) { var s = +c.getAttribute('data-uppv'); paintUpload(c.getContext('2d'), s); });
  }
  function wireCrop() {
    var c = els.crop, drag = null;
    c.addEventListener('pointerdown', function (e) {
      if (!up.img) return;
      var r = c.getBoundingClientRect();
      drag = { x: e.clientX, y: e.clientY, ox: up.ox, oy: up.oy, k: 512 / r.width };
      c.setPointerCapture(e.pointerId);
    });
    c.addEventListener('pointermove', function (e) {
      if (!drag) return;
      up.ox = drag.ox + (e.clientX - drag.x) * drag.k; up.oy = drag.oy + (e.clientY - drag.y) * drag.k;
      drawCrop();
    });
    ['pointerup', 'pointercancel'].forEach(function (ev) { c.addEventListener(ev, function () { drag = null; }); });
    c.addEventListener('wheel', function (e) {
      if (!up.img) return;
      e.preventDefault();
      up.zoom = clamp(up.zoom * (e.deltaY < 0 ? 1.08 : 1 / 1.08), 0.2, 4);
      els.upZoom.value = up.zoom;
      drawCrop();
    }, { passive: false });
  }
  function sendUpload() {
    if (sending || !up.img) return;
    if (!els.upRights.checked) { els.upMsg.textContent = t('upNeedRights'); return; }
    if (!window.confirm(t('upAsk'))) return;
    var out = document.createElement('canvas');
    out.width = out.height = 512;
    paintUpload(out.getContext('2d'), 512);
    sending = true; updateSend();
    els.upMsg.textContent = t('sending');
    out.toBlob(function (blob) {
      if (!blob || blob.size > UPLOAD_MAX) { sending = false; updateSend(); els.upMsg.textContent = t('upTooBig'); return; }
      post('/clan/logo/upload', blob, 'image/png').then(function (st) {
        S.server = st;
        els.upMsg.textContent = t('sent');
        polls = 0;
        renderStatus(); renderHistory();
      }).catch(function (e) { els.upMsg.textContent = e.message || t('err'); })
        .then(function () { sending = false; updateSend(); });
    }, 'image/png');
  }

  /* ------------------------------------------------------------------ status and history */
  function mediaSrc(sha, size) {
    var base = S.server && S.server.mediaUrl;
    if (!base || !/^https:\/\/[a-z0-9.-]+\/[a-z0-9/_-]*$/i.test(base) || !/^[0-9a-f]{64}$/.test(sha || '')) return '';
    return base + sha + '-' + size + '.png';
  }
  function ownSrc(id, size) { return /^[0-9a-f]{32}$/.test(id || '') ? ACCT + '/clan/logo/png?id=' + id + '&size=' + size : ''; }
  function renderStatus() {
    var st = S.server, box = els.status;
    box.innerHTML = '';
    if (!st) return;
    var cur = h('div', { class: 'le-cur' });
    var src = st.logo ? mediaSrc(st.logo, 128) : '';
    cur.appendChild(src ? h('img', { src: src, width: '72', height: '72', alt: t('current'), class: 'le-cur-img' }) : h('span', { class: 'le-cur-img le-cur-none', 'aria-hidden': 'true' }));
    cur.appendChild(h('div', {}, [h('h2', { text: t('current') }), h('p', { class: 'acct-hint', text: st.logo ? (S.clan ? S.clan.name : '') : t('noLogo') })]));
    box.appendChild(cur);
    var waiting = (st.history || []).filter(function (r) { return r.state === 'pending' || r.state === 'processing'; })[0];
    if (waiting) {
      var w = h('div', { class: 'le-cur le-wait' });
      var ps = waiting.preview ? ownSrc(waiting.id, 128) : '';
      w.appendChild(ps ? h('img', { src: ps, width: '72', height: '72', alt: '', class: 'le-cur-img' }) : h('span', { class: 'le-cur-img le-cur-none le-spin', 'aria-hidden': 'true' }));
      var acts = h('div', {}, [h('h2', { text: waiting.state === 'pending' ? t('pending') : t('processing') }), h('p', { class: 'acct-hint', text: t('sentOn', { d: fmtDate(waiting.created) }) })]);
      if (st.role === 'leader' || st.role === 'officer') {
        acts.appendChild(h('button', { type: 'button', class: 'btn le-small', text: t('withdraw'), onclick: function (e) {
          if (!window.confirm(t('withdrawAsk'))) return;
          e.target.disabled = true;
          post('/clan/logo/withdraw', '{}').then(function (s2) { S.server = s2; renderStatus(); renderHistory(); updateSend(); })
            .catch(function (x) { e.target.disabled = false; flashStatus(x.message || t('err')); });
        } }));
      }
      w.appendChild(acts);
      box.appendChild(w);
    }
    var notes = [];
    if (st.lockedUntil) notes.push(t('locked', { d: fmtDate(st.lockedUntil) }));
    if (st.hiddenByReports) notes.push(t('hiddenReports'));
    if (st.role !== 'leader' && st.role !== 'officer') notes.push(t('readOnly'));
    notes.forEach(function (n) { box.appendChild(h('p', { class: 'acct-hint le-note', text: n })); });
    els.statusMsg = h('p', { class: 'acct-error', role: 'alert', hidden: true });
    box.appendChild(els.statusMsg);
    updateSend();
    if (st.history && st.history.some(function (r) { return r.state === 'processing'; })) pollSoon();
  }
  function flashStatus(m) { if (els.statusMsg) { els.statusMsg.hidden = false; els.statusMsg.textContent = m; } }
  var pollTimer = 0, polls = 0;
  function pollSoon() {
    clearTimeout(pollTimer);
    if (polls > 20) return;
    pollTimer = setTimeout(function () {
      polls++;
      api('/clan/logo').then(function (st) { S.server = st; renderStatus(); renderHistory(); }).catch(function () { /* try again on the next look */ });
    }, polls < 5 ? 3000 : 10000);
  }
  function renderHistory() {
    var list = els.history, rows = (S.server && S.server.history) || [];
    list.innerHTML = '';
    if (!rows.length) { list.appendChild(h('li', { class: 'le-empty', text: t('hNone') })); return; }
    rows.forEach(function (r) {
      var li = h('li', { class: 'le-hrow' });
      var src = r.sha ? mediaSrc(r.sha, 128) : r.preview ? ownSrc(r.id, 128) : '';
      li.appendChild(src ? h('img', { src: src, width: '64', height: '64', alt: '', loading: 'lazy', onerror: function () { this.style.visibility = 'hidden'; } }) : h('span', { class: 'le-cur-img le-cur-none le-hsmall', 'aria-hidden': 'true' }));
      var txt = h('div', { class: 'le-htxt' }, [
        h('b', {}, [h('span', { class: 'le-chip st-' + r.state, text: t('st_' + r.state) }), ' ', r.kind === 'upload' ? t('hUpload') : t('hEditor')]),
        h('small', { text: t('sentOn', { d: fmtDate(r.created) }) + (r.decided && r.state !== 'processing' && r.state !== 'pending' ? ' · ' + t('decidedOn', { d: fmtDate(r.decided) }) : '') })]);
      if (r.reason) txt.appendChild(h('p', { class: 'le-reason', text: r.reason + (r.note ? ' ' + r.note : '') }));
      li.appendChild(txt);
      if (r.doc) li.appendChild(h('button', { type: 'button', class: 'btn le-small', text: t('hOpen'), onclick: function () {
        if (S.dirty && !window.confirm(t('hOpenAsk'))) return;
        try { setDoc(LD.check(clone(r.doc), S.libs)); showTab('design'); } catch (e) { flashStatus(e.message); }
      } }));
      list.appendChild(li);
    });
  }
  function buildCredits() {
    var box = q('[data-le-credits]');
    if (!box) return;
    var c = S.lib.credits, ul = h('ul', { class: 'le-credits' });
    Object.keys(c).sort().forEach(function (k) {
      var e = c[k];
      var li = h('li');
      li.appendChild(h('a', { href: e.url, rel: 'noopener', target: '_blank', text: e.title }));
      li.appendChild(document.createTextNode((e.by ? ' · ' + e.by : '') + ' · '));
      li.appendChild(h('a', { href: e.licenceUrl, rel: 'noopener license', target: '_blank', text: e.licence }));
      ul.appendChild(li);
    });
    box.appendChild(ul);
  }

  /* ------------------------------------------------------------------ start */
  function gate(msg, actions) {
    q('[data-le-loading]').hidden = true;
    var g = q('[data-le-gate]');
    g.hidden = false;
    q('[data-le-gate-text]', g).textContent = msg;
    var a = q('[data-le-gate-actions]', g);
    a.innerHTML = '';
    (actions || []).forEach(function (x) { a.appendChild(h('a', { class: 'btn', href: x[1], text: x[0] })); });
  }
  function start() {
    var libP = fetch(root.getAttribute('data-lib'), { credentials: 'same-origin' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); });
    var meP = api('/clan/me').catch(function (e) { return { _err: e }; });
    var stP = api('/clan/logo').catch(function (e) { return { _err: e }; });
    Promise.all([libP, meP, stP]).then(function (res) {
      var me = res[1], st = res[2];
      if (me._err) {
        if (me._err.status === 401) return gate(t('signIn'), [[t('signInBtn'), 'account']]);
        if (me._err.status === 409) return gate(t('noClan'), [[t('toClans'), 'clans']]);
        return gate(me._err.status === 404 || me._err.status === 503 || !me._err.status ? t('off') : t('loadFail'));
      }
      if (!me.clan) return gate(t('noClan'), [[t('toClans'), 'clans']]);
      if (st._err) {
        if (st._err.status === 409) return gate(t('noClan'), [[t('toClans'), 'clans']]);
        return gate(st._err.status === 404 || st._err.status === 503 ? t('off') : t('loadFail'));
      }
      S.lib = new LD.Library(res[0]);
      S.libs = {}; S.libs[S.lib.v] = S.lib;
      S.clan = me.clan; S.server = st;
      q('[data-le-loading]').hidden = true;
      q('[data-le-app]').hidden = false;
      var back = q('[data-le-back]');
      if (back && me.clan.tag) back.setAttribute('href', 'clans?tag=' + encodeURIComponent(me.clan.tag));
      buildApp();
      var draft = load(DRAFT_KEY), doc = null, restored = false;
      if (draft && draft.doc) { try { doc = LD.check(clone(draft.doc), S.libs); restored = true; } catch (e) { store(DRAFT_KEY, null); } }
      if (!doc) {
        var last = (st.history || []).filter(function (r) { return r.doc && (r.state === 'approved' || r.state === 'pending'); })[0];
        try { doc = LD.check(clone(last ? last.doc : template('emblem')), S.libs); } catch (e) { doc = LD.check(template('blank'), S.libs); }
      }
      S.doc = doc;
      S.sel = doc.layers[doc.layers.length - 1].id;
      commit(true);
      S.dirty = restored;
      renderStatus(); renderHistory();
      refresh(true);
      if (restored) {
        var note = h('p', { class: 'acct-hint le-draft' }, [t('wDraft') + ' ', h('button', { type: 'button', class: 'le-link', text: t('discardDraft'), onclick: function () {
          store(DRAFT_KEY, null); note.remove();
          var last = (st.history || []).filter(function (r) { return r.doc && (r.state === 'approved' || r.state === 'pending'); })[0];
          var d2;
          try { d2 = LD.check(clone(last ? last.doc : template('emblem')), S.libs); } catch (e) { d2 = LD.check(template('blank'), S.libs); }
          S.hist = []; S.hi = -1; S.doc = d2; S.sel = d2.layers[d2.layers.length - 1].id;
          commit(true); S.dirty = false; refresh(true);
        } })]);
        q('[data-le-pane="design"]').insertBefore(note, q('[data-le-pane="design"]').firstChild);
      }
      var tab = (location.hash || '').slice(1);
      if (['upload', 'history', 'rules'].indexOf(tab) >= 0) showTab(tab);
    }).catch(function () { gate(t('loadFail')); });
  }
  start();
})();
