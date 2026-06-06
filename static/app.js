/* eslint-disable */
(function () {
  const tableBody = document.querySelector('#rules-table tbody');
  const alertContainer = document.getElementById('alert-container');
  const formCard = document.getElementById('form-card');
  const formTitle = document.getElementById('form-title');
  const btnNew = document.getElementById('btn-new');
  const fileInput = document.getElementById('file-input');
  const btnExtract = document.getElementById('btn-extract');
  const btnProcess = document.getElementById('btn-process');
  const btnGenerateFields = document.getElementById('btn-generate-fields');
  const btnAnalyzeExternal = document.getElementById('btn-analyze-external');
  const btnVlmAnalyze = document.getElementById('btn-vlm-analyze');
  const chkOcr = document.getElementById('chk-ocr');
  const pdfPathInput = document.getElementById('pdf-path');
  const extractCard = document.getElementById('extract-card');
  const extractedText = document.getElementById('extracted-text');
  const btnCancel = document.getElementById('btn-cancel');
  const btnSave = document.getElementById('btn-save');
  const ruleId = document.getElementById('rule-id');
  const ruleName = document.getElementById('rule-name');
  const ruleKeywords = document.getElementById('rule-keywords');
  const fieldsContainer = document.getElementById('fields-container');
  const attachmentsContainer = document.getElementById('attachments-container');
  const btnAddField = document.getElementById('btn-add-field');
  const btnAddAttachment = document.getElementById('btn-add-attachment');

  const VALIDATION_OPTIONS = ['None', 'Min 10 Words', 'Must Be Date', 'Must Be Integer'];
  const EXT_OPTIONS = ['.pdf', '.jpg', '.docx'];

  function showAlert(message, type = 'success') {
    const el = document.createElement('div');
    el.className = `alert alert-${type}`;
    el.textContent = message;
    alertContainer.innerHTML = '';
    alertContainer.appendChild(el);
    setTimeout(() => {
      if (alertContainer.contains(el)) alertContainer.removeChild(el);
    }, 3000);
  }

  function keywordsToString(keywords) {
    return (keywords || []).slice(0, 3).join(', ') + ((keywords || []).length > 3 ? '…' : '');
  }

  function clearForm() {
    ruleId.value = '';
    ruleName.value = '';
    ruleKeywords.value = '';
    fieldsContainer.innerHTML = '';
    attachmentsContainer.innerHTML = '';
  }

  function openCreateForm() {
    clearForm();
    addFieldRow();
    addAttachmentRow();
    formTitle.textContent = 'Create Rule';
    formCard.style.display = '';
    ruleName.focus();
  }

  function openEditForm(rule) {
    clearForm();
    ruleId.value = rule.id;
    ruleName.value = rule.name || '';
    ruleKeywords.value = (rule.keywords || []).join(', ');

    (rule.required_fields || []).forEach(f => addFieldRow(f.name, f.validation));
    if ((rule.required_fields || []).length === 0) addFieldRow();

    (rule.required_attachments || []).forEach(a => addAttachmentRow(a.name, a.extension));
    if ((rule.required_attachments || []).length === 0) addAttachmentRow();

    formTitle.textContent = 'Edit Rule';
    formCard.style.display = '';
    ruleName.focus();
  }

  function addFieldRow(name = '', validation = 'None') {
    const row = document.createElement('div');
    row.className = 'item-row';

    const nameInput = document.createElement('input');
    nameInput.type = 'text';
    nameInput.className = 'form-control';
    nameInput.placeholder = 'Field name (e.g., student_id)';
    nameInput.value = name;

    const select = document.createElement('select');
    select.className = 'form-select';
    VALIDATION_OPTIONS.forEach(opt => {
      const o = document.createElement('option');
      o.value = opt;
      o.textContent = opt;
      if (opt === (validation || 'None')) o.selected = true;
      select.appendChild(o);
    });

    const remove = document.createElement('button');
    remove.type = 'button';
    remove.className = 'btn btn-outline-danger btn-sm remove-btn';
    remove.textContent = 'Remove';
    remove.addEventListener('click', () => row.remove());

    row.appendChild(nameInput);
    row.appendChild(select);
    row.appendChild(remove);
    fieldsContainer.appendChild(row);
  }

  function addAttachmentRow(name = '', extension = '.pdf') {
    const row = document.createElement('div');
    row.className = 'item-row';

    const nameInput = document.createElement('input');
    nameInput.type = 'text';
    nameInput.className = 'form-control';
    nameInput.placeholder = "Attachment description (e.g., Doctor's Note)";
    nameInput.value = name;

    const select = document.createElement('select');
    select.className = 'form-select';
    EXT_OPTIONS.forEach(opt => {
      const o = document.createElement('option');
      o.value = opt;
      o.textContent = opt;
      if (opt === (extension || '.pdf')) o.selected = true;
      select.appendChild(o);
    });

    const remove = document.createElement('button');
    remove.type = 'button';
    remove.className = 'btn btn-outline-danger btn-sm remove-btn';
    remove.textContent = 'Remove';
    remove.addEventListener('click', () => row.remove());

    row.appendChild(nameInput);
    row.appendChild(select);
    row.appendChild(remove);
    attachmentsContainer.appendChild(row);
  }

  function parseKeywords(text) {
    return (text || '')
      .split(',')
      .map(k => k.trim())
      .filter(k => k.length > 0);
  }

  function collectFormData() {
    const fields = Array.from(fieldsContainer.querySelectorAll('.item-row')).map(row => {
      const [nameInput, select] = row.querySelectorAll('input, select');
      return { name: (nameInput.value || '').trim(), validation: (select.value || 'None').trim() };
    }).filter(f => f.name.length > 0);

    const attachments = Array.from(attachmentsContainer.querySelectorAll('.item-row')).map(row => {
      const [nameInput, select] = row.querySelectorAll('input, select');
      return { name: (nameInput.value || '').trim(), extension: (select.value || '.pdf').trim() };
    }).filter(a => a.name.length > 0);

    return {
      name: (ruleName.value || '').trim(),
      keywords: parseKeywords(ruleKeywords.value),
      required_fields: fields,
      required_attachments: attachments
    };
  }

  async function fetchRules() {
    const res = await fetch('/rules');
    if (!res.ok) throw new Error('Failed to load rules');
    return await res.json();
  }

  function renderTable(rules) {
    tableBody.innerHTML = '';
    if (!rules || rules.length === 0) {
      const tr = document.createElement('tr');
      const td = document.createElement('td');
      td.colSpan = 5;
      td.className = 'text-center text-muted';
      td.textContent = 'No rules yet. Create one to get started.';
      tr.appendChild(td);
      tableBody.appendChild(tr);
      return;
    }

    rules.forEach(rule => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${rule.name || ''}</td>
        <td>${keywordsToString(rule.keywords || [])}</td>
        <td>${(rule.required_fields || []).length}</td>
        <td>${(rule.required_attachments || []).length}</td>
        <td class="text-end">
          <button class="btn btn-sm btn-outline-primary me-2" data-action="edit">Edit</button>
          <button class="btn btn-sm btn-outline-danger" data-action="delete">Delete</button>
        </td>
      `;
      tr.querySelector('[data-action="edit"]').addEventListener('click', () => openEditForm(rule));
      tr.querySelector('[data-action="delete"]').addEventListener('click', async () => {
        if (!confirm('Delete this rule?')) return;
        const res = await fetch(`/rules/${encodeURIComponent(rule.id)}`, { method: 'DELETE' });
        if (res.ok) {
          loadAndRender();
          showAlert('Rule deleted', 'success');
        } else {
          const e = await res.json().catch(() => ({}));
          showAlert(e.error || 'Delete failed', 'danger');
        }
      });
      tableBody.appendChild(tr);
    });
  }

  async function loadAndRender() {
    try {
      const rules = await fetchRules();
      renderTable(rules);
    } catch (e) {
      renderTable([]);
      showAlert(e.message || 'Failed to load', 'danger');
    }
  }

  btnNew.addEventListener('click', openCreateForm);
  btnCancel.addEventListener('click', () => { formCard.style.display = 'none'; });
  btnAddField.addEventListener('click', () => addFieldRow());
  btnAddAttachment.addEventListener('click', () => addAttachmentRow());

  btnSave.addEventListener('click', async () => {
    const data = collectFormData();
    if (!data.name) {
      showAlert('Approval Type Name is required', 'danger');
      return;
    }

    const id = (ruleId.value || '').trim();
    const method = id ? 'PUT' : 'POST';
    const url = id ? `/rules/${encodeURIComponent(id)}` : '/rules';
    const res = await fetch(url, {
      method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });

    if (res.ok) {
      await loadAndRender();
      formCard.style.display = 'none';
      showAlert('Rule saved', 'success');
    } else {
      const e = await res.json().catch(() => ({}));
      showAlert(e.error || 'Save failed', 'danger');
    }
  });

  // initial load
  loadAndRender();

  btnExtract.addEventListener('click', async () => {
    const fd = new FormData();
    const file = fileInput.files && fileInput.files[0];
    if (file) {
      fd.append('file', file);
    } else {
      // allow paste flow: if no file selected, prompt paste
      const pasted = prompt('Paste text to analyze (no file selected):');
      if (!pasted) {
        showAlert('No file or text provided', 'danger');
        return;
      }
      fd.append('text', pasted);
    }
    if (chkOcr && chkOcr.checked) fd.append('ocr', 'true');

    const res = await fetch('/extract-text', { method: 'POST', body: fd });
    if (res.ok) {
      const data = await res.json();
      extractedText.value = data.text || '';
      extractCard.style.display = '';
      if (!data.text) {
        showAlert('No text extracted. Try OCR or different format.', 'warning');
      } else {
        showAlert(`Extracted using ${data.method || 'unknown'}`, 'success');
      }
    } else {
      const e = await res.json().catch(() => ({}));
      showAlert(e.error || 'Extraction failed', 'danger');
    }
  });

  btnGenerateFields.addEventListener('click', async () => {
    const text = (extractedText.value || '').trim();
    if (!text) {
      showAlert('No extracted text available. Extract or paste first.', 'danger');
      return;
    }
    const res = await fetch('/suggest-fields', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text })
    });
    if (!res.ok) {
      const e = await res.json().catch(() => ({}));
      showAlert(e.error || 'Suggestion failed', 'danger');
      return;
    }
    const data = await res.json();
    const suggestions = Array.isArray(data.required_fields) ? data.required_fields : [];
    if (suggestions.length === 0) {
      showAlert('No fields suggested.', 'warning');
      return;
    }
    // open form if closed, and populate fields
    if (formCard.style.display === 'none') {
      openCreateForm();
    }
    fieldsContainer.innerHTML = '';
    suggestions.forEach(s => addFieldRow(s.name, s.validation));
    showAlert(`Added ${suggestions.length} suggested fields`, 'success');
  });

  btnAnalyzeExternal.addEventListener('click', async () => {
    const text = (extractedText.value || '').trim();
    if (!text) {
      showAlert('No extracted text available. Extract or paste first.', 'danger');
      return;
    }
    const res = await fetch('/analyze-fields', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text })
    });
    if (!res.ok) {
      const e = await res.json().catch(() => ({}));
      showAlert(e.error || 'External analysis failed', 'danger');
      return;
    }
    const data = await res.json();
    const fields = Array.isArray(data.required_fields) ? data.required_fields : [];
    const atts = Array.isArray(data.required_attachments) ? data.required_attachments : [];
    if (fields.length === 0 && atts.length === 0) {
      showAlert('Analyzer returned no suggestions.', 'warning');
      return;
    }
    if (formCard.style.display === 'none') openCreateForm();
    if (fields.length) {
      fieldsContainer.innerHTML = '';
      fields.forEach(s => addFieldRow(s.name, s.validation));
    }
    if (atts.length) {
      attachmentsContainer.innerHTML = '';
      atts.forEach(a => addAttachmentRow(a.name, a.extension));
    }
    showAlert(`Added ${fields.length} fields and ${atts.length} attachments from analyzer`, 'success');
  });

  btnVlmAnalyze.addEventListener('click', async () => {
    // Let user select one or more image files and convert to base64
    const files = fileInput.files ? Array.from(fileInput.files).filter(f => /\.(png|jpg|jpeg)$/i.test(f.name)) : [];
    let images = [];
    if (files.length) {
      images = await Promise.all(files.map(f => new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => {
          const base64 = (reader.result || '').toString().split(',')[1] || '';
          resolve(base64);
        };
        reader.onerror = reject;
        reader.readAsDataURL(f);
      })));
    } else {
      // Prompt for base64 directly if no files selected
      const b64 = prompt('Paste base64 image (data without prefix):', '');
      if (b64) images = [b64.trim()];
    }
    if (!images.length) {
      showAlert('No images provided', 'danger');
      return;
    }

    const res = await fetch('/analyze-images', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ images })
    });
    if (!res.ok) {
      const e = await res.json().catch(() => ({}));
      showAlert(e.error || 'VLM analysis failed', 'danger');
      return;
    }
    const data = await res.json();
    const fields = Array.isArray(data.required_fields) ? data.required_fields : [];
    if (!fields.length) {
      showAlert('VLM returned no structured fields. See console for raw.', 'warning');
      console.log('VLM raw:', data.raw);
      return;
    }
    if (formCard.style.display === 'none') openCreateForm();
    fieldsContainer.innerHTML = '';
    fields.forEach(s => addFieldRow(s.name, s.validation));
    showAlert(`Added ${fields.length} fields from VLM`, 'success');
  });

  btnProcess.addEventListener('click', async () => {
    const fd = new FormData();
    const file = fileInput.files && fileInput.files[0];
    const text = (pdfPathInput && pdfPathInput.value || '').trim();
    
    if (file) {
      fd.append('file', file);
    } else if (text) {
      if (/^https?:\/\//i.test(text)) {
        fd.append('pdf_url', text);
      } else {
        fd.append('pdf_path', text);
      }
    } else {
      showAlert('Select a file or enter a PDF path/URL', 'danger');
      return;
    }

    // Show loading message
    showAlert('Processing with OCR and LLM... This may take a few minutes.', 'info');
    
    try {
      // Use the new OCR endpoint for AI processing with timeout
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 300000); // 5 minute timeout
      
      const res = await fetch('/process-ocr', { 
        method: 'POST', 
        body: fd,
        signal: controller.signal
      });
      
      clearTimeout(timeoutId);
      
      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        showAlert(errorData.error || 'OCR Processing failed', 'danger');
        return;
      }
      
      const data = await res.json();
      console.log('OCR LLM result:', data);
      
      // Show extracted text
      if (data.extracted_text) {
        extractedText.value = data.extracted_text;
        extractCard.style.display = '';
      }
      
      // Show analysis results
      if (data.report && data.report.fields) {
        const result = data.report;
        const foundFields = result.fields.filter(f => f.found).length;
        const totalFields = result.fields.length;
        const missingFields = result.missing_required_fields || [];
        
        let message = `OCR Analysis Complete! Found ${foundFields}/${totalFields} fields.`;
        if (missingFields.length > 0) {
          message += ` Missing: ${missingFields.join(', ')}.`;
        }
        if (result.application_complete) {
          message += ' Application is complete!';
        } else {
          message += ' Application is incomplete.';
        }
        
        showAlert(message + ' View detailed report in the Report Dashboard.', result.application_complete ? 'success' : 'warning');
        
        // Add link to report dashboard
        const reportLink = document.createElement('div');
        reportLink.className = 'mt-2';
        reportLink.innerHTML = '<a href="/report" class="btn btn-info btn-sm">📊 View Report Dashboard</a>';
        alertContainer.appendChild(reportLink);
      } else {
        showAlert('OCR Processing complete. Check console for result.', 'success');
      }
      
    } catch (error) {
      if (error.name === 'AbortError') {
        showAlert('Processing timed out. Please try with a smaller file.', 'danger');
      } else {
        showAlert(`Processing failed: ${error.message}`, 'danger');
      }
      console.error('OCR Processing error:', error);
    }
  });
})();


