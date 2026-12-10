// Build report/executive_brief.pptx from report/brief_content.json (written by build_brief.py).
// Text, KPI cards, insights and the top ten table are native and editable; charts are the validated chart images.
// Run: node python/build_pptx.js  (apply_theme.js writes the colour theme into the file)
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const sharp = require("sharp");
const { applyTheme } = require(process.env.PPTX_SKILL ? process.env.PPTX_SKILL + "/scripts/apply_theme.js" : "./apply_theme.js");

const ROOT = path.resolve(__dirname, "..");
const D = JSON.parse(fs.readFileSync(path.join(ROOT, "report", "brief_content.json"), "utf8"));
const C = { navy: "1E2A8A", teal: "2E9C93", tealInk: "1F7A72", navyTint: "E8EAF7", story: "E8EAF7", line: "D6DAE6",
            red: "C0392B", redTint: "F8E3E0", redInk: "A93226", ink: "14182B", sub: "3B4058", white: "FFFFFF", page: "F7F8FB" };
const HEAD = "Aptos Display", BODY = "Aptos";
const THEME = { name: "Hospital navy and teal", headFontFace: HEAD, bodyFontFace: BODY,
  colors: { dk1: C.ink, lt1: C.white, dk2: C.navy, lt2: C.page, accent1: C.navy, accent2: C.teal, accent3: C.red,
            accent4: "C9CEEE", accent5: "BFE3DF", accent6: C.sub, hlink: C.navy, folHlink: C.sub } };
const PW = 16, PH = 16.8, MX = 0.6, CW = PW - 2 * MX;

async function iconPng(name, color) {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="256" height="256" fill="none" stroke="#${color}" ` +
              `stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${D.icons[name]}</svg>`;
  return "image/png;base64," + (await sharp(Buffer.from(svg)).png().toBuffer()).toString("base64");
}

function text(slide, t, o) {
  slide.addText(t, Object.assign({ isTextBox: true, margin: 0, fontFace: BODY, color: C.ink, valign: "top" }, o));
}

function band(slide, pg) {
  slide.background = { color: C.page };
  slide.addShape("roundRect", { x: MX - 0.15, y: 0.18, w: PW - 2 * MX + 0.3, h: 0.62, rectRadius: 0.08, fill: { color: "FFFFFF" }, line: { color: C.line, width: 0.75 }, objectName: "Heading panel" });
  text(slide, [{ text: pg.dataset, options: { fontSize: 18, bold: true, color: C.ink } },
               { text: "     " + pg.dates + "     " + pg.where, options: { fontSize: 11.5, bold: false, color: C.sub } }],
       { x: MX, y: 0.29, w: 11, h: 0.4, valign: "middle", objectName: "Data set heading" });
  text(slide, [{ text: "Prepared by ", options: {} }, { text: "Charity Umoh", options: { bold: true, breakLine: true } },
               { text: "Business Analyst, Business Intelligence" }],
       { x: PW - MX - 4, y: 0.26, w: 4, h: 0.46, fontSize: 10.5, align: "right" });
  const two = pg.title.length > 60;
  text(slide, pg.title, { x: MX, y: 0.9, w: 14.2, h: two ? 1.15 : 0.62, fontFace: HEAD, fontSize: 30, bold: true, valign: "middle",
                          objectName: "Headline" });
  const ly = two ? 2.12 : 1.62;
  const lh = pg.lede.length > 330 ? 1.0 : 0.75;
  if (pg.lede) text(slide, pg.lede, { x: MX, y: ly, w: 14.6, h: lh, fontSize: 14, lineSpacingMultiple: 1.12 });
  return ly + (pg.lede ? lh + 0.2 : 0.15);
}

async function strip(slide, kpis, y) {
  // six equal cards, three rows: label (with a small icon at the right), value, note
  const h = 1.55, gap = 0.18, w = (CW - gap * (kpis.length - 1)) / kpis.length;
  for (let i = 0; i < kpis.length; i++) {
    const k = kpis[i], x = MX + i * (w + gap), ink = k.alert ? C.redInk : C.navy;
    slide.addShape("roundRect", { x, y, w, h, rectRadius: 0.07, fill: { color: C.white }, line: { color: C.line, width: 1.0 },
                                  objectName: `KPI ${k.label}` });
    slide.addShape("rect", { x: x + 0.05, y, w: w - 0.1, h: 0.06, fill: { color: k.alert ? C.red : C.navy }, line: { type: "none" } });
    slide.addShape("ellipse", { x: x + w - 0.42, y: y + 0.18, w: 0.28, h: 0.28, fill: { color: k.alert ? C.redTint : C.navyTint },
                                line: { type: "none" } });
    slide.addImage({ data: await iconPng(k.icon, k.alert ? C.red : C.navy), x: x + w - 0.365, y: y + 0.235, w: 0.17, h: 0.17, altText: k.label });
    text(slide, k.label, { x: x + 0.18, y: y + 0.17, w: w - 0.62, h: 0.3, fontSize: 12, bold: true, color: k.alert ? C.redInk : C.tealInk,
                           valign: "middle" });
    text(slide, k.value, { x: x + 0.2, y: y + 0.6, w: w - 0.3, h: 0.48, fontFace: HEAD, fontSize: 26, bold: true, color: ink,
                           valign: "middle" });
    if (k.sub) text(slide, k.sub, { x: x + 0.2, y: y + 1.18, w: w - 0.3, h: 0.26, fontSize: 11, bold: true, color: C.sub, valign: "middle" });
  }
  return y + h;
}

function storyHeight(t, w) {
  const perLine = w * 11;                       // characters per line at 13pt bold Aptos, with room for word wrap
  return Math.ceil(t.length / perLine) * 0.235 + 0.3;
}

function card(slide, c, x, y, w, h, table) {
  slide.addShape("roundRect", { x, y, w, h, rectRadius: 0.07, fill: { color: C.white }, line: { color: C.line, width: 1.25 },
                                objectName: `Visual ${c.kicker}` });
  slide.addShape("rect", { x: x + 0.05, y, w: w - 0.1, h: 0.07, fill: { color: c.alert ? C.red : C.navy }, line: { type: "none" } });
  text(slide, c.kicker, { x: x + 0.22, y: y + 0.2, w: w - 0.44, h: 0.25, fontSize: 12, bold: true, color: c.alert ? C.redInk : C.tealInk });
  // Box heights are sized for Aptos in PowerPoint (wider than the preview font), so text never runs into the next row
  const lines = (t, perInch) => Math.ceil(t.length / ((w - 0.44) * perInch));
  const tH = lines(c.title, 7.4) * 0.33 + 0.06;          // 17pt bold Aptos Display
  const subH = lines(c.sub, 13) * 0.21 + 0.06;             // 11pt Aptos
  text(slide, c.title, { x: x + 0.22, y: y + 0.46, w: w - 0.44, h: tH, fontFace: HEAD, fontSize: 17, bold: true });
  text(slide, c.sub, { x: x + 0.22, y: y + 0.52 + tH, w: w - 0.44, h: subH, fontSize: 11, color: C.sub });
  const sh = storyHeight(c.story, w - 0.75);
  const sy = y + h - sh - 0.2;
  slide.addShape("roundRect", { x: x + 0.18, y: sy, w: w - 0.36, h: sh, rectRadius: 0.05,
                                fill: { color: c.alert ? C.redTint : C.story }, line: { type: "none" } });
  text(slide, c.story, { x: x + 0.34, y: sy, w: w - 0.68, h: sh, fontSize: 13, bold: true, valign: "middle", lineSpacingMultiple: 1.05 });
  const top = y + 0.52 + tH + subH + 0.14, avail = sy - top - 0.12;
  if (table) { table(top, avail); return; }
  const iw = Math.min(w - 0.36, avail / c.aspect), ih = iw * c.aspect;
  slide.addImage({ path: path.join(ROOT, "images", "dashboard", c.img), x: x + (w - iw) / 2, y: top + (avail - ih) / 2, w: iw, h: ih,
                   altText: c.title });
}

function footer(slide, t, n) {
  text(slide, t, { x: MX, y: PH - 0.42, w: 13.2, h: 0.26, fontSize: 9, color: C.sub });
  text(slide, `Page ${n} of 3`, { x: PW - MX - 1.5, y: PH - 0.42, w: 1.5, h: 0.26, fontSize: 9.5, color: C.sub, align: "right" });
}

(async () => {
  const pres = new pptxgen();
  pres.defineLayout({ name: "BRIEF", width: PW, height: PH });
  pres.layout = "BRIEF";
  pres.theme = { headFontFace: HEAD, bodyFontFace: BODY };
  pres.author = "Charity Umoh";
  pres.title = "Massachusetts General Hospital Analytics";
  const GAP = 0.18, BOTTOM = PH - 0.6;

  // Pages 1 and 2: KPI banner, one tall visual on the left beside a 2 x 2 grid
  for (let n = 0; n < 2; n++) {
    const pg = D.pages[n], s = pres.addSlide();
    let y = await strip(s, pg.kpis, band(s, pg)) + 0.22;
    const wT = (CW - 2 * GAP) * 1.05 / 3.05, w = (CW - 2 * GAP - wT) / 2, h = (BOTTOM - y - GAP) / 2;
    card(s, pg.cards[0], MX, y, wT, BOTTOM - y);
    card(s, pg.cards[1], MX + wT + GAP, y, w, h);
    card(s, pg.cards[2], MX + wT + w + 2 * GAP, y, w, h);
    card(s, pg.cards[3], MX + wT + GAP, y + h + GAP, w, h);
    card(s, pg.cards[4], MX + wT + w + 2 * GAP, y + h + GAP, w, h);
    footer(s, D.footers[n], n + 1);
  }

  // Page 3: findings and proposed actions, how it was built, data note, data model
  {
    const pg = D.pages[2], s = pres.addSlide();
    let y = band(s, pg) + 0.1;
    text(s, "Finding", { x: MX + 0.22, y, w: 5, h: 0.4, fontFace: HEAD, fontSize: 19, bold: true });
    text(s, "Proposed action", { x: MX + 5.6, y, w: 6, h: 0.4, fontFace: HEAD, fontSize: 19, bold: true });
    y += 0.5;
    for (const p of pg.pairs) {
      const h = Math.max(p.action.length, p.finding.length * 2.1) > 190 ? 1.2 : 1.02;
      s.addShape("roundRect", { x: MX, y, w: CW, h, rectRadius: 0.06, fill: { color: C.white }, line: { color: C.line, width: 1.25 } });
      s.addShape("rect", { x: MX + 0.02, y: y + 0.02, w: 5.4, h: h - 0.04, fill: { color: p.alert ? C.redTint : C.story }, line: { type: "none" } });
      text(s, p.finding, { x: MX + 0.22, y, w: 5.05, h, fontSize: 13, bold: true, valign: "middle" });
      text(s, p.action, { x: MX + 5.6, y, w: CW - 5.8, h, fontSize: 13, bold: true, valign: "middle", color: C.sub });
      y += h + 0.16;
    }
    const y2 = y + 0.35, colW = 5.6, mx = MX + colW + 0.3, mw = CW - colW - 0.3;
    s.addShape("roundRect", { x: MX, y: y2, w: colW, h: 3.3, rectRadius: 0.07, fill: { color: C.white }, line: { color: C.line, width: 1.25 } });
    text(s, "How I built it", { x: MX + 0.25, y: y2 + 0.2, w: colW - 0.5, h: 0.45, fontFace: HEAD, fontSize: 21, bold: true });
    text(s, pg.how.map((h, i) => ({ text: h, options: { breakLine: i < pg.how.length - 1, paraSpaceAfter: 6 } })),
         { x: MX + 0.25, y: y2 + 0.75, w: colW - 0.5, h: 2.4, fontSize: 13, lineSpacingMultiple: 1.06 });
    const ny = y2 + 3.5, nh = 2.75;
    s.addShape("roundRect", { x: MX, y: ny, w: colW, h: nh, rectRadius: 0.07, fill: { color: C.redTint }, line: { color: "EFC8C2", width: 1.25 } });
    text(s, "Data note", { x: MX + 0.25, y: ny + 0.2, w: colW - 0.5, h: 0.45, fontFace: HEAD, fontSize: 21, bold: true });
    text(s, pg.note.map((h, i) => ({ text: h, options: { breakLine: i < pg.note.length - 1, paraSpaceAfter: 6 } })),
         { x: MX + 0.25, y: ny + 0.75, w: colW - 0.5, h: nh - 0.9, fontSize: 13, lineSpacingMultiple: 1.06 });
    const boxH = ny + nh - y2, iw = Math.min(mw - 0.5, (boxH - 1.45) / D.model_aspect), ih = iw * D.model_aspect;
    s.addShape("roundRect", { x: mx, y: y2, w: mw, h: boxH, rectRadius: 0.07, fill: { color: C.white }, line: { color: C.line, width: 1.25 } });
    text(s, "Data model", { x: mx + 0.25, y: y2 + 0.2, w: mw - 0.5, h: 0.45, fontFace: HEAD, fontSize: 21, bold: true });
    text(s, "Star schema as it appears in Power BI model view. Two fact tables share the patient and date dimensions; the dashed link " +
            "from procedures to encounters is kept inactive so filters have one path.",
         { x: mx + 0.25, y: y2 + 0.68, w: mw - 0.5, h: 0.5, fontSize: 11.5, color: C.sub });
    s.addImage({ path: path.join(ROOT, "images", "model_mgh.png"), x: mx + (mw - iw) / 2, y: y2 + 1.3, w: iw, h: ih, altText: "Data model" });
    footer(s, D.footers[2], 3);
  }

  const out = path.join(ROOT, "report", "executive_brief.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})();
