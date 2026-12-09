// Minh họa phát hiện trôi lệch dữ liệu (Data Drift) bằng kiểm định Kolmogorov–Smirnov hai mẫu.
// Dữ liệu là GIẢ LẬP: độ dài câu hỏi (số từ) của bác sĩ ở giai đoạn tham chiếu và giai đoạn hiện tại.
// Chạy: node docs/scripts/ks_drift.js        (chỉ dùng thư viện chuẩn của Node.js, không cần cài gói)

// Bộ sinh số ngẫu nhiên có seed để kết quả tái lập được
function mulberry32(seed) {
  return function () {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
// Phân phối chuẩn (Box–Muller), làm tròn và chặn dưới để ra "số từ" của câu hỏi
function questionLengths(n, mean, sd, rand) {
  const out = [];
  for (let i = 0; i < n; i++) {
    const u = 1 - rand(), v = rand();
    const z = Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
    out.push(Math.max(3, Math.round(mean + sd * z)));
  }
  return out;
}

// Thống kê D = max |F1(x) - F2(x)| của hai phân phối thực nghiệm
function ksStatistic(a, b) {
  const x = [...a].sort((p, q) => p - q), y = [...b].sort((p, q) => p - q);
  let i = 0, j = 0, d = 0;
  while (i < x.length && j < y.length) {
    const v = Math.min(x[i], y[j]);
    while (i < x.length && x[i] === v) i++;
    while (j < y.length && y[j] === v) j++;
    d = Math.max(d, Math.abs(i / x.length - j / y.length));
  }
  return d;
}
// p-value xấp xỉ theo phân phối Kolmogorov (tiệm cận), như scipy khi mode='asymp'
function ksPValue(d, n, m) {
  const en = Math.sqrt((n * m) / (n + m));
  const lambda = (en + 0.12 + 0.11 / en) * d;
  let sum = 0;
  for (let k = 1; k <= 100; k++) sum += 2 * (k % 2 ? 1 : -1) * Math.exp(-2 * k * k * lambda * lambda);
  return Math.min(1, Math.max(0, sum));
}

const ALPHA = 0.01; // ngưỡng cảnh báo trôi lệch (mục 8.2.4 của docs/SAD.md)
const rand = mulberry32(42);
const reference = questionLengths(1000, 18, 6, rand); // 4 tuần tham chiếu
const scenarios = [
  ['Tuần hiện tại – không đổi', questionLengths(300, 18, 6, rand)],
  ['Tuần hiện tại – câu hỏi dài hơn (thêm bối cảnh bệnh nhân)', questionLengths(300, 23, 7, rand)],
];
const mean = (a) => (a.reduce((s, v) => s + v, 0) / a.length).toFixed(1);

console.log(`Tham chiếu: n=${reference.length}, độ dài trung bình=${mean(reference)} từ`);
for (const [name, current] of scenarios) {
  const d = ksStatistic(reference, current);
  const p = ksPValue(d, reference.length, current.length);
  const drift = p < ALPHA;
  console.log(`${name}: n=${current.length}, trung bình=${mean(current)} từ, D=${d.toFixed(3)}, p=${p.toExponential(2)} -> ${drift ? 'TRÔI LỆCH (cảnh báo)' : 'không trôi lệch'}`);
}
