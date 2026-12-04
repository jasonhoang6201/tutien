import { CHAMPIONS, DI_HOA, ELEMENTS, comboKey, type FxEvent, type InputEvent, type Snapshot, type PlayerSnap } from '@tutien/shared';
import type { Settings } from '../config';

const $ = (id: string) => document.getElementById(id)!;

/** HUD bằng DOM, cập nhật 10 lần/giây (thanh máu mỗi khung). */
export class Hud {
  private acc = 0;
  private skillKey = '';
  constructor(private settings: Settings, private send: (ev: InputEvent) => void, online: boolean, private onSettings: () => void) {
    $('btnTree').onclick = () => this.toggle('tree');
    $('btnSettings').onclick = () => this.toggle('settings');
    $('btnDebug').onclick = () => { $('debug').hidden = !$('debug').hidden; };
    if (online) $('btnDebug').hidden = true;
    document.querySelectorAll<HTMLElement>('[data-close]').forEach(b => { b.onclick = () => { $(b.dataset.close!).hidden = true; }; });
    $('debug').addEventListener('click', (e) => { const b = (e.target as HTMLElement).closest('button'); if (b?.dataset.dbg) { this.send({ t: 'debug', cmd: b.dataset.dbg as never }); b.blur(); } });
    this.bindSettings();
  }

  isModalOpen() { return !$('settings').hidden || !$('tree').hidden; }
  toggle(id: 'tree' | 'settings') { const m = $(id); m.hidden = !m.hidden; if (!m.hidden) (m.querySelector('button') as HTMLButtonElement | null)?.focus(); }
  closeAll() { $('tree').hidden = true; $('settings').hidden = true; }

  private keys() { return this.settings.preset === 'mouse' ? { Q: 'Q', W: 'W', E: 'E', R: 'R' } : { Q: 'J', W: 'K', E: 'L', R: ';' }; }
  private comboHtml(c: string) { const K = this.keys(); return [...c].map(ch => `<span class="${ch.toLowerCase()}">${K[ch as 'Q']}</span>`).join(''); }

  toast(msg: string, cls = '', ms = 1600) {
    const box = $('toasts'), d = document.createElement('div'); d.className = 'toast ' + cls; d.textContent = msg; box.appendChild(d);
    requestAnimationFrame(() => d.classList.add('on')); setTimeout(() => { d.classList.remove('on'); setTimeout(() => d.remove(), 300); }, ms);
    while (box.children.length > 4) box.firstChild!.remove();
  }
  onFx(e: FxEvent, me: PlayerSnap | undefined) {
    if (e.t === 'notice' && e.pid === me?.id) this.toast(e.text, 'small', 1800);
    else if (e.t === 'wave') this.toast(e.n <= 3 ? `Đợt ${e.n} · quái dễ` : `Đợt ${e.n}`, '', 1800);
    else if (e.t === 'realmUp' && e.pid === me?.id) this.toast('Tấn thăng · ' + CHAMPIONS[me.champ]!.realms[e.realm]!.name, 'big', 2600);
  }

  update(s: Snapshot, me: PlayerSnap | undefined, dt: number) {
    const bar = (id: string, v: number) => { $(id).style.transform = `scaleX(${Math.max(0, Math.min(1, v))})`; };
    bar('nexusBar', s.nexus.hp / s.nexus.max);
    if (me) { bar('hpBar', me.hp / me.maxHp); bar('stBar', me.st / me.maxSt); bar('qiBar', me.qi / me.maxQi); bar('xpBar', me.level >= 30 ? 1 : me.xp / me.xpNeed); }
    const cb = $('castBar'), act = me?.casting ?? me?.weak;
    if (me && act) { cb.style.display = 'block'; cb.classList.toggle('weak', !!me.weak); $('castLabel').textContent = me.casting ? 'Niệm · ' + this.skillName(me, me.casting.combo) : me.weak!.label; $('castFill').style.transform = `scaleX(${act.t / act.total})`; }
    else cb.style.display = 'none';
    this.acc -= dt; if (this.acc > 0) return; this.acc = 0.1;

    $('nexusNum').textContent = `${s.nexus.hp} / ${s.nexus.max}`;
    if (s.wave.state === 'break') { $('waveTitle').textContent = s.wave.n ? `Đợt ${s.wave.n} xong` : 'Chuẩn bị'; $('waveSub').textContent = `Đợt ${s.wave.n + 1} bắt đầu sau ${Math.ceil(s.wave.timer)} giây`; }
    else { $('waveTitle').textContent = `Đợt ${s.wave.n}`; $('waveSub').textContent = `Còn ${s.wave.remaining} quái` + (s.wave.n <= 3 ? ' · quái dễ' : ''); }
    $('gameover').hidden = !s.gameOver; if (s.gameOver) $('goText').textContent = `Giữ được tới đợt ${s.wave.n}.`;
    if (!me) return;
    const champ = CHAMPIONS[me.champ]!;
    $('realmName').textContent = champ.realms[me.realm]!.name; $('lvText').textContent = `Cấp ${me.level} / 30`;
    $('ptsText').textContent = me.points > 0 ? `${me.points} điểm công pháp (T)` : '';
    $('qiLabel').textContent = champ.qiName;
    $('hpNum').textContent = `${me.hp} / ${me.maxHp}`; $('stNum').textContent = `${me.st} / ${me.maxSt}`; $('qiNum').textContent = `${me.qi} / ${me.maxQi}`;
    $('xpWrap').classList.toggle('cap', me.atCap); $('xpText').textContent = me.level >= 30 ? 'Viên mãn' : me.atCap ? 'Bình cảnh · nhấn B' : `${me.xp} / ${me.xpNeed}`;
    const K = this.keys(), orbEls = $('orbs').children;
    for (let i = 0; i < 3; i++) { const o = me.orbs[i], el = orbEls[i] as HTMLElement; el.className = 'orb' + (o ? ' ' + champ.orbs[o].element : ''); el.textContent = o ? K[o] : ''; }
    const cn = $('comboName');
    if (me.lockT > 0) { cn.className = 'bad'; cn.textContent = `Khí loạn ${me.lockT.toFixed(1)} giây`; }
    else if (me.orbs.length < 3) { cn.className = 'mute'; cn.textContent = 'Chọn 3 nguyên tố'; }
    else { const k = comboKey(me.orbs); if (me.skills[k]?.unlocked) { cn.className = 'ok'; cn.innerHTML = `<span class="t">${this.skillName(me, k)}</span><br>${K.R} để thi triển`; } else { cn.className = 'bad'; cn.textContent = `${this.skillName(me, k)}: chưa lĩnh ngộ, thi triển sẽ Khí loạn`; } }
    const unlocked = champ.skills.filter(sk => me.skills[sk.combo]?.unlocked).map(sk => sk.combo);
    const key = unlocked.join(',') + this.settings.preset;
    if (key !== this.skillKey) { this.skillKey = key; $('skillRow').innerHTML = unlocked.map(c => `<div class="sk" data-k="${c}" title="${this.skillName(me, c)}"><div class="cb">${this.comboHtml(c)}</div><div class="cdv"></div><div class="cdt"></div></div>`).join('') || '<span class="mute">Chưa lĩnh ngộ skill nào</span>'; }
    const ck = me.orbs.length === 3 ? comboKey(me.orbs) : '';
    for (const d of Array.from($('skillRow').children) as HTMLElement[]) { const k = d.dataset.k; if (!k) continue; const def = champ.skills.find(x => x.combo === k)!, cd = me.cds[k] ?? 0; d.style.setProperty('--cd', String(cd / def.cooldown)); d.querySelector('.cdt')!.textContent = cd > 0 ? String(Math.ceil(cd)) : ''; d.classList.toggle('match', k === ck); }
    $('slots').innerHTML = [0, 1, 2, 3].map(i => { const it = me.inventory[i], d = it ? DI_HOA[it] : null; return d ? `<button class="slot" data-slot="${i}" title="Luyện hóa ${d.name}"><span class="k">${i + 1}</span><span class="fl" style="background:${d.color}"></span>${d.short}</button>` : `<div class="slot empty"><span class="k">${i + 1}</span></div>`; }).join('');
    $('slots').querySelectorAll<HTMLButtonElement>('button').forEach(b => { b.onclick = () => this.send({ t: 'useItem', slot: +b.dataset.slot! }); });
    if (!$('tree').hidden) this.renderTree(me);
    $('helpKeys').innerHTML = this.helpHtml();
  }

  private skillName(me: PlayerSnap, combo: string) { return CHAMPIONS[me.champ]!.skills.find(s => s.combo === combo)?.name ?? combo; }

  private renderTree(me: PlayerSnap) {
    const champ = CHAMPIONS[me.champ]!;
    $('treeTitle').textContent = 'Công pháp ' + champ.name;
    $('treeSub').textContent = `Cảnh giới ${champ.realms[me.realm]!.name} · còn ${me.points} điểm. Mỗi cấp được 1 điểm.`;
    const html = champ.skills.map(sk => {
      const st = me.skills[sk.combo]!, can = me.realm >= sk.minRealm, cost = [...sk.combo].reduce((a, ch) => ({ s: a.s + champ.orbs[ch as 'Q'].cost.stamina, q: a.q + champ.orbs[ch as 'Q'].cost.qi }), { s: 0, q: 0 });
      const btn = !st.unlocked ? `<button data-learn="${sk.combo}" ${!can || me.points < 1 ? 'disabled' : ''}>Lĩnh ngộ (1 điểm)</button>` : `<button data-learn="${sk.combo}" ${st.rank >= 3 || me.points < 1 ? 'disabled' : ''}>${st.rank >= 3 ? 'Đã tối đa' : 'Tăng bậc (1 điểm)'}</button>`;
      return `<div class="trow ${st.unlocked ? '' : 'locked'}"><div class="cb">${this.comboHtml(sk.combo)}</div><div><div class="nm">${sk.name}</div><div class="ds">${sk.desc}</div>
        <div class="ds">Hệ ${ELEMENTS[sk.element].name} · ${cost.s} thể lực · ${cost.q} ${champ.qiName.toLowerCase()} · hồi ${sk.cooldown} giây${sk.castTime ? ' · niệm ' + sk.castTime + ' giây' : ''}</div>
        ${st.unlocked ? `<div class="rk">Bậc ${st.rank}/3</div>` : `<div class="rk" style="color:${can ? 'var(--xp)' : '#d98b7d'}">Mở từ ${champ.realms[sk.minRealm]!.name}</div>`}</div>${btn}</div>`;
    }).join('');
    if ($('treeList').dataset.html !== html) { $('treeList').innerHTML = html; $('treeList').dataset.html = html; $('treeList').querySelectorAll<HTMLButtonElement>('[data-learn]').forEach(b => { b.onclick = () => this.send({ t: 'learn', combo: b.dataset.learn! }); }); }
  }

  private helpHtml() {
    const K = this.keys(), m = this.settings.preset === 'mouse';
    return `<div class="hrow"><span>Di chuyển</span><b>${m ? 'Chuột phải' : 'W A S D'}</b></div>
      <div class="hrow"><span>Hỏa / Lôi / Thể</span><b>${K.Q} ${K.W} ${K.E}</b></div>
      <div class="hrow"><span>Thi triển</span><b>${m ? 'R' : '; hoặc Space'}</b></div>
      <div class="hrow"><span>Tấn thăng khi bình cảnh</span><b>B</b></div>
      <div class="hrow"><span>Luyện hóa dị hỏa</span><b>1 đến 4</b></div>`;
  }

  private bindSettings() {
    const f = $('settings');
    const sync = () => {
      f.querySelectorAll<HTMLInputElement>('input[type=radio]').forEach(i => { i.checked = String(this.settings[i.name as keyof Settings]) === i.value; });
      f.querySelectorAll<HTMLInputElement>('input[type=checkbox]').forEach(i => { i.checked = !!this.settings[i.name as keyof Settings]; });
    };
    sync();
    f.addEventListener('input', (e) => {
      const i = e.target as HTMLInputElement; if (!i.name) return;
      (this.settings as unknown as Record<string, unknown>)[i.name] = i.type === 'checkbox' ? i.checked : i.value;
      this.skillKey = ''; this.onSettings();
    });
  }
}
