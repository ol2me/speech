'use strict';
(function(root){
const books = [["Бытие","Быт"],["Исход","Исх"],["Левит","Лев"],["Числа","Чис"],["Второзаконие","Втор"],["Иисус Навин","Нав","Иис Нав"],["Судьи","Суд"],["Руфь","Руф"],["Первая книга Самуила","1 Сам","1 Цар"],["Вторая книга Самуила","2 Сам","2 Цар"],["Первая книга Царей","1 Царей","3 Цар"],["Вторая книга Царей","2 Царей","4 Цар"],["Первая книга Летописи","1 Лет","1 Пар"],["Вторая книга Летописи","2 Лет","2 Пар"],["Эздра","Эзд","Езд"],["Неемия","Неем","Не"],["Эсфирь","Эсф","Есф"],["Иов"],["Псалмы","Пс","Псалом","Псал"],["Притчи","Прит","Пр"],["Экклезиаст","Эккл","Еккл","Екклесиаст"],["Песня песней","Песн","Песнь песней","Псн"],["Исаия","Ис","Исайя"],["Иеремия","Иер"],["Плач Иеремии","Плач","Пл"],["Иезекииль","Иез"],["Даниил","Дан"],["Осия","Ос"],["Иоиль","Иоил"],["Амос","Ам"],["Авдий","Авд"],["Иона","Ион"],["Михей","Мих"],["Наум","На"],["Аввакум","Авв"],["Софония","Соф"],["Аггей","Агг"],["Захария","Зах"],["Малахия","Мал"],["Матфея","Мф","Матф","Мт","Матвей","Матфей"],["Марка","Мк","Марк","Мр"],["Луки","Лк","Лука"],["Иоанна","Ин","Иоан","Иоанн"],["Деяния","Деян"],["Римлянам","Рим"],["Первое письмо Коринфянам","1 Кор"],["Второе письмо Коринфянам","2 Кор"],["Галатам","Гал"],["Эфесянам","Эф","Еф","Ефесянам"],["Филиппийцам","Флп","Фил"],["Колоссянам","Кол"],["Первое письмо Фессалоникийцам","1 Фес","1 Фесс"],["Второе письмо Фессалоникийцам","2 Фес","2 Фесс"],["Первое письмо Тимофею","1 Тим"],["Второе письмо Тимофею","2 Тим"],["Титу","Тит"],["Филимону","Флм"],["Евреям","Евр"],["Иакова","Иак"],["Первое письмо Петра","1 Пет","1 Пт"],["Второе письмо Петра","2 Пет","2 Пт"],["Первое письмо Иоанна","1 Ин","1 Иоан"],["Второе письмо Иоанна","2 Ин","2 Иоан"],["Третье письмо Иоанна","3 Ин","3 Иоан"],["Иуды","Иуд"],["Откровение","Отк"]];
const names=new Map();
function normalize(s){return s.toLowerCase().replace(/ё/g,'е').replace(/\./g,'').replace(/\s+/g,' ').trim();}
for(const row of books)for(const name of row)names.set(normalize(name),row[0]);
function esc(s){return s.replace(/[.*+?^$\x7b\x7d()|[\]\\]/g,ch=>'\\'+ch);}
const aliases=[...names.keys()].sort((a,b)=>b.length-a.length).map(s=>esc(s).replace(/ /g,'\\s*\\.?\\s*'));
const reference=new RegExp('(?<![\\p{L}\\p{N}])('+aliases.join('|')+')\\.?\\s+(\\d{1,3})\\s*:\\s*(\\d{1,3}(?:\\s*[-–—]\\s*\\d{1,3})?(?:\\s*,\\s*\\d{1,3}(?:\\s*[-–—]\\s*\\d{1,3})?)*)(?![\\d:])','giu');
function expand(text){
 return text.replace(reference,(whole,book,chapter,verses)=>{
  // Avoid ambiguous bare "1 Цар" / "2 Цар" between traditions.
  if(/^[12]\s*цар$/iu.test(normalize(book)))return whole;
  const name=names.get(normalize(book))||names.get(normalize(book).replace(/^(\d)(?=\p{L})/u,'$1 '));
  if(!name)return whole;
  const list=verses.split(',').map(s=>s.trim().replace(/\s*[-–—]\s*/g,' — '));
  return name+', глава '+chapter+', '+(list.length>1||list[0].includes('—')?'стихи ':'стих ')+list.join(', ');
 }).replace(/т\.\s*д\./gu,'так далее').replace(/т\.\s*е\./gu,'то есть').replace(/т\.\s*п\./gu,'тому подобное');
}
function dictionary(text){
 const map=new Map();
 for(const line of text.split(/\r?\n/)){
  if(!line.trim()||line.trim().startsWith('#'))continue;
  const i=line.indexOf('=');
  if(i<1||!line.slice(i+1).trim())throw Error('Каждое правило словаря должно иметь вид слово=замена.');
  const key=line.slice(0,i).trim();if(!key||key.length>200||line.slice(i+1).trim().length>400)throw Error('Некорректная длина правила.');
  map.set(key.toLowerCase(),[key,line.slice(i+1).trim()]);
 }
 if(map.size>1000)throw Error('Не более 1000 правил.');
 return map;
}
function applyDictionary(text,rules){
 const map=dictionary(rules);
 if(!map.size)return text;
 const pattern=[...map.values()].map(x=>x[0]).sort((a,b)=>b.length-a.length).map(esc).join('|');
 return text.replace(new RegExp('(?<![\\p{L}\\p{N}])(?:'+pattern+')(?![\\p{L}\\p{N}])','giu'),word=>map.get(word.toLowerCase())?.[1]||word);
}
const api={expand,applyDictionary,dictionary,bookCount:books.length};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.SpeechText=api;
})(globalThis);
