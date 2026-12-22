from pathlib import Path
old = '''    var hb = document.getElementById("p44HomeBtn");
    if(hb) hb.addEventListener("click", function(){
      if(p44.installPrompt){
        var pr = p44.installPrompt; p44.installPrompt = null;
        try{
          pr.prompt();
          if(pr.userChoice && pr.userChoice.then) pr.userChoice.then(function(c){
            if(c && c.outcome === "accepted"){ p44SetPwa(true); showToast(t("p44HomeAddedToast")); }
          });
        }catch(e){}
        return;
      }
      p44ShowGuide();
    });'''
new = '''    var hb = document.getElementById("p44HomeBtn");
    if(hb) hb.addEventListener("click", function(){
      if(p44.installPrompt){
        var pr = p44.installPrompt; p44.installPrompt = null;
        try{
          var prm = pr.prompt();
          if(prm && prm.catch) prm.catch(function(){ p44ShowGuide(); });
          if(pr.userChoice && pr.userChoice.then) pr.userChoice.then(function(c){
            if(c && c.outcome === "accepted"){ p44SetPwa(true); showToast(t("p44HomeAddedToast")); }
            else { p44ShowGuide(); }
          }).catch(function(){ p44ShowGuide(); });
        }catch(e){ p44ShowGuide(); }
        return;
      }
      p44ShowGuide();
    });'''
for x in ['src/template.html', 'site/index.html', 'docs/index.html']:
    p = Path(x); s = p.read_text(encoding='utf-8')
    if new in s:
        print(x, 'already new'); continue
    assert s.count(old) == 1, (x, s.count(old))
    p.write_text(s.replace(old, new, 1), encoding='utf-8')
    print(x, 'ok')
