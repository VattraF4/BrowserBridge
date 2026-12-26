(function(){var n=document.getElementById("hub-name"),t=document.getElementById("hub-token"),s=document.getElementById("hub-save"),st=document.getElementById("hub-status");
chrome.storage.local.get(["bbhub.name","bbhub.token"],function(r){r=r||{};n.value=r["bbhub.name"]||"";t.value=r["bbhub.token"]?"(saved)":"";});
s.onclick=function(){var o={};o["bbhub.name"]=n.value.replace(/[^A-Za-z0-9]/g,"").slice(0,20);if(t.value&&t.value!=="(saved)")o["bbhub.token"]=t.value.trim();chrome.storage.local.set(o,function(){st.textContent="Saved";});};})();
