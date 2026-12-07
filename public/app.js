'use strict';
(()=>{
const e=id=>document.getElementById(id),t=e('text-input'),f=e('file-input'),fileName=e('file-name'),count=e('text-count'),voice=e('voice'),rate=e('rate'),rateLabel=e('rate-label'),play=e('play-button'),download=e('download-button'),playLabel=e('play-label'),icon=e('play-icon'),panel=e('playback'),bar=e('progress-bar'),fill=e('progress-fill'),status=e('status'),stopButton=e('stop-button'),error=e('error'),connection=e('connection');
const audio=new Audio();let chunks=[],next=0,active=false,paused=false,running=false,token=0,controller=null,url=null,downloading=false;
const icons={play:'<path d="M8 5.5v13l10-6.5z"/>',pause:'<path d="M7 5h4v14H7zm6 0h4v14h-4z"/>',wait:'<path d="M12 3a9 9 0 1 0 9 9h-2a7 7 0 1 1-7-7z"/>'};
function mode(v){playLabel.textContent={play:'Слушать',pause:'Пауза',resume:'Продолжить',wait:'Подготовка…'}[v];icon.innerHTML=icons[v==='pause'?'pause':v==='wait'?'wait':'play'];play.disabled=v==='wait';}
function err(message){error.textContent=message;error.hidden=!message;}
function counter(){count.textContent=t.value.length.toLocaleString('ru-RU')+' символов';play.disabled=!t.value.trim();download.disabled=!t.value.trim();}
function progress(v){const pct=Math.round(Math.min(1,Math.max(0,v))*100);fill.style.width=pct+'%';bar.setAttribute('aria-valuenow',String(pct));}
function clearAudio(){audio.pause();audio.removeAttribute('src');audio.load();if(url){URL.revokeObjectURL(url);url=null;}}
function stop(){token++;controller?.abort();controller=null;clearAudio();active=false;paused=false;running=false;downloading=false;chunks=[];next=0;panel.hidden=true;progress(0);mode('play');counter();}
function markdown(source){return source.replace(/^---\s*\n[\s\S]*?\n---\s*\n/,'').replace(/```[\s\S]*?```/g,' ').replace(/!\[([^\]]*)\]\([^)]*\)/g,'$1').replace(/\[([^\]]+)\]\([^)]*\)/g,'$1').replace(/^\s{0,3}#{1,6}\s+/gm,'').replace(/^\s*>\s?/gm,'').replace(/^\s*[-*+]\s+/gm,'').replace(/\*\*|__|~/g,'').replace(/`([^`]+)`/g,'$1');}
function split(text){let rest=text.replace(/\r\n?/g,'\n').trim();const result=[];while(rest.length){if(rest.length<=2000){result.push(rest);break;}const c=rest.slice(0,2001);let cut=-1;for(const match of c.matchAll(/[.!?…][\s\n]+|\n\s*\n|[;:,]\s+|\s+/g)){let pos=match.index+match[0].length;if(pos>2000)break;if(pos>1000)cut=pos;}if(cut<1)cut=2000;result.push(rest.slice(0,cut).trim());rest=rest.slice(cut).trimStart();}return result.filter(Boolean);}
async function synthesize(part,signal){const response=await fetch('./api/tts',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:part,voice:voice.value,rate:Number(rate.value)}),signal});if(!response.ok){let detail='Сервис озвучивания недоступен (HTTP '+response.status+').';try{const body=await response.json();if(typeof body.detail==='string')detail=body.detail;}catch{}throw Error(detail);}const blob=await response.blob();if(!blob.size||blob.type.includes('json'))throw Error('Пустой ответ сервера. Попробуйте другой голос.');return blob;}
async function nextChunk(id){if(running||!active||id!==token)return;running=true;try{while(active&&id===token&&next<chunks.length){status.textContent='Фрагмент '+(next+1)+' из '+chunks.length;mode('wait');controller=new AbortController();const audioBlob=await synthesize(chunks[next],controller.signal);const nextUrl=URL.createObjectURL(audioBlob);if(id!==token||!active){URL.revokeObjectURL(nextUrl);return;}clearAudio();url=nextUrl;audio.src=url;mode('pause');await audio.play();await new Promise((resolve,reject)=>{function clear(){audio.removeEventListener('ended',ended);audio.removeEventListener('error',failure);controller?.signal.removeEventListener('abort',abort);}function ended(){clear();resolve();}function failure(){clear();reject(Error('Не удалось воспроизвести аудио.'));}function abort(){clear();resolve();}audio.addEventListener('ended',ended,{once:true});audio.addEventListener('error',failure,{once:true});controller?.signal.addEventListener('abort',abort,{once:true});if(id!==token){clear();resolve();}});if(!active||id!==token)return;next++;progress(next/chunks.length);}if(active&&id===token){stop();status.textContent='Готово';}}catch(ex){if(id===token&&ex.name!=='AbortError'){const message=ex instanceof Error?ex.message:'Не удалось озвучить текст.';stop();err(message+' Проверь интернет и повтори попытку.');}}finally{running=false;}}
async function saveMp3(){
  const raw=t.value.trim();if(!raw)return;if(raw.length>200000){err('Максимальный размер текста — 200 000 символов.');return;}
  stop();err('');const prepared=fileName.dataset.uploaded?.toLowerCase().endsWith('.md')?markdown(raw):raw;const parts=split(prepared);if(!parts.length){err('В документе нет текста для озвучивания.');return;}
  const id=token;downloading=true;download.disabled=true;play.disabled=true;panel.hidden=false;progress(0);
  const buffers=[];
  try{
    for(let i=0;i<parts.length;i++){
      if(id!==token)return;
      status.textContent='Создаём MP3: '+(i+1)+' из '+parts.length;
      controller=new AbortController();
      const blob=await synthesize(parts[i],controller.signal);
      if(id!==token)return;
      buffers.push(blob);progress((i+1)/parts.length);
    }
    // MPEG audio segments are joined into one downloadable MP3. Some
    // decoders may introduce short gaps at segment boundaries.
    const combined=new Blob(buffers,{type:'audio/mpeg'});
    const downloadUrl=URL.createObjectURL(combined);
    const a=document.createElement('a');a.href=downloadUrl;
    const stem=(fileName.dataset.uploaded||'speech').replace(/\\.(txt|md)$/i,'').replace(/[^a-zA-Z0-9а-яА-ЯёЁ_-]/g,'_').slice(0,70)||'speech';
    a.download=stem+'.mp3';document.body.appendChild(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(downloadUrl),60000);
    status.textContent='MP3 подготовлен';
  }catch(ex){if(id===token&&ex.name!=='AbortError'){const message=ex instanceof Error?ex.message:'Ошибка создания MP3.';err(message+' Попробуй ещё раз.');status.textContent='Не удалось создать MP3';}}
  finally{if(id===token){downloading=false;download.disabled=!t.value.trim();play.disabled=!t.value.trim();controller=null;}}
}
function start(){const text=t.value.trim();if(!text)return;if(text.length>200000){err('Максимальный размер текста — 200 000 символов.');return;}err('');stop();const prepared=fileName.dataset.uploaded?.endsWith('.md')?markdown(text):text;chunks=split(prepared);if(!chunks.length){err('В документе нет текста для чтения.');return;}active=true;panel.hidden=false;progress(0);nextChunk(token);}
download.addEventListener('click',()=>{if(!downloading)saveMp3();});
play.addEventListener('click',()=>{if(downloading)return;if(!active){start();return;}if(paused){paused=false;audio.play().then(()=>mode('pause')).catch(()=>err('Не удалось продолжить воспроизведение.'));}else{paused=true;audio.pause();mode('resume');}});
stopButton.addEventListener('click',stop);
audio.addEventListener('timeupdate',()=>{if(active&&audio.duration&&Number.isFinite(audio.duration))progress((next+audio.currentTime/audio.duration)/chunks.length);});
t.addEventListener('input',()=>{if(active||downloading)stop();counter();});
voice.addEventListener('change',()=>{if(active||downloading)stop();});
rate.addEventListener('input',()=>{const n=Number(rate.value);rateLabel.textContent=n===0?'Обычная':(n>0?'+':'')+n+'%';if(active||downloading)stop();});
f.addEventListener('change',async()=>{const file=f.files?.[0];if(!file)return;if(!/\.(txt|md)$/i.test(file.name)){err('Поддерживаются только файлы TXT и MD.');f.value='';return;}if(file.size>1048576){err('Файл слишком большой (максимум 1 МБ).');f.value='';return;}try{stop();t.value=await file.text();fileName.textContent=file.name;fileName.dataset.uploaded=file.name;counter();err('');}catch{err('Не удалось открыть файл.');}finally{f.value='';}});
window.addEventListener('online',()=>connection.textContent='Онлайн-озвучивание');window.addEventListener('offline',()=>connection.textContent='Нет интернета');if(!navigator.onLine)connection.textContent='Нет интернета';
if('serviceWorker' in navigator)window.addEventListener('load',()=>navigator.serviceWorker.register('./service-worker.js').catch(()=>{}));counter();
})();
