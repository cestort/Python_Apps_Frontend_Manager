// Mediciones de criterios de UX sobre una página ya pintada. Se inyecta con Playwright y devuelve hallazgos.
// Cada hallazgo: {regla, firma, detalle, zona, selector, texto, id_elemento, exento, …}. La firma (etiqueta + clases)
// sirve para agrupar por causa; id_elemento (selector único + texto normalizado) identifica el elemento entre dos
// mediciones aunque cambie de zona o de clases.
//
// Además de los hallazgos devuelve:
//   agregado      [regla, firma, zona, n, ejemplo]: el recuento COMPLETO por regla, firma y zona (sin tope);
//                 los totales salen de aquí. «hallazgos» lleva como mucho cfg.tope casos por regla (0 = todos).
//   noEvaluables  [regla, firma, zona, motivo, n, ejemplo]: casos que la regla no pudo juzgar (fondo desconocido,
//                 texto de SVG o de un lienzo, diálogos cerrados al cargar…). No cumplen ni fallan: si desaparecen
//                 hallazgos y aparecen no evaluables, no es mejora.
//   exentos       {regla: n}: casos dentro de aria-hidden="true" o inert que no cuentan en reglas de lector de
//                 pantalla y teclado. Las visuales sí los cuentan.
//   exentosAgregado [regla, firma, zona, motivo, n] y exentosCasos (con tope): todos los exentos con su motivo
//                 («aria-hidden», «inert», «búsqueda»).
//   pendientesAX  botones y enlaces que parecen no tener nombre: auditar.py pide su nombre al árbol de accesibilidad
//                 de Chromium (CDP) y solo los que siguen sin nombre son B2b. Llevan data-ux-b2b.
//   dialogos      con cfg.abrir_dialogos, los diálogos cerrados al cargar (marcados con data-ux-dialogo) para que
//                 auditar.py los abra y los mida; sin la opción, su contenido cuenta como no evaluable.
//
// cfg.modo: "pagina" (por defecto), "dialogo" (solo lo que hay dentro de cfg.raiz, ya abierto) o "cerrado" (cuenta
// lo de dentro de cfg.raiz como no evaluable).
(cfg) => {
  cfg = cfg || {};
  // Lo que cambia de un proyecto a otro lo da el adaptador (SELECTORES); estos valores cubren los frameworks comunes.
  const PRINCIPAL_HABITUAL = ".btn-primary,.btn--primary,.button--primary,.button-primary,.is-primary,[data-variant=primary]";
  const comoSelector = (v) => Array.isArray(v) ? v.filter(Boolean).join(",") : v;
  const principalDeclarado = comoSelector(cfg.principal);
  cfg = Object.assign({
    buscable: "[data-searchable],.select2-hidden-accessible,.tomselected,.choices__input,.chosen-select",
    bloque: "dialog,form,.card,.panel,article,section,main",
  }, cfg);
  cfg.principal = principalDeclarado || PRINCIPAL_HABITUAL;
  cfg.buscable = comoSelector(cfg.buscable);
  cfg.bloque = comoSelector(cfg.bloque);
  const MODO = cfg.modo || "pagina";
  const RAIZ = (MODO !== "pagina" && cfg.raiz && document.querySelector(cfg.raiz)) || document.body;
  const enPagina = MODO === "pagina";
  const H = [];
  // tope de casos detallados por regla y página (0 = sin tope). Los totales no dependen de él.
  const TOPE = (cfg.tope === undefined || cfg.tope === null) ? 80 : cfg.tope;
  const cuenta = {};
  const agregado = new Map();
  const noEval = new Map();
  const exentos = {};
  const exentosAgregado = new Map();
  const exentosCasos = [];
  const cuentaExentos = {};
  // ZONAS del adaptador ({nombre: selector}): cada hallazgo dice en qué zona cae (un dibujo de ejemplo, una vista previa
  // de otro medio…), para separar después lo que es interfaz de lo que la imita
  const zonas = Object.entries(cfg.zonas || {});
  const zonaDe = (el) => { for (const [n, sel] of zonas) { try { if (el && el.closest && el.closest(sel)) return n; } catch (e) {} } return ""; };
  const firma = (el) => {
    if (!el || !el.tagName) return "";
    const cls = (typeof el.className === "string" ? el.className : "").trim().split(/\s+/).filter(Boolean).slice(0, 3).join(".");
    return el.tagName.toLowerCase() + (cls ? "." + cls : "");
  };

  // --- Identificador estable del elemento (contrato con resumen.py --comparar): un selector único que no usa clases
  // ni la zona, más su texto normalizado (el visible, no el aria-label: así no cambia cuando un arreglo le pone nombre).
  // El selector se ancla en el ancestro más cercano con un id estable y baja por etiqueta: «tag:nth-of-type(k)», o
  // «tag[name=…]» / «a[href=…]» si ese atributo es único entre sus hermanos. Así una etiqueta <label> nueva delante de
  // un campo, o un enlace de salto al principio de <body>, no cambian los ids de los hermanos de otra etiqueta.
  const idGenerado = /^(ember\d|react-|radix-|headlessui-|:r|mui-|tooltip\d|popover\d|bs-|apexcharts|SvgjsG|SvgjsSvg|chart-?\d|echarts|highcharts-)|[0-9a-f]{10,}|\d{6,}/i;
  const idUnico = new Map();
  const esIdEstable = (id) => {
    if (!id || idGenerado.test(id)) return false;
    if (!idUnico.has(id)) { let n = 0; try { n = document.querySelectorAll("#" + CSS.escape(id)).length; } catch (e) {} idUnico.set(id, n === 1); }
    return idUnico.get(id);
  };
  const selMemo = new WeakMap();
  const selectorDe = (el) => {
    if (!el || el.nodeType !== 1) return "";
    if (selMemo.has(el)) return selMemo.get(el);
    let s;
    if (el === document.documentElement) s = "html";
    else if (el === document.body) s = "body";
    else if (el.id && esIdEstable(el.id)) s = "#" + CSS.escape(el.id);
    else {
      const tag = el.tagName.toLowerCase();
      const padre = el.parentElement;
      const hermanos = padre ? [...padre.children].filter((x) => x.tagName === el.tagName) : [el];
      let seg = "";
      for (const at of (tag === "a" ? ["href", "name"] : ["name"])) {
        const v = el.getAttribute(at);
        if (v && v.length < 120 && hermanos.filter((x) => x.getAttribute(at) === v).length === 1) { seg = tag + "[" + at + '="' + CSS.escape(v) + '"]'; break; }
      }
      if (!seg) seg = tag + ":nth-of-type(" + (hermanos.indexOf(el) + 1) + ")";
      s = (padre ? selectorDe(padre) + " > " : "") + seg;
    }
    selMemo.set(el, s);
    return s;
  };
  const PUA = /[-​-‍⁠﻿]|[\uDB80-\uDBFF][\uDC00-\uDFFF]/g;
  const limpio = (s) => (s || "").replace(PUA, "").replace(/\s+/g, " ").trim();
  const textoDe = (el) => {
    if (!el || !el.tagName || el === document.body || el === document.documentElement) return "";
    if (/^(INPUT|SELECT|TEXTAREA)$/.test(el.tagName)) {
      return limpio(el.getAttribute("name") || el.getAttribute("placeholder") || el.getAttribute("type") || el.tagName.toLowerCase()).slice(0, 60);
    }
    const tc = el.textContent || "";
    return limpio(tc.length > 2000 ? tc.slice(0, 200) : (el.innerText || tc)).slice(0, 60);
  };
  const identidad = (el) => { const s = selectorDe(el), t = textoDe(el); return { selector: s, texto: t, id_elemento: s + " | " + t }; };

  // aria-hidden="true" e inert: fuera del árbol de accesibilidad. No cuentan en las reglas de lector de pantalla y
  // teclado (SOLO_AT); con inert, tampoco en las de puntero (no se puede pulsar). Las visuales sí cuentan.
  // identificadores enteros: F14 (borde de campo) y F15 empiezan por «F1» y no son de lector de pantalla
  const SOLO_AT = /^(F1[b-e]?|B2b|N8|B10[bc]?)_/;
  const SOLO_PUNTERO = /^(B3|F15)_/;
  const motivoFueraDeAT = (el) => {
    if (!el || !el.closest) return "";
    // en modo diálogo el propio diálogo se abrió a la fuerza: su aria-hidden de cerrado no cuenta
    if (el.closest("[inert]")) return "inert";
    if (el.closest('[aria-hidden="true"]')) return "aria-hidden";
    return "";
  };
  const inerte = (el) => !!(el && el.closest && el.closest("[inert]"));
  const etiquetaDialogo = cfg.etiqueta_dialogo || null;
  // extra: campos propios del caso (etiqueta_no_visible, origen_clic, control_dentro…); extra.exento: el caso no cuenta
  // por ese motivo (p. ej. «búsqueda») y va a exentos con él.
  const add = (regla, el, detalle, extra) => {
    let motivo = (SOLO_AT.test(regla) && motivoFueraDeAT(el)) || (SOLO_PUNTERO.test(regla) && inerte(el) && "inert") || (extra && extra.exento) || "";
    const f = firma(el), z = zonaDe(el);
    if (motivo) {
      if (motivo === "aria-hidden" || motivo === "inert") exentos[regla] = (exentos[regla] || 0) + 1;
      const k = [regla, f, z, motivo].join("\u0001");
      const a = exentosAgregado.get(k);
      if (a) a[4]++; else exentosAgregado.set(k, [regla, f, z, motivo, 1]);
      cuentaExentos[regla] = (cuentaExentos[regla] || 0) + 1;
      if (!TOPE || cuentaExentos[regla] <= TOPE) {
        const x = Object.assign({ regla, firma: f, detalle, zona: z }, identidad(el), extra || {}, { exento: motivo });
        if (etiquetaDialogo) x.dialogo = etiquetaDialogo;
        exentosCasos.push(x);
      }
      return;
    }
    const k = regla + "\u0001" + f + "\u0001" + z;
    const a = agregado.get(k);
    if (a) a[3]++; else agregado.set(k, [regla, f, z, 1, detalle]);
    cuenta[regla] = (cuenta[regla] || 0) + 1;
    if (TOPE && cuenta[regla] > TOPE) return;
    const x = Object.assign({ regla, firma: f, detalle, zona: z }, identidad(el), extra || {}, { exento: null });
    if (etiquetaDialogo) x.dialogo = etiquetaDialogo;
    H.push(x);
  };
  // un caso que la regla no puede juzgar, con su motivo
  // Un aviso a confirmar (B10b, B10c): no es un hallazgo y no cuenta en las cifras de hallazgos. Va aparte, con su
  // identificador, para que alguien lo pruebe con el teclado. Dentro de aria-hidden o inert no se avisa.
  const avisosAgregado = new Map();
  const avisosCasos = [];
  const cuentaAvisos = {};
  const aviso = (regla, el, detalle, extra) => {
    if (SOLO_AT.test(regla) && motivoFueraDeAT(el)) return;
    const f = firma(el), z = zonaDe(el), k = regla + "\u0001" + f + "\u0001" + z;
    const a = avisosAgregado.get(k);
    if (a) a[3]++; else avisosAgregado.set(k, [regla, f, z, 1, detalle]);
    cuentaAvisos[regla] = (cuentaAvisos[regla] || 0) + 1;
    if (TOPE && cuentaAvisos[regla] > TOPE) return;
    const x = Object.assign({ regla, firma: f, detalle, zona: z }, identidad(el), extra || {}, { exento: null, aviso: true });
    if (etiquetaDialogo) x.dialogo = etiquetaDialogo;
    avisosCasos.push(x);
  };
  const ne = (regla, el, motivo, detalle) => {
    const f = firma(el), z = zonaDe(el), k = [regla, f, z, motivo].join("\u0001");
    const a = noEval.get(k);
    if (a) a[4]++; else noEval.set(k, [regla, f, z, motivo, 1, detalle || ""]);
  };
  const visible = (el) => {
    if (!el.checkVisibility || !el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) return false;
    const r = el.getBoundingClientRect();
    return r.width > 0 && r.height > 0;
  };
  // oculto a la vista aunque esté en el árbol de accesibilidad: visually-hidden, sr-only, fuera de la pantalla
  const recortado = (n) => {
    const r = n.getBoundingClientRect();
    if (r.width <= 2 || r.height <= 2) return true;
    if (r.right < -500 || r.bottom < -500 || r.left > innerWidth + 5000) return true;
    const s = getComputedStyle(n);
    if (/rect\(\s*0(px)?[\s,]+0(px)?[\s,]+0(px)?[\s,]+0(px)?\s*\)/.test(s.clip || "")) return true;
    if (/inset\(\s*50%/.test(s.clipPath || "")) return true;
    return false;
  };
  // ¿tiene `n` texto que se vea? (para etiquetas: se excluye el propio campo si va dentro)
  const textoALaVista = (n, excluir) => {
    if (!n || !visible(n)) return false;
    const w = document.createTreeWalker(n, NodeFilter.SHOW_TEXT);
    for (let t = w.nextNode(); t; t = w.nextNode()) {
      if (!t.nodeValue.trim() || (excluir && excluir.contains(t))) continue;
      let ok = true;
      for (let p = t.parentElement, i = 0; p && i < 8; p = p.parentElement, i++) {
        if (!visible(p) || recortado(p)) { ok = false; break; }
        if (p === n) break;
      }
      if (ok) return true;
    }
    return false;
  };

  // --- Color: se normaliza cualquier notación pintándola en un lienzo.
  const lienzo = document.createElement("canvas");
  lienzo.width = lienzo.height = 1;
  const ctx = lienzo.getContext("2d", { willReadFrequently: true });
  const cache = new Map();
  const rgba = (c) => {
    if (cache.has(c)) return cache.get(c);
    ctx.clearRect(0, 0, 1, 1);
    ctx.fillStyle = "#000";
    ctx.fillStyle = c;
    ctx.fillRect(0, 0, 1, 1);
    const d = ctx.getImageData(0, 0, 1, 1).data;
    const v = [d[0], d[1], d[2], d[3] / 255];
    cache.set(c, v);
    return v;
  };
  const sobre = (a, b) => { // a (con alfa) encima de b (opaco)
    const k = a[3];
    return [a[0] * k + b[0] * (1 - k), a[1] * k + b[1] * (1 - k), a[2] * k + b[2] * (1 - k), 1];
  };
  const lum = (c) => {
    const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]);
  };
  const razon = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const hex = (c) => "#" + c.slice(0, 3).map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");
  const puro = (c) => c[3] === 1 && ((c[0] === 0 && c[1] === 0 && c[2] === 0) || (c[0] === 255 && c[1] === 255 && c[2] === 255));

  // Fondo efectivo: se componen los fondos de los antepasados. Si no se puede (imagen, degradado, desenfoque o ningún
  // fondo opaco), devuelve {motivo} en vez del color: el texto se mide después en píxeles o queda «no evaluable».
  const fondoDe = (el) => {
    const capas = [];
    let opacidad = 1;
    for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
      const s = getComputedStyle(n);
      if (s.backdropFilter && s.backdropFilter !== "none") return { motivo: "fondo desconocido: vidrio (backdrop-filter)" };
      if (s.backgroundImage !== "none") return { motivo: /gradient\(/.test(s.backgroundImage) ? "fondo desconocido: degradado" : "fondo desconocido: imagen" };
      opacidad *= parseFloat(s.opacity || "1");
      const c = rgba(s.backgroundColor);
      if (c[3] > 0) { capas.push(c); if (c[3] === 1) break; }
    }
    if (!capas.length || capas[capas.length - 1][3] !== 1) return { motivo: "fondo desconocido: ningún antepasado con fondo opaco" };
    let base = capas.pop();
    for (let i = capas.length - 1; i >= 0; i--) base = sobre(capas[i], base);
    return { color: base, opacidad };
  };

  // --- Diálogos cerrados al cargar (modales de Bootstrap, <dialog>, role=dialog): su contenido no está pintado, así
  // que ninguna regla lo juzga. Sin cfg.abrir_dialogos cuenta como no evaluable; con ella se marcan para abrirlos.
  const DIALOGO = "dialog,.modal,[role=dialog],[role=alertdialog],[aria-modal=true]";
  const MOTIVO_CERRADO = "dentro de un diálogo cerrado al cargar: no se abre para medir (auditar.py --abrir-dialogos)";
  const dialogos = [];
  let nCerrados = 0;
  const contarCerrado = (d, motivo) => {
    let n = 0;
    const w = document.createTreeWalker(d, NodeFilter.SHOW_TEXT);
    const vistosD = new Set();
    for (let t = w.nextNode(); t; t = w.nextNode()) {
      const p = t.parentElement;
      if (!p || t.nodeValue.trim().length < 2 || vistosD.has(p) || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|OPTION)$/.test(p.tagName)) continue;
      vistosD.add(p);
      ne(p.closest("button,.btn,[role=button]") ? "C2_contraste_boton" : "C1_contraste_texto", p, motivo, "«" + t.nodeValue.trim().slice(0, 30) + "»");
      n++;
    }
    for (const b of d.querySelectorAll("a[href],button,[role=button]")) { ne("B2b_boton_sin_nombre", b, motivo); n++; }
    for (const c of d.querySelectorAll("input:not([type=hidden]):not([type=submit]):not([type=button]),select,textarea")) { ne("F1_campo_sin_etiqueta", c, motivo); n++; }
    return n;
  };
  // Animaciones infinitas (marcadas con data-ux-anim por auditar.py al congelarlas): el contraste de su texto depende de
  // la fase. Con cfg.fases_animadas, el texto que cuelga de una animación infinita no se juzga aquí: va a «animados» con
  // su razón, y auditar.py lo vuelve a medir en otras fases (modo "fases") y se queda con la peor.
  const animados = [];
  const conFases = !!cfg.fases_animadas || MODO === "fases";
  if (MODO === "cerrado") {
    contarCerrado(RAIZ, cfg.motivo_cerrado || MOTIVO_CERRADO);
    return { hallazgos: [], cuenta: {}, agregado: [], noEvaluables: [...noEval.values()], exentos: {}, exentosAgregado: [], exentosCasos: [], pendientesAX: [], avisos: [], avisosCasos: [] };
  }
  if (enPagina) {
    const maxDialogos = cfg.max_dialogos === undefined ? 15 : cfg.max_dialogos;
    for (const d of document.body.querySelectorAll(DIALOGO)) {
      if (d.parentElement && d.parentElement.closest(DIALOGO)) continue;      // anidado: va con el de fuera
      if (visible(d)) continue;                                                // abierto: se mide con la página
      if (!(d.textContent || "").trim() && !d.querySelector("button,a[href],input,select,textarea")) continue;   // cascarón vacío
      nCerrados++;
      if (cfg.abrir_dialogos && dialogos.length < maxDialogos) {
        d.setAttribute("data-ux-dialogo", dialogos.length);
        dialogos.push({ k: dialogos.length, firma: firma(d), selector: selectorDe(d), texto: limpio((d.querySelector(".modal-title,h1,h2,h3,h4,h5") || {}).textContent || "").slice(0, 60) });
      } else {
        contarCerrado(d, cfg.abrir_dialogos ? MOTIVO_CERRADO.replace(" (auditar.py --abrir-dialogos)", "; pasa del tope de diálogos por página") : MOTIVO_CERRADO);
      }
    }
  }
  const enDialogoCerrado = (el) => enPagina && !!el.closest("[data-ux-dialogo]");

  // --- C1/C2 contraste, T1/T2 tamaños y familias, T5 mayúsculas, T6 interlineado, T4 ancho de renglón
  const tamanos = {}, familias = {};
  const tamanosZona = {};   // {zona: {px: n}}: los tamaños de lo que imita otra cosa, para contarlos aparte
  const vistos = new Set();
  const tw = document.createTreeWalker(RAIZ, NodeFilter.SHOW_TEXT);
  let sinFondo = 0, textoSvg = 0, lienzos = 0;
  // Texto y campos sobre imagen, degradado o desenfoque: aquí no se puede calcular su fondo. Se marcan para que
  // auditar.py los mida sobre los píxeles reales (pixeles.py). Lo que pase del tope queda «no evaluable».
  const TOPE_PIXELES = !enPagina ? 0 : (cfg.tope_pixeles === 0 ? Infinity : (cfg.tope_pixeles || 600));
  const aPixeles = { textos: [], campos: [] };
  const opacidadDe = (el) => { let o = 1; for (let n = el; n && n.nodeType === 1; n = n.parentElement) o *= parseFloat(getComputedStyle(n).opacity || "1"); return o; };
  const sinPixeles = (motivo) => enPagina ? motivo + "; pasa del tope de píxeles (" + TOPE_PIXELES + " por página)" : motivo + "; dentro de un diálogo abierto para medir (no se mide en píxeles)";
  for (let t = tw.nextNode(); t; t = tw.nextNode()) {
    const txt = t.nodeValue.trim();
    if (txt.length < 2) continue;
    const el = t.parentElement;
    if (!el || vistos.has(el) || /^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|OPTION)$/.test(el.tagName)) continue;
    vistos.add(el);
    if (MODO === "fases" && !el.closest("[data-ux-anim]")) continue;
    if (!visible(el) || enDialogoCerrado(el)) continue;
    const s = getComputedStyle(el);
    const px = parseFloat(s.fontSize);
    tamanos[px] = (tamanos[px] || 0) + 1;
    const zt = zonaDe(el);
    if (zt) { const tz = tamanosZona[zt] || (tamanosZona[zt] = {}); tz[px] = (tz[px] || 0) + 1; }
    const fam = s.fontFamily.split(",")[0].replace(/["']/g, "").trim();
    familias[fam] = (familias[fam] || 0) + 1;
    if (px < 11) add("T1b_letra_menor_11", el, px + "px «" + txt.slice(0, 30) + "»");
    // D5: una cifra de 5 o más dígitos sin separador de miles (no códigos: ni letras, guiones ni puntos pegados).
    // No depende del idioma: el separador correcto (espacio, punto o coma) lo dice el idioma de la interfaz.
    if (!el.closest("code,pre,kbd,samp,input,textarea") && /(^|[\s(])\d{5,}([\s),.;:%]|$)/.test(txt) && !/[A-Za-z_\-\/#]\d{5,}|\d{5,}[A-Za-z_\-\/#]/.test(txt)) add("D5_cifra_sin_millares", el, "«" + txt.slice(0, 30) + "»");
    if (s.textTransform === "uppercase" && txt.length > 45) add("T5_mayusculas_largas", el, txt.length + " car. «" + txt.slice(0, 40) + "»");
    const largo = el.innerText ? el.innerText.trim().length : txt.length;
    if (largo > 160) {
      const lh = parseFloat(s.lineHeight);
      if (lh && lh / px < 1.4) add("T6_interlineado_cuerpo", el, (lh / px).toFixed(2));
      const porRenglon = el.getBoundingClientRect().width / (px * 0.5);
      if (porRenglon > 95 && largo > porRenglon) add("T4_renglon_largo", el, Math.round(porRenglon) + " car./renglón");
    }
    if (el.closest(":disabled,[aria-disabled=true],[disabled]")) continue;
    const boton = el.closest("button,.btn,[role=button]");
    const reglaContraste = boton ? "C2_contraste_boton" : "C1_contraste_texto";
    // el texto de SVG pinta con fill, no con color: no se mide (ni con fondo conocido); se mira en captura
    if (el.closest("svg")) { textoSvg++; ne(reglaContraste, el, "texto de SVG (pinta con fill; se mira en captura)", "«" + txt.slice(0, 30) + "»"); continue; }
    const ct = rgba(s.color);
    if (ct[3] === 0) continue;   // texto transparente a propósito (botón ocupado)
    // C7 texto puro no necesita el fondo: basta el color del texto y la opacidad de sus antepasados. (Antes se saltaba
    // sobre vidrio o imagen y esos casos desaparecían: parecía una mejora y era ceguera.)
    if (!el.closest("button,.btn,svg") && puro([ct[0], ct[1], ct[2], ct[3] * opacidadDe(el)])) add("C7_texto_puro", el, hex(ct));
    const f = fondoDe(el);
    if (!f.color) {
      sinFondo++;
      if (aPixeles.textos.length < TOPE_PIXELES) {
        el.setAttribute("data-ux-px", aPixeles.textos.length);
        aPixeles.textos.push({ firma: firma(el), zona: zonaDe(el), texto: txt.slice(0, 30), color: ct, opacidad: opacidadDe(el), px,
                               grande: px >= 24 || (px >= 18.66 && parseInt(s.fontWeight, 10) >= 700),
                               boton: !!boton, motivo: f.motivo, ...identidad(el) });
      } else {
        ne(reglaContraste, el, sinPixeles(f.motivo), "«" + txt.slice(0, 30) + "»");
      }
      continue;
    }
    const c = [ct[0], ct[1], ct[2], ct[3] * f.opacidad];
    const tinta = sobre(c, f.color);
    const r = razon(tinta, f.color);
    const grande = px >= 24 || (px >= 18.66 && parseInt(s.fontWeight, 10) >= 700);
    if (conFases && el.closest("[data-ux-anim]")) {
      animados.push(Object.assign({ regla: reglaContraste, firma: firma(el), zona: zonaDe(el), razon: r, umbral: grande ? 3 : 4.5,
                                    detalle: r.toFixed(2) + ":1 " + hex(tinta) + " sobre " + hex(f.color) + " " + px + "px" }, identidad(el)));
      continue;
    }
    if (r < (grande ? 3 : 4.5)) {
      add(reglaContraste, el, r.toFixed(2) + ":1 " + hex(tinta) + " sobre " + hex(f.color) + " " + px + "px");
    }
  }
  if (MODO === "fases") return { animados };

  // --- Texto pintado en un lienzo (canvas: ECharts, Chart.js…): no hay nodos de texto que medir. Cada lienzo a la vista
  // cuenta como un no evaluable de C1: se mira en captura.
  for (const cv of RAIZ.querySelectorAll("canvas")) {
    if (!visible(cv) || enDialogoCerrado(cv)) continue;
    const r = cv.getBoundingClientRect();
    if (r.width * r.height < 2500) continue;
    lienzos++;
    ne("C1_contraste_texto", cv, "lienzo (canvas): el texto que pinta no se puede leer ni medir; se mira en captura", Math.round(r.width) + "×" + Math.round(r.height) + " px");
  }

  // --- C7 fondos puros (superficies grandes), E6 radios, E2 espacios fuera de escala; de paso, lo que tiene cursor de mano
  const radios = {}, espacios = { en: 0, fuera: 0, valores: {} };
  const conMano = [];
  for (const el of RAIZ.querySelectorAll("*")) {
    if (!visible(el) || enDialogoCerrado(el)) continue;
    const s = getComputedStyle(el);
    if (s.cursor === "pointer" && !(el.parentElement && getComputedStyle(el.parentElement).cursor === "pointer")) conMano.push(el);
    const r = el.getBoundingClientRect();
    const c = rgba(s.backgroundColor);
    if (r.width * r.height > 40000) {
      if (puro(c)) add("C7_fondo_puro", el, hex(c));
      else if (/gradient\(/.test(s.backgroundImage) && /rgb\(\s*(0,\s*0,\s*0|255,\s*255,\s*255)\s*\)/.test(s.backgroundImage)) {
        // un degradado con una parada negra o blanca pura: lo es o no según el punto; se mira en captura
        ne("C7_fondo_puro", el, "degradado con una parada negra o blanca pura", s.backgroundImage.slice(0, 60));
      }
    }
    const rad = s.borderTopLeftRadius;
    if (rad !== "0px" && r.width > 20) radios[rad] = (radios[rad] || 0) + 1;
    for (const p of ["paddingTop", "paddingLeft", "marginTop", "marginBottom", "rowGap", "columnGap"]) {
      const v = parseFloat(s[p]);
      if (!v || v < 0 || v > 96) continue;
      if (Math.abs(v - Math.round(v / 2) * 2) < 0.01 && (v % 4 === 0 || v <= 2 || v === 6 || v === 10 || v === 14)) espacios.en++;
      else { espacios.fuera++; espacios.valores[v] = (espacios.valores[v] || 0) + 1; }
    }
  }

  // --- Qué se pulsa con el ratón. Además de los controles, lo que tiene un manejador de clic:
  //   onclick (atributo o propiedad); @click / x-on:click / v-on:click (Alpine, Vue sin compilar); un oyente puesto con
  //   addEventListener (lo registra el guion que auditar.py inyecta antes de cargar: window.__uxOyentes); un manejador
  //   de jQuery propio o delegado con selector (jQuery._data). Con el oyente o el de jQuery hace falta además el cursor
  //   de mano (o ser un <a>): muchos contenedores escuchan clics sin ser pulsables (paran la propagación, cierran).
  const CONTROL_NATIVO = "a[href],button,input,select,textarea,summary,label,option";
  const ROL_CONTROL = "[role=button],[role=link],[role=tab],[role=menuitem],[role=menuitemcheckbox],[role=menuitemradio],[role=checkbox],[role=radio],[role=switch],[role=option],[role=treeitem]";
  const ATRIBUTO_CLIC = /^(@click|x-on:click|v-on:click)(\.|$)/;
  const MODIFICADOR_FUERA = /\.(outside|away)(\.|$)/;
  const reg = window.__uxOyentes || null;
  const oyente = (n) => !!(reg && reg.clic.has(n) && reg.clic.get(n).size);
  const jq = (window.jQuery && window.jQuery._data) ? window.jQuery : null;
  const clicables = new Map();   // el -> origen
  const delegadosJq = [];        // [ancestro, selector]
  const conJq = new Set();
  if (jq) {
    for (const n of [document, document.documentElement, ...document.body.querySelectorAll("*"), document.body]) {
      let ev = null;
      try { ev = jq._data(n, "events"); } catch (e) {}
      if (!ev || !ev.click) continue;
      for (const h of ev.click) { if (h.selector) delegadosJq.push([n, h.selector]); else conJq.add(n); }
    }
  }
  const mano = (el) => getComputedStyle(el).cursor === "pointer";
  for (const el of RAIZ.querySelectorAll("*")) {
    let origen = "";
    if (el.hasAttribute("onclick") || typeof el.onclick === "function") origen = "onclick";
    else {
      for (const a of el.attributes) if (ATRIBUTO_CLIC.test(a.name) && !MODIFICADOR_FUERA.test(a.name)) { origen = a.name.split(".")[0]; break; }
    }
    if (!origen && (oyente(el) || conJq.has(el)) && (el.tagName === "A" || mano(el))) origen = conJq.has(el) ? "jQuery" : "addEventListener";
    if (origen) clicables.set(el, origen);
  }
  for (const [n, sel] of delegadosJq) {
    let dentro = [];
    try { dentro = (n === document ? document : n).querySelectorAll(sel); } catch (e) { continue; }
    for (const el of dentro) if (!clicables.has(el) && RAIZ.contains(el)) clicables.set(el, "jQuery delegado («" + sel.slice(0, 40) + "»)");
  }
  const enfocable = (el) => el.hasAttribute("tabindex") && el.tabIndex >= 0;

  // --- B3 área de clic, B2 textos genéricos, B1 botones principales
  const GENERICOS = /^(ok|aceptar|sí|si|no|enviar|continuar|confirmar|hecho|vale|yes|submit|send|continue|confirm|done|go)$/i;
  const interactivos = [...new Set([...RAIZ.querySelectorAll("a[href],button,input:not([type=hidden]),select,textarea,summary,[role=button],[role=tab],[tabindex]:not([tabindex='-1'])"),
                                    ...[...clicables.keys()].filter((el) => el.tagName === "A")])];
  let principales = [];
  // B3 (WCAG 2.5.8): un objetivo de menos de 24×24 px cumple si un círculo de 24 px de diámetro centrado en él no
  // toca ningún otro objetivo ni el círculo de otro objetivo pequeño (excepción de espaciado). También están exentos
  // los enlaces dentro de una frase, los controles con equivalente (casilla con su etiqueta) y los ocultos para
  // lectores de pantalla (1 px).
  const cajas = [];
  for (const el of interactivos) {
    if (!visible(el) || enDialogoCerrado(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;
    cajas.push({ el, r, cx: r.left + r.width / 2, cy: r.top + r.height / 2, pequeno: r.width < 24 || r.height < 24 });
  }
  const distARect = (x, y, r) => Math.hypot(Math.max(r.left - x, 0, x - r.right), Math.max(r.top - y, 0, y - r.bottom));
  const separado = (c) => {
    for (const o of cajas) {
      if (o === c || o.el.contains(c.el) || c.el.contains(o.el)) continue;
      // su círculo no puede tocar otro objetivo (su caja) ni el círculo de otro objetivo pequeño
      if (distARect(c.cx, c.cy, o.r) < 12) return false;
      if (o.pequeno && Math.hypot(o.cx - c.cx, o.cy - c.cy) < 24) return false;
    }
    return true;
  };
  const conEquivalente = (el) => /^(checkbox|radio)$/.test(el.type) && ((el.id && document.querySelector("label[for='" + CSS.escape(el.id) + "']")) || el.closest("label"));
  let b3Separados = 0;
  for (const c of cajas) {
    const el = c.el, r = c.r, s = getComputedStyle(el);
    const enlaceEnTexto = el.tagName === "A" && s.display.startsWith("inline") && el.parentElement && el.parentElement.innerText.trim().length > el.innerText.trim().length + 20;
    if (!c.pequeno || enlaceEnTexto || conEquivalente(el)) continue;
    if (separado(c)) { b3Separados++; continue; }
    add("B3_area_clic_menor_24", el, Math.round(r.width) + "×" + Math.round(r.height) + " y sin separación de 24 px");
  }
  // B1 sin selector del adaptador: además de las clases habituales, cuenta como principal todo botón relleno del color
  // de acento de la página. El acento es el relleno opaco y saturado más frecuente entre los botones de enviar (si no
  // hay, entre todos los botones), sin contar los de peligro (rojos, o con clase danger/delete/borrar/eliminar).
  const COMO_BOTON = "button,a.btn,a[class*=button],[role=button],input[type=submit],input[type=button]";
  const relleno = (el) => {
    const s = getComputedStyle(el);
    const c = rgba(s.backgroundColor);
    if (c[3] < 0.9) return null;
    const [r, g, b] = c.slice(0, 3).map((v) => v / 255);
    const mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, d = mx - mn;
    if (d === 0) return null;
    const sat = d / (1 - Math.abs(2 * l - 1));
    if (sat < 0.4 || l < 0.2 || l > 0.8) return null;
    let h = mx === r ? ((g - b) / d) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
    h = (h * 60 + 360) % 360;
    const peligro = h >= 340 || h <= 15 || /danger|destruct|delete|borrar|eliminar|error/i.test(typeof el.className === "string" ? el.className : "");
    return peligro ? null : hex(c);
  };
  let acento = null;
  if (!principalDeclarado) {
    const votos = (lista) => { const v = {}; for (const el of lista) { const h = visible(el) && relleno(el); if (h) v[h] = (v[h] || 0) + 1; } return Object.entries(v).sort((a, b) => b[1] - a[1])[0]; };
    const ganador = votos(RAIZ.querySelectorAll("button[type=submit],input[type=submit],form button:not([type])")) || votos(RAIZ.querySelectorAll(COMO_BOTON));
    acento = ganador ? ganador[0] : null;
  }
  // B2b: los que parecen no tener nombre se marcan y auditar.py pide su nombre al árbol de accesibilidad (CDP):
  // aria-labelledby, el aria-label que Bootstrap pone a la ayuda emergente, el texto de los hijos… Los glifos de uso
  // privado (Font Awesome, Bootstrap Icons) no cuentan como nombre.
  const pendientesAX = [];
  const sinNombreAparente = (el, txt) => !limpio(txt) && !limpio(el.getAttribute("aria-label")) && !limpio(el.getAttribute("title")) && !el.querySelector("img[alt]:not([alt=''])");
  for (const el of interactivos) {
    if (!visible(el) || enDialogoCerrado(el)) continue;
    const txt = (el.innerText || el.value || "").trim();
    if (/^(BUTTON|A)$/.test(el.tagName) || el.type === "submit") {
      if (GENERICOS.test(txt)) add("B2_boton_generico", el, "«" + txt + "»");
      if (sinNombreAparente(el, txt)) {
        const m = motivoFueraDeAT(el);
        if (m || cfg.sin_ax) add("B2b_boton_sin_nombre", el, cfg.sin_ax ? "(sin árbol de accesibilidad: solo atributos propios)" : "");
        else {
          const marca = (cfg.lote || "p") + pendientesAX.length;
          el.setAttribute("data-ux-b2b", marca);
          pendientesAX.push(Object.assign({ marca, firma: firma(el), zona: zonaDe(el) }, identidad(el), etiquetaDialogo ? { dialogo: etiquetaDialogo } : {}));
        }
      }
    }
    let esPrincipal = false;
    try { esPrincipal = el.matches(cfg.principal); } catch (e) { esPrincipal = false; }
    if (!esPrincipal && acento && el.matches(COMO_BOTON) && relleno(el) === acento) esPrincipal = true;
    if (esPrincipal && !el.closest("dialog:not([open])")) principales.push(el);
  }
  const porAmbito = new Map();
  for (const b of principales) {
    const amb = b.closest(cfg.bloque) || document.body;
    porAmbito.set(amb, (porAmbito.get(amb) || 0) + 1);
  }
  for (const [amb, n] of porAmbito) if (n > 1) add("B1_varios_principales", amb, n + " botones principales en el mismo bloque");

  // --- F1 etiquetas, F3 búsqueda, F4/F5 desplegables, F7 obligatorios
  // Una etiqueta que existe pero no se ve (visually-hidden, sr-only, fuera de la pantalla) da nombre al campo, pero no
  // es una etiqueta visible: el caso va a F1b con etiqueta_no_visible=true. Así un arreglo que solo esconde la
  // etiqueta no pasa por «arreglado».
  const nombreCampo = (el) => {
    const id = el.id;
    const labs = [...(id ? document.querySelectorAll("label[for='" + CSS.escape(id) + "']") : []), ...(el.closest("label") ? [el.closest("label")] : [])];
    // una etiqueta vale si se ve su texto o una imagen con alt (la lupa del buscador del admin de Django)
    const imgAlt = (l) => [...l.querySelectorAll("img[alt]")].some((i) => i.alt.trim() && visible(i) && !recortado(i));
    const labVisible = labs.find((l) => textoALaVista(l, el) || imgAlt(l));
    if (labVisible) return { visible: true, lab: labVisible };
    const lby = (el.getAttribute("aria-labelledby") || "").split(/\s+/).filter(Boolean).map((x) => document.getElementById(x)).filter(Boolean);
    if (lby.some((n) => textoALaVista(n))) return { visible: true, lab: lby[0] };
    if (labs.length && labs.some((l) => limpio(l.textContent))) {
      const l = labs.find((x) => limpio(x.textContent));
      const cls = (typeof l.className === "string" && l.className.match(/\b(visually-hidden(-focusable)?|sr-only(-focusable)?|screen-reader-text|hidden|d-none)\b/)) || null;
      return { visible: false, fuente: "etiqueta oculta" + (cls ? " (." + cls[1] + ")" : ""), texto: limpio(l.textContent) };
    }
    if (lby.length && lby.some((n) => limpio(n.textContent))) return { visible: false, fuente: "aria-labelledby a un texto que no se ve", texto: limpio(lby.map((n) => n.textContent).join(" ")) };
    if (limpio(el.getAttribute("aria-label"))) return { visible: false, fuente: "aria-label", texto: limpio(el.getAttribute("aria-label")) };
    if (limpio(el.getAttribute("title"))) return { visible: false, fuente: "title", texto: limpio(el.getAttribute("title")) };
    return { visible: false, fuente: "", texto: "" , ninguna: true, labs };
  };
  for (const el of RAIZ.querySelectorAll("input:not([type=hidden]):not([type=submit]):not([type=button]):not([type=checkbox]):not([type=radio]),select,textarea")) {
    if (enDialogoCerrado(el)) continue;
    if (!visible(el) && !(el.tagName === "SELECT" && el.matches(cfg.buscable))) continue;
    const nom = nombreCampo(el);
    // F1 en causas con arreglos distintos: etiqueta visible pero sin unir (falta for), solo texto de ejemplo, nada
    const etiquetaSuelta = nom.ninguna && (() => {
      for (let n = el.previousElementSibling || (el.parentElement && el.parentElement.previousElementSibling); n; n = null) {
        if (n.tagName === "LABEL" && !n.htmlFor && !n.contains(el)) return n;
        const dentro = n.querySelector && n.querySelector("label:not([for])");
        if (dentro && !dentro.contains(el)) return dentro;
      }
      return null;
    })();
    const etiq = (v) => ({ etiqueta_no_visible: v });
    if (etiquetaSuelta) add("F1d_etiqueta_sin_for", el, (el.name || el.type || "") + " · «" + etiquetaSuelta.innerText.trim().slice(0, 30) + "» (falta for=)", etiq(false));
    else if (nom.ninguna && el.placeholder) add("F1c_solo_ejemplo", el, (el.name || el.type || "") + " (solo ejemplo: «" + el.placeholder.slice(0, 30) + "»)", etiq(false));
    else if (nom.ninguna) add("F1_campo_sin_etiqueta", el, el.name || el.type || "", etiq(false));
    else if (!nom.visible) {
      // solo el campo donde se escribe la búsqueda (no el desplegable de «buscar por…», que es un campo más)
      // («filtr» solo dentro de un buscador declarado: role=search o un formulario con search/busca en su id, clase o
      // acción; un campo de filtro cualquiera no está exento)
      const enBuscador = !!el.closest('[role=search],search,form[id*=search i],form[class*=search i],form[action*=search i],form[id*=busca i],form[class*=busca i],form[action*=busca i]');
      const busqueda = el.tagName === "INPUT" && (el.type === "search" || /busca|search|query/i.test((el.name || "") + " " + (el.placeholder || "")) || /^q$/i.test(el.name || "")
                                                   || (enBuscador && /filtr/i.test((el.name || "") + " " + (el.placeholder || ""))));
      // un campo de búsqueda con el nombre solo para el lector de pantalla es la práctica habitual: se cuenta como
      // exento (motivo «búsqueda»), no desaparece sin más
      add("F1b_etiqueta_no_visible", el, (el.name || el.type || "") + " · " + nom.fuente + ": «" + (nom.texto || "").slice(0, 30) + "»",
          Object.assign(etiq(true), { fuente_nombre: nom.fuente }, busqueda ? { exento: "búsqueda" } : {}));
    }
    if ((el.type === "search" || /busca|search/i.test(el.name || "")) && !el.placeholder) add("F3_busqueda_sin_pista", el, el.name || "");
    // F15 tipo del campo: el nombre dice correo, teléfono, fecha o web y el tipo es texto.
    if (el.tagName === "INPUT" && (el.type === "text" || !el.getAttribute("type"))) {
      const pista = ((el.name || "") + " " + (el.id || "")).toLowerCase();
      const debe = /e-?mail|correo/.test(pista) ? "email" : /tel[eé]fono|phone|movil/.test(pista) ? "tel" : /fecha|date/.test(pista) ? "date" : /url|enlace|web/.test(pista) ? "url" : "";
      if (debe) add("F15_tipo_de_campo", el, (el.name || el.id) + " debería ser type=" + debe);
    }
    // F14 borde del campo frente al fondo de alrededor (3:1).
    if (visible(el) && el.parentElement) {
      const se = getComputedStyle(el);
      const fp = fondoDe(el.parentElement);
      const borde = rgba(se.borderTopColor);
      if (!fp.color && parseFloat(se.borderTopWidth) > 0) {
        if (aPixeles.campos.length < TOPE_PIXELES) {
          el.setAttribute("data-ux-campo", aPixeles.campos.length);   // sobre vidrio o imagen: se mide en píxeles
          aPixeles.campos.push({ firma: firma(el), zona: zonaDe(el), borde: parseFloat(se.borderTopWidth), motivo: fp.motivo, ...identidad(el) });
        } else {
          ne("F14_borde_de_campo", el, sinPixeles(fp.motivo));
        }
      }
      if (fp.color && parseFloat(se.borderTopWidth) > 0 && borde[3] > 0) {
        const rb = razon(sobre(borde, fp.color), fp.color);
        const propio = sobre(rgba(se.backgroundColor), fp.color);
        if (rb < 3 && razon(propio, fp.color) < 3) add("F14_borde_de_campo", el, rb.toFixed(2) + ":1 " + hex(sobre(borde, fp.color)) + " sobre " + hex(fp.color));
      }
    }
    if (el.tagName === "SELECT" && !el.multiple) {
      const n = el.options.length;
      if (n >= 2 && n <= 5) add("F4_desplegable_pocas_opciones", el, n + " opciones · " + (el.name || ""));
      if (n > 12 && !el.matches(cfg.buscable)) add("F5_lista_larga_sin_buscar", el, n + " opciones · " + (el.name || ""));
    }
  }

  // --- F1e casillas y opciones sin nombre
  for (const el of RAIZ.querySelectorAll("input[type=checkbox],input[type=radio]")) {
    if (!visible(el) || enDialogoCerrado(el)) continue;
    const lab = (el.id && document.querySelector("label[for='" + CSS.escape(el.id) + "']")) || el.closest("label");
    if (!lab && !el.getAttribute("aria-label") && !el.getAttribute("aria-labelledby") && !el.getAttribute("title")) add("F1e_casilla_sin_nombre", el, el.type + " · " + (el.name || ""), { etiqueta_no_visible: false });
  }

  // --- B10 control que se pulsa con el ratón pero no con el teclado: un manejador de clic (ver «clicables») en algo que
  // no es un control nativo ni es enfocable (tabindex >= 0). Un rol sin tabindex tampoco llega con el teclado.
  // B10b: lo que tiene cursor de mano, no es un control ni tiene manejador propio, y algún ancestro (o document) escucha
  // clics: un oyente delegado probable (`document.addEventListener('click', e => e.target.closest('.ficha'))`). Se
  // separa de B10 porque no es seguro, pero no se pierde: un arreglo que solo traslada el onclick a un delegado deja de
  // ser B10 y pasa a B10b, no a «arreglado».
  const dentroDeControl = (el) => !!(el.parentElement && el.parentElement.closest(CONTROL_NATIVO));
  const controlDentro = (el) => !!el.querySelector("a[href],button,input:not([type=hidden]),select,textarea,[tabindex]:not([tabindex='-1'])");
  const ancestroClicable = (el) => { for (let n = el.parentElement; n; n = n.parentElement) if (clicables.has(n)) return true; return false; };
  for (const [el, origen] of clicables) {
    if (!visible(el) || enDialogoCerrado(el) || el.matches(CONTROL_NATIVO) || enfocable(el) || dentroDeControl(el)) continue;
    // un oyente dentro de otro clicable (la celda de una fila que ya escucha) es la misma acción: cuenta la de fuera
    if ((origen === "addEventListener" || origen === "jQuery") && ancestroClicable(el)) continue;
    const conRol = el.matches(ROL_CONTROL);
    // con un control enfocable dentro (la fila con su enlace), el teclado suele llegar a la misma acción por ese
    // control: no es B10, es un aviso a confirmar (B10c)
    if (controlDentro(el)) {
      aviso("B10c_clic_con_control_dentro", el, origen + (conRol ? " con rol pero sin tabindex" : " sin rol ni tabindex") + "; tiene un control enfocable dentro (¿hace lo mismo?)",
            { origen_clic: origen, control_dentro: true });
      continue;
    }
    add("B10_clic_sin_teclado", el, origen + (conRol ? " con rol pero sin tabindex" : " sin rol ni tabindex") + (controlDentro(el) ? "; tiene un control dentro" : ""),
        { origen_clic: origen, control_dentro: controlDentro(el) });
  }
  const escuchaArriba = (el) => {
    for (let n = el.parentElement; n; n = n.parentElement) {
      if (oyente(n) || conJq.has(n) || clicables.has(n)) return firma(n);
    }
    if (oyente(document) || oyente(window) || conJq.has(document)) return "document";
    return "";
  };
  for (const el of conMano) {
    if (clicables.has(el) || el.matches(CONTROL_NATIVO) || el.matches(ROL_CONTROL) || enfocable(el) || dentroDeControl(el)) continue;
    if (el.closest("[data-ux-dialogo]") && enPagina) continue;
    // dentro de un SVG (gráficos, nubes de palabras) o desactivado: el cursor de mano no dice que se pulse
    if ((el.closest("svg") && el.tagName.toLowerCase() !== "svg") || el.closest(".disabled,[aria-disabled=true],[disabled]")) continue;
    // solo los que contienen algo que se lea o se vea (no un hueco con cursor de mano heredado de un estilo)
    if (!(el.textContent || "").trim() && !el.querySelector("img,svg,i,canvas")) continue;
    const arriba = escuchaArriba(el);
    if (!arriba) continue;
    aviso("B10b_clic_delegado", el, "cursor de mano sin control ni manejador propio; escucha clics: " + arriba + (controlDentro(el) ? "; tiene un control dentro" : ""),
        { origen_clic: "delegado probable (" + arriba + ")", control_dentro: controlDentro(el) });
  }

  // --- N8 la navegación marca dónde estás: un enlace de la navegación a esta misma página sin aria-current.
  // Si la navegación distingue páginas por la consulta (?estado=…, ?tab=…), se compara también: un enlace con consulta
  // es esta página si todos sus parámetros están en la URL actual; uno sin consulta lo es solo si ningún enlace con
  // consulta a la misma ruta coincide (si coincide, ese es el actual y el general no).
  // No cuentan los enlaces «#», «#pestaña» ni los que solo llevan a un ancla de esta misma página, ni los que abren
  // pestañas, desplegables o diálogos (data-bs-toggle, role=tab): no son «la página actual».
  if (enPagina) {
    const sinBarra = (p) => p.replace(/\/$/, "");
    const aqui = sinBarra(location.pathname);
    const aquiQ = new URLSearchParams(location.search);
    const enlacesNav = [];
    for (const a of document.body.querySelectorAll("nav a[href],[role=navigation] a[href]")) {
      if (!visible(a)) continue;
      const crudo = (a.getAttribute("href") || "").trim();
      if (!crudo || /^(#|javascript:)/i.test(crudo) || a.matches("[data-bs-toggle],[data-toggle],[role=tab]")) continue;
      let u;
      try { u = new URL(crudo, location.href); } catch (e) { continue; }
      if (u.origin !== location.origin || sinBarra(u.pathname) !== aqui) continue;
      if (u.hash && u.search === location.search) continue;      // ancla dentro de esta página
      enlacesNav.push({ a, q: [...u.searchParams], destino: sinBarra(u.pathname) + u.search });
    }
    const coincideQ = (q) => q.every(([k, v]) => aquiQ.getAll(k).includes(v));
    const hayConConsulta = enlacesNav.some((e) => e.q.length && coincideQ(e.q));
    for (const e of enlacesNav) {
      const esAqui = e.q.length ? coincideQ(e.q) : !hayConConsulta;
      if (esAqui && !e.a.hasAttribute("aria-current") && !e.a.closest("[aria-current]")) add("N8_sin_aria_current", e.a, "«" + (e.a.innerText || "").trim().slice(0, 30) + "» → " + e.destino);
    }

    // --- Desborde horizontal de la página
    const de = document.documentElement;
    if (de.scrollWidth > de.clientWidth + 2) add("P1_desborde_horizontal", document.body, (de.scrollWidth - de.clientWidth) + "px de más a " + de.clientWidth + "px");
  }

  return { hallazgos: H, cuenta, tamanos, tamanosZona, familias, radios, espacios, sinFondo, b3Separados, textoSvg, lienzos, pixeles: aPixeles,
           agregado: [...agregado.values()], noEvaluables: [...noEval.values()], exentos,
           exentosAgregado: [...exentosAgregado.values()], exentosCasos, pendientesAX, dialogos, dialogosCerrados: nCerrados,
           avisos: [...avisosAgregado.values()], avisosCasos, animados,
           oyentes: !!reg, jquery: !!jq,
           principalOrigen: principalDeclarado ? "adaptador" : (acento ? "heurística (acento " + acento + ")" : "clases habituales") };
}
