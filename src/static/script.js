document.addEventListener('DOMContentLoaded', () => {
  const grid = document.getElementById('model-grid');
  const loadedBanner = document.getElementById('loaded-banner');
  const promptSection = document.getElementById('prompt-section');
  const promptInput = document.getElementById('prompt');
  const submitBtn = document.getElementById('submit-btn');
  const btnText = document.querySelector('.btn-text');
  const spinner = document.querySelector('.spinner');
  const resultContainer = document.getElementById('result-container');
  const resultContent = document.getElementById('result-content');

  let loadedTask = null;
  let downloadPollers = {};

  const placeholders = {
    'sentiment-analysis': "Enter any sentence e.g. 'This model is fantastic!'",
    'fill-mask': "Use [MASK] e.g. 'I love [MASK] learning.'",
    'code-generation': "def hello_world():\n    ",
    'code-generation-codegen': "def add(a, b):\n    return",
    'code-generation-qwen': "def fibonacci(n):\n    ",
    'code-generation-phi': "def quicksort(arr):\n    ",
    'code-generation-deepseek': "from fastapi import FastAPI\napp = FastAPI()\n\n@app.get('/')\ndef root():\n    return",
    'code-generation-starcoder2': "from fastapi import FastAPI\napp = FastAPI()\n\n@app.get('/items/{id}')\ndef get_item(id: int):\n    return",
  };

  async function fetchModels() {
    const res = await fetch('/api/models');
    return res.json();
  }

  async function fetchStatus() {
    const res = await fetch('/api/status');
    const data = await res.json();
    return data.loaded;
  }

  function renderCard(task, info) {
    const card = document.createElement('div');
    card.className = 'model-card';
    card.dataset.task = task;

    const isDownloaded = info.downloaded;
    const dlState = info.download_state;
    const isDownloading = dlState?.status === 'downloading';
    const isLoaded = loadedTask === task;

    if (isLoaded) card.classList.add('loaded-active');

    let badgeHtml = `<span class="mc-badge badge-${info.category}">${info.category.toUpperCase()}</span>`;
    if (isLoaded) badgeHtml = `<span class="mc-badge badge-loaded">LOADED</span>`;
    else if (isDownloading) badgeHtml = `<span class="mc-badge badge-loading">DOWNLOADING</span>`;
    else if (isDownloaded) badgeHtml = `<span class="mc-badge badge-downloaded">DOWNLOADED</span>`;

    let actionsHtml = '';
    if (!isDownloaded && !isDownloading) {
      actionsHtml = `<button class="btn-sm btn-download" data-action="download" data-task="${task}">Download</button>`;
    } else if (isDownloaded && !isLoaded) {
      actionsHtml = `<button class="btn-sm btn-load" data-action="load" data-task="${task}">Load Model</button>`;
    } else if (isLoaded) {
      actionsHtml = `<button class="btn-sm btn-load" disabled>Loaded</button>`;
    }

    let progressHtml = '';
    if (isDownloading) {
      progressHtml = `
        <div class="dl-progress visible" id="dl-progress-${task}">
          <div class="dl-bar-wrap"><div class="dl-bar"></div></div>
          <div class="dl-label">Downloading ${info.size}...</div>
        </div>`;
    }

    card.innerHTML = `
      <div class="mc-name">${info.name}</div>
      <div class="mc-desc">${info.description}</div>
      <div class="mc-footer">
        <span class="mc-size">${info.size}</span>
        ${badgeHtml}
      </div>
      <div class="mc-actions">${actionsHtml}</div>
      ${progressHtml}
    `;

    return card;
  }

  async function refreshGrid() {
    const [models, loaded] = await Promise.all([fetchModels(), fetchStatus()]);
    loadedTask = loaded;
    grid.innerHTML = '';

    for (const [task, info] of Object.entries(models)) {
      const card = renderCard(task, info);
      grid.appendChild(card);

      // Resume polling if still downloading
      if (info.download_state?.status === 'downloading') {
        startPolling(task);
      }
    }

    updatePromptArea(models);
  }

  function updatePromptArea(models) {
    if (loadedTask) {
      const info = models[loadedTask];
      loadedBanner.style.display = 'block';
      loadedBanner.textContent = `✓ ${info?.name || loadedTask} is loaded and ready`;
      promptSection.style.display = 'block';
      promptInput.placeholder = placeholders[loadedTask] || 'Enter your prompt...';
    } else {
      loadedBanner.style.display = 'none';
      promptSection.style.display = 'none';
    }
  }

  function startPolling(task) {
    if (downloadPollers[task]) return;
    downloadPollers[task] = setInterval(async () => {
      const res = await fetch(`/api/download/status/${task}`);
      const data = await res.json();

      if (data.downloaded || data.state?.status === 'error') {
        clearInterval(downloadPollers[task]);
        delete downloadPollers[task];
        await refreshGrid();
      }
    }, 2000);
  }

  // Handle clicks on Download / Load buttons
  grid.addEventListener('click', async (e) => {
    const btn = e.target.closest('[data-action]');
    if (!btn) return;

    const action = btn.dataset.action;
    const task = btn.dataset.task;

    if (action === 'download') {
      btn.disabled = true;
      btn.textContent = 'Starting...';

      const res = await fetch('/api/download', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ task })
      });
      const data = await res.json();

      if (data.status === 'started' || data.status === 'already_downloading') {
        await refreshGrid();
        startPolling(task);
      }
    }

    if (action === 'load') {
      btn.disabled = true;
      btn.textContent = 'Loading...';

      const res = await fetch('/api/load', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ task })
      });
      const data = await res.json();

      if (!res.ok) {
        alert(`Error: ${data.detail}`);
        btn.disabled = false;
        btn.textContent = 'Load Model';
        return;
      }

      await refreshGrid();
      resultContainer.classList.add('hidden');
    }
  });

  // Run inference
  submitBtn.addEventListener('click', async () => {
    const prompt = promptInput.value.trim();
    if (!prompt) { alert('Please enter a prompt.'); return; }
    if (loadedTask === 'fill-mask' && !prompt.includes('[MASK]')) {
      alert("Prompt must include [MASK] for fill-mask task.");
      return;
    }

    btnText.classList.add('hidden');
    spinner.classList.remove('hidden');
    submitBtn.disabled = true;
    submitBtn.title = 'Generating... this may take 5-15 seconds on CPU';
    resultContainer.classList.add('hidden');

    try {
      const res = await fetch('/api/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail);

      let raw = data.results;
      // Backend now returns only the generated part for code tasks
      if (Array.isArray(raw) && raw[0]?.generated_text !== undefined) {
        raw = raw[0].generated_text;
      } else if (Array.isArray(raw)) {
        raw = raw.map(r => `${r.token_str || r.sequence || ''} (${((r.score||0)*100).toFixed(1)}%)`).join('\n');
      }
      if (!raw || String(raw).trim() === '') {
        raw = '(no output generated — try a shorter or more structured prompt)';
      }

      const escaped = String(raw).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
      resultContent.innerHTML = `<pre style="white-space:pre-wrap;font-family:Consolas,monospace;font-size:0.85rem;line-height:1.6;">${escaped}</pre>`;
      resultContainer.classList.remove('hidden');
      resultContainer.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    } catch (e) {
      alert(`Error: ${e.message}`);
    } finally {
      btnText.classList.remove('hidden');
      spinner.classList.add('hidden');
      submitBtn.disabled = false;
    }
  });

  // Initial load
  refreshGrid();
});
