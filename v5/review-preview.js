(() => {
  'use strict';
  const ISSUE = 'https://github.com/weiyu199173/landau-v5/issues/new';
  const release = document.querySelector('meta[name="landau-release"]')?.content;
  const code = typeof release === 'string' && /^[a-f0-9]{12}$/.test(release) ? release : '未识别';
  function issue(course) {
    const context = course || '全站';
    const url = new URL(ISSUE);
    url.searchParams.set('title','[V5 审核] '+context+'：');
    url.searchParams.set('body',[
      '范围：'+context,
      '预览构建：'+code,
      '问题分类（内容 / 交互 / 视觉 / 性能）：',
      '怎么操作才能看到：',
      '实际结果：',
      '预期结果：',
      '设备、浏览器与窗口尺寸（可选）：',
      '',
      '截图前请检查，不要附带私人笔记、学习记录或账号信息。'
    ].join('\n'));
    return url.href;
  }
  const home = document.getElementById('v5PreviewFeedback');
  if (home) {
    home.href = issue(null);
    const box = home.closest('.v5-previewNote');
    const paragraph = box?.querySelector('p');
    const bank = globalThis.LandauV5Authored;
    if (paragraph && bank) {
      const schools = Object.values(bank);
      const tasks = schools.reduce((sum, row) => sum + row.targets.length, 0);
      paragraph.textContent = '八卷教材可浏览；'+schools.length+'/178 节已配逐小节互动题（'+tasks+' 道）。整课制作与独立复核未完成。';
    }
  }
  const paper = document.getElementById('paper');
  if (!paper) return;
  function mount() {
    const key = /^#(L[0-7]-\d{2})(?:\/|$)/.exec(location.hash)?.[1];
    paper.querySelector('.v5-courseFeedback')?.remove();
    if (!key) return;
    const nav = document.createElement('div');
    nav.className = 'v5-courseFeedback';
    const note = document.createElement('span');
    note.textContent = '审核预览 · '+key;
    const link = document.createElement('a');
    link.href = issue(key);
    link.textContent = '反馈本课问题 ↗';
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    nav.append(note, link);
    const title = paper.querySelector('h2');
    if (title) title.after(nav);
    else paper.prepend(nav);
  }
  window.addEventListener('hashchange',mount);
  mount();
})();
