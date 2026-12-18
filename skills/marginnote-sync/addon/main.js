JSB.newAddon = function (mainPath) {
  function w(line) {
    try {
      var p = Application.sharedInstance().tempPath + '/study-sync-addon.log';
      var old = '';
      try { old = NSString.stringWithContentsOfFile(p) || ''; } catch (e) { old = ''; }
      var s = String(old) + String(line) + '\n';
      if (typeof s.writeToFileAtomically === 'function') s.writeToFileAtomically(p, true);
      else s.writeToFile(p, true);
    } catch (e) { JSB.log('STUDYSYNC log fail %@', String(e)); }
  }
  function readFile(p) {
    try { return NSString.stringWithContentsOfFile(p) || ''; } catch (e) { return ''; }
  }
  function notebooks() {
    var db = Database.sharedInstance(), arr = db.allNotebooks() || [], out = [];
    for (var i = 0; i < arr.length; i++) out.push(arr[i]);
    return out;
  }
  function findNote(topicId, title) {
    var db = Database.sharedInstance(), nb = db.getNotebookById(topicId);
    if (!nb) return null;
    var notes = nb.notes || [], arr = [];
    for (var i = 0; i < notes.length; i++) arr.push(notes[i]);
    for (var j = 0; j < arr.length; j++) {
      try {
        if (String(arr[j].noteTitle || '') === String(title)) return arr[j];
      } catch (e) {}
    }
    return null;
  }
  function createCard(topicId, title, body) {
    var db = Database.sharedInstance();
    var nb = db.getNotebookById(topicId);
    if (!nb) return 'no notebook ' + topicId;
    var doc = (nb.documents && nb.documents.length > 0) ? nb.documents[0] : (nb.mainDocMd5 ? db.getDocumentById(nb.mainDocMd5) : null);
    if (!doc) return 'no document in notebook';
    var made = null;
    UndoManager.sharedInstance().undoGrouping('Study Sync Create', topicId, function () {
      try {
        made = Note.createWithTitleNotebookDocument(String(title), nb, doc);
        if (made && body) {
          if (typeof made.appendTextComment === 'function') made.appendTextComment(String(body));
        }
      } catch (e) { w('create error ' + String(e)); }
    });
    Application.sharedInstance().refreshAfterDBChanged(topicId);
    if (made && typeof db.savedb === 'function') db.savedb();
    return made ? ('created ' + made.noteId) : 'create returned null';
  }
  function syncOnce() {
    try {
      var base = Application.sharedInstance().tempPath;
      var inbox = base + '/study-sync-inbox.json';
      var raw = readFile(inbox);
      if (!raw) return;
      var data = JSON.parse(raw);
      var seenPath = base + '/study-sync-seen.json';
      var seenRaw = readFile(seenPath);
      var seen = {};
      try { seen = seenRaw ? JSON.parse(seenRaw) : {}; } catch (e) { seen = {}; }
      var all = notebooks();
      var nbs = data.notebooks || [];
      for (var i = 0; i < nbs.length; i++) {
        var cfg = nbs[i];
        var tid = '';
        for (var k = 0; k < all.length; k++) {
          var t = String(all[k].title || '');
          if (t === String(cfg.title)) { tid = String(all[k].topicId || all[k].topicid || ''); break; }
        }
        if (!tid) { w('notebook not found: ' + cfg.title); continue; }
        var cards = cfg.cards || [];
        for (var c = 0; c < cards.length; c++) {
          var card = cards[c], key = tid + '|' + String(card.q);
          if (seen[key]) continue;
          if (findNote(tid, String(card.q))) { seen[key] = 1; continue; }
          var r = createCard(tid, String(card.q), String(card.a || ''));
          w('CARD ' + card.q + ' -> ' + r);
          seen[key] = 1;
        }
      }
      JSON.stringify(seen).writeToFileAtomically(seenPath, true);
    } catch (e) { w('SYNC ERROR ' + String(e)); }
  }
  var cls = JSB.defineClass('StudySyncAddon : JSExtension', {
    sceneWillConnect: function () {
      w('sceneWillConnect ' + new Date().toISOString());
      NSTimer.scheduledTimerWithTimeInterval(20, true, syncOnce);
    },
    sceneDidDisconnect: function () {}
  }, {
    addonDidConnect: function () {
      w('addonDidConnect ' + new Date().toISOString());
      setTimeout(syncOnce, 3000);
    },
    addonWillDisconnect: function () {},
    applicationWillEnterForeground: function () { setTimeout(syncOnce, 1000); }
  });
  return cls;
};
