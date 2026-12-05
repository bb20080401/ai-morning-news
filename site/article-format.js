/* Shared by the app and release checks. No dependency on Markdown blank lines. */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  else root.ArticleFormat = api;
})(globalThis, function () {
  const overviewLabels = new Set(['記事概要', '何が起きたか', '概要', '要約']);
  const legacyLabels = new Set([...overviewLabels, '背景', '背景・構造', '背景と仕組み', 'しくみ', 'なぜ重要か', '実務ではどう読むか', '実務への影響', '読み方と限界', '出典']);
  const escapeHTML = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  function headingOf(line) {
    const text = String(line).trim();
    const match = text.match(/^#{1,6}\s*(.+?)\s*#*$/) || text.match(/^\*\*(.+?)\*\*$/);
    return match ? match[1].trim() : (legacyLabels.has(text) ? text : null);
  }
  function compactSource(line) {
    const text = String(line).trim().replace(/^出典\s*[:：]\s*/, '');
    if (!text || headingOf(text) === '出典') return '';
    if (/\[[^\]]+\]\(https:\/\//.test(text)) return text;
    const match = text.match(/^(.*?)\s+(https:\/\/\S+)$/);
    if (!match) return text;
    const label = match[1].replace(/（(\d{4})年(\d{1,2})月(\d{1,2})日）/g, (_, y, m, d) => `（${y}/${m.padStart(2,'0')}/${d.padStart(2,'0')}）`);
    return `[${label || '公式発表'}](${match[2]})`;
  }
  function splitOverview(markdown, fallback = '', title = '') {
    const sections = [];
    let section = {kind: 'preamble', heading: '', lines: []};
    let seenOverview=false;
    const flush = () => { if (section.heading || section.lines.some(line => line.trim())) sections.push(section); };
    for (const line of String(markdown || '').replace(/\r\n?/g,'\n').split('\n')) {
      const heading = headingOf(line);
      if ((heading || line.trim()) === String(title).trim() && !sections.length && !section.lines.some(s => s.trim())) continue;
      if (/^出典\s*[:：]/.test(line.trim())) {
        flush(); section = {kind:'sources', heading:'出典', lines:[compactSource(line)]}; continue;
      }
      if (heading) {
        flush();
        const isOverview=overviewLabels.has(heading)&&!seenOverview;
        if(isOverview)seenOverview=true;
        section = {kind: heading === '出典' ? 'sources' : isOverview ? 'overview' : 'details', heading, lines:[]};
      } else section.lines.push(line);
    }
    flush();
    const body = section => section.lines.join('\n').trim();
    const sourceLines = sections.filter(s=>s.kind==='sources').flatMap(s=>s.lines.map(compactSource)).filter(Boolean);
    const sources = sourceLines.length ? '**出典**\n' + [...new Set(sourceLines)].join('\n') : '';
    const overviewSections = sections.filter(s=>s.kind==='overview');
    let overview = overviewSections.map(body).filter(Boolean).join('\n\n');
    const detailed = sections.filter(s=>s.kind!=='overview' && s.kind!=='sources');
    if (!overview) {
      overview = String(fallback || '').trim();
      if (!overview && detailed[0]?.kind === 'preamble') {
        const paragraphs = body(detailed[0]).split(/\n\s*\n/);
        overview = paragraphs.shift() || '';
        detailed[0].lines = paragraphs.join('\n\n').split('\n');
      }
    }
    const details = detailed.map(s => [s.heading ? `**${s.heading}**` : '', body(s)].filter(Boolean).join('\n')).filter(Boolean).join('\n\n');
    return {overview, details, sources};
  }
  function inline(text) {
    return escapeHTML(text)
      .replace(/\[(.+?)\]\((https:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>')
      .replace(/\*\*(.+?)\*\*/g,'<strong>$1</strong>');
  }
  function tableCells(line) {
    return String(line).trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map(cell => cell.trim());
  }
  function isTableDivider(line) {
    const cells = tableCells(line);
    return cells.length > 1 && cells.every(cell => /^:?-{3,}:?$/.test(cell));
  }
  function isTableRow(line, columns) {
    const text = String(line).trim();
    return text.startsWith('|') && text.endsWith('|') && tableCells(text).length === columns;
  }
  function renderMarkdown(markdown) {
    const output = []; let paragraph = [];
    const flush = () => {
      if (!paragraph.length) return;
      if (paragraph.every(line=>line.startsWith('- '))) output.push('<ul>'+paragraph.map(line=>`<li>${inline(line.slice(2))}</li>`).join('')+'</ul>');
      else output.push('<p>'+paragraph.map(inline).join('<br>')+'</p>');
      paragraph=[];
    };
    const lines = String(markdown || '').replace(/\r\n?/g,'\n').split('\n');
    for (let i = 0; i < lines.length; i++) {
      const raw = lines[i];
      const line=raw.trim(), heading=headingOf(line);
      if (heading) { flush(); output.push(`<h3>${escapeHTML(heading)}</h3>`); }
      else if (isTableRow(line, tableCells(line).length) && i + 1 < lines.length && isTableDivider(lines[i + 1])) {
        flush();
        const headers = tableCells(line);
        i += 1;
        const rows = [];
        while (i + 1 < lines.length && isTableRow(lines[i + 1], headers.length)) {
          i += 1;
          const cells = tableCells(lines[i]);
          rows.push(`<tr>${headers.map((_, index) => index === 0 ? `<th scope="row">${inline(cells[index])}</th>` : `<td>${inline(cells[index])}</td>`).join('')}</tr>`);
        }
        output.push(`<div class="article-table-wrap" role="region" tabindex="0" aria-label="記事内の比較表"><table aria-label="比較表"><thead><tr>${headers.map(cell => `<th scope="col">${inline(cell)}</th>`).join('')}</tr></thead><tbody>${rows.join('')}</tbody></table></div>`);
      }
      else if (!line) flush();
      else paragraph.push(line);
    }
    flush(); return output.join('');
  }
  function formatOverview(text) {
    return String(text||'').split(/\n+/).flatMap(line=>(line.match(/[^。！？]+[。！？][」』）】]*|[^。！？]+$/gu)||[line]).map(s=>s.trim()).filter(Boolean)).join('\n');
  }
  function chooseInitialFeed(cached, bundled) {
    return cached && Array.isArray(cached.articles) && String(cached.issueDate||'') > String(bundled.issueDate||'') ? cached : bundled;
  }
  return {splitOverview, renderMarkdown, formatOverview, chooseInitialFeed};
});
