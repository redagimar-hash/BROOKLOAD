(() => {
'use strict';
const $ = s => document.querySelector(s);
const L = {
 ar:{title:'لوحة الإدارة',pw:'كلمة السر',login:'دخول',wrong:'كلمة السر غالطة',disabled:'اللوحة موقوفة: حط ADMIN_PASSWORD فـ config.py وعاود run.bat',busy:'بزاف د المحاولات، تسنى شوية',
  logout:'خروج',site:'الموقع',overview:'نظرة عامة',ads:'الإعلانات',settings:'إعدادات الموقع',platforms:'المنصات',errors:'الأخطاء',activity:'النشاط',messages:'الرسائل',
  total:'التحميلات الناجحة',failed:'التحميلات الفاشلة',today:'اليوم',month:'هاد الشهر',visits:'الزيارات',vtoday:'زيارات اليوم',data:'حجم التحميلات',active:'تحميلات جارية',
  daily:'التحميلات اليومية (14 يوم)',monthly:'التحميلات الشهرية',ok:'ناجحة',bad:'فاشلة',rate:'نسبة النجاح',
  ads_on:'تفعيل الإعلانات',ad_left:'إعلان اليسار/اليمين الأول (160×600)',ad_right:'الإعلان الثاني (160×600)',ad_middle:'إعلان الوسط (728×90)',ad_bottom:'إعلان الأسفل (728×90)',ad_help:'لصق كود الإعلان من شركة الإعلانات. فارغ = مربع بنقط.',
  save:'حفظ',saved:'تم الحفظ ✔',site_name:'اسم الموقع',tiktok1:'تيك توك 1',tiktok2:'تيك توك 2',instagram:'إنستغرام',contact_email:'إيميل الاتصال',max_minutes:'أقصى مدة للفيديو (دقائق)',rate_limit:'عدد التحميلات لكل IP (كل 10 دقائق)',
  plat_help:'شغل أو وقف المنصات. المنصة الموقوفة كتختفي من الموقع وما كتقبلش الروابط.',no_errors:'ما كاين حتى خطأ 🎉',time:'الوقت',plat:'المنصة',fmt:'الصيغة',qual:'الجودة',code:'الكود',detail:'التفاصيل',byc:'الأخطاء حسب النوع',
  byp:'حسب المنصة',byf:'حسب الصيغة',byq:'حسب الجودة',hours:'حسب الساعة',nomsg:'ما كاين حتى رسالة',del:'حذف',name:'الاسم',email:'الإيميل',msg:'الرسالة',privacy:'كل الأرقام مجهولة الهوية: ما كنخزنو لا IP لا معلومات شخصية.'},
 en:{title:'Admin panel',pw:'Password',login:'Sign in',wrong:'Wrong password',disabled:'Panel disabled: set ADMIN_PASSWORD in config.py and restart run.bat',busy:'Too many attempts, wait a moment',
  logout:'Log out',site:'Website',overview:'Overview',ads:'Advertising',settings:'Website settings',platforms:'Platforms',errors:'Errors',activity:'Activity',messages:'Messages',
  total:'Successful downloads',failed:'Failed downloads',today:'Today',month:'This month',visits:'Visits',vtoday:'Visits today',data:'Data downloaded',active:'Active downloads',
  daily:'Daily downloads (14 days)',monthly:'Monthly downloads',ok:'success',bad:'failed',rate:'Success rate',
  ads_on:'Enable ads',ad_left:'Left ad (160×600)',ad_right:'Right ad (160×600)',ad_middle:'Middle ad (728×90)',ad_bottom:'Bottom ad (728×90)',ad_help:'Paste the ad code from your ad network. Empty = dashed placeholder.',
  save:'Save',saved:'Saved ✔',site_name:'Site name',tiktok1:'TikTok 1',tiktok2:'TikTok 2',instagram:'Instagram',contact_email:'Contact email',max_minutes:'Max video length (minutes)',rate_limit:'Downloads per IP (per 10 min)',
  plat_help:'Switch platforms on or off. A disabled platform disappears from the site and its links are refused.',no_errors:'No errors 🎉',time:'Time',plat:'Platform',fmt:'Format',qual:'Quality',code:'Code',detail:'Details',byc:'Errors by type',
  byp:'By platform',byf:'By format',byq:'By quality',hours:'By hour',nomsg:'No messages',del:'Delete',name:'Name',email:'Email',msg:'Message',privacy:'All numbers are anonymous: no IP addresses or personal data are stored.'}
};
let lang = localStorage.getItem('brook_admin_lang') || 'ar', page = 'overview', S = {};
const t = k => L[lang][k] || k;
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const api = async (path, body) => {
  const o = body === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Requested-With': 'fetch' }, body: JSON.stringify(body) };
  const r = await fetch(path, o); const j = await r.json().catch(() => ({})); if (!r.ok) throw Object.assign(new Error(j.code || 'err'), { code: j.code, status: r.status }); return j;
};
const toast = m => { const e = $('#toast'); e.textContent = m; e.style.display = 'block'; setTimeout(() => e.style.display = 'none', 2200); };

function setLang(l) {
  lang = l; localStorage.setItem('brook_admin_lang', l); document.documentElement.lang = l; document.documentElement.dir = l === 'ar' ? 'rtl' : 'ltr';
  $('#lang').textContent = l === 'ar' ? 'EN' : 'AR'; $('#l_t').textContent = t('title'); $('#pw').placeholder = t('pw'); $('#lbtn').textContent = t('login');
  $('#logout').textContent = t('logout'); $('.top a').textContent = t('site');
  $('#nav').innerHTML = ['overview', 'ads', 'settings', 'platforms', 'errors', 'activity', 'messages'].map(k => `<button data-p="${k}" class="${k === page ? 'on' : ''}">${t(k)}</button>`).join('');
  if ($('#app').style.display === 'block') show(page);
}
$('#lang').onclick = () => setLang(lang === 'ar' ? 'en' : 'ar');
$('#nav').onclick = e => { const b = e.target.closest('button'); if (b) { page = b.dataset.p; setLang(lang); } };

/* ---- tiny SVG charts ---- */
function barChart(data) {   // [{label, ok, failed}]
  const W = 640, H = 170, pad = 24, mx = Math.max(1, ...data.map(d => d.ok + d.failed)), bw = (W - pad * 2) / data.length;
  return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto">` + data.map((d, i) => {
    const x = pad + i * bw + 4, w = bw - 8, h1 = (d.ok / mx) * (H - 50), h2 = (d.failed / mx) * (H - 50);
    return `<rect x="${x}" y="${H - 24 - h1}" width="${w}" height="${h1}" rx="3" fill="#a43cf0"/><rect x="${x}" y="${H - 24 - h1 - h2}" width="${w}" height="${h2}" rx="3" fill="#ff5b75"/>` +
      `<text x="${x + w / 2}" y="${H - 8}" font-size="9" fill="#9a9ab3" text-anchor="middle">${esc(d.label)}</text>` +
      (d.ok + d.failed ? `<text x="${x + w / 2}" y="${H - 28 - h1 - h2}" font-size="9" fill="#ececf4" text-anchor="middle">${d.ok + d.failed}</text>` : '');
  }).join('') + '</svg>';
}
const hbars = rows => { const m = Math.max(1, ...rows.map(r => r.n)); return rows.length ? rows.map(r => `<div class="hbar"><span>${esc(r.k)}</span><i style="width:${r.n / m * 60}%"></i><b>${r.n}</b></div>`).join('') : '—'; };
const fmtBytes = b => { if (!b) return '0'; const u = ['B', 'KB', 'MB', 'GB', 'TB']; let i = 0; while (b >= 1024 && i < 4) { b /= 1024; i++; } return b.toFixed(i ? 1 : 0) + ' ' + u[i]; };
const fmtDate = ts => new Date(ts * 1000).toLocaleString(lang === 'ar' ? 'ar-MA-u-nu-latn' : 'en-GB');

/* ---- pages ---- */
const pages = {
  async overview() {
    const o = await api('/admin/api/overview'), tot = o.total + o.failed;
    $('#main').innerHTML = `<h2>${t('overview')}</h2><div class="cards">
      <div class="c"><b>${o.total}</b><span>${t('total')}</span></div><div class="c"><b>${o.failed}</b><span>${t('failed')}</span></div>
      <div class="c"><b>${tot ? Math.round(o.total / tot * 100) : 0}%</b><span>${t('rate')}</span></div><div class="c"><b>${o.today}</b><span>${t('today')}</span></div>
      <div class="c"><b>${o.month}</b><span>${t('month')}</span></div><div class="c"><b>${o.visits}</b><span>${t('visits')}</span></div>
      <div class="c"><b>${o.visits_today}</b><span>${t('vtoday')}</span></div><div class="c"><b>${fmtBytes(o.bytes)}</b><span>${t('data')}</span></div><div class="c"><b>${o.active}</b><span>${t('active')}</span></div></div>
      <div class="panel"><h3>${t('daily')} <small style="color:#a43cf0">■ ${t('ok')}</small> <small style="color:#ff5b75">■ ${t('bad')}</small></h3>${barChart(o.daily.map(d => ({ label: d.day.slice(5), ok: d.ok, failed: d.failed })))}</div>
      <div class="panel"><h3>${t('monthly')}</h3>${barChart(o.monthly.map(d => ({ label: d.m, ok: d.ok, failed: d.failed })))}</div><p style="color:var(--m);font-size:12px">${t('privacy')}</p>`;
  },
  async ads() {
    S = await api('/admin/api/settings');
    const f = (k, lab) => `<label>${t(lab)}</label><textarea id="s_${k}">${esc(S[k])}</textarea>`;
    $('#main').innerHTML = `<h2>${t('ads')}</h2><div class="panel"><div class="tog"><input type="checkbox" id="s_ads_enabled" ${S.ads_enabled ? 'checked' : ''}><span>${t('ads_on')}</span></div><p style="color:var(--m);font-size:13px">${t('ad_help')}</p>
      ${f('ad_left', 'ad_left')}${f('ad_right', 'ad_right')}${f('ad_middle', 'ad_middle')}${f('ad_bottom', 'ad_bottom')}<br><button class="btn" id="save">${t('save')}</button></div>`;
    $('#save').onclick = async () => { await api('/admin/api/settings', { ads_enabled: $('#s_ads_enabled').checked, ad_left: $('#s_ad_left').value, ad_right: $('#s_ad_right').value, ad_middle: $('#s_ad_middle').value, ad_bottom: $('#s_ad_bottom').value }); toast(t('saved')); };
  },
  async settings() {
    S = await api('/admin/api/settings');
    const f = (k, type = 'text') => `<label>${t(k)}</label><input id="s_${k}" type="${type}" value="${esc(S[k])}" ${type === 'text' ? 'dir="ltr"' : ''}>`;
    $('#main').innerHTML = `<h2>${t('settings')}</h2><div class="panel">${f('site_name')}${f('tiktok1')}${f('tiktok2')}${f('instagram')}${f('contact_email')}${f('max_minutes', 'number')}${f('rate_limit', 'number')}<br><button class="btn" id="save">${t('save')}</button></div>`;
    $('#save').onclick = async () => { const b = {}; ['site_name', 'tiktok1', 'tiktok2', 'instagram', 'contact_email', 'max_minutes', 'rate_limit'].forEach(k => b[k] = $('#s_' + k).value); await api('/admin/api/settings', b); toast(t('saved')); };
  },
  async platforms() {
    S = await api('/admin/api/settings');
    $('#main').innerHTML = `<h2>${t('platforms')}</h2><div class="panel"><p style="color:var(--m);font-size:13px">${t('plat_help')}</p>` +
      Object.keys(S.platforms).map(k => `<div class="tog"><input type="checkbox" data-k="${k}" ${S.platforms[k] ? 'checked' : ''}><b>${esc(k.toUpperCase())}</b></div>`).join('') + `<br><button class="btn" id="save">${t('save')}</button></div>`;
    $('#save').onclick = async () => { const p = {}; document.querySelectorAll('[data-k]').forEach(c => p[c.dataset.k] = c.checked); await api('/admin/api/settings', { platforms: p }); toast(t('saved')); };
  },
  async errors() {
    const e = await api('/admin/api/errors');
    $('#main').innerHTML = `<h2>${t('errors')}</h2><div class="panel"><h3>${t('byc')}</h3>${hbars(e.by_code)}</div><div class="panel">` + (e.errors.length ?
      `<table><tr><th>${t('time')}</th><th>${t('plat')}</th><th>${t('fmt')}</th><th>${t('qual')}</th><th>${t('code')}</th><th>${t('detail')}</th></tr>` +
      e.errors.map(r => `<tr><td>${fmtDate(r.ts)}</td><td>${esc(r.platform)}</td><td>${esc(r.fmt)}</td><td>${esc(r.quality)}</td><td>${esc(r.err)}</td><td class="w">${esc(r.title)}<br><small style="color:var(--m)">${esc(r.detail)}</small></td></tr>`).join('') + '</table>' : t('no_errors')) + '</div>';
  },
  async activity() {
    const a = await api('/admin/api/activity'), hm = a.hours.map((n, h) => ({ label: String(h), ok: n, failed: 0 }));
    $('#main').innerHTML = `<h2>${t('activity')}</h2><div class="two"><div class="panel"><h3>${t('byp')}</h3>${hbars(a.platform)}</div><div class="panel"><h3>${t('byf')}</h3>${hbars(a.fmt)}</div></div>
      <div class="two"><div class="panel"><h3>${t('byq')}</h3>${hbars(a.quality)}</div><div class="panel"><h3>${t('hours')}</h3>${barChart(hm)}</div></div><p style="color:var(--m);font-size:12px">${t('privacy')}</p>`;
  },
  async messages() {
    const m = await api('/admin/api/messages');
    $('#main').innerHTML = `<h2>${t('messages')}</h2><div class="panel">` + (m.messages.length ? `<table><tr><th>${t('time')}</th><th>${t('name')}</th><th>${t('email')}</th><th>${t('msg')}</th><th></th></tr>` +
      m.messages.map(r => `<tr><td>${fmtDate(r.ts)}</td><td>${esc(r.name)}</td><td dir="ltr">${esc(r.email)}</td><td class="w">${esc(r.message)}</td><td><button class="btn2 danger" data-del="${r.id}">${t('del')}</button></td></tr>`).join('') + '</table>' : t('nomsg')) + '</div>';
    document.querySelectorAll('[data-del]').forEach(b => b.onclick = async () => { await api('/admin/api/messages/delete', { id: +b.dataset.del }); pages.messages(); });
  },
};
async function show(p) {
  try { await pages[p](); } catch (e) { if (e.code === 'auth') { $('#app').style.display = 'none'; $('#login').style.display = 'block'; } else $('#main').innerHTML = '<p>' + esc(e.message) + '</p>'; }
}
async function enter() { $('#login').style.display = 'none'; $('#app').style.display = 'block'; setLang(lang); }
async function login() {
  $('#lerr').textContent = '';
  try { await api('/admin/api/login', { password: $('#pw').value }); $('#pw').value = ''; enter(); }
  catch (e) { $('#lerr').textContent = t(e.code === 'disabled' ? 'disabled' : e.code === 'busy' ? 'busy' : 'wrong'); }
}
$('#lbtn').onclick = login; $('#pw').addEventListener('keydown', e => { if (e.key === 'Enter') login(); });
$('#logout').onclick = async () => { await api('/admin/api/logout', {}); location.reload(); };
setLang(lang);
api('/admin/api/me').then(m => { if (m.admin) enter(); else if (!m.enabled) $('#lerr').textContent = t('disabled'); }).catch(() => {});
})();
