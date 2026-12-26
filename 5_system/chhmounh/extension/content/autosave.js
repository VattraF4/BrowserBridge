(function(){
var H={"chat.deepseek.com":"deepseek","chat.qwen.ai":"qwen","chat.mistral.ai":"mistral"},site=H[location.hostname];if(!site)return;
var saved={},initial=true,t0=Date.now(),path=location.pathname,ad=null;
function A(){if(!ad){try{ad=self.BB.adapters[site]();}catch(e){}}return ad;}
function hash(s){var h=5381,i;for(i=0;i<s.length;i++)h=((h<<5)+h+s.charCodeAt(i))|0;return "h"+(h>>>0).toString(36)+"_"+s.length;}
function parse(t){var m=/(?:^|\n)[ \t]*\x40\x40SAVE\s+name=((?:[A-Za-z0-9][A-Za-z0-9._-]{0,63}\/){0,3}[A-Za-z0-9][A-Za-z0-9._-]{0,63})[ \t]*\r?\n([\s\S]*?)\r?\n[ \t]*\x40\x40END[ \t]*(?=\r?\n|$)/.exec(t);if(!m||m[1].indexOf("..")>=0||!/\.(rs|js|json|md|txt|py|toml|css|html|sh)$/.test(m[1])||m[2].length>200000)return null;return {name:m[1],content:m[2]};}
function blocks(m){try{return Array.prototype.slice.call(self.BB.blocks(m));}catch(e){return [];}}
function send(pre,p,key){chrome.runtime.sendMessage({type:"bb:auto-save",name:p.name,content:p.content},function(r){pre.__bbBusy=false;if(r&&r.ok){pre.__bbSeen=true;saved[key]=1;chrome.storage.local.set({bbSavedHashes:saved});}});}
function scan(){var a=A(),gen,M;if(!a)return;try{gen=!!a.isGenerating();M=a.assistantMessages()||[];}catch(e){return;}
if(location.pathname!==path){if(!gen&&path!=="/")initial=true;t0=Date.now();path=location.pathname;}
if(initial){M.forEach(function(m){m.__bbOld=true;blocks(m).forEach(function(p){p.__bbSeen=true;});});if(M.length||Date.now()-t0>10000)initial=false;return;}
M.forEach(function(m,i){if(i===M.length-1&&m.__bbOld===undefined)m.__bbLive=true;if(gen&&i===M.length-1)m.__bbLive=true;blocks(m).forEach(function(pre){var t=self.BB.ptext(pre)||"",now=Date.now(),p,key;
if(pre.__bbText!==t){if(pre.__bbText!==undefined)m.__bbLive=true;pre.__bbText=t;pre.__bbSince=now;return;}
if(!m.__bbLive||pre.__bbSeen||pre.__bbBusy||pre.__bbTries>=3||gen||now-pre.__bbSince<4000)return;
p=parse(t);if(!p)return;key=hash(p.name+"\n"+p.content);if(saved[key])return;pre.__bbTries=(pre.__bbTries||0)+1;pre.__bbBusy=true;send(pre,p,key);});});}
chrome.storage.local.get({bbSavedHashes:{}},function(r){saved=r.bbSavedHashes||{};scan();setInterval(scan,500);});
})();
