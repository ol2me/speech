'use strict';
(()=>{
const e=id=>document.getElementById(id);
const t=e('text-input'),f=e('file-input'),fileName=e('file-name'),count=e('text-count'),voice=e('voice'),rate=e('rate'),rateLabel=e('rate-label'),play=e('play-button'),download=e('download-button'),playLabel=e('play-label'),icon=e('play-icon'),panel=e('playback'),bar=e('progress-bar'),fill=e('progress-fill'),status=e('status'),stopButton=e('stop-button'),error=e('error'),connection=e('connection');
const audio=new Audio(),cache=window.SpeechAudioCache || null;
let chunks=[],next=0,active=false,paused=false,running=false,token=0,controllers=new Set(),url=null,downloading=false,localSave=false,sileroVersion='';
const icons={play:'<path d="M8 5.5v13l10-6.5z"/>',pause:'<path d="M7 5h4v14H7zm6 0h4v14h-4z"/>',wait:'<path d="M12 3a9 9 0 1 0 9 9h-2a7 7 0 1 1-7-7z"/>'};
function mode(v){playLabel.textContent={play:'Слушать',pause:'Пауза',resume:'Продолжить',wait:'Подготовка…'}[v];icon.innerHTML=icons[v==='pause'?'pause':v==='wait'?'wait':'play'];play.disabled=v==='wait';}
function err(message){error.textContent=message;error.hidden=!message;}
function counter(){count.textContent=t.value.length.toLocaleString('ru-RU')+' символов';play.disabled=!t.value.trim()||downloading;download.disabled=!t.value.trim()||downloading;}
function progress(v){const pct=Math.round(Math.min(1,Math.max(0,v))*100);fill.style.width=pct+'%';bar.setAttribute('aria-valuenow',String(pct));}
function clearAudio(){audio.pause();audio.removeAttribute('src');audio.load();if(url){URL.revokeObjectURL(url);url=null;}}
function stop(){token++;for(const controller of controllers)controller.abort();controllers.clear();clearAudio();active=false;paused=false;running=false;downloading=false;chunks=[];next=0;panel.hidden=true;progress(0);mode('play');counter();}
function markdown(source){return source.replace(/^---\s*\n[\s\S]*?\n---\s*\n/,'').replace(/```[\s\S]*?```/g,' ').replace(/!\[([^\]]*)\]\([^)]*\)/g,'$1').replace(/\[([^\]]+)\]\([^)]*\)/g,'$1').replace(/^\s{0,3}#{1,6}\s+/gm,'').replace(/^\s*>\s?/gm,'').replace(/^\s*[-*+]\s+/gm,'').replace(/\*\*|__|~/g,'').replace(/`([^`]+)`/g,'$1');}
function split(text){let rest=text.replace(/\r\n?/g,'\n').trim();const result=[];while(rest.length){if(rest.length<=2000){result.push(rest);break;}const c=rest.slice(0,2001);let cut=-1;for(const match of c.matchAll(/[.!?…][\s\n]+|\n\s*\n|[;:,]\s+|\s+/g)){const pos=match.index+match[0].length;if(pos>2000)break;if(pos>1000)cut=pos;}if(cut<1)cut=2000;result.push(rest.slice(0,cut).trim());rest=rest.slice(cut).trimStart();}return result.filter(Boolean);}
function selectedVoice(){return voice.value;}
function snapshot(){const v=selectedVoice(),provider=v.startsWith('silero:')?'silero':v.startsWith('piper:')?'piper':v.startsWith('kokoro:')?'kokoro':'edge';return {voice:v,rate:Number(rate.value),provider,style:e('speech-style').value,sample_rate:Number(e('sample-rate').value),pause_ms:Math.max(0,Math.min(2000,Number(e('paragraph-pause').value)||0)),auto_stress:e('auto-stress').checked,auto_yo:e('auto-yo').checked,bible:e('bible-refs').checked,dictionary:e('dictionary').value};}
function prepareSpeech(text,opts){
 if(opts.provider!=='silero'||opts.style==='ssml')return text;
 if(!window.SpeechText)throw Error('Модуль обработки текста не загружен. Обнови страницу.');
 // Apply exact user rules first, then expand remaining references.
 const out=window.SpeechText.applyDictionary(text,opts.dictionary);
 return opts.bible?window.SpeechText.expand(out):out;
}
function studioParts(text,opts){
 if(opts.provider!=='silero')return split(text);
 if(opts.style==='ssml'){if(text.length>2500)throw Error('SSML: максимум 2500 символов за блок.');return [text];}
 const paragraphs=text.split(/\n\s*\n/).filter(p=>p.trim());
 return paragraphs.flatMap(p=>split(prepareSpeech(p,opts)).map((part,i,a)=>({text:part,pause: i===a.length-1 && opts.style==='speech'?opts.pause_ms:0})));
}
function partText(part){return typeof part==='string'?part:part.text;}

async function requestAudio(part,signal,opts){
  const endpoint=opts.provider==='edge'?'./api/tts':'./api/'+opts.provider;
  const body={text:partText(part),voice:opts.voice,rate:opts.rate};
  if(opts.provider==='silero')Object.assign(body,{sample_rate:opts.sample_rate,pause_ms:part.pause||0,ssml:opts.style==='ssml',auto_stress:opts.auto_stress,auto_yo:opts.auto_yo});
  const response=await fetch(endpoint,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),signal});
  if(!response.ok){let detail='Сервис озвучивания недоступен (HTTP '+response.status+').';try{const json=await response.json();if(typeof json.detail==='string')detail=json.detail;}catch{}throw Error(detail);}
  const blob=await response.blob();if(!blob.size)throw Error('Сервис не вернул аудио.');
  return blob;
}
async function synthesize(part,signal,opts){
  // Audio caching is optional: unavailable IndexedDB, Web Crypto, a stale
  // service worker or a failed cache script must never break speech output.
  let id=null;
  if(cache){
    try{
      id=await cache.key(JSON.stringify(part),opts.provider==='silero'?opts.voice+':'+sileroVersion+':studio-v1:'+JSON.stringify([opts.sample_rate,opts.style,opts.auto_stress,opts.auto_yo]):opts.voice,opts.rate);
      if(signal?.aborted)throw new DOMException('Aborted','AbortError');
      const stored=await cache.get(id);
      if(stored&&!opts.force)return stored;
    }catch(ex){
      if(signal?.aborted)throw ex;
      id=null;
    }
  }
  if(signal?.aborted)throw new DOMException('Aborted','AbortError');
  const blob=await requestAudio(part,signal,opts);
  if(signal?.aborted)throw new DOMException('Aborted','AbortError');
  if(cache && id){
    try{await cache.put(id,blob);}catch{/* Best-effort cache only. */}
  }
  return blob;
}
function managedController(){const controller=new AbortController();controllers.add(controller);return controller;}
function release(controller){controllers.delete(controller);}
async function nextChunk(id,opts){
 if(running||!active||id!==token)return;running=true;
 try{
  while(active&&id===token&&next<chunks.length){
   status.textContent='Фрагмент '+(next+1)+' из '+chunks.length;mode('wait');
   const controller=managedController();let blob;
   try{blob=await synthesize(chunks[next],controller.signal,opts);}finally{release(controller);}
   if(id!==token||!active)return;
   clearAudio();url=URL.createObjectURL(blob);audio.src=url;mode('pause');
   await audio.play();
   await new Promise((resolve,reject)=>{
    const end=()=>{cleanup();resolve();},failure=()=>{cleanup();reject(Error('Не удалось воспроизвести аудио.'));},abort=()=>{cleanup();resolve();};
    function cleanup(){audio.removeEventListener('ended',end);audio.removeEventListener('error',failure);audio.removeEventListener('abort',abort);}
    audio.addEventListener('ended',end,{once:true});audio.addEventListener('error',failure,{once:true});audio.addEventListener('abort',abort,{once:true});
    if(id!==token)abort();
   });
   if(!active||id!==token)return;next++;progress(next/chunks.length);
  }
  if(active&&id===token){stop();status.textContent='Готово';}
 }catch(ex){if(id===token&&ex.name!=='AbortError'){const message=ex instanceof Error?ex.message:'Не удалось озвучить текст.';stop();err(message+(opts.provider==='edge'?' Проверь интернет и повтори попытку.':' Проверь локальный сервер и повтори попытку.'));}}finally{running=false;}
}
function exportFilename(text, date=new Date()){
 const pad=n=>String(n).padStart(2,'0');
 const prefix=String(date.getFullYear())+pad(date.getMonth()+1)+pad(date.getDate());
 const words=(text.match(/[\p{L}\p{N}]+(?:[-’'][\p{L}\p{N}]+)*/gu)||[]).slice(0,2);
 const name=words.join(' ').replace(/[^\p{L}\p{N}_ -]/gu,'').slice(0,90).trim()||'speech';
 return prefix+'-'+name+'.mp3';
}
async function saveMp3(){
 const raw=t.value.trim();if(!raw)return;if(raw.length>200000){err('Максимальный размер текста — 200 000 символов.');return;}
 stop();err('');const prepared=fileName.dataset.uploaded?.toLowerCase().endsWith('.md')?markdown(raw):raw;
 const opts=snapshot();let parts;try{parts=studioParts(prepared,opts);}catch(ex){err(ex.message);return;}if(!parts.length){err('В документе нет текста для озвучивания.');return;}
 const id=token,output=new Array(parts.length),started=performance.now();
 downloading=true;counter();panel.hidden=false;progress(0);
 let cursor=0,completed=0,failed=null;
 async function worker(){
  while(id===token&&!failed){
   const index=cursor++;
   if(index>=parts.length)return;
   const controller=managedController();
   try{
    const blob=await synthesize(parts[index],controller.signal,opts);
    if(id!==token)return;
    output[index]=blob;completed++;
    const remaining=Math.ceil((performance.now()-started)/1000/completed*(parts.length-completed));status.textContent='Готово '+completed+' из '+parts.length+' • примерно '+remaining+' сек. осталось';
    progress(completed/parts.length);
   }catch(ex){
    if(id===token&&!failed){failed=ex;for(const c of controllers){if(c!==controller)c.abort();}}
    return;
   }finally{release(controller);}
  }
 }
 try{
  // Limit concurrency: unofficial Edge TTS frequently rejects bursts.
  await Promise.all(Array.from({length:Math.min(opts.provider==='edge'?2:1,parts.length)},()=>worker()));
  if(id!==token)return;
  if(failed)throw failed;
  // MP3 chunks are concatenated in original text order. Cached chunks
  // survive failures and are reused on the next click.
  const combined=new Blob(output,{type:'audio/mpeg'});
  const filename=exportFilename(prepared);
  if(localSave){
   status.textContent='Сохраняем MP3…';
   const controller=managedController();
   try{
    const response=await fetch('./api/save-local?filename='+encodeURIComponent(filename),{method:'POST',headers:{'Content-Type':'audio/mpeg','X-Speech-Local-Save':'1'},body:combined,signal:controller.signal});
    if(!response.ok)throw Error('Не удалось сохранить MP3 на компьютер (HTTP '+response.status+').');
    const saved=await response.json();
    if(id!==token)return;
    status.textContent='Файл сохранён: '+saved.filename+' • '+(combined.size/1048576).toFixed(1)+' МБ • Полный путь: '+saved.path;
    refreshLibrary();
   }finally{release(controller);}
  }else{
   const link=URL.createObjectURL(combined);
   const a=document.createElement('a');a.href=link;a.download=filename;document.body.appendChild(a);a.click();a.remove();
   setTimeout(()=>URL.revokeObjectURL(link),60000);
   status.textContent='MP3 передан браузеру: '+filename+'. Проверь папку загрузок или выбранное место сохранения.';
  }
  if(cache)cache.trim().catch(()=>{});
 }catch(ex){
  if(id===token&&ex.name!=='AbortError'){
   const message=ex instanceof Error?ex.message:'Ошибка создания MP3.';
   err(message+' Уже озвученные части сохранены. Нажми «Скачать MP3» снова для продолжения.');
   status.textContent='Озвучено '+completed+' из '+parts.length;
  }
 }finally{if(id===token){downloading=false;counter();}}
}
function start(){
 const text=t.value.trim();if(!text)return;if(text.length>200000){err('Максимальный размер текста — 200 000 символов.');return;}
 err('');stop();const prepared=fileName.dataset.uploaded?.toLowerCase().endsWith('.md')?markdown(text):text;
 try{chunks=studioParts(prepared,snapshot());}catch(ex){err(ex.message);return;}if(!chunks.length){err('В документе нет текста для чтения.');return;}
 active=true;panel.hidden=false;progress(0);nextChunk(token,snapshot());
}
download.addEventListener('click',()=>{if(!downloading)saveMp3();});
play.addEventListener('click',()=>{
 if(downloading)return;if(!active){start();return;}
 if(paused){paused=false;audio.play().then(()=>mode('pause')).catch(()=>err('Не удалось продолжить воспроизведение.'));}
 else{paused=true;audio.pause();mode('resume');}
});
stopButton.addEventListener('click',stop);
audio.addEventListener('timeupdate',()=>{if(active&&audio.duration&&Number.isFinite(audio.duration))progress((next+audio.currentTime/audio.duration)/chunks.length);});
t.addEventListener('input',()=>{if(active||downloading)stop();counter();});
function updateEngineLabels(){
 const provider=snapshot().provider;
 const local=provider!=='edge';
 e('studio-settings').hidden=provider!=='silero';
 e('engine-label').textContent=provider==='silero'?'Silero TTS '+sileroVersion.replace('v','').replace('_ru','').replace('_','.'):provider==='piper'?'Piper TTS':provider==='kokoro'?'Kokoro-RU (эксперимент)':'Microsoft Edge TTS';
 e('privacy-note').textContent=local?'Текст обрабатывается на твоём компьютере. Интернет для озвучивания не требуется.':'При нажатии «Слушать» или «Скачать MP3» текст отправляется через сервер в Microsoft для озвучивания. Требуется интернет.';
 connection.textContent=local?'Локальная озвучка':navigator.onLine?'Онлайн-озвучивание':'Нет интернета';
}
voice.addEventListener('change',()=>{if(active||downloading)stop();updateEngineLabels();savePreferences();});
rate.addEventListener('input',()=>{const n=Number(rate.value);rateLabel.textContent=n===0?'Обычная':(n>0?'+':'')+n+'%';if(active||downloading)stop();savePreferences();});
f.addEventListener('change',async()=>{const file=f.files?.[0];if(!file)return;if(!/\.(txt|md)$/i.test(file.name)){err('Поддерживаются только файлы TXT и MD.');f.value='';return;}if(file.size>1048576){err('Файл слишком большой (максимум 1 МБ).');f.value='';return;}try{stop();t.value=await file.text();fileName.textContent=file.name;fileName.dataset.uploaded=file.name;counter();err('');}catch{err('Не удалось открыть файл.');}finally{f.value='';}});
window.addEventListener('online',updateEngineLabels);
window.addEventListener('offline',updateEngineLabels);
updateEngineLabels();
fetch('./api/engines',{cache:'no-store'}).then(r=>{if(!r.ok)throw Error('HTTP '+r.status);return r.json();}).then(config=>{
 localSave=config?.local_save===true && ['127.0.0.1','localhost','[::1]'].includes(location.hostname);
 if(localSave){e('library-panel').hidden=false;refreshLibrary();e('models-online-note').hidden=true;updateSileroFileControls();e('updates-check').hidden=false;refreshModels();refreshUpdates(false);}else{e('silero-source').disabled=true;e('models-refresh').hidden=true;}
 if(config?.piper){
  const opt=document.createElement('option');opt.value='piper:ru';opt.textContent='Piper · русский (офлайн)';voice.appendChild(opt);
 }
 if(config?.silero){
  sileroVersion=config.silero_version||'v5_5_ru';
  for(const [id,label] of [['xenia','Ксения (Xenia)'],['kseniya','Ксения (Kseniya)'],['baya','Бая'],['aidar','Айдар'],['eugene','Евгений']]){
   const opt=document.createElement('option');opt.value='silero:'+id;opt.textContent='Silero · '+label+' (офлайн)';voice.appendChild(opt);
  }
 }
 if(config?.kokoro){
  for(const [id,label] of [['sveta','Света'],['masha','Маша'],['dima','Дима']]){
   const opt=document.createElement('option');opt.value='kokoro:'+id;opt.textContent='Kokoro · '+label+' (офлайн)';voice.appendChild(opt);
  }
 }
 restoreVoice();updateEngineLabels();
}).catch(()=>{if(['127.0.0.1','localhost','[::1]'].includes(location.hostname))err('Не удалось загрузить локальные голоса. Проверь /api/engines и консоль сервера.');});
const studioDefaults={"speech-style":"speech","sample-rate":"48000","paragraph-pause":"500","auto-stress":true,"auto-yo":true,"bible-refs":true,"dictionary":"Иегова=Иег+ова\nИсаия=Ис+аия\nАввакум=Аввак+ум\nСофония=Соф+ония\nМалахия=Малах+ия\nЕкклесиаст=Екклеси+аст\nАвраам=Авра+ам\nИсаак=Иса+ак\nИаков=И+аков\nИеремия=Иерем+ия","rate":"0"};
const prefIds=Object.keys(studioDefaults);
function savePreferences(){try{const prefs={voice:voice.value,profileVersion:2};for(const id of prefIds){const el=e(id);prefs[id]=el.type==='checkbox'?el.checked:el.value;}localStorage.setItem('speech.studio',JSON.stringify(prefs));}catch{}}
let prefs={};try{prefs=JSON.parse(localStorage.getItem('speech.studio')||'{}')||{};}catch{}
// One-time migration: replace the old empty/default profile, preserve custom dictionary and voice.
if(prefs.profileVersion!==2){const custom=typeof prefs.dictionary==='string'?prefs.dictionary.trim():'';prefs={...prefs,...studioDefaults,dictionary:custom||studioDefaults.dictionary,profileVersion:2};try{localStorage.setItem('speech.studio',JSON.stringify(prefs));}catch{}}
for(const id of prefIds){const el=e(id);if(Object.hasOwn(prefs,id)){if(el.type==='checkbox')el.checked=!!prefs[id];else el.value=prefs[id];}if(id!=='rate')el.addEventListener('change',()=>{if(active||downloading)stop();savePreferences();});}
function restoreVoice(){if([...voice.options].some(o=>o.value===prefs.voice))voice.value=prefs.voice;else if([...voice.options].some(o=>o.value==='silero:xenia'))voice.value='silero:xenia';}
e('reset-studio').addEventListener('click',()=>{if(active||downloading)stop();for(const [id,value] of Object.entries(studioDefaults)){const el=e(id);if(el.type==='checkbox')el.checked=value;else el.value=value;}rateLabel.textContent='Обычная';savePreferences();});
restoreVoice();rateLabel.textContent=Number(rate.value)===0?'Обычная':(Number(rate.value)>0?'+':'')+rate.value+'%';
function currentParagraph(){
 if(t.selectionStart!==t.selectionEnd)return t.value.slice(t.selectionStart,t.selectionEnd).trim();
 const left=t.value.slice(0,t.selectionStart),right=t.value.slice(t.selectionStart);
 return ((left.split(/\n\s*\n/).at(-1)||'')+(right.split(/\n\s*\n/)[0]||'')).trim();
}
function preview(force){
 if(snapshot().provider!=='silero')return;
 const text=currentParagraph();if(!text){err('Выбери абзац.');return;}
 stop();err('');const opts={...snapshot(),force};try{chunks=studioParts(text,opts);}catch(ex){err(ex.message);return;}
 if(!chunks.length)return;active=true;panel.hidden=false;nextChunk(token,opts);
}
e('dictionary-export').addEventListener('click',()=>{
 try{window.SpeechText.dictionary(e('dictionary').value);const url=URL.createObjectURL(new Blob([e('dictionary').value],{type:'text/plain;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='speech-dictionary.txt';a.click();setTimeout(()=>URL.revokeObjectURL(url),30000);}catch(ex){err(ex.message);}
});
e('dictionary-import').addEventListener('change',async event=>{
 const file=event.target.files?.[0];if(!file)return;
 try{if(file.size>200000)throw Error('Словарь слишком большой.');const incoming=window.SpeechText.dictionary((await file.text()).replace(/^\uFEFF/,''));const existing=window.SpeechText.dictionary(e('dictionary').value);for(const [key,val] of incoming)existing.set(key,val);if(existing.size>1000)throw Error('Не более 1000 правил.');if(active||downloading)stop();e('dictionary').value=[...existing.values()].map(([k,v])=>k+'='+v).join('\n');savePreferences();e('dictionary-message').textContent='Импортировано правил: '+incoming.size+'. Совпадающие правила обновлены.';err('');}catch(ex){err(ex.message);}finally{event.target.value='';}
});
e('preview-prepared').addEventListener('click',()=>{
 try{const opts=snapshot();const raw=currentParagraph()||t.value.trim();e('prepared-text').textContent=prepareSpeech(raw,opts)||'Вставь текст.';e('prepared-panel').hidden=false;}catch(ex){err(ex.message);}
});
e('preview-paragraph').addEventListener('click',()=>preview(false));
e('regenerate-paragraph').addEventListener('click',()=>preview(true));
async function libraryRequest(action='',method='GET'){
 const response=await fetch('./api/library'+action,{method,headers:{'X-Speech-Local-Save':'1'},cache:'no-store'});
 if(!response.ok){let message='Ошибка управления файлами (HTTP '+response.status+').';try{const data=await response.json();if(typeof data.detail==='string')message=data.detail;}catch{}throw Error(message);}
 return response.json();
}
async function refreshLibrary(){
 if(!localSave)return;
 try{
  const data=await libraryRequest();
  e('library-directory').textContent=data.directory;
  const list=e('library-items');list.replaceChildren();
  if(!data.items.length){list.textContent='В этой папке пока нет MP3.';return;}
  for(const item of data.items){
   const row=document.createElement('div');row.className='library-item';
   const title=document.createElement('strong');title.textContent=item.filename;
   const meta=document.createElement('span');meta.textContent=new Date(item.modified*1000).toLocaleString('ru-RU')+' · '+(item.size/1048576).toFixed(1)+' МБ';
   row.append(title,meta);list.append(row);
  }
 }catch(ex){e('library-message').textContent=ex.message;}
}
async function libraryAction(action){
 const buttons=[e('library-choose'),e('library-open'),e('library-reset')];buttons.forEach(b=>b.disabled=true);
 e('library-message').textContent=action==='/choose'?'Выбери папку в системном окне…':'';
 try{await libraryRequest(action,'POST');e('library-message').textContent='';await refreshLibrary();}
 catch(ex){e('library-message').textContent=ex.message;}
 finally{buttons.forEach(b=>b.disabled=false);}
}
e('library-choose').addEventListener('click',()=>libraryAction('/choose'));
e('library-open').addEventListener('click',()=>libraryAction('/open'));
e('library-reset').addEventListener('click',()=>libraryAction('/reset'));
e('library-refresh').addEventListener('click',refreshLibrary);
let modelTimer, choosingSilero=false, sileroPresent=false;
async function modelRequest(path='',method='GET'){
 const response=await fetch('./api/models'+path,{method,headers:{'X-Speech-Local-Save':'1'},cache:'no-store'});
 if(!response.ok){let message='Ошибка менеджера моделей (HTTP '+response.status+').';try{const data=await response.json();if(typeof data.detail==='string')message=data.detail;}catch{}throw Error(message);}
 return response.json();
}
async function refreshModels(){
 clearTimeout(modelTimer);
 try{
  const data=await modelRequest(),list=e('model-items');list.replaceChildren();
  const running=data.job.state==='running';
  sileroPresent=data.models.some(item=>item.id==='silero'&&item.model_present&&item.filename==='v5_6_ru.pt');
  e('silero-choose-file').disabled=running||choosingSilero;
  if(sileroPresent&&!choosingSilero)e('silero-file-status').textContent='Модель v5_6_ru.pt уже находится в папке Speech.';
  for(const item of data.models){
   const row=document.createElement('div');row.className='library-item';
   const title=document.createElement('strong');title.textContent=item.id==='silero'?'Silero TTS':item.id==='kokoro'?'Kokoro-RU · эксперимент':'Piper TTS';
   const detail=document.createElement('span');detail.textContent=(item.ready?'Установлен':item.model_present?'Нужны зависимости':'Модель не установлена')+' · '+(item.bytes/1048576).toFixed(1)+' МБ · '+item.filename+(item.missing.length?' · Нет: '+item.missing.join(', '):'');
   row.append(title,detail);
   if(!item.ready){const button=document.createElement('button');button.type='button';button.className='download';button.textContent='Установить';button.disabled=running;button.addEventListener('click',async()=>{if(item.id==='silero'&&e('silero-source').value==='manual'&&!sileroPresent){e('silero-file-status').textContent='Сначала нажми «Выбрать файл .pt».';e('silero-choose-file').focus();return;}if(!confirm(item.id==='kokoro'?'Установить экспериментальный Kokoro-RU? Нужен Python 3.12 и дополнительное место на диске. Silero не изменится. Условия модели: https://huggingface.co/zaakirio/kokoro-ru':'Установить модель и необходимые Python-пакеты из официальных источников? Потребуется интернет и свободное место.'))return;button.disabled=true;try{await modelRequest('/'+item.id+'/install'+(item.id==='silero'?'?source='+encodeURIComponent(e('silero-source').value):''),'POST');refreshModels();}catch(ex){e('model-message').textContent=ex.message;button.disabled=false;}});row.append(button);}
   list.append(row);
  }
  e('model-space').textContent='Свободно на диске: '+(data.free_bytes/1073741824).toFixed(1)+' ГБ';
  const job=data.job;e('model-message').textContent=job.state==='idle'?'':job.state==='done'?'Установка завершена. Перезапусти Speech для обновления списка голосов.':job.message;
  const p=e('model-progress');p.hidden=!running;if(job.total){p.max=job.total;p.value=job.received;}else p.removeAttribute('value');
  if(running)modelTimer=setTimeout(refreshModels,1500);
 }catch(ex){e('model-message').textContent=ex.message;}
}
e('models-refresh').addEventListener('click',refreshModels);
function updateSileroFileControls(){e('silero-file-controls').hidden=!localSave||e('silero-source').value!=='manual';}
e('silero-source').addEventListener('change',updateSileroFileControls);
e('silero-choose-file').addEventListener('click',async()=>{
 if(!localSave||choosingSilero)return;
 choosingSilero=true;
 const button=e('silero-choose-file'),status=e('silero-file-status');
 button.disabled=true;status.textContent='Выбери файл в системном окне. Проверяем SHA-256 перед копированием.';
 try{const data=await modelRequest('/silero/choose','POST');status.textContent='Файл проверен и импортирован: '+data.filename+' · '+(data.bytes/1048576).toFixed(1)+' МиБ. Теперь нажми «Установить» у Silero.';sileroPresent=true;}
 catch(ex){status.textContent=ex.message;}
 finally{choosingSilero=false;button.disabled=false;await refreshModels();}
});
async function refreshUpdates(check){
 const button=e('updates-check'),message=e('updates-message');
 button.disabled=true;message.textContent=check?'Проверяем GitHub…':'';
 try{
  const response=await fetch('./api/updates'+(check?'/check':''),{method:check?'POST':'GET',headers:{'X-Speech-Local-Save':'1'},cache:'no-store'});
  if(!response.ok)throw Error('HTTP '+response.status);
  const data=await response.json();
  e('updates-version').textContent='Speech '+data.version+(data.commit?' · '+data.commit.slice(0,8):'');
  const messages={archive:'Установка из архива. Для обновления нужен новый архив или Git-клон.',unsupported:'Проверка доступна для основной ветки оригинального репозитория.',modified:'Есть локальные изменения. Сохрани их перед обновлением.',ready:'Можно проверить наличие новой версии.',current:'Установлена актуальная версия.',different:'Версия в GitHub отличается от локальной. Для безопасного обновления останови сервер и используй команду ниже.',unavailable:'Не удалось проверить Git. Проверь интернет, наличие Git и доступ к GitHub.'};
  message.textContent=messages[data.state]||'Неизвестный статус';
  e('updates-command').hidden=data.state!=='different';
 }catch(ex){message.textContent='Не удалось проверить обновление: '+ex.message;}
 finally{button.disabled=false;}
}
e('updates-check').addEventListener('click',()=>refreshUpdates(true));
e('updates-copy').addEventListener('click',async()=>{try{await navigator.clipboard.writeText('git pull --ff-only origin main');e('updates-copy').textContent='Скопировано';}catch{e('updates-message').textContent='Скопируй команду вручную.';}});
async function cacheStats(){
 try{const info=await cache.stats();e('cache-info').textContent=info.count+' фрагментов · '+(info.bytes/1048576).toFixed(1)+' МиБ аудио';}
 catch{e('cache-info').textContent='Кэш недоступен';}
}
e('cache-refresh').addEventListener('click',cacheStats);
e('cache-clear').addEventListener('click',async()=>{
 if(active||downloading||running){e('maintenance-message').textContent='Сначала останови озвучивание.';return;}
 if(!confirm('Удалить временные аудиофрагменты? Сохранённые MP3 и настройки останутся.'))return;
 const b=e('cache-clear');b.disabled=true;
 try{await cache.clear();await cacheStats();e('maintenance-message').textContent='Кэш очищен.';}
 catch(ex){e('maintenance-message').textContent=ex.message;}finally{b.disabled=false;}
});
function saveJson(name,data){
 const u=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
 const a=document.createElement('a');a.href=u;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),30000);
}
e('settings-backup').addEventListener('click',()=>{
 try{
  savePreferences();
  saveJson('speech-settings.json',{format:'speech-settings-v1',studio:JSON.parse(localStorage.getItem('speech.studio')),theme:localStorage.getItem('speech.theme')||'system',palette:localStorage.getItem('speech.palette')||'violet',source:e('silero-source').value});
  e('maintenance-message').textContent='Резервная копия подготовлена.';
 }catch(ex){e('maintenance-message').textContent=ex.message;}
});
e('settings-restore').addEventListener('change',async event=>{
 const file=event.target.files?.[0];if(!file)return;
 try{
  if(file.size>500000)throw Error('Файл настроек слишком большой.');
  const data=JSON.parse(await file.text()), s=data.studio;
  if(data.format!=='speech-settings-v1'||!s||typeof s!=='object')throw Error('Неверный формат настроек.');
  const restored={profileVersion:2};
  for(const [key,def] of Object.entries(studioDefaults)){
   const value=s[key]??def;
   if(typeof value!==typeof def)throw Error('Неверное значение: '+key);
   restored[key]=value;
  }
  if(!['speech','normal','ssml'].includes(restored['speech-style']))throw Error('Неверный режим речи.');
  if(!['24000','48000'].includes(restored['sample-rate']))throw Error('Неверная частота.');
  if(!/^\d+$/.test(restored['paragraph-pause'])||Number(restored['paragraph-pause'])>2000)throw Error('Неверная пауза.');
  if(!/^-?\d+$/.test(restored.rate)||Math.abs(Number(restored.rate))>30)throw Error('Неверная скорость.');
  window.SpeechText.dictionary(restored.dictionary);
  if(typeof s.voice==='string'&&/^(ru-RU-DmitryNeural|ru-RU-SvetlanaNeural|en-US-GuyNeural|en-US-JennyNeural|piper:ru|silero:(xenia|kseniya|baya|aidar|eugene)|kokoro:(sveta|masha|dima))$/.test(s.voice))restored.voice=s.voice;
  if(!['system','light','dark'].includes(data.theme)||!['violet','blue','teal','green','rose'].includes(data.palette))throw Error('Неверное оформление.');
  if(!confirm('Заменить настройки и словарь из копии? Страница перезагрузится; несохранённый текст будет потерян.'))return;
  stop();
  localStorage.setItem('speech.studio',JSON.stringify(restored));localStorage.setItem('speech.theme',data.theme);localStorage.setItem('speech.palette',data.palette);
  if(['auto','drive','official','manual'].includes(data.source))localStorage.setItem('speech.silero-source',data.source);
  location.reload();
 }catch(ex){e('maintenance-message').textContent=ex.message;}finally{event.target.value='';}
});
try{const source=localStorage.getItem('speech.silero-source');if(['auto','drive','official','manual'].includes(source))e('silero-source').value=source;}catch{}
updateSileroFileControls();
e('silero-source').addEventListener('change',()=>{try{localStorage.setItem('speech.silero-source',e('silero-source').value);}catch{}});
e('diagnostic-export').addEventListener('click',async()=>{
 try{
  const data={format:'speech-diagnostics-v1',browser:navigator.userAgent,local:localSave,online:navigator.onLine};
  try{data.cache=await cache.stats();}catch{}
  if(localSave){const response=await fetch('./api/diagnostics',{headers:{'X-Speech-Local-Save':'1'},cache:'no-store'});if(!response.ok)throw Error('HTTP '+response.status);data.server=await response.json();}
  saveJson('speech-diagnostics.json',data);
 }catch(ex){e('maintenance-message').textContent=ex.message;}
});
const studioDialog=e('studio-dialog');
e('studio-open').addEventListener('click',()=>{
 if(snapshot().provider!=='silero')return;
 if(!studioDialog.open)studioDialog.showModal();
 document.body.classList.add('settings-visible');
});
for(const id of ['studio-close','studio-done'])e(id).addEventListener('click',()=>studioDialog.close());
studioDialog.addEventListener('close',()=>{
 document.body.classList.remove('settings-visible');
 e('studio-open').focus();
});
const settingsDialog=e('settings-dialog'),settingsTabs=[...settingsDialog.querySelectorAll('[role=tab]')];
function selectSettingsTab(tab,focus=false){
 for(const item of settingsTabs){const selected=item===tab;item.setAttribute('aria-selected',String(selected));item.tabIndex=selected?0:-1;e(item.getAttribute('aria-controls')).hidden=!selected;}
 if(focus)tab.focus();
}
for(const tab of settingsTabs){
 tab.addEventListener('click',()=>selectSettingsTab(tab));
 tab.addEventListener('keydown',event=>{
  const i=settingsTabs.indexOf(tab),keys={ArrowLeft:(i+2)%3,ArrowUp:(i+2)%3,ArrowRight:(i+1)%3,ArrowDown:(i+1)%3,Home:0,End:2};
  if(Object.hasOwn(keys,event.key)){event.preventDefault();selectSettingsTab(settingsTabs[keys[event.key]],true);}
 });
}
e('settings-open').addEventListener('click',()=>{
 e('appearance').open=false;
 if(!settingsDialog.open)settingsDialog.showModal();
 document.body.classList.add('settings-visible');
 if(localSave)refreshModels();
 cacheStats();
});
e('settings-close').addEventListener('click',()=>settingsDialog.close());
settingsDialog.addEventListener('close',()=>{document.body.classList.remove('settings-visible');e('settings-open').focus();});
cacheStats();
if('serviceWorker' in navigator)window.addEventListener('load',()=>navigator.serviceWorker.register('./service-worker.js').catch(()=>{}));
counter();
})();
