// PHome Madplan – sidepanelet. Registreres af integrationen (__init__._panel → panel_custom).
// Logikken for afdelinger, tilbud, "bruges på" og gæster er flyttet ordret fra madplan-kort.js (Idéer fra Clahen86/ha-madplan, MIT; koden er egen).
// Byg: H tools/saml_panel.py (fra www-src/panel-ui.js). Test: node tests/js/test_panel.mjs
(() => {
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
  const DAGE = ['Mandag', 'Tirsdag', 'Onsdag', 'Torsdag', 'Fredag', 'Lørdag', 'Søndag'];
  // Rækkefølgen gennem butikken. Skal den ændres, flyttes linjerne her.
  const AFD = [
    ['groent', 'Frugt og grønt', 'mdi:fruit-cherries', '#6fcf7f'], ['broed', 'Brød', 'mdi:baguette', '#e0b070'],
    ['koed', 'Kød, kylling og fisk', 'mdi:food-drumstick', '#f08a7a'], ['paalaeg', 'Pålæg', 'mdi:food-steak', '#eaa0b4'],
    ['konserves', 'Konserves og glas', 'mdi:package-variant-closed', '#f0a35c'], ['toer', 'Pasta, ris og mel', 'mdi:pasta', '#e6cf6a'],
    ['smag', 'Krydderier, olie og sauce', 'mdi:shaker-outline', '#c79a6b'], ['mejeri', 'Mælk, ost og æg', 'mdi:cheese', '#8fc7ff'],
    ['frost', 'Frost', 'mdi:snowflake', '#7be0f0'], ['drikke', 'Drikkevarer', 'mdi:bottle-soda', '#b79cf2'],
    ['snack', 'Slik og snacks', 'mdi:cookie', '#f2a0d0'], ['hus', 'Husholdning', 'mdi:spray-bottle', '#7be3cb'],
    ['pleje', 'Pleje og baby', 'mdi:baby-bottle-outline', '#a8d0c0'], ['dyr', 'Dyr', 'mdi:paw', '#c0b090'], ['andet', 'Andet', 'mdi:basket-outline', '#9bb0c7'],
  ];
  // Første regel, der passer, vinder – derfor står de snævre før de brede ("tomatpuré" før "tomat").
  // « og » er ordgrænser, der kender æøå (det gør \b ikke).
  const REGLER = [
    ['dyr', 'katte|hundemad|hundefoder|krybdyrfoder|krybdyrmad|foder»|markmus|fårekylling|melorm'],
    ['pleje', 'shampoo|«balsam»|tandpasta|tandbørst|«deo|håndcreme|solcreme|ansigts|«ble»|bleer|vådservi|«bind»|tampon|plaster|panodil|ipren|vitamin|barber|bodylotion|vatpind|sutte'],
    ['hus', 'opvask|sæbe|vaskemid|vaskepulv|skyllemid|rodalon|spray|«klor|rengør|afkalk|poser?»|stann?iol|sølvpapir|bagepapir|film»|køkkenrulle|toiletpapir|toiletrens|serviet|stearinlys|fyrfadslys|batteri|tændstik|karklud|lyspære|duftfrisker'],
    ['frost', 'frost|frossen|frosne|dybfros|isterning|«is»|vaniljeis|flødeis|ispind|islagkage|pommes|kartoffelbåd|wokgrønt|wokbland|grøntsagsbland|«ærter»|fiskepind'],
    ['konserves', 'tomatpur|(hakkede|flåede|soltørrede) tomater|passata|kokosmælk|kidney|kikært|(sorte|hvide|brune|bagte) bønner|baked beans|«majs»|«tun»|makrel i|oliven»|syltede|pickles|asier|agurkesalat|marmelade|nutella|honning|peanutbutter|peanutsmør|jalape|cornichon|kapers'],
    ['groent', 'peberfrugt|snackpeber|spidspeber|(rød|gul|grøn|orange|rødt|gult) peber|peberrod'],
    ['smag', 'karry|paprika|spidskommen|oregano|timian|kanel|gurkemeje|garam|muskat|laurbær|«salt»|«peber»|krydderi|bouillon|fond»|sauce|sovs|«soja|ketchup|sennep|mayo|remoulade|dressing|eddike|balsamico|olie»|pesto|salsa|chilipulver|chiliflager|hvidløgspulver|løgpulver|citronsaft|limesaft|tahin|sambal|tørrede? (urter|basilikum|persille|chili)|spice|sirup'],
    ['snack', 'chips|slik|chokolade(?!mælk)|lakrids|vingummi|karamel|bolsje|kiks|popcorn|snack|snacs?»|nødder|mandler|cashew|peanuts|småkage|«kage|muffin|müslibar|proteinbar|saltstæng|ostepops|tørret frugt|figenstang'],
    ['paalaeg', 'pålæg|postej|spegepølse|salami|rullepølse|hamburgerryg|skinke(?!strim|steg|schnitzel|tern)|hummus|roastbeef|chorizo|prosciutto|makrelsalat'],
    ['koed', 'kødbolle|frikadel'],
    ['broed', 'knækbrød|brød(?!krum)|bolle»|boller»|flute|baguette|«pita|tortilla|«wraps?»|naan|toast|croissant|ciabatta|rundstyk|pizzabund'],
    ['drikke', 'sodavand|«cola|pepsi|fanta|juice|saft»|saftevand|«vand»|kildevand|danskvand|mineralvand|«øl»|«vin»|rødvin|hvidvin|kaffe|«te»|tebreve|energidrik|monster|red ?bull|kakaomælk|chokolademælk|cider|smoothie'],
    ['toer', 'nudler'],
    ['mejeri', 'mælk|smør»|smørbar|margarine|lurpak|fløde|creme ?fraiche|crème|«creme»|skyr|yoghurt|jogurt|ost»|«ost|mozzarella|parmesan|feta|cheddar|«æg»|skrabeæg|ymer|«a38»|koldskål|«gær»|pizzadej|butterdej|tærtedej|tofu|ricotta|mascarpone|halloumi'],
    ['koed', 'kød|kylling|okse|«gris|svine|kalkun|kalve?»|«lamme?|flæsk|medister|pølse|karbonade|kotelet|bøf|schnitzel|mørbrad|ribben|steg»|bacon|«and»|andebryst|laks|torsk|«sej»|rødspætte|fisk|rejer|kebab|fars»|hakket|skinke|kuller|makrel|ørred|entrecote|culotte|nakkefilet'],
    ['toer', 'pasta|spaghetti|penne|makaroni|lasagne|«ris»|(jasmin|basmati|grød|sushi)ris|risotto|couscous|bulgur|quinoa|mel»|sukker|rasp»|brødkrum|gryn|müsli|mysli|cornflakes|granola|linser|bagepulv|natron|vanilje|kakao|rosin|husblas|morgenmad|tørgær|tacoskal|marcipan|perlebyg'],
    ['groent', 'frugt|grønt|kartof|løg|gulerod|gulerødd|broccoli|blomkål|kål|porre|squash|aubergine|agurk|tomat|salat|spinat|majskolbe|bønner|champignon|svampe|selleri|pastinak|rødbede|ingefær|chili|persille|basilikum|koriander|purløg|dild|mynte|rosmarin|citron|lime|æble|banan|appelsin|«pærer?»|druer|bær»|melon|avocado|mango|ananas|kiwi|klementin|clementin|mandarin|rucola|radise|spirer|edamame|asparges|fennikel|nektarin|fersken|blomme|urter|iceberg'],
  ].map(([a, r]) => [a, new RegExp(r.replaceAll('«', '(?:^|[^a-zæøåéèü])').replaceAll('»', '(?![a-zæøåéèü])'))]);
  const del = s => { const r = String(s || '').replace(/\s*\((tilbud|gæster [a-zæøå]+)\)/gi, '').trim(), i = r.search(/\s[-–]\s/); return i > 0 ? [r.slice(0, i).trim(), r.slice(i + 3).trim()] : [r, '']; };
  const afdeling = s => { const [n, m] = del(s), hel = n.toLowerCase(), kort = hel.replace(/\(.*?\)/g, '').replace(/\s+(til|fra)\s.*$/, '').trim();
    if (/dåse/.test(m.toLowerCase()) && /tomat|majs|bønner|linser|tun|ananas|fersken/.test(hel)) return 'konserves';
    for (const t of [kort, hel]) for (const [a, r] of REGLER) if (r.test(t)) return a;
    return 'andet'; };
  // Hvilke dage varen bruges (samme sammenligning som de gamle varekort).
  const brugesPaa = (summary, retter) => { const navn = del(summary)[0].replace(/\s*\d.*$/, '').toLowerCase().trim(), ord = navn.split(/\s+/)[0] || '', rx = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const kand = [navn, ord, ord.replace(/(er|r|e)$/, '')].filter((x, i, a) => x.length >= 3 && a.indexOf(x) === i);
    return retter.filter(r => { const ing = (String(r.description || '').split('INGREDIENSER:')[1] || '').split('FREMGANGSMÅDE:')[0].toLowerCase();
      return kand.some(k => new RegExp('(^|[^a-zæøå])' + rx(k)).test(ing)) || ing.split(/[^a-zæøå]+/).some(w => w.length >= 5 && navn.includes(w)); })
      .map(r => DAGE.indexOf(String(r.summary || '').split(' - ')[0].replace(/^Næste søndag$/, 'Søndag'))).filter(i => i >= 0).sort((a, b) => a - b).map(i => DAGE[i].slice(0, 3).toLowerCase() + '.'); };

  // ---------- Tilbud: avisens overskrift ("Hakket grisekød eller medister") sammenlignet med varen ----------
  const BUTIK = b => /rema/i.test(b || '') ? '11deC' : /lidl/i.test(b || '') ? '71c90' : null;
  const STOP = new Set('i med og til af på eller den det en et stk pk frisk friske økologisk økologiske øko dansk danske hel hele naturel lille stor store magert mager lækkert nemt rema madværket lidl'.split(' '));
  // Ord i tilbuddet, der gør det til en anden vare, når de ikke står på listen.
  const ANDEN = new Set('søde røget røgede vegetar vegansk vegetarisk plante soltørrede syltede chips confiteret confiterede stegte pulled is kakao tørrede tørret smeltet smøre fintskåret varmrøget varmrøgede koldrøget gravad mini grøntsager'.split(' '));
  const stamme = w => w.replace(/(erne|ene|er|r|e|s)$/, m => w.length - m.length >= 3 ? '' : m);
  const ordene = t => (String(t).toLowerCase().match(/[a-zæøåéü]+(?:-[a-zæøåéü]+)*/g) || []).filter(w => w.length > 1 && !STOP.has(w));
  const passer = (summary, overskrift) => { const dele = String(overskrift).split(/\s+eller\s+|\s*[\/,]\s*/).filter(Boolean), min = afdeling(summary), afd = dele.map(d => afdeling(d));
    const daase = afd.includes('konserves'); if ((daase && min !== 'konserves') || /indbagt/i.test(overskrift)) return null;
    const v = ordene(del(summary)[0].replace(/\(.*?\)/g, '').replace(/\s+(til|fra)\s.*$/, '')).filter(w => !(daase && /^(hakkede|flåede)$/.test(w))); if (!v.length) return null; const vs = v.map(stamme);
    for (const d of dele) { if (/-$/.test(d.trim())) continue; /* "Reje- eller skinkeost" er ikke rejer */ const alle = ordene(d), as = alle.map(stamme), hoved = ordene(d.split(/\s(?:med|i|til|af|på|uden)\s/)[0]).pop();
      if (!hoved || !vs.includes(stamme(hoved)) || !vs.every(w => as.includes(w)) || alle.some(w => ANDEN.has(w) && !v.includes(w))) continue;
      const a = afdeling(d); if (a !== min && a !== 'andet' && min !== 'andet' && !daase) continue;
      return {flere: dele.length > 1}; }
    return null; };
  const bedsteTilbud = (summary, tilbud, nu = Date.now()) => { const m = []; for (const t of tilbud) { const p = passer(summary, t.h); if (p) m.push({...t, ...p, snart: t.fra > nu}); }
    return m.sort((a, b) => a.snart - b.snart || (a.enhed === b.enhed && a.maengde && b.maengde ? a.pris / a.maengde - b.pris / b.maengde : a.pris - b.pris))[0] || null; };
  const kr = p => p.toLocaleString('da-DK', {minimumFractionDigits: p % 1 ? 2 : 0, maximumFractionDigits: 2}) + ' kr.';
  const dato = t => new Date(t).toLocaleDateString('da-DK', {day: 'numeric', month: 'short'});
  const laesTilbud = o => { const q = o.quantity || {}, st = q.size || {}, f = q.unit?.si?.factor || 1, tid = x => Date.parse(String(x).replace(/\+0000$/, 'Z'));
    return {h: o.heading, pris: o.pricing?.price, st: !st.from ? '' : q.unit?.symbol === 'pcs' ? (st.from > 1 ? st.from + ' stk' : '') : `${String(st.from).replace('.', ',')} ${q.unit?.symbol || ''}`.trim(), maengde: st.from ? st.from * f * (q.pieces?.from || 1) : 0, enhed: q.unit?.si?.symbol || '', antal: q.pieces?.from || 1, fra: tid(o.run_from), til: tid(o.run_till)}; };

  // ---------- Gæster: mængder ganges op, originalen gemmes i selve opskriften ----------
  let GRUND = 2.75; // familiens samlede portioner – sættes fra madplanens status
  const ENH = '(kg|gram|g|dl|ml|cl|liter|l|spsk|tsk|stk|dåser?|fed|glas|pakker?|bundter?)';
  const TAL = '(\\d+\\s+\\d\\/\\d|\\d+\\/\\d|\\d+(?:[.,]\\d+)?)';
  const tilTal = t => { const m = String(t).trim().match(/^(?:(\d+)\s+)?(\d+)\/(\d+)$/); return m ? Number(m[1] || 0) + m[2] / m[3] : Number(String(t).replace(',', '.')); };
  const rund = (n, u = '') => { u = u.toLowerCase(); if (/^(g|gram|ml)$/.test(u)) return n >= 100 ? Math.round(n / 10) * 10 : n >= 20 ? Math.round(n / 5) * 5 : Math.round(n); if (/^(kg|l|liter)$/.test(u)) return Math.round(n * 10) / 10; if (/^(dl|spsk|tsk)$/.test(u)) return Math.max(.5, Math.round(n * 2) / 2); if (u === 'cl') return Math.round(n); return Math.ceil(n * 2 - .01) / 2; };
  const vis = n => String(n).replace('.', ',');
  const ING = new RegExp(`^(\\s*(?:ca\\.?\\s*)?)${TAL}(?:\\s*[-–]\\s*(\\d+(?:[.,]\\d+)?))?(\\s*)(?:${ENH}(?![a-zæøå]))?(.*)$`, 'is');
  const TRIN = new RegExp(`${TAL}(?:(\\s*[-–]\\s*)(\\d+(?:[.,]\\d+)?))?(\\s*)${ENH}(?![a-zæøå])`, 'gi');
  const ingDele = t => t.replace(/(\d),(\d)/g, '$1§$2').split(/[,\n]/).map(x => x.replaceAll('§', ',').trim()).filter(Boolean);
  const skalerIng = (t, f) => ingDele(t).map(x => x.replace(ING, (_, a, n, n2, sp, u, rest) => a + vis(rund(tilTal(n) * f, u)) + (n2 ? '-' + vis(rund(tilTal(n2) * f, u)) : '') + sp + (u || '') + rest)).join(', ');
  const skalerTrin = (t, f) => t.replace(TRIN, (_, n, bind, n2, sp, u) => vis(rund(tilTal(n) * f, u)) + (n2 ? bind + vis(rund(tilTal(n2) * f, u)) : '') + sp + u);
  const dele = d => { const a = d.indexOf('INGREDIENSER:') + 13, b = d.indexOf('FREMGANGSMÅDE:'), c = b + 14, e = d.indexOf('MIN PORTION:'); return a > 12 && b > a && e > c ? [d.slice(0, a), d.slice(a, b), d.slice(b, c), d.slice(c, e), d.slice(e)] : null; };
  const gaester = d => { const m = String(d || '').match(/^GÆSTER: (\d+)\|(\d+)$/m); return m ? [Number(m[1]), Number(m[2])] : null; };
  const gTekst = (v, b) => [v && `${v} ${v === 1 ? 'voksen' : 'voksne'}`, b && `${b} ${b === 1 ? 'barn' : 'børn'}`].filter(Boolean).join(' og ');
  // v og b = 0 giver den oprindelige opskrift tilbage, tegn for tegn.
  const medGaester = (desc, navn, dag, v, b) => { const p = dele(desc); if (!p || !desc.startsWith('AI-MADPLAN\n')) return null;
    const gemt = desc.match(/^UDEN GÆSTER: (.*)$/m), [ing, trin, linje] = gemt ? JSON.parse(gemt[1]) : [p[1], p[3], p[0].split('\n')[1]], f = (GRUND + v + b * .5) / GRUND;
    const hoved = p[0].split('\n').filter(l => !/^(UDEN )?GÆSTER: /.test(l)); hoved[1] = linje;
    if (!v && !b) return {beskrivelse: hoved.join('\n') + ing + p[2] + trin + p[4], koeb: [], f: 1};
    hoved.splice(1, 1, `${navn} (med gæster: ${gTekst(v, b)})`, `GÆSTER: ${v}|${b}`, 'UDEN GÆSTER: ' + JSON.stringify([ing, trin, linje]));
    const slut = t => t.match(/\s*$/)[0];
    const koeb = ingDele(ing).map(x => { const m = x.match(ING); if (!m) return null; const u = (m[5] || '').toLowerCase(), n = m[6].replace(/\(.*?\)/g, '').trim(), ekstra = tilTal(m[2]) * (f - 1);
      if (!n || /^(spsk|tsk)$/.test(u) || afdeling(n) === 'smag') return null;
      const antal = /^(g|gram|ml)$/.test(u) ? Math.ceil(ekstra / 10) * 10 : /^(kg|l|liter)$/.test(u) ? Math.ceil(ekstra * 10) / 10 : u === 'dl' ? Math.ceil(ekstra * 2) / 2 : Math.ceil(ekstra - .01);
      return antal > 0 ? `${n[0].toUpperCase() + n.slice(1)} - ${vis(antal)}${u ? ' ' + u : ' stk'} (gæster ${dag.toLowerCase()})` : null; }).filter(Boolean);
    return {beskrivelse: hoved.join('\n') + ' ' + skalerIng(ing, f) + slut(ing) + p[2] + skalerTrin(trin, f) + p[4], koeb, f}; };

  // ===================== PHome Madplan – panelet (søsterapp til Wattlas) =====================
  // Data: todo-listerne via todo/item/subscribe, sensor.phome_madplan_status, vægtsensorerne. Handlinger: HA's todo-tjenester og appens egne.
  const DOMÆNE = 'phome_madplan';
  const LISTE = {retter: 'todo.phome_madplan', indkob: 'todo.phome_indkobsliste', lager: 'todo.phome_lager'};
  const MDR = ['januar', 'februar', 'marts', 'april', 'maj', 'juni', 'juli', 'august', 'september', 'oktober', 'november', 'december'];
  const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  const plusDage = (d, n) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };
  const fraIso = s => { const [y, m, d] = String(s).slice(0, 10).split('-').map(Number); return new Date(y, m - 1, d); };
  const dagNavn = s => DAGE[(fraIso(s).getDay() + 6) % 7];
  // Tidspunkt for sidste vask: "i dag 14:05", "i går 21:30" eller "3. december"
  const naar = (t, nu = new Date()) => { const d = new Date(t), dg = Math.round((new Date(nu.toDateString()) - new Date(d.toDateString())) / 864e5),
    kl = d.toLocaleTimeString('da-DK', {hour: '2-digit', minute: '2-digit'}); return dg === 0 ? `i dag ${kl}` : dg === 1 ? `i går ${kl}` : `${d.getDate()}. ${MDR[d.getMonth()]}`; };
  const pæn = s => `${dagNavn(s)} ${fraIso(s).getDate()}. ${MDR[fraIso(s).getMonth()]}`;

  // Opskriftens felter (samme opdeling som de gamle opskriftssider: ingredienser ved komma, trin ved "2. ")
  const FELT = ['FORBEREDELSESTID', 'TILBEREDNINGSTID', 'SAMLET TID', 'INGREDIENSER', 'FREMGANGSMÅDE', 'MIN PORTION', 'FAMILIENS PORTIONER', 'TILBEHØR', 'FORBEREDELSE'];
  // MIN PORTION → én række pr. person på kur. Én på kur: teksten er hans/hendes; flere: "Anna: …; Mads: …" deles op.
  const kurPortioner = (tekst, navne) => {
    if (!tekst) return [];
    const dele = tekst.split(/;\s*(?=[A-ZÆØÅ][\wæøåÆØÅ-]*:)/).map(x => x.trim()).filter(Boolean);
    return dele.map(x => { const m = x.match(/^([A-ZÆØÅ][\wæøåÆØÅ-]*):\s*(.+)$/);
      return m && navne.includes(m[1]) ? [m[1], m[2]] : [navne.length === 1 ? navne[0] : null, x]; });
  };
  const felter = desc => {
    const d = String(desc || ''), ud = {navn: (d.split('\n')[1] || '').trim()};
    for (const f of FELT) {
      const m = d.match(new RegExp(`(?:^|\\n)${f}:([\\s\\S]*?)(?=\\n(?:${FELT.join('|')}|GÆSTER|UDEN GÆSTER):|$)`));
      ud[f] = m ? m[1].trim() : '';
    }
    ud.ingredienser = ud.INGREDIENSER.replace(/(\d),(\d)/g, '$1§$2').replace(/\([^)]*\)/g, x => x.replaceAll(',', '§')).split(/[,\n]/).map(x => x.replaceAll('§', ',').trim().replace(/^[-•.\s]+|[.\s]+$/g, '')).filter(Boolean);
    ud.trin = ud.FREMGANGSMÅDE.split(/\s*(?:^|\s)\d{1,2}[.)]\s+/).map(x => x.trim()).filter(Boolean);
    return ud;
  };
  const minutter = s => (String(s || '').match(/\d+/) || [''])[0];
  const lagerSted = p => { const l = String(p.description || '').split('\n')[0]; return /^Krydderi/.test(l) ? 'krydderi' : /^I skabet/.test(l) ? 'skab' : /^(På køl|Tøet)/.test(l) ? 'koel' : 'fryser'; };
  const bruges = p => { const m = String(p.description || '').match(/Bruges (\d{4}-\d{2}-\d{2}): ([^\n]+)/); return m ? {dato: m[1], ret: m[2].trim()} : null; };
  const STED = {fryser: ['Fryser', 'mdi:snowflake'], koel: ['Køleskab', 'mdi:fridge-outline'], skab: ['Skab', 'mdi:archive-outline'], krydderi: ['Krydderier', 'mdi:shaker-outline']};

  // "Hvorfor er retten med?" – kun det, lageret, tilbuddene eller familiens svar kan underbygge
  const hvorfor = (ret, lager, butik) => {
    const navn = ret.summary.split(' - ').slice(1).join(' - '), ud = [];
    for (const p of lager) { const b = bruges(p); if (b && b.ret === navn) ud.push([p.summary, `fra ${STED[lagerSted(p)][0].toLowerCase()} (${String(p.description).split('\n')[0].toLowerCase()})`]); }
    for (const i of felter(ret.description).ingredienser.filter(x => /\(tilbud\)/i.test(x))) ud.push([i.replace(/\s*\(tilbud\)/i, ''), `er på tilbud${butik ? ' i ' + butik : ''}`]);
    if (/IKKE lavet/i.test(ret.description)) ud.push(['Retten', 'blev ikke lavet sidste uge, så varerne er hjemme']);
    return ud;
  };

  const CSS = `
:host{--bg:#1a1020;--kort:rgba(43,29,46,.72);--fast:#231726;--kant:rgba(255,244,226,.12);--tekst:#fff4e2;--dæmp:#c9b8b0;--svag:#8f7b80;
 --rav:#ff7a52;--rav-b:rgba(255,122,82,.10);--tu:#5cc283;--tu-b:rgba(92,194,131,.10);--grøn:#4ade80;--grøn-b:rgba(74,222,128,.10);--or:#fb923c;--rød:#fb7185;
 display:block;min-height:100vh;color:var(--tekst);font:15px/1.45 Roboto,"Segoe UI",system-ui,sans-serif;
 background:radial-gradient(ellipse at 12% 0%,#2b1d2e 0%,var(--bg) 55%) fixed,var(--bg)}
*{box-sizing:border-box}button,input,select{font:inherit;color:inherit}button{background:none;border:0;cursor:pointer}
button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{outline:2px solid var(--tu);outline-offset:2px;border-radius:10px}
.app{max-width:1280px;margin:0 auto;padding:14px max(16px,env(safe-area-inset-right)) 40px max(16px,env(safe-area-inset-left));display:flex;flex-direction:column;gap:16px}
header{display:flex;align-items:center;gap:14px;flex-wrap:wrap;justify-content:space-between}
.brand{display:flex;align-items:center;gap:10px}.brand svg{width:46px;height:36px}
.brand .navn{font-size:21px;font-weight:800;letter-spacing:.01em;white-space:nowrap}.brand b{color:var(--tu)}.brand em{font-style:normal;color:var(--rav)}
nav{display:flex;gap:4px;background:rgba(35,23,38,.8);padding:5px;border-radius:14px;border:1px solid var(--kant);box-shadow:0 0 24px rgba(92,194,131,.08);overflow-x:auto;max-width:100%;scrollbar-width:none}
nav button{display:flex;align-items:center;gap:6px;padding:8px 14px;font-size:13px;font-weight:600;letter-spacing:.04em;color:#d9c9c0;border-radius:10px;white-space:nowrap}
nav button:hover{background:rgba(92,194,131,.08)}
nav button.on{background:linear-gradient(135deg,rgba(92,194,131,.25),rgba(167,139,250,.25));color:#fff;box-shadow:inset 0 0 0 1px rgba(92,194,131,.5),0 0 16px rgba(92,194,131,.25)}
ha-icon{--mdc-icon-size:18px}
.grid{display:grid;gap:16px;grid-template-columns:minmax(0,2fr) minmax(0,1fr);align-items:start}
.aften{display:grid;gap:16px;grid-template-columns:minmax(0,2fr) minmax(0,1fr);grid-template-areas:"a s" "r s";align-items:start}
.aften>.a{grid-area:a}.aften>.s{grid-area:s}.aften>.r{grid-area:r}
.kol{display:flex;flex-direction:column;gap:16px;min-width:0}
.kort{background:var(--kort);border:1px solid var(--kant);border-radius:18px;padding:18px 20px;min-width:0}
.kort.rav{border-color:rgba(255,122,82,.45);box-shadow:0 0 32px rgba(255,122,82,.07);background:linear-gradient(160deg,var(--rav-b),transparent 45%),var(--kort)}
.kort.lavet{border-color:rgba(74,222,128,.45);background:linear-gradient(160deg,var(--grøn-b),transparent 45%),var(--kort)}
.kort.or{border-color:rgba(251,146,60,.45);background:linear-gradient(160deg,rgba(251,146,60,.10),transparent 50%),var(--kort)}
.et{display:flex;align-items:center;gap:8px;font-size:12px;font-weight:700;letter-spacing:.14em;text-transform:uppercase;margin:0 0 12px}
.et ha-icon{color:var(--tu);--mdc-icon-size:16px}.or .et ha-icon{color:var(--or)}.et .pill{margin-left:auto}
.pill{font-size:11px;padding:3px 10px;border-radius:20px;font-weight:700;letter-spacing:.06em;white-space:nowrap}
.pill.rav{background:rgba(255,122,82,.14);color:var(--rav)}.pill.ok{background:var(--grøn-b);color:var(--grøn)}.pill.tu{background:var(--tu-b);color:var(--tu)}.pill.or{background:rgba(251,146,60,.14);color:var(--or)}
.dag{font-size:13px;color:var(--rav);font-weight:700;letter-spacing:.1em;text-transform:uppercase}.lavet .dag{color:var(--grøn)}
h1{font-size:clamp(26px,4.2vw,40px);line-height:1.12;margin:8px 0 14px;font-weight:900;text-wrap:balance}
h2{margin:0;font-size:20px}
.fakta{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:18px}
.fakta span{background:rgba(255,255,255,.04);border:1px solid var(--kant);border-radius:10px;padding:5px 10px;font-size:13px;color:var(--dæmp)}.fakta b{color:var(--tekst);font-weight:600}
.knapper{display:flex;gap:10px;flex-wrap:wrap}
.knap{display:inline-flex;align-items:center;gap:8px;padding:12px 18px;border-radius:12px;font-weight:700;font-size:15px;min-height:46px;
 background:linear-gradient(135deg,rgba(92,194,131,.28),rgba(92,194,131,.12));color:#fff;box-shadow:inset 0 0 0 1px rgba(92,194,131,.55)}
.knap.sek{background:transparent;color:var(--tu);box-shadow:inset 0 0 0 1px var(--kant)}
.knap.ok{background:linear-gradient(135deg,rgba(74,222,128,.24),rgba(74,222,128,.08));box-shadow:inset 0 0 0 1px rgba(74,222,128,.55)}
.knap.lille{padding:8px 12px;font-size:13px;min-height:38px;border-radius:10px}
.knap[disabled]{opacity:.5;cursor:default}
.hvorfor{margin-top:16px;border-top:1px solid var(--kant);padding-top:12px}
.hvorfor summary{cursor:pointer;color:var(--dæmp);font-size:13px;font-weight:600}
.hvorfor ul{margin:10px 0 0;padding-left:18px;color:var(--dæmp);font-size:14px}.hvorfor li b{color:var(--tekst);font-weight:600}
.rk{display:flex;align-items:center;gap:12px;padding:11px 0;border-top:1px solid var(--kant);min-width:0}.rk:first-of-type{border-top:0}
.tx{flex:1;min-width:0}.tx b{display:block;font-weight:600;overflow-wrap:anywhere}.tx small{color:var(--dæmp);font-size:12.5px;display:block}
.klik{text-align:left;border-radius:12px;padding:11px 8px;margin:0 -8px;width:calc(100% + 16px)}.klik:hover{background:rgba(92,194,131,.05)}
.dm{width:44px;flex:none;text-align:center;font-size:11px;font-weight:700;letter-spacing:.08em;color:var(--dæmp);text-transform:uppercase;line-height:1.2}
.dm i{display:block;font-style:normal;font-size:18px;color:var(--tekst);letter-spacing:0}.idag .dm,.idag .dm i{color:var(--rav)}
.fl{width:22px;height:22px;border-radius:50%;display:grid;place-items:center;flex:none;background:var(--grøn-b);color:var(--grøn)}.fl ha-icon{--mdc-icon-size:14px}
.stor{font-size:17px;font-weight:700;margin:0 0 4px}.dæmp{color:var(--dæmp);font-size:13.5px;margin:0 0 12px}
.tæl{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}.tæl b{font-size:40px;font-weight:900;color:var(--tu);line-height:1}
.afd{margin-top:14px;background:rgba(255,255,255,.025);border:1px solid var(--kant);border-left:4px solid var(--afd,var(--tu));border-radius:14px;padding:2px 10px 2px 12px}
.afd h3{display:flex;align-items:center;gap:8px;font-size:12px;letter-spacing:.14em;text-transform:uppercase;color:var(--afd,var(--dæmp));margin:10px 0 2px}.afd h3 span{margin-left:auto;color:var(--dæmp);letter-spacing:0}
.menu{width:44px;height:44px;border-radius:12px;color:var(--tekst);display:grid;place-items:center}.menu ha-icon{--mdc-icon-size:24px}
.vare{display:flex;align-items:center;gap:12px;width:100%;text-align:left;padding:12px 6px;border-top:1px solid var(--kant);min-height:56px}
.vr{display:flex;align-items:center;min-width:0}.vr .vare{flex:1;min-width:0}.vr:first-of-type .vare{border-top:0}
.boks{width:26px;height:26px;border-radius:8px;border:2px solid rgba(92,194,131,.55);flex:none;display:grid;place-items:center}
.købt .boks{background:var(--grøn);border-color:var(--grøn);color:#06101f}.købt .tx b{text-decoration:line-through;color:var(--dæmp)}
.pris{text-align:right;font-size:12px;color:var(--rav);line-height:1.3;flex:none}.pris b{display:block;font-size:15px}
.gentag{width:40px;height:40px;border-radius:10px;color:var(--svag);flex:none}.gentag.on{color:var(--tu)}
.felt{display:flex;gap:8px;margin-top:12px;flex-wrap:wrap}
.felt input,.felt select,textarea{flex:1;min-width:0;background:rgba(255,255,255,.04);border:1px solid var(--kant);border-radius:12px;padding:12px 14px;color:var(--tekst)}
.felt select{flex:0 0 auto}
textarea{width:100%;resize:vertical;min-height:70px}
.felt input::placeholder,textarea::placeholder{color:var(--svag)}
details.kurv summary{cursor:pointer;color:var(--dæmp);font-weight:600;font-size:14px;padding:8px 0}
.prøve{border:1px dashed rgba(255,122,82,.5);border-radius:12px;padding:8px 12px;color:var(--rav);font-size:13px}
.fejl{color:var(--rød);font-size:13.5px;margin:8px 0 0}
.app[hidden]{display:none}
.opskrift{padding:14px max(16px,env(safe-area-inset-right)) 40px max(16px,env(safe-area-inset-left))}  /* i panelets plads – HA's menu bliver stående */
.opskrift .ind{max-width:1100px;margin:0 auto;display:flex;flex-direction:column;gap:16px}
.tilbage{display:inline-flex;align-items:center;gap:6px;color:var(--tu);font-weight:700;padding:8px 0}
.to{display:grid;gap:16px;grid-template-columns:minmax(0,1fr) minmax(0,1.4fr);align-items:start}
.ingr{list-style:none;padding:0;margin:0;font-size:18px}.ingr li{padding:9px 0;border-top:1px solid var(--kant)}.ingr li:first-child{border-top:0}
.trin{list-style:none;padding:0;margin:0;counter-reset:t;font-size:19px;line-height:1.5}
.trin li{counter-increment:t;display:flex;gap:14px;padding:12px 0;border-top:1px solid var(--kant)}.trin li:first-child{border-top:0}
.trin li::before{content:counter(t);flex:none;width:34px;height:34px;border-radius:50%;display:grid;place-items:center;background:var(--tu-b);color:var(--tu);font-weight:900;font-size:16px;box-shadow:inset 0 0 0 1px rgba(92,194,131,.4)}
.port{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.port div{background:rgba(255,255,255,.03);border:1px solid var(--kant);border-radius:12px;padding:10px 12px;font-size:14px;color:var(--dæmp)}.port b{display:block;color:var(--tekst)}
.slør{position:fixed;inset:0;z-index:30;background:rgba(15,8,16,.7);display:grid;place-items:end center;padding:0 12px}
.ark{width:min(560px,100%);background:var(--fast);border:1px solid var(--kant);border-bottom:0;border-radius:20px 20px 0 0;padding:20px 20px calc(env(safe-area-inset-bottom) + 22px);display:flex;flex-direction:column;gap:12px;max-height:88vh;overflow-y:auto}
.valg{display:flex;flex-wrap:wrap;gap:8px}.valg button{padding:10px 14px;border-radius:12px;box-shadow:inset 0 0 0 1px var(--kant);font-weight:600;min-height:44px}
.valg button.on{box-shadow:inset 0 0 0 1px var(--tu);background:var(--tu-b);color:#fff}
.step{display:flex;align-items:center;justify-content:space-between;padding:8px 0;border-top:1px solid var(--kant)}.step div{display:flex;align-items:center;gap:12px}
.step button{width:42px;height:42px;border-radius:12px;box-shadow:inset 0 0 0 1px var(--kant);font-size:20px;font-weight:700;color:var(--tu)}.step output{min-width:24px;text-align:center;font-weight:700;font-size:18px}
.toast{position:fixed;left:50%;bottom:calc(env(safe-area-inset-bottom) + 18px);transform:translateX(-50%);z-index:40;background:#12223c;border:1px solid rgba(92,194,131,.45);border-radius:14px;padding:10px 10px 10px 16px;display:flex;align-items:center;gap:14px;box-shadow:0 10px 30px rgba(0,0,0,.5);max-width:calc(100% - 32px)}
.toast button{color:var(--tu);font-weight:700;padding:8px 10px}
.tal4{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:10px}
.tal4 div{background:rgba(255,255,255,.03);border:1px solid var(--kant);border-radius:12px;padding:10px 12px}.tal4 small{display:block;font-size:11px;color:var(--dæmp)}.tal4 b{font-size:22px}
.spark{width:100%;height:120px;display:block}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:6px 4px;border-top:1px solid var(--kant);text-align:left}th{color:var(--dæmp);font-weight:600}
.hygge{display:grid;grid-template-columns:1fr auto;gap:6px 12px;align-items:center;font-size:14px}
.hygge input{width:64px;background:rgba(255,255,255,.04);border:1px solid var(--kant);border-radius:10px;padding:6px 8px;color:var(--tekst);text-align:center}
@media (max-width:700px){.grid,.to{grid-template-columns:minmax(0,1fr)}.aften{grid-template-columns:minmax(0,1fr);grid-template-areas:"a" "s" "r"}.ingr{font-size:17px}.trin{font-size:18px}}
@media (max-width:520px){nav button{padding:8px 10px}nav button span{display:none}nav button.on span{display:inline}.kort{padding:16px}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}`;

  const LOGO = `<svg viewBox="0 30 256 196" aria-hidden="true"><path fill="#FF7A52" fill-rule="evenodd" d="M44 114 H212 V168 A36 36 0 0 1 176 204 H80 A36 36 0 0 1 44 168 Z M24 124 H44 V142 H24 Z M212 124 H232 V142 H212 Z M113 204 V191.1 A15 15 0 0 1 143 191.1 V204 Z"/><path fill="#5CC283" fill-rule="nonzero" d="M28 104 L128 46.26 L228 104 Z M174 50 H194 V90 H174 Z"/></svg>`;  // brand/kit/grydehuset-symbol-moerk.svg
  const ik = n => `<ha-icon icon="${n}"></ha-icon>`;
  const FANER = [['i-aften', 'I aften', 'mdi:silverware-fork-knife'], ['ugeplan', 'Ugeplan', 'mdi:calendar-week'], ['indkob', 'Indkøb', 'mdi:cart-outline'],
    ['lager', 'Lager', 'mdi:fridge-outline'], ['vaegt', 'Vægt og kost', 'mdi:scale-bathroom']];
  const HYGGE = [['Chips · hel pose (175 g)', 950], ['Chips · håndfuld (25 g)', 135], ['Dip med cremefraiche · spsk', 30], ['Skyrdip · spsk', 10],
    ['Popcorn · skål (25 g)', 120], ['Chokolade · række (20 g)', 110], ['Slik · håndfuld (25 g)', 90], ['Is · kugle', 100], ['Pizza · stykke (1/8)', 280],
    ['Øl · 33 cl', 140], ['Vin · glas', 120], ['Sodavand med sukker · 0,5 l', 210]];

  class PHomeMadplanPanel extends HTMLElement {
    constructor() { super(); this.L = {retter: [], indkob: [], lager: []}; this.S = {fane: 'i-aften'}; this.tilbud = []; this.hygge = {}; }
    set hass(h) {
      const første = !this._hass; this._hass = h;
      const st = h.states['sensor.phome_madplan_status'];
      GRUND = Number(st?.attributes?.portioner) || 2.75; // gæster regnes ud fra familiens egne portioner
      if (første) this._start(); else if (this._statusAendret(h)) this._vis();
    }
    set narrow(n) { this._narrow = n; const m = this.R?.querySelector('[data-menu]'); if (m) m.hidden = !n; }
    set panel(p) { this._panel = p; }
    // Kun gentegn, når madplanens egne tilstande er nye objekter (HA laver nye ved hver ændring) – ikke ved alle HA's ændringer
    _statusAendret(h) {
      const antal = Object.keys(h.states).length;
      if (antal !== this._antal) { this._antal = antal; this._kurIds = Object.keys(h.states).filter(id => id.startsWith('sensor.') && h.states[id].attributes?.person && 'ugens_maal' in h.states[id].attributes); }
      const nye = [h.states['sensor.phome_madplan_status'], ...(this._kurIds || []).map(id => h.states[id])];
      if (this._sidst && nye.length === this._sidst.length && nye.every((x, i) => x === this._sidst[i])) return false;
      this._sidst = nye; return true;
    }
    connectedCallback() { if (this.R && !this._abon) this._abonner(); }
    disconnectedCallback() {
      for (const p of this._abon || []) p.then(u => u && u()).catch(() => {});
      this._abon = null; removeEventListener('hashchange', this._hc); removeEventListener('popstate', this._ps); clearInterval(this._ur); this._luk(true);
    }
    _abonner() {
      this._abon = Object.entries(LISTE).map(([k, e]) => this._hass.connection.subscribeMessage(m => { this.L[k] = m.items || []; this._vis(); }, {type: 'todo/item/subscribe', entity_id: e})
        .catch(err => { this._fejl(`Listen ${e} kan ikke læses: ${err.message || err}`); return null; }));
      addEventListener('hashchange', this._hc); addEventListener('popstate', this._ps);
      clearInterval(this._ur);
      this._ur = setInterval(() => { const n = this._iDag() + new Date().getHours(); if (n !== this._time) { if (this._time && this._time.slice(0, 10) !== n.slice(0, 10)) this._hentTilbud(); this._time = n; this._vis(); } }, 60000);
    }

    async _start() {
      this.R = this.attachShadow({mode: 'open'});
      this.R.innerHTML = `<style>${CSS}</style><div class="app"><header><div class="brand"><button class="menu" data-menu aria-label="Vis Home Assistants menu" hidden>${ik('mdi:menu')}</button>${LOGO}<div class="navn"><b>PHome</b> <em>Madplan</em></div></div><nav id="faner" aria-label="Faner"></nav></header>
        <div id="besked"></div><main id="indhold"></main></div><div id="lag"></div>`;
      this.R.addEventListener('click', e => this._klik(e));
      this.R.addEventListener('submit', e => { e.preventDefault(); this._send(e.target); });
      this.R.addEventListener('change', e => { if (e.target.tagName === 'SELECT' && e.target.dataset.person !== undefined) { this.S.person = e.target.value; this._vis(); } });
      this.R.addEventListener('toggle', e => {
        if (e.target.dataset?.kurv !== undefined) this.S.kurv = e.target.open;
        if (e.target.dataset?.butikker !== undefined) { this.S.blist = e.target.open; if (e.target.open && !this.blist) this._hentButikker(); }
      }, true);
      this.R.addEventListener('input', e => { if (e.target.dataset.h) { this.hygge[e.target.dataset.h] = Number(e.target.value) || 0; this._hyggeSum(); } });
      this.R.addEventListener('keydown', e => { if (e.key === 'Escape' && this.R.getElementById('lag').innerHTML) this._luk(); });
      const h = location.hash.slice(1); if (FANER.some(f => f[0] === h)) this.S.fane = h;
      // Tilbage (mus, Android, browser): lukker først et åbent vindue, derefter forrige fane – appen forlades først til sidst
      this._ps = () => {
        if (this._egetTilbage) {  // appens eget skridt tilbage, efter et vindue blev lukket med knap
          this._egetTilbage = false;
          if (this.R.getElementById('lag').innerHTML) this._lagHistorik();  // der blev åbnet et nyt vindue imens: nu får det sit trin
          return;
        }
        if (this.R.getElementById('lag').innerHTML && !history.state?.phmLag) this._luk(true);
        this._hc();
      };
      this._hc = () => { const x = location.hash.slice(1); if (x === 'svar') { this.S.fane = 'i-aften'; this._vis(); } else if (FANER.some(f => f[0] === x)) { this.S.fane = x; this._vis(); } };
      this.R.querySelector('[data-menu]').hidden = !this._narrow;
      this._abonner();
      this._statusAendret(this._hass);
      this._vis();
      this._hentTilbud();
      this._hass.callWS({type: 'frontend/get_user_data', key: 'phome_madplan_fortryd'}).then(r => { this._fortryd = r?.value || null; this._vis(); }).catch(() => {});
    }

    // ---------- hjælpere ----------
    _st() { return this._hass.states['sensor.phome_madplan_status']?.attributes || {}; }
    _kur() { return Object.entries(this._hass.states).filter(([id, s]) => id.startsWith('sensor.') && s.attributes?.person && 'ugens_maal' in s.attributes).map(([id, s]) => ({...s, entity_id: id})); }
    _iDag() { return iso(new Date()); }
    _retter() { return this.L.retter.filter(r => String(r.description || '').startsWith('AI-MADPLAN') && r.due).sort((a, b) => a.due.localeCompare(b.due)); }
    _retPaa(dato) { return this._retter().find(r => r.due.slice(0, 10) === dato); }
    async _kald(tjeneste, data = {}, svar = false, domæne = DOMÆNE) {
      try {
        const r = await this._hass.callWS({type: 'call_service', domain: domæne, service: tjeneste, service_data: data, ...(svar ? {return_response: true} : {})});
        return r?.response;
      } catch (e) { this._fejl(e.message || String(e)); throw e; }
    }
    _todo(handling, entity_id, data) { return this._ok(this._kald(handling, data && {...data, entity_id} || {entity_id}, false, 'todo')); }
    _ok(p) { return p.then(() => true, () => false); }
    _fejl(t) { this.R.getElementById('besked').innerHTML = `<p class="fejl" role="alert">${esc(t)}</p>`; setTimeout(() => { const b = this.R.getElementById('besked'); if (b) b.innerHTML = ''; }, 8000); }
    _toast(tekst, fortryd) {
      this.R.querySelector('.toast')?.remove(); clearTimeout(this._tt);
      const t = document.createElement('div'); t.className = 'toast'; t.setAttribute('role', 'status');
      t.innerHTML = `<span>${esc(tekst)}</span>${fortryd ? '<button>Fortryd</button>' : ''}`;
      if (fortryd) t.querySelector('button').onclick = () => { t.remove(); fortryd(); };
      this.R.appendChild(t); this._tt = setTimeout(() => t.remove(), 6000);
    }
    async _hentTilbud() {
      try {
        const r = await this._kald('hent_tilbud', {}, true);
        this.tilbud = (r?.tilbud || []).map(laesTilbud).filter(t => Number.isFinite(t.pris) && t.til >= Date.now()); this.tilbudButik = r?.butik; this._vis();
      } catch (e) { /* ingen priser – listen virker uden */ }
    }

    // ---------- tegning ----------
    _vis() {
      if (!this.R) return;
      const vis = this._kur().length > 0, f = FANER.filter(x => x[0] !== 'vaegt' || vis);
      if (!f.some(x => x[0] === this.S.fane)) this.S.fane = 'i-aften';
      this.R.getElementById('faner').innerHTML = f.map(([id, t, i]) => `<button class="${this.S.fane === id ? 'on' : ''}" data-fane="${id}" aria-label="${t}" aria-current="${this.S.fane === id ? 'page' : 'false'}">${ik(i)}<span>${t}</span></button>`).join('');
      const ind = this.R.getElementById('indhold'), a = this.R.activeElement;
      const felt = a && ind.contains(a) && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName) && a.name
        ? {sel: `[data-form="${a.form?.dataset.form}"] [name="${a.name}"]`, v: a.value, s: a.selectionStart, e: a.selectionEnd} : null;
      const værdier = [...ind.querySelectorAll('textarea[name], input[name]')].filter(x => x.value && x.form?.dataset.form).map(x => [`[data-form="${x.form.dataset.form}"] [name="${x.name}"]`, x.value]);
      ind.innerHTML = (this._st().skygge ? '<p class="prøve">Prøvetilstand: madplanen laves i appens egne lister, men der sendes ingen beskeder.</p>' : '')
        + ({'i-aften': () => this._iAften(), ugeplan: () => this._ugeplan(), indkob: () => this._indkob(), lager: () => this._lager(), vaegt: () => this._vaegt()}[this.S.fane])();
      for (const [sel, v] of værdier) { const x = ind.querySelector(sel); if (x && !x.value) x.value = v; }  // halvskrevet tekst overlever en ændring i listerne
      if (felt) { const x = ind.querySelector(felt.sel); if (x) { x.value = felt.v; x.focus(); try { x.setSelectionRange(felt.s, felt.e); } catch (e) { /* dato/tal */ } } }
      if (this.S.åben) this._opskrift(this.S.åben);
    }
    _retLinje(r, d) {
      const navn = r.summary.split(' - ').slice(1).join(' - ');
      return `<button class="rk klik ${r.due.slice(0, 10) === d ? 'idag' : ''}" data-opskrift="${esc(r.uid)}"><span class="dm">${dagNavn(r.due).slice(0, 3)}<i>${fraIso(r.due).getDate()}</i></span>
        <span class="tx"><b>${esc(navn)}</b><small>${minutter(felter(r.description)['SAMLET TID'])} min${/GÆSTER: /.test(r.description) ? ' · med gæster' : ''}</small></span>
        ${r.status === 'completed' ? `<span class="fl" title="Lavet">${ik('mdi:check')}</span>` : ''}</button>`;
    }
    _iAften() {
      const d = this._iDag(), r = this._retPaa(d), st = this._st(), m = this.L.indkob.filter(v => v.status === 'needs_action');
      const op = this.L.lager.filter(p => { const b = bruges(p), n = (String(p.description).match(/Optøning (\d) døgn/) || [])[1]; if (!b || !n || p.status !== 'needs_action') return false; const om = Math.round((fraIso(b.dato) - fraIso(d)) / 864e5); return om >= 1 && om <= Number(n); });
      const kant = iso(plusDage(fraIso(d), (7 - ((fraIso(d).getDay() + 6) % 7) - 1) % 7)), ikkeKvit = this._retter().filter(x => x.due.slice(0, 10) < kant);
      const lørdag = new Date().getDay() === 6 && new Date().getHours() >= 19 || new Date().getDay() === 0 || st.afventer;
      const svar = (lørdag && ikkeKvit.length) || st.svar_status ? `<section class="kort rav" id="svar"><p class="et">${ik('mdi:message-text-outline')}Hvilke retter fik I ikke lavet?${st.afventer ? '<span class="pill or">Ny plan venter</span>' : ''}</p>
        ${st.svar_status ? `<p class="stor">${esc(st.svar_status)}</p>` : `<p class="dæmp">Skriv de retter, I ikke fik lavet, og udløbsdato på kød og fisk fra dem.</p>`}
        <form class="felt" data-form="svar"><input name="svar" placeholder="fx tirsdag og torsdag, kylling 17/12" aria-label="Jeres svar"><button class="knap">Send</button></form>
        <div class="knapper" style="margin-top:10px"><button class="knap sek lille" data-alt>${ik('mdi:check-all')}Alt er lavet</button></div></section>` : '';
      const kort = r ? (() => {
        const f = felter(r.description), lavet = r.status === 'completed', hv = hvorfor(r, this.L.lager, st.butik), mp = kurPortioner(f['MIN PORTION'], this._kur().map(x => x.attributes.navn)).map(([n, t]) => [n, (t.match(/(\d{3,4})\s*kcal/) || [])[1]]).filter(x => x[1]);
        return `<section class="kort ${lavet ? 'lavet' : 'rav'}"><p class="et">${ik('mdi:silverware-fork-knife')}I aften<span class="pill ${lavet ? 'ok' : 'rav'}">${lavet ? 'Lavet' : dagNavn(d)}</span></p>
          <div class="dag">${pæn(d)} · ${minutter(f['SAMLET TID'])} min</div><h1>${esc(r.summary.split(' - ').slice(1).join(' - '))}</h1>
          <div class="fakta"><span><b>${f.ingredienser.length}</b> ingredienser</span>${mp.map(([n, k]) => `<span>${n ? esc(n) : 'Kur-portion'} <b>${k} kcal</b></span>`).join('')}${/GÆSTER: /.test(r.description) ? '<span><b>Med gæster</b></span>' : ''}</div>
          <div class="knapper"><button class="knap" data-opskrift="${esc(r.uid)}">${ik('mdi:book-open-variant')}Åbn opskrift</button>
          <button class="knap ${lavet ? 'ok' : 'sek'}" data-lavet="${esc(r.uid)}">${ik('mdi:check')}${lavet ? 'Lavet – fortryd' : 'Markér som lavet'}</button></div>
          ${hv.length ? `<details class="hvorfor"><summary>Hvorfor er retten med?</summary><ul>${hv.map(([a, b]) => `<li><b>${esc(a)}</b> ${esc(b)}.</li>`).join('')}</ul></details>` : ''}</section>`;
      })() : `<section class="kort"><p class="et">${ik('mdi:silverware-fork-knife')}I aften</p><p class="stor">Ingen ret på madplanen i aften.</p><p class="dæmp">Den nye plan laves søndag kl. 7 ud fra ugens tilbud.</p></section>`;
      const kom = this._retter().filter(x => x.due.slice(0, 10) > d);
      return `<div class="aften"><div class="kol a">${svar}${kort}</div>
        <section class="kort r"><p class="et">${ik('mdi:calendar-week')}Resten af ugen</p>${kom.map(x => this._retLinje(x, d)).join('') || '<p class="dæmp">Ugens sidste ret. Den nye plan kommer søndag kl. 7.</p>'}</section>
        <div class="kol s"><section class="kort"><p class="et">${ik('mdi:cart-outline')}Indkøb<span class="pill tu">${m.length} mangler</span></p>
          ${m.slice(0, 3).map(v => { const [n, mg] = del(v.summary), t = bedsteTilbud(v.summary, this.tilbud); return `<div class="rk"><span class="tx"><b>${esc(n)}${mg ? ' · ' + esc(mg) : ''}</b>${t ? `<small>${kr(t.pris)} i ${esc(this.tilbudButik || '')} · til ${dato(t.til)}</small>` : ''}</span></div>`; }).join('')}
          ${m.length > 3 ? `<p class="dæmp" style="margin:6px 0 12px">… og ${m.length - 3} mere</p>` : ''}<button class="knap sek lille" data-fane="indkob">Åbn indkøbsliste</button></section>
          ${op.length ? `<section class="kort or"><p class="et">${ik('mdi:snowflake')}Tag op i aften</p>${op.map(p => `<p class="stor">${esc(p.summary)}</p><p class="dæmp">Til ${esc(dagNavn(bruges(p).dato).toLowerCase())}: ${esc(bruges(p).ret)}. Læg den i køleskabet.</p>
            <button class="knap lille" data-taget="${esc(p.uid)}">${ik('mdi:check')}Taget op</button>`).join('')}</section>` : ''}</div></div>`;
    }
    _ugeplan() {
      const d = this._iDag(), st = this._st();
      return `<div class="grid"><div class="kol"><section class="kort"><p class="et">${ik('mdi:calendar-week')}Ugens retter${st.butik ? `<span class="pill rav">${esc(st.butik)}</span>` : ''}</p>
        ${this._retter().map(r => { const dag = r.summary.split(' - ')[0], åben = r.status === 'needs_action', g = gaester(r.description);
          return `<div style="border-top:1px solid var(--kant);padding:6px 0">${this._retLinje(r, d)}${åben && DAGE.includes(dag) ? `<div class="knapper" style="padding-left:56px;gap:6px">
            <button class="knap sek lille" data-bytret="${esc(r.uid)}">${ik('mdi:swap-horizontal')}Byt ret</button>
            ${g ? '' : `<button class="knap sek lille" data-bytdag="${esc(dag)}">Byt dag</button>`}
            <button class="knap sek lille" data-gaester="${esc(r.uid)}">${ik('mdi:account-group')}${g ? 'Ret gæster' : 'Tilføj gæster'}</button></div>` : ''}</div>`; }).join('') || '<p class="dæmp">Ingen madplan endnu. Den laves søndag kl. 7 – eller tryk "Lav ny plan nu".</p>'}
        </section></div><div class="kol">
        <section class="kort"><p class="et">${ik('mdi:fridge-outline')}Find en ret fra køleskabet</p><p class="dæmp">Skriv, hvad I har. Ugens plan og indkøbsliste røres ikke.</p>
          <form data-form="enret"><textarea name="har" placeholder="fx 3 æg, rester af ris, en peberfrugt" aria-label="Det har vi"></textarea>
          <div class="felt"><input name="oenske" placeholder="Ønske (valgfrit)" aria-label="Ønske"><button class="knap">Find en ret</button></div></form><div id="enret">${this.S.enret || ''}</div></section>
        <section class="kort"><p class="et">${ik('mdi:home-outline')}Rester og varer hjemme</p><p class="dæmp">${st.rester_gaet ? 'AI\'ens gæt: ' + esc(st.rester_gaet) : 'AI\'en gætter selv rester, når planen laves.'}</p>
          <form class="felt" data-form="rester"><input name="tekst" value="${esc(st.rester || '')}" placeholder="Det ved vi er hjemme (valgfrit)" aria-label="Rester"><button class="knap sek">Gem</button></form></section>
        <section class="kort"><p class="et">${ik('mdi:clock-outline')}Næste plan</p><p class="dæmp" style="margin:0 0 12px">Søndag kl. 7 ud fra ugens tilbud. Lørdag kl. 19 spørges der, hvad der ikke blev lavet.</p>
          ${this.S.bekræftPlan ? `<p class="stor">Lav en helt ny plan nu? Den nuværende plan og indkøbsliste erstattes.</p><div class="knapper"><button class="knap" data-lavplan="ja">Ja, lav ny plan</button><button class="knap sek" data-lavplan="nej">Annullér</button></div>`
            : `<button class="knap sek lille" data-lavplan="spørg" ${this.S.travl ? 'disabled' : ''}>${this.S.travl ? 'Laver plan …' : 'Lav ny plan nu'}</button>`}
          ${this._fortryd ? `<button class="knap sek lille" style="margin-top:10px" data-fortrydret>${ik('mdi:undo')}Fortryd byt: ${esc(this._fortryd.dag)} ${esc(this._fortryd.navn)}</button>` : ''}</section></div></div>`;
    }
    _indkob() {
      const m = this.L.indkob.filter(v => v.status === 'needs_action'), k = this.L.indkob.filter(v => v.status === 'completed'), retter = this._retter().filter(r => r.status === 'needs_action');
      const grp = {}; for (const v of m) (grp[afdeling(v.summary)] ||= []).push(v);
      const række = v => { const [n, mg] = del(v.summary), ok = v.status === 'completed', t = !ok && bedsteTilbud(v.summary, this.tilbud), b = !ok && v.description === 'AI-INDKOB' ? brugesPaa(v.summary, retter) : [], uge = v.description === 'HVER-UGE';
        return `<div class="vr"><button class="vare ${ok ? 'købt' : ''}" data-vare="${esc(v.uid)}" role="checkbox" aria-checked="${ok}"><span class="boks">${ok ? ik('mdi:check') : ''}</span>
          <span class="tx"><b>${esc(n)}</b><small>${esc(mg)}${b.length ? ' · bruges ' + b.join(' ') : ''}${/\(gæster/i.test(v.summary) ? ' · til gæster' : ''}${uge ? ' · hver uge' : ''}</small></span>
          ${t ? `<span class="pris"><b>${kr(t.pris)}</b>til ${dato(t.til)}${t.flere ? '*' : ''}</span>` : ''}</button>
          ${!v.description || uge ? `<button class="gentag ${uge ? 'on' : ''}" data-uge="${esc(v.uid)}" aria-pressed="${uge}" aria-label="${esc(n)} hver uge" title="Kom på listen hver uge">${ik('mdi:repeat')}</button>` : ''}</div>`; };
      return `<div class="grid"><div class="kol"><section class="kort"><div class="tæl"><b>${m.length}</b><span>${m.length === 1 ? 'vare mangler' : 'varer mangler'}${this._st().butik ? ` · handl i <b style="font-size:15px;color:var(--rav)">${esc(this._st().butik)}</b>` : ''}</span></div>
        <form class="felt" data-form="vare"><input name="vare" placeholder="Tilføj vare, fx opvasketabs" aria-label="Tilføj vare" autocomplete="off" enterkeyhint="done"><button class="knap">Tilføj</button></form>
        ${AFD.filter(([a]) => grp[a]).map(([a, navn, i, farve]) => `<div class="afd" style="--afd:${farve}"><h3><ha-icon icon="${i}" style="--mdc-icon-size:16px"></ha-icon>${navn}<span>${grp[a].length}</span></h3>${grp[a].map(række).join('')}</div>`).join('')}
        ${m.length ? '' : '<p class="stor" style="margin-top:12px;color:var(--grøn)">Alt er i kurven.</p>'}
        ${k.length ? `<details class="kurv" ${this.S.kurv ? 'open' : ''} data-kurv><summary>I kurven (${k.length})</summary>${k.map(række).join('')}
          <button class="knap sek lille" style="margin-top:8px" data-tøm>Tøm kurven (egne varer)</button></details>` : ''}</section></div>
        <div class="kol">${this._butikKort()}<section class="kort"><p class="et">${ik('mdi:sale')}Tilbud${this.tilbudButik ? ' i ' + esc(this.tilbudButik) : ''}</p>
          ${m.map(v => [v, bedsteTilbud(v.summary, this.tilbud)]).filter(x => x[1]).map(([v, t]) => `<div class="rk"><span class="tx"><b>${esc(del(v.summary)[0])}</b><small>${esc(t.h)} · til ${dato(t.til)}</small></span><span class="pill rav">${kr(t.pris)}</span></div>`).join('')
            || '<p class="dæmp">Ingen af varerne på listen er på tilbud lige nu.</p>'}</section></div></div>`;
    }
    // Butikkerne, påmindelsen kender omkring hjemmet – hentes først, når listen foldes ud
    async _hentButikker() {
      this.blist = await this._kald('butikker', {}, true).catch(() => ({butikker: [], i_alt: 0, fejl: true}));
      this._vis();
    }
    _butikKort() {
      const b = this.blist, m = a => a < 1000 ? `${a} m` : `${String(Math.round(a / 100) / 10).replace('.', ',')} km`;
      return `<section class="kort"><details data-butikker ${this.S.blist ? 'open' : ''}><summary class="et" style="cursor:pointer">${ik('mdi:map-marker-radius')}Påmindelse i butikken${b ? `<span class="pill tu">${b.i_alt}</span>` : ''}</summary>
        <p class="dæmp" style="margin:8px 0">Står man i 3 minutter i en dagligvarebutik – også alle andre steder i landet – får kun den, der er der, en besked med det, der mangler. Her er butikkerne omkring hjemmet:</p>
        ${!b ? '<p class="dæmp">Henter …</p>' : b.butikker.length ? b.butikker.map(x => `<div class="rk"><span class="tx"><b>${esc(x.navn)}</b><small>${esc(x.adresse || 'uden adresse')}</small></span><span class="pill">${m(x.afstand_m)}</span></div>`).join('')
          : `<p class="dæmp">${b.fejl ? 'Kunne ikke hentes.' : 'Ingen fundet endnu – OpenStreetMap kan være travl; prøv igen senere.'}</p>`}</details></section>`;
    }
    _lager() {
      const åbne = this.L.lager.filter(p => p.status === 'needs_action'), d = this._iDag(), grp = {};
      for (const p of åbne) (grp[lagerSted(p)] ||= []).push(p);
      const række = p => { const b = bruges(p), s = lagerSted(p), l1 = String(p.description || '').split('\n')[0];
        return `<div class="rk"><span class="tx"><b>${esc(p.summary)}</b><small>${esc(l1)}${b ? ` · ${esc(dagNavn(b.dato).toLowerCase())}: ${esc(b.ret)}` : s === 'fryser' || /udløber/.test(l1) ? ' · ikke planlagt' : ''}</small></span>
          ${s === 'fryser' ? `<button class="knap sek lille" data-taget="${esc(p.uid)}">Taget op</button>` : `<button class="knap sek lille" data-brugt="${esc(p.uid)}">Brugt</button>`}</div>`; };
      const op = åbne.filter(p => { const b = bruges(p), n = (String(p.description).match(/Optøning (\d) døgn/) || [])[1]; if (!b || !n) return false; const om = Math.round((fraIso(b.dato) - fraIso(d)) / 864e5); return om >= 1 && om <= Number(n); });
      const st = this._st(), tabs = 'tabs' in st ? `<section class="kort"><p class="et">${ik('mdi:dishwasher')}Opvasketabs</p>
        <div class="tæl"><b>${st.tabs ?? '–'}</b><span>${st.tabs == null ? 'ikke talt endnu – skriv, hvor mange I har' : 'tilbage'}${st.tabs_sidst ? ' · sidste vask ' + naar(st.tabs_sidst) : ''}</span></div>
        <p class="dæmp" style="margin:4px 0 0">Kommer på indkøbslisten ved ${st.tabs_graense} tilbage.</p>
        <form class="felt" data-form="tabs_koebt"><input name="antal" type="number" min="1" max="1000" value="${st.tabs_pakke}" aria-label="Antal købt"><button class="knap">Købt</button></form>
        <form class="felt" data-form="tabs_saet"><input name="antal" type="number" min="0" max="1000" placeholder="Talt i skabet" aria-label="Antal i skabet"><button class="knap sek">Ret antal</button></form></section>` : '';
      return `<div class="grid"><div class="kol">
        ${op.length ? `<section class="kort or"><p class="et">${ik('mdi:snowflake')}Tag op i aften</p>${op.map(p => `<p class="stor">${esc(p.summary)}</p><p class="dæmp">Til ${esc(dagNavn(bruges(p).dato).toLowerCase())}: ${esc(bruges(p).ret)}. Påmindelse kl. 19.</p><button class="knap lille" data-taget="${esc(p.uid)}">${ik('mdi:check')}Taget op</button>`).join('')}</section>` : ''}
        ${tabs}
        ${['koel', 'skab', 'krydderi'].map(s => `<section class="kort"><p class="et">${ik(STED[s][1])}${STED[s][0]}<span class="pill tu">${(grp[s] || []).length}</span></p>${(grp[s] || []).map(række).join('') || '<p class="dæmp">Intet skrevet ind.</p>'}</section>`).join('')}
        </div><div class="kol"><section class="kort"><p class="et">${ik('mdi:snowflake')}Fryser<span class="pill tu">${(grp.fryser || []).length}</span></p>${(grp.fryser || []).map(række).join('') || '<p class="dæmp">Intet skrevet ind.</p>'}</section>
        <section class="kort"><p class="et">${ik('mdi:plus')}Tilføj vare</p><form data-form="lager">
          <div class="felt" style="margin-top:0"><input name="navn" placeholder="Vare, fx hakket oksekød" aria-label="Vare" required><input name="maengde" placeholder="Mængde, fx 500 g" aria-label="Mængde"></div>
          <div class="felt"><select name="sted" aria-label="Sted">${Object.entries(STED).map(([k, [t]]) => `<option value="${k}">${t}</option>`).join('')}</select>
            <select name="optoening" aria-label="Optøning (fryser)"><option value="1">Optøning 1 døgn</option><option value="2">Optøning 2 døgn</option><option value="frost">Steges frosne</option></select>
            <input name="udloeb" type="date" aria-label="Udløbsdato (køleskab)"></div>
          <p class="dæmp" style="margin:8px 0">Fryser: vælg optøning. Køleskab: skriv udløbsdato, hvis AI'en skal planlægge med varen. Skab og krydderier tælles som "hjemme".</p>
          <button class="knap">Tilføj til lageret</button></form></section></div></div>`;
    }
    _vaegt() {
      const kur = this._kur(); if (!kur.length) return '<section class="kort"><p class="dæmp">Ingen er på kur. Sæt flueben i "På kur" for en voksen under Familie.</p></section>';
      const s = kur.find(x => x.entity_id === this.S.person) || kur[0], a = s.attributes, v = Number(s.state), f = x => String(Math.round(x * 10) / 10).replace('.', ',');
      const log = (a.vejninger || []).slice(-12), kcal = Number(a.kcal) || 0, prot = Math.round(1.6 * v);
      const xs = i => 10 + i * (300 / Math.max(log.length - 1, 1)), lo = Math.min(...log.map(x => x[1]), a.maal) - .5, hi = Math.max(...log.map(x => x[1]), a.start) + .5, ys = k => 10 + (hi - k) / (hi - lo) * 100;
      return `<div class="grid"><div class="kol"><section class="kort"><p class="et">${ik('mdi:scale-bathroom')}Vægt og mål
        ${kur.length > 1 ? `<span class="pill tu"><select data-person aria-label="Person" style="background:none;border:0;color:inherit">${kur.map(x => `<option value="${x.entity_id}" ${x === s ? 'selected' : ''}>${esc(x.attributes.navn)}</option>`).join('')}</select></span>` : `<span class="pill tu">${esc(a.navn)}</span>`}</p>
        <div class="tal4"><div><small>Vægt</small><b>${f(v)} kg</b></div><div><small>Søndagens mål</small><b>${f(a.ugens_maal)} kg</b></div><div><small>Slutmål</small><b>${f(a.maal)} kg</b></div><div><small>Måldato</small><b>${fraIso(a.slutdato).toLocaleDateString('da-DK')}</b></div></div>
        ${log.length > 1 ? `<svg class="spark" viewBox="0 0 320 120" role="img" aria-label="Vejninger"><polyline points="${log.map((x, i) => `${xs(i)},${ys(x[1])}`).join(' ')}" fill="none" stroke="#5cc283" stroke-width="2.5"/></svg>` : ''}
        <p class="dæmp">${a.foran > 0 ? `🟢 ${f(a.foran)} kg foran planen` : a.foran < 0 ? `🟠 ${f(-a.foran)} kg bagud` : '🟢 På planen'} · planen er ${f(a.ugetab)} kg om ugen · tabt ${f(a.tabt)} af ${f(a.start - a.maal)} kg</p>
        <form class="felt" data-form="vaegt" data-person="${esc(a.person)}"><input name="kg" inputmode="decimal" placeholder="Dagens vægt, fx ${f(v)}" aria-label="Dagens vægt" required><button class="knap">Registrér</button></form></section>
        <section class="kort"><p class="et">${ik('mdi:food-apple-outline')}Dagsbudget · ${kcal.toLocaleString('da-DK')} kcal</p>
          <table><tr><th>Måltid</th><th>kcal</th></tr>${[['Morgenmad', .2], ['Frokost', .26], ['Eftermiddag', .09], ['Aftensmad (din portion i madplanen)', .31], ['Aftensnack', .11], ['Rest', .03]].map(([n, p]) => `<tr><td>${n}</td><td>~${Math.round(kcal * p / 10) * 10}</td></tr>`).join('')}</table>
          <p class="dæmp" style="margin:10px 0 0">Protein: ca. ${prot} g om dagen (1,6 g pr. kg). Protein og grønt mætter mest. Vejledende estimat ud fra dine oplysninger – du kan ændre målet når som helst under Familie.</p></section></div>
        <div class="kol"><section class="kort"><p class="et">${ik('mdi:calculator-variant-outline')}Hyggeberegner</p><div class="hygge">
          ${HYGGE.map(([n, k], i) => `<label for="h${i}">${n} <span style="color:var(--svag)">(${k} kcal)</span></label><input id="h${i}" data-h="${i}" type="number" min="0" step="1" value="${this.hygge[i] || ''}" placeholder="0">`).join('')}</div>
          <div id="hsum" data-kg="${v}" data-kcal="${kcal}" data-ugetab="${a.ugetab}"></div></section>
        <section class="kort"><p class="et">${ik('mdi:lightbulb-on-outline')}Godt at vide</p>
          <p class="stor">Sunde aftensnacks · 100–200 kcal</p><p class="dæmp">Skyr eller hytteost med bær · grøntstave med hummus · æble med en spsk peanutbutter · 25 g popcorn · 1 kogt æg og agurk · 20 g mørk chokolade.</p>
          <p class="stor">Byt ud</p><table><tr><th>I stedet for</th><th>Så tag</th></tr>${[['Chips, 50 g', '25 g popcorn eller grønt + hummus'], ['Sodavand, 0,5 l', 'Danskvand eller uden sukker'], ['Flødesauce', 'Let madlavningsfløde eller tomat'], ['Hvidt brød', 'Rugbrød'], ['Stor portion pasta', 'Halv portion + ekstra grønt'], ['Is', 'Frosne bær med skyr']].map(([a1, b1]) => `<tr><td>${a1}</td><td>${b1}</td></tr>`).join('')}</table>
          <p class="dæmp" style="margin-top:10px">Fyld halvdelen af tallerkenen med grønt · spis langsomt · vej dig søndag morgen · drik 2–2,5 l vand om dagen. Tallene er omtrentlige; gælder ikke ved graviditet eller amning. Ved sygdom eller medicin: tal med din læge.</p></section></div></div>`;
    }
    _hyggeSum() {
      const el = this.R.getElementById('hsum'); if (!el) return;
      const k = HYGGE.reduce((s, [, kc], i) => s + kc * (this.hygge[i] || 0), 0), kg = Number(el.dataset.kg) || 80, dag = Number(el.dataset.kcal) || 0, uge = Number(el.dataset.ugetab) || .5;
      el.innerHTML = k ? `<p class="stor" style="margin-top:12px">${k} kcal ≈ ${String(Math.round(k / kg * 10) / 10).replace('.', ',')} km løb eller ${String(Math.round(k / kg * 20) / 10).replace('.', ',')} km rask gang</p>
        <p class="dæmp" style="margin:0">${dag ? Math.round(k / dag * 100) + ' % af dit dagsbudget · ' : ''}ugen giver ca. ${String(Math.max(0, Math.round((uge - k / 7700) * 100) / 100)).replace('.', ',')} kg i stedet for ${String(uge).replace('.', ',')} kg${k > 800 ? ' · det er en stor portion – del den eller skift noget ud' : ''}</p>` : '';
    }
    _opskrift(uid) {
      const r = this.L.retter.find(x => x.uid === uid); if (!r) { this.S.åben = null; this.R.getElementById('lag').innerHTML = ''; return; }
      const ny = !this.R.querySelector('.opskrift');
      if (ny) { this._fra = this.R.activeElement; this._rul = scrollY; }
      this._lagHistorik();
      this.S.åben = uid;
      const f = felter(r.description), lavet = r.status === 'completed';
      // Familien deler resten af retten (opskriftens mængder er til alle) – kun den, der er på kur, har en afvejet portion
      const fam = f['FAMILIENS PORTIONER'], tilpas = fam && !/\d+\s*(g|gram|stk|portion|\/\d)/i.test(fam) && !/^(alle|ingen|intet)/i.test(fam) ? fam : '';
      const port = [...kurPortioner(f['MIN PORTION'], this._kur().map(x => x.attributes.navn)).map(([n, t]) => [n ? `${n} (kur)` : 'Kur-portion', t]),
        ['Resten af familien', 'Deler resten af retten.' + (tilpas ? ' ' + tilpas : '')]].filter(x => x[1]);
      this.R.getElementById('lag').innerHTML = `<div class="opskrift" role="dialog" aria-modal="true" aria-labelledby="opn" data-uid="${esc(uid)}"><div class="ind">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap"><button class="tilbage" data-luk>${ik('mdi:arrow-left')}Tilbage</button><span class="dæmp" style="margin:0">${this._lås ? 'Skærmen holdes tændt' : ''}</span></div>
        <div><div class="dag">${pæn(r.due)} · ${minutter(f['SAMLET TID'])} min (forberedelse ${minutter(f.FORBEREDELSESTID)}, tilberedning ${minutter(f.TILBEREDNINGSTID)})</div><h1 id="opn">${esc(r.summary.split(' - ').slice(1).join(' - '))}</h1></div>
        <div class="to"><section class="kort"><p class="et">${ik('mdi:format-list-bulleted')}Ingredienser til familien</p><ul class="ingr">${f.ingredienser.map(i => `<li>${esc(i)}</li>`).join('')}</ul></section>
        <section class="kort"><p class="et">${ik('mdi:chef-hat')}Sådan gør du</p><ol class="trin">${f.trin.map(t => `<li><span>${esc(t)}</span></li>`).join('')}</ol></section></div>
        ${port.length ? `<section class="kort"><p class="et">${ik('mdi:account-group')}Portioner</p><div class="port">${port.map(([n, t]) => `<div><b>${n}</b>${esc(t)}</div>`).join('')}</div>
          ${f.FORBEREDELSE && !/^(intet|ingen)\.?$/i.test(f.FORBEREDELSE) ? `<p class="dæmp" style="margin:12px 0 0"><b style="color:var(--tekst)">Forberedelse:</b> ${esc(f.FORBEREDELSE)}</p>` : ''}</section>` : ''}
        <div class="knapper"><button class="knap ${lavet ? 'ok' : ''}" data-lavet="${esc(r.uid)}">${ik('mdi:check')}${lavet ? 'Lavet – fortryd' : 'Markér som lavet'}</button></div></div></div>`;
      const o = this.R.querySelector('.opskrift');
      this.R.querySelector('.app').hidden = true;  // opskriften står i stedet for oversigten
      if (ny) scrollTo(0, 0);
      if (ny) o.querySelector('[data-luk]').focus();
      if (!this._lås && navigator.wakeLock) navigator.wakeLock.request('screen').then(l => { this._lås = l; }).catch(() => {});
    }
    _ark(html, titel = 'Madplan') {
      if (!this.R.getElementById('lag').innerHTML) this._fra = this.R.activeElement;
      this._lagHistorik();
      this.R.getElementById('lag').innerHTML = `<div class="slør" data-slør><div class="ark" role="dialog" aria-modal="true" aria-label="${esc(titel)}">${html}</div></div>`;
      this.R.querySelector('.app').inert = true;
      (this.R.querySelector('.ark button:not([disabled])') || this.R.querySelector('.ark'))?.focus();
    }
    _lagHistorik() { if (!this._egetTilbage && !history.state?.phmLag) history.pushState({phmLag: true}, '', location.href); }  // vinduet får sit eget trin
    _luk(fraHistorik = false) {
      this._nr = (this._nr || 0) + 1;  // 8) et sent AI-svar må ikke åbne arket igen
      if (!this.R) return;
      const åben = !!this.R.getElementById('lag').innerHTML;
      if (åben && !fraHistorik && history.state?.phmLag && !this._egetTilbage) { this._egetTilbage = true; history.back(); }  // vinduets trin fjernes igen
      const varOpskrift = !!this.R.querySelector('.opskrift');
      this.S.åben = null; this.R.getElementById('lag').innerHTML = ''; this.R.querySelector('.app').inert = false; this.R.querySelector('.app').hidden = false;
      if (varOpskrift) scrollTo(0, this._rul || 0);  // tilbage til samme sted i oversigten
      this._lås?.release?.().catch?.(() => {}); this._lås = null;
      if (åben && this._fra?.isConnected) this._fra.focus();
    }

    // ---------- handlinger ----------
    async _klik(e) {
      const b = e.target.closest('button, [data-slør]'); if (!b) return;
      const d = b.dataset;
      if (d.slør !== undefined && e.target === b) return this._luk();
      if (d.menu !== undefined) return this.dispatchEvent(new Event('hass-toggle-menu', {bubbles: true, composed: true}));
      if (d.fane) {
        const lag = history.state?.phmLag; this._luk(true);
        if (lag) history.replaceState(null, '', '#' + d.fane);  // fra et vindue: vinduets trin bliver fanens
        else if (location.hash.slice(1) !== d.fane) history.pushState(null, '', '#' + d.fane);
        this.S.fane = d.fane; this._vis(); return scrollTo(0, 0);
      }
      if (d.luk !== undefined) return this._luk();
      if (d.opskrift) return this._opskrift(d.opskrift);
      if (d.lavet) { const r = this.L.retter.find(x => x.uid === d.lavet), ny = r.status === 'completed' ? 'needs_action' : 'completed';
        if (!await this._todo('update_item', LISTE.retter, {item: r.uid, status: ny})) return;
        return this._toast(ny === 'completed' ? 'Markeret som lavet' : 'Ikke lavet endnu', () => this._todo('update_item', LISTE.retter, {item: r.uid, status: r.status})); }
      if (d.vare) { const v = this.L.indkob.find(x => x.uid === d.vare), ny = v.status === 'completed' ? 'needs_action' : 'completed';
        if (v.description === 'AUTO-TABS' && ny === 'completed' && 'tabs' in this._st())  // spørg, hvor mange der blev købt
          return this._ark(`<h2>Opvasketabs købt</h2><p class="dæmp" style="margin:0">Hvor mange købte du?</p><form class="felt" data-form="tabs_koebt"><input name="antal" type="number" min="1" max="1000" value="${this._st().tabs_pakke}" aria-label="Antal købt"><button class="knap">Gem</button></form>
            <div class="knapper"><button class="knap sek" data-luk>Annullér</button></div>`, 'Opvasketabs');
        if (!await this._todo('update_item', LISTE.indkob, {item: v.uid, status: ny})) return;
        return this._toast(ny === 'completed' ? `${del(v.summary)[0]} er i kurven` : `${del(v.summary)[0]} er tilbage på listen`, () => this._todo('update_item', LISTE.indkob, {item: v.uid, status: v.status})); }
      if (d.uge) { const v = this.L.indkob.find(x => x.uid === d.uge); return this._todo('update_item', LISTE.indkob, {item: v.uid, description: v.description === 'HVER-UGE' ? '' : 'HVER-UGE'}); }
      if (d.tøm !== undefined) { const u = this.L.indkob.filter(v => v.status === 'completed' && !v.description).map(v => v.uid); if (u.length) await this._todo('remove_item', LISTE.indkob, {item: u}); return; }
      if (d.taget) { if (await this._ok(this._kald('lager_taget_op', {uid: d.taget}))) this._toast('Taget op – ligger nu i køleskabet'); return; }
      if (d.brugt) { const p = this.L.lager.find(x => x.uid === d.brugt); if (!await this._todo('update_item', LISTE.lager, {item: p.uid, status: 'completed'})) return;
        return this._toast(`${p.summary} er brugt`, () => this._todo('update_item', LISTE.lager, {item: p.uid, status: 'needs_action'})); }
      if (d.alt !== undefined) return this._ok(this._kald('behandl_svar', {alt: true}));
      if (d.lavplan) { if (d.lavplan === 'spørg') this.S.bekræftPlan = true; else if (d.lavplan === 'nej') this.S.bekræftPlan = false;
        else { this.S.bekræftPlan = false; this.S.travl = true; this._vis(); const r = await this._kald('lav_plan', {}, true).catch(() => null); this.S.travl = false; if (r) this._toast(r.resultat); }
        return this._vis(); }
      if (d.bytret) return this._bytRet(d.bytret);
      if (d.brug !== undefined) return this._gemForslag();
      if (d.andet) { this._nr = (this._nr || 0) + 1; return this._bytRet(d.andet); }
      if (d.bytdag) return this._bytDag(d.bytdag);
      if (d.bytmed) { this._luk(); if (!await this._ok(this._kald('byt_dage', {dag_a: d.bytmed, dag_b: d.med}))) return; return this._toast(`${d.bytmed} og ${d.med.toLowerCase()} er byttet`, () => this._kald('byt_dage', {dag_a: d.bytmed, dag_b: d.med})); }
      if (d.gaester) return this._gaester(d.gaester);
      if (d.gs) { this.S.g[d.gs] = Math.max(0, this.S.g[d.gs] + Number(d.d)); return this._gaester(this.S.g.uid, true); }
      if (d.gemg !== undefined) return this._gemGaester();
      if (d.fortrydret !== undefined) return this._fortrydRet();
    }
    async _send(form) {
      const fd = Object.fromEntries(new FormData(form)), hvad = form.dataset.form;
      if (hvad === 'svar') { if (!fd.svar.trim()) return; if (await this._ok(this._kald('behandl_svar', {svar: fd.svar}))) form.reset(); return; }
      if (hvad === 'tabs_koebt' || hvad === 'tabs_saet') {
        const n = Number(fd.antal); if (fd.antal === '' || !Number.isInteger(n) || n < (hvad === 'tabs_saet' ? 0 : 1)) return;
        if (!await this._ok(this._kald(hvad, {antal: n}))) return;
        this._luk(); form.reset(); return this._toast(hvad === 'tabs_koebt' ? `${n} opvasketabs lagt til` : `Opvasketabs: ${n} i skabet`);
      }
      if (hvad === 'vare') { const v = fd.vare.trim(); if (!v) return; form.reset(); if (!await this._todo('add_item', LISTE.indkob, {item: v[0].toUpperCase() + v.slice(1)})) form.vare.value = v; return; }
      if (hvad === 'rester') { if (await this._ok(this._kald('gem_rester', {tekst: fd.tekst || ''}))) this._toast('Gemt – det bruges i næste plan'); return; }
      if (hvad === 'lager') { const data = {navn: fd.navn.trim(), sted: fd.sted, ...(fd.maengde ? {maengde: fd.maengde} : {}), ...(fd.sted === 'fryser' ? {optoening: fd.optoening} : {}), ...(fd.sted === 'koel' && fd.udloeb ? {udloeb: fd.udloeb} : {})};
        if (!data.navn) return; if (!await this._ok(this._kald('lager_tilfoej', data))) return; form.reset(); return this._toast(`${data.navn} er skrevet ind`); }
      if (hvad === 'vaegt') { const kg = Number(String(fd.kg).replace(',', '.')); if (!(kg > 30 && kg < 300)) return this._fejl('Skriv vægten i kg, fx 82,4');
        if (!await this._ok(this._kald('registrer_vaegt', {person: form.dataset.person, kg}))) return; form.reset(); return this._toast('Vejning registreret'); }
      if (hvad === 'enret') { const nr = this._enNr = (this._enNr || 0) + 1; this.S.enret = '<p class="dæmp">AI\'en tænker …</p>'; this._vis();
        const r = await this._kald('en_ret', {har: fd.har || '-', ...(fd.oenske ? {oenske: fd.oenske} : {})}, true).catch(() => null);
        if (nr !== this._enNr) return;
        this.S.enret = r ? `<div class="kort rav" style="margin-top:12px"><p class="stor">${esc(r.navn)}</p><p class="dæmp">${esc(r.tid)}${r.mangler.length ? ' · mangler: ' + esc(r.mangler.join(', ')) : ' · I har det hele'}</p>
          <ul>${r.ingredienser.map(i => `<li>${esc(i)}</li>`).join('')}</ul><ol>${r.trin.map(t => `<li>${esc(t)}</li>`).join('')}</ol></div>` : ''; this._vis(); }
    }
    async _bytRet(uid) {
      const r = this.L.retter.find(x => x.uid === uid), dag = r.summary.split(' - ')[0];
      this._ark(`<p class="dag">${esc(dag)} · i stedet for</p><h2>${esc(r.summary.split(' - ').slice(1).join(' - '))}</h2><p class="dæmp">AI'en finder en anden ret med det, I har …</p>`, 'Byt ret');
      const nr = this._nr;
      const f = await this._kald('foreslaa_ret', {dag}, true).catch(() => null);
      if (nr !== this._nr || !this.R.querySelector('.ark')) return;  // arket er lukket eller et nyt forslag er bedt om
      if (!f) return this._luk();
      this.S.forslag = {dag, gammel: r, f};
      this._ark(`<p class="dag">${esc(dag)} · i stedet for</p><h2>${esc(r.summary.split(' - ').slice(1).join(' - '))}</h2>
        <div class="kort rav" style="padding:14px 16px"><p class="dag" style="color:var(--tu)">Forslag</p><p class="stor">${esc(f.navn)}</p>
        <p class="dæmp" style="margin:0">${minutter(felter(f.beskrivelse)['SAMLET TID'])} min · ${f.mangler.length ? 'skal købes: ' + esc(f.mangler.join(', ')) : 'I har det hele'}</p></div>
        <div class="knapper"><button class="knap" data-brug>Brug forslaget</button><button class="knap sek" data-andet="${esc(uid)}">Prøv et andet</button><button class="knap sek" data-luk>Annullér</button></div>`, 'Byt ret');
    }
    async _gemForslag() {
      const {dag, gammel, f} = this.S.forslag, andre = this._retter().filter(x => x.uid !== gammel.uid && x.status === 'needs_action');
      const fjern = this.L.indkob.filter(i => i.status === 'needs_action' && i.description === 'AI-INDKOB' && !/\(gæster/i.test(i.summary)
        && brugesPaa(i.summary, [gammel]).length && !brugesPaa(i.summary, [...andre, {summary: `${dag} - ${f.navn}`, description: f.beskrivelse}]).length);
      this._luk();
      if (!await this._ok(this._kald('gem_ret', {dag, uid: gammel.uid, navn: f.navn, beskrivelse: f.beskrivelse, tilfoej: f.mangler, fjern: fjern.map(i => i.uid)}))) return;
      this._fortryd = {dag, gammel, navn: f.navn, tilfoejet: f.mangler, fjernet: fjern.map(i => i.summary)};
      this._hass.callWS({type: 'frontend/set_user_data', key: 'phome_madplan_fortryd', value: this._fortryd}).catch(() => {});
      this._vis();
      this._toast(`${dag}: ${f.navn}`, () => this._fortrydRet());
    }
    async _fortrydRet() {
      const u = this._fortryd || (await this._hass.callWS({type: 'frontend/get_user_data', key: 'phome_madplan_fortryd'}).catch(() => ({})))?.value; if (!u) return;
      const ny = this.L.retter.find(x => x.summary === `${u.dag} - ${u.navn}` && x.status === 'needs_action'); if (!ny) return this._fejl('Retten er ændret siden – kan ikke fortrydes');
      const fjern = this.L.indkob.filter(i => i.status === 'needs_action' && i.description === 'AI-INDKOB' && u.tilfoejet.includes(i.summary)).map(i => i.uid);
      if (!await this._ok(this._kald('gem_ret', {dag: u.dag, uid: ny.uid, navn: u.gammel.summary.split(' - ').slice(1).join(' - '), beskrivelse: u.gammel.description, tilfoej: u.fjernet, fjern}))) return;
      this._fortryd = null; this._vis(); this._hass.callWS({type: 'frontend/set_user_data', key: 'phome_madplan_fortryd', value: null}).catch(() => {});
    }
    _bytDag(dag) {
      const andre = this._retter().filter(r => r.status === 'needs_action' && !gaester(r.description)).map(r => r.summary.split(' - ')[0]).filter(x => x !== dag && DAGE.includes(x));
      this._ark(`<h2>Byt ${esc(dag.toLowerCase())} med …</h2><div class="valg">${andre.map(a => `<button data-bytmed="${esc(dag)}" data-med="${esc(a)}">${esc(a)}: ${esc(kort(this._retter().find(r => r.summary.startsWith(a + ' - '))))}</button>`).join('') || '<p class="dæmp">Ingen andre dage kan byttes.</p>'}</div>
        <button class="knap sek" data-luk>Annullér</button>`, 'Byt dag');
    }
    _gaester(uid, igen) {
      const r = this.L.retter.find(x => x.uid === uid); if (!r) return;
      if (!igen) { const g = gaester(r.description) || [0, 0]; this.S.g = {uid, v: g[0], b: g[1]}; }
      const g = this.S.g, dag = r.summary.split(' - ')[0], m = medGaester(r.description, felter(r.description).navn.replace(/ \(med gæster.*\)$/, ''), dag, g.v, g.b);
      this._ark(`<h2>Gæster ${esc(dag.toLowerCase())}</h2><p class="dæmp" style="margin:0">${esc(kort(r))} · mængderne regnes op, og det ekstra kommer på indkøbslisten.</p>
        <div class="step"><span>Ekstra voksne</span><div><button data-gs="v" data-d="-1" aria-label="Færre voksne">−</button><output>${g.v}</output><button data-gs="v" data-d="1" aria-label="Flere voksne">+</button></div></div>
        <div class="step"><span>Ekstra børn</span><div><button data-gs="b" data-d="-1" aria-label="Færre børn">−</button><output>${g.b}</output><button data-gs="b" data-d="1" aria-label="Flere børn">+</button></div></div>
        ${m ? `<p class="dæmp" style="margin:0">${m.koeb.length ? 'Kommer på listen: ' + esc(m.koeb.map(k => k.replace(/\s*\(gæster.*\)/, '')).join(', ')) : 'Intet ekstra at købe.'}</p>` : '<p class="fejl">Opskriften mangler ingredienser eller trin, så den kan ikke regnes om.</p>'}
        <div class="knapper">${m ? '<button class="knap" data-gemg>Gem</button>' : ''}<button class="knap sek" data-luk>Annullér</button></div>`, 'Gæster');
    }
    async _gemGaester() {
      const g = this.S.g, r = this.L.retter.find(x => x.uid === g.uid), dag = r.summary.split(' - ')[0], navn = felter(r.description).navn.replace(/ \(med gæster.*\)$/, '');
      const m = medGaester(r.description, navn, dag, g.v, g.b); if (!m) return;
      const gl = this.L.indkob.filter(x => x.description === 'AI-INDKOB' && x.summary.toLowerCase().includes(`(gæster ${dag.toLowerCase()})`));
      const købt = gl.filter(x => x.status === 'completed').map(x => del(x.summary)[0]);
      this._luk();
      if (!await this._ok(this._kald('gem_ret', {dag, uid: r.uid, navn: r.summary.split(' - ').slice(1).join(' - '), beskrivelse: m.beskrivelse,
        tilfoej: m.koeb.filter(k => !købt.includes(del(k)[0])), fjern: gl.filter(x => x.status === 'needs_action').map(x => x.uid)}))) return;
      this._toast(g.v || g.b ? `${dag} er regnet om til ${gTekst(g.v, g.b)} ekstra` : `${dag} er uden gæster igen`);
    }
  }
  const kort = r => r ? r.summary.split(' - ').slice(1).join(' - ').split(' med ')[0] : '';
  Object.assign(PHomeMadplanPanel, {naar, kurPortioner, afdeling, bedsteTilbud, medGaester, gaester, brugesPaa, felter, hvorfor, lagerSted, laesTilbud, setGrund: g => { GRUND = g; }});
  if (!customElements.get('phome-madplan-panel')) customElements.define('phome-madplan-panel', PHomeMadplanPanel);
})();
