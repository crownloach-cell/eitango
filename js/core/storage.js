// 端末内保存：IndexedDB → 使えなければ localStorage → それも使えなければメモリ（画面で警告）
// 単一HTML版をファイルから開いた場合など、IndexedDB が使えない環境でも記録を残せるようにする。
const DB_NAME = 'eitango-shuffle';
const STORE = 'kv';
const LS_PREFIX = 'eitango-shuffle:';
let dbp = null;
let backend = null; // 'idb' | 'ls' | 'memory'
let memory = new Map();
export let persistent = true;
export function backendName() { return backend; }

function lsAvailable() {
  try {
    const k = LS_PREFIX + '__test';
    localStorage.setItem(k, '1');
    localStorage.removeItem(k);
    return true;
  } catch (e) {
    return false;
  }
}
function fallback() {
  if (lsAvailable()) { backend = 'ls'; persistent = true; }
  else { backend = 'memory'; persistent = false; }
  return null;
}

function open() {
  if (dbp) return dbp;
  dbp = new Promise((resolve) => {
    try {
      if (typeof indexedDB === 'undefined' || !indexedDB) return resolve(fallback());
      const req = indexedDB.open(DB_NAME, 1);
      req.onupgradeneeded = () => req.result.createObjectStore(STORE);
      req.onsuccess = () => { backend = 'idb'; resolve(req.result); };
      req.onerror = () => resolve(fallback());
      req.onblocked = () => resolve(fallback());
    } catch (e) {
      resolve(fallback());
    }
  });
  return dbp;
}

function lsGet(k) {
  const v = localStorage.getItem(LS_PREFIX + k);
  return v == null ? undefined : JSON.parse(v);
}

export async function getMany(keys) {
  const db = await open();
  if (!db) {
    if (backend === 'ls') return Object.fromEntries(keys.map((k) => [k, lsGet(k)]));
    return Object.fromEntries(keys.map((k) => [k, memory.has(k) ? structuredClone(memory.get(k)) : undefined]));
  }
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, 'readonly');
    const st = tx.objectStore(STORE);
    const out = {};
    keys.forEach((k) => {
      const r = st.get(k);
      r.onsuccess = () => (out[k] = r.result);
    });
    tx.oncomplete = () => resolve(out);
    tx.onerror = () => reject(tx.error);
  });
}

// 複数キーをまとめて書く（失敗時は元データを維持）
export async function putMany(obj, { replaceAll = false } = {}) {
  const db = await open();
  if (!db) {
    if (backend === 'ls') {
      // 書き込み前の値を控え、容量不足などで失敗したら戻す
      const before = {};
      const keys = replaceAll ? Object.keys(localStorage).filter((k) => k.startsWith(LS_PREFIX)) : Object.keys(obj).map((k) => LS_PREFIX + k);
      for (const k of new Set([...keys, ...Object.keys(obj).map((x) => LS_PREFIX + x)])) before[k] = localStorage.getItem(k);
      try {
        if (replaceAll) for (const k of keys) localStorage.removeItem(k);
        for (const [k, v] of Object.entries(obj)) localStorage.setItem(LS_PREFIX + k, JSON.stringify(v));
      } catch (e) {
        for (const [k, v] of Object.entries(before)) {
          try { if (v == null) localStorage.removeItem(k); else localStorage.setItem(k, v); } catch (_) {}
        }
        throw e;
      }
      return;
    }
    if (replaceAll) memory.clear();
    for (const [k, v] of Object.entries(obj)) memory.set(k, structuredClone(v));
    return;
  }
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, 'readwrite');
    const st = tx.objectStore(STORE);
    if (replaceAll) st.clear();
    for (const [k, v] of Object.entries(obj)) st.put(v, k);
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
    tx.onabort = () => reject(tx.error || new Error('aborted'));
  });
}

export async function clearAll() {
  const db = await open();
  if (!db) {
    if (backend === 'ls') { for (const k of Object.keys(localStorage)) if (k.startsWith(LS_PREFIX)) localStorage.removeItem(k); return; }
    memory.clear();
    return;
  }
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE, 'readwrite');
    tx.objectStore(STORE).clear();
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}
