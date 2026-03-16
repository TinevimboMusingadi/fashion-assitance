(function () {
  const chatMessages = document.getElementById('chatMessages');
  const chatInput = document.getElementById('chatInput');
  const sendBtn = document.getElementById('sendBtn');
  const gallery = document.getElementById('gallery');
  const uploadBtn = document.getElementById('uploadBtn');
  const uploadInput = document.getElementById('uploadInput');

  function loadGallery() {
    fetch('/api/screenshots').then(r => r.json()).then(function (list) {
      gallery.innerHTML = '';
      list.forEach(function (item) {
        const img = document.createElement('img');
        img.src = item.url;
        img.alt = item.filename;
        img.onclick = function () { addMessage('user', 'Show me ' + item.filename); };
        gallery.appendChild(img);
      });
    }).catch(console.error);
  }

  function addMessage(role, text) {
    const div = document.createElement('div');
    div.className = 'msg ' + role;
    div.textContent = (role === 'user' ? 'You: ' : '') + text;
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }

  sendBtn.onclick = function () {
    const text = chatInput.value.trim();
    if (text) { addMessage('user', text); chatInput.value = ''; }
  };
  chatInput.onkeydown = function (e) { if (e.key === 'Enter') sendBtn.click(); };

  document.querySelectorAll('.quick-actions button').forEach(function (btn) {
    btn.onclick = function () { addMessage('user', btn.dataset.action); };
  });

  uploadBtn.onclick = function () { uploadInput.click(); };
  uploadInput.onchange = function () {
    const file = uploadInput.files[0];
    if (!file) return;
    const form = new FormData();
    form.append('file', file);
    fetch('/api/upload', { method: 'POST', body: form }).then(function (r) { return r.json(); }).then(function () {
      loadGallery();
    }).catch(console.error);
    uploadInput.value = '';
  };

  loadGallery();
})();
