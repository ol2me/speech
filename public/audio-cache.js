'use strict';
/* Cache only generated audio. Never persist uploaded documents or raw text. */
window.SpeechAudioCache = (() => {
  const DB = 'speech-audio-v1', STORE = 'clips', MAX_ENTRIES = 160;
  let openPromise;
  function open() {
    if (!('indexedDB' in window) || !globalThis.crypto?.subtle) return Promise.resolve(null);
    if (!openPromise) openPromise = new Promise(resolve => {
      try {
        const request = indexedDB.open(DB, 1);
        request.onupgradeneeded = () => {
          if (!request.result.objectStoreNames.contains(STORE)) {
            request.result.createObjectStore(STORE, {keyPath:'id'});
          }
        };
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => resolve(null);
        request.onblocked = () => resolve(null);
      } catch { resolve(null); }
    });
    return openPromise;
  }
  async function key(text, voice, rate) {
    const raw = new TextEncoder().encode(JSON.stringify(['v1', text, voice, rate]));
    if(!globalThis.crypto?.subtle)throw new Error('Web Crypto unavailable');
    const hash = await globalThis.crypto.subtle.digest('SHA-256',raw);
    return Array.from(new Uint8Array(hash)).map(b=>b.toString(16).padStart(2,'0')).join('');
  }
  async function get(id) {
    const db = await open(); if (!db) return null;
    return new Promise(resolve => {
      try {
        const tx=db.transaction(STORE,'readonly'), req=tx.objectStore(STORE).get(id);
        req.onsuccess=()=>resolve(req.result?.blob instanceof Blob ? req.result.blob : null);
        req.onerror=()=>resolve(null);
      } catch {resolve(null);}
    });
  }
  async function put(id, blob) {
    const db=await open(); if(!db) return;
    return new Promise(resolve => {
      try {
        const tx=db.transaction(STORE,'readwrite'), store=tx.objectStore(STORE);
        store.put({id,blob,created:Date.now()});
        tx.oncomplete=()=>resolve();tx.onerror=()=>resolve();tx.onabort=()=>resolve();
      } catch {resolve();}
    });
  }
  // Best-effort cleanup: trim old entries without delaying synthesis.
  async function trim() {
    const db=await open();if(!db)return;
    try {
      const tx=db.transaction(STORE,'readonly'), req=tx.objectStore(STORE).getAll();
      req.onsuccess=()=>{
        const records=req.result || [];
        if(records.length<=MAX_ENTRIES)return;
        records.sort((a,b)=>a.created-b.created);
        try {
          const writable=db.transaction(STORE,'readwrite'), store=writable.objectStore(STORE);
          for(const item of records.slice(0,records.length-MAX_ENTRIES))store.delete(item.id);
        } catch {}
      };
    }catch{}
  }
  async function stats() {
    const db=await open(); if(!db) throw Error('Кэш недоступен');
    return new Promise((resolve,reject)=>{
      const tx=db.transaction(STORE,'readonly'), req=tx.objectStore(STORE).openCursor();
      let count=0,bytes=0;
      req.onsuccess=()=>{const cursor=req.result;if(cursor){count++;bytes+=cursor.value.blob?.size||0;cursor.continue();}};
      tx.oncomplete=()=>resolve({count,bytes});tx.onerror=tx.onabort=()=>reject(Error('Не удалось прочитать кэш'));
    });
  }
  async function clear() {
    const db=await open(); if(!db) throw Error('Кэш недоступен');
    return new Promise((resolve,reject)=>{
      const tx=db.transaction(STORE,'readwrite');tx.objectStore(STORE).clear();
      tx.oncomplete=()=>resolve();tx.onerror=tx.onabort=()=>reject(Error('Не удалось очистить кэш'));
    });
  }
  return {key,get,put,trim,stats,clear};
})();
