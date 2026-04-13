/* ============================================================
   CV ACCESSIBILITY SCORER — app.js
   ============================================================ */

'use strict';

/* ============================================================
   1. DOM REFERENCES
   ============================================================ */
const uploadSection      = document.getElementById('upload-section');
const loadingSection     = document.getElementById('loading-section');
const resultsSection     = document.getElementById('results-section');
const dropZone           = document.getElementById('drop-zone');
const fileInput          = document.getElementById('cv-file-input');
const selectedFileName   = document.getElementById('selected-file-name');
const analyseBtn         = document.getElementById('analyse-btn');
const errorBanner        = document.getElementById('error-banner');
const errorMessage       = document.getElementById('error-message');
const overallScoreNumber = document.getElementById('overall-score-number');
const overallGradeBadge  = document.getElementById('overall-grade-badge');
const overallFeedbackList = document.getElementById('overall-feedback-list');
const parserWarningsSection = document.getElementById('parser-warnings-section');
const parserWarningsList    = document.getElementById('parser-warnings-list');
const resetBtn           = document.getElementById('reset-btn');

const ANALYSER_MAP = {
  structure:     { score: 'structure-score',   bar: 'structure-bar',   feedback: 'structure-feedback' },
  readability:   { score: 'readability-score', bar: 'readability-bar', feedback: 'readability-feedback' },
  jargon:        { score: 'jargon-score',       bar: 'jargon-bar',      feedback: 'jargon-feedback' },
  bias_language: { score: 'bias-score',         bar: 'bias-bar',        feedback: 'bias-feedback' },
  ats_signals:   { score: 'ats-score',          bar: 'ats-bar',         feedback: 'ats-feedback' },
};

const API_URL = 'http://127.0.0.1:5000/api/analyse';


/* ============================================================
   2. SECTION VISIBILITY
   ============================================================ */
function showUpload()  { uploadSection.hidden = false; loadingSection.hidden = true;  resultsSection.hidden = true; }
function showLoading() { uploadSection.hidden = true;  loadingSection.hidden = false; resultsSection.hidden = true; }
function showResults() { uploadSection.hidden = true;  loadingSection.hidden = true;  resultsSection.hidden = false; }


/* ============================================================
   3. SCORE COLOUR
   ============================================================ */
function scoreColour(score) {
  if (score >= 75) return 'var(--score-high)';
  if (score >= 50) return 'var(--score-mid)';
  return 'var(--score-low)';
}


/* ============================================================
   4. FILE SELECTION
   ============================================================ */
function handleFileSelected(file) {
  if (!file) return;
  selectedFileName.textContent = `Selected: ${file.name}`;
  analyseBtn.disabled = false;
  analyseBtn.removeAttribute('aria-disabled');
  hideError();
}

dropZone.addEventListener('click', () => fileInput.click());

dropZone.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' || e.key === ' ') {
    e.preventDefault();
    fileInput.click();
  }
});

fileInput.addEventListener('change', () => handleFileSelected(fileInput.files[0]));


/* ============================================================
   5. DRAG & DROP
   ============================================================ */
document.addEventListener('dragover', (e) => e.preventDefault());
document.addEventListener('drop',     (e) => e.preventDefault());

dropZone.addEventListener('dragover', (e) => {
  e.preventDefault();
  dropZone.classList.add('drag-over');
});

dropZone.addEventListener('dragleave', (e) => {
  if (!dropZone.contains(e.relatedTarget)) dropZone.classList.remove('drag-over');
});

dropZone.addEventListener('drop', (e) => {
  e.preventDefault();
  dropZone.classList.remove('drag-over');
  const file = e.dataTransfer.files[0];
  if (!file) return;
  const dt = new DataTransfer();
  dt.items.add(file);
  fileInput.files = dt.files;
  handleFileSelected(file);
});


/* ============================================================
   6. ERROR HELPERS
   ============================================================ */
function showError(message) { errorMessage.textContent = message; errorBanner.hidden = false; }
function hideError()        { errorBanner.hidden = true; errorMessage.textContent = ''; }


/* ============================================================
   7. API CALL
   ============================================================ */
analyseBtn.addEventListener('click', async () => {
  const file = fileInput.files[0];
  if (!file) { showError('Please select a file before analysing.'); return; }

  const formData = new FormData();
  formData.append('cv_file', file);

  hideError();
  showLoading();

  try {
    const response = await fetch(API_URL, { method: 'POST', body: formData });
    const data = await response.json();

    if (!response.ok) {
      showUpload();
      showError(data.message || 'Something went wrong. Please try again.');
      return;
    }

    renderResults(data);
    showResults();

  } catch (err) {
    showUpload();
    showError('Could not reach the API. Make sure the backend server is running on http://127.0.0.1:5000');
  }
});


/* ============================================================
   8. RENDER RESULTS
   ============================================================ */
function renderResults(data) {
  const score = Math.round(data.overall_score);
  overallScoreNumber.textContent = score;
  overallScoreNumber.style.color = scoreColour(score);

  const grade = (data.grade || 'unknown').toLowerCase();
  overallGradeBadge.textContent = grade;
  overallGradeBadge.setAttribute('data-grade', grade);

  overallFeedbackList.innerHTML = '';
  (data.feedback || []).forEach((point) => {
    const li = document.createElement('li');
    li.textContent = point;
    overallFeedbackList.appendChild(li);
  });

  Object.entries(ANALYSER_MAP).forEach(([key, ids]) => {
    const analyserData = data.detail[key];
    if (!analyserData) return;

    const analyserScore = Math.round(analyserData.score);

    const scoreEl = document.getElementById(ids.score);
    scoreEl.textContent = analyserScore;
    scoreEl.style.color = scoreColour(analyserScore);

    const barEl = document.getElementById(ids.bar);
    setTimeout(() => {
      barEl.style.width = `${analyserScore}%`;
      barEl.style.backgroundColor = scoreColour(analyserScore);
    }, 50);

    barEl.parentElement.setAttribute('aria-valuenow', analyserScore);

    const feedbackEl = document.getElementById(ids.feedback);
    feedbackEl.innerHTML = '';
    (analyserData.feedback || []).forEach((point) => {
      const li = document.createElement('li');
      li.textContent = point;
      feedbackEl.appendChild(li);
    });
  });

  const warnings = data.parser_warnings || [];
  if (warnings.length > 0) {
    parserWarningsList.innerHTML = '';
    warnings.forEach((w) => {
      const li = document.createElement('li');
      li.textContent = w;
      parserWarningsList.appendChild(li);
    });
    parserWarningsSection.hidden = false;
  } else {
    parserWarningsSection.hidden = true;
  }

  /* — Word count — */
  const wordCount = data.word_count || 0;
  document.getElementById('word-count-number').textContent = wordCount;

  const wordCountNote = document.getElementById('word-count-note');
  if (wordCount < 300) {
    wordCountNote.textContent = 'Your CV may be too short. Aim for at least 400 words.';
    wordCountNote.style.color = 'var(--score-low)';
  } else if (wordCount > 1000) {
    wordCountNote.textContent = 'Your CV may be too long. Most hiring managers prefer under 1000 words.';
    wordCountNote.style.color = 'var(--score-mid)';
  } else {
    wordCountNote.textContent = 'Good length. Clear and focused.';
    wordCountNote.style.color = 'var(--score-high)';
  }

  /* — Jargon tags — */
  const jargonData = data.detail.jargon;
  const jargonTagsEl = document.getElementById('jargon-tags');
  if (jargonData && jargonData.jargon_terms && jargonData.jargon_terms.length > 0) {
    jargonTagsEl.innerHTML = '';
    jargonData.jargon_terms.forEach((term) => {
      const tag = document.createElement('span');
      tag.className = 'jargon-tag';
      tag.textContent = term;
      jargonTagsEl.appendChild(tag);
    });
    jargonTagsEl.hidden = false;
  } else {
    jargonTagsEl.hidden = true;
  }

  /* — ATS detail chips — */
  const atsData = data.detail.ats_signals;
  const atsDetailsEl = document.getElementById('ats-details');
  atsDetailsEl.innerHTML = '';

  if (atsData) {
    const chips = [
      { label: 'Email detected',  pass: atsData.has_email },
      { label: 'Phone detected',  pass: atsData.has_phone },
      { label: 'No problem bullets', pass: atsData.problem_bullet_count === 0 },
    ];

    chips.forEach(({ label, pass }) => {
      const chip = document.createElement('span');
      chip.className = `ats-chip ${pass ? 'pass' : 'fail'}`;

      const dot = document.createElement('span');
      dot.className = 'ats-chip-dot';
      dot.setAttribute('aria-hidden', 'true');

      chip.appendChild(dot);
      chip.appendChild(document.createTextNode(label));
      atsDetailsEl.appendChild(chip);
    });
  }
}


/* ============================================================
   9. RESET
   ============================================================ */
resetBtn.addEventListener('click', () => {
  fileInput.value = '';
  selectedFileName.textContent = '';
  analyseBtn.disabled = true;
  analyseBtn.setAttribute('aria-disabled', 'true');

  overallScoreNumber.textContent = '—';
  overallScoreNumber.style.color = '';
  overallGradeBadge.textContent  = '—';
  overallGradeBadge.removeAttribute('data-grade');
  overallFeedbackList.innerHTML  = '';

  Object.values(ANALYSER_MAP).forEach((ids) => {
    const scoreEl = document.getElementById(ids.score);
    scoreEl.textContent = '—';
    scoreEl.style.color = '';

    const barEl = document.getElementById(ids.bar);
    barEl.style.width = '0%';
    barEl.style.backgroundColor = '';
    barEl.parentElement.setAttribute('aria-valuenow', 0);

    document.getElementById(ids.feedback).innerHTML = '';
  });

  parserWarningsList.innerHTML = '';
  parserWarningsSection.hidden = true;

  /* Reset word count and extra result elements */
  document.getElementById('word-count-number').textContent = '—';
  document.getElementById('word-count-note').textContent = '';
  document.getElementById('jargon-tags').hidden = true;
  document.getElementById('jargon-tags').innerHTML = '';
  document.getElementById('ats-details').innerHTML = '';
  
  hideError();
  showUpload();
});


/* ============================================================
   10. THEME TOGGLE
   ============================================================ */
const themeToggleBtn = document.getElementById('theme-toggle');
const htmlEl = document.documentElement;

(function applyStoredTheme() {
  const stored = localStorage.getItem('cv-scorer-theme');
  if (stored === 'light') {
    htmlEl.classList.add('light-mode');
    htmlEl.classList.remove('dark-mode');
    themeToggleBtn.setAttribute('aria-label', 'Switch to dark mode');
  } else if (stored === 'dark') {
    htmlEl.classList.add('dark-mode');
    htmlEl.classList.remove('light-mode');
    themeToggleBtn.setAttribute('aria-label', 'Switch to light mode');
  }
})();

themeToggleBtn.addEventListener('click', () => {
  const isLight = htmlEl.classList.contains('light-mode');
  if (isLight) {
    htmlEl.classList.remove('light-mode');
    htmlEl.classList.add('dark-mode');
    localStorage.setItem('cv-scorer-theme', 'dark');
    themeToggleBtn.setAttribute('aria-label', 'Switch to light mode');
  } else {
    htmlEl.classList.add('light-mode');
    htmlEl.classList.remove('dark-mode');
    localStorage.setItem('cv-scorer-theme', 'light');
    themeToggleBtn.setAttribute('aria-label', 'Switch to dark mode');
  }
});