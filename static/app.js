function getCookie(name){
  return (document.cookie || '').split('; ')
    .find(s => s.startsWith(name + '='))?.split('=')[1] || '';
}

async function api(path, opt={}){
  const o = { method:'GET', ...opt };
  o.credentials = 'include';               // 总是带 Cookie
  o.headers = { ...(o.headers||{}) };

  // 非 GET 自动添加 CSRF
  if (!/^get$/i.test(o.method)) {
    const csrf = getCookie('csrf');
    if (csrf) o.headers['x-csrf-token'] = csrf;
  }

  const res = await fetch(path, o);
  let data;
  try { data = await res.json(); } catch { data = await res.text(); }
  return { status: res.status, data };
}

function show(x){
  const el = document.getElementById('out');
  el.textContent = typeof x === 'string' ? x : JSON.stringify(x, null, 2);
  document.getElementById('csrf-val').textContent = getCookie('csrf') || '(无)';
}

// 事件绑定
document.getElementById('btn-signup').onclick = async () => {
  const username = document.getElementById('su').value;
  const password = document.getElementById('sp').value;
  show(await api('/user/signup', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ username, password })
  }));
};

document.getElementById('btn-login').onclick = async () => {
  const username = document.getElementById('lu').value;
  const password = document.getElementById('lp').value;
  const r = await api('/user/login', {
    method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ username, password })
  });
  show(r);
};

document.getElementById('btn-me').onclick = async () => {
  show(await api('me'));
};

document.getElementById('btn-logout').onclick = async () => {
  show(await api('/user/logout', { method:'POST' }));
};

document.getElementById('btn-patch').onclick = async () => {
  const id  = document.getElementById('uid').value;
  const new_username = document.getElementById('newname').value || null;
  const new_password = document.getElementById('newpass').value || null;
  show(await api(`/user/${id}`, {
    method:'PATCH',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ new_username, new_password })
  }));
};

document.getElementById('btn-del').onclick = async () => {
  const id = document.getElementById('uid').value;
  show(await api(`/user/${id}`, { method:'DELETE' }));
};

// 初次展示 csrf
show('Ready.');
