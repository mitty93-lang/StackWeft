"use strict";
const file=document.getElementById("artifact-file");
if(file)file.addEventListener("change",async()=>{
 const f=file.files[0];if(!f)return;
 if(f.size>8*1024*1024){file.setCustomValidity("Maximum artifact size is 8 MiB");file.reportValidity();return;}
 file.setCustomValidity("");let bytes=new Uint8Array(await f.arrayBuffer()),s="";
 for(let i=0;i<bytes.length;i+=8192)s+=String.fromCharCode(...bytes.subarray(i,i+8192));
 const form=file.closest("form");form.elements.encoded.value=btoa(s);form.elements.name.value=f.name;
});
