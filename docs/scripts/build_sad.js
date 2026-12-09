// Ghép sơ đồ Mermaid từ tệp nguồn của từng Lab vào SAD, để SAD luôn khớp với sơ đồ gốc.
// Chạy: node docs/scripts/build_sad.js <SAD nguồn> docs/SAD.md
// Mỗi dòng "<!-- mermaid: duong/dan.mmd -->" được thay bằng khối ```mermaid chứa nội dung tệp đó.
const fs = require('fs');
const path = require('path');
const [src, out] = process.argv.slice(2);
const root = path.join(__dirname, '..', '..');
const text = fs.readFileSync(src, 'utf8').replace(/^<!-- mermaid: (.+?) -->$/gm, (m, rel) => {
  const code = fs.readFileSync(path.join(root, rel), 'utf8').trim();
  return '```mermaid\n' + code + '\n```';
});
fs.writeFileSync(out, text);
console.log('SAD built:', out, (text.length / 1024).toFixed(0) + ' KB');
