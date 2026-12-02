// Figma Desktop Bridge script: create or update variables and text styles from a dstokens figma payload.
// Idempotent: existing collections / variables / text styles are matched by name and updated in place, so
// re-running it with another theme's payload re-themes the file (all bound components follow).
// Usage: `dstokens.py figma-script --theme <id>` substitutes __PAYLOAD__ with the minified payload; run the
// output with figma_execute in the target file only (never a production file of another project).
const P = __PAYLOAD__;
const hex = h => ({r: parseInt(h.slice(1, 3), 16) / 255, g: parseInt(h.slice(3, 5), 16) / 255, b: parseInt(h.slice(5, 7), 16) / 255, a: 1});
const out = {collections: {}, textStyles: {created: 0, updated: 0}, missingFonts: [], substitutedFonts: []};
const cols = await figma.variables.getLocalVariableCollectionsAsync();
const allVars = await figma.variables.getLocalVariablesAsync();
const byCol = {};
for (const c of P.collections) {
  let col = cols.find(x => x.name === c.n);
  if (!col) col = figma.variables.createVariableCollection(c.n);
  const mode = col.modes[0].modeId;
  const existing = Object.fromEntries(allVars.filter(v => v.variableCollectionId === col.id).map(v => [v.name, v]));
  byCol[c.n] = existing;
  let created = 0, updated = 0;
  for (const [name, t, value, alias] of c.v) {
    const type = t === "C" ? "COLOR" : "FLOAT";
    let v = existing[name];
    if (!v) { v = figma.variables.createVariable(name, col, type); existing[name] = v; created++; } else updated++;
    if (alias && byCol["Palette"] && byCol["Palette"][alias]) {
      v.setValueForMode(mode, figma.variables.createVariableAlias(byCol["Palette"][alias]));
    } else {
      v.setValueForMode(mode, type === "COLOR" ? hex(value) : value);
    }
    if (type === "COLOR") v.scopes = c.n === "Palette" ? [] : ["ALL_FILLS", "STROKE_COLOR", "EFFECT_COLOR"];
    else if (name.startsWith("corner/") || name.endsWith("/corner")) v.scopes = ["CORNER_RADIUS"];
    else if (name.startsWith("spacing/")) v.scopes = ["GAP"];
    else v.scopes = ["WIDTH_HEIGHT"];
  }
  out.collections[c.n] = {created, updated};
}
const STYLE = {
  400: ["Regular"], 500: ["Medium"], 600: ["SemiBold", "Semi Bold"], 700: ["Bold"],
};
const fonts = await figma.listAvailableFontsAsync();
const styles = await figma.getLocalTextStylesAsync();
for (const [name, family, weight, size, lh, ls] of P.t) {
  const has = s => fonts.some(f => f.fontName.family === family && f.fontName.style === s);
  let style = STYLE[weight].find(has);
  if (!style) {  // e.g. a display face that ships only Regular: use the nearest available weight, and report it
    style = [700, 600, 500, 400].sort((a, b) => Math.abs(a - weight) - Math.abs(b - weight))
      .flatMap(w => STYLE[w]).find(has);
    if (!style) { out.missingFonts.push(`${family} ${weight}`); continue; }
    out.substitutedFonts.push(`${name}: ${family} ${weight} -> ${style}`);
  }
  await figma.loadFontAsync({family, style});
  let ts = styles.find(s => s.name === name);
  if (!ts) { ts = figma.createTextStyle(); ts.name = name; out.textStyles.created++; } else out.textStyles.updated++;
  ts.fontName = {family, style};
  ts.fontSize = size;
  ts.lineHeight = {unit: "PIXELS", value: lh};
  ts.letterSpacing = {unit: "PIXELS", value: ls};
}
return out;
