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
const CHECK = t => add('□  ' + t, { fs: 9.9, after: 2, indent: 16, hang: 11, line: 1.25 });
function table(data, widths, fs = 8.55) {
  const t = doc.insertTableFromData(data, {
    width: 742, columnWidths: widths,
    rowHeights: data.map((_, i) => i === 0 ? 27 : 30),
    headerRowCount: 1,
  });
  if (!t) throw new Error('table insert failed');
  t.setTableBorder({ preset: api.Enum.DocsTableBorderPreset.All, color: '#D6E2EE', width: 0.8 });
  t.setDefaultCellMargin({ start: { v: 88, u: 3 }, end: { v: 88, u: 3 }, top: { v: 52, u: 3 }, bottom: { v: 52, u: 3 } });
  for (let r = 0; r < data.length; r++) {
    const bg = r === 0 ? '#102A4C' : (r % 2 === 0 ? '#F3F8FC' : '#FFFFFF');
    for (let c = 0; c < widths.length; c++) {
      t.setCellBackground(t.getCellRange(r, c), bg);
      const cr = t.getCellContentRange(r, c);
      const style = r === 0
        ? { ff: F, eastAsiaFontFamily: F, fs: 8.7, bl: 1, cl: { rgb: '#FFFFFF' } }
        : { ff: F, eastAsiaFontFamily: F, fs, bl: c === 1 ? 1 : 0, cl: { rgb: c === 1 ? '#0A645D' : '#25364A' } };
      doc.getTextRange(cr.startOffset, cr.endOffset).setTextStyle(style);
    }
  }
  return t.getId();
}

H1('五、A 作为复核人的检查清单：用证据放行');
P('分工表同时指定 A 复核 11 项 P0、1 项 P1。复核不是替主责返工，也不是只看“已完成”口头汇报；应在约定时间前按证据逐项核对，通过后记录，不通过写清问题、责任人和关闭时间。');
table([
  ['日序', '任务 · 主责', 'A 要核对的证据或动作', '通过条件'],
  ['D1', 'D01 · D', '启动脚本、健康检查、接口文档入口、示例响应。', '按文档能起服务并得到健康返回，入口清楚可用。'],
  ['D2', 'L02 · C', '同一 JSON 字段、单位、枚举；seq、错误码与示例响应。', '四人能对同一事件作一致解释，seq 可排序。'],
  ['D3', 'D02 · D', '拓扑增删改查接口与示例事件；非法前缀用例。', '接口可调用；非法输入按契约返回 422，错误可定位。'],
  ['D6', 'B04 · B', 'T02 候选 /16、/24、/25、/0 及无关项；/25 胜出。', '每个候选有匹配结果、前缀长度、淘汰或胜出原因和 route_id，非只给 R2。'],
  ['D7', 'D05 · D', '两会话隔离；WS 的 session/revision/seq 与重连补取。', '会话互不串扰；断线重连后不丢事件、不重复应用。'],
  ['D8', 'D06 · D', '能力列表及查找、校验、分片、重组、回放控制调用。', '能力清单与接口一致，合法/非法参数的响应符合契约。'],
  ['D9', 'C07 · C', '静态 NAT 往返前后事件、地址/端口/校验和改写及回程还原。', '双向可解释、能还原；A 能直接消费前后值驱动高亮。'],
  ['D10', 'B07 · B', '同网段、单路由、多路由三类案例；无路由及 NAT 配置。', '三类预期均可复现，异常与配置变化有结果、可展示。'],
  ['D12', 'D08 · D', 'GUI 与脚本路径/事件一致；固定题先错后对；请求响应与成绩留档。', '结果一致且可追溯；错因来自判分结果，记录已保存。'],
  ['D14', 'D09 · D', '在干净/换机环境按文档启动 GUI 与独立 API。', '依赖锁完整、脚本能起服务，界面与接口均经实测可用。'],
  ['D15', 'L06 · C', '本人演示、提交清单、备份可运行版、遗留问题。', '清单逐项有证据，备份能独立运行，遗留问题有责任人和计划。'],
  ['D18', 'D10 · D', '仅 P1：旧令牌失效、事件补发、用户接管时暂停。', '控制权互斥生效，旧会话不能越权改状态；仅余量时做。'],
], [44, 112, 335, 251], 8.45);
TIP('放行规则：通过＝证据与验收口径逐项相符；不通过＝把任务退回“进行中”或标“受阻”，写“缺什么、谁补、何时补”，复查同一证据链。A 自己的交付物由表定复核人验收，A 不给自己签字。');

H1('六、卡点管理与升级：先留证，再定位，不硬改结果');
B('接口或模型延迟｜D01 入口、B01 六节点 JSON 未按期到位：先用已发样例/任务表口径搭静态布局和客户端空壳，界面标明“样例数据”；D2 L02 前仍缺则记录阻塞并 @ 对应负责人，不把占位数据当验收通过。');
B('同日依赖拥堵｜D10 同时需要 D07 判分与 B07 案例：D8 起确认 D06 能力并提前向 D 要判分样例，先做模式切换、隐藏/揭示和结果展示骨架；D9 仍无样例则先联最小可判分路径并 @D，不在 A 端复制判分。');
B('GUI 与脚本不一致｜立即冻结 request/response、session、revision、seq 和样例；复现并找首个分歧字段或事件。A 先查请求参数、版本和渲染映射；规则仍不明确则交 B/C 定位算法、D 定位服务。A 不手动调整界面数字对齐脚本。');
B('WebSocket 或控制异常｜重复 seq 丢弃、缺号补取、revision 跳跃重拉拓扑；409 重读最新状态，403 提示无控制权，422 定位字段。合法丢包 HTTP 200 且 dropped 是正常演示结果，不能误报成接口失败或前端自行放行。');
B('回放/配置语义混用｜运行或暂停中都不要直接改配置，应引导退出或另存副本；拖动时间线时显著标识“回放中”，继续执行前回最新态，重置明确提示开启新一轮，防止把回放误当重跑。');
B('实际抓包环境受限｜权限、虚拟环境、校验和卸载或时钟问题导致字段不可得时，如实记录环境、缺失字段和待核实项；构造解析须标“辅助/合成”，不能填入实测列。是否可判由 C 决定，A 不扩大结论。');
B('范围膨胀或进度挤压｜D10 后新增项一律进需求池，先关 P0 缺陷；D18 前未完成 L06 或稳定版未形成，P1 不启动。A10 等可选功能不能挤掉回归、文档或投影验证。');
TIP('升级时限：本人 5–10 分钟无法定位的通信/数据问题，带最小可复现用例升级；算法分歧交 B/C，接口与进程问题交 D，跨模块口径由 C 组长协调。升级时写“期望—实际—证据位置—已尝试—请谁在何时做”。');

H1('七、完成定义：A 的交付是一套可运行、可追溯的证据包');
H2('7.1 每项证据的最小闭环');
B('命名建议：Axx_证据类型_日期_版本，例如 A04_gui-script-trace_D5_v1；保存路径、对应 revision/seq、执行者、复核状态。');
B('一组证据至少包含：操作入口 → 输入/配置样例 → 画面或日志 → 预期与实际 → 差异/限制。截图要看得清字段和结论；日志保留原始响应，不只截一张漂亮界面。');
B('待复核时 @ 表定复核人并说明证据位置；通过后才改“已验收”。D12 需同时交模块说明初稿与证据，D14 的文档不是最后一天才开始写。');
H2('7.2 P0 交付前逐项打勾');
CHECK('启动与边界：desktop 可启动并连通服务；只消费 API/事件，未在前端写协议规则或第二套判分。');
CHECK('拓扑与属性：六节点拖入、自动/手动选口、删设备同步删线；IP、网关、静态路由、MTU 可改；问题可定位。');
CHECK('文件与模板：保存/导入/另存可用，模板是副本；非法输入被正确拦截，合法运行故障仍可演示并被解释。');
CHECK('A04 对账：同一基线 GUI 与脚本路径一致，TTL 64→63→62；请求、响应、首个分歧（如有）有记录。');
CHECK('动画与证据：封装/解封装逐层可见，帧—IP—载荷对应；字段可点击；TTL、分片、NAT、ICMP 前后值可追溯。');
CHECK('路由与播放：候选全部行及原因可见，/25 等案例不误判；时间线按 seq 对齐；暂停、单步、重置、回放在控且语义正确。');
CHECK('同步与异常：seq 去重补洞、409/403/422/200+dropped 均有明确提示，界面不卡死不偷改引擎；重连可恢复。');
CHECK('习题与导出：提交前不泄露答案，提交后显示得分、错因与事件引用；可导出所选路径、关键事件、判定记录，seq 与屏幕一致。');
CHECK('回归与投屏：T01 改名、移动、拖拽、保存重载后连接及配置一致；投影状态字号/对比度可用、结论不截断。');
CHECK('A11 与文档：真实采集原记录、抓包点、待核实字段已交给 C/B；操作手册、关键截图、投屏 PPT、界面章节齐全且与最终版本一致。');
TIP('最终自问：教师能否只靠界面讲清“为什么”；学生能否看到每一步的依据；复核者能否用 session + revision + seq 找回同一事实。三者都能，A 的工作才算完成。');
