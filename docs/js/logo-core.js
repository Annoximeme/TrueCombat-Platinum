/* TrueCombat: Platinum clan logos (TCPLOGO1): the document check and the picture, as the accounts service draws it.
   This is a line-for-line port of tools/accounts/tcp_logo_doc.py. The editor shows exactly what the server will
   draw, and tools/website/test_logo_parity.py runs both on the same documents and compares the results byte for byte.
   Change the two together. */
(function (root) {
  'use strict';

  var DOC_MAX = 64 * 1024, MAX_LAYERS = 32, MAX_GROUPS = 8, MAX_TEXT_LAYERS = 6, TEXT_MAX = 24, NAME_MAX = 24;
  var KINDS = ['shape', 'icon', 'text', 'line'], BLENDS = ['normal', 'multiply', 'screen', 'overlay'];
  var ALIGNS = ['center', 'inside', 'outside'], JOINS = ['round', 'miter', 'bevel'], CAPS = ['round', 'butt', 'square'];
  var LINE_TYPES = ['straight', 'arc', 'zigzag'];
  var ID_RE = /^[a-z0-9]{1,12}$/, COLOUR_RE = /^#[0-9a-fA-F]{6}$/;
  var DEG = Math.PI / 180;                       // as Python's math.radians: x * (pi / 180)

  function LogoError(message) { this.message = message; }
  LogoError.prototype = Object.create(Error.prototype);
  LogoError.prototype.name = 'LogoError';
  function fail(msg) { throw new LogoError(msg); }

  /* ---------------------------------------------------------------- numbers, as Python prints them */
  /* "%.3f": correctly rounded, exact ties to even. A double is exactly halfway at the third decimal only when
     16x is an odd whole number, and that is the one case where toFixed (ties away from zero) differs. */
  function fixed3(v) {
    var t = v * 16;
    if (Number.isInteger(t) && t % 2 !== 0 && Math.abs(v) < 1e12) {
      var n = v * 1000, f = Math.floor(n), r = f % 2 === 0 ? f : f + 1, a = Math.abs(r), frac = String(a % 1000);
      return (r < 0 ? '-' : '') + Math.floor(a / 1000) + '.' + '000'.slice(frac.length) + frac;
    }
    return v.toFixed(3);
  }
  function num(v) {
    var s = fixed3(v).replace(/0+$/, '').replace(/\.$/, '');
    return s === '-0' || s === '' ? '0' : s;
  }
  function round3(v) { return parseFloat(fixed3(v)); }
  function pct(fmt, args) { var i = 0; return fmt.replace(/%[sd]/g, function () { return String(args[i++]); }); }

  /* Python's idea of whitespace (str.isspace), for the same text clean-up */
  var PY_WS = '\\s\\x1c-\\x1f\\x85';
  var WS_RUN = new RegExp('[' + PY_WS + ']+', 'g'), WS_ENDS = new RegExp('^[' + PY_WS + ']+|[' + PY_WS + ']+$', 'g');
  function pyStrip(s) { return s.replace(WS_ENDS, ''); }
  function chars(s) { return Array.from(s); }
  function isPrintable(ch) { return !/[\x00-\x1f\x7f-\xa0\xad]/.test(ch) && !/^\s$/.test(ch) || ch === ' '; }
  function isObj(v) { return v !== null && typeof v === 'object' && !Array.isArray(v); }
  function pyFalsy(v) {
    return v === null || v === undefined || v === false || v === 0 || v === '' || (Array.isArray(v) && !v.length) ||
      (isObj(v) && !Object.keys(v).length);
  }
  function has(o, k) { return Object.prototype.hasOwnProperty.call(o, k); }
  function get(o, k, d) { return has(o, k) ? o[k] : d; }

  /* ---------------------------------------------------------------- paths */
  var ARGS = { M: 2, L: 2, H: 1, V: 1, C: 6, S: 4, Q: 4, T: 2, A: 7, Z: 0 };
  var NUMBER = /[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?/y;

  function readNums(d, i, k, out) {
    while (out.length < k) {
      while (i < d.length && (d[i] === ' ' || d[i] === ',')) i++;
      NUMBER.lastIndex = i;
      var m = NUMBER.exec(d);
      if (!m) throw new Error('bad library path');
      out.push(parseFloat(m[0]));
      i = NUMBER.lastIndex;
    }
    return i;
  }

  function shiftPath(d, dx, dy) {
    var out = [], i = 0;
    while (i < d.length) {
      var c = d[i];
      if (/[A-Za-z]/.test(c)) {
        if (!has(ARGS, c)) throw new Error('library path is not absolute: ' + d.slice(0, 40));
        out.push(c);
        var k = ARGS[c], vals = [];
        i = readNums(d, i + 1, k, vals);
        if (c === 'A') { vals[5] += dx; vals[6] += dy; }
        else if (c === 'H') vals[0] += dx;
        else if (c === 'V') vals[0] += dy;
        else for (var j = 0; j < k; j += 2) { vals[j] += dx; vals[j + 1] += dy; }
        out.push(vals.map(function (v, n) { return c === 'A' && (n === 3 || n === 4) ? String(Math.trunc(v)) : num(v); }).join(' '));
        continue;
      }
      if (c === ' ' || c === ',') { i++; continue; }
      throw new Error('library path has implicit repeats: ' + d.slice(0, 40));
    }
    return out.join('');
  }

  function affinePath(d, m) {
    var a = m[0], b = m[1], c = m[2], dd = m[3], e = m[4], f = m[5];
    var out = [], i = 0;
    while (i < d.length) {
      var ch = d[i];
      if ('MLQCZ'.indexOf(ch) >= 0) {
        out.push(ch);
        var k = ARGS[ch], vals = [];
        i = readNums(d, i + 1, k, vals);
        var pts = [];
        for (var j = 0; j < k; j += 2) {
          var x = vals[j], y = vals[j + 1];
          pts.push(num(a * x + c * y + e), num(b * x + dd * y + f));
        }
        out.push(pts.join(' '));
      } else if (ch === ' ' || ch === ',') i++;
      else throw new Error('glyph outline uses ' + ch);
    }
    return out.join('');
  }

  /* ---------------------------------------------------------------- the library */
  function Library(data) {
    this.v = data.v | 0;
    this.shapes = data.shapes; this.icons = data.icons; this.patterns = data.patterns; this.fonts = data.fonts;
    this.categories = data.categories || {}; this.credits = data.credits || {};
    this._local = {};
  }
  Library.prototype.localPath = function (kind, ref) {
    var key = kind + ':' + ref;
    if (!has(this._local, key)) {
      var e = (kind === 'shape' ? this.shapes : this.icons)[ref];
      this._local[key] = [shiftPath(e.d, -256.0, -256.0), e.rule || 'nonzero'];
    }
    return this._local[key];
  };

  /* ---------------------------------------------------------------- the check */
  function keys(obj, allowed, where) {
    if (!isObj(obj)) fail(pct('%s is not an object.', [where]));
    var extra = Object.keys(obj).filter(function (k) { return allowed.indexOf(k) < 0; }).sort();
    if (extra.length) fail(pct('%s has an unknown setting: %s.', [where, extra[0].slice(0, 24)]));
    return obj;
  }
  function numIn(obj, key, lo, hi, dflt, where) {
    if (!has(obj, key)) return dflt;
    var v = obj[key];
    if (typeof v !== 'number' || !isFinite(v)) fail(pct('%s: %s must be a number.', [where, key]));
    if (!(lo <= v && v <= hi)) fail(pct('%s: %s must be between %s and %s.', [where, key, num(lo), num(hi)]));
    return round3(v);
  }
  function intIn(obj, key, lo, hi, dflt, where) {
    var v = numIn(obj, key, lo, hi, dflt, where);
    if (v !== Math.trunc(v)) fail(pct('%s: %s must be a whole number.', [where, key]));
    return Math.trunc(v);
  }
  function bool(obj, key, where) {
    var v = get(obj, key, false);
    if (typeof v !== 'boolean') fail(pct('%s: %s must be true or false.', [where, key]));
    return v;
  }
  function choice(obj, key, options, where) {
    var v = get(obj, key, options[0]);
    if (options.indexOf(v) < 0) fail(pct('%s: %s must be one of %s.', [where, key, options.join(', ')]));
    return v;
  }
  function colour(obj, key, dflt, where) {
    var v = get(obj, key, dflt);
    if (typeof v !== 'string' || !COLOUR_RE.test(v)) fail(pct('%s: %s must be a colour like #1a2b3c.', [where, key]));
    return v.toLowerCase();
  }
  function label(obj, key, where) {
    var v = get(obj, key, '');
    if (typeof v !== 'string' || chars(v).length > NAME_MAX) fail(pct('%s: %s must be text of at most %d characters.', [where, key, NAME_MAX]));
    return pyStrip(v.replace(/[\x00-\x1f\x7f<>&"']/g, ''));
  }
  function stopsOf(obj, where) {
    var stops = obj.stops;
    if (!Array.isArray(stops) || !(stops.length >= 2 && stops.length <= 4)) fail(pct('%s: a gradient needs 2 to 4 colour stops.', [where]));
    var out = [], last = -1.0;
    stops.forEach(function (s) {
      if (!Array.isArray(s) || s.length !== 3) fail(pct('%s: a stop is [position, colour, opacity].', [where]));
      var pos = numIn({ p: s[0] }, 'p', 0, 1, 0, where);
      if (pos < last) fail(pct('%s: gradient stops must be in order.', [where]));
      last = pos;
      out.push([pos, colour({ c: s[1] }, 'c', '', where), numIn({ a: s[2] }, 'a', 0, 1, 1, where)]);
    });
    return out;
  }
  function fillOf(obj, lib, where) {
    if (obj === null || obj === undefined) return { type: 'solid', c: '#ffffff', a: 1.0 };
    where += ' fill';
    var t = keys(obj, ['type', 'c', 'a', 'angle', 'stops', 'cx', 'cy', 'r', 'ref', 'scale', 'rot', 'c1', 'c2', 'c3'], where);
    var kind = choice(t, 'type', ['solid', 'linear', 'radial', 'pattern', 'none'], where);
    keys(t, { solid: ['type', 'c', 'a'], linear: ['type', 'angle', 'stops'], radial: ['type', 'cx', 'cy', 'r', 'stops'],
      pattern: ['type', 'ref', 'scale', 'rot', 'c1', 'c2', 'c3'], none: ['type'] }[kind], where);
    if (kind === 'solid') return { type: 'solid', c: colour(t, 'c', '#ffffff', where), a: numIn(t, 'a', 0, 1, 1, where) };
    if (kind === 'linear') return { type: 'linear', angle: numIn(t, 'angle', -360, 360, 90, where), stops: stopsOf(t, where) };
    if (kind === 'radial') {
      return { type: 'radial', cx: numIn(t, 'cx', 0, 1, 0.5, where), cy: numIn(t, 'cy', 0, 1, 0.5, where),
        r: numIn(t, 'r', 0.05, 1.5, 0.5, where), stops: stopsOf(t, where) };
    }
    if (kind === 'pattern') {
      var ref = t.ref;
      if (typeof ref !== 'string' || !has(lib.patterns, ref)) fail(pct('%s: that pattern is not in the library.', [where]));
      return { type: 'pattern', ref: ref, scale: numIn(t, 'scale', 0.25, 8, 1, where), rot: numIn(t, 'rot', -360, 360, 0, where),
        c1: colour(t, 'c1', '#4f5b3a', where), c2: colour(t, 'c2', '#2b3320', where), c3: colour(t, 'c3', '#a59a6a', where) };
    }
    return { type: 'none' };
  }
  function strokeOf(obj, where, need) {
    where += ' outline';
    if (obj === null || obj === undefined) {
      if (need) fail(pct('%s: a line needs a width.', [where]));
      return { w: 0.0, c: '#000000', a: 1.0, align: 'center', join: 'round' };
    }
    var t = keys(obj, ['w', 'c', 'a', 'align', 'join'], where);
    var w = numIn(t, 'w', need ? 1 : 0, 48, need ? 1 : 0, where);
    return { w: w, c: colour(t, 'c', '#000000', where), a: numIn(t, 'a', 0, 1, 1, where),
      align: choice(t, 'align', ALIGNS, where), join: choice(t, 'join', JOINS, where) };
  }
  function fxOf(obj, where) {
    where += ' effects';
    var t = keys(pyFalsy(obj) ? {} : obj, ['shadow', 'glow', 'inner', 'bevel'], where), out = {}, s;
    if (t.shadow !== null && t.shadow !== undefined) {
      s = keys(t.shadow, ['dx', 'dy', 'blur', 'c', 'a'], where + ' shadow');
      out.shadow = { dx: numIn(s, 'dx', -64, 64, 6, where), dy: numIn(s, 'dy', -64, 64, 6, where), blur: numIn(s, 'blur', 0, 64, 8, where),
        c: colour(s, 'c', '#000000', where), a: numIn(s, 'a', 0, 1, 0.6, where) };
    }
    if (t.glow !== null && t.glow !== undefined) {
      s = keys(t.glow, ['blur', 'c', 'a'], where + ' glow');
      out.glow = { blur: numIn(s, 'blur', 1, 64, 12, where), c: colour(s, 'c', '#ffffff', where), a: numIn(s, 'a', 0, 1, 0.8, where) };
    }
    if (t.inner !== null && t.inner !== undefined) {
      s = keys(t.inner, ['dx', 'dy', 'blur', 'c', 'a'], where + ' inner shadow');
      out.inner = { dx: numIn(s, 'dx', -64, 64, 3, where), dy: numIn(s, 'dy', -64, 64, 3, where), blur: numIn(s, 'blur', 0, 64, 6, where),
        c: colour(s, 'c', '#000000', where), a: numIn(s, 'a', 0, 1, 0.5, where) };
    }
    if (t.bevel !== null && t.bevel !== undefined) {
      s = keys(t.bevel, ['depth', 'angle', 'a'], where + ' bevel');
      out.bevel = { depth: numIn(s, 'depth', 1, 32, 6, where), angle: numIn(s, 'angle', -360, 360, 135, where), a: numIn(s, 'a', 0, 1, 0.6, where) };
    }
    return out;
  }
  function repeatOf(obj, where) {
    if (obj === null || obj === undefined) return null;
    var t = keys(obj, ['mode', 'axis', 'n'], where + ' repeat');
    var mode = choice(t, 'mode', ['mirror', 'radial'], where);
    if (mode === 'mirror') {
      keys(t, ['mode', 'axis'], where + ' repeat');
      return { mode: 'mirror', axis: choice(t, 'axis', ['x', 'y'], where) };
    }
    keys(t, ['mode', 'n'], where + ' repeat');
    return { mode: 'radial', n: intIn(t, 'n', 2, 12, 4, where) };
  }

  var LAYER_KEYS = ['id', 'kind', 'name', 'group', 'hidden', 'locked', 'clip', 'x', 'y', 'sx', 'sy', 'rot', 'skx', 'sky', 'opacity', 'blend',
    'repeat', 'fx', 'ref', 'fill', 'stroke', 'text', 'font', 'size', 'spacing', 'arc', 'line', 'cap'];
  var OWN = { shape: ['ref', 'fill', 'stroke'], icon: ['ref', 'fill', 'stroke'], text: ['text', 'font', 'size', 'spacing', 'arc', 'fill', 'stroke'],
    line: ['line', 'stroke', 'cap'] };
  var KIND_KEYS = ['ref', 'fill', 'stroke', 'text', 'font', 'size', 'spacing', 'arc', 'line', 'cap'];

  /* The document in its complete, normal form, or a LogoError. libs maps library versions to Library.
     The server also runs the clan-name text filter; the editor cannot, so that check happens on sending. */
  function check(doc, libs, textProblem, rawSize) {
    if ((rawSize || 0) > DOC_MAX) fail('The logo is too large to save.');
    var d = keys(doc, ['v', 'lib', 'layers', 'groups'], 'The logo');
    if (d.v !== 1) fail('This logo was made with a newer editor. Reload the page.');
    var lib = typeof d.lib === 'number' && Number.isInteger(d.lib) && has(libs, d.lib) ? libs[d.lib] : null;
    if (!lib) fail('This logo uses a library version we do not have. Reload the page.');
    var groupsIn = get(d, 'groups', []), layersIn = d.layers;
    if (!Array.isArray(groupsIn) || groupsIn.length > MAX_GROUPS) fail(pct('A logo has at most %d groups.', [MAX_GROUPS]));
    if (!Array.isArray(layersIn) || !(layersIn.length >= 1 && layersIn.length <= MAX_LAYERS)) fail(pct('A logo has 1 to %d layers.', [MAX_LAYERS]));
    var groups = [], gids = {};
    groupsIn.forEach(function (g, i) {
      var where = 'Group ' + (i + 1);
      g = keys(g, ['id', 'name', 'hidden', 'opacity'], where);
      var gid = g.id;
      if (typeof gid !== 'string' || !ID_RE.test(gid) || has(gids, gid)) fail(pct('%s needs its own short id.', [where]));
      gids[gid] = 1;
      groups.push({ id: gid, name: label(g, 'name', where), hidden: bool(g, 'hidden', where), opacity: numIn(g, 'opacity', 0, 1, 1, where) });
    });
    var layers = [], ids = {}, texts = [];
    layersIn.forEach(function (ly, i) {
      var where = 'Layer ' + (i + 1);
      ly = keys(ly, LAYER_KEYS, where);
      var lid = ly.id;
      if (typeof lid !== 'string' || !ID_RE.test(lid) || has(ids, lid)) fail(pct('%s needs its own short id.', [where]));
      ids[lid] = 1;
      var kind = ly.kind;
      if (KINDS.indexOf(kind) < 0) fail(pct('%s: unknown layer kind.', [where]));
      var group = get(ly, 'group', null);
      if (group !== null && (typeof group !== 'string' || !has(gids, group))) fail(pct('%s belongs to a group that does not exist.', [where]));
      var out = { id: lid, kind: kind, name: label(ly, 'name', where), group: group,
        hidden: bool(ly, 'hidden', where), locked: bool(ly, 'locked', where), clip: bool(ly, 'clip', where),
        x: numIn(ly, 'x', -512, 1024, 256, where), y: numIn(ly, 'y', -512, 1024, 256, where),
        sx: numIn(ly, 'sx', -16, 16, 1, where), sy: numIn(ly, 'sy', -16, 16, 1, where),
        rot: numIn(ly, 'rot', -360, 360, 0, where), skx: numIn(ly, 'skx', -60, 60, 0, where),
        sky: numIn(ly, 'sky', -60, 60, 0, where), opacity: numIn(ly, 'opacity', 0, 1, 1, where),
        blend: choice(ly, 'blend', BLENDS, where), repeat: repeatOf(get(ly, 'repeat', null), where),
        fx: fxOf(get(ly, 'fx', null), where) };
      if (Math.abs(out.sx) < 0.01 || Math.abs(out.sy) < 0.01) fail(pct('%s is scaled down to nothing.', [where]));
      var own = OWN[kind];
      var stray = Object.keys(ly).filter(function (k) { return KIND_KEYS.indexOf(k) >= 0 && own.indexOf(k) < 0; }).sort();
      if (stray.length) fail(pct('%s: %s does not apply to this kind of layer.', [where, stray[0]]));
      if (kind === 'shape' || kind === 'icon') {
        var ref = ly.ref, table = kind === 'shape' ? lib.shapes : lib.icons;
        if (typeof ref !== 'string' || !has(table, ref)) fail(pct('%s: that %s is not in the library.', [where, kind]));
        out.ref = ref; out.fill = fillOf(get(ly, 'fill', null), lib, where); out.stroke = strokeOf(get(ly, 'stroke', null), where);
      } else if (kind === 'text') {
        var font = ly.font;
        if (typeof font !== 'string' || !has(lib.fonts, font)) fail(pct('%s: that font is not in the library.', [where]));
        var text = ly.text;
        if (typeof text !== 'string') fail(pct('%s: the text is missing.', [where]));
        text = pyStrip(text.replace(WS_RUN, ' '));
        var cs = chars(text);
        if (!(cs.length >= 1 && cs.length <= TEXT_MAX)) fail(pct('%s: text is 1 to %d characters.', [where, TEXT_MAX]));
        var glyphs = lib.fonts[font].g;
        var bad = cs.filter(function (ch) { return !has(glyphs, ch); });
        if (bad.length) fail(pct('%s: the font has no "%s".', [where, isPrintable(bad[0]) ? bad[0] : '?']));
        texts.push(text);
        out.text = text; out.font = font; out.size = numIn(ly, 'size', 8, 512, 96, where);
        out.spacing = numIn(ly, 'spacing', -20, 100, 0, where); out.arc = numIn(ly, 'arc', -360, 360, 0, where);
        out.fill = fillOf(get(ly, 'fill', null), lib, where); out.stroke = strokeOf(get(ly, 'stroke', null), where);
      } else {
        var ln = keys(pyFalsy(get(ly, 'line', null)) ? {} : ly.line, ['type', 'len', 'bend', 'teeth', 'amp'], where + ' line');
        out.line = { type: choice(ln, 'type', LINE_TYPES, where), len: numIn(ln, 'len', 8, 1024, 256, where),
          bend: numIn(ln, 'bend', -300, 300, 90, where), teeth: intIn(ln, 'teeth', 2, 40, 8, where), amp: numIn(ln, 'amp', 2, 128, 24, where) };
        out.stroke = strokeOf(get(ly, 'stroke', null), where, true); out.cap = choice(ly, 'cap', CAPS, where);
        if (out.stroke.align !== 'center') fail(pct("%s: a line's outline is always centred.", [where]));
      }
      if (out.clip) {
        if (i === 0) fail(pct('%s: the bottom layer has nothing below it to clip to.', [where]));
        if (layers[layers.length - 1].kind === 'line') fail(pct('%s: a line cannot be used to clip the layer above it.', [where]));
      }
      layers.push(out);
    });
    if (texts.length > MAX_TEXT_LAYERS) fail(pct('A logo has at most %d text layers.', [MAX_TEXT_LAYERS]));
    var seen = {}, last = {};
    layers.forEach(function (l) {
      var g = l.group;
      if (g !== last) {
        if (g !== null && has(seen, g)) fail('The layers of a group must sit together.');
        seen[g] = 1;
        last = g;
      }
    });
    if (textProblem && texts.length) {
      texts.concat([texts.join(' '), texts.join('')]).forEach(function (t) { var why = textProblem(t); if (why) fail(why); });
    }
    return { v: 1, lib: lib.v, layers: layers, groups: groups };
  }

  function textsOf(doc) { return doc.layers.filter(function (l) { return l.kind === 'text'; }).map(function (l) { return l.text; }); }

  /* ---------------------------------------------------------------- the picture */
  /* opts.prefix makes the ids unique when one page shows several logos; opts.tag marks each layer's outer group
     with data-l="<index>" so the editor can tell which layer was clicked. Neither is used for the server's picture. */
  function Writer(lib, opts) {
    this.lib = lib; this.defs = []; this.ids = 0;
    this.prefix = (opts && opts.prefix) || ''; this.tag = !!(opts && opts.tag);
  }
  Writer.prototype.newId = function (prefix) { this.ids += 1; return this.prefix + prefix + this.ids; };

  Writer.prototype.geometry = function (ly) {
    if (ly.kind === 'shape' || ly.kind === 'icon') {
      var lp = this.lib.localPath(ly.kind, ly.ref);
      return [[lp[0], '', lp[1]]];
    }
    if (ly.kind === 'text') return this.textGeometry(ly);
    return [[Writer.linePath(ly.line), '', 'nonzero']];
  };

  Writer.prototype.textGeometry = function (ly) {
    var f = this.lib.fonts[ly.font], k = ly.size / f.upm, gap = ly.spacing * ly.size / 100.0;
    var cs = chars(ly.text), advs = cs.map(function (ch) { return f.g[ch][0] * k; });
    var width = 0;
    advs.forEach(function (a) { width += a; });                         // Python's sum(): left to right from 0
    width += gap * (advs.length - 1);
    var base = f.cap * k / 2.0, parts = [], x = -width / 2.0, arc = ly.arc;
    var radius = arc && width > 0 ? width / (Math.abs(arc) * DEG) : 0.0;
    cs.forEach(function (ch, n) {
      var adv = advs[n], d = f.g[ch][1], m;
      if (d) {
        if (radius) {
          var theta = (x + adv / 2.0) / radius, sign = arc > 0 ? 1.0 : -1.0;
          var px = radius * Math.sin(theta), py = sign * (radius - radius * Math.cos(theta));
          var rot = sign * theta, cs2 = Math.cos(rot), sn = Math.sin(rot);
          m = [k * cs2, k * sn, -k * sn, k * cs2, px + cs2 * (-adv / 2.0) - sn * base, py + sn * (-adv / 2.0) + cs2 * base];
        } else m = [k, 0.0, 0.0, k, x, base];
        parts.push(affinePath(d, m));
      }
      x += adv + gap;
    });
    return [[parts.join('') || 'M0 0Z', '', 'nonzero']];
  };

  Writer.linePath = function (ln) {
    var length = ln.len, half = length / 2.0;
    if (ln.type === 'straight') return 'M' + num(-half) + ' 0L' + num(half) + ' 0';
    if (ln.type === 'zigzag') {
      var teeth = ln.teeth, amp = ln.amp, pts = ['M' + num(-half) + ' ' + num(0)];
      for (var i = 1; i < teeth * 2 + 1; i++) {
        var x = -half + length * i / (teeth * 2);
        var y = i === teeth * 2 ? 0 : (i % 2 ? -amp / 2 : amp / 2);
        pts.push('L' + num(x) + ' ' + num(y));
      }
      return pts.join('');
    }
    var bend = ln.bend;
    if (Math.abs(bend) < 1) return 'M' + num(-half) + ' 0L' + num(half) + ' 0';
    var r = Math.abs(half / Math.sin(Math.min(Math.abs(bend), 359.0) * DEG / 2.0));
    var large = Math.abs(bend) > 180 ? 1 : 0, sweep = bend > 0 ? 1 : 0;
    return 'M' + num(-half) + ' 0A' + num(r) + ' ' + num(r) + ' 0 ' + large + ' ' + sweep + ' ' + num(half) + ' 0';
  };

  Writer.transform = function (ly) {
    var parts = ['translate(' + num(ly.x) + ' ' + num(ly.y) + ')'];
    if (ly.rot) parts.push('rotate(' + num(ly.rot) + ')');
    if (ly.skx) parts.push('skewX(' + num(ly.skx) + ')');
    if (ly.sky) parts.push('skewY(' + num(ly.sky) + ')');
    if (ly.sx !== 1 || ly.sy !== 1) parts.push('scale(' + num(ly.sx) + ' ' + num(ly.sy) + ')');
    return parts.join(' ');
  };

  Writer.copies = function (ly) {
    var r = ly.repeat;
    if (!r) return [''];
    if (r.mode === 'mirror') return ['', r.axis === 'x' ? 'matrix(-1 0 0 1 512 0)' : 'matrix(1 0 0 -1 0 512)'];
    var out = [''];
    for (var k = 1; k < r.n; k++) out.push('rotate(' + num(360.0 * k / r.n) + ' 256 256)');
    return out;
  };

  function opacityAttr(name, a) { return a !== 1 ? ' ' + name + '="' + num(a) + '"' : ''; }

  Writer.prototype.paint = function (fill) {
    var t = fill.type;
    if (t === 'none') return ' fill="none"';
    if (t === 'solid') return ' fill="' + fill.c + '"' + opacityAttr('fill-opacity', fill.a);
    var gid = this.newId('p');
    if (t === 'pattern') {
      var p = this.lib.patterns[fill.ref], w = p.w, h = p.h;
      var body = '<rect width="' + num(w) + '" height="' + num(h) + '" fill="' + fill.c1 + '"/><path d="' + p.d + '" fill="' + fill.c2 + '"/>';
      if (p.d3) body += '<path d="' + p.d3 + '" fill="' + fill.c3 + '"/>';
      this.defs.push('<pattern id="' + gid + '" patternUnits="userSpaceOnUse" width="' + num(w) + '" height="' + num(h) + '" ' +
        'patternTransform="rotate(' + num(fill.rot) + ') scale(' + num(fill.scale) + ')">' + body + '</pattern>');
      return ' fill="url(#' + gid + ')"';
    }
    var stops = fill.stops.map(function (s) {
      return '<stop offset="' + num(s[0]) + '" stop-color="' + s[1] + '"' + opacityAttr('stop-opacity', s[2]) + '/>';
    }).join('');
    if (t === 'linear') {
      var a = fill.angle * DEG, dx = Math.cos(a) / 2.0, dy = Math.sin(a) / 2.0;
      this.defs.push('<linearGradient id="' + gid + '" x1="' + num(0.5 - dx) + '" y1="' + num(0.5 - dy) + '" x2="' + num(0.5 + dx) +
        '" y2="' + num(0.5 + dy) + '">' + stops + '</linearGradient>');
    } else {
      this.defs.push('<radialGradient id="' + gid + '" cx="' + num(fill.cx) + '" cy="' + num(fill.cy) + '" r="' + num(fill.r) + '">' + stops + '</radialGradient>');
    }
    return ' fill="url(#' + gid + ')"';
  };

  Writer.prototype.filter = function (fx) {
    if (!Object.keys(fx).length) return '';
    var fid = this.newId('f'), p = [], under = [], over = [];
    function coloured(src, dx, dy, blur, c, a, name) {
      p.push('<feGaussianBlur in="' + src + '" stdDeviation="' + num(blur / 2.0) + '"/>');
      p.push('<feOffset dx="' + num(dx) + '" dy="' + num(dy) + '" result="' + name + 'o"/>');
      p.push('<feFlood flood-color="' + c + '" flood-opacity="' + num(a) + '"/>');
      p.push('<feComposite in2="' + name + 'o" operator="in" result="' + name + '"/>');
    }
    function inner(dx, dy, blur, c, a, name) {
      coloured('inv', dx, dy, blur, c, a, name + 'x');
      p.push('<feComposite in="' + name + 'x" in2="SourceAlpha" operator="in" result="' + name + '"/>');
      over.push(name);
    }
    var s;
    if (fx.inner || fx.bevel) {
      p.push('<feComponentTransfer in="SourceAlpha" result="inv"><feFuncA type="table" tableValues="1 0"/></feComponentTransfer>');
    }
    if (fx.shadow) { s = fx.shadow; coloured('SourceAlpha', s.dx, s.dy, s.blur, s.c, s.a, 'sh'); under.push('sh'); }
    if (fx.glow) { s = fx.glow; coloured('SourceAlpha', 0, 0, s.blur, s.c, s.a, 'gl'); under.push('gl'); }
    if (fx.inner) { s = fx.inner; inner(s.dx, s.dy, s.blur, s.c, s.a, 'in'); }
    if (fx.bevel) {
      s = fx.bevel;
      var a = s.angle * DEG, dx = Math.cos(a) * s.depth / 2.0, dy = Math.sin(a) * s.depth / 2.0;
      inner(-dx, -dy, s.depth, '#ffffff', s.a, 'bl');
      inner(dx, dy, s.depth, '#000000', s.a, 'bd');
    }
    var merge = under.concat(['SourceGraphic'], over).map(function (x) { return '<feMergeNode in="' + x + '"/>'; }).join('');
    this.defs.push('<filter id="' + fid + '" filterUnits="userSpaceOnUse" x="-64" y="-64" width="640" height="640" ' +
      'color-interpolation-filters="sRGB">' + p.join('') + '<feMerge>' + merge + '</feMerge></filter>');
    return ' filter="url(#' + fid + ')"';
  };

  Writer.prototype.shapes = function (ly, attrs) {
    var t = Writer.transform(ly);
    var geo = this.geometry(ly).map(function (g) {
      return '<path d="' + g[0] + '"' + (g[1] ? ' transform="' + g[1] + '"' : '') + (g[2] === 'evenodd' ? ' fill-rule="evenodd"' : '') + attrs + '/>';
    }).join('');
    return Writer.copies(ly).map(function (c) { return '<g transform="' + (c + ' ' + t).trim() + '">' + geo + '</g>'; }).join('');
  };

  Writer.prototype.clipOf = function (ly) {
    var cid = this.newId('c'), t = Writer.transform(ly), self = this, geo = '';
    Writer.copies(ly).forEach(function (c) {
      self.geometry(ly).forEach(function (g) {
        geo += '<path d="' + g[0] + '" transform="' + (c + ' ' + t + ' ' + g[1]).trim() + '"' + (g[2] === 'evenodd' ? ' clip-rule="evenodd"' : '') + '/>';
      });
    });
    this.defs.push('<clipPath id="' + cid + '" clipPathUnits="userSpaceOnUse">' + geo + '</clipPath>');
    return cid;
  };

  Writer.prototype.layer = function (ly, below, index) {
    var scale = Math.sqrt(Math.abs(ly.sx * ly.sy)) || 1.0, st = ly.stroke, body;
    if (ly.kind === 'line') {
      body = this.shapes(ly, ' fill="none" stroke="' + st.c + '"' + opacityAttr('stroke-opacity', st.a) + ' stroke-width="' + num(st.w / scale) +
        '" stroke-linecap="' + ly.cap + '" stroke-linejoin="' + st.join + '"');
    } else {
      var fill = this.paint(ly.fill), stroke = '';
      if (st.w > 0) {
        var w = st.w * (st.align === 'center' ? 1 : 2) / scale;
        stroke = ' stroke="' + st.c + '"' + opacityAttr('stroke-opacity', st.a) + ' stroke-width="' + num(w) + '" stroke-linejoin="' + st.join + '"';
      }
      if (!stroke) body = this.shapes(ly, fill);
      else if (st.align === 'center') body = this.shapes(ly, fill + stroke);
      else if (st.align === 'outside') body = this.shapes(ly, fill + stroke + ' paint-order="stroke"');
      else {
        var cid = this.clipOf(ly);
        body = this.shapes(ly, fill) + '<g clip-path="url(#' + cid + ')">' + this.shapes(ly, ' fill="none"' + stroke) + '</g>';
      }
    }
    var attrs = '';
    if (ly.opacity !== 1) attrs += ' opacity="' + num(ly.opacity) + '"';
    if (ly.blend !== 'normal') attrs += ' style="mix-blend-mode:' + ly.blend + '"';
    attrs += this.filter(ly.fx);
    var tagged = this.tag ? ' data-l="' + index + '"' : '';
    var out;
    if (ly.clip && below) out = '<g' + tagged + ' clip-path="url(#' + this.clipOf(below) + ')"><g' + attrs + '>' + body + '</g></g>';
    else out = '<g' + tagged + attrs + '>' + body + '</g>';
    return out;
  };

  Writer.prototype.document = function (doc) {
    var groups = {}, parts = [], current = null, run = [], self = this;
    doc.groups.forEach(function (g) { groups[g.id] = g; });
    function flush() {
      if (!run.length) return;
      if (current === null) parts.push.apply(parts, run);
      else {
        var g = groups[current];
        if (!g.hidden) parts.push('<g' + (g.opacity !== 1 ? ' opacity="' + num(g.opacity) + '"' : '') + '>' + run.join('') + '</g>');
      }
      run = [];
    }
    var below = null;
    doc.layers.forEach(function (ly, i) {
      if (ly.group !== current) { flush(); current = ly.group; }
      if (!ly.hidden) run.push(self.layer(ly, below, i));
      below = ly;
    });
    flush();
    this.defs.unshift('<clipPath id="' + this.prefix + 'canvas"><rect width="512" height="512"/></clipPath>');
    return '<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512"><defs>' + this.defs.join('') +
      '</defs><g clip-path="url(#' + this.prefix + 'canvas)" style="isolation:isolate">' + parts.join('') + '</g></svg>';
  };

  function svg(doc, libs, opts) { return new Writer(libs[doc.lib], opts).document(doc); }

  /* The editor document of a clan's preset emblem (shape in c1 with a faint light outline, icon in c2), as starter() */
  function starter(emblem, colours) {
    var n = colours.length, c1 = colours[(get(emblem, 'c1', 0) % n + n) % n], c2 = colours[(get(emblem, 'c2', 1) % n + n) % n];
    return { v: 1, lib: 1, groups: [], layers: [
      { id: 'base', kind: 'shape', name: 'Shape', ref: 'emblem-' + get(emblem, 'shape', 0),
        fill: { type: 'solid', c: c1, a: 1 }, stroke: { w: 10.5, c: '#ffffff', a: 0.28, align: 'center', join: 'round' } },
      { id: 'icon', kind: 'icon', name: 'Icon', ref: 'emblem-' + get(emblem, 'icon', 0), fill: { type: 'solid', c: c2, a: 1 } }] };
  }

  var api = { starter: starter, LogoError: LogoError, Library: Library, Writer: Writer, check: check, svg: svg, textsOf: textsOf, num: num, round3: round3,
    shiftPath: shiftPath, affinePath: affinePath, DEG: DEG,
    LIMITS: { DOC_MAX: DOC_MAX, MAX_LAYERS: MAX_LAYERS, MAX_GROUPS: MAX_GROUPS, MAX_TEXT_LAYERS: MAX_TEXT_LAYERS, TEXT_MAX: TEXT_MAX, NAME_MAX: NAME_MAX },
    BLENDS: BLENDS, ALIGNS: ALIGNS, JOINS: JOINS, CAPS: CAPS, LINE_TYPES: LINE_TYPES };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.TCPLogo = api;
})(this);
