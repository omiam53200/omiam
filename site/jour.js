(function(){var s='9h00 – 15h00 · 16h00 – 18h00',h=['9h00 – 14h00',null,s,s,s,s,s],j=['dimanche','lundi','mardi','mercredi','jeudi','vendredi','samedi'],d=new Date().getDay();
document.getElementById('jour-label').textContent=h[d]?"Ouvert aujourd'hui":'Fermé le '+j[d];
document.getElementById('jour-horaires').textContent=h[d]||'À demain, dès 9h00';})();
