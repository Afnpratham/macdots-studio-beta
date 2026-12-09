// Import only CreatorOS visual styles; no personal data or API logic.
import fs from 'node:fs';
import path from 'node:path';
import postcss from 'postcss';
const source = process.argv[2] || process.env.CREATOROS_STYLE_SOURCE;
if (!source) throw new Error('Pass a sanitized stylesheet path or set CREATOROS_STYLE_SOURCE.');
const output = path.resolve('app/studio/creatoros.css');
const css = postcss.parse(fs.readFileSync(source, 'utf8'));
css.walkAtRules('import', rule => rule.remove());
css.walkRules(rule => {
  if (rule.parent.type === 'atrule' && /keyframes/i.test(rule.parent.name)) return;
  rule.selectors = rule.selectors.map(selector => {
    if (selector.startsWith(':root')) return selector.replace(/^:root/, '#macdots-studio');
    if (/^html(?=[\s:\[.#]|$)/.test(selector)) return selector.replace(/^html/, '#macdots-studio');
    if (/^body(?=[\s:\[.#]|$)/.test(selector)) return selector.replace(/^body/, '#macdots-studio');
    return '#macdots-studio ' + selector;
  });
});
fs.writeFileSync(output,
  '/* CreatorOS Premium V3 design parity. Scoped presentation only; no local data. */\n' +
  '#macdots-studio{min-height:100vh;background:var(--bg);color:var(--text);font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}\n' +
  css.toString().trimEnd() + '\n');
console.log('Created ' + output);
