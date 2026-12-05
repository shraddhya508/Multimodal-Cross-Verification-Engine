const form = document.getElementById('uploadForm');
const input = document.getElementById('mediaInput');
const dropzone = document.getElementById('dropzone');
const fileName = document.getElementById('fileName');
const button = document.getElementById('analyzeBtn');
const results = document.getElementById('results');

input.addEventListener('change', () => {
  fileName.textContent = input.files[0] ? input.files[0].name : 'No file selected';
});
['dragenter','dragover'].forEach(evt => dropzone.addEventListener(evt, e => {
  e.preventDefault(); dropzone.classList.add('drag');
}));
['dragleave','drop'].forEach(evt => dropzone.addEventListener(evt, e => {
  e.preventDefault(); dropzone.classList.remove('drag');
}));
dropzone.addEventListener('drop', e => {
  if (e.dataTransfer.files.length) {
    input.files = e.dataTransfer.files;
    fileName.textContent = input.files[0].name;
  }
});

form.addEventListener('submit', async e => {
  e.preventDefault();
  if (!input.files.length) { alert('Please select an image, video, or audio file.'); return; }
  const data = new FormData();
  data.append('media', input.files[0]);
  button.disabled = true;
  button.querySelector('span').textContent = 'Analyzing...';
  try {
    const response = await fetch('/api/analyze', {method:'POST', body:data});
    const report = await response.json();
    if (!response.ok) throw new Error(report.error || 'Analysis failed.');
    renderReport(report);
    results.hidden = false;
    results.scrollIntoView({behavior:'smooth', block:'start'});
  } catch (err) {
    alert(err.message);
  } finally {
    button.disabled = false;
    button.querySelector('span').textContent = 'Run verification';
  }
});

function renderReport(r) {
  document.getElementById('reportId').textContent = `REPORT / ${r.id}`;
  document.getElementById('overallStatus').textContent = r.overall_status;
  document.getElementById('summaryText').textContent = r.summary;
  document.querySelector('.score-ring span').textContent = r.overall_confidence == null ? 'N/A' : `${r.overall_confidence}%`;
  const info = document.getElementById('mediaInfo');
  info.innerHTML = '';
  Object.entries(r.media_info || {}).forEach(([key,value]) => {
    const tile = document.createElement('div');
    tile.className = 'info-tile';
    const label = document.createElement('small'); label.textContent = key.replaceAll('_',' ');
    const val = document.createElement('b'); val.textContent = value ?? 'N/A';
    tile.append(label,val); info.append(tile);
  });
  const checks = document.getElementById('checks');
  checks.innerHTML = '';
  (r.checks || []).forEach(c => {
    const row = document.createElement('div'); row.className = 'check-row';
    [c.name,c.status,c.detail].forEach((value,i) => {
      const el = document.createElement('div');
      el.className = i===0 ? 'check-name' : i===1 ? 'status' : 'check-detail';
      el.textContent = value; row.append(el);
    });
    checks.append(row);
  });
  document.getElementById('crossStatus').textContent = r.cross_verification?.status || 'Not available';
  document.getElementById('crossDetail').textContent = r.cross_verification?.detail || '';
  const list = document.getElementById('limitations'); list.innerHTML = '';
  (r.limitations || []).forEach(item => { const li=document.createElement('li'); li.textContent=item; list.append(li); });
  document.getElementById('downloadReport').href = r.report_url;
}
