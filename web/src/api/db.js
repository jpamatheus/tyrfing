// IndexedDB wrapper central — um único DB com stores por página
const DB_NAME = 'tyrfing_app';
const DB_VERSION = 3; // atualiza versão para adicionar novo store

// Stores por página/tema
const STORES = {
  colaboradores: { keyPath: 'matricula' },
  ponto_registros: { keyPath: 'id' },         // id = `${matricula}|YYYY-MM-DD`
  feriados: { keyPath: 'date' },              // { date: 'YYYY-MM-DD', descricao?, tipo? }
  alunos: { keyPath: 'matricula' },
  processos: { keyPath: 'id' },
  documentos: { keyPath: 'id' },
  reunioes: { keyPath: 'id' },
  rh_years: { keyPath: 'ano' },
  turmas: { keyPath: 'id' },
  ferias: { keyPath: 'id' },                  // id = `${matricula}|${inicioISO}`
  configuracoes: { keyPath: 'id' },
  contratos: { keyPath: 'id' } // novo store central de contratos de alunos
};

let dbPromise = null;

export function openDB() {
  if (dbPromise) return dbPromise;
  dbPromise = new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      Object.entries(STORES).forEach(([name, { keyPath }]) => {
        if (!db.objectStoreNames.contains(name)) {
          db.createObjectStore(name, { keyPath });
        }
      });
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
  return dbPromise;
}

export async function dbGetAll(storeName) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(storeName, 'readonly');
    const store = tx.objectStore(storeName);
    const req = store.getAll();
    req.onsuccess = () => resolve(req.result || []);
    req.onerror = () => reject(req.error);
  });
}

export async function dbGet(storeName, key) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(storeName, 'readonly');
    const store = tx.objectStore(storeName);
    const req = store.get(key);
    req.onsuccess = () => resolve(req.result || null);
    req.onerror = () => reject(req.error);
  });
}

export async function dbPut(storeName, value) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(storeName, 'readwrite');
    const store = tx.objectStore(storeName);
    const req = store.put(value);
    req.onsuccess = () => resolve(value);
    req.onerror = () => reject(req.error);
  });
}

export async function dbDelete(storeName, key) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(storeName, 'readwrite');
    const store = tx.objectStore(storeName);
    const req = store.delete(key);
    req.onsuccess = () => resolve(true);
    req.onerror = () => reject(req.error);
  });
}

export async function dbClear(storeName) {
  const db = await openDB();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(storeName, 'readwrite');
    const store = tx.objectStore(storeName);
    const req = store.clear();
    req.onsuccess = () => resolve(true);
    req.onerror = () => reject(req.error);
  });
}

export async function resetAll() {
  const names = Object.keys(STORES);
  for (const n of names) {
    await dbClear(n);
  }
  return true;
}