// Assemble the full English report docs/REPORT_EN.md from the chapters in docs/report-en/.
// Run: node docs/scripts/build_report.js
// - Chapters are the files docs/report-en/NN-*.md, joined in file-name order.
// - Each line "<!-- include: report-en/diagrams/x.puml -->" is replaced by a ```plantuml block
//   with that file's content, so the PlantUML source printed in the report is exactly the
//   source the figure was rendered from.
const fs = require('fs');
const path = require('path');

const docs = path.join(__dirname, '..');
const chapterDir = path.join(docs, 'report-en');
const out = path.join(docs, 'REPORT_EN.md');

const chapters = fs.readdirSync(chapterDir).filter((f) => /^\d\d-.*\.md$/.test(f)).sort();
const parts = chapters.map((f) => {
  const text = fs.readFileSync(path.join(chapterDir, f), 'utf8').replace(/\r\n/g, '\n').trim();
  return text.replace(/^<!-- include: (.+?) -->$/gm, (m, rel) => {
    const code = fs.readFileSync(path.join(docs, rel), 'utf8').replace(/\r\n/g, '\n').trim();
    return '```plantuml\n' + code + '\n```';
  });
});

// The ADRs inside the chapters reuse the headings Status / Context / Decision / Consequences;
// they are unique among siblings, which is what markdownlint is told to check here.
const lintConfig = '<!-- markdownlint-configure-file { "MD024": { "siblings_only": true } } -->';
const text = parts.join('\n\n') + '\n\n' + lintConfig + '\n';
fs.writeFileSync(out, text);
console.log('Report built:', path.relative(process.cwd(), out), chapters.length, 'chapters,', (text.length / 1024).toFixed(0) + ' KB');
