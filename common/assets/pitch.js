// Common full-pitch drawing parts (2026-12-08).
// Coordinates are metres: x 0..105 (left goal line -> right goal line),
// y 0..68 (top touchline -> bottom touchline). One px-per-metre scale for
// both axes. Dimensions: pitch-definition.json / pitch-full.svg.
// Usage (canvas): const T = makePitchTransform(56, 40, 9.6);
//   drawPitch(ctx, T); drawPlayer(ctx, T, {x:52.5,y:34}, {...}); drawBall(ctx,T,{x:52.5,y:34});
// fmlens replay must use this same definition (convert its coordinates to
// metres first, flipping axes explicitly if its orientation differs).
"use strict";
const PITCH = {
  length: 105, width: 68, halfway: 52.5, centre: {x: 52.5, y: 34},
  centreCircleR: 9.15, cornerArcR: 1,
  penaltyArea: {depth: 16.5, width: 40.32, y0: 13.84, y1: 54.16},
  goalArea: {depth: 5.5, width: 18.32, y0: 24.84, y1: 43.16},
  penaltySpot: 11, penaltyArcR: 9.15,
  goal: {width: 7.32, y0: 30.34, y1: 37.66, depth: 1.5},
  laneY: [13.6, 27.2, 40.8, 54.4], thirdX: [35, 70],
  // Zone boundaries (2026-12-13): thirds x=35/70; lanes from centre y=34
  // at +/-9.16m and +/-20.16m -> 13.84/24.84/43.16/54.16.
  zoneX: [0, 35, 70, 105], zoneY: [0, 13.84, 24.84, 43.16, 54.16, 68],
  colours: {navy:"#0B2535", steel:"#8597B2", gold:"#C49363",
            pitchDark:"#174A2A", pitchLight:"#1E5C34", ball:"#FFFFFF"}
};
function makePitchTransform(originX, originY, pxPerMetre) {
  return {ox: originX, oy: originY, s: pxPerMetre,
          x: m => originX + m * pxPerMetre,
          y: m => originY + m * pxPerMetre,
          pt: p => ({x: originX + p.x * pxPerMetre, y: originY + p.y * pxPerMetre})};
}
function drawPitch(ctx, T, opts = {}) {
  const {length:L, width:W} = PITCH;
  // Checkerboard (2026-12-13): the two greens alternate on the 5-lane x
  // 3-third zone grid itself, so the colour breaks ARE the zone breaks.
  for (let ix = 0; ix < PITCH.zoneX.length - 1; ix++) {
    for (let iy = 0; iy < PITCH.zoneY.length - 1; iy++) {
      ctx.fillStyle = (ix + iy) % 2 ? PITCH.colours.pitchLight : PITCH.colours.pitchDark;
      ctx.fillRect(T.x(PITCH.zoneX[ix]), T.y(PITCH.zoneY[iy]),
                   (PITCH.zoneX[ix+1]-PITCH.zoneX[ix]) * T.s + 1,
                   (PITCH.zoneY[iy+1]-PITCH.zoneY[iy]) * T.s + 1);
    }
  }
  ctx.strokeStyle = "rgba(255,255,255,.92)"; ctx.lineWidth = 2.5;
  ctx.strokeRect(T.x(0), T.y(0), L * T.s, W * T.s);
  const line = (a,b) => { ctx.beginPath(); ctx.moveTo(T.x(a.x),T.y(a.y)); ctx.lineTo(T.x(b.x),T.y(b.y)); ctx.stroke(); };
  line({x:PITCH.halfway,y:0},{x:PITCH.halfway,y:W});
  ctx.beginPath(); ctx.arc(T.x(52.5), T.y(34), PITCH.centreCircleR*T.s, 0, Math.PI*2); ctx.stroke();
  const box = (x0,y0,x1,y1) => ctx.strokeRect(T.x(x0),T.y(y0),(x1-x0)*T.s,(y1-y0)*T.s);
  box(0,13.84,16.5,54.16); box(88.5,13.84,105,54.16);
  box(0,24.84,5.5,43.16);  box(99.5,24.84,105,43.16);
  // Penalty arcs: only outside the penalty area.
  const a = Math.acos((16.5-11)/9.15);
  ctx.beginPath(); ctx.arc(T.x(11),T.y(34),9.15*T.s,-a,a); ctx.stroke();
  ctx.beginPath(); ctx.arc(T.x(94),T.y(34),9.15*T.s,Math.PI-a,Math.PI+a); ctx.stroke();
  // Corner arcs (r=1m)
  [[0,0,0],[105,0,Math.PI/2],[105,68,Math.PI],[0,68,Math.PI*1.5]].forEach(([cx,cy,st])=>{
    ctx.beginPath(); ctx.arc(T.x(cx),T.y(cy),T.s,st,st+Math.PI/2); ctx.stroke();});
  // Goals (7.32m wide, drawn 1.5m deep outside the goal line)
  ctx.fillStyle = "#fff";
  ctx.fillRect(T.x(-1.5),T.y(30.34),1.5*T.s,7.32*T.s);
  ctx.fillRect(T.x(105),T.y(30.34),1.5*T.s,7.32*T.s);
  ctx.fillStyle = "#fff";
  [52.5,11,94].forEach(x=>{ctx.beginPath();ctx.arc(T.x(x),T.y(34),3.5,0,Math.PI*2);ctx.fill();});
  if (opts.guides !== false) {
    // Zone boundary lines on top of the checkerboard colour breaks.
    ctx.save(); ctx.strokeStyle="rgba(255,255,255,.35)"; ctx.lineWidth=1.5;
    PITCH.zoneY.slice(1,-1).forEach(y=>line({x:0,y},{x:L,y}));
    PITCH.zoneX.slice(1,-1).forEach(x=>line({x,y:0},{x,y:W}));
    ctx.restore();
  }
}
// Small icon (radius 11px at 1120px canvas) with number inside, no name label.
function drawPlayer(ctx, T, posM, {fill, stroke, number, numberColour, radius=11, wedge, facing}={}) {
  const p = T.pt(posM);
  ctx.beginPath(); ctx.ellipse(p.x,p.y+12,12,4,0,0,Math.PI*2);
  ctx.fillStyle="rgba(0,0,0,.28)"; ctx.fill();
  if (facing !== undefined && facing !== null) {
    // Body-orientation marker (2026-12-13): small triangle just outside
    // the circle, pointing along `facing` (screen radians, y down).
    // It never overlaps the shirt number.
    const ux = Math.cos(facing), uy = Math.sin(facing), px = -uy, py = ux;
    ctx.beginPath();
    ctx.moveTo(p.x + ux*(radius+10), p.y + uy*(radius+10));
    ctx.lineTo(p.x + ux*(radius+1) + px*5, p.y + uy*(radius+1) + py*5);
    ctx.lineTo(p.x + ux*(radius+1) - px*5, p.y + uy*(radius+1) - py*5);
    ctx.closePath();
    ctx.fillStyle = fill; ctx.fill();
    ctx.lineWidth = 2; ctx.strokeStyle = "#FFFFFF"; ctx.stroke();
  }
  if (wedge !== undefined) {
    const base = -2.55 + 1.0 * wedge;
    ctx.beginPath(); ctx.moveTo(p.x,p.y); ctx.arc(p.x,p.y,30,base,base+0.85); ctx.closePath();
    ctx.fillStyle="rgba(196,147,99,.45)"; ctx.fill();
    ctx.strokeStyle="rgba(196,147,99,.95)"; ctx.lineWidth=2; ctx.stroke();
    ctx.beginPath(); ctx.arc(p.x,p.y,37,base+.1,base+.95);
    ctx.strokeStyle="#C49363"; ctx.lineWidth=3; ctx.stroke();
  }
  ctx.beginPath(); ctx.arc(p.x,p.y,radius,0,Math.PI*2);
  ctx.fillStyle=fill; ctx.fill(); ctx.lineWidth=2.5; ctx.strokeStyle=stroke; ctx.stroke();
  ctx.font="900 11px sans-serif"; ctx.textAlign="center"; ctx.textBaseline="middle";
  ctx.fillStyle=numberColour; ctx.fillText(String(number),p.x,p.y+0.5);
  ctx.textAlign="left"; ctx.textBaseline="alphabetic";
}
function drawBall(ctx, T, posM, air=0) {
  // White realistic ball (2026-12-13): white body, thick navy outline and
  // pentagon patches, clipped to the circle. Yellow ball retired.
  const p = T.pt(posM), lift = air*26, r = 11 + air*3, cy = p.y - lift;
  ctx.beginPath(); ctx.ellipse(p.x,p.y+8,11-air*3,4,0,0,Math.PI*2);
  ctx.fillStyle="rgba(0,0,0,.35)"; ctx.fill();
  ctx.save();
  ctx.beginPath(); ctx.arc(p.x,cy,r,0,Math.PI*2); ctx.clip();
  ctx.fillStyle=PITCH.colours.ball; ctx.fillRect(p.x-r,cy-r,2*r,2*r);
  ctx.fillStyle=PITCH.colours.navy;
  ctx.beginPath();
  for (let i=0;i<5;i++){ const a=-Math.PI/2+i*2*Math.PI/5;
    const vx=p.x+Math.cos(a)*r*0.40, vy=cy+Math.sin(a)*r*0.40;
    i?ctx.lineTo(vx,vy):ctx.moveTo(vx,vy); }
  ctx.closePath(); ctx.fill();
  for (let i=0;i<5;i++){ const a=-Math.PI/2+i*2*Math.PI/5+Math.PI/5;
    ctx.beginPath(); ctx.arc(p.x+Math.cos(a)*r*0.88, cy+Math.sin(a)*r*0.88, r*0.19, 0, Math.PI*2); ctx.fill(); }
  ctx.restore();
  ctx.beginPath(); ctx.arc(p.x,cy,r,0,Math.PI*2);
  ctx.lineWidth=2.5; ctx.strokeStyle=PITCH.colours.navy; ctx.stroke();
}
if (typeof module !== "undefined") module.exports = {PITCH, makePitchTransform, drawPitch, drawPlayer, drawBall};
// --- Overlay parts (2026-12-08 stock expansion) ---
// Zone rect in metres, e.g. conditional zone {x0:100,y0:48,x1:105,y1:56}.
function drawZone(ctx, T, {x0,y0,x1,y1}, colour="#C49363") {
  ctx.save();
  ctx.fillStyle = colour + "33"; ctx.fillRect(T.x(x0),T.y(y0),(x1-x0)*T.s,(y1-y0)*T.s);
  ctx.strokeStyle = colour; ctx.lineWidth = 2;
  ctx.strokeRect(T.x(x0),T.y(y0),(x1-x0)*T.s,(y1-y0)*T.s);
  ctx.beginPath(); ctx.rect(T.x(x0),T.y(y0),(x1-x0)*T.s,(y1-y0)*T.s); ctx.clip();
  ctx.strokeStyle = colour + "99"; ctx.lineWidth = 1.5;
  for (let d=-(y1-y0); d<(x1-x0); d+=1.4) {
    ctx.beginPath(); ctx.moveTo(T.x(x0+d),T.y(y1)); ctx.lineTo(T.x(x0+d+(y1-y0)),T.y(y0)); ctx.stroke();
  }
  ctx.restore();
}
// Sector (pressing/cover shadow): apex posM, direction rad, radius m, opening rad.
function drawSector(ctx, T, posM, direction, radiusM=10, opening=0.85) {
  const p=T.pt(posM);
  ctx.beginPath(); ctx.moveTo(p.x,p.y);
  ctx.arc(p.x,p.y,radiusM*T.s,direction-opening/2,direction+opening/2); ctx.closePath();
  ctx.fillStyle="rgba(196,147,99,.4)"; ctx.fill();
  ctx.strokeStyle="#C49363"; ctx.lineWidth=2; ctx.stroke();
}
// Arrow between metre points. kind: "pass" dashed steel / "run" solid gold /
// "cross" curved gold (control point offset perpendicular by curveM).
function drawArrow(ctx, T, fromM, toM, kind="run", curveM=6) {
  const a=T.pt(fromM), b=T.pt(toM);
  const colour = kind==="pass" ? "#8597B2" : "#C49363";
  ctx.save(); ctx.strokeStyle=colour; ctx.fillStyle=colour; ctx.lineWidth=3;
  if (kind==="pass") ctx.setLineDash([7,6]);
  ctx.beginPath(); ctx.moveTo(a.x,a.y);
  let ang;
  if (kind==="cross") {
    const mx=(a.x+b.x)/2, my=(a.y+b.y)/2, dx=b.x-a.x, dy=b.y-a.y, len=Math.hypot(dx,dy)||1;
    const cx=mx-dy/len*curveM*T.s, cy=my+dx/len*curveM*T.s;
    ctx.quadraticCurveTo(cx,cy,b.x,b.y);
    ang=Math.atan2(b.y-cy,b.x-cx);
  } else { ctx.lineTo(b.x,b.y); ang=Math.atan2(b.y-a.y,b.x-a.x); }
  ctx.stroke(); ctx.setLineDash([]);
  ctx.beginPath(); ctx.moveTo(b.x,b.y);
  ctx.lineTo(b.x-12*Math.cos(ang-0.42), b.y-12*Math.sin(ang-0.42));
  ctx.lineTo(b.x-12*Math.cos(ang+0.42), b.y-12*Math.sin(ang+0.42));
  ctx.closePath(); ctx.fill(); ctx.restore();
}
if (typeof module !== "undefined") Object.assign(module.exports,{drawZone,drawSector,drawArrow});
// --- fmlens座標と左右の共通変換（2026-12-11、FORMAT.md第9節18項） ---
// pitch.py と同仕様。生座標はピッチ中央が原点、x＝幅・y＝長さ（フレームは
// cm、イベントの lat/lon は x/y と同符号のm）、9試合とも halfW 34.3125m・
// halfL 50.325m。攻撃方向は試合・ハーフごとにホームGKの平均yから判定し
// （ピリオド番号で決め打ちしない）、ホーム基準は lx=-s*x、ay=s*y、相手基準
// へは両方反転する180度回転（片軸だけ反転すると左右が鏡像になる）。
// lx+＝そのチームの左、ay+＝攻撃方向（155単位中150単位一致で確定済み、
// 再議論しない。実測は coordinate-left-right-audit-2026-12-11.md）。
// 描画は lx をそのまま画面の横軸に置かず、下の描画変換だけを使う。実座標図は
// 生成時に checkKnownSides() か対象点の符号で機械検算する。
// 検算スクリプト: assets/pitch_coords_check.py（本ファイルも node で照合）。
const FMLENS_HALF_W = 34.3125, FMLENS_HALF_L = 50.325;
const KNOWN_SIDES = {"Shuka Kitahara": +1, "Namie Shimabukuro": -1};
// 攻撃方向 s。ホームGKの生y平均が正なら s=-1（ホームは生の -y へ攻撃）。
function attackSignHome(homeGkMeanRawY) { return homeGkMeanRawY > 0 ? -1 : 1; }
// 生座標（m。フレームのcmは /100 してから）→ チーム基準 {lx, ay}。
function rawToTeam(x, y, s, team = "home") {
  if (team !== "home" && team !== "away") throw new Error(`team must be 'home' or 'away': ${team}`);
  if (s !== -1 && s !== 1) throw new Error(`s must be -1 or 1: ${s}`);
  const lx = -s * x, ay = s * y;
  return team === "home" ? {lx, ay} : {lx: -lx, ay: -ay};
}
function teamToRaw(lx, ay, s, team = "home") {
  if (team === "away") { lx = -lx; ay = -ay; }
  else if (team !== "home") throw new Error(`team must be 'home' or 'away': ${team}`);
  return {x: -s * lx, y: s * ay};
}
// 一方のチーム基準 → 他方のチーム基準（180度回転。片軸反転は鏡像）。
function flipTeamBasis(lx, ay) { return {lx: -lx, ay: -ay}; }
// 左右ラベルは必ず lx の符号から作る（添字・列順で左を決めない）。
function leftRight(lx) { return lx > 0 ? "左" : lx < 0 ? "右" : "中央線"; }
// 攻撃↑の縦ピッチ（y上向き座標）: 画面x=-lx で左を画面左へ。
function toPlotVertical(lx, ay) { return {x: -lx, y: ay}; }
// 攻撃→の横ピッチ（y上向き座標）: 画面y=+lx で左を画面上へ。
function toPlotHorizontal(lx, ay) { return {x: ay, y: lx}; }
// ゴールラインからの深さで描く図。ゴールを上（y=0）に置き同じ反転。
function toPlotDepth(lx, depth) { return {x: -lx, y: -depth}; }
// 攻撃↑の縦ピッチ（canvas/HTML、y下向き）のピクセル座標。左が画面左。
function toScreenVertical(lx, ay, centreX, centreY, pxPerMetre) {
  return {x: centreX - lx * pxPerMetre, y: centreY - ay * pxPerMetre};
}
// 攻撃→の横ピッチ（canvas/HTML、y下向き）のピクセル座標。左が画面上、
// 右サイドの形は画面下に来る。
function toScreenHorizontal(lx, ay, centreX, centreY, pxPerMetre) {
  return {x: centreX + ay * pxPerMetre, y: centreY - lx * pxPerMetre};
}
// チーム基準 → 本ファイルのメートル座標（攻撃→、yは上タッチライン0）。
// 既定は fmlens 実寸のまま。ストックの 105×68m ピッチへ重ねる場合だけ
// length/width を明示して軸ごとに伸縮する（実寸ではないことに注意）。
function toPitchM(lx, ay, {halfL = FMLENS_HALF_L, halfW = FMLENS_HALF_W, length = null, width = null} = {}) {
  let x = ay + halfL, y = halfW - lx;
  if (length !== null) x = x * length / (2 * halfL);
  if (width !== null) y = y * width / (2 * halfW);
  return {x, y};
}
// 既知選手の lx の符号の機械検算。不一致の一覧を返す（空なら合格）。
// 既定は左WB Kitahara lx>0／右SB Shimabukuro lx<0（ノジマ基準前提）。
function checkKnownSides(lxByName, expected = KNOWN_SIDES) {
  const bad = [];
  for (const [name, sign] of Object.entries(expected)) {
    const lx = lxByName[name];
    if (lx === undefined || lx === null || lx === 0 || (lx > 0) !== (sign > 0))
      bad.push({name, expectedSign: sign, lx: lx ?? null});
  }
  return bad;
}
if (typeof module !== "undefined") Object.assign(module.exports, {
  FMLENS_HALF_W, FMLENS_HALF_L, KNOWN_SIDES, attackSignHome, rawToTeam,
  teamToRaw, flipTeamBasis, leftRight, toPlotVertical, toPlotHorizontal,
  toPlotDepth, toScreenVertical, toScreenHorizontal, toPitchM, checkKnownSides});
