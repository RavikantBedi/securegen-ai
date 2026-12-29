const control=document.querySelector('button');
const [x,y]=crypto.getRandomValues(new Uint8Array(2)).map(n=>n%8+1);
setTimeout(()=>{
 control.textContent='Continue';
 control.disabled=false;
 control.onclick=()=>{
   if(prompt('What is '+x+' + '+y+'?')===String(x+y)) location.replace('/');
   else control.textContent='Try again';
 };
},3000);
