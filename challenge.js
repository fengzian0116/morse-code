"use strict";

// A question chooses a gap. The two possible replies partition the remaining words.
function plan(rows){
  const full=(1<<rows.length)-1;
  const cuts=rows[0].gaps.map((_,i)=>rows.reduce(
    (bits,row,j)=>bits|(row.gaps[i]===3?1<<j:0),0
  ));
  const pop=mask=>mask.toString(2).replaceAll("0","").length;
  const memo=new Map();
  function solve(mask){
    if((mask&(mask-1))===0) return {cost:0};
    if(memo.has(mask)) return memo.get(mask);
    let best={cost:Infinity};
    cuts.forEach((cut,index)=>{
      const yes=mask&cut, no=mask^yes;
      if(!yes||!no) return;
      const cost=1+Math.max(solve(yes).cost,solve(no).cost);
      const largest=Math.max(pop(yes),pop(no));
      if(cost<best.cost || (cost===best.cost && largest<best.largest)){
        best={cost,index,largest};
      }
    });
    memo.set(mask,best);
    return best;
  }
  // With no opportunity to adapt, each chosen gap has to work across the full group.
  function fixed(){
    const unique=new Map();
    cuts.forEach((cut,i)=>{
      const k=Math.min(cut,full^cut);
      if(k && !unique.has(k)) unique.set(k,i);
    });
    const candidates=[...unique.values()];
    function choose(start,need,chosen){
      if(!need){
        const signatures=rows.map(r=>chosen.map(i=>r.gaps[i]).join(""));
        return new Set(signatures).size===rows.length?chosen:null;
      }
      for(let i=start;i<=candidates.length-need;i++){
        const result=choose(i+1,need-1,[...chosen,candidates[i]]);
        if(result) return result;
      }
      return null;
    }
    for(let n=solve(full).cost;n<=candidates.length;n++){
      const result=choose(0,n,[]);
      if(result) return result;
    }
    throw Error("No distinguishing positions");
  }
  return {solve,fixed,full,cuts,pop};
}

let game, quizRow;
function startGame(key){
  silence();
  const words=lookup(marksOnly(key)), rows=words.map(send);
  const available=words.filter(w=>w!==game?.answer);
  const answer=available[Math.floor(Math.random()*available.length)];
  const policy=plan(rows);
  game={key,words,rows,answer,target:send(answer),policy,remaining:policy.full,asked:0,
        heard:Array(rows[0].gaps.length).fill(null),pending:null};
  for(const b of $("levels").children) press(b,b.dataset.word===key);
  const fixed=policy.fixed().map(i=>i+1);
  const best=policy.solve(policy.full).cost;
  $("difficulty").textContent="这一组有 "+words.length+" 个词。如果提前选好要听的位置，至少要选 "+fixed.length+
    " 处才能保证认出每个词，比如第 "+fixed.join("、")+" 处。听完一处再决定下一处，最坏只需 "+best+" 次。";
  const scroll=$("quizTape").parentElement;
  $("prompt").textContent="点带问号的间隙，判断两声之间停了多久。";
  scroll.scrollLeft=0;
  drawGame();
  if(scroll.scrollWidth>scroll.clientWidth) $("prompt").textContent+="左右滑动可查看其他位置。";
}
function drawGame(){
  const g=game, finished=g.policy.pop(g.remaining)===1;
  $("pool").replaceChildren();
  for(const [i,word] of g.words.entries()){
    const left=Boolean(g.remaining&(1<<i));
    $("pool").append(el("span",left?finished?"found":"":"out",word));
  }
  $("left").textContent=g.policy.pop(g.remaining);
  $("tries").textContent=g.asked;
  quizRow=tape($("quizTape"),g.target.marks,{gaps:g.heard,quiz:true,click:listenAt});
  for(const [i,b] of quizRow.buttons.entries()){
    const long=g.remaining & g.policy.cuts[i];
    b.disabled=finished||g.pending!==null||long===0||long===g.remaining;
    if(g.pending===i) b.classList.add("listening");
    else if(b.disabled && g.heard[i]===null && g.pending===null){
      b.title="余下单词在这里的停顿都相同";
      b.firstChild.textContent="·";
    }
  }
  $("guess").hidden=finished||g.pending===null;
  $("hints").hidden=finished||g.pending!==null;
  $("won").hidden=!finished;
  $("reason").textContent="";
}
function listenAt(i){
  if(game.pending!==null) return;
  game.pending=i;
  $("prompt").textContent="第 "+(i+1)+" 处。两声之间是短短一停，还是留了一段空白？";
  drawGame();
  repeat();
}
function repeat(){
  if(game.pending!==null) pairSound(game.target,game.pending,quizRow,155);
}
function checkAnswer(guess){
  const g=game, i=g.pending;
  if(i===null) return;
  const truth=g.target.gaps[i];
  if(guess && guess!==truth){
    $("prompt").textContent="再听一遍第 "+(i+1)+" 处。注意两声之间的安静时段。";
    repeat();
    return;
  }
  silence();
  g.heard[i]=truth;
  g.remaining&=truth===3?g.policy.cuts[i]:~g.policy.cuts[i];
  g.pending=null;
  g.asked++;
  const n=g.policy.pop(g.remaining);
  const fact="第 "+(i+1)+" 处停 "+truth+" 拍。";
  $("prompt").textContent=fact+(n===1?
    "谜底是 "+g.answer+"！你只听了 "+g.asked+" 处。":
    "还剩 "+n+" 个词，下一处想听哪里？");
  drawGame();
}
function advise(){
  const g=game, rule=g.policy.solve(g.remaining);
  if(rule.cost===0 || g.pending!==null) return;
  const b=quizRow.buttons[rule.index];
  b.classList.add("highlight");
  b.focus({preventScroll:true});
  b.scrollIntoView({behavior:"smooth",block:"nearest",inline:"nearest"});
  $("reason").textContent="听第 "+(rule.index+1)+" 处，最多会剩 "+rule.largest+" 个词。";
}
for(const b of $("levels").children) b.onclick=()=>startGame(b.dataset.word);
$("again").onclick=$("retry").onclick=()=>startGame(game.key);
$("suggest").onclick=advise;
$("repeat").onclick=repeat;
$("shortAnswer").onclick=()=>checkAnswer(1);
$("longAnswer").onclick=()=>checkAnswer(3);
$("reveal").onclick=()=>checkAnswer(0);
$("playAnswer").onclick=()=>wordSound(game.target,quizRow,$("playAnswer"));
startGame("BATH");
