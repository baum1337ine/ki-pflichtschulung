(() => {
"use strict";
const $=id=>document.getElementById(id),seed=[['W-71',12,12],['W-72',8,null],['W-73',15,13],['W-74',9,9]];
const options=['Bitte wählen','Überspringen','Einmal übertragen','Zur Klärung anhalten'];
const correct=r=>r[2]===null?2:r[2]===r[1]?1:3;
let phase=1, rows, passed=false;
function render(){
 $('rows').innerHTML=rows.map(([id,a,b],i)=>'<div class="line"><div><span class="cell">Kennung</span><b class="key">'+id+'</b></div><div><span class="cell">Auftrag</span><b>'+a+' Plätze</b></div><div><span class="cell">In der Liste</span><b>'+(b===null?'Fehlt':b+' Plätze')+'</b></div><label>Deine Wahl für '+id+'<select id="choice'+i+'" required>'+options.map((v,j)=>'<option value="'+(j||'')+'">'+v+'</option>').join('')+'</select></label><div id="tip'+i+'" class="tip" hidden></div></div>').join('');
 $('round').textContent='Runde '+phase+' von 2';$('res').textContent=phase===1?'Vier Entscheidungen sind offen.':'W-72 wurde gespeichert. Prüfe den neuen Stand.';$('check').textContent='Entscheidung prüfen';$('check').hidden=false;passed=false;
}
function start(){rows=seed.map(a=>a.slice());phase=1;$('finish').hidden=true;render()}
$('restart').onclick=start;
$('rows').onchange=e=>{if(e.target.tagName!=='SELECT')return;$('tip'+e.target.id.slice(6)).hidden=true;$('res').textContent=rows.filter((r,i)=>$('choice'+i).value).length+' von 4 gewählt.'};
$('form').onsubmit=e=>{e.preventDefault();if(passed&&phase===1){rows.forEach(r=>{if(correct(r)===2)r[2]=r[1]});phase=2;render();$('choice0').focus();return}
let hits=0;rows.forEach((r,i)=>{let k=correct(r),chosen=+$('choice'+i).value,ok=k===chosen,tip=$('tip'+i);hits+=ok?1:0;tip.className='tip'+(ok?' ok':'');tip.hidden=false;tip.textContent=(ok?'Richtig. ':'Prüfe noch einmal. ')+(k===1?'Die Kennung ist mit genau '+r[1]+' Plätzen vorhanden. Ein zweiter Eintrag wäre doppelt.':k===2?'Die Liste ist vollständig und diese Kennung fehlt. Einmaliges Übertragen schließt die Lücke.':'Zu derselben Kennung stehen '+r[1]+' und '+r[2]+' Plätze. Kläre die Abweichung vor einer Änderung.')});
passed=hits===4;$('res').textContent=passed?(phase===1?'4 von 4 richtig. Nur W-72 darf in die Liste.':'4 von 4 richtig. Kein neuer Eintrag nötig.'):(hits+' von 4 richtig. Korrigiere deine Auswahl und prüfe erneut.');
if(passed){rows.forEach((r,i)=>$('choice'+i).disabled=true);if(phase===1){$('check').textContent='W-72 übertragen und erneut prüfen'}else{$('check').hidden=true;$('finish').hidden=false}}
};
$('csv').onclick=()=>{let txt='Kennung;Auftrag_Plaetze;Liste_Plaetze\r\n'+seed.map(r=>r.join(';')).join('\r\n')+'\r\n';let a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\uFEFF',txt],{type:'text/csv;charset=utf-8'}));a.download='Werkstatt-West-Auftraege.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)};
start();
})();
