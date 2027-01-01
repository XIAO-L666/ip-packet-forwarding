const F = 'Microsoft YaHei';
const C = { navy: '#102A4C', teal: '#0A6C73', ink: '#25364A', muted: '#5D7087' };
const add = (t, o = {}) => {
  const p = doc.appendParagraph(t);
  const ok = p.setStyle({
    textStyle: { ff: F, eastAsiaFontFamily: F, fs: o.fs ?? 10.2, bl: o.bold ? 1 : 0, cl: { rgb: o.color ?? C.ink } },
    spaceAbove: { v: o.before ?? 0, u: 0 }, spaceBelow: { v: o.after ?? 4, u: 0 },
    lineSpacing: o.line ?? 1.28, horizontalAlign: api.Enum.HorizontalAlign.LEFT,
    ...(o.indent ? { indentStart: { v: o.indent, u: 3 } } : {}),
    ...(o.hang ? { indentFirstLine: { v: -o.hang, u: 3 } } : {}),
    ...(o.shade ? { shading: { backgroundColor: { rgb: o.shade } } } : {}),
  });
  if (!ok) throw new Error('style failed: ' + t.slice(0, 30));
  return p;
};
const H1 = t => add(t, { fs: 15.5, bold: true, color: C.navy, before: 14, after: 6, line: 1.15 });
const H2 = t => add(t, { fs: 11.4, bold: true, color: C.teal, before: 8, after: 3, line: 1.2 });
const P = t => add(t, { fs: 10.2, after: 4 });
const B = t => add('•  ' + t, { fs: 10.0, after: 2.5, indent: 16, hang: 11, line: 1.27 });
const TIP = t => add(t, { fs: 9.6, color: '#0A655F', shade: '#EAF6F4', after: 5, line: 1.27 });
function table(data, widths, firstBold = true) {
  const t = doc.insertTableFromData(data, {
    width: 742, columnWidths: widths,
    rowHeights: data.map((_, i) => i === 0 ? 27 : 30),
    headerRowCount: 1,
  });
  if (!t) throw new Error('table insert failed');
  t.setTableBorder({ preset: api.Enum.DocsTableBorderPreset.All, color: '#D6E2EE', width: 0.8 });
  t.setDefaultCellMargin({ start: { v: 96, u: 3 }, end: { v: 96, u: 3 }, top: { v: 56, u: 3 }, bottom: { v: 56, u: 3 } });
  for (let r = 0; r < data.length; r++) {
    const bg = r === 0 ? '#102A4C' : (r % 2 === 0 ? '#F3F8FC' : '#FFFFFF');
    for (let c = 0; c < widths.length; c++) {
      t.setCellBackground(t.getCellRange(r, c), bg);
      const cr = t.getCellContentRange(r, c);
      const style = r === 0
        ? { ff: F, eastAsiaFontFamily: F, fs: 8.8, bl: 1, cl: { rgb: '#FFFFFF' } }
        : { ff: F, eastAsiaFontFamily: F, fs: 8.55, bl: (firstBold && c === 0) ? 1 : 0, cl: { rgb: (firstBold && c === 0) ? '#0A645D' : '#25364A' } };
      doc.getTextRange(cr.startOffset, cr.endOffset).setTextStyle(style);
    }
  }
  return t.getId();
}

H1('四、三周落地路线图：从可启动到可验收');
P('日序取自分工表：D1 为开工日，按每周 5 个工作日计；P0 共 10 项、31 h。每项完成即写状态与证据路径，并主动请表定复核人确认，不把“代码写完”当“已验收”。');
H2('4.1 第一周｜D1–D5：主窗、画布、文件、首条链路（11 h）');
table([
  ['日序', '任务 ID', '交付动作与自测证据', '依赖 / 复核'],
  ['D1', 'A01', '主窗四区可见；顶部操作入口；启动检查 D01 健康状态并接好客户端骨架。', '无；复核 D。D 交启动命令、健康检查与接口文档入口。'],
  ['D3', 'A02', '六节点拖入、连线与端口自动/手动选择；删设备级联删线；移动仅改布局。', 'B01 六节点 JSON 与模型；复核 B。'],
  ['D4', 'A03', '属性改 IP/网关/路由/MTU；配置检查可定位；保存再导入一致，模板为副本。', 'A02、D02；复核 B。非法前缀应见 422。'],
  ['D5', 'A04', 'GUI 经 D03 发首包，逐跳路径与独立脚本一致；留请求/响应和界面截图。', 'A03、D03；复核 D；同日参加 L03 首轮联调。'],
], [48, 68, 360, 266]);
TIP('本周接口节拍：D1 先按样例搭界面，不等所有后端完成；D2 L02 四人核对同一 JSON、事件序号、错误码和示例响应（A 复核）；D3 D02 交拓扑接口与示例事件（A 复核）；D5 接入 D03 后立即做 GUI/脚本对账。');

H2('4.2 第二周｜D6–D10：动画、回放、习题与 P0 冻结（13 h）');
table([
  ['日序', '任务 ID', '交付动作与自测证据', '依赖 / 复核'],
  ['D7', 'A05', '逐层封装/解封装动画；帧-IP-载荷对应；字段可点击；TTL/分片/NAT 前后值高亮。', 'A04、C02 字段与编解码；复核 C。'],
  ['D9', 'A06', '候选路由逐条比较、异常事件时间线；开始/暂停/单步/重置/回放与 WS 同步。', 'A05、B05、D05；复核 B。'],
  ['D10', 'A07', '接入 D07 作答与判分；提交前隐藏、提交后揭示；突出 NAT/ICMP；导出路径及判定记录。', 'A06、D07；复核 D。建议 D9 前拿判分样例，D10 完成接线。'],
  ['D10', 'A11', '授权环境首轮实际抓包；保存分片/转发原始记录、抓包点、待核实字段。', 'B11、C05；复核 C。结果交 B08/C09，不越权写差异结论。'],
], [48, 68, 365, 261]);
TIP('本周接口节拍：D7 前确认 B05/D05 的可调用性并关注 D05 的 seq/断线补取（A 复核）；D8 D06 六类能力可调用且能力清单一致（A 复核）；D9 C07 静态 NAT 往返并给出前后事件（A 复核）；D10 参加 L04：跑通正常、异常、习题并冻结必交功能，缺口优先修复。');

H2('4.3 第三周｜D11–D15：回归、文档、交叉验收（7 h）');
table([
  ['日序', '任务 ID', '交付动作与自测证据', '依赖 / 复核'],
  ['D12', 'A08', 'T01 回归：模板副本、改名、拖拽/连线、保存重载，连接一致；留 JSON 与前后截图；投屏可读性复查。', 'A07、B07；复核 B。D12 同时交模块说明初稿与证据。'],
  ['D14', 'A09', '关闭界面缺陷并复测；提交操作手册、关键界面截图、投屏版 PPT、报告界面章节。', 'A08；复核 D。配合 D14 交叉验收提交完整证据包。'],
], [48, 68, 360, 266]);
TIP('本周接口节拍：D12 参加 D08 脚本回归与习题复测复核（A 复核），确认 GUI 路径/事件与脚本一致、固定题先错后对且请求响应和成绩已留档；D14 复核 D09 换机启动 GUI 与独立 API；D15 参加 L06（A 复核）：本人演示、核对清单、备份稳定版、登记遗留问题。');

H2('4.4 可选第四周｜D18–D20：有余量才做 P1');
B('D18 A10“参数题及 IPv6 展示”4 h，复核 D，前置 L06：修改 MTU 后由后端重算并刷新；IPv6 只展示首部与原理。');
B('D18 D10“控制权交接”5 h，A 为复核人；如实施，验证旧令牌失效、事件补发、用户接管时暂停。P0 只需按 D05/D06 做好基础客户端接入，不把 P1 提前当必交。');
B('D20 L07 只合入已验证的 P1，更新能力清单并保留第三周稳定包。若第 2 周末 P0 尚有缺口则暂停进阶：A 协助习题视图，B/C 优先核实协议结果，D 保证脚本独立可调用。');
