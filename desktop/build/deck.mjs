import fs from 'node:fs';
import path from 'node:path';

const OUT = path.join(process.cwd(), 'build', 'svg');
fs.mkdirSync(OUT, { recursive: true });

const FONT = 'Microsoft YaHei, Noto Sans SC, PingFang SC, Segoe UI Symbol, sans-serif';
const C = {
  bg: '#F5F8FC', white: '#FFFFFF', ink: '#0B1F3A', navy: '#0B1F3A', text: '#334155',
  body: '#475569', muted: '#64748B', light: '#94A3B8', border: '#DCE6F2',
  line: '#E2E8F0', soft: '#F1F5F9', blue: '#2563EB', teal: '#0D9488', amber: '#D97706', red: '#DC2626',
};
const ROLES = {
  A: { color: '#2563EB', dark: '#1D4ED8', tint: '#E8F0FF', name: '界面与拓扑' },
  B: { color: '#0D9488', dark: '#0F766E', tint: '#E0F5F2', name: '网络模型与路由' },
  C: { color: '#D97706', dark: '#B45309', tint: '#FFF1DC', name: '分组协议与可视化' },
  D: { color: '#7C3AED', dark: '#6D28D9', tint: '#EEE8FF', name: '习题与教学案例' },
};

const num = (v) => (Number.isInteger(v) ? String(v) : String(+v.toFixed(2)));
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

function rect(x, y, w, h, o = {}) {
  const { rx = 0, fill = 'none', stroke, sw = 1, opacity, dash } = o;
  return `<rect x="${num(x)}" y="${num(y)}" width="${num(w)}" height="${num(h)}" rx="${num(rx)}" fill="${fill}"${stroke ? ` stroke="${stroke}" stroke-width="${num(sw)}"` : ''}${opacity !== undefined ? ` opacity="${opacity}"` : ''}${dash ? ` stroke-dasharray="${dash}"` : ''}/>`;
}
function line(x1, y1, x2, y2, o = {}) {
  const { stroke = C.line, sw = 1, dash, opacity, cap = 'round' } = o;
  return `<line x1="${num(x1)}" y1="${num(y1)}" x2="${num(x2)}" y2="${num(y2)}" stroke="${stroke}" stroke-width="${num(sw)}" stroke-linecap="${cap}"${dash ? ` stroke-dasharray="${dash}"` : ''}${opacity !== undefined ? ` opacity="${opacity}"` : ''}/>`;
}
function circle(cx, cy, r, o = {}) {
  const { fill = 'none', stroke, sw = 1, opacity } = o;
  return `<circle cx="${num(cx)}" cy="${num(cy)}" r="${num(r)}" fill="${fill}"${stroke ? ` stroke="${stroke}" stroke-width="${num(sw)}"` : ''}${opacity !== undefined ? ` opacity="${opacity}"` : ''}/>`;
}
function svgPath(d, o = {}) {
  const { fill = 'none', stroke, sw = 1, opacity, dash, cap = 'round', join = 'round' } = o;
  return `<path d="${d}" fill="${fill}"${stroke ? ` stroke="${stroke}" stroke-width="${num(sw)}" stroke-linecap="${cap}" stroke-linejoin="${join}"` : ''}${opacity !== undefined ? ` opacity="${opacity}"` : ''}${dash ? ` stroke-dasharray="${dash}"` : ''}/>`;
}
function text(x, y, s, o = {}) {
  const { size = 10, fill = C.ink, weight = 400, anchor = 'start', opacity, baseline, family = FONT } = o;
  return `<text x="${num(x)}" y="${num(y)}" font-family="${family}" font-size="${num(size)}" font-weight="${weight}" fill="${fill}" text-anchor="${anchor}"${opacity !== undefined ? ` opacity="${opacity}"` : ''}${baseline ? ` dominant-baseline="${baseline}"` : ''} xml:space="preserve">${esc(s)}</text>`;
}
function pill(x, y, w, h, label, o = {}) {
  const { fill = C.soft, fillText = C.ink, size = 9, weight = 600, stroke } = o;
  return rect(x, y, w, h, { rx: h / 2, fill, stroke: stroke || undefined }) + text(x + w / 2, y + h / 2 + size * 0.35, label, { size, weight, fill: fillText, anchor: 'middle' });
}
function rolePill(code, x, y, h = 17) {
  const r = ROLES[code];
  const w = 19;
  return rect(x, y, w, h, { rx: h / 2, fill: r.tint }) + text(x + w / 2, y + h / 2 + 2.7, code, { size: 8.2, weight: 700, fill: r.dark, anchor: 'middle' });
}
function rolePills(codes, x, y, h = 17) {
  let out = '', w = 0;
  codes.forEach((code, i) => { out += rolePill(code, x + i * 23, y, h); w = i * 23 + 19; });
  return { svg: out, width: w };
}
function rolePillsRight(codes, right, y, h = 17) {
  const total = codes.length * 19 + (codes.length - 1) * 4;
  return rolePills(codes, right - total, y, h).svg;
}

function header(section, title, subtitle, page, o = {}) {
  const titleSize = o.titleSize || 25.2;
  return rect(44, 25, 4, 17, { rx: 2, fill: C.blue })
    + text(56, 38, section, { size: 10.3, weight: 700, fill: C.blue, ls: 0.3 })
    + text(44, 78, title, { size: titleSize, weight: 700, fill: C.ink })
    + text(44, 102, subtitle, { size: 10.1, fill: C.muted });
}
function footer(page) {
  return text(44, 519, '计算机网络课程设计 · 开题报告 · 8号选题', { size: 8.3, fill: C.light })
    + text(916, 519, `${String(page).padStart(2, '0')} / 13`, { size: 8.3, fill: C.muted, weight: 600, anchor: 'end' });
}
function lightPage(inner) {
  return rect(0, 0, 960, 540, { fill: C.bg }) + inner;
}
function svgDoc(inner) {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="960" height="540" viewBox="0 0 960 540">${inner}</svg>`;
}
function rightTri(cx, cy, color, w = 8, h = 10) {
  return `<path d="M${num(cx - w / 2)} ${num(cy - h / 2)} L${num(cx + w / 2)} ${num(cy)} L${num(cx - w / 2)} ${num(cy + h / 2)} Z" fill="${color}"/>`;
}
function downTri(cx, cy, color, w = 12, h = 8) {
  return `<path d="M${num(cx - w / 2)} ${num(cy - h / 2)} L${num(cx + w / 2)} ${num(cy - h / 2)} L${num(cx)} ${num(cy + h / 2)} Z" fill="${color}"/>`;
}

function charWidth(ch, size) {
  const cp = ch.codePointAt(0);
  if (cp >= 0x2e80) return size;
  if (ch === ' ') return size * 0.34;
  if (ch === '·' || ch === '•') return size * 0.5;
  if (ch === 'i' || ch === 'l' || ch === 'I' || ch === '.' || ch === ',' || ch === ':' || ch === ';' || ch === '!' || ch === "'" || ch === '|') return size * 0.32;
  if (ch === '/' || ch === '-' || ch === '(' || ch === ')' || ch === '[' || ch === ']') return size * 0.42;
  if (ch === 'm' || ch === 'M' || ch === 'W' || ch === 'w') return size * 0.82;
  if (/[A-Z]/.test(ch)) return size * 0.67;
  if (/[0-9]/.test(ch)) return size * 0.6;
  if (/[a-z]/.test(ch)) return size * 0.55;
  return size * 0.9;
}
function measure(s, size) { let w = 0; for (const ch of s) w += charWidth(ch, size); return w; }
function wrap(s, maxWidth, size) {
  const out = [];
  for (const hard of String(s).split('\n')) {
    const tokens = hard.match(/[A-Za-z0-9_./:+%≥≤×÷-]+|[ \u00a0]+|[\s\S]/gu) || [];
    let cur = '';
    let curW = 0;
    const closing = '，。、；：？！）】》”’';
    for (const tk of tokens) {
      const tw = measure(tk, size);
      if (cur && curW + tw > maxWidth) {
        if (tk.length === 1 && closing.includes(tk)) { cur += tk; curW += tw; continue; }
        out.push(cur.trimEnd());
        cur = tk.trimStart();
        curW = measure(cur, size);
      } else {
        cur += tk;
        curW += tw;
      }
    }
    if (cur || !tokens.length) out.push(cur.trimEnd());
  }
  return out;
}
function bullets(x, startY, items, o = {}) {
  const { size = 9.2, fill = C.body, lineHeight = 14, itemGap = 5, width = 300, dotColor = C.blue, dotR = 1.6, weight = 400, textOffset = 11 } = o;
  let y = startY, out = '';
  for (const item of items) {
    const lines = wrap(item, width, size);
    lines.forEach((ln, j) => {
      if (j === 0) out += circle(x + 2.2, y - 3.1, dotR, { fill: dotColor });
      out += text(x + textOffset, y, ln, { size, fill, weight });
      y += lineHeight;
    });
    y += itemGap;
  }
  return { svg: out, endY: y - itemGap - lineHeight };
}
function paragraph(x, startY, lines, o = {}) {
  const { size = 9.4, fill = C.body, lineHeight = 15, weight = 400 } = o;
  let out = '';
  lines.forEach((ln, i) => { out += text(x, startY + i * lineHeight, ln, { size, fill, lineHeight, weight }); });
  return out;
}

const pages = [];
function addPage(fn) { pages.push(fn); }

// ============================================================================
// P01 · 封面
// ============================================================================
addPage(function p01() {
  let s = rect(0, 0, 960, 540, { fill: '#071426' });
  s += rect(0, 0, 960, 6, { fill: C.blue });
  s += circle(900, 64, 220, { fill: '#0C2238', opacity: 0.72 });
  s += circle(50, 532, 185, { fill: '#0A1B2C', opacity: 0.85 });
  s += text(52, 50, '桂林电子科技大学  ·  计算机网络课程设计', { size: 10.6, weight: 600, fill: '#93C5FD', ls: 0.3 });
  s += text(52, 106, '2026 级  ·  课程设计开题报告  ·  第二版', { size: 10.4, weight: 700, fill: '#60A5FA', ls: 0.4 });
  s += text(52, 174, 'IP 分组转发与路由过程', { size: 39, weight: 700, fill: '#FFFFFF' });
  s += text(52, 226, '演示组件设计', { size: 39, weight: 700, fill: '#FFFFFF' });
  s += rect(52, 248, 74, 4, { rx: 2, fill: '#14B8A6' });
  s += text(52, 285, '选题序号 8 ｜ 教学辅助类 · 网络层 ｜ B 类题（中等） ｜ 4 人小组', { size: 11.6, weight: 600, fill: '#BFDBFE' });
  s += text(52, 318, '面向课堂讲授与习题讲解，把逐层封装、IP 分片重组、最长前缀匹配、', { size: 10.9, fill: '#94A3B8' });
  s += text(52, 338, 'TTL/ICMP 与 NAT 等网络层过程，做成可编辑、可推演、可逐跳回放的桌面组件。', { size: 10.9, fill: '#94A3B8' });
  s += text(52, 395, '汇报人', { size: 8.6, fill: '#64748B' });
  s += text(52, 418, 'XXX', { size: 14.5, weight: 700, fill: '#FFFFFF' });
  s += text(174, 395, '小组成员', { size: 8.6, fill: '#64748B' });
  s += text(174, 418, 'XXX   XXX   XXX   XXX', { size: 14.5, weight: 700, fill: '#FFFFFF' });
  s += text(412, 395, '指导教师', { size: 8.6, fill: '#64748B' });
  s += text(412, 418, 'XXX', { size: 14.5, weight: 700, fill: '#FFFFFF' });
  s += text(52, 482, '2026 年 12 月', { size: 10.2, fill: '#94A3B8' });
  s += text(52, 504, '开题报告  ｜  选题论证 · 方案设计 · 分工计划', { size: 8.4, fill: '#526D89' });

  s += rect(610, 106, 312, 390, { rx: 18, fill: '#04101C', opacity: 0.75 });
  s += rect(604, 98, 312, 390, { rx: 18, fill: '#0D2238', stroke: '#1E3D59', sw: 1 });
  s += text(624, 130, '演示对象  ·  一条分组的转发链路', { size: 9.4, weight: 700, fill: '#60A5FA' });

  s += line(678, 190, 742, 190, { stroke: '#456B8A', sw: 2 });
  s += line(780, 190, 844, 190, { stroke: '#456B8A', sw: 2 });
  s += line(867, 207, 880, 264, { stroke: '#456B8A', sw: 2 });
  const node = (cx, cy, label, fill, stroke) => circle(cx, cy, 18, { fill, stroke, sw: 1.4 }) + text(cx, cy + 3, label, { size: 8.3, weight: 700, fill: '#FFFFFF', anchor: 'middle' });
  s += node(658, 190, 'PC1', '#0D9488', '#5EEAD4');
  s += node(760, 190, 'R1', '#2563EB', '#93C5FD');
  s += node(864, 190, 'R2', '#1D4ED8', '#93C5FD');
  s += node(884, 280, 'PC2', '#0D9488', '#5EEAD4');

  s += rect(626, 238, 238, 102, { rx: 9, fill: '#0A1B2D', stroke: '#1E3A56', sw: 1 });
  s += text(636, 254, 'R1 路由表（最长前缀匹配）', { size: 7.7, weight: 600, fill: '#93C5FD' });
  s += rect(632, 261, 226, 21, { rx: 4, fill: '#2563EB' });
  s += text(642, 275, '10.1.2.0/24', { size: 8.2, weight: 700, fill: '#FFFFFF' });
  s += text(850, 275, '→ R2', { size: 8.2, weight: 700, fill: '#FFFFFF', anchor: 'end' });
  s += text(642, 298, '10.1.0.0/16', { size: 8.1, fill: '#94A3B8' });
  s += text(850, 298, '→ R2', { size: 8.1, fill: '#94A3B8', anchor: 'end' });
  s += text(642, 318, '0.0.0.0/0', { size: 8.1, fill: '#94A3B8' });
  s += text(850, 318, '→ R2', { size: 8.1, fill: '#94A3B8', anchor: 'end' });

  const chips = [
    [624, 352, 132, 36, 'A  界面与拓扑', '#E8F0FF', '#1D4ED8'],
    [764, 352, 132, 36, 'B  网络模型与路由', '#DDF5EE', '#115E59'],
    [624, 394, 132, 36, 'C  分组协议与可视化', '#FFF1DC', '#B45309'],
    [764, 394, 132, 36, 'D  习题与教学案例', '#EEE8FF', '#6D28D9'],
  ];
  for (const [x, y, w, h, label, fill, color] of chips) {
    s += rect(x, y, w, h, { rx: 8, fill });
    s += text(x + w / 2, y + 22, label, { size: 8.5, weight: 700, fill: color, anchor: 'middle' });
  }
  s += text(760, 458, '4 人小组  ·  四责协同', { size: 8.3, fill: '#5B7794', anchor: 'middle' });
  return svgDoc(s);
});

// ============================================================================
// P02 · 选题背景
// ============================================================================
addPage(function p02() {
  let s = header('01 / 选题背景', '网络层过程抽象，课堂“讲得清”但学生“推不出”', '静态插图只给结论，封装、分片、选路与差错处理缺少可操作、可回放的推演载体', 2);
  const rows = [
    { y: 124, color: '#2563EB', tint: '#E8F0FF', num: '01', title: '协议过程看不见', lines: ['逐层封装、IP 分片偏移、最长前缀匹配步骤多，', '教材静态图难以说明“每一步为什么这样走”。'] },
    { y: 232, color: '#0D9488', tint: '#E0F5F2', num: '02', title: '课堂演示难回放', lines: ['教师投屏需要边讲边演、单步暂停与倍速；', '学生课后缺少同一案例的重复操作入口。'] },
    { y: 340, color: '#D97706', tint: '#FFF1DC', num: '03', title: '习题训练缺核对', lines: ['学生修改目的 IP、MTU、DF、TTL 后，', '难以逐步核对分片、匹配与下一跳是否正确。'] },
  ];
  for (const r of rows) {
    s += rect(44, r.y, 528, 96, { rx: 13, fill: '#FFFFFF', stroke: C.border, sw: 1 });
    s += rect(44, r.y, 5, 96, { rx: 2.5, fill: r.color });
    s += circle(89, r.y + 48, 21, { fill: r.tint });
    s += text(89, r.y + 52, r.num, { size: 11.2, weight: 700, fill: r.color, anchor: 'middle' });
    s += text(128, r.y + 35, r.title, { size: 15.2, weight: 700, fill: C.ink });
    s += paragraph(128, r.y + 59, r.lines, { size: 10.45, fill: C.body, lineHeight: 17 });
  }

  s += rect(592, 124, 324, 342, { rx: 16, fill: C.ink });
  s += text(618, 155, '选题定位', { size: 10.5, weight: 700, fill: '#60A5FA' });
  s += text(618, 199, '从“只记结论”', { size: 26.8, weight: 700, fill: '#FFFFFF' });
  s += text(618, 237, '到“理解推演”', { size: 26.8, weight: 700, fill: '#FFFFFF' });
  s += rect(618, 255, 72, 4, { rx: 2, fill: '#14B8A6' });
  s += paragraph(618, 284, [
    '面向课堂讲授与习题讲解的教学演示与',
    '习题验证工具：编辑拓扑与报文参数，',
    '逐步观察每一步的输入、判定依据、',
    '字段变化与输出，并可逐跳回放核对。',
  ], { size: 10.35, fill: '#CBD5E1', lineHeight: 17 });
  const pts = [
    ['可编辑的假设实验：', 'MTU、DF、TTL 与路由表均可改'],
    ['单一事件源可回放：', '动画、时间线与导出一致'],
    ['规范与抓包可对照：', 'RFC/教材 + Wireshark 复核'],
  ];
  let yy = 372;
  for (const [a, b] of pts) {
    s += circle(622, yy - 3, 2.4, { fill: '#2DD4BF' });
    s += text(633, yy, a, { size: 9.35, weight: 700, fill: '#E2E8F0' });
    const w = measure(a, 9.35);
    s += text(633 + w + 1, yy, b, { size: 9.35, fill: '#B6C5D6' });
    yy += 23;
  }
  s += pill(592, 474, 324, 28, 'B 类题（中等）· 网络层 · 四人团队', { fill: '#E8F0FF', fillText: '#2563EB', size: 9.3, weight: 700 });
  s += footer(2);
  return svgDoc(lightPage(s));
});

// ============================================================================
// P03 · 选题内容（六项）
// ============================================================================
addPage(function p03() {
  let s = header('02 / 选题内容', '六大功能模块，构成完整推演闭环', '围绕选题第 8 题，从拓扑与配置到可视化、习题与验证，把每一步输入、判定和输出摆出来', 3);
  const cards = [
    { num: '01', title: '拓扑编辑与案例管理', roles: ['A'], main: 'A', lines: ['设备库含 PC、路由器、交换机、', '服务器、防火墙；支持拖拽、连线、', '增删改与拓扑保存、加载、导入导出；', '模板载入为可编辑副本。'] },
    { num: '02', title: '设备与路由配置', roles: ['A', 'B'], main: 'A', lines: ['配置设备名、接口、IP/掩码、MAC、', '网关与接口启停；直连路由自动生成，', '静态路由可增删改并记录优先级。'] },
    { num: '03', title: 'IP 分组处理', roles: ['C'], main: 'C', lines: ['字段级展示帧、IP 首部、传输层端口', '与数据；完成逐层封装与解封装。', '按 MTU 与 DF 计算片长、偏移、MF，', '在目的主机完成重组。'] },
    { num: '04', title: '路由转发与最长前缀匹配', roles: ['B'], main: 'B', lines: ['源主机判断同网段或默认网关；', '路由器逐跳查表，对每个候选给出', '掩码匹配、前缀长度与胜出原因，', '选最长前缀，不以“只给下一跳”代替过程。'] },
    { num: '05', title: '协议交互与异常演示', roles: ['C'], main: 'C', lines: ['生成 TTL 超时、目的不可达、需要分片', '但 DF 置位等 ICMP 差错；演示 NAT', '地址/端口映射与反向转换；基础过滤', '按序匹配并记录命中规则。'] },
    { num: '06', title: '可视化、习题与测试', roles: ['A', 'C', 'D'], main: 'A', lines: ['拓扑动画、报文结构、事件时间线联动；', '单步/暂停/继续/重置/倍速/回放/导出；', '内置题库含固定案例题与参数变化题，', '自动判分、解析、错题记录；单测 + 抓包对照。'] },
  ];
  for (let i = 0; i < cards.length; i++) {
    const c = cards[i];
    const x = 44 + (i % 3) * 294;
    const y = 118 + Math.floor(i / 3) * 174;
    const role = ROLES[c.main];
    s += rect(x, y, 280, 162, { rx: 12, fill: '#FFFFFF', stroke: C.border, sw: 1 });
    s += rect(x + 16, y + 15, 32, 32, { rx: 8, fill: role.tint });
    s += text(x + 32, y + 36.5, c.num, { size: 9.8, weight: 700, fill: role.dark, anchor: 'middle' });
    s += text(x + 57, y + 31.5, c.title, { size: 13.9, weight: 700, fill: C.ink });
    s += rolePillsRight(c.roles, x + 264, y + 17, 17);
    s += paragraph(x + 16, y + 76, c.lines, { size: 9.95, fill: C.body, lineHeight: 15.7 });
  }
  s += rect(44, 466, 868, 32, { rx: 8, fill: C.navy });
  s += text(478, 486.2, '选题要求   ≥6 节点可编辑拓扑  ·  完整候选比较  ·  MTU 576/1500/9000 与 DF  ·  逐跳回放  ·  结果导出  ·  抓包对照', { size: 9.0, weight: 600, fill: '#E2E8F0', anchor: 'middle' });
  s += footer(3);
  return svgDoc(lightPage(s));
});

// ============================================================================
// P04 · 总体方案：四层架构
// ============================================================================
addPage(function p04() {
  let s = header('03 / 总体方案', '分层解耦的系统架构', '统一拓扑模型 + 模拟调度 + 专项模块 + 事件记录 + 可视化界面；各层通过明确接口通信', 4);
  const rows = [
    { y: 116, h: 58, title: '可视化界面层', codes: ['A', 'C'] },
    { y: 182, h: 58, title: '模拟调度与接口', codes: ['B', 'C'] },
    { y: 248, h: 80, title: '专项模拟 / 规则层', codes: ['B', 'C'] },
    { y: 336, h: 58, title: '数据与事件层', codes: ['A', 'B', 'C', 'D'] },
  ];
  for (const r of rows) {
    s += rect(44, r.y, 170, r.h, { rx: 10, fill: C.navy });
    s += text(129, r.y + (r.h > 60 ? 27 : 24), r.title, { size: 12.3, weight: 700, fill: '#FFFFFF', anchor: 'middle' });
    const total = r.codes.length * 19 + (r.codes.length - 1) * 4;
    s += rolePills(r.codes, 129 - total / 2, r.y + (r.h > 60 ? 37 : 35), 17).svg;
    s += rect(226, r.y, 690, r.h, { rx: 10, fill: '#FFFFFF', stroke: C.border, sw: 1 });
  }

  // Row 1 chips
  const row1 = [
    [130, '拓扑编辑 / 属性面板', ROLES.A.tint, ROLES.A.dark],
    [86, '播放控件', ROLES.A.tint, ROLES.A.dark],
    [124, '封装动画 / 解封装', ROLES.C.tint, ROLES.C.dark],
    [124, '报文结构 / 时间线', ROLES.C.tint, ROLES.C.dark],
    [170, '动画与回放联调', ROLES.C.tint, ROLES.C.dark],
  ];
  let cx = 238;
  for (const [w, label, fill, color] of row1) {
    s += rect(cx, 131, w, 28, { rx: 6, fill });
    s += text(cx + w / 2, 149, label, { size: 9.3, weight: 600, fill: color, anchor: 'middle' });
    cx += w + 8;
  }
  // Row 2 chips
  const row2 = [
    [170, '拓扑与配置合法性检查', ROLES.B.tint, '#115E59'],
    [168, '模拟初始化 / 单步推进', ROLES.B.tint, '#115E59'],
    [154, '统一模拟调用接口', ROLES.B.tint, '#115E59'],
    [150, '步骤事件 JSON 契约', '#E2E8F0', C.ink],
  ];
  cx = 238;
  for (const [w, label, fill, color] of row2) {
    s += rect(cx, 197, w, 28, { rx: 6, fill });
    s += text(cx + w / 2, 215, label, { size: 9.3, weight: 600, fill: color, anchor: 'middle' });
    cx += w + 8;
  }
  // Row 3 specialist modules
  s += rect(238, 257, 329, 62, { rx: 8, fill: ROLES.B.tint });
  s += text(252, 277, 'B  网络模型与路由', { size: 11.2, weight: 700, fill: ROLES.B.dark });
  s += text(252, 295, '统一拓扑模型 · 接口/路由配置 · 直连/静态路由', { size: 9.05, fill: '#115E59' });
  s += text(252, 311, '最长前缀匹配 · 下一跳/出接口 · 逐跳转发/TTL', { size: 9.05, fill: '#115E59' });
  s += rect(575, 257, 329, 62, { rx: 8, fill: ROLES.C.tint });
  s += text(589, 277, 'C  分组协议与异常', { size: 11.2, weight: 700, fill: ROLES.C.dark });
  s += text(589, 295, 'IP 封装/解封装 · 分片/重组 · 目的主机重组', { size: 9.05, fill: '#B45309' });
  s += text(589, 311, 'ICMP/NAT/基础过滤 · 协议测试与 Wireshark 对照', { size: 9.05, fill: '#B45309' });
  // Row 4 chips
  const row4 = [
    [184, '拓扑 / 链路 / 路由 JSON', ROLES.A.tint, ROLES.A.dark],
    [138, '基础案例与模板', ROLES.A.tint, ROLES.A.dark],
    [200, 'SimulationState / 事件记录', ROLES.B.tint, ROLES.B.dark],
    [120, '题库任务定义', ROLES.D.tint, ROLES.D.dark],
  ];
  cx = 238;
  for (const [w, label, fill, color] of row4) {
    s += rect(cx, 351, w, 28, { rx: 6, fill });
    s += text(cx + w / 2, 369, label, { size: 9.3, weight: 600, fill: color, anchor: 'middle' });
    cx += w + 8;
  }
  // Bottom contract / flow
  s += rect(44, 406, 868, 64, { rx: 12, fill: C.navy });
  s += rect(60, 420, 3, 11, { rx: 1.5, fill: '#60A5FA' });
  s += text(72, 430, '数据流：拓扑/案例 JSON（A）→ 模拟调度（B·C）→ 有序事件记录（B·C）→ 动画/回放/导出（A·C）', { size: 9.35, weight: 600, fill: '#E2E8F0' });
  s += text(72, 447, '关键约定：引擎只计算并产生有序事件；动画、报文结构、时间线与导出读取同一事件序列；固定输入与版本时序列一致。', { size: 8.35, fill: '#B6C5D6' });
  s += text(72, 461, '习题判分（D）复用同一模拟输出；界面显示值可回溯到事件与规则依据。', { size: 8.35, fill: '#93C5FD' });
  s += footer(4);
  return svgDoc(lightPage(s));
});

// ============================================================================
// P05 · 技术路线
// ============================================================================
addPage(function p05() {
  let s = header('04 / 技术路线', '单一事实源：引擎输出事件，驱动全部视图', '先冻结数据模型与事件契约，再并行开发；界面只渲染事件，不重复实现协议规则', 5);
  const cards = [
    { x: 44, title: '场景输入', roles: ['A', 'B'], dot: ROLES.A.color, items: ['拓扑节点、设备接口与链路', '接口 IP、直连/静态路由、MTU', '目的地址、DF、TTL 等报文参数'] },
    { x: 263, title: '协议推演引擎', roles: ['B', 'C'], dot: ROLES.B.color, items: ['B：LPM、逐跳转发、TTL', 'C：封装、分片、ICMP/NAT/过滤', '统一调度：单步推进、状态快照', '脱离界面：纯函数与规则单测'] },
    { x: 482, title: '步骤事件 JSON', roles: ['B', 'C'], dot: C.ink, items: ['事件序号、类型、设备与关联对象', '输入、全部候选、状态变化、依据', '分片记录片长、偏移、MF、校验和', 'B·C 共同维护，接口变更留痕'] },
    { x: 701, title: '渲染与回放', roles: ['A', 'C', 'D'], dot: ROLES.C.color, items: ['C：动画、报文结构、事件时间线', 'A：拓扑高亮、播放控件', 'D：习题界面读取同一引擎结果', '单步 / 暂停 / 倍速 / 回放 / 导出'] },
  ];
  const w = 205, h = 150, y = 116;
  for (const c of cards) {
    s += rect(c.x, y, w, h, { rx: 14, fill: '#FFFFFF', stroke: C.border, sw: 1 });
    s += rolePills(c.roles, c.x + 14, y + 13, 17).svg;
    s += text(c.x + 15, y + 51, c.title, { size: 15.3, weight: 700, fill: C.ink });
    const b = bullets(c.x + 15, y + 77, c.items, { size: 9.3, fill: C.body, lineHeight: 15.0, itemGap: 1.6, width: 164, dotColor: c.dot, dotR: 1.45, textOffset: 10.5 });
    s += b.svg;
  }
  s += rightTri(256, 191, '#94A3B8', 6, 8);
  s += rightTri(475, 191, '#94A3B8', 6, 8);
  s += rightTri(694, 191, '#94A3B8', 6, 8);

  s += rect(44, 280, 868, 194, { rx: 14, fill: '#FFFFFF', stroke: C.border, sw: 1 });
  s += text(60, 305, '技术路线：先核心闭环、后增强扩展', { size: 14.3, weight: 700, fill: C.ink });
  s += text(896, 305, '拟按六周推进 · 具体组件性能待原型验证', { size: 8.45, fill: C.muted, anchor: 'end' });
  const steps = [
    ['01', '需求与规范梳理', '#EEF4FF', '#2563EB'],
    ['02', '数据模型与事件格式', '#EEF4FF', '#2563EB'],
    ['03', '独立引擎及规则测试', '#EAF7F5', '#0D9488'],
    ['04', '最小可用界面', '#EAF7F5', '#0D9488'],
    ['05', '功能集成与交互完善', '#FFF6EA', '#D97706'],
    ['06', '对照测试与文档交付', '#F3EDFF', '#7C3AED'],
  ];
  for (let i = 0; i < steps.length; i++) {
    const [n, label, fill, numColor] = steps[i];
    const x = 60 + i * 140;
    s += rect(x, 318, 132, 46, { rx: 8, fill });
    s += text(x + 10, 345, n, { size: 8.8, weight: 700, fill: numColor });
    s += text(x + 28, 345, label, { size: 9.25, weight: 600, fill: C.text });
    if (i < steps.length - 1) s += rightTri(x + 136, 341, '#94A3B8', 4, 6);
  }
  s += rect(60, 382, 60, 20, { rx: 10, fill: C.navy });
  s += text(90, 395.4, '核心闭环', { size: 8.35, weight: 700, fill: '#FFFFFF', anchor: 'middle' });
  s += text(129, 395.5, '编辑拓扑 → 配置路由 → 封装 → 分片 → 最长前缀匹配 → 逐跳转发 → 事件回放', { size: 9.05, weight: 600, fill: C.text });
  s += text(129, 413, '随后补齐：ICMP 差错 · NAT 示意 · 基础过滤 · 内置习题（固定案例 + 参数变化）', { size: 8.75, fill: C.muted });
  s += rect(60, 431, 832, 29, { rx: 8, fill: '#F1F5F9' });
  s += text(74, 450, '技术栈：Python 3 · PySide6（优先）/ PyQt5（备选）· Qt Graphics View · JSON 持久化 · Qt 定时器/动画 · 单元测试 + Wireshark · 独立桌面 · 离线运行', { size: 8.55, fill: C.body });
  s += footer(5);
  return svgDoc(lightPage(s));
});

// ============================================================================
// P06 · 关键设计（一）：封装解封装 + 分片重组
// ============================================================================
addPage(function p06() {
  let s = header('05 / 关键设计（一）', '封装解封装与 IP 分片：把计算过程逐字段摊开', '所有数值由协议引擎按规范计算并生成步骤，界面只做同步高亮与解释', 6);
  // Left card: encapsulation / decapsulation
  s += rect(44, 116, 410, 386, { rx: 14, fill: '#FFFFFF', stroke: C.border, sw: 1 });
  s += text(64, 146, '① 逐层封装 / 解封装推演', { size: 15.4, weight: 700, fill: C.ink });
  s += text(64, 168, '发送端逐层添加首部；接收端反向校验并剥离，重组后再解封装', { size: 9.15, fill: C.muted });
  const bx = 125, bw = 310;
  const block = (x, y, w, h, label, fill, color, size = 9.6, weight = 600) => rect(x, y, w, h, { rx: 4, fill }) + text(x + w / 2, y + h / 2 + size * 0.34, label, { size, weight, fill: color, anchor: 'middle' });
  const rowsY = [190, 240, 288, 336];
  ['应用层', '传输层', '网络层', '链路层'].forEach((lab, i) => {
    s += text(64, rowsY[i] + 19, lab, { size: 9.8, weight: 600, fill: C.text });
  });
  // arrows
  s += downTri(280, 229, '#94A3B8', 12, 8);
  s += downTri(280, 278, '#94A3B8', 12, 8);
  s += downTri(280, 326, '#94A3B8', 12, 8);
  // application
  s += block(bx, rowsY[0], bw, 30, '应用数据', '#E8F0FF', '#1E3A8A', 10.2);
  // transport
  s += block(bx, rowsY[1], 98, 30, '传输层首部', '#2563EB', '#FFFFFF', 9.35);
  s += block(bx + 98, rowsY[1], 212, 30, '应用数据', '#E8F0FF', '#1E3A8A', 10.2);
  // network
  s += block(bx, rowsY[2], 82, 30, 'IP 首部', '#0D9488', '#FFFFFF', 9.35);
  s += block(bx + 82, rowsY[2], 80, 30, '传输首部', '#2563EB', '#FFFFFF', 9.15);
  s += block(bx + 162, rowsY[2], 148, 30, '应用数据', '#E8F0FF', '#1E3A8A', 10.2);
  // link
  s += block(bx, rowsY[3], 70, 30, '帧首部', '#D97706', '#FFFFFF', 9.15);
  s += block(bx + 70, rowsY[3], 62, 30, 'IP 首部', '#0D9488', '#FFFFFF', 8.8);
  s += block(bx + 132, rowsY[3], 60, 30, '传输首部', '#2563EB', '#FFFFFF', 8.6);
  s += block(bx + 192, rowsY[3], 80, 30, '数据', '#E8F0FF', '#1E3A8A', 9.8);
  s += block(bx + 272, rowsY[3], 38, 30, 'FCS', '#DC2626', '#FFFFFF', 9.0);
  const leftNotes = bullets(65, 386, [
    '应用数据 → 传输层段 → IP 数据报 → 以太网帧',
    '每层保留“本层首部 + 上层数据单元”的对应关系，字段可查看含义。',
    '传输层、链路层按教学需要简化；解封装展示最终还原的数据内容。',
  ], { size: 9.0, fill: C.body, lineHeight: 14.3, itemGap: 3.0, width: 350, dotColor: C.blue, dotR: 1.45, textOffset: 10 });
  s += leftNotes.svg;
  s += rect(64, 438, 370, 42, { rx: 8, fill: '#E8F0FF' });
  s += text(76, 455, '推演输出', { size: 9.0, weight: 700, fill: '#1D4ED8' });
  s += text(128, 455, '每层首部字段、数据单元与对应关系；', { size: 9.0, fill: '#1E40AF' });
  s += text(76, 470, '支持单步回放与字段解释，解封装展示最终还原的数据。', { size: 9.0, fill: '#1E40AF' });

  // Right card: IP fragmentation and reassembly
  s += rect(468, 116, 448, 386, { rx: 14, fill: '#FFFFFF', stroke: C.border, sw: 1 });
  s += text(488, 146, '② IP 分片与重组推演', { size: 15.4, weight: 700, fill: C.ink });
  s += rect(488, 176, 408, 28, { rx: 6, fill: ROLES.B.tint });
  s += text(498, 194, 'L=4000 B，h=20 B，MTU=1500 B → M=floor((1500−20)/8)×8=1480 B', { size: 9.15, fill: '#115E59', weight: 600 });
  // table
  const cols = [488, 566, 658, 768, 820, 896];
  const heads = ['分片', '载荷长度/B', '片偏移（8 B 单位）', 'MF', '总长度/B'];
  s += rect(488, 212, 408, 25, { rx: 4, fill: C.ink });
  const colCenter = (i) => (cols[i] + cols[i + 1]) / 2;
  heads.forEach((h, i) => { s += text(colCenter(i), 228.7, h, { size: 8.5, weight: 600, fill: '#FFFFFF', anchor: 'middle' }); });
  const tableRows = [
    ['第 1 片', '1480', '0', '1', '1500'],
    ['第 2 片', '1480', '185', '1', '1500'],
    ['第 3 片', '1040', '370', '0', '1060'],
  ];
  tableRows.forEach((row, ri) => {
    const ty = 237 + ri * 25;
    s += rect(488, ty, 408, 25, { fill: ri % 2 === 0 ? '#FFFFFF' : '#F8FAFC' });
    s += line(488, ty + 25, 896, ty + 25, { stroke: '#E8EEF6', sw: 0.7 });
    row.forEach((v, ci) => {
      s += text(colCenter(ci), ty + 16.2, v, { size: 9.35, weight: ci === 0 ? 600 : 400, fill: ci === 0 ? C.ink : C.body, anchor: 'middle' });
    });
  });
  const rb = bullets(489, 334, [
    '覆盖 MTU 576/1500/9000 与 DF=0/1；576 B 时每片载荷 552 B，9000 B 本例不分片。',
    '除最后一片外，每片载荷长度为 8 B 的倍数，MF=1；每片重算总长度与首部校验和；片偏移 = 载荷首字节位置 ÷ 8。',
    'DF=1 且超 MTU：源主机拒绝发送；路由器丢弃并回 ICMP 3/4。',
    '目的主机按源/目的 IP、协议、标识归组，按偏移放入重组缓存；收齐且区间完整后交付上层。',
  ], { size: 9.05, fill: C.body, lineHeight: 14.8, itemGap: 2.8, width: 394, dotColor: ROLES.C.color, dotR: 1.45, textOffset: 10 });
  s += rb.svg;
  s += rect(488, 438, 408, 42, { rx: 8, fill: ROLES.C.tint });
  s += text(500, 455, '对照与边界', { size: 9.0, weight: 700, fill: '#B45309' });
  s += text(566, 455, '分片结果与 Wireshark 实际抓包逐字段比对；', { size: 9.0, fill: '#92400E' });
  s += text(500, 470, '差异与教学简化写入报告，不把演示模型当作完整协议栈。', { size: 9.0, fill: '#92400E' });
  s += footer(6);
  return svgDoc(lightPage(s));
});

// ============================================================================
// P07 · 关键设计（二）：LPM / TTL / NAT / 过滤
// ============================================================================
addPage(function p07() {
  let s = header('05 / 关键设计（二）', '最长前缀匹配、TTL/ICMP、NAT 与过滤：每一步都给出证据', '匹配过程与路由表逐条对应；差错、转换与过滤按报文时间线关联', 7);
  // LPM card
  s += rect(44, 116, 500, 386, { rx: 14, fill: '#FFFFFF', stroke: C.border, sw: 1 });
  s += text(64, 146, '③ 路由表最长前缀匹配推演', { size: 15.4, weight: 700, fill: C.ink });
  s += text(64, 168, '目的地址 10.1.2.130 → 逐条比较掩码匹配与前缀长度，选出最长匹配', { size: 9.1, fill: C.muted });
  s += rect(64, 180, 460, 25, { rx: 6, fill: ROLES.A.tint });
  s += text(76, 196.5, '示例：全部候选逐条计算，记录匹配依据；不只输出“下一跳 R2”。', { size: 8.95, fill: '#1E40AF', weight: 600 });
  const cols = [64, 194, 262, 334, 474, 524];
  const heads = ['候选路由', '掩码匹配', '匹配位数', '判定', '下一跳'];
  s += rect(64, 216, 460, 25, { rx: 4, fill: C.ink });
  const ccenter = (i) => (cols[i] + cols[i + 1]) / 2;
  heads.forEach((h, i) => { s += text(ccenter(i), 232.5, h, { size: 8.75, weight: 600, fill: '#FFFFFF', anchor: 'middle' }); });
  const rows = [
    ['10.1.2.0/24', '✓', '24', '最长匹配，胜出', 'R2'],
    ['10.1.0.0/16', '✓', '16', '被更长前缀覆盖', 'R2'],
    ['10.0.0.0/8', '✓', '8', '被更长前缀覆盖', 'R1'],
    ['192.168.0.0/16', '×', '—', '网络位不一致，排除', '—'],
    ['0.0.0.0/0', '✓', '0', '默认路由，仅作兜底', 'R3'],
  ];
  rows.forEach((row, ri) => {
    const ty = 241 + ri * 26;
    const win = ri === 0;
    s += rect(64, ty, 460, 26, { fill: win ? '#DCFCE7' : (ri % 2 === 0 ? '#F8FAFC' : '#FFFFFF') });
    s += line(64, ty + 26, 524, ty + 26, { stroke: win ? '#BBF7D0' : '#E8EEF6', sw: 0.75 });
    row.forEach((v, ci) => {
      s += text(ccenter(ci), ty + 17, v, { size: 9.25, weight: win ? 700 : (ci === 0 ? 600 : 400), fill: win ? '#166534' : (ci === 0 ? C.ink : C.body), anchor: 'middle' });
    });
  });
  const flow = ['① 提取目的 IP', '② 逐条掩码求网络位', '③ 记录匹配前缀长度', '④ 取最长者', '⑤ 输出下一跳 + 证据'];
  flow.forEach((lab, i) => {
    const x = 64 + i * 93;
    s += rect(x, 382, 88, 24, { rx: 12, fill: '#F1F5F9' });
    s += text(x + 44, 397.4, lab, { size: 8.15, weight: 600, fill: C.text, anchor: 'middle' });
  });
  const lb = bullets(65, 423, [
    '每条候选生成一条比较事件，记录匹配位数以及胜出或淘汰原因。',
    '无匹配（含默认路由）时丢弃，并按条件生成网络/主机不可达 ICMP。',
    '同长度按优先级/度量比较，必要时保持路由表顺序；改表只影响后续推演，历史事件保留原判定。',
  ], { size: 9.0, fill: C.body, lineHeight: 14.2, itemGap: 2.8, width: 438, dotColor: C.blue, dotR: 1.45, textOffset: 10 });
  s += lb.svg;

  // Right top: TTL / ICMP
  s += rect(558, 116, 358, 178, { rx: 14, fill: '#FFFFFF', stroke: C.border, sw: 1 });
  s += text(576, 143, '④ TTL 递减与 ICMP 差错', { size: 14.1, weight: 700, fill: C.ink });
  s += text(576, 164, '路由器先检查 TTL：≤1 置 0 丢弃；>1 减 1 后转发', { size: 8.8, fill: C.muted });
  const nodeXs = [592, 698, 804];
  const nodeData = [['PC1', '#0D9488', '发送 TTL=2', C.muted], ['R1', '#2563EB', 'TTL=1 → 转发', C.muted], ['R2', '#DC2626', 'TTL→0 丢弃', '#B91C1C']];
  nodeXs.forEach((nx, i) => {
    s += rect(nx, 180, 78, 28, { rx: 6, fill: nodeData[i][1] });
    s += text(nx + 39, 198.5, nodeData[i][0], { size: 9.2, weight: 700, fill: '#FFFFFF', anchor: 'middle' });
    s += text(nx + 39, 226, nodeData[i][2], { size: 8.5, weight: i === 2 ? 700 : 400, fill: nodeData[i][3], anchor: 'middle' });
  });
  s += line(674, 196, 680, 196, { stroke: '#94A3B8', sw: 1.4 });
  s += rightTri(684, 196, '#94A3B8', 6, 8);
  s += line(780, 196, 786, 196, { stroke: '#94A3B8', sw: 1.4 });
  s += rightTri(790, 196, '#94A3B8', 6, 8);
  s += rect(576, 234, 322, 24, { rx: 6, fill: ROLES.C.tint });
  s += text(586, 250.3, '置 0 丢弃 → 向源主机返回 ICMP 时间超过（Type 11 / Code 0）', { size: 8.3, weight: 600, fill: '#92400E' });
  s += text(576, 275, '另：目的不可达 → Type 3；DF=1 超 MTU → Type 3 / Code 4。', { size: 8.45, fill: C.body });

  // Right bottom: NAT + filtering
  s += rect(558, 304, 358, 198, { rx: 14, fill: '#FFFFFF', stroke: C.border, sw: 1 });
  s += text(576, 331, '⑤ NAT 映射与基础过滤（教学示意）', { size: 14.1, weight: 700, fill: C.ink });
  s += text(576, 351, '出向', { size: 8.2, weight: 700, fill: C.muted });
  s += rect(576, 360, 144, 27, { rx: 5, fill: ROLES.A.tint });
  s += text(648, 377.7, '192.168.1.10:52341', { size: 8.45, weight: 600, fill: ROLES.A.dark, anchor: 'middle' });
  s += rect(748, 360, 150, 27, { rx: 5, fill: ROLES.B.tint });
  s += text(823, 377.7, '202.118.1.5:62001', { size: 8.45, weight: 600, fill: ROLES.B.dark, anchor: 'middle' });
  s += line(722, 373.5, 736, 373.5, { stroke: '#64748B', sw: 1.4 });
  s += rightTri(742, 373.5, '#64748B', 6, 8);
  s += text(576, 405, '映射表  TCP：192.168.1.10:52341 ⇄ 202.118.1.5:62001', { size: 8.45, weight: 600, fill: C.ink });
  s += text(576, 424, '按（协议，内网 IP，源端口）建映射，改写地址/端口并更新', { size: 8.45, fill: C.body });
  s += text(576, 438, 'IP 首部与传输层校验和；回程按公网地址/端口反查还原。', { size: 8.45, fill: C.body });
  s += line(576, 448, 898, 448, { stroke: '#E2E8F0', sw: 0.8 });
  s += text(576, 464, '基础过滤：按配置顺序逐条匹配，首条命中生效并记录规则编号；', { size: 8.45, fill: '#92400E' });
  s += text(576, 479, '未命中执行默认动作。仅演示规则与转发的关系，不扩展复杂 ACL。', { size: 8.45, fill: '#92400E' });
  s += footer(7);
  return svgDoc(lightPage(s));
});

// ============================================================================
// P08 · 交互设计
// ============================================================================
addPage(function p08() {
  let s = header('06 / 交互设计', '一个界面完成：编辑拓扑、逐步推演、回放核对', '演示模式面向课堂投屏，习题模式面向学生自测；两者共享同一引擎结果与回放组件', 8);
  // desktop frame
  s += rect(44, 120, 588, 372, { rx: 20, fill: C.ink });
  s += rect(53, 129, 570, 354, { rx: 13, fill: '#F8FAFC' });
  s += text(72, 154.5, 'IP 分组转发与路由过程演示组件', { size: 9.1, weight: 700, fill: C.ink });
  s += pill(374, 139, 68, 20, '演示模式', { fill: C.blue, fillText: '#FFFFFF', size: 8.15, weight: 700 });
  s += pill(448, 139, 68, 20, '习题模式', { fill: '#FFFFFF', fillText: C.ink, size: 8.15, weight: 600, stroke: C.border });
  s += pill(522, 139, 84, 20, '投屏 · 1080p', { fill: ROLES.C.tint, fillText: ROLES.C.dark, size: 8.1, weight: 700 });
  s += line(62, 170, 614, 170, { stroke: '#E2E8F0', sw: 0.8 });
  // topology panel
  s += rect(62, 178, 262, 194, { rx: 8, fill: '#FFFFFF', stroke: C.border, sw: 1 });
  s += text(74, 196, '拓扑编辑区（≥ 6 节点）', { size: 8.5, weight: 700, fill: C.ink });
  const links = [[92, 230, 153, 230], [153, 230, 214, 230], [153, 230, 153, 281], [92, 230, 92, 281], [153, 281, 244, 281], [214, 230, 244, 281]];
  links.forEach(([x1, y1, x2, y2]) => { s += line(x1, y1, x2, y2, { stroke: '#94A3B8', sw: 1.5 }); });
  const topoNodes = [[92, 230, 'PC1', '#0D9488'], [153, 230, 'R1', '#2563EB'], [214, 230, 'R2', '#1D4ED8'], [92, 281, 'PC3', '#0D9488'], [153, 281, 'R3', '#2563EB'], [244, 281, 'PC2', '#0D9488']];
  topoNodes.forEach(([nx, ny, lab, fill]) => {
    s += circle(nx, ny, 13, { fill, stroke: '#FFFFFF', sw: 1.2 });
    s += text(nx, ny + 2.7, lab, { size: 7.25, weight: 700, fill: '#FFFFFF', anchor: 'middle' });
  });
  s += text(74, 346, '拖拽节点 · 配置链路 MTU 与接口 IP', { size: 7.35, fill: C.muted });
  s += text(74, 358, '编辑路由表 · 保存 / 导入导出', { size: 7.35, fill: C.muted });
  // right interaction panel
  s += rect(334, 178, 280, 194, { rx: 8, fill: '#FFFFFF', stroke: C.border, sw: 1 });
  s += text(346, 196, '推演步骤  07 / 16  ·  最长前缀匹配', { size: 8.45, weight: 700, fill: C.ink });
  const candRows = [
    [203, '10.1.2.0/24', '24 位匹配 ✓', '胜出 → R2', '#DCFCE7', '#86EFAC', '#166534', true],
    [232, '10.1.0.0/16', '匹配 16 位', '被覆盖', '#F8FAFC', '#E2E8F0', C.body, false],
    [261, '0.0.0.0/0', '匹配 0 位', '默认兜底', '#F8FAFC', '#E2E8F0', C.body, false],
  ];
  for (const [y, c1, c2, c3, fill, stroke, color, win] of candRows) {
    s += rect(346, y, 256, 26, { rx: 5, fill, stroke, sw: 0.9 });
    s += text(356, y + 16.6, c1, { size: 8.15, weight: 700, fill: win ? '#166534' : C.ink });
    s += text(425, y + 16.6, c2, { size: 8.05, weight: win ? 600 : 400, fill: color });
    s += text(594, y + 16.6, c3, { size: 8.05, weight: win ? 700 : 400, fill: color, anchor: 'end' });
  }
  s += rect(346, 298, 256, 64, { rx: 6, fill: '#F8FAFC', stroke: '#E2E8F0', sw: 0.9 });
  s += text(356, 314, '10.1.2.130 与 10.1.2.0/24 网络位完全匹配，前缀最长', { size: 7.4, fill: C.body });
  s += text(356, 326.2, '（24 位），故下一跳为 R2。', { size: 7.4, fill: C.body });
  s += text(356, 338.4, '每个候选条目均保留比较依据，不只给结论。', { size: 7.4, fill: C.body });
  // playback bar
  s += rect(62, 382, 552, 42, { rx: 8, fill: '#FFFFFF', stroke: C.border, sw: 1 });
  s += circle(82, 403, 11.5, { fill: C.blue });
  s += svgPath('M79 397.6 L79 408.4 L88.2 403 Z', { fill: '#FFFFFF' });
  s += circle(110, 403, 11, { fill: '#FFFFFF', stroke: '#CBD5E1', sw: 1 });
  s += rect(106.4, 398.2, 2.2, 9.6, { rx: 1.1, fill: C.body });
  s += rect(111.4, 398.2, 2.2, 9.6, { rx: 1.1, fill: C.body });
  s += circle(138, 403, 11, { fill: '#FFFFFF', stroke: '#CBD5E1', sw: 1 });
  s += text(138, 406.8, '↺', { size: 11.2, weight: 600, fill: C.blue, anchor: 'middle' });
  s += circle(166, 403, 11, { fill: '#FFFFFF', stroke: '#CBD5E1', sw: 1 });
  s += text(166, 405.7, '1×', { size: 7.3, weight: 600, fill: C.body, anchor: 'middle' });
  s += rect(190, 401, 330, 4, { rx: 2, fill: '#E2E8F0' });
  s += rect(190, 401, 144, 4, { rx: 2, fill: C.blue });
  s += circle(334, 403, 6.2, { fill: C.blue, stroke: '#FFFFFF', sw: 1.5 });
  s += text(604, 406.8, '步骤 7 / 16', { size: 7.7, weight: 600, fill: C.muted, anchor: 'end' });
  // status strip
  s += rect(62, 434, 552, 36, { rx: 8, fill: C.ink });
  s += text(338, 449.5, '当前任务：10.1.2.130（DF=0，TTL=64，MTU=1500）→ 下一跳 R2', { size: 8.05, weight: 600, fill: '#FFFFFF', anchor: 'middle' });
  s += text(338, 462, '单步 / 暂停 / 继续 / 重置 / 倍速 / 回放 / 导出结论', { size: 7.25, fill: '#94A3B8', anchor: 'middle' });
  // right feature cards
  const feats = [
    { y: 120, num: '01', color: C.blue, tint: ROLES.A.tint, title: '课堂投屏', lines: ['大字号与高对比配色，关键步骤、字段', '与结论同步高亮，以 1080p 可读性为基线。'] },
    { y: 207, num: '02', color: C.teal, tint: ROLES.B.tint, title: '回放控制', lines: ['单步、暂停、继续、重置、倍速、回放；', '支持逐跳查看与任意步骤回看。'] },
    { y: 294, num: '03', color: C.amber, tint: ROLES.C.tint, title: '字段解释', lines: ['点击首部字段查看长度、含义、常见取值', '与对应知识点，术语与教材保持一致。'] },
    { y: 381, num: '04', color: ROLES.D.color, tint: ROLES.D.tint, title: '习题与导出', lines: ['内置固定案例题与参数变化题；先预测再', '核对，自动判分、解析并记录错题与练习；', '可导出结论与关键事件。'] },
  ];
  for (const f of feats) {
    s += rect(642, f.y, 274, 80, { rx: 10, fill: '#FFFFFF', stroke: C.border, sw: 1 });
    s += circle(664, f.y + 28, 15, { fill: f.tint });
    s += text(664, f.y + 31.2, f.num, { size: 8.3, weight: 700, fill: f.color, anchor: 'middle' });
    s += text(690, f.y + 24.5, f.title, { size: 11.4, weight: 700, fill: C.ink });
    const start = f.num === '04' ? f.y + 42 : f.y + 43.5;
    f.lines.forEach((ln, i) => { s += text(660, start + i * 12, ln, { size: 8.35, fill: C.body }); });
  }
  s += pill(642, 470, 274, 24, '离线可运行 · 画面数值全部来自引擎事件', { fill: ROLES.A.tint, fillText: ROLES.A.dark, size: 8.2, weight: 700 });
  s += footer(8);
  return svgDoc(lightPage(s));
});

// ============================================================================
// P09 · 验证方案
// ============================================================================
addPage(function p09() {
  let s = header('07 / 验证方案', '用固定用例与抓包实测，证明推演结果正确可复现', '按六类验收项组织验证，记录输入条件、操作步骤、关键输出与差异', 9);
  // validation table
  const cols = [44, 136, 356, 616];
  s += rect(44, 116, 572, 30, { rx: 5, fill: C.ink });
  ['验收项', '预期要求', '验证方式'].forEach((h, i) => { s += text(cols[i] + 10, 135.2, h, { size: 9.4, weight: 700, fill: '#FFFFFF' }); });
  const rows = [
    ['拓扑与案例', '≥6 节点可增删改、拖拽连线与参数配置；保存、加载、导入导出，重载后一致，模板以副本载入。', '在 6+ 节点拓扑完成配置与往返保存，核对界面与导出 JSON。'],
    ['封装与解封装', '按层展示帧、IP 首部、传输层端口与数据；字段可解释，解封装后载荷与原数据一致。', '用典型报文逐步核对字段；确认解封装后还原原载荷。'],
    ['分片与重组', '覆盖 MTU 576/1500/9000 与 DF=0/1；每片偏移、长度、MF 正确，重组后还原原载荷。', '核对各片字段与重组结果；与 Wireshark 实际抓包逐项对照。'],
    ['路由与转发', '直连/静态/默认路由逐跳匹配；完整比较候选并选最长前缀，TTL 与下一跳正确。', '构造多前缀、无匹配与多路由跳案例，核对每步判定及 ICMP。'],
    ['NAT 与过滤', '演示地址/端口映射与反向转换；过滤规则按序匹配，首条命中生效并记录规则编号。', '检查转换前后字段、校验和、命中/未命中规则与事件快照。'],
    ['交互与复现', '单步、暂停、继续、重置、倍速、回放可用；相同输入重复运行得到相同事件序列。', '按操作清单重复演示并比较导出结果；记录输入、步骤、输出与差异。'],
  ];
  let ty = 146;
  rows.forEach((r, ri) => {
    s += rect(44, ty, 572, 44, { fill: ri % 2 === 0 ? '#FFFFFF' : '#F8FAFC' });
    s += line(44, ty + 44, 616, ty + 44, { stroke: '#E8EEF6', sw: 0.75 });
    s += text(54, ty + 26.2, r[0], { size: 9.2, weight: 700, fill: C.ink });
    [1, 2].forEach((ci) => {
      const lines = wrap(r[ci], ci === 1 ? 204 : 244, 8.65);
      const blockH = (lines.length - 1) * 12.4 + 8.5;
      const first = ty + (44 - blockH) / 2 + 8.4;
      lines.forEach((ln, li) => { s += text(cols[ci] + 10, first + li * 12.4, ln, { size: 8.65, fill: C.body }); });
    });
    ty += 44;
  });
  // acceptance callout
  s += rect(44, 422, 572, 54, { rx: 10, fill: ROLES.C.tint });
  s += text(58, 441, '验收口径', { size: 9.2, weight: 700, fill: '#B45309' });
  s += text(114, 441, '分片、转发与 TTL 结果须与 Wireshark 实际结果比对，差异写入报告。', { size: 8.55, fill: '#78350F' });
  s += text(58, 455, '演示结论不得与教材公式或协议规范冲突；无法抓包时用构造报文 + Wireshark 解析对照。', { size: 8.55, fill: '#78350F' });
  s += text(58, 469, '教学简化边界在报告中单列，不以“仿真精度”替代规范正确性。', { size: 8.55, fill: '#78350F' });

  // right metrics
  const tileW = 138, tileH = 90;
  const tiles = [
    [632, 116, '≥6', '可编辑节点', '拖拽 · 连线 · 导入导出', '#2563EB', ROLES.A.tint],
    [778, 116, '3 种', 'MTU 覆盖', '576/1500/9000 B · DF=0/1', '#0D9488', ROLES.B.tint],
    [632, 216, '≥3', '基础示例', '同网段 · 单路由 · 多路由逐跳', '#D97706', ROLES.C.tint],
    [778, 216, '1080p', '课堂投影基线', '可读性、对比度与面板宽度', '#7C3AED', ROLES.D.tint],
  ];
  for (const [x, y, big, label, desc, color, tint] of tiles) {
    s += rect(x, y, tileW, tileH, { rx: 12, fill: '#FFFFFF', stroke: C.border, sw: 1 });
    s += circle(x + tileW - 20, y + 18, 15, { fill: tint });
    s += text(x + 14, y + 38, big, { size: 23.0, weight: 700, fill: color });
    s += text(x + 14, y + 57, label, { size: 9.8, weight: 700, fill: C.ink });
    s += text(x + 14, y + 74, desc, { size: 7.45, fill: C.muted });
  }
  // quality assurance
  s += rect(632, 318, 284, 158, { rx: 12, fill: '#FFFFFF', stroke: C.border, sw: 1 });
  s += text(648, 344, '质量保障做法', { size: 13.0, weight: 700, fill: C.ink });
  const q = bullets(649, 367, [
    '边界单测覆盖分片边界与最长前缀匹配',
    '典型报文用 Wireshark 对照并归因',
    '重复运行比较事件序列与导出结果',
    '差异与教学简化逐条写入报告',
  ], { size: 8.85, fill: C.body, lineHeight: 13.6, itemGap: 4.2, width: 246, dotColor: C.teal, dotR: 1.45, textOffset: 10 });
  s += q.svg;
  s += rect(648, 438, 252, 26, { rx: 8, fill: ROLES.A.tint });
  s += text(774, 455, '固定输入与版本 → 事件序列可复现', { size: 8.4, weight: 700, fill: ROLES.A.dark, anchor: 'middle' });
  s += footer(9);
  return svgDoc(lightPage(s));
});

// ============================================================================
// P10 · 团队分工（重点）
// ============================================================================
addPage(function p10() {
  let s = header('08 / 团队分工', '四人四责：界面与拓扑、模型与路由、协议与可视化、习题与教学案例', '先对齐数据模型、事件格式与接口，再并行开发；每项交付物有明确负责人，关键路径双人复核', 10, { titleSize: 24.6 });
  const members = [
    {
      code: 'A', title: '界面与拓扑', sub: '主界面 · 拓扑画布 · 案例文件',
      main: ['桌面主界面、设备库、拓扑画布', '拖拽与连线、属性面板、播放控件', '拓扑与基础案例文件管理', '保存、加载、导入导出与模板副本'],
      collab: ['向 B/C/D 提供拓扑数据读写与案例加载接口', '负责界面操作说明与交互测试'],
    },
    {
      code: 'B', title: '网络模型与路由', sub: '数据模型 · 路由转发 · 正确性',
      main: ['统一拓扑模型、设备与接口配置', '直连/静态路由、路由表校验', '最长前缀匹配、下一跳与出接口', '逐跳转发与 TTL 逻辑'],
      collab: ['与 C 对齐报文结构和事件字段', '向 D 提供稳定的模拟调用接口', '负责路由/转发单元测试与对照案例'],
    },
    {
      code: 'C', title: '分组协议与可视化', sub: '协议规则 · 可视化 · 集成回归',
      main: ['IP 封装/解封装、分片/重组', 'ICMP/NAT/基础过滤逻辑', '事件时间线、报文结构展示', '动画与回放联调、协议测试'],
      collab: ['与 B 共同维护事件格式', '向 D 提供分片、TTL、ICMP、NAT\n等模拟结果的统一访问', '负责 Wireshark 对照与集成回归'],
    },
    {
      code: 'D', title: '习题模式与教学案例', sub: '第一阶段 · 内置题库两类题型',
      main: ['内置题库的数据结构与知识点分类', '固定案例题、参数变化题', '题目选择、答题交互、自动判分', '答案解析、错题与练习记录'],
      collab: ['调用 A 的案例加载接口', '调用 B/C 的模拟引擎接口', '不重复实现网络协议算法', '负责题库样例、判分测试与习题操作说明', '教师自定义出题暂列后续扩展'],
    },
  ];
  const w = 209, h = 336, y = 118;
  members.forEach((m, i) => {
    const x = 44 + i * 219;
    const role = ROLES[m.code];
    s += rect(x, y, w, h, { rx: 12, fill: role.color });
    s += rect(x, y + 4, w, h - 4, { rx: 10, fill: '#FFFFFF', stroke: C.border, sw: 0.8 });
    s += circle(x + 34, y + 36, 17, { fill: role.color });
    s += text(x + 34, y + 42.3, m.code, { size: 18, weight: 700, fill: '#FFFFFF', anchor: 'middle' });
    s += text(x + 58, y + 31.5, m.title, { size: 14.2, weight: 700, fill: C.ink });
    s += text(x + 58, y + 49, m.sub, { size: 7.85, weight: 600, fill: role.dark });
    s += line(x + 14, y + 64, x + w - 14, y + 64, { stroke: '#E2E8F0', sw: 0.8 });
    s += text(x + 14, y + 80.5, '主责', { size: 8.0, weight: 700, fill: role.color });
    const main = bullets(x + 14, y + 96, m.main, { size: 9.4, fill: C.body, lineHeight: 13.5, itemGap: 6.2, width: 172, dotColor: role.color, dotR: 1.55, textOffset: 8.5 });
    s += main.svg;
    s += rect(x + 12, y + 208, w - 24, 112, { rx: 9, fill: role.tint });
    s += text(x + 22, y + 226, '协作 / 交付', { size: 8.5, weight: 700, fill: role.dark });
    const collab = bullets(x + 18, y + 243, m.collab, { size: 8.1, fill: '#334155', lineHeight: 12.4, itemGap: 2.9, width: 168, dotColor: role.color, dotR: 1.25, textOffset: 7.5 });
    s += collab.svg;
  });
  s += rect(44, 464, 868, 36, { rx: 10, fill: C.ink });
  s += text(60, 479, '共同职责：需求与范围评审 · 数据模型和事件接口评审 · 每周集成 · 样例案例评审 · 报告与答辩', { size: 8.85, weight: 600, fill: '#E2E8F0' });
  s += text(60, 493.2, '接口变更须记录并通知全员 ｜ 每人负责本模块测试与文档 ｜ 跨模块功能由相关成员共同验收 ｜ 关键路径双人复核', { size: 8.1, fill: '#94A3B8' });
  s += footer(10);
  return svgDoc(lightPage(s));
});

// ============================================================================
// P11 · 进度计划（六周五阶段）
// ============================================================================
addPage(function p11() {
  let s = header('09 / 进度计划', '六周五阶段：先冻结契约，再并行、集成与验收', '阶段允许少量交叉，但每阶段都有可检查的成果；具体起止以课程安排为准', 11);
  const stages = [
    { n: '阶段一', week: '第 1 周', title: '规范梳理与原型验证', color: '#2563EB', tint: '#EAF2FF', tasks: ['需求分解与规范核对', '验证 Qt 拓扑编辑原型可行性', '验证 JSON 读写与动画原型', '明确模块接口与数据模型', '修订开题报告与接口草案'], deliver: ['需求与规则清单', '原型验证记录', '开题修订稿'] },
    { n: '阶段二', week: '第 2–3 周', title: '数据模型与骨架搭建', color: '#0D9488', tint: '#E6F7F3', tasks: ['统一拓扑模型、设备与接口配置', '实现拓扑编辑与案例管理原型', '建立基础案例与 JSON 存取', '搭建模拟调度器和事件记录骨架'], deliver: ['可编辑保存的拓扑原型', '数据格式说明', '模拟调度骨架'] },
    { n: '阶段三', week: '第 3–4 周', title: '核心引擎与规则测试', color: '#4F46E5', tint: '#EEF0FF', tasks: ['封装/解封装、MTU/DF 分片与重组', '路由表、最长前缀匹配与下一跳', '逐跳转发与 TTL 处理', '同步编写单元测试与事件样例'], deliver: ['核心引擎', '分片与 LPM 测试用例', '事件序列样例'] },
    { n: '阶段四', week: '第 5 周', title: '界面联调与习题初版', color: '#D97706', tint: '#FFF3E2', tasks: ['接入拓扑动画、报文结构、时间线与播放控制', '补充 ICMP、NAT、基础过滤并做协议测试', 'D：题库框架、两类题型、答题判分与引擎接入', '完成界面联调并记录问题'], deliver: ['可演示版本', '典型实验脚本', '习题模式初版', '界面联调记录'] },
    { n: '阶段五', week: '第 6 周', title: '对照验收与文档交付', color: '#7C3AED', tint: '#F1ECFF', tasks: ['Wireshark 对照与差异验证', '边界与回归测试，集中修复', '联调习题判分与解析', '补齐错题与练习记录', '整理用户手册、测试报告、样例与答辩材料'], deliver: ['验收版本', '测试与对照报告', '题库案例与交付文档'] },
  ];
  const w = 168, h = 374, y = 118;
  stages.forEach((st, i) => {
    const x = 44 + i * 175;
    s += rect(x, y, w, h, { rx: 12, fill: '#FFFFFF', stroke: C.border, sw: 1 });
    s += rect(x + 1, y + 1, w - 2, 62, { rx: 11, fill: st.color });
    s += rect(x + 1, y + 44, w - 2, 19, { fill: st.color });
    s += text(x + 13, y + 21, st.n, { size: 8.4, weight: 700, fill: '#FFFFFF', opacity: 0.82 });
    s += text(x + 13, y + 41, st.title, { size: 13.35, weight: 700, fill: '#FFFFFF' });
    const weekW = st.week.includes('–') ? 64 : 54;
    s += pill(x + w - 9 - weekW, y + 9, weekW, 18, st.week, { fill: '#FFFFFF', fillText: st.color, size: 8.1, weight: 700 });
    s += line(x + 12, y + 62, x + w - 12, y + 62, { stroke: st.tint, sw: 0.8 });
    s += text(x + 13, y + 80.5, '主要工作', { size: 8.0, weight: 700, fill: st.color });
    const tb = bullets(x + 12, y + 96, st.tasks, { size: 9.45, fill: C.body, lineHeight: 14.6, itemGap: 5.8, width: 136, dotColor: st.color, dotR: 1.45, textOffset: 9.5 });
    s += tb.svg;
    s += rect(x + 10, y + 256, w - 20, 108, { rx: 9, fill: st.tint });
    s += text(x + 20, y + 275, '阶段交付物', { size: 8.55, weight: 700, fill: st.color });
    st.deliver.forEach((d, di) => {
      s += circle(x + 21, y + 291.6 + di * 14.6, 1.45, { fill: st.color });
      s += text(x + 28, y + 294.5 + di * 14.6, d, { size: 8.45, weight: 500, fill: '#1F2937' });
    });
  });
  s += footer(11);
  return svgDoc(lightPage(s));
});

// ============================================================================
// P12 · 预期成果与风险
// ============================================================================
addPage(function p12() {
  let s = header('10 / 预期成果与风险', '交付可复现的演示组件与成套教学样例', '形成可运行软件、模型与案例、测试与文档三类成果，并针对五类主要风险提前应对', 12);
  // deliverables — 对齐 Word 第二版“预期成果与特色”
  s += rect(44, 112, 360, 380, { rx: 14, fill: '#FFFFFF', stroke: C.border, sw: 1 });
  s += text(64, 141, '预期交付成果', { size: 15.0, weight: 700, fill: C.ink });
  const outcomes = [
    {
      color: '#2563EB', title: '软件成果｜可运行组件源码', fill: '#F4F8FF',
      lines: ['可运行桌面演示组件源码，按数据模型、核心算法、', '模拟调度、界面与可视化分层组织；附依赖清单、', '启动脚本和配置说明。'],
    },
    {
      color: '#0D9488', title: '模型与案例｜数据格式与案例库', fill: '#F0FBF8',
      lines: ['统一拓扑、路由与事件的数据格式说明；≥3 个基础示例', '（同网段、单路由器、多路由器）及覆盖 MTU/DF、重叠前缀、', 'TTL 超时、NAT 的习题案例，可保存、导入导出与重载复现。'],
    },
    {
      color: '#D97706', title: '测试与文档｜测试记录与教学材料', fill: '#FFF9EF',
      lines: ['设计报告、操作说明、测试用例与测试报告、Wireshark 对照记录、', '运行截图和答辩材料；记录输入条件、操作步骤、关键输出与', '差异说明，便于教师复现和评价。'],
    },
  ];
  outcomes.forEach((o, i) => {
    const ry = 160 + i * 106;
    s += rect(60, ry, 328, 98, { rx: 10, fill: o.fill });
    s += circle(84, ry + 25, 13, { fill: o.color });
    s += text(84, ry + 30.2, '✓', { size: 13.0, weight: 700, fill: '#FFFFFF', anchor: 'middle' });
    s += text(106, ry + 24.5, o.title, { size: 11.8, weight: 700, fill: C.ink });
    s += paragraph(106, ry + 43, o.lines, { size: 8.85, fill: C.body, lineHeight: 13.5 });
  });

  // risks — 对齐 Word 第二版表 5 的五项风险
  s += rect(416, 112, 496, 380, { rx: 14, fill: '#FFFFFF', stroke: C.border, sw: 1 });
  s += text(436, 141, '主要风险与应对', { size: 15.0, weight: 700, fill: C.ink });
  const risks = [
    {
      color: '#DC2626', title: '需求范围膨胀',
      descLines: ['动态路由、完整二层交换、复杂防火墙容易挤占核心时间。'],
      ansLines: ['应对：严格执行功能优先级；核心闭环未稳定前不引入新协议；新增功能须对应选题要求或明确教学价值。'],
    },
    {
      color: '#D97706', title: '协议细节偏差',
      descLines: ['分片偏移、校验和、TTL 时机或 NAT 改写处理错误，导致演示结论错误。'],
      ansLines: ['应对：以 RFC 和教材为准编写规则用例；核心函数单元测试；', '典型分片与转发结果用 Wireshark 对照，差异逐项归因。'],
    },
    {
      color: '#0D9488', title: '界面与引擎耦合',
      descLines: ['动画脚本直接计算结果，导致暂停、回放或导出不一致。'],
      ansLines: ['应对：先定义事件模型与接口，动画只读事件；用事件快照做回归测试，禁止界面层重复实现协议判定。'],
    },
    {
      color: '#2563EB', title: '四人协作与集成',
      descLines: ['数据模型或事件字段反复变动，核心模块与习题模块接口不一致。'],
      ansLines: ['应对：第 2 周前形成数据模型、事件格式及模拟引擎调用接口草案，固定样例与事件示例；', '每周集成一次，变更留记录；习题模块通过稳定接口调用核心引擎，关键路径双人复核。'],
    },
    {
      color: '#7C3AED', title: '抓包对照环境受限',
      descLines: ['受权限、虚拟网卡或捕获点影响，无法覆盖所有场景。'],
      ansLines: ['应对：选择可控的本机或实验环境抓取代表报文；无法抓包的场景用构造报文与 Wireshark 解析对照，', '报告中说明条件与差异。'],
    },
  ];
  let cy = 157;
  for (const r of risks) {
    const d = r.descLines;
    const ans = r.ansLines;
    const titleY = cy + 11.8;
    const dStart = cy + 28;
    const dLast = dStart + (d.length - 1) * 13.4;
    const aStart = dLast + 15.6;
    const aLast = aStart + (ans.length - 1) * 13.4;
    const barH = aLast - cy + 2.0;
    s += rect(436, cy, 2.8, barH, { rx: 1.4, fill: r.color });
    s += text(448, titleY, r.title, { size: 10.3, weight: 700, fill: C.ink });
    d.forEach((ln, li) => { s += text(448, dStart + li * 13.4, ln, { size: 8.8, fill: C.body }); });
    ans.forEach((ln, li) => { s += text(448, aStart + li * 13.4, ln, { size: 8.8, weight: 600, fill: r.color }); });
    cy = aLast + 16.0;
  }
  s += footer(12);
  return svgDoc(lightPage(s));
});

// ============================================================================
// P13 · 封底
// ============================================================================
addPage(function p13() {
  let s = '';
  s += rect(0, 0, 960, 540, { fill: '#081628' });
  s += circle(902, 492, 175, { fill: '#0B2440', opacity: 0.75 });
  s += circle(770, 260, 285, { stroke: '#123257', sw: 1.2 });
  s += circle(770, 260, 340, { stroke: '#0D2543', sw: 1.2 });
  s += text(56, 51, '桂林电子科技大学 · 计算机网络课程设计', { size: 10.2, fill: '#94A3B8' });
  s += text(56, 92, 'THANKS FOR YOUR ATTENTION', { size: 9.4, weight: 700, fill: '#7DD3FC' });
  s += rect(56, 111, 36, 3, { rx: 1.5, fill: '#14B8A6' });
  s += text(54, 204, '感谢聆听 · 敬请指正', { size: 53.0, weight: 700, fill: '#FFFFFF' });
  s += text(58, 252, '8 号选题 ｜ IP 分组转发与路由过程演示组件设计', { size: 16.8, weight: 500, fill: '#E2E8F0' });
  s += rect(58, 281, 64, 3, { rx: 1.5, fill: '#14B8A6' });
  s += text(58, 315, '可编辑拓扑 · 完整推演 · 逐次回放 · 抓包对照', { size: 11.6, fill: '#94A3B8' });
  s += text(58, 358, '让每一步推演都有依据、可回放、可复核。', { size: 15.2, weight: 600, fill: '#CBD5E1' });
  s += text(58, 514, '2026 年 12 月', { size: 10.5, fill: '#64748B' });
  s += text(580, 148, '四人分工 · 各主责一层', { size: 11.2, weight: 700, fill: '#E2E8F0' });
  const closing = [
    { code: 'A', x: 580, y: 170, fill: '#132B56', stroke: '#2F5CA8', accent: '#60A5FA', sub: '主界面 · 拓扑 · 案例' },
    { code: 'B', x: 752, y: 170, fill: '#0D3838', stroke: '#1A716C', accent: '#2DD4BF', sub: '网络模型 · 路由转发' },
    { code: 'C', x: 580, y: 250, fill: '#3E2B12', stroke: '#9A6417', accent: '#FBBF24', sub: '协议规则 · 可视化' },
    { code: 'D', x: 752, y: 250, fill: '#2C2357', stroke: '#694AB5', accent: '#A78BFA', sub: '习题题库 · 教学案例' },
  ];
  const titles = { A: '界面与拓扑', B: '网络模型与路由', C: '分组协议与可视化', D: '习题与教学案例' };
  for (const m of closing) {
    s += rect(m.x, m.y, 164, 68, { rx: 12, fill: m.fill, stroke: m.stroke, sw: 0.9 });
    s += circle(m.x + 22, m.y + 34, 15, { fill: ROLES[m.code].color });
    s += text(m.x + 22, m.y + 38.3, m.code, { size: 12.2, weight: 700, fill: '#FFFFFF', anchor: 'middle' });
    s += text(m.x + 45, m.y + 29, titles[m.code], { size: 11.9, weight: 700, fill: '#FFFFFF' });
    s += text(m.x + 45, m.y + 46, m.sub, { size: 8.15, fill: m.accent });
  }
  s += rect(580, 342, 336, 38, { rx: 10, fill: '#0F2745', stroke: '#1E3A5F', sw: 0.9 });
  s += text(748, 366, '同一数据模型 · 同一事件格式 · 同一引擎结论', { size: 9.3, weight: 600, fill: '#93C5FD', anchor: 'middle' });
  return svgDoc(s);
});

// ============================================================================
// WRITE
// ============================================================================
for (let i = 0; i < pages.length; i++) {
  const file = path.join(OUT, `page-${String(i + 1).padStart(2, '0')}.svg`);
  fs.writeFileSync(file, pages[i]());
}
console.log(`Generated ${pages.length} SVG pages in ${OUT}`);
