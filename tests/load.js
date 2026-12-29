// Fictional users on the isolated Compose network only.
import http from 'k6/http';
import {sleep,check,fail} from 'k6';
import {Trend,Counter} from 'k6/metrics';
import crypto from 'k6/crypto';
import encoding from 'k6/encoding';

const base='http://edge:8080/api';
const submit=new Trend('submission_ms',true), total=new Trend('completion_ms',true);
const accepted=new Counter('accepted'), complete=new Counter('settled');
export const options={
  scenarios:{wave:{executor:'per-vu-iterations',vus:50,iterations:1,maxDuration:'6m'}},
  setupTimeout:'2m',summaryTrendStats:['avg','med','p(95)','p(99)','min','max'],
  thresholds:{accepted:['count==50'],settled:['count==50'],checks:['rate==1']}
};
const headers={'Content-Type':'application/json'};
export function setup(){
  let sessions=[];
  for(let i=0;i<50;i++){
    const jar=new http.CookieJar();
    let user=JSON.stringify({email:'wave'+Date.now()+i+'@example.test',password:encoding.b64encode(crypto.randomBytes(24))});
    for(const action of ['register','login']){
      let r=http.post(base+'/'+action,user,{jar,headers,timeout:'8s'});
      if(r.status>201 || !r.status) fail(action+' '+r.status);
      if(action==='login')sessions.push(r.cookies.sg[0].value);
      sleep(.23);
    }
  }
  return sessions;
}
export default function(sessions){
  http.cookieJar().set(base+'/', 'sg',sessions[__VU-1],{path:'/'});
  const start=Date.now();
  const key=crypto.sha256(start+'-'+__VU,'hex').slice(0,32);
  const r=http.post(base+'/generate',JSON.stringify({title:'Fictional wave '+__ENV.WAVE+' '+start,description:'Reusable test bottle',mode:'simulation'}),
     {headers:{...headers,'Idempotency-Key':key},timeout:'10s'});
  submit.add(r.timings.duration);
  if(!check(r,{'accepted':x=>x.status===202})){console.log('submission status '+r.status);return;}
  accepted.add(1);
  let id=r.json('job_id');
  sleep(__VU/50*2);
  for(let n=0;n<110;n++){
    sleep(3);
    const s=http.get(base+'/jobs/'+id,{timeout:'5s',tags:{name:'job status'}});
    if(!check(s,{'read status':x=>x.status===200}))return;
    if(s.json('status')==='failed')return;
    if(s.json('status')==='succeeded'){
      total.add(Date.now()-start);
      let m=http.get(base+'/me').json();
      if(check(m,{'credit conservation':x=>x.available===9&&x.reserved===0&&x.consumed===1}))complete.add(1);
      return;
    }
  }
}
export function handleSummary(data){
  return {stdout:JSON.stringify({timestamp:new Date().toISOString(),metrics:data.metrics},null,2)};
}
