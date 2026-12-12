"use strict";

const $ = id => document.getElementById(id);
const alphabet = window.LETTERS;
const inverse = new Map(Object.entries(alphabet).map(([ch, code])=>[code,ch]));
const scenes = window.MESSAGES;
function el(tag, cls, value){
  const e = document.createElement(tag);
  if(cls) e.className = cls;
  if(value != null) e.textContent = value;
  return e;
}
function action(text, click){
  const b = el("button", "", text);
  b.type="button";
  b.onclick = click;
  return b;
}
const press=(b,selected)=>b.setAttribute("aria-pressed",String(selected));
const columns=n=>"repeat("+n+", minmax(0,1fr))";
const marksOnly=word=>Array.from(word,ch=>alphabet[ch]).join("");

function send(text){
  let marks="", gaps=[];
  for(const [i,word] of text.toUpperCase().split(" ").entries()){
    if(i) gaps.push(7);
    for(const [j,letter] of Array.from(word).entries()){
      if(j) gaps.push(3);
      const signal=alphabet[letter];
      if(!signal) throw Error("Invalid letter");
      marks+=signal;
      gaps.push(...Array(signal.length-1).fill(1));
    }
  }
  return {marks,gaps};
}
function plain(marks){
  return {marks,gaps:Array(marks.length-1).fill(1)};
}
function clip(signal,first,end){
  return {marks:signal.marks.slice(first,end),gaps:signal.gaps.slice(first,end-1)};
}
function pieces(signal){
  const letters=[];
  let start=0;
  for(let i=0;i<signal.marks.length;i++){
    if(signal.gaps[i]===1) continue;
    const part=signal.marks.slice(start,i+1);
    letters.push({start,end:i+1,letter:inverse.get(part) || "?",part});
    start=i+1;
  }
  return letters;
}
const lengthOf=mark=>mark==="."?1:3;
function units(signal){
  let t=0;
  for(let i=0;i<signal.marks.length;i++) t+=lengthOf(signal.marks[i])+(signal.gaps[i]||0);
  return t;
}
function dot(ch){
  const mark=el("i",ch==="."?"mark":"mark dash");
  mark.setAttribute("aria-label",ch==="."?"点":"划");
  return mark;
}
function letterCell(item){
  const cell=el("div","letter"+(item.letter==="?"?" unknown":""),item.letter);
  cell.style.gridColumn="span "+(item.end-item.start);
  cell.title=item.letter+"　"+item.part;
  return cell;
}

// A single 650 Hz oscillator. The gate ramps are inside each mark's exact duration.
let ctx, playing, revision=0, raf=0;
const lit=new Set();
function illuminate(node,cls="on"){
  if(!node) return;
  node.classList.add(cls);
  lit.add(node);
}
function unlight(){
  for(const node of lit) node.classList.remove("on","sending");
  lit.clear();
}
function silence(){
  revision++;
  cancelAnimationFrame(raf);
  unlight();
  if(playing){
    const t=ctx.currentTime;
    const {tone,gate,button,onDone}=playing;
    gate.gain.cancelScheduledValues(t);
    gate.gain.setTargetAtTime(0,t,.003);
    tone.stop(t+.019);
    if(button) press(button,false);
    playing=null;
    if(onDone) onDone();
  }
  $("stop").disabled=true;
  $("played").style.width="0";
}
async function sound(items, button, ms, onDone){
  silence();
  const run=revision;
  $("audioError").hidden=true;
  try {
    if(!ctx) ctx=new AudioContext();
    await ctx.resume();
    if(run!==revision) return;
    const tone=ctx.createOscillator(), gate=ctx.createGain();
    tone.type="sine";
    tone.frequency.value=650;
    tone.connect(gate);
    gate.connect(ctx.destination);
    const start=ctx.currentTime+.04;
    const seconds=ms/1000;
    const schedule=[];
    let tick=0;
    gate.gain.setValueAtTime(0,ctx.currentTime);
    for(const [itemIndex,item] of items.entries()){
      if(itemIndex) tick+=7;
      const {marks,gaps}=item.signal;
      for(let i=0;i<marks.length;i++){
        const from=tick, to=tick+lengthOf(marks[i]);
        const a=start+from*seconds, b=start+to*seconds;
        gate.gain.setValueAtTime(0,a);
        gate.gain.linearRampToValueAtTime(.145,a+.005);
        gate.gain.setValueAtTime(.145,b-.005);
        gate.gain.linearRampToValueAtTime(0,b);
        tick=to+(gaps[i]||0);
        schedule.push({item,i,from,to,end:tick});
      }
    }
    const finish=start+tick*seconds;
    tone.start(start);
    tone.stop(finish+.03);
    playing={tone,gate,button,onDone,schedule,ms,start,finish};
    if(button) press(button,true);
    $("stop").disabled=false;
    let k=0, previous="";
    function paint(){
      if(run!==revision) return;
      const pos=(ctx.currentTime-start)/seconds;
      if(pos>=tick){silence();return;}
      while(k+1<schedule.length && schedule[k+1].from<=pos) k++;
      const {item,i,from,to,end}=schedule[k];
      const phase=pos<from||pos>=end?"off":pos<to?"tone":"gap";
      if(previous!==k+phase){
        previous=k+phase;
        unlight();
        if(phase==="tone") {
          illuminate(item.dots?.[i]);
          illuminate(item.letters?.[i],"sending");
        }
        if(phase==="gap") illuminate(item.gaps?.[i]);
        if(item.info) $("now").textContent=item.info;
      }
      if(item.info) $("played").style.width=Math.max(0,pos/tick*100)+"%";
      raf=requestAnimationFrame(paint);
    }
    paint();
  } catch(err) {
    silence();
    $("audioError").hidden=false;
    console.error(err);
  }
}

// Both letter rows use one shared row of marks. Only the letter cuts can move.
let current, signals, scope;
function matrix(){
  const box=$("matrix");
  box.replaceChildren();
  const x=signals.A,y=signals.B;
  const sizes=current.a.split(" ").map(w=>marksOnly(w).length);
  box.style.gridTemplateColumns=sizes.map(n=>"minmax(0,"+n+"fr)").join(" ");
  const dots=[],A=[],B=[],gaps=[],diff=[];
  let cursor=0;
  for(const n of sizes){
    const block=el("div","block");
    block.style.setProperty("--ratio",n/Math.max(...sizes));
    const row=el("div","marks");
    row.style.gridTemplateColumns=columns(n);
    for(let i=cursor;i<cursor+n;i++){
      const mark=dot(x.marks[i]);
      dots.push(mark);
      row.append(mark);
      if(x.gaps[i]!==y.gaps[i]){
        diff.push(i+1);
        const line=el("i","change");
        line.style.left=((i-cursor+1)*100/n)+"%";
        line.title="第 "+(i+1)+" 声后，A 停 "+x.gaps[i]+" 拍，B 停 "+y.gaps[i]+" 拍";
        gaps[i]=line;
        row.append(line);
      }
    }
    function labels(signal,side,list){
      const letters=el("div","letters "+side);
      letters.style.gridTemplateColumns=columns(n);
      for(const segment of pieces(clip(signal,cursor,cursor+n))){
        const cell=letterCell(segment);
        letters.append(cell);
        for(let j=segment.start;j<segment.end;j++) list.push(cell);
      }
      return letters;
    }
    block.append(labels(x,"a",A),row,labels(y,"b",B));
    box.append(block);
    cursor+=n;
  }
  scope={dots,A,B,gaps,diff};
}
function idle(){
  const ms=+$("speed").value;
  const duration=s=>(units(s)*ms/1000).toFixed(2)+" 秒";
  const a=duration(signals.A),b=duration(signals.B);
  $("now").textContent=(a===b?"两版各 "+a:"A "+a+" · B "+b)+"　/　去掉分界 "+duration(signals.plain);
}
function chooseScene(index){
  silence();
  current=scenes[index];
  signals={A:send(current.a),B:send(current.b)};
  signals.plain=plain(signals.A.marks);
  matrix();
  const total=signals.A.marks.length;
  const difference=scope.diff.length;
  $("lead").textContent=current.lead;
  $("twist").textContent=current.twist;
  $("rescue").hidden=index!==0;
  $("change").textContent=current.story;
  $("marksCount").textContent=total;
  $("diffCount").textContent=difference;
  for(const side of ["A","B"]){
    $("text"+side).textContent=current[side.toLowerCase()];
    $("gloss"+side).textContent=current["gloss"+side];
    $("units"+side).textContent=units(signals[side])+" 拍";
  }
  $("explain").textContent=current.explain;
  $("compare").textContent="▶ 前 "+current.focus+" 声　A → B";
  for(const [i,button] of [...$("scenes").children].entries()) press(button,i===index);
  idle();
}
function telegram(mode,button){
  const sides=mode==="compare"?["A","B"]:[mode];
  const items=sides.map(side=>{
    const signal=mode==="compare"?clip(signals[side],0,current.focus):signals[side];
    const caption=side==="plain"?"所有间隙都停 1 拍":side+" 版　"+current[side.toLowerCase()];
    return {signal,dots:scope.dots,letters:scope[side],gaps:side==="plain"?null:scope.gaps,
      info:caption+"　/　"+units(signal)+" 拍"};
  });
  sound(items,button,+$("speed").value,idle);
}
for(const [i,s] of scenes.entries()) $("scenes").append(action(s.title,()=>chooseScene(i)));
for(const name of ["A","B","compare","plain"]){
  const button=$(name.length===1?"listen"+name:name);
  button.onclick=()=>telegram(name,button);
}
$("stop").onclick=silence;
$("speed").onchange=()=>{silence();idle();};
window.addEventListener("pagehide",silence);
chooseScene(0);

// Index every word locally. A single word occupies a string, collisions an array.
const dictionary=new Map();
for(const w of window.ENABLE.trim().toUpperCase().split("\n")){
  const sig=marksOnly(w), old=dictionary.get(sig);
  if(old===undefined) dictionary.set(sig,w);
  else if(typeof old==="string") dictionary.set(sig,[old,w]);
  else old.push(w);
}
function lookup(code){
  const entry=dictionary.get(code);
  return entry===undefined?[]:typeof entry==="string"?[entry]:entry;
}
function tape(container,marks,options){
  container.replaceChildren();
  container.style.minWidth=(marks.length*58+16)+"px";
  const dots=[],buttons=[],letters=[];
  if(options.parts){
    const labels=el("div","segments");
    labels.style.gridTemplateColumns=columns(marks.length);
    for(const item of options.parts){
      const cell=letterCell(item);
      labels.append(cell);
      for(let j=item.start;j<item.end;j++) letters[j]=cell;
    }
    container.append(labels);
  }
  const row=el("div","dots");
  row.style.gridTemplateColumns=columns(marks.length);
  for(const [i,mark] of Array.from(marks).entries()){
    const icon=dot(mark);
    row.append(icon);
    dots.push(icon);
    if(i===marks.length-1) continue;
    const gap=options.gaps[i];
    const b=action("",()=>options.click(i));
    const indicator=el("i",gap==null?"unheard":gap===1?"short":"long",gap==null?"?":"");
    const description=gap==null?"未听":gap+" 拍";
    b.className="space"+(gap&&options.quiz?" answered":"");
    b.dataset.place=i+1;
    b.style.left=(i+1)*100/marks.length+"%";
    b.append(indicator,el("span","",i+1));
    b.setAttribute("aria-label","第 "+(i+1)+" 处间隙，"+description);
    b.title="第 "+(i+1)+" 处，"+description;
    row.append(b);
    buttons.push(b);
  }
  container.append(row);
  return {dots,buttons,letters};
}
function pairSound(signal,i,row,ms){
  const part=clip(signal,i,i+2);
  sound([{signal:part,dots:row.dots.slice(i,i+2)}],null,ms);
}
function wordSound(signal,row,button){
  if(playing?.button===button){silence();return;}
  sound([{signal,dots:row?.dots,letters:row?.letters}],button,+$("speed").value);
}

// Editor. Clicking a gap changes its duration without changing either adjacent mark.
let original, edited, layout, matches;
function search(value){
  const clean=value.trim().toUpperCase().replaceAll("·",".").replaceAll("−","-");
  if(!/^([A-Z]{1,32}|[.-]{1,128})$/.test(clean)){
    $("error").hidden=false;
    $("error").textContent="请输一个 1 至 32 个字母的英文词，或最多 128 声的点划串。";
    return;
  }
  silence();
  $("error").hidden=true;
  $("input").value=clean;
  const asMarks=/^[.-]+$/.test(clean);
  const marks=asMarks?clean:marksOnly(clean);
  matches=[...lookup(marks)].sort((x,y)=>x.length-y.length||x.localeCompare(y));
  original=asMarks?matches.length?send(matches[0]):{marks,gaps:Array(marks.length-1).fill(3)}:send(clean);
  $("editor").parentElement.scrollLeft=0;
  resetEditor();
}
function resetEditor(){
  silence();
  edited={marks:original.marks,gaps:original.gaps.slice()};
  $("feedback").textContent=edited.marks===marksOnly("CASH")?"试试第 1 处。只改这一处就能在 CASH 和 TRASH 之间切换。":"点间隙改变长短，再听相邻的两声。";
  renderEditor();
}
function renderEditor(){
  const parts=pieces(edited);
  const word=parts.map(p=>p.letter).join("");
  const recognized=matches.includes(word);
  $("decoded").textContent=word;
  $("decodeNote").textContent=word.includes("?")?"问号这一段无法读成 A 到 Z":recognized?"词表中有这个词":"词表中没有这个拼法";
  layout=tape($("editor"),edited.marks,{parts,gaps:edited.gaps,click:toggle});
  $("matchInfo").textContent=edited.marks.length+" 声点划，在词表里能读成 "+matches.length+" 个词。"+(matches.length>1?"选一个，看看停顿怎么变。":"");
  $("matches").replaceChildren();
  for(const other of matches){
    const b=action(other,()=>{
      silence();
      edited=send(other);
      $("feedback").textContent="现在读作 "+other+"，一共 "+units(edited)+" 拍。";
      renderEditor();
    });
    press(b,word===other);
    $("matches").append(b);
  }
}
function toggle(i){
  silence();
  const old=edited.gaps[i], next=old===1?3:1;
  edited.gaps[i]=next;
  renderEditor();
  layout.buttons[i].focus({preventScroll:true});
  layout.buttons[i].classList.add("highlight");
  const answer=$("decoded").textContent;
  $("feedback").textContent=answer==="CASH" && i===0?
    "救回来了！现在读作 CASH。朋友把鞋盒从垃圾车上拎了回来。":
    "第 "+(i+1)+" 处从 "+old+" 拍变成 "+next+" 拍。现在读作 "+answer+"。";
  pairSound(edited,i,layout,125);
}
$("lookup").onsubmit=e=>{e.preventDefault();search($("input").value);};
$("resetWord").onclick=resetEditor;
$("playWord").onclick=()=>wordSound(edited,layout,$("playWord"));
for(const word of ["CASH","BATH","SPEND","HEART","FICTION","RADIO"]){
  $("samples").append(action(word,()=>search(word)));
}
$("rescue").onclick=()=>search("TRASH");
search("TRASH");
