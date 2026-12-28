// PHome Madplan – sidepanelet. Registreres af integrationen (__init__._panel → panel_custom).
// Logikken for afdelinger, tilbud, "bruges på" og gæster er flyttet ordret fra madplan-kort.js.
// Byg: H tools/saml_panel.py (fra www-src/panel-logik.js + panel-ui.js). Test: node tests/js/test_panel.mjs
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
  const medGaester = (desc, navn, dag, v, b, grund = GRUND) => { const p = dele(desc); if (!p || !desc.startsWith('AI-MADPLAN\n')) return null;
    const gemt = desc.match(/^UDEN GÆSTER: (.*)$/m), [ing, trin, linje] = gemt ? JSON.parse(gemt[1]) : [p[1], p[3], p[0].split('\n')[1]], f = (grund + v + b * .5) / grund;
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
  // Varenavne som i backend (vare.py): uden mængder, parenteser, størrelsesord og flertal – præcis vare, aldrig et delvist ord
  const MÆNGDE = /(?<![\p{L}\d_%,.\-])(?:\d+\s*[×x]\s*)?(\d+(?:[.,]\d+)?)(?:\s*-\s*\d+(?:[.,]\d+)?)?\s*(kg|gram|g|ml|cl|dl|liter|l|stk|spsk|tsk|dåser|dåse|pakker|pakke|bundter|bundt|fed|poser|pose|glas|knivspids)?\.?(?![\p{L}\d_%\-])/giu;
  const STØRRELSE = new Set(['stor', 'store', 'lille', 'små', 'mellemstor', 'mellemstore', 'ca', 'ca.', 'à']);
  const FLERTAL = {tomater: 'tomat', gulerødder: 'gulerod', kartofler: 'kartoffel', peberfrugter: 'peberfrugt', agurker: 'agurk', citroner: 'citron', æbler: 'æble',
    pærer: 'pære', bananer: 'banan', porrer: 'porre', champignoner: 'champignon', squasher: 'squash', auberginer: 'aubergine', limefrugter: 'lime'};
  const varenavn = t => String(t).toLowerCase().replace(/\([^)]*\)/g, ' ').replace(MÆNGDE, ' ').replace(/[^a-zæøåé ]/g, ' ').split(/\s+/)
    .filter(w => w && !STØRRELSE.has(w)).map(w => FLERTAL[w] || w).join(' ');
  const udenMængde = t => String(t).replace(MÆNGDE, ' ').replace(/\s+/g, ' ').trim().replace(/^[-·\s]+|[-·\s]+$/g, '');
  const mængdeAf = t => { MÆNGDE.lastIndex = 0; const m = String(t).match(MÆNGDE); return m ? m.map(x => x.trim()).join(' ') : ''; };
  const udløb = p => (String(p.description || '').match(/udløber (\d{4}-\d{2}-\d{2})/) || [])[1];
  const BASIS = 'BASIS:';
  // Basisvarer at vælge fra – et katalog, ikke en indkøbsliste. Intet er valgt på forhånd; egne varer kan tilføjes.
  // Faste varer: købes efter rytme (uger), aldrig en antagelse i aftensmaden. Intet valgt på forhånd; rytmen kan rettes.
  const FASTE_KATALOG = [
    ['Brød', [['Rugbrød', 1], ['Toastbrød', 1], ['Boller', 1], ['Knækbrød', 4], ['Pitabrød', 2], ['Wraps', 2]]],
    ['Pålæg', [['Leverpostej', 1], ['Spegepølse', 3], ['Hamburgerryg', 1], ['Kyllingepålæg', 1], ['Rullepølse', 2], ['Makrel i tomat', 4],
      ['Tun på dåse', 4], ['Hummus', 2], ['Æg', 1]]],
    ['Ost og mejeri', [['Skiveost', 2], ['Smøreost', 2], ['Smør', 2], ['Mælk', 1], ['Yoghurt', 1], ['Skyr', 1]]],
    ['Morgenmad', [['Havregryn', 4], ['Cornflakes', 3], ['Müsli', 3], ['Marmelade', 6], ['Nutella', 6], ['Juice', 1]]],
    ['Frugt og grønt', [['Æbler', 1], ['Bananer', 1], ['Pærer', 1], ['Agurk', 1], ['Gulerødder', 1], ['Cherrytomater', 1], ['Peberfrugt', 1]]],
    ['Snacks', [['Rosiner', 4], ['Riskiks', 3], ['Popcorn', 4]]],
  ];
  const GRUNDE = {ingen: 'Ingen aftensmad', ude: 'Spiser ude', selv: 'Finder selv', rester: 'Rester'};
  // Varer, der går igen i flere af ugens retter (salt, peber, olier, vand og basisvarer tæller ikke) → [[navn, antal retter], …]
  const gengangere = (retter, basis = []) => { const fri = new Set(['salt', 'peber', 'sort peber', 'olie', 'vand', ...basis.map(varenavn)]), t = {};
    for (const r of retter) for (const n of new Set(felter(r.description).ingredienser.map(varenavn).filter(Boolean))) if (!fri.has(n) && !/olie$|(^| )(salt|peber|vand)$/.test(n)) t[n] = (t[n] || 0) + 1;
    return Object.entries(t).filter(([, c]) => c > 1).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], 'da')).slice(0, 6); };
  const paaTilbud = retter => [...new Set(retter.flatMap(r => felter(r.description).ingredienser.filter(x => /\(tilbud\)/i.test(x)).map(varenavn).filter(Boolean)))];
  // Ugen, som næste plan laver: mandagen efter i dag – en uge senere, hvis den allerede har retter (søndag efter kl. 7)
  // Flere steder: butikken står i parentes til sidst på varen – '… (Netto)'
  const butikAf = (s, navne = []) => { const p = [...String(s).matchAll(/\(([^)]*)\)/g)].map(x => x[1].trim().toLowerCase()).reverse().find(x => navne.some(n => n.toLowerCase() === x));
    return p ? navne.find(n => n.toLowerCase() === p) : null; };
  const udenButik = (s, navne = []) => navne.length ? String(s).replace(new RegExp(`\\s*\\((?:${navne.map(n => n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})\\)`, 'gi'), '').trim() : String(s);
  const KØD = /kød|kylling|okse|svine|kalkun|kalv|laks|torsk|fisk|skinke|bacon|pølse|rejer|fars|flæsk|medister|kotelet|mørbrad|schnitzel|bøf|rødspætt|kuller|makrel|ørred|\bgris|\blever|\blam|\bandebryst/i;
  // Hele pakninger: varens mængde ('300 g') mod tilbuddets pakning (maengde i kg/l) → {antal, over}. Kun når enhederne passer.
  const pakning = (mg, t) => { const m = String(mg).match(/(\d+(?:[.,]\d+)?)\s*(kg|g|l|dl|cl|ml)\b/i), e = m && m[2].toLowerCase();
    if (!m || !(t?.maengde > 0) || (['kg', 'g'].includes(e) ? 'kg' : 'l') !== t.enhed) return null;
    const f = {kg: 1, g: .001, l: 1, dl: .1, cl: .01, ml: .001}[e], brug = parseFloat(m[1].replace(',', '.')) * f, antal = Math.max(1, Math.ceil(brug / t.maengde - 1e-9)), over = antal * t.maengde - brug;
    return {antal, over: over > 1e-9 ? `${String(+(over / f).toFixed(2)).replace('.', ',')} ${e}` : ''}; };
  const pakTekst = t => t.antal > 1 ? `${t.antal} × ${t.st}` : t.st || '';  // flerpak: '2 × 500 g'
  // Mængderne i opskriftens trin står med fed, så de kan ses med et blik
  const fedMængde = s => esc(s).replace(/(\d+(?:[,.]\d+)?(?:\s*[-–]\s*\d+(?:[,.]\d+)?)?\s*(?:kg|g|dl|ml|l|spsk|tsk|stk|fed|min\.?|minutter|°C|grader)(?![a-zæøå]))/gi, '<b>$1</b>');
  // Lørdagsspørgsmålet om næste uge: mandagen, der spørges om – kun lørdag aften, søndag, og når planen venter – ellers null
  // Venter planen midt i ugen, og har ugen ingen retter endnu, er det DENNE uge, der skal laves: dens mandag – ellers null
  const ventUge = (nu, st, retter) => { const man = iso(plusDage(nu, 1 - nu.getDay())); return st.afventer && nu.getDay() && !retter.some(r => r.due.slice(0, 10) >= man) ? man : null; };
  const spørgUge = (nu, st, retter) => { const dag = nu.getDay(), man = ventUge(nu, st, retter) || iso(plusDage(nu, 8 - (dag || 7)));
    return ((dag === 6 && nu.getHours() >= 19) || !dag || (st.afventer && !st.fejlet)) && st.uge_valgt !== man && !retter.some(r => r.due.slice(0, 10) >= man) ? man : null; };
  // Ugens dage, der kan planlægges: fra i dag – efter kl. 17 fra i morgen (som koordinator._ugen)
  const planDage = (nu, man) => { const fra = iso(plusDage(nu, nu.getHours() >= 17 ? 1 : 0)); return [0, 1, 2, 3, 4, 5, 6].map(i => iso(plusDage(fraIso(man), i))).filter(x => x >= fra); };
  const næsteUge = (iDag, retter) => { const s = fraIso(iDag); s.setDate(s.getDate() + ((8 - (s.getDay() || 7)) % 7 || 7));
    if (retter.some(r => r.due.slice(0, 10) >= iso(s))) s.setDate(s.getDate() + 7);
    return Array.from({length: 7}, (_, i) => { const x = new Date(s); x.setDate(s.getDate() + i); return iso(x); }); };
  const RYTME = [[1, 'Hver uge'], [2, 'Hver 2. uge'], [3, 'Hver 3. uge'], [4, 'Hver 4. uge'], [6, 'Hver 6. uge'], [8, 'Hver 8. uge'], [0, 'Kun ved Løbet tør']];
  const FEEDBACK = [['igen', 'Lav igen'], ['favorit', 'Familiefavorit'], ['kedelig', 'For kedelig'], ['lang', 'For lang tid'], ['boern', 'Børnene kunne lide den']];
  const KATALOG = [
    ['Salt og peber', ['Salt', 'Flagesalt', 'Sort peber', 'Hvid peber']],
    ['Tørrede krydderurter', ['Tørret oregano', 'Tørret basilikum', 'Tørret timian', 'Tørret rosmarin', 'Tørret persille', 'Tørret dild', 'Laurbærblade', 'Herbes de Provence']],
    ['Krydderier', ['Paprika', 'Røget paprika', 'Karry', 'Spidskommen', 'Chiliflager', 'Chilipulver', 'Kanel', 'Garam masala', 'Gurkemeje', 'Stødt koriander', 'Ingefærpulver',
      'Cayennepeber', 'Muskatnød', 'Allehånde', 'Kardemomme', 'Hvidløgspulver', 'Løgpulver', 'Fennikelfrø', 'Nelliker', 'Tacokrydderi']],
    ['Olie og eddike', ['Neutral stegeolie', 'Olivenolie', 'Sesamolie', 'Riseddike', 'Balsamico', 'Æblecidereddike', 'Hvidvinseddike', 'Eddike']],
    ['Asiatiske saucer', ['Østerssauce', 'Lys sojasauce', 'Mørk sojasauce', 'Fiskesauce', 'Hoisinsauce', 'Teriyakisauce', 'Sød chilisauce', 'Sriracha', 'Ketjap manis']],
    ['Karrypasta og smagsgivere', ['Rød karrypasta', 'Grøn karrypasta', 'Gul karrypasta', 'Miso', 'Sambal oelek', 'Tamarindpasta', 'Harissa', 'Gochujang']],
    ['Saucer og tilbehør', ['Ketchup', 'Mayonnaise', 'Worcestershiresauce', 'Barbecuesauce', 'Dijonsennep', 'Grov sennep', 'Pesto', 'Tahin', 'Peanutbutter', 'Tabasco', 'Honning']],
    ['Bouillon og fond', ['Grøntsagsbouillon', 'Hønsebouillon', 'Oksebouillon', 'Fiskebouillon', 'Grøntsagsfond', 'Hønsefond', 'Oksefond', 'Fiskefond']],
    ['Tørvarer', ['Jasminris', 'Basmatiris', 'Risottoris', 'Grødris', 'Risnudler', 'Ægnudler', 'Pasta', 'Spaghetti', 'Lasagneplader', 'Couscous', 'Bulgur', 'Quinoa', 'Røde linser',
      'Grønne linser', 'Havregryn']],
    ['Dåser og glas', ['Kokosmælk', 'Hakkede tomater', 'Tomatpuré', 'Passata', 'Kikærter', 'Kidneybønner', 'Hvide bønner', 'Sorte bønner', 'Majs', 'Bambusskud', 'Oliven', 'Kapers']],
    ['Bagning og panering', ['Hvedemel', 'Fuldkornshvedemel', 'Rugmel', 'Majsstivelse', 'Kartoffelmel', 'Rasp', 'Pankorasp', 'Bagepulver', 'Natron', 'Tørgær', 'Sukker', 'Rørsukker',
      'Flormelis', 'Vaniljesukker', 'Kakao']],
    ['Nødder, frø og tørret frugt', ['Peanuts', 'Cashewnødder', 'Mandler', 'Valnødder', 'Sesamfrø', 'Solsikkekerner', 'Græskarkerner', 'Hørfrø', 'Rosiner', 'Tørrede tranebær']],
  ];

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
.fakta .tid{color:var(--rav);border-color:var(--rav);font-size:15px;font-weight:700;display:inline-flex;align-items:center;gap:6px}.fakta .tid b{color:var(--rav);font-weight:800}.fakta .tid ha-icon{--mdc-icon-size:18px}
.tider{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px}.tider div{background:rgba(255,255,255,.03);border:1px solid var(--kant);border-radius:12px;padding:8px 12px;flex:1 1 0;min-width:88px;max-width:170px}.tider small{display:block;font-size:11px;color:var(--dæmp);letter-spacing:.06em;text-transform:uppercase;font-weight:700}.tider b{font-size:22px}.tider .alt{border-color:var(--rav)}.tider .alt b,.tider .alt ha-icon{color:var(--rav)}.tider ha-icon{--mdc-icon-size:20px;margin-right:4px;vertical-align:-3px}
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
.sm .klik{padding:7px 8px}.sm .tx b{font-size:14px}.sm .dm i{font-size:15px}.sm .før{opacity:.6}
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
.hjem{color:var(--tu);font-size:13px;font-weight:600;white-space:nowrap}
.ark form>input,.ark .felt input{background:rgba(255,255,255,.04);border:1px solid var(--kant);border-radius:12px;padding:12px 14px;color:var(--tekst);min-width:0}
.lbar{display:flex;gap:10px;align-items:center;flex-wrap:wrap}.lbar input{flex:1 1 220px;min-width:0;background:rgba(255,255,255,.04);border:1px solid var(--kant);border-radius:12px;padding:12px 14px}
.lfaner{display:flex;flex-wrap:wrap;gap:6px}.lfaner button{padding:8px 12px;border-radius:10px;box-shadow:inset 0 0 0 1px var(--kant);font-weight:600;font-size:13px;color:#d9c9c0}
.lfaner button.on{background:var(--tu-b);color:var(--tu);box-shadow:inset 0 0 0 1px rgba(92,194,131,.55)}.lfaner small{opacity:.7;margin-left:4px}
.ltop{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(280px,1fr))}
.lgrp{border-top:1px solid var(--kant);padding:12px 0}.lgrp:first-of-type{border-top:0}.lgrp .rk{border:0;padding:0}
.lgrp .knapper{gap:6px;margin-top:8px}.pak{margin:8px 0 0 14px;padding-left:12px;border-left:2px solid var(--kant)}.pak .rk{padding:8px 0}
.lsted{font-size:12px;letter-spacing:.1em;text-transform:uppercase;color:var(--dæmp);font-weight:700;margin:14px 0 2px}.lsted:first-child{margin-top:0}
.btab .rk{flex-wrap:wrap}.katalog{display:flex;flex-direction:column;gap:6px}
.kat{border:1px solid var(--kant);border-radius:12px;padding:0 12px}.kat summary{cursor:pointer;padding:11px 0;font-weight:600;display:flex;gap:8px;align-items:center}
.kat summary small{margin-left:auto;color:var(--tu);font-weight:600}.kat .valg{padding-bottom:12px}.kat .valg button{min-height:40px;padding:8px 12px}
.kat .valg button.on{background:var(--tu-b);color:var(--tu);box-shadow:inset 0 0 0 1px rgba(92,194,131,.55)}.kat .valg button[disabled]{opacity:.7;cursor:default}
.køkken{margin:0 0 4px;color:var(--tu);font-size:14px}
.mpk{margin:2px 0 6px 56px;font-size:13px;color:var(--dæmp)}.aften .mpk{margin:0 0 14px}.valg.fb button.on{background:var(--tu-b);color:var(--tu);box-shadow:inset 0 0 0 1px rgba(92,194,131,.55)}
.btab select{background:rgba(255,255,255,.04);border:1px solid var(--kant);border-radius:10px;padding:8px 10px;color:var(--tekst)}.bst{font-size:13px;color:var(--dæmp);min-width:150px}.bst.mangler{color:var(--rav)}
.ingr{list-style:none;padding:0;margin:0;font-size:18px}.ingr li{padding:9px 0;border-top:1px solid var(--kant)}.ingr li:first-child{border-top:0}
.trin{list-style:none;padding:0;margin:0;counter-reset:t;font-size:19px;line-height:1.5}
.trin li{counter-increment:t;display:flex;gap:14px;padding:12px 0;border-top:1px solid var(--kant)}.trin li:first-child{border-top:0}
.trin li::before{content:counter(t);flex:none;width:34px;height:34px;border-radius:50%;display:grid;place-items:center;background:var(--tu-b);color:var(--tu);font-weight:900;font-size:16px;box-shadow:inset 0 0 0 1px rgba(92,194,131,.4)}
.port{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}
.port div{background:rgba(255,255,255,.03);border:1px solid var(--kant);border-radius:12px;padding:10px 12px;font-size:14px;color:var(--dæmp)}.port b{display:block;color:var(--tekst)}
.slør{position:fixed;inset:0;z-index:30;background:rgba(15,8,16,.7);display:grid;place-items:end center;padding:0 12px}
@media (min-width:701px){.slør{place-items:center}.ark{border-bottom:1px solid var(--kant);border-radius:20px;padding-bottom:22px}}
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
@media (max-width:700px){.grid,.to{grid-template-columns:minmax(0,1fr)}.aften{grid-template-columns:minmax(0,1fr);grid-template-areas:"a" "r" "s"}.ingr{font-size:17px}.trin{font-size:18px}}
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
      const st = h.states[this._statusId(h)];
      GRUND = Number(st?.attributes?.portioner) || 2.75; // gæster regnes ud fra familiens egne portioner
      if (første) this._start(); else if (this._statusAendret(h)) { if (this._st().butik !== this._tilbudFor) this._hentTilbud(); this._vis(); }
    }
    set narrow(n) { this._narrow = n; const m = this.R?.querySelector('[data-menu]'); if (m) m.hidden = !n; }
    set panel(p) { this._panel = p; }
    // Kun gentegn, når madplanens egne tilstande er nye objekter (HA laver nye ved hver ændring) – ikke ved alle HA's ændringer
    _statusAendret(h) {
      const antal = Object.keys(h.states).length;
      if (antal !== this._antal) { this._antal = antal; this._kurIds = Object.keys(h.states).filter(id => id.startsWith('sensor.') && h.states[id].attributes?.person && 'ugens_maal' in h.states[id].attributes); }
      const nye = [h.states[this._statusId(h)], ...(this._kurIds || []).map(id => h.states[id])];
      if (this._sidst && nye.length === this._sidst.length && nye.every((x, i) => x === this._sidst[i])) return false;
      this._sidst = nye; return true;
    }
    connectedCallback() { if (this.R && !this._abon) this._abonner(); }
    disconnectedCallback() {
      for (const p of this._abon || []) p.then(u => u && u()).catch(() => {});
      this._abon = null; removeEventListener('hashchange', this._hc); removeEventListener('popstate', this._ps); clearInterval(this._ur); this._luk(true);
    }
    _abonner() {
      Object.assign(LISTE, this._st().entiteter || {});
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
      this.R.addEventListener('change', e => { if (e.target.tagName === 'SELECT' && e.target.dataset.person !== undefined) { this.S.person = e.target.value; this._vis(); }
        if (e.target.dataset?.rytme) this._ok(this._kald('basisvare', {handling: 'rytme', id: e.target.dataset.rytme, liste: 'faste', uger: Number(e.target.value)})).then(ok => ok && this._toast('Rytmen er gemt')); });
      this.R.addEventListener('toggle', e => {
        if (e.target.dataset?.kurv !== undefined) this.S.kurv = e.target.open;
        if (e.target.dataset?.kat !== undefined && !this.S.lsøg) { const å = this.S.kåbne ||= [], k = e.target.dataset.kat; e.target.open ? å.includes(k) || å.push(k) : å.splice(å.indexOf(k), 1); }
        if (e.target.dataset?.butikker !== undefined) { this.S.blist = e.target.open; if (e.target.open && !this.blist) this._hentButikker(); }
      }, true);
      this.R.addEventListener('input', e => { if (e.target.dataset.lsøg !== undefined) { this.S.lsøg = e.target.value; const k = this.R.querySelector('.lbar ~ .lfaner + .kort');
          if (k) k.innerHTML = this.S.lfane === 'faste' ? this._faste() : this.S.lfane === 'basis' ? this._basis(this.L.lager.filter(p => p.status === 'needs_action')) : this._lagerListe(this.L.lager.filter(p => p.status === 'needs_action'), this.S.lfane || 'alle'); return; }
        if (e.target.dataset.h) { this.hygge[e.target.dataset.h] = Number(e.target.value) || 0; this._hyggeSum(); } });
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
      this._hc = () => { const x = location.hash.slice(1); if (x === 'svar' || x === 'uge') { this.S.fane = 'i-aften'; this._vis(); } else if (FANER.some(f => f[0] === x)) { this.S.fane = x; this._vis(); } };
      this.R.querySelector('[data-menu]').hidden = !this._narrow;
      this._abonner();
      this._statusAendret(this._hass);
      this._vis();
      this._hentTilbud();
      this._hass.callWS({type: 'frontend/get_user_data', key: 'phome_madplan_fortryd'}).then(r => { this._fortryd = r?.value || null; this._vis(); }).catch(() => {});
    }

    // ---------- hjælpere ----------
    _st() { return this._hass.states[this._statusId(this._hass)]?.attributes || {}; }
    // Status-sensoren og listerne findes, også hvis brugeren har omdøbt dem (sensoren fortæller listernes rigtige id'er)
    _statusId(h) {
      if (!h.states[this._sid]) this._sid = h.states['sensor.phome_madplan_status'] ? 'sensor.phome_madplan_status'
        : Object.keys(h.states).find(id => id.startsWith('sensor.') && h.states[id].attributes?.entiteter && 'basis_daekker' in h.states[id].attributes) || 'sensor.phome_madplan_status';
      return this._sid;
    }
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
    // lørdagssvaret: kvitteringen som en kort besked – kortet forsvinder, når svaret er givet (fejl og "skriv først …" står stadig i kortet)
    async _svar(data) { const r = await this._kald('behandl_svar', data, true).catch(() => null); if (!r) return false; if (/^✓|ikke brugt/.test(r.status || '')) this._toast(r.status); return true; }
    _fejl(t) { this.R.getElementById('besked').innerHTML = `<p class="fejl" role="alert">${esc(t)}</p>`; setTimeout(() => { const b = this.R.getElementById('besked'); if (b) b.innerHTML = ''; }, 8000); }
    _toast(tekst, fortryd) {
      this.R.querySelector('.toast')?.remove(); clearTimeout(this._tt);
      const t = document.createElement('div'); t.className = 'toast'; t.setAttribute('role', 'status');
      t.innerHTML = `<span>${esc(tekst)}</span>${fortryd ? '<button>Fortryd</button>' : ''}`;
      if (fortryd) t.querySelector('button').onclick = () => { t.remove(); fortryd(); };
      this.R.appendChild(t); this._tt = setTimeout(() => t.remove(), 6000);
    }
    async _hentTilbud() {
      const st = this._st(), alle = st.butikker?.length ? st.butikker : ['']; this._tilbudFor = st.butik;
      try {  // tilbud fra alle valgte butikker (tilbudsmatch); priserne på listen kommer fra ugens butik(ker)
        const svar = await Promise.all(alle.map(b => this._kald('hent_tilbud', b ? {butik: b} : {}, true).catch(() => null)));
        this.tilbud = svar.flatMap(r => (r?.tilbud || []).map(t => ({...laesTilbud(t), butik: r.butik}))).filter(t => Number.isFinite(t.pris) && t.til >= Date.now());
        this.tilbudKilder = [...new Set(svar.map(r => r?.kilde).filter(Boolean))]; this.tilbudUden = svar.filter(r => r && r.butik && !r.kilde).map(r => r.butik);
        this.tilbudButik = (st.flere_butikker || []).length ? st.butik : [...alle].sort((a, b) => b.length - a.length).find(b => b && String(st.butik || '').toLowerCase().includes(b.toLowerCase())) || ''; this._match = null; this._vis();
      } catch (e) { /* ingen priser – listen virker uden */ }
    }
    // Bedste tilbud på varen – står der en butik på varen, kun den butiks tilbud
    _tilbudPaa(s) { const fb = this._st().flere_butikker || [], b = fb.length ? butikAf(s, fb) : this.tilbudButik || '-';  // ét sted: kun ugens butik (ukendt → ingen priser)
      return bedsteTilbud(udenButik(s, fb), b ? this.tilbud.filter(t => t.butik === b) : this.tilbud); }
    // Kildeangivelse (krav fra ShelfAtlas/Prej) – eller hvordan man får tilbud, når der mangler en nøgle
    _kildeTekst() { const k = this.tilbudKilder || [], u = this.tilbudUden || [];
      return `<p class="dæmp" style="margin:8px 0 0">${k.length ? `Tilbudsdata fra ${esc(k.join(' og '))}.` : ''}${u.length ? ` Ingen tilbud fra ${esc(u.join(', '))}: slå Benyt Tjek til, eller tilføj en gratis nøgle fra ${k.length ? 'Prej eller ShelfAtlas' : 'ShelfAtlas eller Prej'} under Indstillinger → Enheder og tjenester → PHome Madplan → Konfigurer.` : ''}</p>`; }
    // Madplanens varer, der ikke er købt og kun bruges i retten (ikke i de andre) – de kommer af listen, når retten byttes eller droppes
    _kunTil(ret, andre) { return this.L.indkob.filter(i => i.status === 'needs_action' && i.description === 'AI-INDKOB' && !/\(gæster/i.test(i.summary)
      && brugesPaa(i.summary, [ret]).length && !brugesPaa(i.summary, andre).length); }
    // Tilbudsmatch pr. valgt butik: hvor mange af listens varer har et tilbud dér – kun tilbudspriser er kendt, ikke hele kurven
    _tilbudsmatch(m, fb) {
      const nøgle = this.tilbud.length + '|' + m.map(v => v.summary).join('|');
      if (this._match?.nøgle !== nøgle) this._match = {nøgle, r: (this._st().butikker || []).map(b => { const tb = this.tilbud.filter(t => t.butik === b), n = m.filter(v => bedsteTilbud(udenButik(v.summary, fb), tb)).length; return [b, n, m.length - n, tb.length]; })};
      return this._match.r.filter(x => x[3]);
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
    // Lørdag: ugens retter som knapper (sprang over / lavet). Det øvrige købte til de sprungne retter kommer selv med i næste plan;
    // kun kød og fisk skal have en sidste dag (uden dato regnes det som kasseret)
    _valgtSvar(retter) {
      const v = this.S.sprang ||= {}, bb = this._st().butikker || [], købt = this.L.indkob.filter(i => i.status === 'completed' && i.description === 'AI-INDKOB' && KØD.test(i.summary)), valgt = retter.filter(r => v[r.uid]);
      const kød = [...new Set(valgt.flatMap(r => købt.filter(i => brugesPaa(i.summary, [r]).length)))];
      return `<div class="valg">${retter.map(r => `<button class="${v[r.uid] ? 'on' : ''}" aria-pressed="${!!v[r.uid]}" data-sprang="${esc(r.uid)}">${v[r.uid] ? 'Sprang over · ' : ''}${esc(r.summary)}</button>`).join('')}</div>
        ${valgt.length ? `<form data-form="sprang" style="margin-top:10px"><p class="dæmp" style="margin:0 0 6px">Det købte til retterne kommer selv med i næste plan.${kød.length ? ' Kød og fisk kun med en sidste dag – ellers regnes det som kasseret:' : ''}</p>
          ${kød.map((i, n) => `<label class="dæmp" style="display:flex;gap:8px;align-items:center;margin:4px 0"><input type="hidden" name="h${n}" value="${esc(del(udenButik(i.summary, bb)).join(' ').trim())}">${esc(del(udenButik(i.summary, bb)).join(' · '))} <input type="date" name="d${n}" aria-label="Sidste dag for ${esc(del(i.summary)[0])}"></label>`).join('')}
          <button class="knap lille" style="margin-top:6px">Send – ${valgt.length} sprunget over, resten lavet</button></form>` : ''}`;
    }
    // Dagene med aftensmad i ugen: ikke slået fra, og nogen spiser med
    _medMad(uge) { const uden = this._st().uden_ret || {}; return uge.filter(x => !uden[x] && !(h => h && !h.folk.some(f => f[2]))(this._hv(x))); }
    _ugeKort() {
      const st = this._st(), man = spørgUge(new Date(), st, this._retter()); if (!man) return '';
      const uge = planDage(new Date(), man), åbne = this._retter().some(r => r.status !== 'completed' && r.due.slice(0, 10) < uge[0]) && !st.svar_givet, med = this._medMad(uge), dm = x => `${fraIso(x).getDate()}/${fraIso(x).getMonth() + 1}`;
      return `<section class="kort rav" id="uge"><p class="et">${ik('mdi:calendar-week')}Skal I bruge madplan ${dm(uge[0])}–${dm(uge.at(-1))}?</p>
        <p class="dæmp">Tryk på de dage, I <b>ikke</b> skal bruge aftensmad. ${st.afventer ? 'Vælg dagene, før I svarer på retterne.' : åbne ? 'Planen laves søndag kl. 7 til de grønne dage, når I har svaret på ugens retter herunder.' : 'Svarer I ikke, laves planen søndag kl. 7 til de grønne dage.'}</p>
        <div class="lfaner">${uge.map(x => `<button class="${med.includes(x) ? 'on' : ''}" aria-pressed="${med.includes(x)}" data-${med.includes(x) || (st.uden_ret || {})[x] ? 'dagfra' : 'hvem'}="${x}">${dagNavn(x).slice(0, 3)} ${fraIso(x).getDate()}${med.includes(x) ? '' : `<small>${esc(GRUNDE[(st.uden_ret || {})[x]] || 'Ingen spiser med')}</small>`}</button>`).join('')}</div>
        <div class="knapper" style="margin-top:10px">${med.length ? `<button class="knap lille" data-ugevalg="${man}|dage">${ik('mdi:check')}${med.length === uge.length ? 'Alle dage' : `Madplan til ${med.length} ${med.length === 1 ? 'dag' : 'dage'}`}</button>` : ''}
          <button class="knap sek lille" data-ugevalg="${man}|ferie">${ik('mdi:beach')}Ferie, ingen madplan</button></div></section>`;
    }
    _retLinje(r, d) {
      const navn = r.summary.split(' - ').slice(1).join(' - ');
      return `<button class="rk klik ${r.due.slice(0, 10) === d ? 'idag' : r.due.slice(0, 10) < d ? 'før' : ''}" data-opskrift="${esc(r.uid)}"><span class="dm">${dagNavn(r.due).slice(0, 3)}<i>${fraIso(r.due).getDate()}</i></span>
        <span class="tx"><b>${esc(navn)}</b><small>${minutter(felter(r.description)['SAMLET TID'])} min${/GÆSTER: /.test(r.description) ? ' · med gæster' : ''}</small></span>
        ${r.status === 'completed' ? `<span class="fl" title="Lavet">${ik('mdi:check')}</span>` : ''}</button>`;
    }
    _iAften() {
      const d = this._iDag(), r = this._retPaa(d), st = this._st(), m = this.L.indkob.filter(v => v.status === 'needs_action');
      const op = this.L.lager.filter(p => { const b = bruges(p), n = (String(p.description).match(/Optøning (\d) døgn/) || [])[1]; if (!b || !n || p.status !== 'needs_action') return false; const om = Math.round((fraIso(b.dato) - fraIso(d)) / 864e5); return om >= 1 && om <= Number(n); });
      const kant = iso(plusDage(fraIso(d), (7 - ((fraIso(d).getDay() + 6) % 7) - 1) % 7)), ikkeKvit = this._retter().filter(x => x.due.slice(0, 10) < kant && x.status !== 'completed');  // markeret som lavet = lavet
      // kun mens svaret mangler: lørdag aften, til I har svaret – eller når den nye plan venter på svaret (14/12: stod fremme efter svaret)
      const lørdag = new Date().getDay() === 6 && new Date().getHours() >= 19;
      const svar = (lørdag && !st.svar_givet && (ikkeKvit.length || st.svar_status)) || (st.afventer && !st.fejlet) ? `<section class="kort rav" id="svar"><p class="et">${ik('mdi:message-text-outline')}Hvilke retter fik I ikke lavet?${st.afventer ? '<span class="pill or">Ny plan venter</span>' : ''}</p>
        ${st.svar_status ? `<p class="stor">${esc(st.svar_status)}</p>` : `<p class="dæmp">1. Tryk på hver ret, I <b>ikke</b> fik lavet (tryk igen for at fortryde).<br>2. Tryk <b>Send</b> under retterne. Dem, I ikke trykker på, regnes som lavet.<br>Fik I lavet det hele? Tryk <b>Alt blev lavet</b>.${ikkeKvit.length ? ' Fik I ikke lavet nogen af dem? Tryk <b>Ingen blev lavet</b> (købt kød og fisk, der ikke ligger i fryseren, regnes så som kasseret).' : ''} De varer, I har krydset af som købt til sprungne retter, kommer med i næste plan${st.afventer ? ', som laves, så snart I har svaret' : ''}.</p>`}
        ${this._valgtSvar(ikkeKvit)}
        <div class="knapper" style="margin-top:10px"><button class="knap sek lille" data-alt>${ik('mdi:check-all')}Alt blev lavet</button>${ikkeKvit.length ? `<button class="knap sek lille" data-ingen>${ik('mdi:close')}Ingen blev lavet</button>` : ''}</div>
        <details style="margin-top:10px"><summary class="dæmp">Skriv selv i stedet</summary><form class="felt" data-form="svar"><input name="svar" placeholder="fx tirsdag og torsdag, kylling 17/12" aria-label="Jeres svar"><button class="knap">Send</button></form></details></section>` : '';
      const kort = r ? (() => {
        const f = felter(r.description), lavet = r.status === 'completed', hv = hvorfor(r, this.L.lager, st.butik), mp = kurPortioner(f['MIN PORTION'], this._kur().map(x => x.attributes.navn)).map(([n, t]) => [n, (t.match(/(\d{3,4})\s*kcal/) || [])[1]]).filter(x => x[1]);
        return `<section class="kort ${lavet ? 'lavet' : 'rav'}"><p class="et">${ik('mdi:silverware-fork-knife')}I aften<span class="pill ${lavet ? 'ok' : 'rav'}">${lavet ? 'Lavet' : dagNavn(d)}</span></p>
          <div class="dag">${pæn(d)}</div><h1>${esc(r.summary.split(' - ').slice(1).join(' - '))}</h1>
          <div class="fakta">${minutter(f['SAMLET TID']) ? `<span class="tid">${ik('mdi:clock-outline')}<b>${minutter(f['SAMLET TID'])} min</b> i alt${minutter(f.FORBEREDELSESTID) ? ` · ${minutter(f.FORBEREDELSESTID)} min arbejde` : ''}</span>` : ''}<span><b>${f.ingredienser.length}</b> ingredienser</span>${mp.map(([n, k]) => `<span>${n ? esc(n) : 'Kur-portion'} <b>${k} kcal</b></span>`).join('')}${/GÆSTER: /.test(r.description) ? '<span><b>Med gæster</b></span>' : ''}</div>
          ${(st.moduler || []).includes('madpakker') && (st.madpakker || {})[iso(plusDage(fraIso(d), 1))] ? `<p class="mpk">${ik('mdi:food-takeout-box-outline')} Madpakke i morgen: ${esc(st.madpakker[iso(plusDage(fraIso(d), 1))])}</p>` : ''}
          <div class="knapper"><button class="knap" data-opskrift="${esc(r.uid)}">${ik('mdi:book-open-variant')}Åbn opskrift</button>
          <button class="knap ${lavet ? 'ok' : 'sek'}" data-lavet="${esc(r.uid)}">${ik('mdi:check')}${lavet ? 'Lavet – fortryd' : 'Markér som lavet'}</button></div>
          ${lavet || gaester(r.description) ? '' : `<div class="knapper" style="margin-top:8px"><button class="knap sek lille" data-bytdag="${esc(r.summary.split(' - ')[0])}">${ik('mdi:calendar-arrow-right')}Flyt retten</button><button class="knap sek lille" data-drop="${esc(r.uid)}">${ik('mdi:close')}Drop retten</button></div>`}
          ${hv.length ? `<details class="hvorfor"><summary>Hvorfor er retten med?</summary><ul>${hv.map(([a, b]) => `<li><b>${esc(a)}</b> ${esc(b)}.</li>`).join('')}</ul></details>` : ''}</section>`;
      })() : (dr => dr ? `<section class="kort"><p class="et">${ik('mdi:silverware-fork-knife')}I aften<span class="pill or">Droppet</span></p><h1>${esc(dr.navn)}</h1>
          ${dr.rest ? `<p class="stor">${esc(dr.rest)}</p>` : ''}<p class="dæmp"><b style="color:var(--tekst)">Forslag:</b> ${esc(dr.forslag)}</p></section>`
        : `<section class="kort"><p class="et">${ik('mdi:silverware-fork-knife')}I aften</p><p class="stor">Ingen ret på madplanen i aften.</p><p class="dæmp">Den nye plan laves søndag kl. 7 ud fra ugens tilbud.</p></section>`)((st.droppet || []).find(x => x.dato === d));
      const kom = this._retter().filter(x => x !== r);  // hele ugen småt under aftenens ret, så alle opskrifter kan åbnes herfra
      return `<div class="aften"><div class="kol a">${this._ugeKort()}${svar}${kort}</div>
        <section class="kort r sm"><p class="et">${ik('mdi:calendar-week')}Ugens andre retter</p>${kom.map(x => this._retLinje(x, d)).join('') || '<p class="dæmp">Ingen andre retter. Den nye plan kommer søndag kl. 7.</p>'}</section>
        <div class="kol s"><section class="kort"><p class="et">${ik('mdi:cart-outline')}Indkøb<span class="pill tu">${m.length} mangler</span></p>
          ${m.slice(0, 3).map(v => { const [n, mg] = del(udenButik(v.summary, st.flere_butikker)), t = this._tilbudPaa(v.summary); return `<div class="rk"><span class="tx"><b>${esc(n)}${mg ? ' · ' + esc(mg) : ''}</b>${t ? `<small>${kr(t.pris)} i ${esc(t.butik || this.tilbudButik || '')} · til ${dato(t.til)}</small>` : ''}</span></div>`; }).join('')}
          ${m.length > 3 ? `<p class="dæmp" style="margin:6px 0 12px">… og ${m.length - 3} mere</p>` : ''}<button class="knap sek lille" data-fane="indkob">Åbn indkøbsliste</button></section>
          ${op.length ? `<section class="kort or"><p class="et">${ik('mdi:snowflake')}Tag op i aften</p>${op.map(p => `<p class="stor">${esc(p.summary)}</p><p class="dæmp">Til ${esc(dagNavn(bruges(p).dato).toLowerCase())}: ${esc(bruges(p).ret)}. Læg den i køleskabet.</p>
            <button class="knap lille" data-taget="${esc(p.uid)}">${ik('mdi:check')}Taget op</button>`).join('')}</section>` : ''}</div></div>`;
    }
    _ugeplan() {
      const d = this._iDag(), st = this._st(), alle = this._retter(), vent = ventUge(new Date(), st, alle), uge = vent ? planDage(new Date(), vent) : næsteUge(d, alle), man = vent || uge[0], uden = st.uden_ret || {};
      const gg = gengangere(alle, (st.basis || []).map(b => b.navn)), pt = paaTilbud(alle);
      const tomme = [...Object.keys(uden).filter(x => x < uge[0] && x >= d && !alle.some(r => r.due.slice(0, 10) === x)).map(x => ({due: x, uden: uden[x]})),
        ...(st.droppet || []).filter(x => x.dato && !alle.some(r => r.due.slice(0, 10) === x.dato)).map(x => ({due: x.dato, uden: 'droppet', dr: x})),
        ...Object.keys(st.hvem || {}).filter(x => x < uge[0] && !uden[x] && this._hv(x) && !this._hv(x).folk.some(f => f[2]) && !alle.some(r => r.due.slice(0, 10) === x)).map(x => ({due: x, uden: 'ingen', hv: 1}))];
      return `<div class="grid"><div class="kol"><section class="kort"><p class="et">${ik('mdi:calendar-week')}Ugens retter${st.butik ? `<span class="pill rav">${esc(st.butik)}</span>` : ''}</p>
        ${gg.length || pt.length ? `<p class="dæmp" style="margin:0 0 8px">${gg.length ? `<b>Gengangere:</b> ${gg.map(([n, c]) => `${esc(n)} ×${c}`).join(' · ')}` : ''}${gg.length && pt.length ? '<br>' : ''}${pt.length ? `<b>På tilbud:</b> ${pt.map(esc).join(' · ')}${st.butik ? ' i ' + esc(st.butik) : ''}` : ''}</p>` : ''}
        ${[...alle, ...tomme].sort((a, b) => a.due.localeCompare(b.due)).map(r => r.uden ? `<div style="border-top:1px solid var(--kant);padding:6px 0"><div class="rk" style="opacity:.75"><span class="dm">${dagNavn(r.due).slice(0, 3)}<i>${fraIso(r.due).getDate()}</i></span><span class="tx">${r.dr ? `<b>Droppet: ${esc(r.dr.navn)}</b><small>${esc(r.dr.rest ? r.dr.rest + ' ' : '')}${esc(r.dr.forslag)}</small>` : `<b>${r.hv ? 'Ingen spiser med' : esc(GRUNDE[r.uden] || GRUNDE.ingen)}</b><small>Ingen ret planlagt</small>`}</span></div>${r.hv ? `<div class="knapper" style="padding-left:56px"><button class="knap sek lille" data-hvem="${esc(r.due)}">${ik('mdi:account-multiple-outline')}Hvem spiser med</button></div>` : r.dr ? '' : `<div class="knapper" style="padding-left:56px"><button class="knap sek lille" data-uden="${esc(r.due)}">Vi skal have aftensmad</button></div>`}</div>` : (r => { const dag = r.summary.split(' - ')[0], åben = r.status === 'needs_action', g = gaester(r.description);
          const mpk = (st.moduler || []).includes('madpakker') && (st.madpakker || {})[r.due.slice(0, 10)];
          return `<div style="border-top:1px solid var(--kant);padding:6px 0">${this._retLinje(r, d)}${mpk ? `<p class="mpk">${ik('mdi:food-takeout-box-outline')} Madpakke: ${esc(mpk)}</p>` : ''}${this._kun(r.due.slice(0, 10))}${åben && DAGE.includes(dag) ? `<div class="knapper" style="padding-left:56px;gap:6px">
            <button class="knap sek lille" data-bytret="${esc(r.uid)}">${ik('mdi:swap-horizontal')}Byt ret</button>
            <button class="knap sek lille" data-retret="${esc(r.uid)}">${ik('mdi:pencil-outline')}Ret retten</button>
            ${g ? '' : `<button class="knap sek lille" data-bytdag="${esc(dag)}">Byt dag</button>`}
            <button class="knap sek lille" data-gaester="${esc(r.uid)}">${ik('mdi:account-group')}${g ? 'Ret gæster' : 'Tilføj gæster'}</button>
            ${this._hv(r.due.slice(0, 10)) ? `<button class="knap sek lille" data-hvem="${esc(r.due.slice(0, 10))}">${ik('mdi:account-multiple-outline')}Hvem spiser med</button>` : ''}</div>` : ''}</div>`; })(r)).join('') || '<p class="dæmp">Ingen madplan endnu. Den laves søndag kl. 7 – eller tryk "Lav ny plan nu".</p>'}
        </section></div><div class="kol">
        <section class="kort"><p class="et">${ik('mdi:fridge-outline')}Find en ret fra køleskabet</p><p class="dæmp">Skriv, hvad I har. Ugens plan og indkøbsliste røres ikke.</p>
          <form data-form="enret"><textarea name="har" placeholder="fx 3 æg, rester af ris, en peberfrugt" aria-label="Det har vi"></textarea>
          <div class="felt"><input name="oenske" placeholder="Ønske (valgfrit)" aria-label="Ønske"><button class="knap">Find en ret</button></div></form><div id="enret">${this.S.enret || ''}</div></section>
        <section class="kort"><p class="et">${ik('mdi:home-outline')}Rester og varer hjemme</p><p class="dæmp">${st.rester_gaet ? 'AI\'ens gæt: ' + esc(st.rester_gaet) : 'AI\'en gætter selv rester, når planen laves.'}</p>
          <form class="felt" data-form="rester"><input name="tekst" value="${esc(st.rester || '')}" placeholder="Det ved vi er hjemme (valgfrit)" aria-label="Rester"><button class="knap sek">Gem</button></form></section>
        <section class="kort"><p class="et">${ik('mdi:clock-outline')}Næste plan</p><p class="dæmp" style="margin:0 0 12px">Søndag kl. 7 ud fra ugens tilbud. Lørdag kl. 19 spørges der, hvad der ikke blev lavet, og om I skal bruge madplan hele næste uge.</p>
          <p class="dæmp" style="margin:0 0 6px">Dage uden aftensmad i ugen fra ${fraIso(man).getDate()}/${fraIso(man).getMonth() + 1}:</p>
          <div class="lfaner">${uge.map(x => `<button class="${uden[x] ? 'on' : ''}" aria-pressed="${!!uden[x]}" data-uden="${x}">${dagNavn(x).slice(0, 3)} ${fraIso(x).getDate()}${uden[x] ? `<small>${esc(GRUNDE[uden[x]] || '')}</small>` : (h => h && h.folk.some(f => !f[2]) ? `<small>${h.folk.filter(f => f[2]).length} af ${h.folk.length} spiser med</small>` : '')(this._hv(x))}</button>`).join('')}</div>
          <button class="knap sek lille" style="margin:10px 0 12px" data-ugevalg="${man}|${uge.every(x => uden[x]) ? 'hel' : 'ferie'}">${uge.every(x => uden[x]) ? 'Hel uge igen' : `${ik('mdi:beach')}Ferie hele ugen`}</button>
          <form data-form="planvalg" style="margin:0 0 12px"><div class="felt"><input name="laas" value="${esc((st.valg?.laas || []).join(', '))}" placeholder="Lås op til 3 varer, fx spinat, feta" aria-label="Låste varer – bruges i næste plan"></div>
            <label class="dæmp" style="display:block;margin:10px 0"><input type="checkbox" name="spar" ${st.valg?.spar ? 'checked' : ''}> Spar-uge – samme friske varer i flere retter</label>
            <button class="knap sek lille">Gem til næste plan</button></form>
          ${this.S.bekræftPlan ? `<p class="stor">Lav en helt ny plan nu? Den nuværende plan og indkøbsliste erstattes.</p><div class="knapper"><button class="knap" data-lavplan="ja">Ja, lav ny plan</button><button class="knap sek" data-lavplan="nej">Annullér</button></div>`
            : `<button class="knap sek lille" data-lavplan="spørg" ${this.S.travl ? 'disabled' : ''}>${this.S.travl ? 'Laver plan …' : 'Lav ny plan nu'}</button>`}
          ${this._fortryd ? `<button class="knap sek lille" style="margin-top:10px" data-fortrydret>${ik('mdi:undo')}Fortryd byt: ${esc(this._fortryd.dag)} ${esc(this._fortryd.navn)}</button>` : ''}</section></div></div>`;
    }
    _indkob() {
      const fb = this._st().flere_butikker || [], alleM = this.L.indkob.filter(v => v.status === 'needs_action'), k = this.L.indkob.filter(v => v.status === 'completed'), retter = this._retter().filter(r => r.status === 'needs_action');
      const iListen = [...new Set(alleM.map(v => butikAf(v.summary, fb)).filter(Boolean))], vb = iListen.includes(this.S.ibutik) ? this.S.ibutik : '';
      const m = vb ? alleM.filter(v => [null, vb].includes(butikAf(v.summary, fb))) : alleM;
      const grp = {}; for (const v of m) (grp[afdeling(udenButik(v.summary, fb))] ||= []).push(v);
      const række = v => { const vbu = butikAf(v.summary, fb), [n, mg] = del(udenButik(v.summary, fb)), ok = v.status === 'completed', t = !ok && this._tilbudPaa(v.summary), b = !ok && v.description === 'AI-INDKOB' ? brugesPaa(v.summary, retter) : [], uge = v.description === 'HVER-UGE';
        return `<div class="vr"><button class="vare ${ok ? 'købt' : ''}" data-vare="${esc(v.uid)}" role="checkbox" aria-checked="${ok}"><span class="boks">${ok ? ik('mdi:check') : ''}</span>
          <span class="tx"><b>${esc(n)}${vbu && !vb ? ` <span class="pill rav" style="font-size:10px;padding:1px 7px">${esc(vbu)}</span>` : ''}</b><small>${esc(mg)}${(p => p ? ` · køb ${p.antal} × ${esc(pakTekst(t))}${p.over ? ` (${esc(p.over)} til overs)` : ''}` : '')(t && pakning(mg, t))}${b.length ? ' · bruges ' + b.join(' ') : ''}${/\(gæster/i.test(v.summary) ? ' · til gæster' : ''}${uge ? ' · hver uge' : ''}</small></span>
          ${t ? `<span class="pris"><b>${kr(t.pris * ((pakning(mg, t) || {}).antal || 1))}</b>til ${dato(t.til)}${t.flere ? '*' : ''}</span>` : ''}</button>
          ${!v.description || uge ? `<button class="gentag ${uge ? 'on' : ''}" data-uge="${esc(v.uid)}" aria-pressed="${uge}" aria-label="${esc(n)} hver uge" title="Kom på listen hver uge">${ik('mdi:repeat')}</button>` : ''}</div>`; };
      return `<div class="grid"><div class="kol"><section class="kort"><div class="tæl"><b>${m.length}</b><span>${m.length === 1 ? 'vare mangler' : 'varer mangler'}${this._st().butik ? ` · handl i <b style="font-size:15px;color:var(--rav)">${esc(this._st().butik)}</b>` : ''}</span></div>
        ${iListen.length > 1 ? `<div class="lfaner" style="margin-top:10px">${['', ...iListen].map(x => `<button class="${x === vb ? 'on' : ''}" aria-pressed="${x === vb}" data-ibutik="${esc(x)}">${x ? esc(x) : 'Alle'}<small>${(x ? alleM.filter(v => [null, x].includes(butikAf(v.summary, fb))) : alleM).length}</small></button>`).join('')}</div>` : ''}
        <form class="felt" data-form="vare"><input name="vare" placeholder="Tilføj vare, fx opvasketabs" aria-label="Tilføj vare" autocomplete="off" enterkeyhint="done"><button class="knap">Tilføj</button></form>
        ${AFD.filter(([a]) => grp[a]).map(([a, navn, i, farve]) => `<div class="afd" style="--afd:${farve}"><h3><ha-icon icon="${i}" style="--mdc-icon-size:16px"></ha-icon>${navn}<span>${grp[a].length}</span></h3>${grp[a].map(række).join('')}</div>`).join('')}
        ${m.length ? '' : '<p class="stor" style="margin-top:12px;color:var(--grøn)">Alt er i kurven.</p>'}
        ${k.length ? `<details class="kurv" ${this.S.kurv ? 'open' : ''} data-kurv><summary>I kurven (${k.length})</summary>${k.map(række).join('')}
          <button class="knap sek lille" style="margin-top:8px" data-tøm>Tøm kurven (egne varer)</button></details>` : ''}</section></div>
        <div class="kol">${(mt => mt.length > 1 ? `<section class="kort"><p class="et">${ik('mdi:store-search-outline')}Tilbudsmatch</p>${mt.map(([b, n, u]) => `<div class="rk"><span class="tx"><b>${esc(b)}${String(this._st().butik || '').includes(b) ? ' <span class="pill rav" style="font-size:10px;padding:1px 7px">ugens</span>' : ''}</b><small>${n} tilbud matcher din liste · ${u} ${u === 1 ? 'vare' : 'varer'} uden kendt pris</small></span></div>`).join('')}<p class="dæmp" style="margin:8px 0 0">Kun tilbudspriserne er kendt – ikke prisen på hele kurven.</p></section>` : '')(this._tilbudsmatch(alleM, fb))}${this._butikKort()}<section class="kort"><p class="et">${ik('mdi:sale')}Tilbud${this.tilbudButik ? ' i ' + esc(this.tilbudButik) : ''}</p>
          ${m.map(v => [v, this._tilbudPaa(v.summary)]).filter(x => x[1]).map(([v, t]) => `<div class="rk"><span class="tx"><b>${esc(del(udenButik(v.summary, fb))[0])}</b><small>${esc(t.h)}${fb.length ? ' · ' + esc(t.butik || '') : ''} · til ${dato(t.til)}</small></span><span class="pill rav">${kr(t.pris)}</span></div>`).join('')
            || '<p class="dæmp">Ingen af varerne på listen er på tilbud lige nu.</p>'}${this._kildeTekst()}</section></div></div>`;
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
    _tabsArk(hvad) {  // Købt: hvor mange; Ret: talt i skabet
      const koeb = hvad === 'tabs_koebt', st = this._st();
      return this._ark(`<h2>${koeb ? 'Opvasketabs købt' : 'Opvasketabs i skabet'}</h2><p class="dæmp" style="margin:0">${koeb ? 'Hvor mange købte du?' : 'Hvor mange er der nu?'}</p>
        <form class="felt" data-form="${hvad}"><input name="antal" type="number" min="${koeb ? 1 : 0}" max="1000" value="${koeb ? st.tabs_pakke : st.tabs ?? ''}" aria-label="Antal"><button class="knap">Gem</button></form>
        <div class="knapper"><button class="knap sek" data-luk>Annullér</button></div>`, 'Opvasketabs');
    }
    // Lageret: overblik øverst (tag op / brug snart), søg + tilføj, faner, ens varer samlet i grupper (hver pakke gemmes stadig for sig)
    _lager() {
      const åbne = this.L.lager.filter(p => p.status === 'needs_action'), d = this._iDag(), st = this._st(), fane = ['basis', 'faste'].includes(this.S.lfane) && !(st.moduler || ['basisvarer']).includes(this.S.lfane === 'basis' ? 'basisvarer' : 'faste') ? 'alle' : this.S.lfane || 'alle';
      const om = dato => Math.round((fraIso(dato) - fraIso(d)) / 864e5);
      const op = åbne.filter(p => { const b = bruges(p), n = (String(p.description).match(/Optøning (\d) døgn/) || [])[1]; return b && n && om(b.dato) >= 1 && om(b.dato) <= Number(n); });
      const snart = åbne.filter(p => udløb(p) && om(udløb(p)) <= 3).sort((a, b) => udløb(a).localeCompare(udløb(b)));
      const mod = st.moduler || ['basisvarer'], tal = {alle: åbne.length, fryser: 0, koel: 0, skab: 0, basis: (st.basis || []).length, faste: (st.faste || []).length};
      for (const p of åbne) if (p.summary && lagerSted(p) in tal) tal[lagerSted(p)]++;
      const navne = {alle: 'Alle', fryser: 'Fryser', koel: 'Køleskab', skab: 'Skab', ...(mod.includes('basisvarer') ? {basis: 'Basisvarer'} : {}),
        ...(mod.includes('faste') ? {faste: 'Morgenmad og frokost'} : {})};
      const top = [op.length ? `<section class="kort or"><p class="et">${ik('mdi:snowflake')}Tag op i aften</p>${op.map(p => `<div class="rk"><span class="tx"><b>${esc(p.summary)}</b><small>Til ${esc(dagNavn(bruges(p).dato).toLowerCase())}: ${esc(bruges(p).ret)} · påmindelse kl. 19</small></span><button class="knap lille" data-taget="${esc(p.uid)}">${ik('mdi:check')}Taget op</button></div>`).join('')}</section>` : '',
        snart.length ? `<section class="kort rav"><p class="et">${ik('mdi:clock-alert-outline')}Brug snart</p>${snart.map(p => `<div class="rk"><span class="tx"><b>${esc(p.summary)}</b><small>${this._udløbTekst(udløb(p), om(udløb(p)))}${bruges(p) ? ' · ' + esc(dagNavn(bruges(p).dato).toLowerCase()) + ': ' + esc(bruges(p).ret) : ''}</small></span><button class="knap sek lille" data-brugt="${esc(p.uid)}">Brugt</button></div>`).join('')}</section>` : ''].join('');
      const indhold = fane === 'basis' ? this._basis(åbne) : fane === 'faste' ? this._faste() : this._lagerListe(åbne, fane);
      const tabs = 'tabs' in st ? `<section class="kort"><p class="et">${ik('mdi:spray-bottle')}Husholdning</p><div class="rk" style="border:0;padding:0"><span class="tx">
        <b>${ik('mdi:dishwasher')} Opvasketabs: ${st.tabs ?? 'ikke talt'}</b><small>${st.tabs_sidst ? 'sidste vask ' + naar(st.tabs_sidst) + ' · ' : ''}kommer på indkøbslisten, når der er ${st.tabs_graense} tilbage</small></span>
        <span style="display:flex;gap:6px"><button class="knap lille" data-tabs="tabs_koebt">Købt</button><button class="knap sek lille" data-tabs="tabs_saet">Ret</button></span></div></section>` : '';
      return `<div class="kol">${top ? `<div class="ltop">${top}</div>` : ''}
        <div class="lbar"><input type="search" data-lsøg placeholder="Søg på lageret" aria-label="Søg på lageret" value="${esc(this.S.lsøg || '')}">
          <button class="knap" data-lny="${fane === 'alle' ? 'fryser' : fane}">${ik('mdi:plus')}Tilføj vare</button></div>
        <div class="lfaner" role="tablist" aria-label="Lagerets dele">${Object.entries(navne).map(([k, n]) => `<button role="tab" aria-selected="${k === fane}" class="${k === fane ? 'on' : ''}" data-lfane="${k}">${n}<small>${tal[k]}</small></button>`).join('')}</div>
        <section class="kort">${indhold}</section>${tabs}</div>`;
    }
    _udløbTekst(dato, n) { return n < 0 ? `udløb ${fraIso(dato).getDate()}/${fraIso(dato).getMonth() + 1}` : n === 0 ? 'udløber i dag' : n === 1 ? 'udløber i morgen' : `udløber ${dagNavn(dato).toLowerCase()}`; }
    _køkken(ingr) {  // "Bruger fra jeres køkken: Østerssauce, sojasauce og jasminris"
      const n = [...new Set(ingr.filter(i => this._hjemme(i)).map(i => udenMængde(i.replace(/\([^)]*\)/g, '')).replace(/^(spsk|tsk|dl|g|kg|ml|l|stk|fed|knivspids)\s+/i, '')))];
      if (!n.length) return '';
      const t = n.map((x, i) => i ? x.toLowerCase() : x[0].toUpperCase() + x.slice(1));
      return `<p class="køkken">${ik('mdi:shaker-outline')} Bruger fra jeres køkken: ${esc(t.length > 1 ? t.slice(0, -1).join(', ') + ' og ' + t.at(-1) : t[0])}</p>`;
    }
    _hjemme(ingrediens) { return (this._st().basis_daekker || []).includes(varenavn(ingrediens)); }
    // Ens varer (samme navn og sted) vises samlet; pakkerne står hver for sig, når gruppen foldes ud
    _lagerListe(åbne, fane) {
      const søg = varenavn(this.S.lsøg || ''), steder = fane === 'alle' ? ['fryser', 'koel', 'skab', 'krydderi'] : [fane], d = this._iDag();
      const del_ = steder.map(s => {
        const grp = {};
        for (const p of åbne.filter(p => lagerSted(p) === s)) (grp[varenavn(p.summary) || p.summary] ||= []).push(p);
        const rækker = Object.entries(grp).filter(([k]) => !søg || k.includes(søg)).sort(([a], [b]) => a.localeCompare(b, 'da')).map(([k, pk]) => this._gruppe(s, k, pk, d)).join('');
        return rækker ? (fane === 'alle' ? `<p class="lsted">${STED[s][0]}</p>` : '') + rækker : '';
      }).join('');
      return del_ || (søg ? `<p class="dæmp">Ingen varer hedder "${esc(this.S.lsøg)}".</p><button class="knap lille" data-lny="${fane === 'alle' ? 'fryser' : fane}">${ik('mdi:plus')}Tilføj "${esc(this.S.lsøg.trim())}"</button>`
        : `<p class="dæmp">${fane === 'alle' ? 'Lageret er tomt. Tryk Tilføj vare.' : `Intet i ${STED[fane][0].toLowerCase()}.`}</p>`);
    }
    _gruppe(s, k, pk, d) {
      const navn = udenMængde(pk[0].summary) || pk[0].summary, mg = pk.map(p => mængdeAf(p.summary)), ens = mg.every(x => x === mg[0]);
      const st = pk.length === 1 ? (mg[0] || '') : `${pk.length} ${s === 'fryser' ? 'pakker' : 'stk'}${mg[0] && ens ? ' à ' + mg[0] : mg.some(Boolean) ? ' · ' + mg.filter(Boolean).join(', ') : ''}`;
      const res = pk.filter(bruges).sort((a, b) => bruges(a).dato.localeCompare(bruges(b).dato));
      const resT = res.length ? `${res.length === pk.length && pk.length === 1 ? 'reserveret' : res.length + ' reserveret'} til ${[...new Set(res.map(p => dagNavn(bruges(p).dato).toLowerCase()))].join(', ')}` : '';
      const ud = pk.map(udløb).filter(Boolean).sort()[0], key = s + '|' + k, åben = (this.S.lgrp || []).includes(key);
      const tekst = [st, resT, ud ? this._udløbTekst(ud, Math.round((fraIso(ud) - fraIso(d)) / 864e5)) : ''].filter(Boolean).join(' · ');
      const brug = s === 'fryser' ? (pk.length === 1 ? `<button class="knap sek lille" data-taget="${esc(pk[0].uid)}">Tag op</button>` : `<button class="knap sek lille" data-lvælg="${esc(key)}">Tag én op</button>`)
        : (pk.length === 1 ? `<button class="knap sek lille" data-brugt="${esc(pk[0].uid)}">Brugt</button>` : `<button class="knap sek lille" data-lvælg="${esc(key)}">Brug én</button>`);
      return `<div class="lgrp"><div class="rk"><span class="tx"><b>${esc(navn)}</b>${tekst ? `<small>${esc(tekst)}</small>` : ''}</span></div>
        <div class="knapper"><button class="knap sek lille" data-lgrp="${esc(key)}" aria-expanded="${åben}">${åben ? 'Skjul' : pk.length > 1 ? 'Vis pakker' : 'Detaljer'}</button>${brug}</div>
        ${åben ? `<div class="pak">${pk.map(p => this._pakke(p, s)).join('')}</div>` : ''}</div>`;
    }
    _pakke(p, s) {
      const b = bruges(p), l1 = String(p.description || '').split('\n')[0];
      return `<div class="rk"><span class="tx"><b>${esc(mængdeAf(p.summary) || p.summary)}</b><small>${esc(l1)}${b ? ` · reserveret til ${esc(dagNavn(b.dato).toLowerCase())}: ${esc(b.ret)}` : ''}</small></span>
        <span style="display:flex;gap:6px;flex-wrap:wrap">${s === 'fryser' ? `<button class="knap sek lille" data-taget="${esc(p.uid)}">Tag op</button>` : `<button class="knap sek lille" data-brugt="${esc(p.uid)}">Brugt</button>`}
        <button class="knap sek lille" data-lret="${esc(p.uid)}" aria-label="Ret ${esc(p.summary)}">Ret</button></span></div>`;
    }
    // "Tag én op" / "Brug én" med flere pakker: vælg tydeligt hvilken (den, der er reserveret først, står øverst)
    _vælgPakke(key) {
      const [s, k] = key.split('|'), pk = this.L.lager.filter(p => p.status === 'needs_action' && lagerSted(p) === s && (varenavn(p.summary) || p.summary) === k)
        .sort((a, b) => (bruges(a)?.dato || '9').localeCompare(bruges(b)?.dato || '9'));
      const fryser = s === 'fryser';
      this._ark(`<h2>${fryser ? 'Tag en pakke op' : 'Brug en pakke'}: ${esc(udenMængde(pk[0]?.summary || ''))}</h2><p class="dæmp" style="margin:0">Vælg pakken${fryser ? ' – den kommer i køleskabet' : ''}.</p>
        <div class="valg">${pk.map(p => { const b = bruges(p); return `<button data-${fryser ? 'taget' : 'brugt'}="${esc(p.uid)}">${esc(mængdeAf(p.summary) || p.summary)} · ${b ? `reserveret til ${esc(dagNavn(b.dato).toLowerCase())}: ${esc(b.ret)}` : 'ikke reserveret'}</button>`; }).join('')}</div>
        <button class="knap sek" data-luk>Annullér</button>`, fryser ? 'Tag op' : 'Brug');
    }
    // Tilføj vare: felterne afhænger af placeringen (vælges på forhånd ud fra fanen)
    _lagerNy(sted, navn = this.S.lsøg || '') {
      const mod = this._st().moduler || ['basisvarer'], steder = ['fryser', 'koel', 'skab', ...(mod.includes('basisvarer') ? ['basis'] : []), ...(mod.includes('faste') ? ['faste'] : [])];
      const valg = steder.map(k => `<button class="${k === sted ? 'on' : ''}" data-lny="${k}" aria-pressed="${k === sted}">${k === 'basis' ? 'Basisvare' : k === 'faste' ? 'Fast vare' : STED[k][0]}</button>`).join('');
      const felt = {
        fryser: `<input name="navn" placeholder="Vare, fx hakket oksekød" aria-label="Vare" required><div class="felt"><input name="antal" type="number" min="1" max="20" value="1" aria-label="Antal pakker"><input name="maengde" placeholder="Mængde pr. pakke, fx 500 g" aria-label="Mængde pr. pakke"></div>
          <div class="felt"><select name="optoening" aria-label="Optøning"><option value="1">Optøning 1 døgn</option><option value="2">Optøning 2 døgn</option><option value="frost">Steges frosne</option></select></div>`,
        koel: `<input name="navn" placeholder="Vare, fx mælk" aria-label="Vare" required><div class="felt"><input name="maengde" placeholder="Mængde, fx 1 l" aria-label="Mængde"><input name="udloeb" type="date" aria-label="Udløbsdato (valgfri)"></div>
          <p class="dæmp" style="margin:0">Med udløbsdato planlægger AI'en varen før den dato.</p>`,
        skab: `<input name="navn" placeholder="Vare, fx ris" aria-label="Vare" required><div class="felt"><input name="maengde" placeholder="Mængde, fx 1 kg" aria-label="Mængde"><input name="udloeb" type="date" aria-label="Udløbsdato (valgfri)"></div>`,
        faste: `<input name="navn" placeholder="Fast vare, fx leverpostej" aria-label="Fast vare" required><div class="felt"><select name="uger" aria-label="Rytme">${RYTME.map(([u, t]) => `<option value="${u}" ${u === 1 ? 'selected' : ''}>${t}</option>`).join('')}</select></div>
          <p class="dæmp" style="margin:0">Kommer selv på indkøbslisten søndag, når den efter rytmen slipper op. Aftensmaden regner ikke med den.</p>`,
        basis: `<input name="navn" placeholder="Basisvare, fx kardemomme" aria-label="Basisvare" required>
          <div class="felt"><select name="status" aria-label="Status"><option value="hjemme">Forventes hjemme</option><option value="mangler">Mangler – sæt på indkøbslisten</option></select></div><p class="dæmp" style="margin:0">En basisvare forventes hjemme – den tælles ikke. Den står stadig i opskrifterne, men kommer kun på indkøbslisten, når I trykker "Løbet tør".</p>`}[sted];
      this._ark(`<h2>Tilføj vare</h2><div class="lfaner">${valg}</div><form data-form="lagerny" data-sted="${sted}" style="display:flex;flex-direction:column;gap:10px">${felt}
        <button class="knap">${sted === 'basis' ? 'Tilføj basisvare' : sted === 'faste' ? 'Tilføj fast vare' : sted === 'fryser' ? 'Tilføj til fryseren' : 'Tilføj til lageret'}</button></form><button class="knap sek" data-luk>Annullér</button>`, 'Tilføj vare');
      const f = this.R.querySelector('.ark input[name=navn]'); if (f) { f.value = navn.trim().replace(/^./, c => c.toUpperCase()); f.focus(); }
    }
    _lagerRet(uid) {
      const p = this.L.lager.find(x => x.uid === uid); if (!p) return;
      const s = lagerSted(p), l1 = String(p.description || '').split('\n')[0], opt = (l1.match(/Optøning (\d)/) || [])[1] || (/frosne/.test(l1) ? 'frost' : '1');
      this._ark(`<h2>Ret ${esc(udenMængde(p.summary))}</h2><form data-form="lagerret" data-uid="${esc(uid)}" style="display:flex;flex-direction:column;gap:10px">
        <input name="navn" value="${esc(udenMængde(p.summary))}" aria-label="Vare" required><input name="maengde" value="${esc(mængdeAf(p.summary))}" placeholder="Mængde" aria-label="Mængde">
        <div class="felt"><select name="sted" aria-label="Placering">${['fryser', 'koel', 'skab', 'krydderi'].map(k => `<option value="${k}" ${k === s ? 'selected' : ''}>${STED[k][0]}</option>`).join('')}</select>
          <select name="optoening" aria-label="Optøning (fryser)">${[['1', 'Optøning 1 døgn'], ['2', 'Optøning 2 døgn'], ['frost', 'Steges frosne']].map(([v, t]) => `<option value="${v}" ${v === opt ? 'selected' : ''}>${t}</option>`).join('')}</select>
          <input name="udloeb" type="date" value="${udløb(p) || ''}" aria-label="Udløbsdato (køleskab/skab)"></div>
        ${bruges(p) ? `<p class="dæmp" style="margin:0">Reserveret til ${esc(dagNavn(bruges(p).dato).toLowerCase())}: ${esc(bruges(p).ret)} – reservationen bevares.</p>` : ''}
        <button class="knap">Gem</button></form><div class="knapper"><button class="knap sek" data-lslet="${esc(uid)}">Fjern pakken</button><button class="knap sek" data-luk>Annullér</button></div>`, 'Ret vare');
    }
    // Basisvarer: forventes hjemme (ikke talt). Løbet tør → på indkøbslisten; købt/fyldt op → hjemme igen
    _faste() {
      const liste = this._st().faste || [], søg = varenavn(this.S.lsøg || ''), valgt = new Map(liste.map(b => [varenavn(b.navn), b]));
      const på = id => this.L.indkob.some(v => v.description === BASIS + id && v.status === 'needs_action');
      const rk = liste.filter(b => !søg || varenavn(b.navn).includes(søg)).map(b => { const m = b.status === 'mangler';
        return `<div class="rk"><span class="tx"><b>${esc(b.navn)}</b><small>${m ? (på(b.id) ? 'Mangler · på indkøbslisten' : 'Mangler') : 'Hjemme'}</small></span>
          <select data-rytme="${esc(b.id)}" aria-label="Rytme for ${esc(b.navn)}">${RYTME.map(([u, t]) => `<option value="${u}" ${u === (b.uger || 0) ? 'selected' : ''}>${t}</option>`).join('')}</select>
          <span style="display:flex;gap:6px;flex-wrap:wrap"><button class="knap ${m ? '' : 'sek'} lille" data-b="${m ? 'fyldt' : 'tom'}" data-bid="${esc(b.id)}" data-bl="faste">${m ? 'Fyldt op' : 'Løbet tør'}</button>
          <button class="knap sek lille" data-b="fjern" data-bid="${esc(b.id)}" data-bl="faste" aria-label="Fjern ${esc(b.navn)}">Fjern</button></span></div>`; }).join('');
      const kat = FASTE_KATALOG.map(([k, varer]) => {
        const vis = varer.filter(([v]) => !søg || varenavn(v).includes(søg)); if (!vis.length) return '';
        const n = varer.filter(([v]) => valgt.has(varenavn(v))).length, åben = søg || (this.S.kåbne || []).includes(k);
        return `<details class="kat" data-kat="${esc(k)}" ${åben ? 'open' : ''}><summary>${esc(k)}<small>${n ? `${n} valgt` : ''}</small></summary><div class="valg">${vis.map(([v, u]) => {
          const b = valgt.get(varenavn(v));
          return `<button class="${b ? 'on' : ''}" ${b ? `data-b="fjern" data-bid="${esc(b.id)}" data-bl="faste"` : `data-fvælg="${esc(v)}" data-uger="${u}"`} aria-pressed="${!!b}">${b ? '✓ ' : ''}${esc(v)}</button>`; }).join('')}</div></details>`; }).join('');
      return `<p class="et">${ik('mdi:bread-slice-outline')}Morgenmad og frokost<span class="pill tu">${liste.length} valgt</span></p>
        <p class="dæmp" style="margin:4px 0 8px">Faste varer købes efter en rytme: de kommer selv på indkøbslisten søndag, når de efter rytmen slipper op. Har I stadig varen, så slet den bare fra listen – så venter den en rytme mere. Aftensmaden regner aldrig med dem.</p>
        ${rk ? `<div class="btab">${rk}</div>` : ''}
        <p class="lsted" style="margin-top:18px">Vælg fra kataloget</p><p class="dæmp" style="margin:0 0 8px">Tryk på det, I køber fast. Rytmen er et forslag – ret den ud for varen. Mangler en vare, så tryk Tilføj vare → Fast vare.</p>
        <div class="katalog">${kat}</div>`;
    }
    _basis(åbne) {
      const st = this._st(), liste = st.basis || [], kr = åbne.filter(p => lagerSted(p) === 'krydderi'), søg = varenavn(this.S.lsøg || '');
      const på = id => this.L.indkob.some(v => v.description === BASIS + id && v.status === 'needs_action');
      const valgt = new Map(liste.map(b => [varenavn(b.navn), b])), dækket = new Set(st.basis_daekker || []);
      const rk = liste.filter(b => !søg || varenavn(b.navn).includes(søg)).map(b => { const m = b.status === 'mangler';
        return `<div class="rk"><span class="tx"><b>${esc(b.navn)}</b>${b.note ? `<small>${esc(b.note)}</small>` : ''}</span>
          <span class="bst ${m ? 'mangler' : ''}">${m ? (på(b.id) ? 'Mangler · på indkøbslisten' : 'Mangler') : 'Forventes hjemme'}</span>
          <span style="display:flex;gap:6px;flex-wrap:wrap"><button class="knap ${m ? '' : 'sek'} lille" data-b="${m ? 'fyldt' : 'tom'}" data-bid="${esc(b.id)}">${m ? 'Fyldt op' : 'Løbet tør'}</button>
          <button class="knap sek lille" data-bomdoeb="${esc(b.id)}" aria-label="Omdøb ${esc(b.navn)}">Omdøb</button><button class="knap sek lille" data-b="fjern" data-bid="${esc(b.id)}" aria-label="Fjern ${esc(b.navn)}">Fjern</button></span></div>`; }).join('');
      const kat = KATALOG.map(([k, varer]) => {
        const vis = varer.filter(v => !søg || varenavn(v).includes(søg)); if (!vis.length) return '';
        const n = varer.filter(v => valgt.has(varenavn(v))).length, åben = søg || (this.S.kåbne || []).includes(k);
        return `<details class="kat" data-kat="${esc(k)}" ${åben ? 'open' : ''}><summary>${esc(k)}<small>${n ? `${n} valgt` : ''}</small></summary><div class="valg">${vis.map(v => {
          const b = valgt.get(varenavn(v)), dæk = !b && dækket.has(varenavn(v));
          return `<button class="${b || dæk ? 'on' : ''}" ${b ? `data-b="fjern" data-bid="${esc(b.id)}"` : dæk ? 'disabled' : `data-bvælg="${esc(v)}"`} aria-pressed="${!!(b || dæk)}">${b || dæk ? '✓ ' : ''}${esc(v)}${dæk ? ' <small>(dækket)</small>' : ''}</button>`; }).join('')}</div></details>`; }).join('');
      return `<p class="et">${ik('mdi:shaker-outline')}Jeres køkken<span class="pill tu">${liste.length} valgt</span></p>
        <p class="dæmp" style="margin:4px 0 8px">Basisvarer forventes hjemme og tælles ikke. Madplanen bruger dem aktivt i opskrifterne (med mængde), men de kommer kun på indkøbslisten, når I trykker "Løbet tør".${st.basis ? '' : ' Indtil I vælger noget, regner madplanen med salt, peber og olie.'}</p>
        ${rk ? `<div class="btab">${rk}</div>` : søg && !kat ? `<p class="dæmp">Ingen basisvarer hedder "${esc(this.S.lsøg)}".</p><button class="knap lille" data-lny="basis">${ik('mdi:plus')}Tilføj "${esc(this.S.lsøg.trim())}" som egen vare</button>` : ''}
        <p class="lsted" style="margin-top:18px">Vælg fra kataloget</p><p class="dæmp" style="margin:0 0 8px">Tryk på det, I normalt har. Intet er valgt på forhånd. Mangler en vare, så tryk Tilføj vare → Basisvare.</p>
        <div class="katalog">${kat}</div>
        <p class="dæmp" style="margin:12px 0 0">Ved allergier: tjek altid varedeklarationen – et varenavn alene garanterer ikke, at produktet passer.</p>
        ${kr.length ? `<p class="lsted" style="margin-top:18px">Krydderier registreret på lageret</p><p class="dæmp" style="margin:0 0 6px">Registreret på lager = skrevet ind med mængde. Gør dem til basisvarer, hvis I bare vil regne med, at de er hjemme – mængden gemmes som note.</p>
          ${kr.map(p => `<div class="rk"><span class="tx"><b>${esc(p.summary)}</b></span><button class="knap sek lille" data-bfra="${esc(p.uid)}">Gør til basisvare</button></div>`).join('')}` : ''}`;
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
        <div><div class="dag">${pæn(r.due)}</div><h1 id="opn">${esc(r.summary.split(' - ').slice(1).join(' - '))}</h1>
          <div class="tider">${[['alt', 'I alt', f['SAMLET TID']], ['', 'Arbejde', f.FORBEREDELSESTID], ['', 'Tilberedning', f.TILBEREDNINGSTID]].filter(x => minutter(x[2])).map(([k, n, t]) => `<div class="${k}"><small>${n}</small>${k ? ik('mdi:clock-outline') : ''}<b>${minutter(t)} min</b></div>`).join('')}</div></div>
        <div class="to"><section class="kort"><p class="et">${ik('mdi:format-list-bulleted')}Ingredienser til familien</p>${this._køkken(f.ingredienser)}<ul class="ingr">${f.ingredienser.map(i => `<li>${esc(i)}${this._hjemme(i) ? '<span class="hjem"> · Forventes hjemme</span>' : ''}</li>`).join('')}</ul></section>
        <section class="kort"><p class="et">${ik('mdi:chef-hat')}Sådan gør du</p><ol class="trin">${f.trin.map(t => `<li><span>${fedMængde(t)}</span></li>`).join('')}</ol></section></div>
        ${port.length ? `<section class="kort"><p class="et">${ik('mdi:account-group')}Portioner</p><div class="port">${port.map(([n, t]) => `<div><b>${esc(n)}</b>${esc(t)}</div>`).join('')}</div>
          ${f.FORBEREDELSE && !/^(intet|ingen)\.?$/i.test(f.FORBEREDELSE) ? `<p class="dæmp" style="margin:12px 0 0"><b style="color:var(--tekst)">Forberedelse:</b> ${esc(f.FORBEREDELSE)}</p>` : ''}</section>` : ''}
        <div class="knapper"><button class="knap ${lavet ? 'ok' : ''}" data-lavet="${esc(r.uid)}">${ik('mdi:check')}${lavet ? 'Lavet – fortryd' : 'Markér som lavet'}</button></div>
        <section class="kort"><p class="et">${ik('mdi:thumbs-up-down-outline')}Hvordan var den?</p><div class="valg fb">${FEEDBACK.map(([k, t]) => { const på = (this._st().feedback || []).some(x => x.type === k && x.ret === r.summary.split(' - ').slice(1).join(' - ').trim());
          return `<button class="${på ? 'on' : ''}" data-fb="${k}" data-fbuid="${esc(r.uid)}" aria-pressed="${på}">${t}</button>`; }).join('')}</div>
          <p class="dæmp" style="margin:8px 0 0">AI'en bruger det i de næste madplaner.</p></section></div></div>`;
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
      if (d.tabs) return this._tabsArk(d.tabs);
      if (d.lfane) { this.S.lfane = d.lfane; return this._vis(); }
      if (d.lgrp) { const g = this.S.lgrp ||= []; g.includes(d.lgrp) ? g.splice(g.indexOf(d.lgrp), 1) : g.push(d.lgrp); return this._vis(); }
      if (d.lvælg) return this._vælgPakke(d.lvælg);
      if (d.lny) return this._lagerNy(d.lny, this.R.querySelector('.ark input[name=navn]')?.value ?? this.S.lsøg ?? '');  // skift placering: navnet bliver stående
      if (d.lret) return this._lagerRet(d.lret);
      if (d.lslet) { const p = this.L.lager.find(x => x.uid === d.lslet); this._luk(); if (p && await this._todo('remove_item', LISTE.lager, {item: [p.uid]})) this._toast(`${p.summary} er fjernet`); return; }
      if (d.fvælg) { const k = e.target.closest('button'); k.disabled = true;
        if (!await this._ok(this._kald('basisvare', {handling: 'tilfoej', navn: d.fvælg, liste: 'faste', uger: Number(d.uger) || 0}))) k.disabled = false; return; }
      if (d.fb) { const k = e.target.closest('button'); const r_ = await this._kald('feedback', {uid: d.fbuid, type: d.fb}, true).catch(() => null);
        if (r_) { k.classList.toggle('on', r_.slaaet_til); k.setAttribute('aria-pressed', r_.slaaet_til); this._toast(r_.slaaet_til ? 'Tak – det bruges i de næste madplaner' : 'Fjernet'); } return; }
      if (d.bvælg) { const k = e.target.closest('button'); k.disabled = true;  // ét tryk = én vare; fejler det, kan der trykkes igen
        if (!await this._ok(this._kald('basisvare', {handling: 'tilfoej', navn: d.bvælg}))) k.disabled = false; return; }
      if (d.b) { const l = d.bl || 'basis', b = (this._st()[l] || []).find(x => x.id === d.bid); if (!b) return;
        if (!await this._ok(this._kald('basisvare', {handling: d.b, id: b.id, liste: l}))) return;
        return this._toast(d.b === 'tom' ? `${b.navn} er på indkøbslisten` : d.b === 'fyldt' ? `${b.navn}: ${l === 'faste' ? 'hjemme' : 'forventes hjemme'}` : `${b.navn} er fjernet`); }
      if (d.bomdoeb) { const b = (this._st().basis || []).find(x => x.id === d.bomdoeb); if (!b) return;
        return this._ark(`<h2>Omdøb basisvare</h2><form class="felt" data-form="bomdoeb" data-bid="${esc(b.id)}"><input name="navn" value="${esc(b.navn)}" aria-label="Navn" required><button class="knap">Gem</button></form><button class="knap sek" data-luk>Annullér</button>`, 'Omdøb'); }
      if (d.bfra) { if (await this._ok(this._kald('basisvare', {handling: 'fra_lager', uid: d.bfra}))) this._toast('Flyttet til basisvarer'); return; }
      if (d.vare) { const v = this.L.indkob.find(x => x.uid === d.vare), ny = v.status === 'completed' ? 'needs_action' : 'completed';
        if (v.description === 'AUTO-TABS' && ny === 'completed' && 'tabs' in this._st()) return this._tabsArk('tabs_koebt');  // spørg, hvor mange der blev købt
        if (!await this._todo('update_item', LISTE.indkob, {item: v.uid, status: ny})) return;
        return this._toast(ny === 'completed' ? `${del(v.summary)[0]} er i kurven` : `${del(v.summary)[0]} er tilbage på listen`, () => this._todo('update_item', LISTE.indkob, {item: v.uid, status: v.status})); }
      if (d.uge) { const v = this.L.indkob.find(x => x.uid === d.uge); return this._todo('update_item', LISTE.indkob, {item: v.uid, description: v.description === 'HVER-UGE' ? '' : 'HVER-UGE'}); }
      if (d.tøm !== undefined) { const u = this.L.indkob.filter(v => v.status === 'completed' && (!v.description || v.description.startsWith(BASIS))).map(v => v.uid); if (u.length) await this._todo('remove_item', LISTE.indkob, {item: u}); return; }
      if (d.taget) { this._luk(); if (await this._ok(this._kald('lager_taget_op', {uid: d.taget}))) this._toast('Taget op – ligger nu i køleskabet'); return; }
      if (d.brugt) { this._luk(); const p = this.L.lager.find(x => x.uid === d.brugt); if (!await this._todo('update_item', LISTE.lager, {item: p.uid, status: 'completed'})) return;
        return this._toast(`${p.summary} er brugt`, () => this._todo('update_item', LISTE.lager, {item: p.uid, status: 'needs_action'})); }
      if (d.alt !== undefined) return this._svar({alt: true});
      if (d.ingen !== undefined) return this._svar({svar: '-'});  // kun tegn = det, der ikke er krydset af, blev ikke lavet
      if (d.lavplan) { if (d.lavplan === 'spørg') this.S.bekræftPlan = true; else if (d.lavplan === 'nej') this.S.bekræftPlan = false;
        else { this.S.bekræftPlan = false; this.S.travl = true; this._vis(); const r = await this._kald('lav_plan', {}, true).catch(() => null); this.S.travl = false; if (r) this._toast(r.resultat); }
        return this._vis(); }
      if (d.ibutik !== undefined) { this.S.ibutik = d.ibutik; return this._vis(); }
      if (d.sprang) { (this.S.sprang ||= {})[d.sprang] = !this.S.sprang[d.sprang]; return this._vis(); }
      if (d.drop) { this.S.dropRest = this.S.dropDato = ''; this.S.dropPort = 0; return this._drop(d.drop); }
      if (d.dropja) return this._dropJa(d.dropja);
      if (d.droprest !== undefined) { const q = s => this.R.querySelector(s)?.value; this.S.dropDato = q('[data-dropdato]') || this.S.dropDato || ''; this.S.dropPort = Number(q('[data-dropport]')) || this.S.dropPort; this.S.dropRest = d.droprest; return this._drop(this.S.dropUid); }
      if (d.uden) return this._ark(`<h2>${dagNavn(d.uden)} ${fraIso(d.uden).getDate()}/${fraIso(d.uden).getMonth() + 1}</h2><p class="dæmp">Planen laver ingen ret til dagen og køber intet til den.</p>
        <div class="lfaner">${Object.entries(GRUNDE).map(([k, n]) => `<button data-udengrund="${d.uden}|${k}">${n}</button>`).join('')}<button data-udengrund="${d.uden}|">Med aftensmad</button></div>
        ${this._hvemKnapper(d.uden)}<button class="knap sek" data-luk>Annullér</button>`, 'Dag uden aftensmad');
      if (d.udengrund !== undefined) { const [dag, g] = d.udengrund.split('|'); this._luk();
        if (await this._ok(this._kald('planvalg', {dag, grund: g}))) this._toast(g ? `${dagNavn(dag)}: ${GRUNDE[g]}` : `${dagNavn(dag)} får aftensmad${dag < næsteUge(this._iDag(), this._retter())[0] ? ' – tryk Lav ny plan nu' : ''}`); return; }
      if (d.dagfra) { const fri = (this._st().uden_ret || {})[d.dagfra]; return this._ok(this._kald('planvalg', {dag: d.dagfra, grund: fri ? '' : 'ingen'})); }
      if (d.ugevalg) { const [uge, uge_valg] = d.ugevalg.split('|');
        if (await this._ok(this._kald('planvalg', {uge, uge_valg}))) this._toast(uge_valg === 'ferie' ? 'Ferie – der laves ingen madplan i ugen' : this._st().afventer ? 'Gemt – gælder den plan, der venter' : !new Date().getDay() && new Date().getHours() >= 7 ? 'Gemt – tryk Lav ny plan nu under Ugeplan' : 'Gemt – planen laves søndag kl. 7'); return; }
      if (d.hvem) return this._hvemArk(d.hvem);
      if (d.afmeld) { const [iso, id, med] = d.afmeld.split('|');
        if (!await this._ok(this._kald('afmeld', {person: id, dato: iso, spiser_med: med === '1'}))) return;
        const f = this._hv(iso)?.folk.find(x => x[0] === id); if (f) f[2] = med === '1'; // vises med det samme – status følger lige efter
        return this._hvemArk(iso); }
      if (d.bytret) { this.S.aendring = ''; return this._bytRet(d.bytret); }
      if (d.retret) { const r = this.L.retter.find(x => x.uid === d.retret); if (!r) return;
        return this._ark(`<p class="dag">${esc(r.summary.split(' - ')[0])}</p><h2>Ret ${esc(r.summary.split(' - ').slice(1).join(' - '))}</h2><p class="dæmp">Skriv, hvad der skal ændres. AI'en beholder retten og retter kun det.</p>
          <form class="felt" data-form="retret" data-uid="${esc(r.uid)}"><input name="aendring" placeholder="Fx uden rødkål" aria-label="Hvad skal ændres" maxlength="160" required><button class="knap">Ret retten</button></form><button class="knap sek" data-luk>Annullér</button>`, 'Ret retten'); }
      if (d.brug !== undefined) return this._gemForslag();
      if (d.andet) { this._nr = (this._nr || 0) + 1; return this._bytRet(d.andet, this.S.aendring); }
      if (d.bytdag) return this._bytDag(d.bytdag);
      if (d.bytmed) { this._luk(); if (!await this._ok(this._kald('byt_dage', {dag_a: d.bytmed, dag_b: d.med}))) return; return this._toast(`${d.bytmed} og ${d.med.toLowerCase()} er byttet`, () => this._kald('byt_dage', {dag_a: d.bytmed, dag_b: d.med})); }
      if (d.gaester) return this._gaester(d.gaester);
      if (d.gs) { this.S.g[d.gs] = Math.max(0, this.S.g[d.gs] + Number(d.d)); return this._gaester(this.S.g.uid, true); }
      if (d.gemg !== undefined) return this._gemGaester();
      if (d.fortrydret !== undefined) return this._fortrydRet();
    }
    async _send(form) {
      const fd = Object.fromEntries(new FormData(form)), hvad = form.dataset.form;
      if (hvad === 'sprang') {
        const retter = this._retter().filter(r => this.S.sprang?.[r.uid]), fd2 = new FormData(form), hjemme = [], udloeb = {};
        for (const [k, x] of fd2) if (k[0] === 'h') { const dd = fd2.get('d' + k.slice(1)); if (dd) { hjemme.push(x); udloeb[x.replace(/\s*\d.*$/, '')] = dd; } }  // kød uden dato er kasseret
        if (await this._svar({ikke: retter.map(r => r.summary.split(' - ')[0].replace(/^Næste /, '').toLowerCase()), hjemme, udloeb})) this.S.sprang = {};
        return this._vis(); }
      if (hvad === 'svar') { if (!fd.svar.trim()) return; if (await this._svar({svar: fd.svar})) form.reset(); return; }
      if (hvad === 'tabs_koebt' || hvad === 'tabs_saet') {
        const n = Number(fd.antal); if (fd.antal === '' || !Number.isInteger(n) || n < (hvad === 'tabs_saet' ? 0 : 1)) return;
        if (!await this._ok(this._kald(hvad, {antal: n}))) return;
        this._luk(); form.reset(); return this._toast(hvad === 'tabs_koebt' ? `${n} opvasketabs lagt til` : `Opvasketabs: ${n} i skabet`);
      }
      if (hvad === 'vare') { const v = fd.vare.trim(); if (!v) return; form.reset(); if (!await this._todo('add_item', LISTE.indkob, {item: v[0].toUpperCase() + v.slice(1)})) form.vare.value = v; return; }
      if (hvad === 'planvalg') { const laas = (fd.laas || '').split(',').map(x => x.trim()).filter(Boolean);
        if (laas.length > 3) return this._toast('Højst 3 låste varer');
        if (await this._ok(this._kald('planvalg', {laas, spar: fd.spar === 'on'}))) this._toast('Gemt – bruges i næste plan'); return; }
      if (hvad === 'rester') { if (await this._ok(this._kald('gem_rester', {tekst: fd.tekst || ''}))) this._toast('Gemt – det bruges i næste plan'); return; }
      if (hvad === 'lagerny') { const sted = form.dataset.sted, navn = (fd.navn || '').trim(); if (!navn) return;
        const ok = sted === 'faste' ? await this._ok(this._kald('basisvare', {handling: 'tilfoej', navn, liste: 'faste', uger: Number(fd.uger) || 0}))
          : sted === 'basis' ? await this._ok(this._kald('basisvare', {handling: 'tilfoej', navn, status: fd.status || 'hjemme'}))
          : await this._ok(this._kald('lager_tilfoej', {navn, sted, ...(fd.maengde ? {maengde: fd.maengde} : {}), ...(sted === 'fryser' ? {optoening: fd.optoening, antal: Math.min(20, Math.max(1, Number(fd.antal) || 1))} : {}),
            ...(sted !== 'fryser' && fd.udloeb ? {udloeb: fd.udloeb} : {})}));
        if (!ok) return; this.S.lsøg = ''; this._luk(); this._vis(); return this._toast(sted === 'fryser' && Number(fd.antal) > 1 ? `${fd.antal} pakker ${navn} er lagt i fryseren` : `${navn} er skrevet ind`); }
      if (hvad === 'lagerret') { const navn = (fd.navn || '').trim(); if (!navn) return;
        const data = {uid: form.dataset.uid, navn, maengde: fd.maengde || '', sted: fd.sted, ...(fd.sted === 'fryser' ? {optoening: fd.optoening} : fd.sted !== 'krydderi' ? {udloeb: fd.udloeb || null} : {})};  // tom dato = datoen fjernes
        if (!await this._ok(this._kald('lager_ret', data))) return; this._luk(); return this._toast(`${navn} er rettet`); }
      if (hvad === 'retret') { const ae = (fd.aendring || '').trim(); if (!ae) return; this.S.aendring = ae; this._nr = (this._nr || 0) + 1; return this._bytRet(form.dataset.uid, ae); }
      if (hvad === 'bomdoeb') { const navn = (fd.navn || '').trim(); if (!navn) return; if (!await this._ok(this._kald('basisvare', {handling: 'omdoeb', id: form.dataset.bid, navn}))) return; this._luk(); return; }
      if (hvad === 'vaegt') { const kg = Number(String(fd.kg).replace(',', '.')); if (!(kg > 30 && kg < 300)) return this._fejl('Skriv vægten i kg, fx 82,4');
        if (!await this._ok(this._kald('registrer_vaegt', {person: form.dataset.person, kg}))) return; form.reset(); return this._toast('Vejning registreret'); }
      if (hvad === 'enret') { const nr = this._enNr = (this._enNr || 0) + 1; this.S.enret = '<p class="dæmp">AI\'en tænker …</p>'; this._vis();
        const r = await this._kald('en_ret', {har: fd.har || '-', ...(fd.oenske ? {oenske: fd.oenske} : {})}, true).catch(() => null);
        if (nr !== this._enNr) return;
        this.S.enret = r ? `<div class="kort rav" style="margin-top:12px"><p class="stor">${esc(r.navn)}</p><p class="dæmp">${esc(r.tid)}${r.mangler.length ? ' · mangler: ' + esc(r.mangler.join(', ')) : ' · I har det hele'}</p>
          <ul>${r.ingredienser.map(i => `<li>${esc(i)}</li>`).join('')}</ul><ol>${r.trin.map(t => `<li>${esc(t)}</li>`).join('')}</ol></div>` : ''; this._vis(); }
    }
    async _bytRet(uid, ae = '') {
      const r = this.L.retter.find(x => x.uid === uid); if (!r) return; const dag = r.summary.split(' - ')[0];
      const hoved = `<p class="dag">${esc(dag)} · ${ae ? 'ret: ' + esc(ae) : 'i stedet for'}</p><h2>${esc(r.summary.split(' - ').slice(1).join(' - '))}</h2>`, titel = ae ? 'Ret retten' : 'Byt ret';
      this._ark(`${hoved}<p class="dæmp">${ae ? "AI'en retter retten …" : "AI'en finder en anden ret med det, I har …"}</p>`, titel);
      const nr = this._nr;
      const f = await this._kald('foreslaa_ret', {dag, ...(ae ? {aendring: ae} : {})}, true).catch(() => null);
      if (nr !== this._nr || !this.R.querySelector('.ark')) return;  // arket er lukket eller et nyt forslag er bedt om
      if (!f) return this._luk();
      this.S.forslag = {dag, gammel: r, f};
      this._ark(`${hoved}
        <div class="kort rav" style="padding:14px 16px"><p class="dag" style="color:var(--tu)">Forslag</p><p class="stor">${esc(f.navn)}</p>
        <p class="dæmp" style="margin:0">${minutter(felter(f.beskrivelse)['SAMLET TID'])} min · ${f.mangler.length ? 'skal købes: ' + esc(f.mangler.join(', ')) : 'I har det hele'}</p></div>
        <div class="knapper"><button class="knap" data-brug>Brug forslaget</button><button class="knap sek" data-andet="${esc(uid)}">${ae ? 'Prøv igen' : 'Prøv et andet'}</button><button class="knap sek" data-luk>Annullér</button></div>`, titel);
    }
    // Drop dagens ret: købte varer bliver hjemme (og kommer med i næste plan); kun det, der ikke er købt og kun bruges her, kommer af listen
    _drop(uid) {
      const r = this.L.retter.find(x => x.uid === uid); if (!r) return; this.S.dropUid = uid;
      const d = r.due.slice(0, 10), navn = r.summary.split(' - ').slice(1).join(' - '), koed = KØD.test(felter(r.description).ingredienser.join(' '));
      const rester = this._retter().filter(x => x.status === 'completed' && x.due.slice(0, 10) < d && (fraIso(d) - fraIso(x.due.slice(0, 10))) / 864e5 <= 2);
      const rest = this.S.dropRest;
      this._ark(`<p class="dag">${esc(pæn(d))}</p><h2>Laver I ikke ${esc(navn)}?</h2><p class="dæmp">Retten fjernes. Varer, der kun skulle bruges her og ikke er købt, kommer af indkøbslisten. Det købte kommer med i næste plan, og I får et forslag til, hvad det kan bruges til.</p>
        ${rester.length ? `<p class="dæmp" style="margin:10px 0 4px">Spiser I rester i stedet?</p><div class="valg">${['', ...rester.map(x => x.summary.split(' - ').slice(1).join(' - '))].map(x => `<button class="${(rest || '') === x ? 'on' : ''}" data-droprest="${esc(x)}">${x ? 'Rester af ' + esc(x) : 'Nej'}</button>`).join('')}</div>
          ${rest ? `<label class="dæmp" style="display:block;margin:8px 0">Ca. portioner tilbage <input type="number" min="1" max="30" value="${this.S.dropPort || 2}" data-dropport style="width:70px"></label>` : ''}` : ''}
        ${koed ? `<label class="dæmp" style="display:block;margin:10px 0">Sidste dag for kødet/fisken <input type="date" data-dropdato value="${esc(this.S.dropDato || '')}"></label><p class="dæmp" style="margin:0">Uden dato: læg det i fryseren.</p>` : ''}
        <div class="knapper"><button class="knap" data-dropja="${esc(uid)}">Drop retten</button><button class="knap sek" data-luk>Annullér</button></div>`, 'Drop retten');
    }
    async _dropJa(uid) {
      const r = this.L.retter.find(x => x.uid === uid); if (!r) return this._luk();
      const dag = r.summary.split(' - ')[0], andre = this._retter().filter(x => x.uid !== uid && x.status === 'needs_action');
      const fjern = this._kunTil(r, andre);
      const dato = this.R.querySelector('[data-dropdato]')?.value, port = Number(this.R.querySelector('[data-dropport]')?.value) || undefined, rest = this.S.dropRest;
      this._ark(`<h2>Dropper retten …</h2><p class="dæmp">AI'en finder et forslag til de købte varer.</p>`, 'Drop retten');
      const res = await this._kald('drop_ret', {dag, uid, fjern: fjern.map(i => i.uid), ...(dato ? {udloeb: dato} : {}), ...(rest ? {rest, portioner: port} : {})}, true).catch(() => null);
      this.S.dropRest = this.S.dropDato = ''; if (!res) return this._luk();
      const senere = andre.filter(x => x.due.slice(0, 10) > r.due.slice(0, 10) && !gaester(x.description));
      this._ark(`<p class="dag">Droppet</p><h2>${esc(r.summary.split(' - ').slice(1).join(' - '))}</h2>${res.rest ? `<p class="stor">${esc(res.rest)}</p>` : ''}
        <div class="kort rav" style="padding:14px 16px"><p class="dag" style="color:var(--tu)">Forslag</p><p class="stor">${esc(res.forslag)}</p></div>
        ${res.koed_uden_dato ? '<p class="dæmp">Læg kødet eller fisken i fryseren, og skriv det på Lager, så kommer det med i en senere plan.</p>' : ''}
        ${senere.length ? `<p class="dæmp" style="margin:10px 0 4px">Vil I bytte en senere ret, så de købte varer bliver brugt?</p><div class="valg">${senere.map(x => `<button data-bytret="${esc(x.uid)}">${esc(x.summary)}</button>`).join('')}</div>` : ''}
        <button class="knap sek" data-luk>Færdig</button>`, 'Drop retten');
    }
    async _gemForslag() {
      const {dag, gammel, f} = this.S.forslag, andre = this._retter().filter(x => x.uid !== gammel.uid && x.status === 'needs_action');
      const fjern = this._kunTil(gammel, [...andre, {summary: `${dag} - ${f.navn}`, description: f.beskrivelse}]);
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
      const port = r => this._hv((r?.due || '').slice(0, 10))?.port, p0 = port(this._retter().find(r => r.summary.startsWith(dag + ' - ')));
      // ikke med gæster, og ikke til en dag, hvor et andet antal spiser med (retten er skrevet til sin dag)
      const andre = this._retter().filter(r => r.status === 'needs_action' && !gaester(r.description) && port(r) === p0).map(r => r.summary.split(' - ')[0]).filter(x => x !== dag && DAGE.includes(x));
      this._ark(`<h2>Byt ${esc(dag.toLowerCase())} med …</h2><div class="valg">${andre.map(a => `<button data-bytmed="${esc(dag)}" data-med="${esc(a)}">${esc(a)}: ${esc(kort(this._retter().find(r => r.summary.startsWith(a + ' - '))))}</button>`).join('') || '<p class="dæmp">Ingen andre dage kan byttes.</p>'}</div>
        <button class="knap sek" data-luk>Annullér</button>`, 'Byt dag');
    }
    // Hvem spiser med (modulet): dagens portioner til gæsteregningen, og hvem der spiser med
    _hv(iso) { const st = this._st(); return (st.moduler || []).includes('hvem') && st.hvem?.[iso] || null; }
    _grund(r) { return Number(this._st().ret_port?.[r.uid]) || Number(this._hv((r.due || '').slice(0, 10))?.port) || GRUND; } // portionerne, retten er skrevet til
    _kun(iso) { const h = this._hv(iso), med = h ? h.folk.filter(f => f[2]) : []; if (!h || med.length === h.folk.length) return '';
      return `<p class="mpk">${ik('mdi:account-multiple-outline')} ${med.length ? 'Kun ' + esc(med.map(f => f[1]).join(', ')) : 'Ingen spiser med'}</p>`; }
    _hvemKnapper(iso) { const h = this._hv(iso); if (!h) return '';
      const GR = {fast: 'fast fravær', kalender: 'kalender', valgt: 'valgt'};
      return `<p class="dæmp" style="margin:8px 0 6px">Hvem spiser med? Tryk for at skifte.</p><div class="lfaner">${h.folk.map(([id, navn, med, g]) =>
        `<button class="${med ? 'on' : ''}" aria-pressed="${!!med}" data-afmeld="${esc(iso)}|${esc(id)}|${med ? 0 : 1}">${esc(navn)}<small>${med ? 'spiser med' : 'ikke med'}${g ? ' · ' + GR[g] : ''}</small></button>`).join('')}</div>`; }
    _hvemArk(iso) { const r = this._retter().find(x => (x.due || '').slice(0, 10) === iso);
      this._ark(`<h2>Hvem spiser med ${esc(dagNavn(iso).toLowerCase())} ${fraIso(iso).getDate()}/${fraIso(iso).getMonth() + 1}</h2>
        <p class="dæmp" style="margin:0">${r ? 'Retten og indkøbet er allerede lavet og ændres ikke. Lav lidt mindre – eller tryk Byt ret for en ny ret til dem, der spiser med.' : 'Næste plan laver retten og indkøbet til dem, der spiser med.'}</p>
        ${this._hvemKnapper(iso)}<button class="knap sek" data-luk>Luk</button>`, 'Hvem spiser med'); }
    _gaester(uid, igen) {
      const r = this.L.retter.find(x => x.uid === uid); if (!r) return;
      if (!igen) { const g = gaester(r.description) || [0, 0]; this.S.g = {uid, v: g[0], b: g[1]}; }
      const g = this.S.g, dag = r.summary.split(' - ')[0], m = medGaester(r.description, felter(r.description).navn.replace(/ \(med gæster.*\)$/, ''), dag, g.v, g.b, this._grund(r));
      this._ark(`<h2>Gæster ${esc(dag.toLowerCase())}</h2><p class="dæmp" style="margin:0">${esc(kort(r))} · mængderne regnes op, og det ekstra kommer på indkøbslisten.</p>
        <div class="step"><span>Ekstra voksne</span><div><button data-gs="v" data-d="-1" aria-label="Færre voksne">−</button><output>${g.v}</output><button data-gs="v" data-d="1" aria-label="Flere voksne">+</button></div></div>
        <div class="step"><span>Ekstra børn</span><div><button data-gs="b" data-d="-1" aria-label="Færre børn">−</button><output>${g.b}</output><button data-gs="b" data-d="1" aria-label="Flere børn">+</button></div></div>
        ${m ? `<p class="dæmp" style="margin:0">${m.koeb.length ? 'Kommer på listen: ' + esc(m.koeb.map(k => k.replace(/\s*\(gæster.*\)/, '')).join(', ')) : 'Intet ekstra at købe.'}</p>` : '<p class="fejl">Opskriften mangler ingredienser eller trin, så den kan ikke regnes om.</p>'}
        <div class="knapper">${m ? '<button class="knap" data-gemg>Gem</button>' : ''}<button class="knap sek" data-luk>Annullér</button></div>`, 'Gæster');
    }
    async _gemGaester() {
      const g = this.S.g, r = this.L.retter.find(x => x.uid === g.uid), dag = r.summary.split(' - ')[0], navn = felter(r.description).navn.replace(/ \(med gæster.*\)$/, '');
      const m = medGaester(r.description, navn, dag, g.v, g.b, this._grund(r)); if (!m) return;
      const gl = this.L.indkob.filter(x => x.description === 'AI-INDKOB' && x.summary.toLowerCase().includes(`(gæster ${dag.toLowerCase()})`));
      const købt = gl.filter(x => x.status === 'completed').map(x => del(x.summary)[0]);
      this._luk();
      if (!await this._ok(this._kald('gem_ret', {dag, uid: r.uid, navn: r.summary.split(' - ').slice(1).join(' - '), beskrivelse: m.beskrivelse,
        tilfoej: m.koeb.filter(k => !købt.includes(del(k)[0])), fjern: gl.filter(x => x.status === 'needs_action').map(x => x.uid)}))) return;
      this._toast(g.v || g.b ? `${dag} er regnet om til ${gTekst(g.v, g.b)} ekstra` : `${dag} er uden gæster igen`);
    }
  }
  const kort = r => r ? r.summary.split(' - ').slice(1).join(' - ').split(' med ')[0] : '';
  Object.assign(PHomeMadplanPanel, {varenavn, udenMængde, mængdeAf, naar, kurPortioner, afdeling, bedsteTilbud, medGaester, gaester, brugesPaa, spørgUge, ventUge, planDage, felter, hvorfor, lagerSted, laesTilbud, gengangere, paaTilbud, næsteUge, butikAf, udenButik, pakning, pakTekst, fedMængde, setGrund: g => { GRUND = g; }});
  if (!customElements.get('phome-madplan-panel')) customElements.define('phome-madplan-panel', PHomeMadplanPanel);
})();
