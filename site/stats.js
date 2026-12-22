// Mesure d'audience anonyme : envoie seulement le nom de la page vue (aucun cookie, aucun identifiant).
// Respecte « Do Not Track » et « Global Privacy Control ».
(function () {
  try {
    if (navigator.doNotTrack === '1' || window.doNotTrack === '1' || navigator.globalPrivacyControl) return;
    var src = (new URLSearchParams(location.search).get('src') || '').slice(0, 20);
    var data = JSON.stringify({ p: location.pathname, s: src });
    if (navigator.sendBeacon) navigator.sendBeacon('/api/vue', new Blob([data], { type: 'application/json' }));
    else fetch('/api/vue', { method: 'POST', body: data, keepalive: true, headers: { 'Content-Type': 'application/json' } });
  } catch (e) { /* rien : la mesure ne doit jamais gêner la page */ }
})();
