(() => {
"use strict";
"use strict";
const $=id=>document.getElementById(id);
const el=(tag,txt,cls)=>{const x=document.createElement(tag);if(txt!==undefined)x.textContent=txt;if(cls)x.className=cls;return x};
const show=(id,flag)=>{$(id).hidden=!flag};
const states=["Bestätigt","Offen","Früher"];
let demo=true,stage=0,solved=false,ownGood=false,serial=0,output="";
const fields=["project","goal","question","action","owner","due","limits"];
const text=id=>$(id).value.trim().replace(/\s+/g," ");
const fmt=s=>s?s.split("-").reverse().join("."):"";
function setup(group,checked){
 $(group).replaceChildren();
 states.forEach((s,i)=>{
 const l=el("label"),r=el("input");r.type="radio";r.name=group;r.value=i;r.checked=i===checked;r.autocomplete="off";
 r.addEventListener("change",()=>{solved=false;show("evaluation",false);show("fixButtons",false);show("nextButtons",false);render()});
 l.append(r,el("span",s));$(group).append(l)});
}
const status=g=>Number($(g).querySelector(":checked").value);
function fromDemo(){
 const w=status("west"),s=status("south");
 return {project:"Lichtbogen · Reparaturabend",goal:"Den gültigen Raum für die Einladung bestimmen.",
 items:[{line:"Raum West",source:"A · Buchungsbestätigung, 3. Mai, Ziffer 2"+(stage?" und C · Freigabe, 6. Mai, Ziffer 1":""),status:w},
 {line:"Raum Süd",source:stage?"C · Freigabe der Hausleitung, 6. Mai, Ziffer 1":"B · Teamnotiz, 5. Mai, Absatz 3",status:s}],
 question:stage?"Keine offene Raumfrage.":"Hat die Hausleitung den Wechsel in Raum Süd schriftlich bestätigt?",
 action:stage?"Raum Süd in die Einladung übernehmen und die alte Raumangabe entfernen.":"Bei der Hausleitung schriftlich nachfragen und den Stand vor dem Druck abgleichen.",
 owner:"Organisation",due:stage?"6. Mai, 15 Uhr":"5. Mai, 16 Uhr",
 limits:stage?"Die frühere Einladung mit Raum West nicht mehr verwenden.":"Raum Süd erst nach ausdrücklicher Zusage in die Einladung übernehmen."}
}
function readItem(node){
 const [a,b,c]=Array.from(node.querySelectorAll("input,select")).map(e=>e.id);
 return {line:text(a),source:text(b),status:Number(text(c)),ids:[a,b,c]}
}
function fromOwn(){
 let data=Object.fromEntries(fields.map(k=>[k,text(k)]));data.due=fmt(data.due);
 data.items=Array.from($("entries").children,readItem);
 return data;
}
function render(){
 const d=demo?fromDemo():fromOwn(),fine=demo?solved:ownGood,tag=$("state");
 tag.textContent=fine?(demo?"Fall gelöst":"Struktur geprüft"):"Ungeprüfter Entwurf";
 tag.classList.toggle("good",fine);
 $("progress").textContent=demo?(solved?"Den geprüften Text kannst du übernehmen.":"Der Entwurf folgt deiner Zuordnung. Prüfe ihn vor der Weitergabe."):(fine?"Die Struktur passt. Die Quellen hast du selbst geprüft.":"Deine Eingaben erscheinen direkt im Entwurf.");
 const paper=$("paper");paper.replaceChildren(el("h3",d.project||"Dein Projekt"));
 const lines=[d.project||"Dein Projekt"];
 function block(title,cls=""){
  const b=el("section",undefined,cls);b.append(el("h4",title));paper.append(b);lines.push("",title.toUpperCase());return b;
 }
 function plain(title,value,empty){
  const b=block(title);b.append(el("p",value||empty,value?"":"empty"));lines.push(value||empty);
 }
 plain("Ziel",d.goal,"Wofür wird der Stand benötigt?");
 ["Aktuell bestätigt","Offener Vorschlag","Früherer Stand"].forEach((name,i)=>{
  const matches=d.items.filter(v=>v.status===i);
  if(i&&!matches.length)return;
  const b=block(name,["solid","pending","old"][i]);
  if(!matches.length)b.append(el("p","Noch keine Zusage ausgewählt.","empty"));
  matches.forEach(v=>{
   const row=el("div",undefined,"row");row.append(el("p",v.line||"Aussage ergänzen",v.line?"":"empty"),el("small",v.source?"Beleg · "+v.source:"Fundstelle ergänzen"));
   b.append(row);lines.push(v.line,"Beleg · "+v.source)
  })
 });
 plain("Rückfrage",d.question,d.items.some(i=>i.status===1)?"Offene Frage ergänzen":"Keine weitere Frage vermerkt.");
 plain("Nächster Schritt",[d.action,d.owner,d.due?"bis "+d.due:""].filter(Boolean).join(" · "),"Aufgabe, Rolle und Frist ergänzen");
 plain("Grenze",d.limits,"Was darf bis zur Klärung nicht passieren?");
 output=fine?lines.join("\n"):"";
 $("copyText").disabled=$("download").disabled=!fine;
 $("transfer").textContent=fine?"Bereit zum Kopieren oder Speichern.":"Prüfe zuerst den Entwurf.";
 show("manual",false);$("clip").value="";
}
function notice(id,title,messages,success){
 const box=$(id);box.className="notice "+(success?"ok":"issue");box.replaceChildren(el("strong",title));
 if(messages.length){const ul=el("ul");messages.forEach(t=>ul.append(el("li",t)));box.append(ul)}
 box.hidden=false;box.focus();
}
function evaluate(){
 const w=status("west"),s=status("south");
 const errors=[];
 if(w!==(stage?2:0))errors.push(stage?"Raum West ist nur noch der frühere Stand. Die Hausleitung hebt die Reservierung in C auf.":"Für Raum West liegt in A eine verbindliche Zusage vor. B hebt sie nicht auf.");
 if(s!==(stage?0:1))errors.push(stage?"Raum Süd ist jetzt bestätigt. Entscheidend ist die ausdrückliche Freigabe in C.":"Raum Süd ist offen. In B steht eine Frage, und die Antwort der Hausleitung fehlt.");
 solved=!errors.length;
 show("fixButtons",!solved);show("nextButtons",solved);
 $("challenge").textContent=stage?"Eigene Übergabe erstellen":"Gegenprobe mit neuer Freigabe";
 render();
 if(solved)notice("evaluation",stage?"Richtig. Nun gilt Raum Süd.":"Richtig. Raum West ist weiter gebucht.",[stage?"C bestätigt den Wechsel und hebt die alte Zusage ausdrücklich auf. Die Übergabe nennt nun auch die veraltete Einladung.":"Die jüngere Notiz allein ändert die Buchung nicht. In der Gegenprobe kommt eine verbindliche Nachricht dazu."],true);
 else notice("evaluation",errors.length===1?"Eine Zuordnung braucht eine Korrektur.":"Beide Zuordnungen brauchen eine Korrektur.",errors,false);
}
function restart(){
 stage=0;solved=false;setup("west",2);setup("south",0);
 ["evaluation","approval","fixButtons","nextButtons"].forEach(id=>show(id,false));render();
}
function changeMode(isDemo){
 demo=isDemo;show("demo",demo);show("own",!demo);$("try").setAttribute("aria-pressed",demo);$("write").setAttribute("aria-pressed",!demo);
 show("resetAsk",false);render()
}
$("try").onclick=()=>changeMode(true);$("write").onclick=()=>changeMode(false);
$("evaluate").onclick=evaluate;$("restart").onclick=()=>{restart();$("west").querySelector(":checked").focus()};
$("fix").onclick=()=>{setup("west",stage?2:0);setup("south",stage?0:1);evaluate()};
$("challenge").onclick=()=>{
 if(stage){changeMode(false);$("project").focus();return}
 stage=1;solved=false;show("approval",true);show("evaluation",false);show("nextButtons",false);render();
 $("approval").tabIndex=-1;$("approval").focus();
};
function invalidate(){
 ownGood=false;show("ownResult",false);show("resetAsk",false);
 $("own").querySelectorAll("[aria-invalid]").forEach(e=>e.removeAttribute("aria-invalid"));
}
function changed(e){
 if(!e||e.target!==$("verified"))$("verified").checked=false;
 invalidate();render()
}
function renumber(){
 Array.from($("entries").children).forEach((c,i)=>{c.querySelector("h3").textContent="Aussage "+(i+1);
 const rem=c.querySelector("button");rem.hidden=$("entries").children.length===1;
 rem.setAttribute("aria-label","Aussage "+(i+1)+" entfernen")});
 $("add").disabled=$("entries").children.length>=5;
 $("add").textContent=$("add").disabled?"Fünf Aussagen erfasst":"Weitere Aussage hinzufügen"
}
function createItem(){
 if($("entries").children.length>=5)return;
 const id=++serial,c=el("div",undefined,"choice"),h=el("div",undefined,"flex"),rem=el("button","Entfernen","clean");
 c.setAttribute("role","group");const title=el("h3");title.id="item"+id;c.setAttribute("aria-labelledby",title.id);
 h.append(title,rem);c.append(h);
 const make=(label,key,max,example)=>{
  let l=el("label",label,"field"),inp=el("input");inp.type="text";inp.id=key+id;inp.maxLength=max;inp.placeholder=example;inp.autocomplete="off";l.append(inp);c.append(l);return inp};
 const first=make("Aussage","claim",140,"z. B. Der Abend findet in Raum West statt.");
 make("Quelle und Fundstelle","source",150,"z. B. Zusage vom 3. Mai, Ziffer 2");
 const lbl=el("label","Stand","field"),sel=el("select");sel.id="status"+id;
 states.forEach((s,i)=>sel.append(new Option(s,String(i))));sel.value=$("entries").children.length?"1":"0";lbl.append(sel);c.append(lbl);
 rem.onclick=()=>{c.remove();renumber();changed();$("add").focus()};
 $("entries").append(c);renumber();return first
}
$("own").addEventListener("input",changed);
$("add").onclick=()=>{const e=createItem();changed();if(e)e.focus()};
$("clear").onclick=()=>{show("resetAsk",true);$("cancel").focus()};
$("cancel").onclick=()=>{show("resetAsk",false);$("clear").focus()};
$("confirm").onclick=()=>{fields.forEach(k=>$(k).value="");$("entries").replaceChildren();createItem();changed();$("project").focus()};
function check(){
 invalidate();
 const data=fromOwn(),issues=[],mark=(id,msg)=>{$(id).setAttribute("aria-invalid","true");issues.push(msg)};
 const needed={project:"Wie heißt das Projekt?",goal:"Ergänze den Zweck der Übergabe.",action:"Nenne die nächste konkrete Handlung.",owner:"Wer übernimmt diesen Schritt?",due:"Trage ein gültiges Fälligkeitsdatum ein.",limits:"Halte eine Grenze für die weitere Arbeit fest."};
 for(const k of Object.keys(needed))if(!text(k)||!$(k).validity.valid)mark(k,needed[k]);
 const same=new Set();
 data.items.forEach((v,i)=>{
  const prefix="Aussage "+(i+1)+" · ";
  if(!v.line)mark(v.ids[0],prefix+"Was steht im Original?");
  if(!v.source)mark(v.ids[1],prefix+"Nenne Dokument und genaue Fundstelle.");
  const key=v.line.toLocaleLowerCase("de").replace(/[\s.!?]+$/g,"");
  if(key&&same.has(key))mark(v.ids[0],prefix+"Diese Aussage steht schon oben. Fasse die Belege zusammen oder präzisiere den Unterschied.");
  if(key)same.add(key);
  if(v.status===0&&(/(\?|\b(vielleicht|eventuell|könnte|vorschlag|unbestätigt|ungeklärt|möglicherweise)\b|noch (offen|ausstehend)|nicht (bestätigt|freigegeben))/iu.test(v.line)))mark(v.ids[0],prefix+"Die Formulierung wirkt ungewiss. Prüfe, ob eine Zusage vorliegt, und präzisiere den Wortlaut oder den Stand.");
 });
 if(data.items.filter(v=>v.status===0).length!==1){
  mark(data.items[0].ids[2],"Für eine einzelne Entscheidung muss genau eine Aussage bestätigt sein. Wenn die Zusage fehlt, kläre sie zuerst.");
 }
 if(data.items.some(v=>v.status===1)&&!data.question)mark("question","Formuliere zum offenen Vorschlag eine konkrete Rückfrage.");
 if(!$("verified").checked)mark("verified","Vergleiche alle Aussagen mit ihren Originalen und bestätige die Prüfung.");
 ownGood=!issues.length;render();
 if(ownGood)notice("ownResult","Alle erforderlichen Felder sind ausgefüllt.",["Die Quellenprüfung liegt bei dir. Du kannst die Übergabe jetzt als Text übernehmen."],true);
 else notice("ownResult","Prüfe die markierten Felder.",issues,false);
}
$("checkOwn").onclick=check;
async function copy(value){
 if(!value)return;
 show("manual",false);
 try{await navigator.clipboard.writeText(value);$("transfer").textContent="In die Zwischenablage kopiert."}
 catch{show("manual",true);$("clip").value=value;$("clip").focus();$("clip").select();$("transfer").textContent="Die automatische Kopie ist hier gesperrt. Kopiere den markierten Text von Hand."}
}
$("copyText").onclick=()=>copy(output);$("copyTask").onclick=()=>copy($("request").textContent);
$("download").onclick=()=>{
 if(!output)return;
 const url=URL.createObjectURL(new Blob(["\ufeff",output,"\n"],{type:"text/plain;charset=utf-8"}));
 const a=el("a");a.download=demo?"Projektuebergabe-Lichtbogen.txt":"Projektuebergabe.txt";a.href=url;document.body.append(a);a.click();a.remove();
 setTimeout(()=>URL.revokeObjectURL(url),30000);$("transfer").textContent="Die Textdatei wurde zum Speichern bereitgestellt.";
};
createItem();restart();
})();
