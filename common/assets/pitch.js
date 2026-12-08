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
  colours: {navy:"#0B2535", steel:"#8597B2", gold:"#C49363",
            pitchDark:"#174A2A", pitchLight:"#1E5C34", ball:"#FFD400"}
};
function makePitchTransform(originX, originY, pxPerMetre) {
  return {ox: originX, oy: originY, s: pxPerMetre,
          x: m => originX + m * pxPerMetre,
          y: m => originY + m * pxPerMetre,
          pt: p => ({x: originX + p.x * pxPerMetre, y: originY + p.y * pxPerMetre})};
}
function drawPitch(ctx, T, opts = {}) {
  const {length:L, width:W} = PITCH;
  for (let i = 0; i < 20; i++) {
    ctx.fillStyle = i % 2 ? PITCH.colours.pitchLight : PITCH.colours.pitchDark;
    ctx.fillRect(T.x(i * L / 20), T.y(0), L / 20 * T.s + 1, W * T.s);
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
    ctx.save(); ctx.strokeStyle="rgba(255,255,255,.16)"; ctx.lineWidth=1.5; ctx.setLineDash([7,9]);
    PITCH.laneY.forEach(y=>line({x:0,y},{x:L,y}));
    PITCH.thirdX.forEach(x=>line({x,y:0},{x,y:W}));
    ctx.restore();
  }
}
// Small icon (radius 11px at 1120px canvas) with number inside, no name label.
function drawPlayer(ctx, T, posM, {fill, stroke, number, numberColour, radius=11, wedge}={}) {
  const p = T.pt(posM);
  ctx.beginPath(); ctx.ellipse(p.x,p.y+12,12,4,0,0,Math.PI*2);
  ctx.fillStyle="rgba(0,0,0,.28)"; ctx.fill();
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
  const p = T.pt(posM), lift = air*26, r = 11 + air*3;
  ctx.beginPath(); ctx.ellipse(p.x,p.y+8,11-air*3,4,0,0,Math.PI*2);
  ctx.fillStyle="rgba(0,0,0,.35)"; ctx.fill();
  ctx.beginPath(); ctx.arc(p.x,p.y-lift,r,0,Math.PI*2);
  ctx.fillStyle=PITCH.colours.ball; ctx.fill();
  ctx.lineWidth=2.5; ctx.strokeStyle=PITCH.colours.navy; ctx.stroke();
  ctx.beginPath(); ctx.arc(p.x-4,p.y-lift-4,3.5,0,Math.PI*2);
  ctx.fillStyle="rgba(255,255,255,.85)"; ctx.fill();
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
