#!/usr/bin/env python3
"""Chaox10 patch 11 (3 Dec): half hearts, a 3 or 6 lives option, the AI's eye shoots at the heroes,
a minimap with every squad member, and arrows to friends who are off screen.

    python3 patch11-halfhearts-lives-eyeshots-map.py index.html

Replaces exact pieces of index.html and stops with an error, changing nothing, if one of them moved.
"""
import sys

path = sys.argv[1]
src = open(path, encoding='utf-8').read()
out = src


def rep(old, new, count=1):
    global out
    n = out.count(old)
    if n != count:
        sys.exit(f'patch11: expected {count} match(es), found {n}: {old[:90]!r}')
    out = out.replace(old, new)


# ---------- half hearts ----------
# every hit costs half a heart
rep("S.hp--; L.hurt = true;", "S.hp = Math.round((S.hp - 0.5) * 2) / 2; L.hurt = true;")
# Bloom heals friends a whole heart, never over the top
rep("else if (pl.hp < S.maxHp) { pl.hp++;", "else if (pl.hp < S.maxHp) { pl.hp = Math.min(S.maxHp, pl.hp + 1);")
# the hearts over the hero's head: a half heart is filled on its left side
rep("""  const s = 12, gap = 2, n = Math.max(1, max, hp), w = n * s + (n - 1) * gap, low = hp === 1 && Math.floor(clock * 4) % 2;""",
    """  const s = 12, gap = 2, n = Math.max(1, max, Math.ceil(hp)), w = n * s + (n - 1) * gap, low = hp <= 1 && Math.floor(clock * 4) % 2;""")
rep("""    heartPath(ctx, x, y, s); const on = i < hp;
    ctx.fillStyle = on ? (low ? '#ffffff' : '#ff3355') : 'rgba(255,255,255,.12)'; ctx.fill();
    ctx.lineWidth = 1.4; ctx.strokeStyle = on ? '#ffd6de' : 'rgba(255,255,255,.4)'; ctx.stroke();""",
    """    const f = Math.max(0, Math.min(1, hp - i)), on = f > 0;
    heartPath(ctx, x, y, s); ctx.fillStyle = 'rgba(255,255,255,.12)'; ctx.fill();
    if (on) { ctx.save(); if (f < 1) { ctx.beginPath(); ctx.rect(x - s, y - s, s, s * 3); ctx.clip(); } heartPath(ctx, x, y, s); ctx.fillStyle = low ? '#ffffff' : '#ff3355'; ctx.fill(); ctx.restore(); }
    heartPath(ctx, x, y, s); ctx.lineWidth = 1.4; ctx.strokeStyle = on ? '#ffd6de' : 'rgba(255,255,255,.4)'; ctx.stroke();""")
# the HEARTS pill
rep("""    let h = ''; for (let i = 0; i < Math.max(S.maxHp, hpNow); i++) h += `<i class="hrt${i < hpNow ? '' : ' off'}"></i>`;""",
    """    let h = ''; for (let i = 0; i < Math.max(S.maxHp, Math.ceil(hpNow)); i++) h += `<i class="hrt${hpNow - i >= 1 ? '' : hpNow - i > 0 ? ' half' : ' off'}"></i>`;""")
rep("pill.classList.toggle('low', hpNow === 1);", "pill.classList.toggle('low', hpNow <= 1);")
rep(".pill.hearts.low {", ".hrt.half { position: relative; } .hrt.half::after { content: ''; position: absolute; inset: 0; background: inherit; background-image: var(--hrtOff); clip-path: inset(0 0 0 50%); }\n.pill.hearts.low {")
# the empty heart's picture, as a variable the half heart can use
i = out.index('.hrt.off { background-image: ')
j = out.index(';', out.index('")', i))
off_img = out[i + len('.hrt.off { background-image: '):j]
rep("#hp { display: flex;", f":root {{ --hrtOff: {off_img}; }}\n#hp {{ display: flex;")

# ---------- 3 or 6 lives ----------
rep("""        <div class="row2"><button class="cta alt" id="pickBtn">Hero &amp; class</button><button class="cta alt" id="howBtn">How to play</button></div>""",
    """        <div class="row2 row3"><button class="cta alt" id="pickBtn">Hero &amp; class</button><button class="cta alt" id="howBtn">How to play</button><button class="cta alt" id="livesBtn">Lives: 3</button></div>""")
rep(".row2 { display: grid; grid-template-columns: 1fr 1fr;", ".row2.row3 { grid-template-columns: 1fr 1fr 1fr; }\n.row2 { display: grid; grid-template-columns: 1fr 1fr;")
rep("S = { mult: 1, score: 0, stage: 1, rounds: 0, lives: 3,", "S = { mult: 1, score: 0, stage: 1, rounds: 0, lives: livesOpt(),")
rep("if (k === 'heart' && S.maxHp >= 6) k = S.lives < 5 ? 'life' : 'cash';", "if (k === 'heart' && S.maxHp >= 6) k = S.lives < Math.max(5, livesOpt()) ? 'life' : 'cash';")
rep("$('howBtn').onclick = () => screen('scrHow');",
    """$('howBtn').onclick = () => screen('scrHow');
// lives for a new run: 3 (normal) or 6 (easy). Online, the host's choice counts
function livesOpt() { return saved('cx-lives') === 6 ? 6 : 3; }
function livesLabel() { $('livesBtn').textContent = `Lives: ${livesOpt()}`; }
$('livesBtn').onclick = () => { saved('cx-lives', livesOpt() === 6 ? 3 : 6); livesLabel(); };
livesLabel();""")

# ---------- the AI's eye shoots at the heroes ----------
# every 6 to 11 seconds (sooner at high multipliers) it locks onto one hero for 0.9s, then fires a laser bolt from the sky.
# The bolts fly through ledges (the floor stops them) and cost half a heart like any shot. Not in the boss fight or the build phase.
rep("    if (running) updateEnemies(dt);\n",
    "    if (running) updateEnemies(dt);\n    if (running) eyeAttack(dt);\n")
rep("function updateEnemies(dt) {",
    """const EYE_LOCK = 0.9;
function eyeAttack(dt) {
  if (!L || L.mode === 'boss' || L.powers.rate || (L.mode === 'td' && L.phase === 'build')) { if (L) L.eyeAtk = null; return; }
  if (L.eyeNext == null) L.eyeNext = 7;
  const a = L.eyeAtk;
  if (!a) {
    L.eyeNext -= dt; if (L.eyeNext > 0) return;
    const live = players.filter(pl => pl.body && !(pl.body.down > 0)); if (!live.length) return;
    const pl = live[Math.floor(Math.random() * live.length)];
    L.eyeAtk = { id: pl.id, t: EYE_LOCK }; EYE.angry = Math.max(EYE.angry || 0, EYE_LOCK + 0.3);
    return;
  }
  const pl = players.find(q => q.id === a.id), b = pl && pl.body;
  if (!b || b.down > 0) { L.eyeAtk = null; L.eyeNext = 2; return; }
  a.x = b.x + b.w / 2; a.y = b.y + b.h / 2; a.t -= dt;
  if (a.t > 0) return;
  // from where that hero sees the eye: up and to the right of them
  const vw = view.w || 900, cam = Math.max(0, Math.min(a.x - vw * (L.mode === 'td' ? 0.5 : 0.35), L.end - vw));
  const ox = cam + vw * (L.mode === 'td' ? 0.8 : 0.64), oy = Math.min(a.y - 260, GROUND - 330), an = Math.atan2(a.y - oy, a.x - ox), v = 560 + S.mult * 12;
  const spread = S.mult >= 5 ? [-0.09, 0, 0.09] : [0];
  for (const s2 of spread) L.ebullets.push({ id: ++eShotSeq, x: ox - 6, y: oy - 6, w: 12, h: 12, vx: Math.cos(an + s2) * v, vy: Math.sin(an + s2) * v, life: 2.6, laser: 1, eye: 1 });
  L.eyeAtk = null; L.eyeNext = Math.max(3.5, rnd(6, 11) - S.mult * 0.45);
}
// the lock-on: a red ring on the hero and INCOMING! over them, for everyone to see
function drawEyeLock() {
  const a = L.eyeAtk; if (!a || a.x == null) return;
  const k = 1 - Math.max(0, a.t) / EYE_LOCK, fl = 0.55 + 0.45 * Math.sin(clock * 30), r = 46 - 22 * k;
  ctx.save(); ctx.translate(a.x, a.y); ctx.rotate(clock * 5); ctx.strokeStyle = `rgba(255,42,74,${0.95 * fl})`; ctx.lineWidth = 3.5;
  for (let i = 0; i < 4; i++) { ctx.beginPath(); ctx.arc(0, 0, r, i * Math.PI / 2 + 0.3, i * Math.PI / 2 + 1.25); ctx.stroke(); }
  ctx.restore();
  ctx.font = '700 15px Fredoka, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  const tw = ctx.measureText('INCOMING!').width + 16, ty = a.y - 78;
  ctx.fillStyle = `rgba(255,42,74,${0.75 + 0.25 * fl})`; rrect(a.x - tw / 2, ty - 11, tw, 22, 8); ctx.fill();
  ctx.fillStyle = '#ffffff'; ctx.fillText('INCOMING!', a.x, ty + 1);
}
function updateEnemies(dt) {""")
# the eye's bolts come down from the sky through the ledges; the floor stops them
rep("    if (L.plats.some(p => hit(b, p))) b.life = 0;\n    for (const pl of players) { use(pl); if (b.life <= 0) break;",
    "    if (b.eye ? b.y > GROUND : L.plats.some(p => hit(b, p))) b.life = 0;\n    for (const pl of players) { use(pl); if (b.life <= 0) break;")
rep("  drawDislikes();\n", "  drawDislikes();\n  drawEyeLock();\n")
rep("hurtPlayer(b, b.boss ? 'boss' : 'bullet');", "hurtPlayer(b, b.boss ? 'boss' : b.eye ? 'eye' : 'bullet');", 2)

# ---------- minimap and friends off screen ----------
# a strip at the bottom (between the joystick and the buttons on phones): the way to the flag (or the beacon stage's width),
# the chaos wave in red, you in gold and each friend in their own colour; a friend who is down is grey.
# A friend off screen gets an arrow at the edge with their name and how far they are.
rep("  drawWind(w, h);\n  if (shake > 0) { ctx.fillStyle = alpha(COL.chaos, shake * 0.35); ctx.fillRect(0, 0, w, h); }\n}",
    "  drawWind(w, h);\n  if (shake > 0) { ctx.fillStyle = alpha(COL.chaos, shake * 0.35); ctx.fillRect(0, 0, w, h); }\n  drawFriendArrows(w, h, camX);\n  drawMinimap(w, h);\n}\n"
    """const SQUAD_COL = ['#38e0c8', '#9c7bff', '#ff8a3d', '#5fb8ff'];
const squadCol = pl => pl === me ? COL.gold : SQUAD_COL[Math.max(0, players.filter(q => q !== me).indexOf(pl)) % SQUAD_COL.length];
function drawMinimap(w, h) {
  if (!L || L.mode === 'boss' || !L.end) return;
  const left = touchUI ? view.gapL / view.scale : 0, right = touchUI ? view.gapR / view.scale : w;
  const mw = Math.min(320, Math.max(120, right - left - 40)), mx = (left + right) / 2 - mw / 2, my = touchUI ? h - view.bottom * 0.45 : h - 22, end = L.mode === 'run' && L.flag ? L.flag.x : L.end;
  if (!(mw > 0) || !(end > 0)) return;
  const at = x => mx + 14 + Math.max(0, Math.min(1, x / end)) * (mw - 28);
  ctx.save();
  ctx.fillStyle = 'rgba(11,6,20,.72)'; rrect(mx, my - 13, mw, 26, 13); ctx.fill();
  ctx.strokeStyle = 'rgba(255,255,255,.16)'; ctx.lineWidth = 1.5; ctx.stroke();
  ctx.fillStyle = 'rgba(255,255,255,.18)'; rrect(mx + 14, my - 2, mw - 28, 4, 2); ctx.fill();
  if (me && me.body) { ctx.fillStyle = 'rgba(255,255,255,.45)'; rrect(mx + 14, my - 2, at(me.body.x) - mx - 14, 4, 2); ctx.fill(); }
  if (L.mode === 'td' && L.tower) { ctx.fillStyle = COL.gold; ctx.fillRect(at(L.tower.x + L.tower.w / 2) - 3, my - 9, 6, 12); }
  else { const fx = at(end); ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(fx, my + 7); ctx.lineTo(fx, my - 9); ctx.stroke(); ctx.fillStyle = COL.gold; ctx.beginPath(); ctx.moveTo(fx, my - 9); ctx.lineTo(fx + 9, my - 6); ctx.lineTo(fx, my - 3); ctx.fill(); }
  if (L.chase) { ctx.fillStyle = COL.chaos; rrect(at(L.chase.x) - 3, my - 9, 6, 18, 3); ctx.fill(); }
  ctx.font = '700 9px Fredoka, sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  for (const pl of players.filter(q => q !== me).concat(me ? [me] : [])) {
    const b = pl.body; if (!b) continue;
    const x = at(b.x + b.w / 2), r = pl === me ? 7 : 6, dn = b.down > 0;
    ctx.beginPath(); ctx.arc(x, my, r, 0, Math.PI * 2); ctx.fillStyle = dn ? '#777777' : squadCol(pl); ctx.fill();
    ctx.lineWidth = 2; ctx.strokeStyle = '#ffffff'; ctx.stroke();
    if (pl !== me && pl.name) { ctx.fillStyle = '#120818'; ctx.fillText(pl.name[0].toUpperCase(), x, my + 0.5); }
  }
  ctx.restore();
}
function drawFriendArrows(w, h, camX) {
  if (!L || players.length < 2 || !me || !me.body) return;
  let row = 0;
  for (const pl of players) {
    const b = pl.body; if (pl === me || !b || b.down > 0) continue; // downed friends have their own green HELP arrow
    const sx = b.x + b.w / 2 - camX; if (sx > 0 && sx < w) continue;
    const d = sx < 0 ? -1 : 1, ex = d < 0 ? 16 : w - 16, ey = h * 0.5 + row++ * 30, col = squadCol(pl);
    const m = Math.round(Math.abs(b.x - me.body.x) / 40), txt = `${pl.name} · ${m}m`;
    ctx.save(); ctx.font = '700 12px Fredoka, sans-serif'; ctx.textBaseline = 'middle'; ctx.textAlign = d < 0 ? 'left' : 'right';
    const tw = ctx.measureText(txt).width + 30, bx = d < 0 ? ex - 6 : ex - tw + 6;
    ctx.fillStyle = 'rgba(11,6,20,.75)'; rrect(bx, ey - 12, tw, 24, 10); ctx.fill(); ctx.strokeStyle = col; ctx.lineWidth = 2; ctx.stroke();
    ctx.fillStyle = col; ctx.beginPath(); ctx.moveTo(ex + d * 2, ey); ctx.lineTo(ex - d * 8, ey - 7); ctx.lineTo(ex - d * 8, ey + 7); ctx.fill();
    ctx.fillStyle = '#ffffff'; ctx.fillText(txt, ex - d * 14, ey + 0.5);
    ctx.restore();
  }
}""")

if out == src:
    sys.exit('patch11: nothing changed')
open(path, 'w', encoding='utf-8').write(out)
print('patch11: applied')
