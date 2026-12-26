// يعمل فقط داخل تطبيق الجوال (Capacitor)؛ على الويب لا يفعل شيئًا
(function(){
  var C=window.Capacitor; if(!C||!C.isNativePlatform||!C.isNativePlatform())return;
  var P=C.Plugins||{};
  if(P.App)P.App.addListener('backButton',function(e){
    var dlg=document.querySelector('dialog[open]');
    if(dlg){dlg.close();return;}
    if(e.canGoBack||history.length>1)history.back(); else P.App.exitApp();
  });
  if(P.StatusBar){try{P.StatusBar.setStyle({style:'LIGHT'});P.StatusBar.setBackgroundColor({color:'#FBF8F1'});}catch(_){}}
  document.documentElement.classList.add('native-app');
})();
