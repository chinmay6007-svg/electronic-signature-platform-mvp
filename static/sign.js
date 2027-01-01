let c=document.getElementById('c'),p=c.getContext('2d'),on=0,used=0,f=document.getElementById('f');
let at=e=>{let b=c.getBoundingClientRect();return[(e.clientX-b.left)*c.width/b.width,(e.clientY-b.top)*c.height/b.height]};
c.onpointerdown=e=>{on=1;p.beginPath();p.moveTo(...at(e))};c.onpointermove=e=>{if(on){p.lineTo(...at(e));p.stroke();used=1}};onpointerup=()=>on=0;
let show=()=>{let d=f.kind.value=='drawn';f.typed.hidden=d;c.hidden=!d;document.getElementById('x').hidden=!d};f.kind.onchange=show;show();
document.getElementById('x').onclick=()=>{p.clearRect(0,0,300,100);used=0};f.onsubmit=()=>{f.drawn.value=used?c.toDataURL():''}