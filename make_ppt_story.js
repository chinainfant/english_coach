/* Language Coach · 商务故事版 PPT（面向非专业人士 · 讲故事 / 落地 / 畅想） */
const pptxgen = require("pptxgenjs");
const p = new pptxgen();
p.layout = "LAYOUT_16x9";
p.author = "Language Coach";
p.title = "Language Coach · 商务故事版";

/* ---------- 暖紫色调 ---------- */
const INK   = "2A1B3D"; // 深紫（封面/畅想/结尾）
const INK2  = "3A2B52";
const VIO   = "7C5CFF"; // 主色 紫
const VIOD  = "5B3FD6";
const VSOFT = "EEEAFF";
const CORAL = "FF6B6B"; // 情感
const CSOFT = "FFE9E9";
const GOLD  = "FFA62B"; // 乐观 / 未来
const GSOFT = "FFF2DC";
const TEAL  = "16B8A6"; // 成长
const TSOFT = "DEF6F2";
const TEXT  = "2A2235";
const MUTED = "7A7488";
const LINE  = "E9E6F0";
const WHITE = "FFFFFF";
const FACE  = "Microsoft YaHei";

const W = 10, H = 5.625;
const shadow = () => ({ type:"outer", color:"7A6E96", blur:10, offset:3, angle:90, opacity:0.20 });
function bg(s,c){ s.background = { color:c }; }

function foot(s, kicker, n, dark){
  s.addText(kicker, { x:0.55, y:H-0.42, w:6.5, h:0.3, fontFace:FACE, fontSize:9,
    color:dark?"9A8FB8":"B7B0C4", align:"left", margin:0 });
  s.addText(String(n).padStart(2,"0")+" / 10", { x:W-1.3, y:H-0.42, w:0.75, h:0.3, fontFace:FACE, fontSize:9,
    color:dark?"9A8FB8":"B7B0C4", align:"right", margin:0 });
}
function card(s,x,y,w,h,accent){
  s.addShape(p.shapes.RECTANGLE, { x,y,w,h, fill:{color:WHITE}, line:{color:LINE,width:1}, shadow:shadow() });
  s.addShape(p.shapes.RECTANGLE, { x,y,w:0.09,h, fill:{color:accent}, line:{type:"none"} });
}
function dot(s,x,y,c){ s.addShape(p.shapes.OVAL,{x,y,w:0.12,h:0.12,fill:{color:c},line:{type:"none"}}); }
// 章节小标题：色点 + kicker，再大标题
function chapter(s, kicker, title, accent){
  s.addShape(p.shapes.OVAL, { x:0.57, y:0.56, w:0.16, h:0.16, fill:{color:accent}, line:{type:"none"} });
  s.addText(kicker, { x:0.82, y:0.46, w:8.5, h:0.36, fontFace:FACE, fontSize:12, bold:true, color:accent, align:"left", valign:"middle", margin:0, charSpacing:1 });
  s.addText(title, { x:0.55, y:0.86, w:8.9, h:0.6, fontFace:FACE, fontSize:27, bold:true, color:TEXT, align:"left", valign:"middle", margin:0 });
}

/* =====================================================================
   1 — 封面
===================================================================== */
(() => {
  const s = p.addSlide(); bg(s, INK);
  s.addShape(p.shapes.OVAL, { x:6.9, y:-1.8, w:5.4, h:5.4, fill:{color:VIO, transparency:74}, line:{type:"none"} });
  s.addShape(p.shapes.OVAL, { x:8.6, y:3.4, w:3.2, h:3.2, fill:{color:GOLD, transparency:82}, line:{type:"none"} });

  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x:0.7, y:0.7, w:3.6, h:0.46, rectRadius:0.23, fill:{color:INK2}, line:{color:"5A4A78",width:1} });
  s.addText("THE MAZE 赛道 · 商务故事版", { x:0.7, y:0.7, w:3.6, h:0.46, fontFace:FACE, fontSize:10.5, bold:true, color:"CFC6EC", align:"center", valign:"middle", margin:0 });

  s.addText("如果有一个 AI，", { x:0.66, y:1.7, w:9, h:0.8, fontFace:FACE, fontSize:40, bold:true, color:WHITE, align:"left", margin:0 });
  s.addText([
    { text:"真的", options:{ color:WHITE } },
    { text:"「记得你」", options:{ color:GOLD } },
    { text:"呢？", options:{ color:WHITE } },
  ], { x:0.66, y:2.5, w:9, h:0.8, fontFace:FACE, fontSize:40, bold:true, align:"left", margin:0 });

  s.addText([
    { text:"Language Coach", options:{ bold:true, color:WHITE, fontFace:"Georgia" } },
    { text:"  —— 越聊越懂你的 AI 语言学习搭子", options:{ color:"C9C1E4" } },
  ], { x:0.7, y:3.7, w:8.6, h:0.5, fontFace:FACE, fontSize:16, align:"left", margin:0 });

  s.addText("一个会记住你、会自己成长的语言伙伴。这是它和一个小女孩的故事。",
    { x:0.72, y:4.3, w:8.2, h:0.5, fontFace:FACE, fontSize:12.5, color:"A99FCB", align:"left", margin:0 });
})();

/* =====================================================================
   2 — 认识小雅
===================================================================== */
(() => {
  const s = p.addSlide(); bg(s, WHITE);
  chapter(s, "故事开始", "先认识一下小雅", VIO);

  // 左：头像卡
  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x:0.7, y:1.75, w:3.3, h:3.1, rectRadius:0.16, fill:{color:VSOFT}, line:{type:"none"}, shadow:shadow() });
  s.addShape(p.shapes.OVAL, { x:1.65, y:2.1, w:1.4, h:1.4, fill:{color:VIO}, line:{type:"none"} });
  s.addText("雅", { x:1.65, y:2.1, w:1.4, h:1.4, fontFace:FACE, fontSize:44, bold:true, color:WHITE, align:"center", valign:"middle", margin:0 });
  s.addText("小雅", { x:0.7, y:3.62, w:3.3, h:0.4, fontFace:FACE, fontSize:18, bold:true, color:TEXT, align:"center", margin:0 });
  s.addText("10 岁 · 喜欢小猫 · 英语不太好", { x:0.7, y:4.06, w:3.3, h:0.34, fontFace:FACE, fontSize:11.5, color:MUTED, align:"center", margin:0 });
  s.addText("（她，也是几亿语言学习者的缩影）", { x:0.7, y:4.42, w:3.3, h:0.32, fontFace:FACE, fontSize:10, italic:true, color:"9A8FB8", align:"center", margin:0 });

  // 右：叙事
  s.addText("她下载过一堆背单词、口语练习的 App。", { x:4.4, y:1.95, w:5.0, h:0.5, fontFace:FACE, fontSize:16, bold:true, color:TEXT, valign:"middle", margin:0 });
  s.addText("没有一个，坚持超过两个星期。", { x:4.4, y:2.5, w:5.0, h:0.5, fontFace:FACE, fontSize:16, bold:true, color:CORAL, valign:"middle", margin:0 });
  s.addText("不是她不努力 ——", { x:4.4, y:3.35, w:5.0, h:0.45, fontFace:FACE, fontSize:14, color:MUTED, valign:"middle", margin:0 });
  s.addText([
    { text:"而是没有一个 App，", options:{ color:TEXT } },
    { text:"真的「认识」她。", options:{ bold:true, color:VIOD } },
  ], { x:4.4, y:3.78, w:5.0, h:0.6, fontFace:FACE, fontSize:18, bold:true, valign:"middle", margin:0 });

  foot(s, "Language Coach · 一个会记住你的语言搭子", 2, false);
})();

/* =====================================================================
   3 — 痛点
===================================================================== */
(() => {
  const s = p.addSlide(); bg(s, WHITE);
  chapter(s, "她的困扰", "为什么我们总是坚持不下来？", CORAL);

  const pains = [
    ["“它不认识我”", "每次打开都从零开始，记不住我学过什么、错过什么", CORAL, CSOFT],
    ["“它对谁都一样”", "千篇一律的课程，刻板、无聊、不走心", GOLD, GSOFT],
    ["“一个人太孤单”", "没人陪、没人懂，越学越没动力，慢慢就放弃了", VIO, VSOFT],
  ];
  const cw=2.86, gx=0.18, x0=0.55, y=1.75, ch=2.55;
  pains.forEach(([t,d,c,soft],i)=>{
    const x = x0 + i*(cw+gx);
    card(s, x, y, cw, ch, c);
    s.addShape(p.shapes.OVAL, { x:x+0.3, y:y+0.32, w:0.62, h:0.62, fill:{color:soft}, line:{type:"none"} });
    s.addText(["①","②","③"][i], { x:x+0.3, y:y+0.32, w:0.62, h:0.62, fontFace:FACE, fontSize:22, bold:true, color:c, align:"center", valign:"middle", margin:0 });
    s.addText(t, { x:x+0.3, y:y+1.12, w:cw-0.55, h:0.5, fontFace:FACE, fontSize:16, bold:true, color:TEXT, valign:"middle", margin:0 });
    s.addText(d, { x:x+0.3, y:y+1.66, w:cw-0.58, h:0.8, fontFace:FACE, fontSize:11.5, color:MUTED, valign:"top", margin:0, lineSpacingMultiple:1.2 });
  });

  s.addText("小雅的困扰，正是这个行业最大的痛点：产品很多，但没有一个真正「懂你」。",
    { x:0.55, y:4.62, w:8.9, h:0.5, fontFace:FACE, fontSize:13, bold:true, color:VIOD, align:"center", valign:"middle", margin:0 });
  foot(s, "Language Coach · 一个会记住你的语言搭子", 3, false);
})();

/* =====================================================================
   4 — 转折：遇见会记住她的搭子
===================================================================== */
(() => {
  const s = p.addSlide(); bg(s, INK);
  s.addShape(p.shapes.OVAL, { x:7.6, y:-1.4, w:4.4, h:4.4, fill:{color:VIO, transparency:80}, line:{type:"none"} });
  s.addShape(p.shapes.OVAL, { x:0.57, y:0.56, w:0.16, h:0.16, fill:{color:GOLD}, line:{type:"none"} });
  s.addText("转折", { x:0.82, y:0.46, w:8.5, h:0.36, fontFace:FACE, fontSize:12, bold:true, color:GOLD, valign:"middle", margin:0, charSpacing:1 });
  s.addText("直到，她遇见了一个会「记住她」的搭子", { x:0.55, y:0.86, w:8.9, h:0.6, fontFace:FACE, fontSize:25, bold:true, color:WHITE, valign:"middle", margin:0 });

  const bubbles = [
    "上次你说最喜欢小猫 —— 今天我们就用英语聊聊你的猫，好吗？",
    "记得你常把「我十岁」说错哦，跟我念一遍：I am ten years old.",
    "欢迎回来，小雅！接着上次没聊完的那个话题，我们继续～",
  ];
  bubbles.forEach((t,i)=>{
    const y = 1.78 + i*0.92;
    s.addShape(p.shapes.ROUNDED_RECTANGLE, { x:0.7, y, w:7.2, h:0.74, rectRadius:0.16, fill:{color:WHITE}, line:{type:"none"}, shadow:shadow() });
    s.addShape(p.shapes.OVAL, { x:0.9, y:y+0.15, w:0.44, h:0.44, fill:{color:VIO}, line:{type:"none"} });
    s.addText("智", { x:0.9, y:y+0.15, w:0.44, h:0.44, fontFace:FACE, fontSize:14, bold:true, color:WHITE, align:"center", valign:"middle", margin:0 });
    s.addText(t, { x:1.5, y, w:6.25, h:0.74, fontFace:FACE, fontSize:12.5, color:TEXT, valign:"middle", margin:0, lineSpacingMultiple:1.0 });
  });

  s.addText([
    { text:"它并不是更聪明 —— ", options:{ color:"C9C1E4" } },
    { text:"它只是，记得你。", options:{ bold:true, color:GOLD } },
  ], { x:0.7, y:4.62, w:8.5, h:0.5, fontFace:FACE, fontSize:15, align:"left", valign:"middle", margin:0 });
  foot(s, "Language Coach · 一个会记住你的语言搭子", 4, true);
})();

/* =====================================================================
   5 — 越来越懂你（成长时间线）
===================================================================== */
(() => {
  const s = p.addSlide(); bg(s, WHITE);
  chapter(s, "一起成长", "用得越久，它越懂你", TEAL);

  // 连接线
  s.addShape(p.shapes.LINE, { x:1.7, y:2.95, w:6.6, h:0, line:{color:"CFE8E2", width:2} });
  const stages = [
    ["第一次见面","还在摸索","它小心试探你的水平，你磕磕绊绊", VIO],
    ["一周以后","开始默契","它摸清了你的弱点，难度刚刚好", GOLD],
    ["一个月后","像老朋友","聊你爱的话题，错越来越少、越说越顺", TEAL],
  ];
  const cx0 = 1.95, gap = 3.05;
  stages.forEach(([t,h2,d,c],i)=>{
    const x = cx0 + i*gap;
    s.addShape(p.shapes.OVAL, { x:x-0.4, y:2.55, w:0.8, h:0.8, fill:{color:c}, line:{color:WHITE,width:3} });
    s.addText(String(i+1), { x:x-0.4, y:2.55, w:0.8, h:0.8, fontFace:FACE, fontSize:22, bold:true, color:WHITE, align:"center", valign:"middle", margin:0 });
    // 上方标题
    s.addText(t, { x:x-1.3, y:1.85, w:2.6, h:0.34, fontFace:FACE, fontSize:13.5, bold:true, color:TEXT, align:"center", margin:0 });
    s.addText(h2, { x:x-1.3, y:2.18, w:2.6, h:0.3, fontFace:FACE, fontSize:11, bold:true, color:c, align:"center", margin:0 });
    // 下方说明
    s.addText(d, { x:x-1.35, y:3.55, w:2.7, h:0.8, fontFace:FACE, fontSize:11, color:MUTED, align:"center", valign:"top", margin:0, lineSpacingMultiple:1.2 });
  });

  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x:0.55, y:4.6, w:8.9, h:0.6, rectRadius:0.1, fill:{color:TSOFT}, line:{type:"none"} });
  s.addText("每聊一次，它都在悄悄更新「关于你」的那本书 —— 这就是它会成长的秘密。",
    { x:0.8, y:4.6, w:8.4, h:0.6, fontFace:FACE, fontSize:12, bold:true, color:"0E7B6E", align:"center", valign:"middle", margin:0 });
  foot(s, "Language Coach · 一个会记住你的语言搭子", 5, false);
})();

/* =====================================================================
   6 — 你不再孤单（社交）
===================================================================== */
(() => {
  const s = p.addSlide(); bg(s, WHITE);
  chapter(s, "不止一个人", "学习路上，你不再孤单", VIO);

  // 左：叙事
  s.addText("它还会帮你，找到「同路人」", { x:0.6, y:1.85, w:4.1, h:0.5, fontFace:FACE, fontSize:16, bold:true, color:TEXT, valign:"middle", margin:0 });
  s.addText("在练同一种语言的人里，自动找到那个和你最像的人 —— 一样的爱好、相近的水平。",
    { x:0.6, y:2.5, w:4.2, h:0.9, fontFace:FACE, fontSize:12.5, color:MUTED, valign:"top", margin:0, lineSpacingMultiple:1.3 });
  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x:0.6, y:3.55, w:4.2, h:1.05, rectRadius:0.12, fill:{color:VSOFT}, line:{type:"none"} });
  s.addText([
    { text:"别人走过的弯路，\n", options:{ color:TEXT } },
    { text:"成了你的捷径。", options:{ bold:true, color:VIOD } },
  ], { x:0.85, y:3.55, w:3.8, h:1.05, fontFace:FACE, fontSize:15, bold:true, valign:"middle", margin:0, lineSpacingMultiple:1.2 });

  // 右：匹配卡
  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x:5.2, y:1.8, w:4.25, h:2.95, rectRadius:0.14, fill:{color:WHITE}, line:{color:LINE,width:1}, shadow:shadow() });
  // 两个头像
  s.addShape(p.shapes.OVAL, { x:5.95, y:2.15, w:0.95, h:0.95, fill:{color:VIO}, line:{type:"none"} });
  s.addText("雅", { x:5.95, y:2.15, w:0.95, h:0.95, fontFace:FACE, fontSize:26, bold:true, color:WHITE, align:"center", valign:"middle", margin:0 });
  s.addText("⟷", { x:6.9, y:2.15, w:0.85, h:0.95, fontFace:FACE, fontSize:26, bold:true, color:GOLD, align:"center", valign:"middle", margin:0 });
  s.addShape(p.shapes.OVAL, { x:7.75, y:2.15, w:0.95, h:0.95, fill:{color:TEAL}, line:{type:"none"} });
  s.addText("朵", { x:7.75, y:2.15, w:0.95, h:0.95, fontFace:FACE, fontSize:26, bold:true, color:WHITE, align:"center", valign:"middle", margin:0 });
  s.addText("小雅  ×  朵朵 · 契合度 92", { x:5.4, y:3.2, w:3.85, h:0.34, fontFace:FACE, fontSize:13, bold:true, color:TEXT, align:"center", margin:0 });
  // 共同点标签
  const tags = ["都爱猫", "都在入门", "都爱看动画"];
  let tx = 5.62;
  tags.forEach(t=>{
    const w = 0.34 + t.length*0.2;
    s.addShape(p.shapes.ROUNDED_RECTANGLE, { x:tx, y:3.62, w, h:0.4, rectRadius:0.2, fill:{color:VSOFT}, line:{type:"none"} });
    s.addText(t, { x:tx, y:3.62, w, h:0.4, fontFace:FACE, fontSize:10.5, bold:true, color:VIOD, align:"center", valign:"middle", margin:0 });
    tx += w + 0.18;
  });
  s.addText("一键借用朵朵踩过的坑，变成你的练习题", { x:5.4, y:4.18, w:3.85, h:0.4, fontFace:FACE, fontSize:10.5, color:MUTED, align:"center", valign:"middle", margin:0 });

  foot(s, "Language Coach · 一个会记住你的语言搭子", 6, false);
})();

/* =====================================================================
   7 — 这是一门好生意
===================================================================== */
(() => {
  const s = p.addSlide(); bg(s, WHITE);
  chapter(s, "商业价值", "而这，是一门很好的生意", GOLD);

  const reasons = [
    ["市场够大","学语言是高频、长期、愿意花钱的刚需大市场", VIO],
    ["黏性够强","越用越懂你 → 越离不开 → 愿意持续付费", CORAL],
    ["可复制","这套「懂你」的能力，能搬到任何长期陪伴的场景", TEAL],
  ];
  reasons.forEach(([t,d,c],i)=>{
    const y = 1.62 + i*1.12;
    card(s, 0.55, y, 4.45, 1.0, c);
    s.addText(t, { x:0.82, y:y+0.13, w:4.0, h:0.36, fontFace:FACE, fontSize:14.5, bold:true, color:TEXT, margin:0 });
    s.addText(d, { x:0.82, y:y+0.52, w:4.05, h:0.44, fontFace:FACE, fontSize:10.5, color:MUTED, margin:0, lineSpacingMultiple:1.12 });
  });

  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x:5.3, y:1.62, w:4.15, h:3.5, rectRadius:0.14, fill:{color:INK}, line:{type:"none"}, shadow:shadow() });
  s.addText("可以怎么赚钱", { x:5.58, y:1.84, w:3.6, h:0.4, fontFace:FACE, fontSize:14.5, bold:true, color:WHITE, margin:0 });
  [
    ["个人订阅","一个懂你的私人外教，按月付费"],
    ["家庭账号","一家人各有专属档案，共学不互扰"],
    ["学校 / 机构","班级经验互通，老师看到大家的薄弱点"],
    ["平台生态","用的人越多，经验越丰富，越好用"],
  ].forEach(([t,d],i)=>{
    const y = 2.42 + i*0.62;
    s.addShape(p.shapes.OVAL, { x:5.58, y, w:0.4, h:0.4, fill:{color:GOLD}, line:{type:"none"} });
    s.addText(String(i+1), { x:5.58, y, w:0.4, h:0.4, fontFace:FACE, fontSize:13, bold:true, color:INK, align:"center", valign:"middle", margin:0 });
    s.addText([{text:t+"   ",options:{bold:true,color:WHITE}},{text:d,options:{color:"BDB4DA"}}],
      { x:6.1, y:y-0.05, w:3.25, h:0.5, fontFace:FACE, fontSize:10.5, valign:"middle", margin:0 });
  });
  foot(s, "Language Coach · 一个会记住你的语言搭子", 7, false);
})();

/* =====================================================================
   8 — 走进很多人的生活（场景）
===================================================================== */
(() => {
  const s = p.addSlide(); bg(s, WHITE);
  chapter(s, "落地场景", "它可以走进很多人的生活", VIO);

  const scenes = [
    ["孩子","寓教于乐，记住兴趣，越学越爱", VIO, VSOFT],
    ["上班族","碎片时间练口语，开口不再尴尬", TEAL, TSOFT],
    ["出国党","行前突击，按真实场景陪练", GOLD, GSOFT],
    ["银发族","耐心、不催、慢慢来，陪着学", CORAL, CSOFT],
    ["家庭","亲子共学，一人一个专属档案", TEAL, TSOFT],
    ["学校","因材施教，帮老师减轻负担", VIO, VSOFT],
  ];
  const cw=2.86, ch=1.42, gx=0.18, gy=0.2, x0=0.55, y0=1.62;
  scenes.forEach(([t,d,c,soft],i)=>{
    const x = x0 + (i%3)*(cw+gx);
    const y = y0 + Math.floor(i/3)*(ch+gy);
    s.addShape(p.shapes.ROUNDED_RECTANGLE, { x, y, w:cw, h:ch, rectRadius:0.1, fill:{color:WHITE}, line:{color:LINE,width:1}, shadow:shadow() });
    s.addShape(p.shapes.OVAL, { x:x+0.24, y:y+0.26, w:0.62, h:0.62, fill:{color:soft}, line:{type:"none"} });
    s.addText(t.slice(0,1), { x:x+0.24, y:y+0.26, w:0.62, h:0.62, fontFace:FACE, fontSize:20, bold:true, color:c, align:"center", valign:"middle", margin:0 });
    s.addText(t, { x:x+1.0, y:y+0.28, w:cw-1.2, h:0.58, fontFace:FACE, fontSize:14, bold:true, color:TEXT, valign:"middle", margin:0 });
    s.addText(d, { x:x+0.26, y:y+0.94, w:cw-0.5, h:0.42, fontFace:FACE, fontSize:10, color:MUTED, valign:"middle", margin:0, lineSpacingMultiple:1.05 });
  });
  foot(s, "Language Coach · 一个会记住你的语言搭子", 8, false);
})();

/* =====================================================================
   9 — 未来畅想
===================================================================== */
(() => {
  const s = p.addSlide(); bg(s, INK);
  // 扩散光环
  s.addShape(p.shapes.OVAL, { x:3.0, y:-2.2, w:4.0, h:4.0, fill:{color:VIO, transparency:86}, line:{type:"none"} });
  s.addShape(p.shapes.OVAL, { x:2.2, y:-3.0, w:5.6, h:5.6, fill:{color:VIO, transparency:92}, line:{type:"none"} });
  s.addShape(p.shapes.OVAL, { x:8.5, y:3.4, w:3.0, h:3.0, fill:{color:GOLD, transparency:84}, line:{type:"none"} });

  s.addShape(p.shapes.OVAL, { x:0.57, y:0.58, w:0.16, h:0.16, fill:{color:GOLD}, line:{type:"none"} });
  s.addText("未来畅想", { x:0.82, y:0.48, w:8, h:0.36, fontFace:FACE, fontSize:12, bold:true, color:GOLD, valign:"middle", margin:0, charSpacing:1 });

  s.addText([
    { text:"今天是语言，", options:{ color:WHITE } },
    { text:"明天是……", options:{ color:GOLD } },
  ], { x:0.6, y:1.55, w:9, h:0.9, fontFace:FACE, fontSize:36, bold:true, align:"left", margin:0 });

  s.addText("一个真正「懂你」的 AI，不该只会教英语。",
    { x:0.62, y:2.75, w:8.6, h:0.5, fontFace:FACE, fontSize:16, color:"DCD5F0", align:"left", margin:0 });
  s.addText("它可以是懂你的健康顾问、学习导师、生活伙伴 —— 你成长，它一起成长；你变化，它跟着懂你。",
    { x:0.62, y:3.3, w:8.4, h:0.8, fontFace:FACE, fontSize:14, color:"B3A9D2", align:"left", margin:0, lineSpacingMultiple:1.3 });

  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x:0.6, y:4.45, w:8.2, h:0.62, rectRadius:0.12, fill:{color:INK2}, line:{color:GOLD,width:1.25} });
  s.addText("从一个语言搭子，到每个人的「终身 AI 伙伴」。",
    { x:0.6, y:4.45, w:8.2, h:0.62, fontFace:FACE, fontSize:14, bold:true, color:WHITE, align:"center", valign:"middle", margin:0 });
})();

/* =====================================================================
   10 — 结尾
===================================================================== */
(() => {
  const s = p.addSlide(); bg(s, INK);
  s.addShape(p.shapes.OVAL, { x:-1.6, y:2.4, w:4.6, h:4.6, fill:{color:VIO, transparency:80}, line:{type:"none"} });
  s.addShape(p.shapes.OVAL, { x:8.0, y:-1.6, w:3.8, h:3.8, fill:{color:GOLD, transparency:84}, line:{type:"none"} });

  s.addText("让每个人，", { x:0.8, y:1.9, w:8.4, h:0.8, fontFace:FACE, fontSize:38, bold:true, color:WHITE, align:"center", margin:0 });
  s.addText([
    { text:"都被", options:{ color:WHITE } },
    { text:"记住", options:{ color:GOLD } },
    { text:"，被", options:{ color:WHITE } },
    { text:"懂得", options:{ color:GOLD } },
    { text:"。", options:{ color:WHITE } },
  ], { x:0.8, y:2.7, w:8.4, h:0.8, fontFace:FACE, fontSize:38, bold:true, align:"center", margin:0 });

  s.addText([
    { text:"Language Coach", options:{ bold:true, color:WHITE, fontFace:"Georgia" } },
    { text:"  ·  越聊越懂你的 AI 语言学习搭子", options:{ color:"C5BCE2" } },
  ], { x:0, y:3.9, w:W, h:0.5, fontFace:FACE, fontSize:14, align:"center", margin:0 });
  s.addText("The Maze · 个人助理与深度个性化赛道", { x:0, y:4.55, w:W, h:0.34, fontFace:FACE, fontSize:11, color:"9A8FB8", align:"center", margin:0 });
})();

p.writeFile({ fileName: "Language_Coach_商务故事版.pptx" }).then(f => console.log("OK ->", f));
